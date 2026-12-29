"""The printed parts in their assembled position, parallel to greycode_case.parts: top shell, base,
knob and lens with the print fits; the light strip is the CNC solid unchanged.

A builder is written again here only where the CNC one bakes in a value the print needs different.
"""

from functools import cache
from math import cos, radians, sin

from build123d import Axis, Part, Plane, Pos, Rectangle, Sketch, SlotOverall, chamfer, extrude, fillet

from greycode_case import spec as cnc
from greycode_case.parts import (
    Built,
    case_outline,
    d_profile,
    flute_band,
    foot_centres,
    knob_bore_end,
    knob_counterbore_top,
    light_strip as cnc_light_strip,
    set_screw_z,
    strip_centre_x,
    strip_ear_y,
)
from greycode_case.shapes import Hole, box, cylinder, pcb_outline, rounded, slab

from .spec import (
    CASE,
    FASTENERS,
    FIT,
    LENS_FLOOR,
    LENS_THICKNESS,
    PCB,
    SET_SCREW_MAJOR,
    SHADOW_GAP_HEIGHT,
    SHELL,
    SWITCH_CUTOUT,
    USB_OPENING,
)

OVER = cnc.CUT_OVERSHOOT
ABOVE = CASE.top_z + 1.0


def _cut_all(body: Part, cutters: dict[str, Part]) -> Part:
    for cutter in cutters.values():
        body -= cutter
    return body


def _drill(body: Part, holes: list[Hole]) -> Part:
    for hole in holes:
        body -= hole.body()
    return body


# ---- Top shell -------------------------------------------------------------------------------------


def top_shell() -> Built:
    body = slab(case_outline(), (CASE.joint_z, CASE.top_z))
    body = chamfer(body.edges().group_by(Axis.Z)[-1], cnc.TOP_CHAMFER)
    below = {
        "cavity": slab(pcb_outline(CASE.pcb_clearance), (CASE.joint_z - OVER, cnc.PLATE_UNDER)),
    }
    body = _cut_all(body, below)
    for x, y in PCB.holes:
        body += cylinder((x, y), FASTENERS.standoff_diameter, (CASE.joint_z, cnc.PLATE_UNDER))
    well = (cnc.WELL_SIZE, cnc.WELL_SIZE)
    cutters = {
        "key well": slab(rounded(cnc.KEY_GRID_CENTRE, well, cnc.WELL_RADIUS), (CASE.plate_top_z, ABOVE)),
        **{f"switch {index + 1}": _switch_cutout(centre) for index, centre in enumerate(cnc.key_centres())},
        **_oled_cuts(),
        **_encoder_cuts(),
        "usb opening": usb_opening(),
    }
    holes = [_pilot_hole(index, centre) for index, centre in enumerate(PCB.holes)]
    body = _drill(_cut_all(body, cutters), holes)
    return Built(_relieve_bed_mouths(body), below | cutters, holes)


def _relieve_bed_mouths(body: Part) -> Part:
    """A small chamfer on every opening in the top face (key well, lens recess, bushing hole). That
    face lies on the bed: the first layer spreads and would narrow each mouth."""
    bed_face = body.faces().sort_by(Axis.Z)[-1]
    mouths = [edge for wire in bed_face.inner_wires() for edge in wire.edges()]
    return chamfer(mouths, SHELL.bed_edge_chamfer)


def _switch_cutout(centre: tuple[float, float]) -> Part:
    """Square, no dog-bones: a nozzle prints the corner an end mill cannot cut."""
    profile = Pos(*centre) * Rectangle(SWITCH_CUTOUT, SWITCH_CUTOUT)
    return slab(profile, (cnc.PLATE_UNDER - OVER, CASE.plate_top_z + OVER))


def _oled_cuts() -> dict[str, Part]:
    """As the CNC cuts; only the lens recess is deeper (LENS_FLOOR), so the window ledge is thinner."""
    stack = cnc.oled_stack()
    grow = cnc.pocket_grow(cnc.OLED_POCKET_RADIUS, cnc.OLED_POCKET_SIDE_CLEARANCE)
    module, window = tuple(PCB.oled_module_centre), tuple(PCB.oled_window_centre)
    window_size = (cnc.OLED_ACTIVE[0] + 2 * cnc.WINDOW_MARGIN, cnc.OLED_ACTIVE[1] + 2 * cnc.WINDOW_MARGIN)
    lens_size = (window_size[0] + 2 * cnc.LENS_LEDGE, window_size[1] + 2 * cnc.LENS_LEDGE)
    board, glass = cnc.OLED_BOARD, cnc.OLED_GLASS
    return {
        "oled board pocket": slab(
            rounded(module, (board[0] + 2 * grow, board[1] + 2 * grow), cnc.OLED_POCKET_RADIUS),
            (cnc.PLATE_UNDER - OVER, stack.board_ceiling),
        ),
        "oled glass pocket": slab(
            rounded(window, (glass[0] + 2 * grow, glass[1] + 2 * grow), cnc.OLED_POCKET_RADIUS),
            (cnc.PLATE_UNDER - OVER, stack.glass_ceiling),
        ),
        "oled window": slab(
            rounded(window, window_size, cnc.WINDOW_RADIUS), (stack.glass_ceiling - OVER, LENS_FLOOR + OVER)
        ),
        "lens recess": slab(rounded(window, lens_size, cnc.LENS_RADIUS), (LENS_FLOOR, ABOVE)),
    }


