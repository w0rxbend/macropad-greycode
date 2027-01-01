"""Variant 3: `halo` — Soft-pill rounded shell with a continuous 3-sided wrap-around light halo,
smooth filleted edges, underside BOOT/RESET pinholes, and a soft-crowned index-dimple knob.

The 1-piece translucent U-shaped light halo sits in an open-top channel in the base (z = 6.2..9.0),
facing all six bottom-mounted SK6812 SIDE-A edge LEDs along the front and piping light cleanly
around both R10 front corners and down both flanks beside the key grid.
"""

from functools import cache

from build123d import Axis, Part, Pos, Rectangle, Sketch, Sphere, chamfer, fillet

from greycode_case import spec as cnc
from greycode_case.parts import Built, knob_bottom, set_screw_z
from greycode_case.raster import Look
from greycode_case.shapes import cylinder, pcb_outline, rounded, slab

from .common import (
    ABOVE,
    OVER,
    VariantMeta,
    add_base_bosses,
    add_standoffs,
    base_pocket_cut,
    cavity_cut,
    countersunk_hole,
    cut_all,
    drill,
    encoder_cuts,
    fluted_ring,
    knob_bore_cutters,
    oled_cuts,
    pinhole_cuts,
    set_screw_hole,
    standard_lens,
    standoff_hole,
    switch_cutout,
    usb_opening,
)

WALL = 5.5
OUTLINE_GROW = cnc.CASE.pcb_clearance + WALL  # 6.0 mm -> 78 x 108 mm footprint
OUTER_CORNER_RADIUS = 10.0
TOP_FILLET = 2.0
BOTTOM_FILLET = 1.4
WELL_RIM_FILLET = 0.8

SHADOW_INSET = 0.8
HALO_SIDE_END_Y = 54.0  # runs along both flanks beside the 3x3 key grid
HALO_ARM_WIDTH = 2.4  # side arm width from shadow-gap face inward
HALO_HOOK_WIDTH = 0.8  # inward retention tab at the back of each arm
HALO_HOOK_LENGTH = 5.0  # length of the retention tab along Y
HALO_FIT = cnc.STRIP_FIT  # 0.1 mm drop-in clearance

FOOT_EDGE = 9.0
FOOT_SPAN = 42.0

# Soft-crowned knob with fine lower grip band and tactile top index dimple
KNOB_EXTRA_HEIGHT = 0.6
KNOB_TOP_Z = cnc.knob_top() + KNOB_EXTRA_HEIGHT
KNOB_TOP_FILLET = 2.2
INDEX_DIMPLE_OFFSET = 6.2  # radial distance from knob centre on the +Y (north) side
INDEX_DIMPLE_RADIUS = 1.8
INDEX_DIMPLE_DEPTH = 0.65

META = VariantMeta(
    key="halo",
    title="Soft-Pill Wrap-Around Halo",
    tagline=(
        "Pill-cornered R10 shell with smooth fillets, 3-sided wrap-around light halo, "
        "crowned index knob, and BOOT/RESET pinholes."
    ),
    top_look=Look((0.30, 0.35, 0.33)),
    base_look=Look((0.23, 0.27, 0.26)),
    knob_look=Look((0.76, 0.77, 0.75)),
    strip_look=Look((0.25, 0.85, 0.95), glow=True),
    front_aperture_half_x=cnc.PCB.width / 2,  # open across full front face
    knob_top_z=KNOB_TOP_Z,
    usb_wall_depth=WALL,
)


def _outline(grow: float = 0.0):
    return pcb_outline(OUTLINE_GROW + grow, OUTER_CORNER_RADIUS + grow)


def foot_positions() -> list[tuple[float, float]]:
    middle = cnc.PCB.width / 2
    front, back = -OUTLINE_GROW + FOOT_EDGE, cnc.PCB.depth + OUTLINE_GROW - FOOT_EDGE
    return [(middle + side * FOOT_SPAN / 2, y) for y in (front, back) for side in (-1, 1)]


def _halo_sketch(fit_grow: float = 0.0, front_open_extra: float = 0.0) -> Sketch:
    """2D profile of the continuous U-shaped translucent light halo (or its channel cut)."""
    outer_grow = -SHADOW_INSET + front_open_extra
    y_end = HALO_SIDE_END_Y + fit_grow
    y_min = -OUTLINE_GROW - 5.0
    clip = Pos(cnc.PCB.width / 2, (y_end + y_min) / 2) * Rectangle(
        cnc.PCB.width + 2 * OUTLINE_GROW + 10.0,
        y_end - y_min,
    )
    arm_x_left = -OUTLINE_GROW + SHADOW_INSET + HALO_ARM_WIDTH + fit_grow
    arm_x_right = cnc.PCB.width + OUTLINE_GROW - SHADOW_INSET - HALO_ARM_WIDTH - fit_grow
    front_inner_y = -cnc.CASE.pcb_clearance + 0.15 if fit_grow > 0 else -cnc.STRIP_BACK_GAP
    inner_w = arm_x_right - arm_x_left
    inner_d = 120.0
    inner = rounded((cnc.PCB.width / 2, front_inner_y + inner_d / 2), (inner_w, inner_d), 2.0)

    hook_len = HALO_HOOK_LENGTH + 2 * fit_grow
    hook_cy = y_end - hook_len / 2
    hook_span = HALO_HOOK_WIDTH + fit_grow
    left_hook = Pos(arm_x_left + (hook_span - 0.5) / 2, hook_cy) * Rectangle(hook_span + 0.5, hook_len)
    right_hook = Pos(arm_x_right - (hook_span - 0.5) / 2, hook_cy) * Rectangle(hook_span + 0.5, hook_len)
    return (_outline(outer_grow) & clip) - inner + left_hook + right_hook


