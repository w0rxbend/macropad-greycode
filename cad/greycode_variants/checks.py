"""Automated geometric, clash, clearance, wall, feature-gap, and screw-hole checks for case variants."""

from math import cos, radians, sin

from build123d import Part, Pos

from greycode_case import checks as cnc_checks
from greycode_case import measure, reference
from greycode_case import spec as cnc
from greycode_case.assembly import CASE_PARTS, MOVING
from greycode_case.parts import Built, MACHINED, strip_centre_x
from greycode_case.shapes import Hole, box

from . import signature


def variant_assembly(variant, pressed: bool = False) -> dict[str, Part]:
    solids = dict(variant.case_parts())
    if pressed:
        solids["knob"] = Pos(0, 0, -cnc.EC11_PUSH) * solids["knob"]
    return solids | reference.static_parts() | reference.moving_parts(pressed)


def run_all(variant) -> dict:
    meta = variant.META
    built = variant.built_parts()
    solids = variant.case_parts()
    rest = variant_assembly(variant, pressed=False)
    pressed = variant_assembly(variant, pressed=True)
    return {
        "variant": meta.key,
        "title": meta.title,
        "soundness": [{"part": name, **measure.soundness(solids[name])} for name in CASE_PARTS]
        + [{"part": name, **measure.soundness(part)} for name, part in rest.items() if name not in solids],
        "interference": _interference(rest, pressed),
        "clearances": _clearances(variant, rest, pressed),
        "walls": [_wall(name, built[name].solid, meta.min_wall) for name in MACHINED],
        "feature_gaps": [_feature_gap(name, built[name], meta.min_wall) for name in MACHINED],
        "screw_holes": [
            _hole(name, built[name].solid, hole, meta.min_hole_metal)
            for name in MACHINED
            for hole in built[name].holes
        ],
    }


def _interference(rest: dict[str, Part], pressed: dict[str, Part]) -> list[dict]:
    rest_pairs, rest_clashes = measure.clashes(rest)
    pressed_pairs, pressed_clashes = measure.clashes(pressed, only=MOVING)
    return [
        {"state": "at rest", "pairs": rest_pairs, "clashes": rest_clashes},
        {"state": "keys and knob pressed (moving parts only)", "pairs": pressed_pairs, "clashes": pressed_clashes},
    ]


def _row(name: str, value: float, minimum: float) -> dict:
    return {"name": name, "value_mm": round(value, 3), "minimum_mm": minimum, "ok": value >= minimum - 1e-6}


def _plug_above_table(plug: Part, tilt_deg: float, pivot_y: float) -> float:
    """Minimum perpendicular distance from the USB plug overmold bounding box to the resting table plane."""
    bb = plug.bounding_box()
    if tilt_deg == 0.0:
        return float(bb.min.Z)
    rad = radians(tilt_deg)
    # Table plane: z * cos(a) + (y - pivot_y) * sin(a) = 0; check worst corners of plug bbox
    corners = [(y, bb.min.Z) for y in (bb.min.Y, bb.max.Y)]
    return min(z * cos(rad) + (y - pivot_y) * sin(rad) for y, z in corners)


def _clearances(variant, rest: dict[str, Part], pressed: dict[str, Part]) -> list[dict]:
    meta = variant.META
    caps = [name for name in rest if name.startswith("keycap")]
    sockets = [name for name in rest if name.startswith("socket")]
    edge_leds = [name for name in rest if name.startswith("edge led")]
    strip_box = rest["light strip"].bounding_box()
    led_boxes = [rest[name].bounding_box() for name in edge_leds]
    led_z_margin = min(
        min(lb.min.Z - strip_box.min.Z for lb in led_boxes),
        min(strip_box.max.Z - lb.max.Z for lb in led_boxes),
    )
    led_x_margin = min(
        min(lb.min.X - (strip_centre_x() - meta.front_aperture_half_x) for lb in led_boxes),
        min((strip_centre_x() + meta.front_aperture_half_x) - lb.max.X for lb in led_boxes),
    )
    thread_end = cnc.PCB_TOP + cnc.M2_THREAD_DEPTH
    wall_y = cnc.PCB.depth + cnc.CASE.pcb_clearance
    in_wall = rest["usb plug"] & box((0.0, cnc.PCB.width), (wall_y, wall_y + 100.0), (-30.0, 100.0))
    return [
        _row(
            "keycaps at rest to top shell",
            min(measure.clearance(rest[c], rest["top"]) for c in caps),
            cnc_checks.MIN_KEYCAP_CLEARANCE,
        ),
        _row(
            "keycaps pressed to top shell",
            min(measure.clearance(pressed[c], pressed["top"]) for c in caps),
            cnc_checks.MIN_KEYCAP_CLEARANCE,
        ),
        _row(
            "knob pressed to top shell",
            measure.clearance(pressed["knob"], pressed["top"]),
            cnc_checks.MIN_KNOB_CLEARANCE,
        ),
        _row(
            "hot-swap sockets to base",
            min(measure.clearance(rest[s], rest["base"]) for s in sockets),
            cnc_checks.MIN_SOCKET_CLEARANCE,
        ),
        _row(
            "side LEDs to base",
            min(measure.clearance(rest[led], rest["base"]) for led in edge_leds),
            cnc_checks.MIN_EDGE_LED_CLEARANCE,
        ),
        _row(
            "side LEDs to light strip",
            min(measure.clearance(rest[led], rest["light strip"]) for led in edge_leds),
            cnc_checks.MIN_EDGE_LED_CLEARANCE,
        ),
        _row("side LEDs within light strip Z span", led_z_margin, 0.0),
        _row("side LEDs within light strip front aperture X span", led_x_margin, 0.0),
        _row(
            "USB plug overmold to top shell",
            measure.clearance(rest["usb plug"], rest["top"]),
            cnc_checks.MIN_PLUG_CLEARANCE,
        ),
        _row(
            "USB plug overmold to base",
            measure.clearance(rest["usb plug"], rest["base"]),
            cnc_checks.MIN_PLUG_CLEARANCE,
        ),
        _row(
            "USB plug overmold above table plane (feet excluded)",
            _plug_above_table(rest["usb plug"], meta.tilt_deg, meta.tilt_pivot_y),
            0.0,
        ),
        _row(
            "USB plug overmold in the opening (radial, inside the back wall)",
            min(measure.clearance(in_wall, rest[shell]) for shell in ("top", "base")),
            cnc_checks.MIN_PLUG_CLEARANCE,
        ),
        _row(
            "standoff and base boss inside pcb.hole_keepout_diameter (radial margin)",
            (cnc.PCB.hole_keepout_diameter - max(cnc.STANDOFF_DIAMETER, cnc.BASE_BOSS_DIAMETER)) / 2,
            0.0,
        ),
        _row("M2 screw tip below end of thread", thread_end - reference.screw_tip(), cnc_checks.MIN_THREAD_MARGIN),
        _row("M2 thread engagement in standoff", reference.screw_tip() - cnc.PCB_TOP, cnc_checks.MIN_ENGAGEMENT),
        _row(
            "Oleksandr B signature clearance to holes, feet, pinholes & rim",
            signature.signature_clearance(variant),
            signature.MIN_SIGNATURE_CLEARANCE,
        ),
        _row(
            "Oleksandr B signature laser stroke width",
            signature.LINE_WIDTH,
            signature.MIN_LASER_LINE,
        ),
    ]