def _encoder_cuts() -> dict[str, Part]:
    grow = cnc.pocket_grow(cnc.EC11_POCKET_RADIUS, cnc.EC11_POCKET_SIDE_CLEARANCE)
    knob = tuple(PCB.knob)
    body = cnc.EC11_BODY
    pocket_top = cnc.PCB_TOP + body[2] + cnc.EC11_POCKET_TOP_CLEARANCE
    return {
        "encoder pocket": slab(
            rounded(knob, (body[0] + 2 * grow, body[1] + 2 * grow), cnc.EC11_POCKET_RADIUS),
            (cnc.PLATE_UNDER - OVER, pocket_top),
        ),
        "bushing hole": cylinder(knob, FIT.bushing_hole, (pocket_top - OVER, ABOVE)),
    }


def _light_channel() -> Part:
    """Open-top channel in the base front wall with print fit round the strip, directly facing the
    bottom-mounted SK6812 SIDE-A edge LEDs. Printed underside down, it opens upward: zero overhang."""
    half_front = cnc.STRIP_LENGTH / 2 + FIT.strip
    half_back = half_front + cnc.STRIP_EAR
    shoulder = strip_ear_y() - FIT.strip
    x = strip_centre_x()
    z = (CASE.joint_z - SHADOW_GAP_HEIGHT, CASE.joint_z + OVER)
    front = box((x - half_front, x + half_front), (-cnc.OUTLINE_GROW - 1.0, shoulder + OVER), z)
    back = box((x - half_back, x + half_back), (shoulder, -CASE.pcb_clearance + 0.1), z)
    channel = front + back
    corners = [
        edge
        for edge in channel.edges().filter_by(Axis.Z)
        if abs(edge.center().Y - shoulder) < 1e-6 and abs(abs(edge.center().X - x) - half_back) < 1e-6
    ]
    return fillet(corners, cnc.STRIP_CORNER_RADIUS)


