"""Shared Rev 1 hardware geometry helpers reused across case design variants.

Everything driven by board.toml comes from greycode_case.spec so every variant matches the exact
fabricated Rev 1 PCB, mounting holes, bottom-mounted USB-C, bottom-mounted SK6812 SIDE-A edge LEDs,
9 MX switches + Kailh sockets, EC11 rotary encoder, and 1.3in SH1106 OLED.
"""

from dataclasses import dataclass
from math import cos, radians, sin

from build123d import Axis, Circle, Part, Plane, Polygon, Pos, Rectangle, SlotOverall, Sketch, extrude, fillet

from greycode_case import spec as cnc
from greycode_case.parts import (
    d_profile,
    knob_bore_end,
    knob_counterbore_top,
    set_screw_z,
    strip_centre_x,
)
from greycode_case.raster import Look
from greycode_case.shapes import Hole, box, cylinder, pcb_outline, rounded, slab

OVER = cnc.CUT_OVERSHOOT
ABOVE = cnc.CASE.top_z + 2.0

# Rev 1 PCB underside tactile switches (TS-1187A) in board.toml coordinates (see pcb/gen/circuit.py).
BOOT_BUTTON = (42.0, 63.6)
RESET_BUTTON = (8.0, 87.0)
PINHOLE_DIAMETER = 2.6


@dataclass(frozen=True)
class VariantMeta:
    key: str
    title: str
    tagline: str
    tilt_deg: float = 0.0
    tilt_pivot_y: float = -cnc.OUTLINE_GROW
    top_look: Look = Look((0.27, 0.28, 0.30))
    base_look: Look = Look((0.27, 0.28, 0.30))
    knob_look: Look = Look((0.66, 0.67, 0.69))
    strip_look: Look = Look((1.0, 0.56, 0.18), glow=True)
    front_aperture_half_x: float = cnc.STRIP_LENGTH / 2
    min_wall: float = 1.0
    min_hole_metal: float = 1.0
    knob_top_z: float = cnc.knob_top()
    usb_wall_depth: float = cnc.CASE.wall


def cut_all(body: Part, cutters: dict[str, Part]) -> Part:
    for cutter in cutters.values():
        body -= cutter
    return body


def drill(body: Part, holes: list[Hole]) -> Part:
    for hole in holes:
        body -= hole.body()
    return body


def switch_cutout(centre: tuple[float, float]) -> Part:
    """14 x 14 MX switch cutout with R1.5 corner dog-bones for CNC milling."""
    reach = cnc.SWITCH_CUTOUT / 2 - cnc.DOGBONE_RADIUS / 2**0.5
    profile = Pos(*centre) * Rectangle(cnc.SWITCH_CUTOUT, cnc.SWITCH_CUTOUT)
    for sign_x in (-1, 1):
        for sign_y in (-1, 1):
            profile += Pos(centre[0] + sign_x * reach, centre[1] + sign_y * reach) * Circle(cnc.DOGBONE_RADIUS)
    return slab(profile, (cnc.PLATE_UNDER - OVER, cnc.CASE.plate_top_z + OVER))


def oled_cuts() -> dict[str, Part]:
    stack = cnc.oled_stack()
    grow = cnc.pocket_grow(cnc.OLED_POCKET_RADIUS, cnc.OLED_POCKET_SIDE_CLEARANCE)
    module, window = tuple(cnc.PCB.oled_module_centre), tuple(cnc.PCB.oled_window_centre)
    window_size = (cnc.OLED_ACTIVE[0] + 2 * cnc.WINDOW_MARGIN, cnc.OLED_ACTIVE[1] + 2 * cnc.WINDOW_MARGIN)
    lens_size = (window_size[0] + 2 * cnc.LENS_LEDGE, window_size[1] + 2 * cnc.LENS_LEDGE)
    return {
        "oled board pocket": slab(
            rounded(module, (cnc.OLED_BOARD[0] + 2 * grow, cnc.OLED_BOARD[1] + 2 * grow), cnc.OLED_POCKET_RADIUS),
            (cnc.PLATE_UNDER - OVER, stack.board_ceiling),
        ),
        "oled glass pocket": slab(
            rounded(window, (cnc.OLED_GLASS[0] + 2 * grow, cnc.OLED_GLASS[1] + 2 * grow), cnc.OLED_POCKET_RADIUS),
            (cnc.PLATE_UNDER - OVER, stack.glass_ceiling),
        ),
        "oled window": slab(
            rounded(window, window_size, cnc.WINDOW_RADIUS), (stack.glass_ceiling - OVER, stack.lens_floor + OVER)
        ),
        "lens recess": slab(rounded(window, lens_size, cnc.LENS_RADIUS), (stack.lens_floor, ABOVE)),
    }


