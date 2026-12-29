"""Measures that only matter on a printer: how a part lies on the bed, the mesh the slicer gets and
what hangs over in it, whether the part fits the bed, which faces land between layers.

Like greycode_case.measure they look at finished solids and take their limits as arguments, so the
self-test can feed them bad shapes.
"""

from math import pi, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh
from build123d import Axis, Face, GeomType, Part, Pos, Rot, export_stl

from greycode_case.export import STL_TOLERANCE, STL_VOLUME_SHARE

ANGLE_SLACK = 3.0  # degrees past the limit before a triangle counts: mesh facets of a 45 degree chamfer tilt a little
ON_BED = 1e-4  # mm above z = 0 that still counts as lying on the bed
FLAT = 0.999  # cosine: a triangle this close to horizontal is a flat face
LARGEST_REGIONS = 4


def on_bed(part: Part, bed_face: str) -> Part:
    """The part as it lies on the printer: turned over when its top face goes on the bed ("top"),
    lowest point at z = 0, bounding box in the first quadrant."""
    turned = Rot(180, 0, 0) * part if bed_face == "top" else part
    corner = turned.bounding_box().min
    return Pos(-corner.X, -corner.Y, -corner.Z) * turned


def print_height(z: float, part: Part, bed_face: str) -> float:
    """Height above the bed of a face that is at case height `z` in the assembled part."""
    extent = part.bounding_box()
    return extent.max.Z - z if bed_face == "top" else z - extent.min.Z


def bed_face_of(part: Part, bed_face: str) -> Face:
    """The flat face of an assembled part that goes on the bed."""
    flats = part.faces().filter_by(GeomType.PLANE).sort_by(Axis.Z)
    return flats[-1] if bed_face == "top" else flats[0]


def mouth_relief(face: Face, opening: Part) -> float:
    """How far the hole in `face` stands back from the `opening` it belongs to: the smallest of the
    four sides of the two bounding boxes. 0 with no relief, and with no hole in the face at all."""
    wanted = opening.bounding_box()
    middle = wanted.center()
    holes = [wire.bounding_box() for wire in face.inner_wires()]
    if not holes:
        return 0.0
    found = min(holes, key=lambda hole: abs(hole.center().X - middle.X) + abs(hole.center().Y - middle.Y))
    return min(
        wanted.min.X - found.min.X, found.max.X - wanted.max.X, wanted.min.Y - found.min.Y, found.max.Y - wanted.max.Y
    )


def write_stl(bedded: Part, path: Path) -> trimesh.Trimesh:
    """Writes the mesh the slicer gets, as the CNC export writes it (zero-area triangles dropped),
    and returns it read back from the file."""
    export_stl(bedded, path, tolerance=STL_TOLERANCE)
    mesh = trimesh.load_mesh(path)
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.export(path)
    return trimesh.load_mesh(path)


def slicer_mesh(part: Part, bed_face: str) -> trimesh.Trimesh:
    """The mesh the export writes for a part, without keeping the file."""
    with TemporaryDirectory() as folder:
        return write_stl(on_bed(part, bed_face), Path(folder) / "part.stl")


