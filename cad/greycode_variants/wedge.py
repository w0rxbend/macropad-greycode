"""Variant 1: `wedge` — 6-degree ergonomic desk wedge with sculpted bevels, underside BOOT/RESET
pinholes, desk-aligned feet, and a dished 18-flute studio knob.

All Rev 1 PCB geometry, M2 x 10 clamping stack, USB-C opening, and bottom-mounted side-LED optical
alignment stay unchanged in PCB coordinates; the base grows a machined 6-degree plinth underneath.
"""

from functools import cache
from math import cos, radians, sin, tan

from build123d import Axis, Part, Plane, Pos, Sphere, chamfer, extrude

from greycode_case import spec as cnc
from greycode_case.parts import Built, case_outline, foot_centres, knob_bottom, set_screw_z
from greycode_case.raster import Look
from greycode_case.shapes import cylinder, rounded, slab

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
    standard_light_channel,
    standard_light_strip,
    standoff_hole,
    switch_cutout,
    usb_opening,
)

TILT_DEG = 6.0
TILT_RAD = radians(TILT_DEG)
Y_FRONT = -cnc.OUTLINE_GROW
BASE_LOW_Z = -(cnc.PCB.depth + 2 * cnc.OUTLINE_GROW) * tan(TILT_RAD) - 2.0

TOP_BEVEL = 1.8
BOTTOM_BEVEL = 0.6

# Concave dish knob: raised by 1.0 mm so a 0.8 mm dish still leaves 1.2 mm of metal over the shaft tip.
KNOB_EXTRA_HEIGHT = 1.0
KNOB_TOP_Z = cnc.knob_top() + KNOB_EXTRA_HEIGHT
KNOB_FLUTES = 18
KNOB_FLUTE_RADIUS = 1.0
KNOB_FLUTE_DEPTH = 0.55
DISH_RADIUS = 26.0
DISH_DEPTH = 0.8

META = VariantMeta(
    key="wedge",
    title="6° Ergonomic Desk Wedge",
    tagline="Tilted 6° machined console with sculpted top bevel, dished 18-flute knob, and BOOT/RESET pinholes.",
    tilt_deg=TILT_DEG,
    tilt_pivot_y=Y_FRONT,
    top_look=Look((0.23, 0.25, 0.29)),
    base_look=Look((0.18, 0.20, 0.24)),
    knob_look=Look((0.72, 0.66, 0.56)),
    strip_look=Look((1.0, 0.56, 0.18), glow=True),
    knob_top_z=KNOB_TOP_Z,
)


def bottom_plane_z(y: float) -> float:
    """Height of the tilted underside plane at PCB coordinate y (0 at the front lip)."""
    return -(y - Y_FRONT) * tan(TILT_RAD)


def _underside_plane() -> Plane:
    """Plane of the tilted base underside, z_dir pointing UP into the base material."""
    return Plane(
        origin=(cnc.PCB.width / 2, Y_FRONT, 0.0),
        x_dir=(1, 0, 0),
        z_dir=(0, sin(TILT_RAD), cos(TILT_RAD)),
    )


def top_shell() -> Built:
    body = slab(case_outline(), (cnc.CASE.joint_z, cnc.CASE.top_z))
    body = chamfer(body.edges().group_by(Axis.Z)[-1], TOP_BEVEL)
    below = {"cavity": cavity_cut()}
    body = cut_all(body, below)
    body = add_standoffs(body)
    cutters = {
        "key well": slab(
            rounded(cnc.KEY_GRID_CENTRE, (cnc.WELL_SIZE, cnc.WELL_SIZE), cnc.WELL_RADIUS),
            (cnc.CASE.plate_top_z, ABOVE),
        ),
        **{f"switch {index + 1}": switch_cutout(centre) for index, centre in enumerate(cnc.key_centres())},
        **oled_cuts(),
        **encoder_cuts(),
        "usb opening": usb_opening(),
    }
    holes = [standoff_hole(index, centre) for index, centre in enumerate(cnc.PCB.holes)]
    return Built(drill(cut_all(body, cutters), holes), below | cutters, holes)