def usb_opening() -> Part:
    """As the CNC opening, grown by the print fit on every side."""
    start = PCB.depth + CASE.pcb_clearance - OVER
    plane = Plane(origin=(PCB.usb_x, start, cnc.usb_centre_z()), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(plane * SlotOverall(*USB_OPENING), CASE.wall + 2 * OVER + 1.0)


def _pilot_hole(index: int, centre: tuple[float, float]) -> Hole:
    """Blind, flat-bottomed pilot from below into a standoff; the screw forms the thread. The plastic
    envelope is the thread's major diameter. The guard ends at the pilot end: the skin above it is
    judged on its own."""
    pilot, thread = FASTENERS.pilot_diameter / 2, FASTENERS.thread_diameter / 2
    depth = FASTENERS.pilot_depth + OVER
    return Hole(
        name=f"M2 pilot {index + 1}",
        mouth=(centre[0], centre[1], CASE.joint_z - OVER),
        axis=(0, 0, 1),
        cut=((pilot, pilot, depth),),
        metal=((thread, thread, depth),),
        guard=(OVER, depth),
    )


# ---- Base ------------------------------------------------------------------------------------------


def base() -> Built:
    body = slab(case_outline(), (0.0, CASE.joint_z))
    body = chamfer(body.edges().group_by(Axis.Z)[0], cnc.BOTTOM_CHAMFER)
    pocket = {
        "shadow gap": slab(
            case_outline(1.0) - case_outline(-cnc.SHADOW_GAP_INSET),
            (CASE.joint_z - SHADOW_GAP_HEIGHT, CASE.joint_z + OVER),
        ),
        "interior pocket": slab(pcb_outline(CASE.pcb_clearance), (SHELL.floor, CASE.joint_z + OVER)),
    }
    body = _cut_all(body, pocket)
    for x, y in PCB.holes:
        body += cylinder((x, y), cnc.BASE_BOSS_DIAMETER, (SHELL.floor, PCB.bottom_z))
    cutters = {
        **{
            f"foot {index + 1}": cylinder(centre, cnc.FOOT_DIAMETER, (-OVER, cnc.FOOT_DEPTH))
            for index, centre in enumerate(foot_centres())
        },
        "light channel": _light_channel(),
        "usb opening": usb_opening(),
    }
    holes = [_countersunk_hole(index, centre) for index, centre in enumerate(PCB.holes)]
    return Built(_drill(_cut_all(body, cutters), holes), pocket | cutters, holes)


def _countersunk_hole(index: int, centre: tuple[float, float]) -> Hole:
    """From the underside: a counterbore one first layer deep, the 90 degree seat, then the clearance
    hole up through the boss. Printed underside down the seat is a 45 degree cone: no support."""
    sink, clear = FASTENERS.counterbore_diameter / 2, FASTENERS.clearance_hole / 2
    seat = sink - clear
    rest = PCB.bottom_z - FASTENERS.counterbore_recess - seat + OVER
    profile = ((sink, sink, FASTENERS.counterbore_recess + OVER), (sink, clear, seat), (clear, clear, rest + OVER))
    return Hole(
        name=f"M2 countersunk {index + 1}",
        mouth=(centre[0], centre[1], -OVER),
        axis=(0, 0, 1),
        cut=profile,
        metal=profile,
        guard=(OVER, PCB.bottom_z + OVER),
    )


# ---- Knob ------------------------------------------------------------------------------------------


def knob() -> Built:
    """The CNC knob with a looser D-bore and a pilot the M3 grub screw forms its own thread in. The
    grub screw and the fluted band stay where the CNC knob has them."""
    centre, bottom, top = tuple(PCB.knob), cnc.knob_bottom(), cnc.knob_top()
    body = cylinder(centre, cnc.KNOB_DIAMETER, (bottom, top))
    body = chamfer(body.edges().group_by(Axis.Z)[0], cnc.KNOB_CHAMFERS[0])
    body = chamfer(body.edges().group_by(Axis.Z)[-1], cnc.KNOB_CHAMFERS[1])
    bore = (knob_counterbore_top() - OVER, knob_bore_end())
    cutters = {
        "counterbore": cylinder(centre, cnc.KNOB_COUNTERBORE, (bottom - OVER, knob_counterbore_top())),
        "d bore": slab(Pos(*centre) * d_profile(FIT.knob_bore), bore),
        "flutes": _flutes(centre),
    }
    holes = [_set_screw_hole(centre)]
    return Built(_drill(_cut_all(body, cutters), holes), cutters, holes)


def _flutes(centre: tuple[float, float]) -> Part:
    """All flutes as one cut (separate solids), so the plastic-between-cuts check sees them."""
    reach = cnc.KNOB_DIAMETER / 2 + cnc.KNOB_FLUTE_RADIUS - cnc.KNOB_FLUTE_DEPTH
    low, high = flute_band()
    flutes = Part()
    for index in range(cnc.KNOB_FLUTES):
        angle = radians(360 * (index + 0.5) / cnc.KNOB_FLUTES)
        spot = (centre[0] + reach * cos(angle), centre[1] + reach * sin(angle))
        flutes += cylinder(spot, 2 * cnc.KNOB_FLUTE_RADIUS, (low, high))
    return flutes


def _set_screw_hole(centre: tuple[float, float]) -> Hole:
    """Pilot for the M3 grub screw onto the shaft's flat, radial along +x, below the fluted band. The
    plastic envelope is the thread's major diameter."""
    flat = cnc.EC11_SHAFT[1] - cnc.EC11_SHAFT[0] / 2 + FIT.knob_bore
    length = cnc.KNOB_DIAMETER / 2 + 1.0
    pilot, thread = FASTENERS.set_screw_pilot / 2, SET_SCREW_MAJOR / 2
    return Hole(
        name="M3 set screw",
        mouth=(centre[0], centre[1], set_screw_z()),
        axis=(1, 0, 0),
        cut=((pilot, pilot, length),),
        metal=((thread, thread, length),),
        guard=(flat + 0.1, cnc.KNOB_DIAMETER / 2 - 0.6),
    )


# ---- Lens ------------------------------------------------------------------------------------------


def lens_outline() -> Sketch:
    inset = cnc.WINDOW_MARGIN + cnc.LENS_LEDGE - FIT.lens
    size = (cnc.OLED_ACTIVE[0] + 2 * inset, cnc.OLED_ACTIVE[1] + 2 * inset)
    return rounded(tuple(PCB.oled_window_centre), size, cnc.LENS_RADIUS - FIT.lens)


def light_strip() -> Part:
    """The CNC strip solid seated on the printed base's light-channel floor (FIT.strip below joint_z)."""
    return cnc_light_strip(CASE.joint_z - SHADOW_GAP_HEIGHT)


def lens() -> Part:
    """Cut from bought sheet (or printed clear), taped or glued on the ledge. It sits FIT.lens_seat
    under the top face, so sag of the supported ledge does not leave it proud."""
    return slab(lens_outline(), (LENS_FLOOR, LENS_FLOOR + LENS_THICKNESS))


@cache
def built_parts() -> dict[str, Built]:
    return {"top": top_shell(), "base": base(), "knob": knob()}


WITH_CUTS = ("top", "base", "knob")