def turned_over(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """The same mesh lying on its other face, to compare the two ways a part can be printed."""
    other = mesh.copy()
    other.apply_transform(trimesh.transformations.rotation_matrix(pi, (1, 0, 0)))
    other.apply_translation(-other.bounds[0])
    return other


def lying_on_bed(mesh: trimesh.Trimesh) -> np.ndarray:
    """Per triangle of a part on the bed: is it flat on the bed."""
    return (-mesh.face_normals[:, 2] > FLAT) & (mesh.triangles[:, :, 2].max(axis=1) <= ON_BED)


def facing_down(mesh: trimesh.Trimesh, limit_deg: float) -> tuple[np.ndarray, np.ndarray]:
    """Per triangle of a part on the bed: does it hang over (needs support or bridges), does it lie
    on the bed. A face that leans out less than `limit_deg` from vertical, such as a 45 degree
    chamfer under a 45 degree limit, is neither."""
    down = -mesh.face_normals[:, 2]
    highest = mesh.triangles[:, :, 2].max(axis=1)
    hanging = (down > sin(radians(limit_deg + ANGLE_SLACK))) & (highest > ON_BED)
    return hanging, lying_on_bed(mesh)


def overhang(mesh: trimesh.Trimesh, limit_deg: float) -> dict:
    """Area of the slicer's mesh that hangs over, and its largest connected regions with the height
    they start at."""
    hanging, lying = facing_down(mesh, limit_deg)
    regions = []
    if hanging.any():
        joined = mesh.face_adjacency[hanging[mesh.face_adjacency].all(axis=1)]
        for group in trimesh.graph.connected_components(joined, nodes=np.flatnonzero(hanging)):
            regions.append(
                {
                    "area_mm2": round(float(mesh.area_faces[group].sum()), 1),
                    "height_mm": round(float(mesh.triangles_center[group][:, 2].min()), 2),
                }
            )
    regions.sort(key=lambda region: -region["area_mm2"])
    return {
        "overhang_mm2": round(float(mesh.area_faces[hanging].sum()), 1),
        "bed_contact_mm2": round(float(mesh.area_faces[lying].sum()), 1),
        "regions": len(regions),
        "largest": regions[:LARGEST_REGIONS],
    }


def bed_fit(bedded: Part, bed: tuple[float, float], margin: float) -> dict:
    """Footprint plus `margin` on every side against the bed; the part may be turned a quarter."""
    size = bedded.bounding_box().size
    needed = sorted((size.X + 2 * margin, size.Y + 2 * margin))
    fits = all(need <= room + 1e-6 for need, room in zip(needed, sorted(bed), strict=True))
    return {"size_mm": [round(size.X, 2), round(size.Y, 2), round(size.Z, 2)], "ok": fits}


def horizontal_faces(bedded: Part) -> dict[float, float]:
    """Height above the bed of every flat horizontal face that is not on the bed, with its area."""
    heights: dict[float, float] = {}
    for face in bedded.faces().filter_by(GeomType.PLANE):
        height = round(face.center().Z, 4)
        if abs(face.normal_at().Z) > FLAT and height > ON_BED:
            heights[height] = round(heights.get(height, 0.0) + face.area, 2)
    return dict(sorted(heights.items()))


def between_layers(height: float, grid: tuple[float, float]) -> bool:
    """True when a face at this height does not land on a layer boundary. `grid` is the first layer's
    height and the height of every later layer."""
    first_layer, layer = grid
    layers = (height - first_layer) / layer
    return abs(layers - round(layers)) > 1e-6


def layer_verdict(heights: list[float], fit: dict[str, float], accepted: list, grid: tuple[float, float]) -> dict:
    """Sorts the horizontal faces of a part: named fit faces must be on a layer boundary; any other
    face between layers must be on the accepted list (print.toml); an accepted entry must still match."""
    between = [height for height in heights if between_layers(height, grid)]
    named = {entry.print_height for entry in accepted}
    verdict = {
        "fit_faces": {face: round(height, 3) for face, height in fit.items()},
        "fit_between_layers": [face for face, height in fit.items() if between_layers(height, grid)],
        "accepted": [vars(entry) for entry in accepted if _near(entry.print_height, between)],
        "unnamed": [height for height in between if not _near(height, named)],
        "stale": [entry.face for entry in accepted if not _near(entry.print_height, between)],
    }
    return verdict | {"ok": not (verdict["fit_between_layers"] or verdict["unnamed"] or verdict["stale"])}


def _near(height: float, others) -> bool:
    return any(abs(height - other) < 1e-3 for other in others)


def stl_verdict(mesh: trimesh.Trimesh, bedded: Part) -> dict:
    """Closed, lying on the bed on a flat face, and the same volume as the solid."""
    verdict = {
        "triangles": len(mesh.faces),
        "watertight": bool(mesh.is_watertight),
        "lowest_mm": round(float(mesh.bounds[0][2]), 4),
        "bed_contact_mm2": round(float(mesh.area_faces[lying_on_bed(mesh)].sum()), 1),
        "volume_error": float(abs(mesh.volume - bedded.volume) / bedded.volume),
    }
    ok = (
        verdict["watertight"]
        and abs(verdict["lowest_mm"]) <= ON_BED
        and verdict["bed_contact_mm2"] > 0
        and verdict["volume_error"] < STL_VOLUME_SHARE
    )
    return verdict | {"ok": ok}
