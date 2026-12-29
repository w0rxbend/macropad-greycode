"""Pictures of the printed case for docs/images/cad_print/: the five views of the CNC case with the
same cameras, and the five parts on the bed with what hangs over. Drawn from the solids and meshes
the checks and exports use.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from build123d import Part, Pos

from greycode_case.raster import Camera, Look, Mesh, mesh_of, render
from greycode_case.render import CENTRE, LIFT, SECTIONS, SIZE, look_of
from greycode_case.shapes import box

from . import plate
from .assembly import assembly, case_parts
from .parts import WITH_CUTS
from .spec import PARTS, PCB, PRINTING

# Where each part lies in print_orientation.png, bed coordinates. A layout for the picture, not a
# print job: the strip and the lens are other materials.
BED_SPOTS = {"top": (8, 8), "base": (95, 8), "knob": (20, 136), "light strip": (60, 130), "lens": (60, 144)}
BED_LOOK = Look((0.6, 0.62, 0.66))
PLASTIC = np.array(look_of("top").colour)
ON_BED = np.array((0.74, 0.76, 0.8))
HANGING = np.array(SECTIONS["top"])


def render_all(folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    solids = {name: part for name, part in assembly().items() if name != "usb plug"}
    above, below = (CENTRE[0], CENTRE[1], 400), (CENTRE[0], CENTRE[1], -400)
    views = {
        "hero": (solids, Camera(eye=(CENTRE[0] + 150, CENTRE[1] - 210, 190), target=CENTRE, field_of_view=24)),
        "exploded": (
            _exploded(solids),
            Camera(eye=(CENTRE[0] + 230, CENTRE[1] - 300, 210), target=(CENTRE[0], CENTRE[1], 26), field_of_view=26),
        ),
        "top": (solids, Camera(eye=above, target=(CENTRE[0], CENTRE[1], 0), up=(0, 1, 0), ortho_height=118)),
        "underside": (
            {"base": solids["base"]} | {name: part for name, part in solids.items() if name.startswith("screw")},
            Camera(eye=below, target=(CENTRE[0], CENTRE[1], 0), up=(0, 1, 0), ortho_height=118),
        ),
    }
    for name, (shown, camera) in views.items():
        meshes = [mesh_of(part, look_of(key)) for key, part in shown.items()]
        plt.imsave(folder / f"{name}.png", render(meshes, camera, SIZE))
    plt.imsave(folder / "section_knob_oled.png", _section(assembly()))
    plt.imsave(folder / "print_orientation.png", _on_the_bed())
    print(f"rendered {len(views) + 2} pictures to {folder}")
    return 0


def _exploded(solids: dict[str, Part]) -> dict[str, Part]:
    moved = {}
    for name, part in solids.items():
        lift = LIFT.get(name, LIFT.get(name.split(" ")[0], 14.0))
        forward = -14.0 if name == "light strip" else 0.0
        moved[name] = Pos(0, forward, lift) * part
    return moved


def _section(solids: dict[str, Part]) -> np.ndarray:
    """Cut on the plane through the knob axis (y = knob y), seen from the front; the back half stays."""
    cut_at = PCB.knob[1]
    keep = box((-50, 150), (cut_at, 200), (-50, 100))
    meshes: list[Mesh] = []
    for name, part in solids.items():
        if part.bounding_box().max.Y <= cut_at:
            continue
        half = part & keep
        if half.volume > 0:
            meshes.append(mesh_of(half, look_of(name), section=(1, cut_at, _section_colour(name))))
    target = (PCB.width / 2, cut_at, 17.0)
    camera = Camera(eye=(target[0], cut_at - 400, target[2]), target=target, ortho_height=48)
    return render(meshes, camera, (1600, 900))


def _section_colour(name: str) -> tuple[float, float, float]:
    """Shells and knob in one accent colour each, every other part its own colour lightened."""
    if name in WITH_CUTS:
        return SECTIONS[name]
    return tuple(0.55 * channel + 0.45 for channel in look_of(name).colour)


def _on_the_bed() -> np.ndarray:
    """The five parts as they lie on the bed, seen from under it (so left and right are swapped):
    light where a part touches the bed, the accent colour where it hangs over (support or a bridge),
    plastic colour elsewhere."""
    width, depth = PRINTING.bed
    frame = box((0, width), (0, depth), (-1.0, 0.0)) - box((1, width - 1), (1, depth - 1), (-2.0, 1.0))
    meshes = [mesh_of(frame, BED_LOOK)]
    for name, solid in case_parts().items():
        mesh = plate.slicer_mesh(solid, PARTS[name].bed_face)
        hanging, lying = plate.facing_down(mesh, PRINTING.overhang_limit_deg)
        colours = np.where(hanging[:, None], HANGING, np.where(lying[:, None], ON_BED, PLASTIC))
        spot = np.array((*BED_SPOTS[name], 0.0))
        meshes.append(Mesh(np.asarray(mesh.triangles) + spot, colours, glow=hanging | lying))
    middle = (width / 2, depth / 2, 0.0)
    camera = Camera(eye=(middle[0], middle[1], -400), target=middle, up=(0, 1, 0), ortho_height=depth + 10)
    return render(meshes, camera, SIZE)
