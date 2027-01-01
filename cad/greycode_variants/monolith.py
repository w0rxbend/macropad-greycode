"""Variant 2: `monolith` — Heavy chamfered two-tier floating-key studio console.

Features an exposed low-profile floating-key front deck (at z = plate_top_z = 14.1 mm) stepping up
to a raised OLED & rotary-encoder instrument bridge (z = 17.6 mm), wider 7.5 mm flanks with crisp
octagonal corner chamfers, deep bottom bevel, underside BOOT/RESET pinholes, and a 12-faceted
architectural dial knob.
"""

from functools import cache
from math import cos, pi, sin

from build123d import Axis, Part, Polygon, Pos, chamfer, extrude

from greycode_case import spec as cnc
from greycode_case.parts import Built, knob_bottom
from greycode_case.raster import Look
from greycode_case.shapes import box, cylinder, slab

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
    knob_bore_cutters,
    octagonal_outline,
    oled_cuts,
    pinhole_cuts,
    set_screw_hole,
    standard_lens,
    standard_light_channel,
    standard_light_strip,
    standoff_hole,
    switch_cutout,
    usb_opening,
)

WALL = 7.5
OUTLINE_GROW = cnc.CASE.pcb_clearance + WALL  # 8.0 mm -> 82 x 112 mm footprint
CORNER_BEVEL = 7.0  # 45-degree chamfered octagonal outer corners
SHADOW_INSET = 1.2
STRIP_FRONT_DEPTH = 3.5

# Front floating-key deck ends at the same Y as the stock key well's north wall (60.125 mm),
# preserving both pressed-keycap clearance (0.828 mm) and OLED board pocket metal (1.001 mm).
STEP_Y = cnc.KEY_GRID_CENTRE[1] + cnc.WELL_SIZE / 2

TOP_BEVEL = 1.4
DECK_BEVEL = 0.8
BOTTOM_BEVEL = 1.8

FOOT_EDGE = 9.5
FOOT_SPAN = 40.0

# 12-faceted studio dial knob
KNOB_FLATS = 12
KNOB_CIRCUM_DIAMETER = 22.4
KNOB_COLLAR_DIAMETER = 18.8
KNOB_COLLAR_HEIGHT = 2.6

META = VariantMeta(
    key="monolith",
    title="Monolith Two-Tier Console",
    tagline="Heavy octagonal CNC block with floating-key front deck, raised OLED/knob bridge, and 12-flat studio dial.",
    top_look=Look((0.68, 0.70, 0.72)),
    base_look=Look((0.22, 0.23, 0.25)),
    knob_look=Look((0.18, 0.19, 0.21)),
    strip_look=Look((1.0, 0.45, 0.12), glow=True),
    usb_wall_depth=WALL,
)


def _outline(grow: float = 0.0):
    return octagonal_outline(OUTLINE_GROW + grow, max(1.0, CORNER_BEVEL + grow * 0.4))


def foot_positions() -> list[tuple[float, float]]:
    middle = cnc.PCB.width / 2
    front, back = -OUTLINE_GROW + FOOT_EDGE, cnc.PCB.depth + OUTLINE_GROW - FOOT_EDGE
    return [(middle + side * FOOT_SPAN / 2, y) for y in (front, back) for side in (-1, 1)]