def encoder_cuts() -> dict[str, Part]:
    grow = cnc.pocket_grow(cnc.EC11_POCKET_RADIUS, cnc.EC11_POCKET_SIDE_CLEARANCE)
    knob = tuple(cnc.PCB.knob)
    pocket_top = cnc.PCB_TOP + cnc.EC11_BODY[2] + cnc.EC11_POCKET_TOP_CLEARANCE
    return {
        "encoder pocket": slab(
            rounded(knob, (cnc.EC11_BODY[0] + 2 * grow, cnc.EC11_BODY[1] + 2 * grow), cnc.EC11_POCKET_RADIUS),
            (cnc.PLATE_UNDER - OVER, pocket_top),
        ),
        "bushing hole": cylinder(knob, cnc.BUSHING_HOLE, (pocket_top - OVER, ABOVE)),
    }


def usb_opening(wall_thickness: float = cnc.CASE.wall) -> Part:
    start = cnc.PCB.depth + cnc.CASE.pcb_clearance - OVER
    plane = Plane(origin=(cnc.PCB.usb_x, start, cnc.usb_centre_z()), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(plane * SlotOverall(*cnc.USB_OPENING), wall_thickness + 2 * OVER + 2.0)


def standoff_hole(index: int, centre: tuple[float, float]) -> Hole:
    drill_r = cnc.M2_TAP_DRILL / 2
    point = cnc.drill_point_length(cnc.M2_TAP_DRILL)
    thread = cnc.M2_THREAD_DEPTH + OVER
    return Hole(
        name=f"M2 standoff {index + 1}",
        mouth=(centre[0], centre[1], cnc.CASE.joint_z - OVER),
        axis=(0, 0, 1),
        cut=((drill_r, drill_r, cnc.M2_DRILL_DEPTH + OVER), (drill_r, 0.0, point)),
        metal=(
            (cnc.M2_MAJOR / 2, cnc.M2_MAJOR / 2, thread),
            (drill_r, drill_r, cnc.M2_DRILL_DEPTH - cnc.M2_THREAD_DEPTH),
            (drill_r, 0.0, point),
        ),
        guard=(OVER, 100.0),
    )


def countersunk_hole(
    index: int,
    centre: tuple[float, float],
    bottom_z: float = 0.0,
    guard_near: float | None = None,
) -> Hole:
    """Countersunk M2 x 10 hole from `bottom_z` upward; head still seats at z = COUNTERSINK_RECESS."""
    sink, clear = cnc.COUNTERSINK_DIAMETER / 2, cnc.SCREW_CLEARANCE / 2
    seat = sink - clear
    recess_len = (cnc.COUNTERSINK_RECESS - bottom_z) + OVER
    rest = cnc.PCB.bottom_z - cnc.COUNTERSINK_RECESS - seat + OVER
    profile = ((sink, sink, recess_len), (sink, clear, seat), (clear, clear, rest + OVER))
    near = OVER if guard_near is None else guard_near
    return Hole(
        name=f"M2 countersunk {index + 1}",
        mouth=(centre[0], centre[1], bottom_z - OVER),
        axis=(0, 0, 1),
        cut=profile,
        metal=profile,
        guard=(near, cnc.PCB.bottom_z - bottom_z + OVER),
    )


def set_screw_hole(centre: tuple[float, float], diameter: float = cnc.KNOB_DIAMETER) -> Hole:
    flat = cnc.EC11_SHAFT[1] - cnc.EC11_SHAFT[0] / 2 + cnc.KNOB_BORE_CLEARANCE
    length = diameter / 2 + 1.5
    return Hole(
        name="M3 set screw",
        mouth=(centre[0], centre[1], set_screw_z()),
        axis=(1, 0, 0),
        cut=((cnc.M3_TAP_DRILL / 2, cnc.M3_TAP_DRILL / 2, length),),
        metal=((cnc.M3_MAJOR / 2, cnc.M3_MAJOR / 2, length),),
        guard=(flat + 0.1, diameter / 2 - 0.6),
    )


def standard_light_channel(
    outline_grow: float,
    shadow_inset: float,
    front_depth: float,
    strip_length: float = cnc.STRIP_LENGTH,
    strip_ear: float = cnc.STRIP_EAR,
) -> Part:
    """Open-top front light channel in the base wall facing the bottom-mounted SK6812 SIDE-A LEDs."""
    half_front = strip_length / 2 + cnc.STRIP_FIT
    half_back = half_front + strip_ear
    front_y = -outline_grow + shadow_inset
    shoulder = front_y + front_depth - cnc.STRIP_FIT
    x = strip_centre_x()
    z = (cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT, cnc.CASE.joint_z + OVER)
    front = box((x - half_front, x + half_front), (-outline_grow - 1.5, shoulder + OVER), z)
    back = box((x - half_back, x + half_back), (shoulder, -cnc.CASE.pcb_clearance + 0.1), z)
    channel = front + back
    corners = [
        edge
        for edge in channel.edges().filter_by(Axis.Z)
        if abs(edge.center().Y - shoulder) < 1e-6 and abs(abs(edge.center().X - x) - half_back) < 1e-6
    ]
    return fillet(corners, cnc.STRIP_CORNER_RADIUS)


def standard_light_strip(
    outline_grow: float,
    shadow_inset: float,
    front_depth: float,
    strip_length: float = cnc.STRIP_LENGTH,
    strip_ear: float = cnc.STRIP_EAR,
) -> Part:
    x = strip_centre_x()
    front = -outline_grow + shadow_inset
    ears = front + front_depth
    back = -cnc.STRIP_BACK_GAP
    half_front, half_back = strip_length / 2, strip_length / 2 + strip_ear
    relief = cnc.STRIP_CORNER_RADIUS + 0.1
    half_outline = [
        (half_front, front),
        (half_front, ears),
        (half_back - relief, ears),
        (half_back, ears + relief),
        (half_back, back),
    ]
    points = [(x + px, py) for px, py in half_outline] + [(x - px, py) for px, py in reversed(half_outline)]
    floor_z = cnc.CASE.joint_z - cnc.SHADOW_GAP_HEIGHT
    return Pos(0, 0, floor_z) * extrude(Polygon(*points, align=None), cnc.STRIP_THICKNESS)


def standard_lens() -> Part:
    size = (
        cnc.OLED_ACTIVE[0] + 2 * (cnc.WINDOW_MARGIN + cnc.LENS_LEDGE - cnc.LENS_FIT),
        cnc.OLED_ACTIVE[1] + 2 * (cnc.WINDOW_MARGIN + cnc.LENS_LEDGE - cnc.LENS_FIT),
    )
    profile = rounded(tuple(cnc.PCB.oled_window_centre), size, cnc.LENS_RADIUS - cnc.LENS_FIT)
    return slab(profile, (cnc.CASE.top_z - cnc.LENS_DEPTH, cnc.CASE.top_z))


def fluted_ring(
    centre: tuple[float, float],
    diameter: float,
    count: int,
    radius: float,
    depth: float,
    z_range: tuple[float, float],
) -> Part:
    reach = diameter / 2 + radius - depth
    flutes = Part()
    for index in range(count):
        angle = radians(360 * (index + 0.5) / count)
        spot = (centre[0] + reach * cos(angle), centre[1] + reach * sin(angle))
        flutes += cylinder(spot, 2 * radius, z_range)
    return flutes


def knob_bore_cutters(centre: tuple[float, float], bottom: float) -> dict[str, Part]:
    return {
        "counterbore": cylinder(centre, cnc.KNOB_COUNTERBORE, (bottom - OVER, knob_counterbore_top())),
        "d bore": slab(
            Pos(*centre) * d_profile(cnc.KNOB_BORE_CLEARANCE),
            (knob_counterbore_top() - OVER, knob_bore_end()),
        ),
    }


def add_standoffs(body: Part, diameter: float = cnc.STANDOFF_DIAMETER) -> Part:
    for x, y in cnc.PCB.holes:
        body += cylinder((x, y), diameter, (cnc.CASE.joint_z, cnc.PLATE_UNDER))
    return body


def add_base_bosses(body: Part, floor_z: float = cnc.FLOOR, diameter: float = cnc.BASE_BOSS_DIAMETER) -> Part:
    for x, y in cnc.PCB.holes:
        body += cylinder((x, y), diameter, (floor_z, cnc.PCB.bottom_z))
    return body


def cavity_cut() -> Part:
    return slab(pcb_outline(cnc.CASE.pcb_clearance), (cnc.CASE.joint_z - OVER, cnc.PLATE_UNDER))


def base_pocket_cut(floor_z: float = cnc.FLOOR) -> Part:
    return slab(pcb_outline(cnc.CASE.pcb_clearance), (floor_z, cnc.CASE.joint_z + OVER))


def pinhole_cuts(bottom_z: float) -> dict[str, Part]:
    """Underside access pinholes for the Rev 1 PCB's BOOT and RESET switches."""
    return {
        "boot pinhole": cylinder(BOOT_BUTTON, PINHOLE_DIAMETER, (bottom_z - OVER, cnc.FLOOR + OVER)),
        "reset pinhole": cylinder(RESET_BUTTON, PINHOLE_DIAMETER, (bottom_z - OVER, cnc.FLOOR + OVER)),
    }


def octagonal_outline(grow: float, corner_bevel: float) -> Sketch:
    """PCB rectangle grown by `grow` with crisp 45-degree chamfered corners."""
    x0, x1 = -grow, cnc.PCB.width + grow
    y0, y1 = -grow, cnc.PCB.depth + grow
    b = corner_bevel
    points = [
        (x0 + b, y0),
        (x1 - b, y0),
        (x1, y0 + b),
        (x1, y1 - b),
        (x1 - b, y1),
        (x0 + b, y1),
        (x0, y1 - b),
        (x0, y0 + b),
    ]
    return Sketch() + Polygon(*points, align=None)
