"""Every check on the printed case, and a self-test that feeds the print measures known-bad shapes.

Parallel to greycode_case.checks: the same measures (greycode_case.measure) on the print parts,
against the print limits, plus the measures of plate.py. `run_all()` returns the report written to
cad/exports_print/checks.json; `failures()` lists what failed. The inside-corner check of the CNC
case is left out: there is no cutter whose reach it could judge.
"""

from collections.abc import Iterable
from itertools import combinations
from math import cos, dist, pi, radians, tan
from types import SimpleNamespace

from build123d import Axis, Part, Plane, Polygon, Pos, chamfer, extrude

from greycode_case import checks as cnc_checks
from greycode_case import measure
from greycode_case import spec as cnc
from greycode_case.assembly import CASE_PARTS, MOVING
from greycode_case.parts import Built
from greycode_case.shapes import FAR, Hole, box, rounded, slab

from . import parts, plate
from .assembly import assembly, case_parts
from .spec import (
    CASE,
    FASTENERS,
    FIT_FACES,
    LIMITS,
    MIN_SKIN,
    MIN_THREAD_WALL,
    MIN_WALL,
    OFF_GRID,
    PARTS,
    PCB,
    PILOT_END,
    PRINTING,
    SET_SCREW_MAJOR,
    SHELL,
    screw_seat,
)

BED_MOUTHS = ("key well", "lens recess", "bushing hole")  # top-shell openings that lie on the bed
CROP = 0.01  # a part is cut this far from a face it rests on, so that contact is not measured
PCB_LIFT = 1.0  # the PCB is lifted this far off the bosses, so that only its side gap is measured
LENS_LIFT = 0.5  # and the lens off its ledge
STRIP_LIFT = 0.5  # and the light strip off the base channel floor (above drop-in fit so only walls count)
# What the self-test judges its shapes against, whatever print.toml says: overhang limit in degrees
# from vertical, bed and margin, first layer and layer height.
TEST_OVERHANG_LIMIT = 45.0
TEST_BED = ((180.0, 180.0), 5.0)
TEST_GRID = (0.3, 0.2)
TEST_PILOT_RATIO = (0.8, 0.9)
# Least plastic round a screw hole, by part. The standoffs are printed rings round a formed thread.
# The base holes carry no thread. The knob's thin side is the skin between the grub screw and the
# counterbore: it lies in the layer plane, where a print is strong.
HOLE_PLASTIC = {"top": MIN_THREAD_WALL, "base": MIN_WALL, "knob": MIN_SKIN}
SEAT_ROWS = (  # name, value of spec.screw_seat, least allowed
    ("screw in the standoff, point included", "engagement", LIMITS.min_engagement),
    ("full thread in the standoff", "full_thread", LIMITS.min_full_thread),
    ("screw tip below the pilot end", "tip_margin", LIMITS.min_tip_margin),
    ("screw head face above the underside", "head_face", PRINTING.layer_height),
)