def _tilted_foot_cut(centre: tuple[float, float]) -> Part:
    """Foot pocket oriented normal to the 6-degree desk plane."""
    z0 = bottom_plane_z(centre[1])
    plane = Plane(
        origin=(centre[0], centre[1], z0),
        x_dir=(1, 0, 0),
        z_dir=(0, sin(TILT_RAD), cos(TILT_RAD)),
    )
    from build123d import Circle

    return extrude(plane * Circle(cnc.FOOT_DIAMETER / 2), cnc.FOOT_DEPTH) + extrude(
        plane * Circle(cnc.FOOT_DIAMETER / 2), -1.0
    )


def foot_positions() -> list[tuple[float, float]]:
    return foot_centres()


def base() -> Built:
    # Start with a tall slab down past the lowest point of the wedge, then slice cleanly at the 6° plane.
    raw = slab(case_outline(), (BASE_LOW_Z - 2.0, cnc.CASE.joint_z))
    from build123d import Box

    half_space = _underside_plane() * Pos(0, 0, 60.0) * Box(300.0, 300.0, 120.0)
    body = raw & half_space
    # Chamfer the tilted underside perimeter edges (the face whose normal points along -z_dir of underside_plane).
    bottom_face = min(body.faces(), key=lambda f: f.normal_at().Z)
    body = chamfer(bottom_face.outer_wire().edges(), BOTTOM_BEVEL)

    pocket = {
        "shadow gap": slab(
            case_outline(1.0) - case_outline(-cnc.SHADOW_GAP_INSET),
            (cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT, cnc.CASE.joint_z + OVER),
        ),
        "interior pocket": base_pocket_cut(),
    }
    body = cut_all(body, pocket)
    body = add_base_bosses(body)

    cutters = {
        **{f"foot {index + 1}": _tilted_foot_cut(centre) for index, centre in enumerate(foot_positions())},
        "light channel": standard_light_channel(cnc.OUTLINE_GROW, cnc.SHADOW_GAP_INSET, cnc.STRIP_FRONT_DEPTH),
        "usb opening": usb_opening(),
        **pinhole_cuts(BASE_LOW_Z),
    }
    # Extend each screw's vertical access counterbore cleanly through the wedge underside; start the
    # metal-ring guard once the 4 mm search cylinder is completely above the 6° underside plane.
    holes = []
    for index, centre in enumerate(cnc.PCB.holes):
        z_plane = bottom_plane_z(centre[1])
        bottom_z = z_plane - 1.5
        guard_start_z = z_plane + (cnc.COUNTERSINK_DIAMETER / 2 + 2.1) * tan(TILT_RAD) + 0.05
        holes.append(
            countersunk_hole(
                index,
                centre,
                bottom_z=bottom_z,
                guard_near=guard_start_z - (bottom_z - OVER),
            )
        )
    return Built(drill(cut_all(body, cutters), holes), pocket | cutters, holes)


def knob() -> Built:
    centre, bottom, top = tuple(cnc.PCB.knob), knob_bottom(), KNOB_TOP_Z
    body = cylinder(centre, cnc.KNOB_DIAMETER, (bottom, top))
    body = chamfer(body.edges().group_by(Axis.Z)[0], cnc.KNOB_CHAMFERS[0])
    body = chamfer(body.edges().group_by(Axis.Z)[-1], 1.0)

    flute_low = set_screw_z() + cnc.M3_MAJOR / 2 + 1.1
    flute_high = top - 1.0 - 1.0
    dish_centre_z = top - DISH_DEPTH + DISH_RADIUS
    flutes = fluted_ring(
        centre,
        cnc.KNOB_DIAMETER,
        KNOB_FLUTES,
        KNOB_FLUTE_RADIUS,
        KNOB_FLUTE_DEPTH,
        (flute_low, flute_high),
    )
    cutters = {
        **knob_bore_cutters(centre, bottom),
        "flutes": flutes,
        "top dish": Pos(centre[0], centre[1], dish_centre_z) * Sphere(DISH_RADIUS),
    }
    body = cut_all(body, cutters)
    holes = [set_screw_hole(centre)]
    return Built(drill(body, holes), cutters, holes)


def light_strip() -> Part:
    return standard_light_strip(cnc.OUTLINE_GROW, cnc.SHADOW_GAP_INSET, cnc.STRIP_FRONT_DEPTH)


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