def top_shell() -> Built:
    body = slab(_outline(), (cnc.CASE.joint_z, cnc.CASE.top_z))
    # Cut the upper front tier down to plate_top_z (14.1 mm) for exposed floating MX switches.
    x_span = (-OUTLINE_GROW - 2.0, cnc.PCB.width + OUTLINE_GROW + 2.0)
    floating_deck_cut = box(x_span, (-OUTLINE_GROW - 2.0, STEP_Y), (cnc.CASE.plate_top_z, ABOVE))
    body -= floating_deck_cut

    # Crisp perimeter bevels on the raised instrument bridge (z = 17.6) and front floating deck (z = 14.1).
    bridge_top_edges = [e for e in body.edges() if abs(e.center().Z - cnc.CASE.top_z) < 1e-4]
    body = chamfer(bridge_top_edges, TOP_BEVEL)

    deck_outer_edges = [
        e
        for e in body.edges()
        if abs(e.center().Z - cnc.CASE.plate_top_z) < 1e-4 and abs(e.center().Y - STEP_Y) > 1e-3
    ]
    body = chamfer(deck_outer_edges, DECK_BEVEL)

    below = {"cavity": cavity_cut()}
    body = cut_all(body, below)
    body = add_standoffs(body)

    cutters = {
        "floating deck step": floating_deck_cut,
        **{f"switch {index + 1}": switch_cutout(centre) for index, centre in enumerate(cnc.key_centres())},
        **oled_cuts(),
        **encoder_cuts(),
        "usb opening": usb_opening(WALL),
    }
    holes = [standoff_hole(index, centre) for index, centre in enumerate(cnc.PCB.holes)]
    return Built(drill(cut_all(body, cutters), holes), below | cutters, holes)


def base() -> Built:
    body = slab(_outline(), (0.0, cnc.CASE.joint_z))
    body = chamfer(body.edges().group_by(Axis.Z)[0], BOTTOM_BEVEL)
    pocket = {
        "shadow gap": slab(
            _outline(1.5) - _outline(-SHADOW_INSET),
            (cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT, cnc.CASE.joint_z + OVER),
        ),
        "interior pocket": base_pocket_cut(),
    }
    body = cut_all(body, pocket)
    body = add_base_bosses(body)

    cutters = {
        **{
            f"foot {index + 1}": cylinder(centre, cnc.FOOT_DIAMETER, (-OVER, cnc.FOOT_DEPTH))
            for index, centre in enumerate(foot_positions())
        },
        "light channel": standard_light_channel(OUTLINE_GROW, SHADOW_INSET, STRIP_FRONT_DEPTH),
        "usb opening": usb_opening(WALL),
        **pinhole_cuts(0.0),
    }
    holes = [countersunk_hole(index, centre) for index, centre in enumerate(cnc.PCB.holes)]
    return Built(drill(cut_all(body, cutters), holes), pocket | cutters, holes)


def knob() -> Built:
    """12-faceted architectural dial with stepped lower skirt and bold top bevel."""
    centre, bottom, top = tuple(cnc.PCB.knob), knob_bottom(), cnc.knob_top()
    collar_top = bottom + KNOB_COLLAR_HEIGHT
    collar = cylinder(centre, KNOB_COLLAR_DIAMETER, (bottom, collar_top + 0.5))

    radius = KNOB_CIRCUM_DIAMETER / 2
    # Offset by half a facet so the +x M3 grub screw enters perpendicularly onto a flat face.
    pts = [
        (
            centre[0] + radius * cos(2 * pi * (i + 0.5) / KNOB_FLATS),
            centre[1] + radius * sin(2 * pi * (i + 0.5) / KNOB_FLATS),
        )
        for i in range(KNOB_FLATS)
    ]
    crown = Pos(0, 0, collar_top) * extrude(Polygon(*pts, align=None), top - collar_top)
    crown = chamfer(crown.edges().group_by(Axis.Z)[-1], 1.2)
    crown = chamfer(crown.edges().group_by(Axis.Z)[0], 0.5)
    body = collar + crown
    body = chamfer(body.edges().group_by(Axis.Z)[0], 0.4)

    cutters = knob_bore_cutters(centre, bottom)
    body = cut_all(body, cutters)
    # Effective diameter across flats for set-screw guard calculation
    across_flats = KNOB_CIRCUM_DIAMETER * cos(pi / KNOB_FLATS)
    holes = [set_screw_hole(centre, diameter=across_flats)]
    return Built(drill(body, holes), cutters, holes)


def light_strip() -> Part:
    return standard_light_strip(OUTLINE_GROW, SHADOW_INSET, STRIP_FRONT_DEPTH)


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
