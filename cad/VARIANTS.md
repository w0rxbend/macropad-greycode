# greycode case variants — Signature Edition

Three additional hardware-compatible case variations for the **production Rev 1 `greycode` PCB** ([`board.toml`](../board.toml)), matching the calibrated `1.30" IIC V2.2` direct-view 45° OLED bezel (no acrylic lens, `-1.0 mm` Y-aligned `[23.0, 79.0]` window, short-pin `1.3 mm` OLED mount, and `J2` pin-tip relief) while leaving the stock CNC ([`README.md`](README.md)) and FDM ([`PRINT.md`](PRINT.md)) models independent.

Every variant fits the exact Rev 1 hardware assembly:
- **66 × 96 × 1.6 mm Rev 1 4-layer PCB** with all **7 × M2 × 10 ISO 10642** countersunk mounting positions
- **Bottom-mounted USB-C** (`HRO TYPE-C-31-M-12`), **9 × MX switches** on Kailh hot-swap sockets, **EC11 rotary encoder**, and **1.3" SH1106 I²C OLED**
- **6 × bottom-mounted `SK6812 SIDE-A` front-edge RGB LEDs** (`z = 6.5..7.5 mm`) shining directly into the base's diffuser light strip/halo
- **Underside `BOOT` `(42.0, 63.6)` and `RESET` `(8.0, 87.0)` Ø2.6 mm access pinholes**
- **Underside `"Oleksandr B"` Signature Edition fibre-laser mark** (ported from `worxbend/macropad`), exported 1:1 in `signature_underside.svg` and verified for `≥ 1.5 mm` clearance from every countersink, foot pocket, pinhole, and perimeter bevel

---

## Comparison

| Variant | Footprint & Height | Typing Angle | Deck & Edge Profile | Knob Design | Edge Lighting | Exports |
|---|---|---|---|---|---|---|
| **Stock CNC** *(untouched)* | `77 × 107 × 17.6 mm` (35.0 mm knob) | `0°` flat | Recessed 3.5 mm key well, R6 corners, 0.6 mm chamfer | Ø22 mm cylinder, 30 fine flutes | Straight front frosted acrylic bar | [`cad/exports/`](exports/) |
| **1. `wedge`** | `77 × 107 mm`, `17.6 mm` front → `28.85 mm` back | **`6°` tilt** | Recessed key well, bold 1.8 mm perimeter bevel, desk-aligned feet | Ø22 mm tall-grip, 18 broad flutes + concave top finger dish | Angled front frosted acrylic bar | [`cad/exports_variants/wedge/`](exports_variants/wedge/) |
| **2. `monolith`** | `82 × 112 × 17.6 mm` (`14.1 mm` front deck) | `0°` flat | **Two-tier:** exposed floating-key plate (`14.1 mm`) + raised OLED/knob bridge (`17.6 mm`), 7.5 mm octagonal walls | Ø22.4 mm **12-faceted** architectural dial + stepped collar | Deep-recessed front frosted bar (`1.2 mm` reveal) | [`cad/exports_variants/monolith/`](exports_variants/monolith/) |
| **3. `halo`** | `78 × 108 × 17.6 mm` (35.6 mm knob) | `0°` flat | Soft-pill **R10** outer corners, smooth **R2.0** top / **R1.4** bottom fillets, R0.8 soft well rim | Ø22 mm smooth R2.2 crowned knob + tactile index dimple + lower micro-grip | **3-sided wrap-around U-halo** (front + R10 corners + both flanks) | [`cad/exports_variants/halo/`](exports_variants/halo/) |

---

## 1. `wedge` — 6° Ergonomic Desk Wedge

Integrates a machined **6° angled plinth** underneath the base so the keys, OLED, and knob tilt toward the user for wrist comfort and display legibility—raising the USB-C cable overmold to **13.3 mm** above the desk surface while keeping standard perpendicular M2 × 10 screws inside vertical underside access bores.

| Hero | Side Profile (6° Desk Pose) |
|---|---|
| ![wedge hero](../docs/images/cad_variants/wedge/hero.png) | ![wedge side](../docs/images/cad_variants/wedge/side.png) |
| **Exploded Assembly** | **Underside (`Oleksandr B` Signature Edition)** |
| ![wedge exploded](../docs/images/cad_variants/wedge/exploded.png) | ![wedge underside](../docs/images/cad_variants/wedge/underside.png) |

