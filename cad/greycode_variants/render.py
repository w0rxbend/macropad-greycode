"""Renders for each case variant into docs/images/cad_variants/<variant>/.

Produces hero, exploded, top, underside, section_knob_oled, and side profile views from the exact
solids verified by checks.py and exported by export.py.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from build123d import Part, Pos, Rot

from greycode_case.parts import MACHINED
from greycode_case.raster import Camera, Look, Mesh, mesh_of, render
from greycode_case.render import CENTRE, LIFT, SECTIONS, SIZE
from greycode_case.render import look_of as stock_look_of
from greycode_case.shapes import box
from greycode_case.spec import PCB

from . import signature
from .checks import variant_assembly

LASER_MARK_LIGHT = Look((0.82, 0.80, 0.74))
LASER_MARK_DARK = Look((0.18, 0.19, 0.21))


def _look_of(variant, name: str) -> Look:
    meta = variant.META
    overrides = {
        "top": meta.top_look,
        "base": meta.base_look,
        "knob": meta.knob_look,
        "light strip": meta.strip_look,
    }
    return overrides.get(name) or stock_look_of(name)


def _desk_pose(variant, solids: dict[str, Part]) -> dict[str, Part]:
    """Rotate a tilted variant (like the 6° wedge) so its underside rests flat on z = 0."""
    tilt = variant.META.tilt_deg
    if tilt == 0.0:
        return solids
    pivot_y = variant.META.tilt_pivot_y
    xform = Pos(0, pivot_y, 0) * Rot(tilt, 0, 0) * Pos(0, -pivot_y, 0)
    return {name: xform * part for name, part in solids.items()}


def render_all(variant, folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    full = variant_assembly(variant)
    solids = {name: part for name, part in full.items() if name != "usb plug"}
    posed = _desk_pose(variant, solids)

    views = {
        "hero": (
            posed,
            Camera(eye=(CENTRE[0] + 155, CENTRE[1] - 215, 195), target=(CENTRE[0], CENTRE[1], 10.0), field_of_view=24),
        ),
        "exploded": (
            _exploded(solids),
            Camera(eye=(CENTRE[0] + 235, CENTRE[1] - 305, 215), target=(CENTRE[0], CENTRE[1], 24), field_of_view=26),
        ),
        "top": (
            solids,
            Camera(eye=(CENTRE[0], CENTRE[1], 400), target=(CENTRE[0], CENTRE[1], 0), up=(0, 1, 0), ortho_height=126),
        ),
        "underside": (
            {"base": solids["base"]} | {k: v for k, v in solids.items() if k.startswith("screw")},
            Camera(eye=(CENTRE[0], CENTRE[1], -400), target=(CENTRE[0], CENTRE[1], 0), up=(0, 1, 0), ortho_height=126),
        ),
        "side": (
            posed,
            Camera(eye=(CENTRE[0] + 400, CENTRE[1], 14.0), target=(CENTRE[0], CENTRE[1], 14.0), ortho_height=62),
        ),
    }
    for name, (shown, camera) in views.items():
        size = (1600, 750) if name == "side" else SIZE
        meshes = [mesh_of(part, _look_of(variant, key)) for key, part in shown.items()]
        if name == "underside":
            base_luma = sum(variant.META.base_look.colour) / 3
            mark_look = LASER_MARK_LIGHT if base_luma < 0.45 else LASER_MARK_DARK
            meshes.append(signature.underside_mark_mesh(variant, mark_look))
        plt.imsave(folder / f"{name}.png", render(meshes, camera, size))
    plt.imsave(folder / "section_knob_oled.png", _section(variant, full))
    print(f"[{variant.META.key}] rendered {len(views) + 1} pictures to {folder}")
    return 0


def _exploded(solids: dict[str, Part]) -> dict[str, Part]:
    moved = {}
    for name, part in solids.items():
        lift = LIFT.get(name, LIFT.get(name.split(" ")[0], 14.0))
        forward = -14.0 if name == "light strip" else 0.0
        moved[name] = Pos(0, forward, lift) * part
    return moved


def _section(variant, solids: dict[str, Part]):
    cut_at = PCB.knob[1]
    keep = box((-50, 150), (cut_at, 200), (-50, 100))
    meshes: list[Mesh] = []
    for name, part in solids.items():
        if part.bounding_box().max.Y <= cut_at:
            continue
        half = part & keep
        if half.volume > 0:
            meshes.append(mesh_of(half, _look_of(variant, name), section=(1, cut_at, _section_colour(variant, name))))
    target = (PCB.width / 2, cut_at, 14.0)
    camera = Camera(eye=(target[0], cut_at - 400, target[2]), target=target, ortho_height=56)
    return render(meshes, camera, (1600, 900))


def _section_colour(variant, name: str) -> tuple[float, float, float]:
    if name in MACHINED:
        return SECTIONS[name]
    return tuple(0.55 * channel + 0.45 for channel in _look_of(variant, name).colour)
