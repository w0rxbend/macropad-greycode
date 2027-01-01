"""Export STEP and STL per made part plus full assembly.step for a case variant, with read-back checks."""

from pathlib import Path

import trimesh
from build123d import Compound, Part, export_step, export_stl, import_step

from greycode_case.assembly import CASE_PARTS
from greycode_case.export import STL_TOLERANCE, STL_VOLUME_SHARE

from . import signature
from .checks import variant_assembly


def export_all(variant, folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    faults = 0
    for name, solid in variant.case_parts().items():
        stem = folder / name.replace(" ", "_")
        solid.label = name
        export_step(solid, stem.with_suffix(".step"))
        _write_stl(solid, stem.with_suffix(".stl"))
        faults += _verify_step(stem.with_suffix(".step"), solid, 1) + _verify_stl(stem.with_suffix(".stl"), solid)
    pad = Compound(
        label=f"greycode_{variant.META.key}",
        children=[_labelled(name, solid) for name, solid in variant_assembly(variant).items()],
    )
    export_step(pad, folder / "assembly.step")
    faults += _verify_step(folder / "assembly.step", pad, len(pad.solids()))
    svg_path = folder / "signature_underside.svg"
    signature.export_signature_svg(variant, svg_path)
    faults += 0 if (svg_path.is_file() and svg_path.stat().st_size > 200) else 1
    print(
        f"[{variant.META.key}] exported {len(CASE_PARTS)} parts, assembly.step, and signature_underside.svg "
        f"to {folder}; {faults} faults"
    )
    return 1 if faults else 0


def _write_stl(solid: Part, path: Path) -> None:
    export_stl(solid, path, tolerance=STL_TOLERANCE)
    mesh = trimesh.load_mesh(path)
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.export(path)


def _labelled(name: str, solid: Part) -> Part:
    solid.label = name
    return solid


def _verify_step(path: Path, original, solids: int) -> int:
    back = import_step(path)
    volume_error = abs(back.volume - original.volume) / original.volume
    ok = len(back.solids()) == solids and back.is_valid and volume_error < 1e-4
    print(f"  {path.name}: {len(back.solids())} solids, valid {back.is_valid}, volume off by {volume_error:.1e}")
    return 0 if ok else 1


def _verify_stl(path: Path, original: Part) -> int:
    mesh = trimesh.load_mesh(path)
    volume_error = abs(mesh.volume - original.volume) / original.volume
    ok = mesh.is_watertight and volume_error < STL_VOLUME_SHARE
    print(
        f"  {path.name}: {len(mesh.faces)} triangles, watertight {mesh.is_watertight}, volume off by {volume_error:.1e}"
    )
    return 0 if ok else 1
