"""Underside Signature Edition laser-mark artwork for greycode case variants.

Ported from worxbend/macropad (`cad/macropad_case/signature.py`): the owner's single-line cursive
signature reading "Oleksandr B" with the "Signature Edition" caption, plus "worxbend / greycode"
and BOOT / RESET pinhole legends.

A fibre-laser mark after anodising is a surface mark (a few hundredths of a millimetre), so it
removes no structural floor thickness from the solids. It is verified for clearance against every
underside hole, foot pocket, pinhole, and perimeter bevel, exported as 1:1 SVG artwork, and
rendered on the underside view of each variant.
"""

from functools import cache
from math import atan2, ceil, cos, degrees, dist, radians, sin
from pathlib import Path

import matplotlib
from build123d import Part, Plane, Pos, Rot, Sketch, SlotOverall, Text, extrude, mirror

from greycode_case import spec as cnc
from greycode_case.raster import Look, Mesh, mesh_of

from .common import BOOT_BUTTON, PINHOLE_DIAMETER, RESET_BUTTON

LEGEND_FONT = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf"

LINE_WIDTH = 0.30
MIN_LASER_LINE = 0.18  # JLCCNC fibre-laser minimum markable stroke
SCALE = 0.31  # mm per drawing unit -> ~29.5 x 16.0 mm cursive line
SEGMENT_LENGTH = 0.30

SIGNATURE_CENTRE = (33.0, 76.6)
CAPTION = "Signature Edition"
CAPTION_SIZE = 2.2
CAPTION_GAP = 1.6

MARK_TEXT = "worxbend / greycode"
MARK_SIZE = 3.0
MARK_CENTRE = (33.0, 50.5)

LEGEND_SIZE = 2.1
BOOT_LABEL_POS = (34.2, BOOT_BUTTON[1])
RESET_LABEL_POS = (RESET_BUTTON[0] + 7.2, RESET_BUTTON[1])

MIN_SIGNATURE_CLEARANCE = 1.5  # mm from all underside holes, feet, pinholes, and outer edge
MARK_OFFSET_MM = 0.03  # offset off the underside face for z-fighting-free rendering

# Cubic Bezier chains from worxbend/macropad (`signature.py`), x right, y down:
# a large "O", then "leksandr" flowing into a "B" with an extended upper lobe.
_LETTER_O = [
    (21, 29), (20, 23), (12, 22), (7, 29), (2, 37), (5, 47), (14, 47),
    (22, 47), (27, 41), (25, 37), (23, 34), (18, 35), (17, 38),
]
_LEKSANDR_B = [
    (24, 40), (26, 36), (29, 26), (28, 22), (27.5, 19), (25.5, 22), (26, 30), (26.2, 35), (26.5, 39), (28, 40),
    (29.5, 40.5), (31, 37), (30, 35.5), (29, 34), (27.8, 37), (29, 39.5), (30, 41), (32, 40), (33, 38), (34, 34),
    (35.5, 26), (35, 22), (34.5, 19), (33, 23), (33.5, 31), (33.7, 36), (33.8, 39), (34, 40), (34.5, 36),
    (37, 34.5), (37, 36.5), (37, 38), (35, 37.5), (35, 37.5), (36.5, 38), (37.5, 40), (39, 40), (40, 39),
    (40.5, 36), (41, 35), (41.5, 37), (43, 39), (41.5, 40), (40.5, 40.5), (43, 40), (44, 38.5), (44.5, 36),
    (46, 34), (47.5, 35), (46, 34.5), (44.5, 38), (45.5, 39.8), (46.5, 41), (47.5, 37), (47.8, 35), (47.8, 38),
    (48, 40), (49.5, 39.5), (50, 38), (50, 36), (50.5, 35), (50.5, 37), (50.5, 39), (50.5, 40), (51, 36),
    (53, 34), (53.5, 36), (53.8, 38), (53.8, 39.5), (55, 39.5), (54.5, 36), (56, 34), (57.5, 35), (56, 34.5),
    (54.8, 38), (55.8, 39.8), (57, 41), (58, 36), (58.3, 30), (58.5, 26), (58.5, 23), (58.3, 21), (58, 28),
    (58, 37), (59.5, 40), (60.5, 38), (60.5, 36), (61, 35), (61.5, 36), (63, 35.5), (63.5, 36.5), (64.5, 40),
    (64, 44), (65, 48), (66.5, 54), (72, 56), (78, 55), (86, 54), (89, 46), (87, 40), (86, 36), (83, 34),
    (80, 35), (77, 36), (78, 38.5), (81, 38), (85, 37), (89, 33), (92, 27), (96, 19), (97, 11), (92, 8),
    (87, 5), (82, 10), (78, 17), (74, 24), (71, 28), (62, 30),
]
_STROKES = (_LETTER_O, _LEKSANDR_B)


