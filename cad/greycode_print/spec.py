"""Numbers of the printed variant. print.toml holds what differs from the CNC case; the PCB contract
(board.toml) and every bought part's size come from greycode_case.spec and are not repeated here.

Coordinates and units match greycode_case.spec.
"""

import tomllib
from pathlib import Path
from types import SimpleNamespace

from greycode_case import spec as cnc
from greycode_case.assembly import CASE_PARTS

PRINT_TOML = Path(__file__).resolve().parent / "print.toml"
BED_FACES = ("top", "bottom")  # parts.<name>.bed_face; "top" turns the part over
PCB, CASE = cnc.PCB, cnc.CASE


def _load() -> SimpleNamespace:
    numbers = tomllib.loads(PRINT_TOML.read_text())
    parts = numbers.get("parts", {})
    for name in CASE_PARTS:
        if name not in parts:
            raise ValueError(f"print.toml: [parts.{name!r}] is missing")
        if parts[name]["bed_face"] not in BED_FACES:
            raise ValueError(f"print.toml: parts.{name!r}.bed_face must be one of {list(BED_FACES)}")
    screw = numbers["fasteners"]
    cone = (screw["head_diameter"] - screw["thread_diameter"]) / 2
    if min(screw["head_height"], *screw["head_height_range"]) < cone - 1e-9:
        raise ValueError(
            f"print.toml: a {screw['head_diameter']} head has a cone {cone} high; no head height may be less"
        )
    return SimpleNamespace(
        printing=SimpleNamespace(**numbers["printing"]),
        limits=SimpleNamespace(**numbers["limits"]),
        shell=SimpleNamespace(**numbers["shell"]),
        fit=SimpleNamespace(**numbers["fit"]),
        fasteners=SimpleNamespace(**numbers["fasteners"]),
        parts={name: SimpleNamespace(**parts[name]) for name in CASE_PARTS},
        off_grid=[SimpleNamespace(**face) for face in numbers.get("off_grid", [])],
    )


_NUMBERS = _load()
PRINTING, LIMITS, SHELL, FIT = _NUMBERS.printing, _NUMBERS.limits, _NUMBERS.shell, _NUMBERS.fit
FASTENERS, PARTS, OFF_GRID = _NUMBERS.fasteners, _NUMBERS.parts, _NUMBERS.off_grid

# ---- Limits in millimetres (rounded: 3 x 0.4 is not 1.2 in floating point) ---------------------------
MIN_WALL = round(LIMITS.min_wall_lines * PRINTING.line_width, 6)
MIN_SKIN = round(LIMITS.min_skin_layers * PRINTING.layer_height, 6)
MIN_THREAD_WALL = round(LIMITS.min_thread_wall_lines * PRINTING.line_width, 6)

# ---- Sizes that follow from a print fit --------------------------------------------------------------
SWITCH_CUTOUT = cnc.SWITCH_CUTOUT + 2 * FIT.switch_cutout
USB_OPENING = (cnc.USB_OPENING[0] + 2 * FIT.usb_opening, cnc.USB_OPENING[1] + 2 * FIT.usb_opening)
SHADOW_GAP_HEIGHT = cnc.STRIP_THICKNESS + FIT.strip  # equals the light channel's height, as in the CNC case
LENS_THICKNESS = cnc.LENS_DEPTH  # the CNC recess is exactly one lens deep
LENS_FLOOR = CASE.top_z - LENS_THICKNESS - FIT.lens_seat
PILOT_END = cnc.PCB_TOP + FASTENERS.pilot_depth
SET_SCREW_MAJOR = cnc.M3_MAJOR
# Case z of the horizontal faces something else sits on. They must print on a layer boundary.
FIT_FACES = {
    "top": {"plate top": CASE.plate_top_z, "joint": CASE.joint_z},
    "base": {
        "floor": SHELL.floor,
        "light channel floor": round(CASE.joint_z - SHADOW_GAP_HEIGHT, 6),
        "PCB seat": PCB.bottom_z,
        "joint": CASE.joint_z,
    },
}


def head_rim(head_height: float) -> float:
    """Height of the cylinder between a countersunk head's flat face and its 90 degree cone."""
    return head_height - (FASTENERS.head_diameter - FASTENERS.thread_diameter) / 2


def screw_seat(head_height: float, point_length: float) -> SimpleNamespace:
    """Where a screw with this head height ends up once its cone sits on the base's 90 degree seat,
    and how much of it is full thread behind a point `point_length` long.
    Both cones are 45 degrees, so the head's cone meets the thread diameter where the seat's would:
    `cone_end` above the underside. The head face is one head height below that, whatever the head's
    diameter."""
    cone_end = FASTENERS.counterbore_recess + (FASTENERS.counterbore_diameter - FASTENERS.thread_diameter) / 2
    head_face = cone_end - head_height
    tip = head_face + FASTENERS.screw_length
    engagement = tip - cnc.PCB_TOP
    return SimpleNamespace(
        head_face=head_face,
        tip=tip,
        engagement=engagement,
        full_thread=engagement - point_length,
        tip_margin=PILOT_END - tip,
    )