def _wall(name: str, solid: Part, minimum: float) -> dict:
    found = measure.thinnest_wall(solid, {})
    return {"part": name, **found, "minimum_mm": minimum, "ok": found["thinnest_mm"] >= minimum - 1e-6}


def _feature_gap(name: str, built: Built, minimum: float) -> dict:
    envelopes = {f"{hole.name} envelope": hole.body(metal=True) for hole in built.holes}
    gaps = measure.feature_gaps(built.cutters | envelopes)
    if not gaps:
        return {"part": name, "between": [], "metal_mm": None, "minimum_mm": minimum, "ok": True, "next": []}
    ok = gaps[0]["metal_mm"] >= minimum - 1e-6
    return {"part": name, **gaps[0], "minimum_mm": minimum, "ok": ok, "next": gaps[1:4]}


def _hole(name: str, solid: Part, hole: Hole, minimum: float) -> dict:
    metal = measure.hole_metal(solid, hole)
    return {
        "part": name,
        "hole": hole.name,
        "metal_mm": round(metal, 3),
        "minimum_mm": minimum,
        "ok": metal >= minimum - 1e-6,
    }


def failures(report: dict) -> list[str]:
    problems = [f"{row['part']} is not one valid closed solid" for row in report["soundness"] if not row["ok"]]
    for state in report["interference"]:
        problems += [
            f"clash ({state['state']}): {' / '.join(c['parts'])} {c['volume_mm3']} mm^3" for c in state["clashes"]
        ]
    problems += [
        f"{row['name']}: {row['value_mm']} mm < {row['minimum_mm']}" for row in report["clearances"] if not row["ok"]
    ]
    problems += [
        f"{row['part']} wall {row['thinnest_mm']} mm at {row['at']}" for row in report["walls"] if not row["ok"]
    ]
    problems += [
        f"{row['part']} metal between {' and '.join(row['between'])}: {row['metal_mm']} mm"
        for row in report["feature_gaps"]
        if not row["ok"]
    ]
    problems += [
        f"{row['part']} {row['hole']}: {row['metal_mm']} mm of metal" for row in report["screw_holes"] if not row["ok"]
    ]
    return problems


def summary(report: dict) -> str:
    sound = report["soundness"]
    lines = [
        f"variant: {report['variant']} — {report['title']}",
        f"soundness: {sum(r['ok'] for r in sound)} of {len(sound)} parts are one valid closed solid",
    ]
    lines += [
        f"interference ({r['state']}): {r['pairs']} pairs, {len(r['clashes'])} clashes" for r in report["interference"]
    ]
    lines += [f"  {r['name']}: {r['value_mm']} mm (min {r['minimum_mm']})" for r in report["clearances"]]
    lines += [
        f"wall {r['part']}: thinnest {r['thinnest_mm']} mm at {r['at']} ({r['samples']} samples, min {r['minimum_mm']})"
        for r in report["walls"]
    ]
    lines += [
        f"metal between cuts {r['part']}: {r['metal_mm']} mm, {' / '.join(r['between'])} (min {r['minimum_mm']})"
        for r in report["feature_gaps"]
        if r["between"]
    ]
    for part in MACHINED:
        mine = [row for row in report["screw_holes"] if row["part"] == part]
        if mine:
            least = min(mine, key=lambda row: row["metal_mm"])
            lines.append(
                f"screw holes {part}: {len(mine)}, least metal {least['metal_mm']} mm "
                f"({least['hole']}, min {least['minimum_mm']})"
            )
    return "\n".join(lines)