def _bezier_points(chain: list[tuple[float, float]]) -> list[tuple[float, float]]:
    points = [chain[0]]
    for first in range(0, len(chain) - 1, 3):
        start, pull_start, pull_end, end = chain[first : first + 4]
        control_len = (dist(start, pull_start) + dist(pull_start, pull_end) + dist(pull_end, end)) * SCALE
        steps = max(4, ceil(control_len / SEGMENT_LENGTH))
        for step in range(1, steps + 1):
            t = step / steps
            weights = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3)
            points.append(
                tuple(
                    sum(w * pt[axis] for w, pt in zip(weights, (start, pull_start, pull_end, end), strict=True))
                    for axis in (0, 1)
                )
            )
    return points


@cache
def _raw_polylines() -> tuple[list[tuple[float, float]], ...]:
    """Centred polylines in mm (x right, y up as read)."""
    raw = [[(x * SCALE, -y * SCALE) for x, y in _bezier_points(chain)] for chain in _STROKES]
    xs = [pt[0] for poly in raw for pt in poly]
    ys = [pt[1] for poly in raw for pt in poly]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return tuple([(x - cx, y - cy) for x, y in poly] for poly in raw)


@cache
def _signature_line() -> Sketch:
    """The cursive "Oleksandr B" stroke centred at the origin, y up."""
    slots = [
        Pos((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        * Rot(0, 0, degrees(atan2(b[1] - a[1], b[0] - a[0])))
        * SlotOverall(dist(a, b) + LINE_WIDTH, LINE_WIDTH)
        for poly in _raw_polylines()
        for a, b in zip(poly, poly[1:], strict=False)
    ]
    return Sketch() + slots


def _underside_text(label: str, size: float, centre: tuple[float, float]) -> Sketch:
    """Text mirrored across YZ so it reads left-to-right when viewing the underside (+Y up, -X right)."""
    glyphs = mirror(Text(label, size, font_path=str(LEGEND_FONT)), Plane.YZ)
    return Pos(centre[0], centre[1]) * glyphs


@cache
def signature_block() -> Sketch:
    """The "Oleksandr B" cursive line plus "Signature Edition" caption in PCB XY coordinates."""
    sig = _signature_line()
    bb = sig.bounding_box()
    line_h = bb.max.Y - bb.min.Y
    block_h = line_h + CAPTION_GAP + CAPTION_SIZE
    line_cy = SIGNATURE_CENTRE[1] + block_h / 2 - line_h / 2
    caption_cy = SIGNATURE_CENTRE[1] - block_h / 2 + CAPTION_SIZE / 2
    placed_line = Pos(SIGNATURE_CENTRE[0], line_cy) * mirror(sig, Plane.YZ)
    placed_caption = _underside_text(CAPTION, CAPTION_SIZE, (SIGNATURE_CENTRE[0], caption_cy))
    return placed_line + placed_caption


@cache
def full_underside_artwork() -> Sketch:
    """Complete underside laser-mark artwork: signature, edition caption, product mark, and button legends."""
    return (
        signature_block()
        + _underside_text(MARK_TEXT, MARK_SIZE, MARK_CENTRE)
        + _underside_text("BOOT", LEGEND_SIZE, BOOT_LABEL_POS)
        + _underside_text("RESET", LEGEND_SIZE, RESET_LABEL_POS)
    )


def signature_clearance(variant) -> float:
    """Minimum XY clearance (mm) from the signature block to every underside hole, foot, pinhole, and rim."""
    sig_bb = signature_block().bounding_box()
    sx0, sx1, sy0, sy1 = sig_bb.min.X, sig_bb.max.X, sig_bb.min.Y, sig_bb.max.Y

    def box_to_circle(cx: float, cy: float, radius: float) -> float:
        dx = max(sx0 - cx, 0.0, cx - sx1)
        dy = max(sy0 - cy, 0.0, cy - sy1)
        return (dx**2 + dy**2) ** 0.5 - radius

    circles: list[tuple[float, float, float]] = []
    for hx, hy in cnc.PCB.holes:
        circles.append((hx, hy, cnc.COUNTERSINK_DIAMETER / 2))
    for fx, fy in variant.foot_positions():
        circles.append((fx, fy, cnc.FOOT_DIAMETER / 2))
    for bx, by in (BOOT_BUTTON, RESET_BUTTON):
        circles.append((bx, by, PINHOLE_DIAMETER / 2))

    nearest_feature = min(box_to_circle(cx, cy, r) for cx, cy, r in circles)
    base_bb = variant.case_parts()["base"].bounding_box()
    inset = 2.5  # clear of outer chamfer/fillet
    edge_margin = min(
        sx0 - (base_bb.min.X + inset),
        (base_bb.max.X - inset) - sx1,
        sy0 - (base_bb.min.Y + inset),
        (base_bb.max.Y - inset) - sy1,
    )
    return min(nearest_feature, edge_margin)


def underside_mark_mesh(variant, look: Look) -> Mesh:
    """Thin 3D plaque mesh positioned 0.03 mm proud of the variant's underside face for clean rendering."""
    art = full_underside_artwork()
    meta = variant.META
    thickness = 0.04
    if meta.tilt_deg == 0.0:
        plaque: Part = Pos(0, 0, -MARK_OFFSET_MM - thickness) * extrude(art, thickness)
    else:
        rad = radians(meta.tilt_deg)
        pivot_y = meta.tilt_pivot_y
        # Map PCB (x, y) onto the tilted underside plane so every glyph lies flush on the 6° face.
        # Local plane origin at (0, pivot_y, 0), local +Y runs along the tilted slope (cos a, -sin a)
        # Wait: z_plane(y) = -(y - pivot_y) * tan(a); distance along slope is (y - pivot_y) / cos(a),
        # so scaling Y slightly by 1/cos(a) (1.0055 at 6°) projects vertically to exact PCB (x, y).
        plane = Plane(
            origin=(0.0, pivot_y, 0.0),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, sin(rad), cos(rad)),
        )
        shifted = Pos(0.0, -pivot_y) * art
        plaque = plane * Pos(0.0, 0.0, -MARK_OFFSET_MM - thickness) * extrude(shifted, thickness)
    return mesh_of(plaque, look)


def export_signature_svg(variant, path: Path) -> None:
    """Write a 1:1 millimetre SVG laser-marking file for the underside seen from below (+Y up, -X right)."""
    base_bb = variant.case_parts()["base"].bounding_box()
    margin = 4.0
    # View from below: u = -x (right), v = -y (SVG y grows downward, so +Y is at the top of the SVG).
    u_min, u_max = -base_bb.max.X, -base_bb.min.X
    v_min, v_max = -base_bb.max.Y, -base_bb.min.Y
    width = (u_max - u_min) + 2 * margin
    height = (v_max - v_min) + 2 * margin

    def to_uv(x: float, y: float) -> tuple[float, float]:
        return (-x - u_min + margin, -y - v_min + margin)

    # Export cursive signature strokes at exact 0.30 mm stroke width + filled text outlines
    stroke_paths = []
    sig_bb = _signature_line().bounding_box()
    line_h = sig_bb.max.Y - sig_bb.min.Y
    block_h = line_h + CAPTION_GAP + CAPTION_SIZE
    line_cy = SIGNATURE_CENTRE[1] + block_h / 2 - line_h / 2
    caption_cy = SIGNATURE_CENTRE[1] - block_h / 2 + CAPTION_SIZE / 2

    for poly in _raw_polylines():
        pts = [to_uv(SIGNATURE_CENTRE[0] - px, line_cy + py) for px, py in poly]
        d = "M " + " L ".join(f"{u:.3f} {v:.3f}" for u, v in pts)
        stroke_paths.append(
            f'    <path d="{d}" fill="none" stroke="#111111" stroke-width="{LINE_WIDTH:.2f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )

    # Reference guide circles (holes, feet, pinholes) on a non-engrave layer
    guides = []
    for hx, hy in cnc.PCB.holes:
        u, v = to_uv(hx, hy)
        guides.append(f'    <circle cx="{u:.3f}" cy="{v:.3f}" r="{cnc.COUNTERSINK_DIAMETER / 2:.2f}"/>')
    for fx, fy in variant.foot_positions():
        u, v = to_uv(fx, fy)
        guides.append(f'    <circle cx="{u:.3f}" cy="{v:.3f}" r="{cnc.FOOT_DIAMETER / 2:.2f}"/>')
    for bx, by in (BOOT_BUTTON, RESET_BUTTON):
        u, v = to_uv(bx, by)
        guides.append(f'    <circle cx="{u:.3f}" cy="{v:.3f}" r="{PINHOLE_DIAMETER / 2:.2f}"/>')

    bx0, by0 = to_uv(base_bb.max.X, base_bb.max.Y)
    bw, bh = base_bb.max.X - base_bb.min.X, base_bb.max.Y - base_bb.min.Y
    guides.insert(0, f'    <rect x="{bx0:.3f}" y="{by0:.3f}" width="{bw:.3f}" height="{bh:.3f}" rx="6.0"/>')

    texts = []
    for label, size, (tx, ty) in (
        (CAPTION, CAPTION_SIZE, (SIGNATURE_CENTRE[0], caption_cy)),
        (MARK_TEXT, MARK_SIZE, MARK_CENTRE),
        ("BOOT", LEGEND_SIZE, BOOT_LABEL_POS),
        ("RESET", LEGEND_SIZE, RESET_LABEL_POS),
    ):
        u, v = to_uv(tx, ty)
        texts.append(
            f'    <text x="{u:.3f}" y="{v:.3f}" font-family="DejaVu Sans, sans-serif" font-weight="bold" '
            f'font-size="{size:.2f}" text-anchor="middle" dominant-baseline="central" fill="#111111">{label}</text>'
        )

    svg = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.3f}mm" height="{height:.3f}mm" '
            f'viewBox="0 0 {width:.3f} {height:.3f}">',
            f'  <title>greycode {variant.META.key} — Oleksandr B Signature Edition laser mark (1:1 mm)</title>',
            '  <g id="REFERENCE_DO_NOT_ENGRAVE" fill="none" stroke="#0a84ff" stroke-width="0.18">',
            *guides,
            "  </g>",
            '  <g id="MARK">',
            *stroke_paths,
            *texts,
            "  </g>",
            "</svg>",
            "",
        ]
    )
    path.write_text(svg, encoding="utf-8")
