"""Reference parts of the printed variant: the CNC envelopes (greycode_case.reference), with the seven
machine screws replaced by thread-forming screws. For checks and pictures only.
"""

from build123d import Cone, Part, Pos

from greycode_case import reference as cnc_reference
from greycode_case import spec as cnc
from greycode_case.shapes import MIN_ALIGN, cylinder

from .spec import FASTENERS, PCB, head_rim, screw_seat

THREAD_ENVELOPE = FASTENERS.pilot_diameter - 0.05  # drawn just inside the pilot, so the formed thread is not a clash
MIN_RIM = 1e-6  # a head whose cone runs out to its full diameter has no rim to draw


def screw(centre: tuple[float, float]) -> Part:
    """Countersunk thread-forming screw seated in the base: rim and 90 degree cone, shank through
    boss and PCB, thread in the standoff. Drawn SCREW_HEAD_GAP short of its seat, as the CNC screw."""
    seat = screw_seat(FASTENERS.head_height, FASTENERS.point_length)
    head_face, rim = seat.head_face - cnc.SCREW_HEAD_GAP, head_rim(FASTENERS.head_height)
    head, thread = FASTENERS.head_diameter / 2, FASTENERS.thread_diameter / 2
    cone = Pos(centre[0], centre[1], head_face + rim) * Cone(head, thread, head - thread, align=MIN_ALIGN)
    solid = cone + cylinder(centre, FASTENERS.thread_diameter, (head_face + rim + head - thread, cnc.PCB_TOP))
    solid += cylinder(centre, THREAD_ENVELOPE, (cnc.PCB_TOP, seat.tip - cnc.SCREW_HEAD_GAP))
    if rim > MIN_RIM:
        solid += cylinder(centre, FASTENERS.head_diameter, (head_face, head_face + rim))
    return solid


def static_parts() -> dict[str, Part]:
    parts = cnc_reference.static_parts()
    for index, centre in enumerate(PCB.holes):
        parts[f"screw {index + 1}"] = screw(centre)
    return parts