def run_all() -> dict:
    built, solids = parts.built_parts(), case_parts()
    rest, pressed = assembly(pressed=False), assembly(pressed=True)
    return {
        "soundness": [{"part": name, **measure.soundness(part)} for name, part in rest.items()],
        "interference": _interference(rest, pressed),
        "clearances": _clearances(rest, pressed),
        "fits": _fits(rest, built["top"]),
        "fasteners": _fasteners(),
        "pilot_ratios": _pilot_ratios(),
        "hole_pattern": _hole_pattern(),
        "walls": [_wall(name, solids[name]) for name in CASE_PARTS],
        "feature_gaps": [_feature_gap(name, built[name]) for name in parts.WITH_CUTS],
        "screw_holes": [
            _hole(name, built[name].solid, hole, HOLE_PLASTIC[name])
            for name in parts.WITH_CUTS
            for hole in built[name].holes
        ],
        "plates": [_on_plate(name, solids[name]) for name in CASE_PARTS],
        "self_test_shared": cnc_checks.self_test(),
        "self_test": self_test(),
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


def _in_range(name: str, value: float, allowed: tuple[float, float]) -> dict:
    low, high = allowed
    return {"name": name, "value": round(value, 3), "range": [low, high], "ok": low - 1e-6 <= value <= high + 1e-6}


def _named(solids: dict[str, Part], prefix: str) -> list[Part]:
    return [part for name, part in solids.items() if name.startswith(prefix)]


def _between(part: Part, low: float, high: float) -> Part:
    """The slice of a part between two heights."""
    return part & box((-FAR, FAR), (-FAR, FAR), (low, high))


def _clearances(rest: dict[str, Part], pressed: dict[str, Part]) -> list[dict]:
    """The rows of the CNC clearance check that do not depend on its screws, on the print parts."""
    top, plug = rest["top"], rest["usb plug"]
    edge_leds = _named(rest, "edge led")
    strip_box = rest["light strip"].bounding_box()
    led_boxes = [led.bounding_box() for led in edge_leds]
    led_z_margin = min(
        min(lb.min.Z - strip_box.min.Z for lb in led_boxes),
        min(strip_box.max.Z - lb.max.Z for lb in led_boxes),
    )
    led_x_margin = min(
        min(lb.min.X - (parts.strip_centre_x() - cnc.STRIP_LENGTH / 2) for lb in led_boxes),
        min((parts.strip_centre_x() + cnc.STRIP_LENGTH / 2) - lb.max.X for lb in led_boxes),
    )
    wall_y = PCB.depth + CASE.pcb_clearance  # inner face of the back wall
    in_wall = plug & box((0.0, PCB.width), (wall_y, wall_y + 100.0), (0.0, 100.0))
    return [
        _row(
            "keycaps at rest to top shell",
            min(measure.clearance(cap, top) for cap in _named(rest, "keycap")),
            cnc_checks.MIN_KEYCAP_CLEARANCE,
        ),
        _row(
            "keycaps pressed to top shell",
            min(measure.clearance(cap, top) for cap in _named(pressed, "keycap")),
            cnc_checks.MIN_KEYCAP_CLEARANCE,
        ),
        _row(
            "knob pressed to top shell",
            measure.clearance(pressed["knob"], pressed["top"]),
            cnc_checks.MIN_KNOB_CLEARANCE,
        ),
        _row(
            "hot-swap sockets to base",
            min(measure.clearance(socket, rest["base"]) for socket in _named(rest, "socket")),
            cnc_checks.MIN_SOCKET_CLEARANCE,
        ),
        _row(
            "side LEDs to base",
            min(measure.clearance(led, rest["base"]) for led in edge_leds),
            cnc_checks.MIN_EDGE_LED_CLEARANCE,
        ),
        _row(
            "side LEDs to light strip",
            min(measure.clearance(led, rest["light strip"]) for led in edge_leds),
            cnc_checks.MIN_EDGE_LED_CLEARANCE,
        ),
        _row("side LEDs within light strip Z span", led_z_margin, 0.0),
        _row("side LEDs within light strip front aperture X span", led_x_margin, 0.0),
        _row("USB plug overmold to top shell", measure.clearance(plug, top), cnc_checks.MIN_PLUG_CLEARANCE),
        _row("USB plug overmold to base", measure.clearance(plug, rest["base"]), cnc_checks.MIN_PLUG_CLEARANCE),
        _row("USB plug overmold above the case underside (table plane, feet excluded)", plug.bounding_box().min.Z, 0.0),
        _row(
            "USB plug overmold in the opening (radial, inside the back wall)",
            min(measure.clearance(in_wall, rest[shell]) for shell in ("top", "base")),
            cnc_checks.MIN_PLUG_CLEARANCE,
        ),
        _row(
            "standoff and base boss inside pcb.hole_keepout_diameter (radial margin)",
            (PCB.hole_keepout_diameter - max(FASTENERS.standoff_diameter, cnc.BASE_BOSS_DIAMETER)) / 2,
            0.0,
        ),
    ]


def _fits(rest: dict[str, Part], top: Built) -> list[dict]:
    """The print clearances the model must carry, each measured on the solids."""
    shell = top.solid
    body_top = cnc.PCB_TOP + cnc.EC11_BODY[2]
    under_plate = _between(shell, CASE.joint_z, cnc.PLATE_UNDER - CROP)
    bed_face = plate.bed_face_of(shell, PARTS["top"].bed_face)
    drop_in = LIMITS.min_drop_in_fit
    return [
        _row(
            "lens to its recess wall (per side)", measure.clearance(Pos(0, 0, LENS_LIFT) * rest["lens"], shell), drop_in
        ),
        _row("lens top under the top face", CASE.top_z - rest["lens"].bounding_box().max.Z, PRINTING.layer_height),
        _row(
            "light strip to base channel walls (per side)",
            measure.clearance(Pos(0, 0, STRIP_LIFT) * rest["light strip"], rest["base"]),
            drop_in,
        ),
        _row("light strip top to top shell", measure.clearance(rest["light strip"], shell), drop_in),
        _row(
            "PCB edge to base pocket wall", measure.clearance(Pos(0, 0, PCB_LIFT) * rest["pcb"], rest["base"]), drop_in
        ),
        _row(
            "encoder shaft to knob bore (radial)",
            measure.clearance(rest["encoder shaft"], rest["knob"]),
            LIMITS.min_sliding_fit,
        ),
        _row(
            "bushing to its hole (radial)",
            measure.clearance(_between(rest["encoder"], body_top + CROP, FAR), shell),
            drop_in,
        ),
        _row("EC11 body to its pocket", measure.clearance(_between(rest["encoder"], 0.0, body_top), shell), drop_in),
        _row("OLED module to its pockets", measure.clearance(rest["oled module"], shell), drop_in),
        _row(
            "switch bodies to their cut-outs (per side)",
            min(
                measure.clearance(_between(switch, 0.0, CASE.plate_top_z - CROP), shell)
                for switch in _named(rest, "switch")
            ),
            LIMITS.min_switch_fit,
        ),
        _row(
            "switch bodies to standoffs and cavity wall",
            min(measure.clearance(switch, under_plate) for switch in _named(rest, "switch")),
            drop_in,
        ),
        _row(
            f"bed mouths stand back ({', '.join(BED_MOUTHS)})",
            min(plate.mouth_relief(bed_face, top.cutters[name]) for name in BED_MOUTHS),
            SHELL.bed_edge_chamfer,
        ),
    ]


def _seat_rows(head_heights: Iterable[float], point_length: float, label: str) -> list[dict]:
    """How the screw sits, at its worst over `head_heights`. Every value is linear in the head height,
    so the two ends of a range are enough."""
    seats = [screw_seat(height, point_length) for height in head_heights]
    return [_row(name + label, min(getattr(seat, value) for seat in seats), least) for name, value, least in SEAT_ROWS]


def _fasteners() -> list[dict]:
    low, high = FASTENERS.head_height_range
    thread = FASTENERS.thread_diameter
    return [
        *_seat_rows([FASTENERS.head_height], FASTENERS.point_length, ""),
        *_seat_rows([low, high], FASTENERS.point_length, f", worst for heads {low} to {high} high"),
        _row("skin above the pilot holes (key-well floor)", CASE.plate_top_z - PILOT_END, MIN_SKIN),
        _row("screw thread in the PCB hole (radial play)", (PCB.hole_diameter - thread) / 2, LIMITS.min_thread_play),
        _row(
            "screw head in its counterbore (radial)",
            (FASTENERS.counterbore_diameter - FASTENERS.head_diameter) / 2,
            LIMITS.min_drop_in_fit,
        ),
        _row("standoff diameter over twice the thread", FASTENERS.standoff_diameter - 2 * thread, 0.0),
    ]


def _pilot_ratios() -> list[dict]:
    return [
        _in_range(
            "M2 pilot to thread diameter",
            FASTENERS.pilot_diameter / FASTENERS.thread_diameter,
            LIMITS.screw_pilot_ratio,
        ),
        _in_range(
            "M3 grub-screw pilot to thread diameter",
            FASTENERS.set_screw_pilot / SET_SCREW_MAJOR,
            LIMITS.set_screw_pilot_ratio,
        ),
    ]


def _hole_pattern() -> dict:
    """Not a check: the shrink of a printed shell that uses up the screws' play in the PCB holes.
    The PCB does not shrink, the printed hole pattern does, about its middle."""
    numbered = list(enumerate(PCB.holes, start=1))
    (first, here), (second, there) = max(combinations(numbered, 2), key=lambda pair: dist(pair[0][1], pair[1][1]))
    span = dist(here, there)
    play = (PCB.hole_diameter - FASTENERS.thread_diameter) / 2
    return {
        "holes": [first, second],
        "span_mm": round(span, 2),
        "play_mm": round(play, 3),
        "shrink_percent": round(100 * 2 * play / span, 2),
    }


def _wall(name: str, solid: Part) -> dict:
    found = measure.thinnest_wall(solid, {})
    return {"part": name, **found, "minimum_mm": MIN_WALL, "ok": found["thinnest_mm"] >= MIN_WALL - 1e-6}


def _feature_gap(name: str, built: Built) -> dict:
    """Plastic between every two cuts, and between each screw's thread envelope and every cut."""
    envelopes = {f"{hole.name} envelope": hole.body(metal=True) for hole in built.holes}
    gaps = measure.feature_gaps(built.cutters | envelopes)
    if not gaps:  # every cut meets another: nothing to measure between them
        return {"part": name, "between": [], "metal_mm": None, "minimum_mm": MIN_WALL, "ok": True}
    nearest = gaps[0]
    return {"part": name, **nearest, "minimum_mm": MIN_WALL, "ok": nearest["metal_mm"] >= MIN_WALL - 1e-6}


def _hole(name: str, solid: Part, hole: Hole, minimum: float) -> dict:
    plastic = measure.hole_metal(solid, hole)
    return {
        "part": name,
        "hole": hole.name,
        "plastic_mm": round(plastic, 3),
        "minimum_mm": minimum,
        "ok": plastic >= minimum - 1e-6,
    }


def _on_plate(name: str, solid: Part) -> dict:
    """One part as it is printed: the slicer's mesh, what hangs over in it, bed fit, layer boundaries."""
    setup = PARTS[name]
    bedded, mesh = plate.on_bed(solid, setup.bed_face), plate.slicer_mesh(solid, setup.bed_face)
    hanging = plate.overhang(mesh, PRINTING.overhang_limit_deg)
    other_way = plate.overhang(plate.turned_over(mesh), PRINTING.overhang_limit_deg)
    grid = (setup.first_layer_height, PRINTING.layer_height)
    fit = {face: plate.print_height(z, solid, setup.bed_face) for face, z in FIT_FACES.get(name, {}).items()}
    accepted = [entry for entry in OFF_GRID if entry.part == name]
    return {
        "part": name,
        "volume_cm3": round(solid.volume / 1000, 2),
        "bed": plate.bed_fit(bedded, tuple(PRINTING.bed), PRINTING.bed_margin),
        "stl": plate.stl_verdict(mesh, bedded),
        "overhang": hanging
        | {
            "maximum_mm2": setup.max_overhang_mm2,
            "other_way_mm2": other_way["overhang_mm2"],
            "ok": hanging["overhang_mm2"] <= setup.max_overhang_mm2 + 1e-6,
        },
        "layers": plate.layer_verdict(list(plate.horizontal_faces(bedded)), fit, accepted, grid),
    }


def failures(report: dict) -> list[str]:
    problems = [f"{row['part']} is not one valid closed solid" for row in report["soundness"] if not row["ok"]]
    for state in report["interference"]:
        problems += [
            f"clash ({state['state']}): {' / '.join(c['parts'])} {c['volume_mm3']} mm^3" for c in state["clashes"]
        ]
    for section in ("clearances", "fits", "fasteners"):
        problems += [
            f"{row['name']}: {row['value_mm']} mm < {row['minimum_mm']}" for row in report[section] if not row["ok"]
        ]
    problems += [
        f"{row['name']}: {row['value']} outside {row['range']}" for row in report["pilot_ratios"] if not row["ok"]
    ]
    problems += [
        f"{row['part']} wall {row['thinnest_mm']} mm at {row['at']}" for row in report["walls"] if not row["ok"]
    ]
    problems += [
        f"{row['part']} plastic between {' and '.join(row['between'])}: {row['metal_mm']} mm"
        for row in report["feature_gaps"]
        if not row["ok"]
    ]
    problems += [
        f"{row['part']} {row['hole']}: {row['plastic_mm']} mm of plastic (min {row['minimum_mm']})"
        for row in report["screw_holes"]
        if not row["ok"]
    ]
    for row in report["plates"]:
        problems += _plate_problems(row)
    for section in ("self_test_shared", "self_test"):
        problems += [f"self-test: {row['name']} judged wrong" for row in report[section] if not row["ok"]]
    return problems


def _plate_problems(row: dict) -> list[str]:
    part, hanging, layers = row["part"], row["overhang"], row["layers"]
    problems = []
    if not row["bed"]["ok"]:
        problems.append(f"{part} {row['bed']['size_mm']} does not fit the bed with {PRINTING.bed_margin} mm margin")
    if not row["stl"]["ok"]:
        problems.append(f"{part} STL is not a closed mesh of the solid lying on the bed: {row['stl']}")
    if not hanging["ok"]:
        problems.append(f"{part} overhang {hanging['overhang_mm2']} mm^2 > {hanging['maximum_mm2']}")
    problems += [f"{part} fit face lands between layers: {face}" for face in layers["fit_between_layers"]]
    problems += [
        f"{part} face at print height {height} is between layers, not in print.toml" for height in layers["unnamed"]
    ]
    problems += [
        f"print.toml off_grid names a face that is not between layers: {part}, {face}" for face in layers["stale"]
    ]
    return problems


# ---- Self-test ---------------------------------------------------------------------------------------


def _block() -> Part:
    return box((0, 20), (0, 20), (0, 10))


def _pocket(wall: float) -> Part:
    """The cut for a 10 x 10 pocket with R2 corners, 6 deep from the top of the block, `wall` from its +x side."""
    return slab(rounded((20 - wall - 5.0, 10.0), (10.0, 10.0), 2.0), (4.0, 10.01))


def _relieved(relief: float) -> Part:
    """The block with that pocket, its mouth chamfered by `relief` (0: left sharp)."""
    pocketed = _block() - _pocket(5.0)
    if relief == 0:
        return pocketed
    mouth = pocketed.faces().sort_by(Axis.Z)[-1].inner_wires()[0].edges()
    return chamfer(mouth, relief)


def _piloted(distance_to_side: float) -> tuple[Part, Hole]:
    thread = FASTENERS.thread_diameter / 2
    profile = ((thread, thread, 5.0),)
    hole = Hole("test pilot", (20 - distance_to_side - thread, 10, -0.01), (0, 0, 1), profile, profile, (0.01, 5.0))
    return _block() - hole.body(), hole


def _leaning(angle: float) -> Part:
    """A prism 10 high and 20 long whose +x side leans out by `angle` degrees from vertical."""
    reach = 10 * tan(radians(angle))
    return extrude(Plane.XZ * Polygon((0, 0), (10, 0), (10 + reach, 10), (0, 10), align=None), 20)


def _verdict(name: str, faulty: bool, expected_faulty: bool, value) -> dict:
    return {
        "name": name,
        "value": value,
        "expected_fault": expected_faulty,
        "found_fault": faulty,
        "ok": faulty == expected_faulty,
    }


def _measured(name: str, value: float, expected: float) -> dict:
    """A measure against the value worked out by hand: within 1 percent."""
    return {
        "name": name,
        "value": value,
        "expected": round(expected, 2),
        "ok": abs(value - expected) <= 0.01 * expected + 0.05,
    }


def self_test() -> list[dict]:
    return [
        *_test_plastic(),
        *_test_bed_mouths(),
        *_test_fasteners(),
        *_test_overhang(),
        *_test_plate(),
        *_test_layers(),
    ]


def _test_plastic() -> list[dict]:
    rows = []
    for wall, expected in ((0.6, True), (1.0, False)):
        thinnest = measure.thinnest_wall(_block() - _pocket(wall), {})["thinnest_mm"]
        rows.append(_verdict(f"wall: pocket {wall} mm from a side", thinnest < MIN_WALL - 1e-6, expected, thinnest))
    for distance, expected in ((1.0, True), (2.0, False)):
        solid, hole = _piloted(distance)
        found = _hole("self-test", solid, hole, MIN_THREAD_WALL)
        rows.append(
            _verdict(f"thread wall: thread {distance} mm from a side", not found["ok"], expected, found["plastic_mm"])
        )
    return rows


def _test_bed_mouths() -> list[dict]:
    cases = (
        ("sharp mouth", _relieved(0.0), True),
        (f"mouth chamfered {SHELL.bed_edge_chamfer}", _relieved(SHELL.bed_edge_chamfer), False),
        ("no opening in the bed face", _block(), True),
    )
    rows = []
    for name, solid, expected in cases:
        found = plate.mouth_relief(plate.bed_face_of(solid, "top"), _pocket(5.0))
        rows.append(_verdict(f"bed mouth: {name}", found < SHELL.bed_edge_chamfer - 1e-6, expected, round(found, 3)))
    return rows


def _test_fasteners() -> list[dict]:
    rows = []
    for name, head_height, point_length, expected in (
        ("blunt screw, head 1.2 high, point 0.9 long", 1.2, 0.9, False),
        ("pointed screw, point 2.0 long", 1.2, 2.0, True),
        ("head 1.5 high, proud of the underside", 1.5, 0.9, True),
    ):
        failing = [row["name"] for row in _seat_rows([head_height], point_length, "") if not row["ok"]]
        rows.append(_verdict(f"fastener: {name}", bool(failing), expected, failing))
    for ratio, expected in ((0.85, False), (0.95, True)):
        found = _in_range("self-test", ratio, TEST_PILOT_RATIO)
        rows.append(_verdict(f"fastener: pilot ratio {ratio}", not found["ok"], expected, found["range"]))
    return rows


def _test_overhang() -> list[dict]:
    ledge = plate.slicer_mesh(_block() + box((20, 30), (0, 20), (5, 10)), "bottom")
    leaning_side = 20 * 10 / cos(radians(60))
    cases = (
        ("plain block", plate.slicer_mesh(_block(), "bottom"), 0.0),
        ("block with a 10 x 20 ledge", ledge, 200.0),
        ("the same block turned over", plate.turned_over(ledge), 0.0),
        ("side leaning out 45 degrees", plate.slicer_mesh(_leaning(45), "bottom"), 0.0),
        ("side leaning out 60 degrees", plate.slicer_mesh(_leaning(60), "bottom"), leaning_side),
    )
    return [
        _measured(f"overhang: {name}", plate.overhang(mesh, TEST_OVERHANG_LIMIT)["overhang_mm2"], expected)
        for name, mesh, expected in cases
    ]


def _test_plate() -> list[dict]:
    rows = []
    for size, expected in (((77, 107), False), ((175, 20), True)):
        fits = plate.bed_fit(box((0, size[0]), (0, size[1]), (0, 5)), *TEST_BED)["ok"]
        rows.append(_verdict(f"bed fit: {size[0]} x {size[1]}", not fits, expected, fits))
    closed = plate.slicer_mesh(_block(), "bottom")
    holed, lifted = closed.copy(), closed.copy()
    holed.update_faces([index > 0 for index in range(len(holed.faces))])
    lifted.apply_translation((0, 0, 1.0))
    for name, mesh, expected in (
        ("closed box on the bed", closed, False),
        ("box with one triangle removed", holed, True),
        ("box 1 mm above the bed", lifted, True),
    ):
        found = plate.stl_verdict(mesh, _block())
        rows.append(_verdict(f"stl: {name}", not found["ok"], expected, [found["watertight"], found["lowest_mm"]]))
    pocket_mouth = 10 * 10 - (4 - pi) * 2.0**2
    for face, expected in (("bottom", 400.0), ("top", 400.0 - pocket_mouth)):
        mesh = plate.slicer_mesh(_block() - _pocket(5.0), face)
        contact = round(float(mesh.area_faces[plate.lying_on_bed(mesh)].sum()), 1)
        rows.append(_measured(f"orientation: pocketed block on its {face} face, bed contact", contact, expected))
    return rows


def _test_layers() -> list[dict]:
    accepted = [SimpleNamespace(part="self-test", print_height=5.0, face="web", outcome="-")]
    cases = (
        ("fit face at 3.5", [3.5], {"seat": 3.5}, [], False),
        ("fit face at 3.4", [], {"seat": 3.4}, [], True),
        ("face at 5.0 that print.toml does not name", [5.0], {}, [], True),
        ("face at 5.0 that print.toml names", [5.0], {}, accepted, False),
        ("named face that is not there", [], {}, accepted, True),
    )
    return [
        _verdict(
            f"layers, first 0.3: {name}",
            not plate.layer_verdict(heights, fit, named, TEST_GRID)["ok"],
            expected,
            heights,
        )
        for name, heights, fit, named, expected in cases
    ]


# ---- Summary -----------------------------------------------------------------------------------------


def summary(report: dict) -> str:
    """The report as the lines `build_print.py check` prints."""
    shared, mine, sound = report["self_test_shared"], report["self_test"], report["soundness"]
    pattern = report["hole_pattern"]
    lines = [
        f"printing: {PRINTING.process}, {PRINTING.nozzle} nozzle, {PRINTING.layer_height} layers, "
        f"{' or '.join(PRINTING.materials)}, bed {PRINTING.bed[0]} x {PRINTING.bed[1]}, "
        f"supports {'allowed' if PRINTING.supports else 'not allowed'}",
        f"self-test, shared measures: {sum(r['ok'] for r in shared)} of {len(shared)} judged right",
        f"self-test, print measures: {sum(r['ok'] for r in mine)} of {len(mine)} judged right",
        f"soundness: {sum(r['ok'] for r in sound)} of {len(sound)} parts are one valid closed solid",
    ]
    lines += [
        f"interference ({r['state']}): {r['pairs']} pairs, {len(r['clashes'])} clashes" for r in report["interference"]
    ]
    for section in ("clearances", "fits", "fasteners"):
        lines += [f"  {r['name']}: {r['value_mm']} mm (min {r['minimum_mm']})" for r in report[section]]
    lines += [f"  {r['name']}: {r['value']} (range {r['range'][0]} to {r['range'][1]})" for r in report["pilot_ratios"]]
    lines.append(
        f"  hole pattern: holes {pattern['holes'][0]} and {pattern['holes'][1]} are {pattern['span_mm']} mm apart; "
        f"{pattern['shrink_percent']} % of shrink uses up the {pattern['play_mm']} mm play in the PCB holes"
    )
    lines += [
        f"wall {r['part']}: thinnest {r['thinnest_mm']} mm at {r['at']} ({r['samples']} samples, min {MIN_WALL})"
        for r in report["walls"]
    ]
    lines += [
        f"plastic between cuts {r['part']}: {r['metal_mm']} mm, {' / '.join(r['between'])} (min {MIN_WALL})"
        for r in report["feature_gaps"]
        if r["between"]
    ]
    for part in parts.WITH_CUTS:
        holes = [row for row in report["screw_holes"] if row["part"] == part]
        least = min(holes, key=lambda row: row["plastic_mm"])
        lines.append(
            f"screw holes {part}: {len(holes)}, least plastic {least['plastic_mm']} mm "
            f"({least['hole']}, min {least['minimum_mm']})"
        )
    for row in report["plates"]:
        lines += _plate_lines(row)
    return "\n".join(lines)


def _plate_lines(row: dict) -> list[str]:
    setup, hanging, stl, layers = PARTS[row["part"]], row["overhang"], row["stl"], row["layers"]
    size = " x ".join(str(side) for side in row["bed"]["size_mm"])
    regions = ", ".join(f"{region['area_mm2']} at height {region['height_mm']}" for region in hanging["largest"])
    fit = ", ".join(f"{face} {height}" for face, height in layers["fit_faces"].items())
    lines = [
        f"plate {row['part']} ({setup.made}, {setup.material}): {setup.bed_face} face on the bed, {size} mm, "
        f"{row['volume_cm3']} cm^3, first layer {setup.first_layer_height}",
        f"  stl: {stl['triangles']} triangles, watertight {stl['watertight']}, lowest point {stl['lowest_mm']}, "
        f"bed contact {stl['bed_contact_mm2']} mm^2, volume off by {stl['volume_error']:.1e}",
        f"  overhang: {hanging['overhang_mm2']} mm^2 in {hanging['regions']} regions "
        f"(max {hanging['maximum_mm2']}; the other way up {hanging['other_way_mm2']})"
        + (f": {regions}" if regions else ""),
        f"  supports: {'; '.join(setup.supports) or 'none'}",
    ]
    if fit:
        lines.append(f"  fit faces, must be on a layer boundary: {fit}")
    lines += [
        f"  WARN between layers: {entry['face']} at {entry['print_height']}: {entry['outcome']}"
        for entry in layers["accepted"]
    ]
    return lines