---

## 2. `monolith` — Monolith Two-Tier Floating-Key Console

Replaces the enclosed key well with an **exposed floating-key front deck** right at the integrated 1.5 mm MX switch plate (`z = 14.1 mm`), stepping up at `y = 60.125 mm` to a **raised OLED and encoder instrument bridge** (`z = 17.6 mm`). Heavy 7.5 mm flanks with crisp 45° octagonal corner bevels and a 12-faceted studio dial give it an industrial console silhouette.

| Hero | Side Profile (Two-Tier Step) |
|---|---|
| ![monolith hero](../docs/images/cad_variants/monolith/hero.png) | ![monolith side](../docs/images/cad_variants/monolith/side.png) |
| **Exploded Assembly** | **Underside (`Oleksandr B` Signature Edition)** |
| ![monolith exploded](../docs/images/cad_variants/monolith/exploded.png) | ![monolith underside](../docs/images/cad_variants/monolith/underside.png) |

---

## 3. `halo` — Soft-Pill Wrap-Around Light Halo

Pairs generous **R10 pill corners** and smooth **R2.0 / R1.4 outer fillets** with a 1-piece translucent **U-shaped wrap-around light halo** (`light_strip.step`). Its front edge sits 0.6 mm directly opposite all six bottom-mounted `SK6812 SIDE-A` LEDs and pipes light around both front corners and halfway down both flanks (`y = 54 mm`), locked against forward slip by inward retention ears and trapped vertically by the top shell.

| Hero | Exploded Assembly (U-Shaped Light Halo) |
|---|---|
| ![halo hero](../docs/images/cad_variants/halo/hero.png) | ![halo exploded](../docs/images/cad_variants/halo/exploded.png) |
| **Side Profile** | **Underside (`Oleksandr B` Signature Edition)** |
| ![halo side](../docs/images/cad_variants/halo/side.png) | ![halo underside](../docs/images/cad_variants/halo/underside.png) |

---

## Build & Verify

```bash
# Run checks, STEP/STL + SVG laser-mark exports, and PNG renders for all three variants:
cad/.venv/bin/python -B cad/build_variants.py all all

# Or target a single variant / stage:
cad/.venv/bin/python -B cad/build_variants.py wedge check
cad/.venv/bin/python -B cad/build_variants.py monolith export
cad/.venv/bin/python -B cad/build_variants.py halo render

# Lint variant sources:
cad/.venv/bin/ruff check --config cad/pyproject.toml cad/greycode_variants cad/build_variants.py
```

### Verification summary (all 3 variants)

Every variant passes all automated checks (`checks.json` in `cad/exports_variants/<variant>/`):
- **Soundness:** `50 of 50` solids valid and closed (`top`, `base`, `knob`, `light_strip`, plus 46 Rev 1 PCB/switch/socket/LED/OLED/EC11/USB/screw reference solids)
- **Interference:** `0 clashes` across **1,225** at-rest pairs and **484** pressed-state pairs
- **Clearances:** Keycaps (at rest & pressed), pressed knob, hot-swap sockets, all 6 bottom-mounted side LEDs (to base, to diffuser, Z-span, and X-aperture), USB-C plug overmold (to top, to base, radial, and above desk plane), PCB hole keepouts, and M2 thread engagement (`2.08 mm`)
- **Walls & feature gaps:** `≥ 1.0 mm` across 6,000 raycast samples per machined part and all inter-cut / screw-envelope gaps (`1.003 mm` between key well / deck step and OLED board pocket)
- **Signature Edition laser mark:** `2.054 mm` clearance (min `1.5 mm`) from every underside countersink, silicone foot pocket, `BOOT`/`RESET` pinhole, and perimeter bevel; `0.30 mm` stroke width (min `0.18 mm` fibre-laser markable)
- **Read-back verification:** Every `.step` and `.stl` (and 50-solid `assembly.step`) re-imported and verified watertight with `0 faults`

> **Before machining or printing:** As with the stock enclosures, verify your bought 1.3" SH1106 OLED module, EC11 encoder, USB cable overmold, and M2 × 10 fastener dimensions (`MEASURE` items in [`board.toml`](../board.toml) and [`README.md`](README.md#measure)) with calipers. For CNC anodised shells, apply layer `MARK` of `signature_underside.svg` via fibre laser after anodising (`REFERENCE_DO_NOT_ENGRAVE` holds alignment guides only).