def _halo_solid(z_range: tuple[float, float], fit_grow: float = 0.0, front_open_extra: float = 0.0) -> Part:
    """Continuous U-shaped translucent light halo extruded cleanly from a single 2D sketch."""
    return slab(_halo_sketch(fit_grow=fit_grow, front_open_extra=front_open_extra), z_range)


def top_shell() -> Built:
    body = slab(_outline(), (cnc.CASE.joint_z, cnc.CASE.top_z))
    body = fillet(body.edges().group_by(Axis.Z)[-1], TOP_FILLET)
    below = {"cavity": cavity_cut()}
    body = cut_all(body, below)
    body = add_standoffs(body)
    cutters = {
        "key well": slab(
            rounded(cnc.KEY_GRID_CENTRE, (cnc.WELL_SIZE, cnc.WELL_SIZE), 2.5),
            (cnc.CASE.plate_top_z, ABOVE),
        ),
        **{f"switch {index + 1}": switch_cutout(centre) for index, centre in enumerate(cnc.key_centres())},
        **oled_cuts(),
        **encoder_cuts(),
        "usb opening": usb_opening(WALL),
    }
    body = cut_all(body, cutters)
    # Soften the key-well top rim with a smooth fillet for tactile comfort.
    wx0 = cnc.KEY_GRID_CENTRE[0] - cnc.WELL_SIZE / 2 - 1.0
    wx1 = cnc.KEY_GRID_CENTRE[0] + cnc.WELL_SIZE / 2 + 1.0
    wy0 = cnc.KEY_GRID_CENTRE[1] - cnc.WELL_SIZE / 2 - 1.0
    wy1 = cnc.KEY_GRID_CENTRE[1] + cnc.WELL_SIZE / 2 + 1.0
    well_rim = [
        e
        for e in body.edges()
        if abs(e.center().Z - cnc.CASE.top_z) < 1e-4
        and wx0 <= e.center().X <= wx1
        and wy0 <= e.center().Y <= wy1
    ]
    body = fillet(well_rim, WELL_RIM_FILLET)
    holes = [standoff_hole(index, centre) for index, centre in enumerate(cnc.PCB.holes)]
    return Built(drill(body, holes), below | cutters, holes)


def base() -> Built:
    body = slab(_outline(), (0.0, cnc.CASE.joint_z))
    body = fillet(body.edges().group_by(Axis.Z)[0], BOTTOM_FILLET)
    pocket = {
        "shadow gap": slab(
            _outline(1.5) - _outline(-SHADOW_INSET),
            (cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT, cnc.CASE.joint_z + OVER),
        ),
        "interior pocket": base_pocket_cut(),
    }
    body = cut_all(body, pocket)
    body = add_base_bosses(body)

    channel_z = (cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT, cnc.CASE.joint_z + OVER)
    cutters = {
        **{
            f"foot {index + 1}": cylinder(centre, cnc.FOOT_DIAMETER, (-OVER, cnc.FOOT_DEPTH))
            for index, centre in enumerate(foot_positions())
        },
        "halo channel": _halo_solid(channel_z, fit_grow=HALO_FIT, front_open_extra=1.2),
        "usb opening": usb_opening(WALL),
        **pinhole_cuts(0.0),
    }
    holes = [countersunk_hole(index, centre) for index, centre in enumerate(cnc.PCB.holes)]
    return Built(drill(cut_all(body, cutters), holes), pocket | cutters, holes)


def knob() -> Built:
    """Soft-crowned knob with generous R2.2 top fillet, lower micro-grip band, and tactile index dimple."""
    centre, bottom, top = tuple(cnc.PCB.knob), knob_bottom(), KNOB_TOP_Z
    body = cylinder(centre, cnc.KNOB_DIAMETER, (bottom, top))
    body = chamfer(body.edges().group_by(Axis.Z)[0], 0.5)
    body = fillet(body.edges().group_by(Axis.Z)[-1], KNOB_TOP_FILLET)

    # Subtle lower micro-fluted grip ring cleanly above the M3 set screw and below the smooth crown.
    grip_low = set_screw_z() + cnc.M3_MAJOR / 2 + 1.1
    grip_high = top - KNOB_TOP_FILLET - 2.6
    dimple_pos = (centre[0], centre[1] + INDEX_DIMPLE_OFFSET, top - INDEX_DIMPLE_DEPTH + INDEX_DIMPLE_RADIUS)

    cutters = {
        **knob_bore_cutters(centre, bottom),
        "grip band": fluted_ring(centre, cnc.KNOB_DIAMETER, 36, 0.45, 0.35, (grip_low, grip_high)),
        "index dimple": Pos(*dimple_pos) * Sphere(INDEX_DIMPLE_RADIUS),
    }
    body = cut_all(body, cutters)
    holes = [set_screw_hole(centre)]
    return Built(drill(body, holes), cutters, holes)


def light_strip() -> Part:
    floor_z = cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT
    return _halo_solid((floor_z, floor_z + cnc.STRIP_THICKNESS), fit_grow=0.0, front_open_extra=0.0)


def lens() -> Part:
    return standard_lens()


@cache
def built_parts() -> dict[str, Built]:
    return {"top": top_shell(), "base": base(), "knob": knob()}


@cache
def case_parts() -> dict[str, Part]:
    built = built_parts()
    return {
        "top": built["top"].solid,
        "base": built["base"].solid,
        "knob": built["knob"].solid,
        "light strip": light_strip(),
        "lens": lens(),
    }
