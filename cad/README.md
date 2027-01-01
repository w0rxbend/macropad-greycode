# greycode case (CNC aluminium)

> **Status: export-ready CNC case (STEP & STL in `cad/exports/`) matched to the production Rev 1 PCB in `board.toml`.**
> All 20 self-tests, interference, wall, and inside-corner checks pass against the verified Rev 1 PCB
> geometry, including the bottom-mounted USB-C receptacle (`pcb.usb_face`).
> Before machining, verify your specific bought OLED module, EC11 encoder, and fasteners against the
> [MEASURE](#measure) table below.

![hero](../docs/images/cad/hero.png)

Parametric build123d model. Reads `board.toml` (`[pcb]`, `[case]`, `[keys]`, `[leds]`) at run time;
no number from there is repeated in the code. That includes `pcb.usb_face` (`"top"` or `"bottom"`;
any other value stops the build with an error), `pcb.usb_mouth_overhang` and `pcb.oled_module_size`.

## Run it

```bash
cad/.venv/bin/python cad/build.py check    # all checks, writes cad/exports/checks.json, exit 1 on a failure
cad/.venv/bin/python cad/build.py export   # STEP + STL per part, assembly.step, each file read back
cad/.venv/bin/python cad/build.py render   # PNGs into docs/images/cad/
cad/.venv/bin/python cad/build.py all      # the three above; exit 1 if any failed (57 s measured)
cad/.venv/bin/ruff check cad/greycode_case cad/build.py
```

The venv holds build123d 0.13, trimesh, numpy, matplotlib, rtree (`pyproject.toml`), and ruff.

## Parts

| Part | Made how | Size (mm) | Mass |
|---|---|---|---|
| Top shell | 6061-T6, CNC, 2 setups + back face for the USB notch | 77 x 107 x 8.5 (z 9.1 to 17.6) | 76.8 g |
| Base | 6061-T6, CNC, 2 setups + back face for the USB opening | 77 x 107 x 9.1 (z 0 to 9.1) | 79.3 g |
| Knob | 6061-T6, lathe + 4th axis (or live tooling) for the flutes | 22 dia x 16.6 (z 18.4 to 35.0) | 15.4 g |
| Light strip | Frosted acrylic, laser cut, 2.8 sheet | 60 x 4.1 x 2.8 (front tongue 56) | - |

Masses from the solid volumes (28438.12, 29353.47, 5695.42 mm^3) at 2.70 g/cm^3.
Case height 17.6 (underside to top face, feet excluded); 35.0 to the knob top.

| | |
|---|---|
| ![exploded](../docs/images/cad/exploded.png) | ![top](../docs/images/cad/top.png) |
| ![section](../docs/images/cad/section_knob_oled.png) | ![underside](../docs/images/cad/underside.png) |

The section is the plane through the knob axis (y = 76), seen from the front: knob on the EC11 shaft,
encoder pocket and bushing hole, OLED module under its direct-view 45-degree bevelled window. Behind the plane: the USB-C
receptacle hanging under the PCB and the opening round it in the back wall, which reaches 0.3 into
the top shell.

## Design notes

- **Stack.** Base z 0 to 9.1, floor 2.4, pocket 6.7 deep. PCB z 7.5 to 9.1, its top on the joint
  plane. Top shell z 9.1 to 17.6: cavity up to the plate underside (12.6), 1.5 mm plate web, key well
  3.5 deep down to the plate top (14.1). Outer outline = PCB + 5.5, corner R6.0.
- **Floor: kept thin, pocket made deeper.** When `pcb.bottom_z` went from 5.0 to 7.5 the floor stayed
  near 2.5 and the pocket grew. A 5.0 floor would have kept the old 0.65 to the hot-swap sockets, but
  the receptacle hangs to z 4.24 inside the PCB outline and would cut into it, and the bottom-face
  parts (RP2040, buttons, ...) get 5.1 mm of room instead of 2.5. The floor top is 2.4, not 2.5: at
  2.5 its edge at the back wall's inner face came 0.186 from the plug overmold (limit 0.2). At 2.4 it
  is level with the opening's lower edge.
- **Fasteners.** Seven **M2 x 10 countersunk screws (ISO 10642)** come up through base bosses,
  through the seven PCB mounting holes, and into the top shell's tapped standoffs so a single stack
  clamps base, PCB, and top shell together. Perimeter M2.5 corner screws in a 5 mm wall (R6 outer
  corner, R2 cavity corner) cannot maintain 1 mm of metal to both the cavity and the bottom chamfer,
  so the seven interior bosses avoid thin corner walls entirely. The base bosses (dia 4.6, z 2.4 to
  7.5) and top standoffs (dia 4.0) sit inside `pcb.hole_keepout_diameter` (5.0; checked against
  `board.toml` with 0.2 mm radial margin). The heads sit 1.1 mm up inside the floor (short dia 4.0
  counterbore, then the 90 degree seat), so the screw reaches 2.08 mm into the thread (0.92 mm short
  of its end) while the tap drill point keeps 1.0 mm of metal under the key-well floor. At a 1.0 mm
  recess, engagement drops to 1.98 mm (below the 2.0 mm limit), and at 1.5 mm the countersink comes
  within 0.922 mm of the boss foot (below the 1.0 mm limit).
- **Shadow gap: 2.9 tall in the base (z 6.2 to 9.1).** The base's outer face steps in 0.8 below the
  joint plane, matching the open-top light channel's depth so the channel leaves no thin lip below
  the strip and aligns directly with the bottom-mounted front-edge LEDs.
- **Light strip.** Frosted acrylic (2.8 mm thick, z 6.2 to 9.0) rests in the base's front light
  channel, trapped vertically by the top shell at z 9.1. Its front edge sits flush with the shadow
  gap face; its back edge sits 0.6 mm in front of the PCB front edge where the six bottom-mounted
  `SK6812 SIDE-A` side LEDs (`leds.edge_x`, z 6.5 to 7.5) shine directly into it. It is 2 mm wider
  on each side behind the front wall (ears), so it cannot slide out. The channel corners behind the
  ears are R0.5 (reach 2.9 mm from the base top face); the ears are chamfered 0.6 to clear them.
- **OLED (direct-view 45-degree bezel, no acrylic lens).** Calibrated to the real `1.30" IIC V2.2`
  SH1106 module (`35.44 x 33.60 x 1.6 mm` anchored to `J2` at `y = 92.65` with a `1.90 mm` pin-to-edge
  back margin -> board centre `(23.0, 77.75)`), soldered on short `1.3 mm` header pins (glass top at
  `9.1 + 1.3 + 1.6 + 1.8 = 13.8 mm`). Board pocket `37.0 x 35.1` (`ceiling 13.1`, keeping `1.003 mm`
  of metal to the key-well floor), glass pocket `0.4 mm` per side around the `34.4 x 22.0 x 1.8` glass
  at `(23.0, 76.40)` (`ceiling 14.1`, hugging the `13.8 mm` glass top within `0.3 mm`), plus a `13.0 x 4.5`
  `J2` pin-tip relief pocket at `(23.0, 92.65)` (`ceiling 14.9`) for the 4 soldered header cones. All
  three pockets use `R1.5` corners (`4.0`, `5.0`, and `5.8 mm` reach from the joint face). The viewing
  window (`31.42 x 16.70`, `R1.5`, centred at `(23.0, 79.0)` — shifted `-1.0 mm` in Y so its back edge
  `y = 87.35` masks the `y = 87.40` glass top) rises `1.6 mm` vertically (`z 14.1 to 15.7`) and opens
  into a `1.9 mm` 45-degree direct-view viewing bevel (`z 15.7 to 17.6`, outer mouth `35.22 x 20.50`).
- **Encoder and knob.** EC11 pocket 13.16 square, R1.5, z 12.59 to 15.9
  (0.3 over the body); bushing hole dia 7.4. Knob
  dia 22, 0.8 above the top face; pressed (0.5 travel) it is 0.3 mm above it. Counterbore dia 8.4 for
  the bushing (0.5 above it when pressed), blind D-bore 6.05 / 4.55 across the flat to 0.4 past the
  shaft tip, M3 grub screw onto the flat, 30 flutes R0.6 x 0.5 deep in the upper band. The band starts
  1.0 above the M3 thread crest; the check measures 1.062 from the thread envelope to the flutes.
- **Switch plate.** 14.0 x 14.0 cutouts with dog-bone reliefs (R1.5) in each corner, so a square MX
  housing fits. R1.5, not R0.5: the cutter reaches 5.0 (3.5 well + 1.5 plate), so it gets a 3 mm tool.
  The keycaps hide the reliefs.
- **USB-C on the bottom face.** HRO TYPE-C-31-M-12 under the PCB (`pcb.usb_face = "bottom"`), centred
  on `pcb.usb_x` = 33.0, mouth `pcb.usb_mouth_overhang` = 0.5 past the back edge, which puts it on the
  back wall's inner face. Shell envelope 8.94 x 7.35 x 3.26, z 4.24 to 7.5; centre 1.6 below the PCB
  underside (z 5.9, MEASURE). The 13 x 7 opening with round ends runs from the wall's inner face out,
  z 2.4 to 9.4: almost all in the base, plus a 0.3 notch in the top shell above the joint (the
  overmold top is at 9.15, above the PCB top). Round the plug overmold (12.4 x 6.5, MEASURE, front
  face 0.1 beyond the mouth, guess) it leaves 0.25 to both shells. The overmold's underside is 2.65
  above the case underside, so a plugged cable does not touch the table. The bottom chamfer (0.6) and
  the back feet (x 11 and 55, 8.4 dia) are well clear of the opening (x 26.5 to 39.5, bottom 2.4).
- **Joint tolerance.** The 1.6 mm Rev 1 PCB is clamped between base bosses and standoffs while the
  rims meet on the joint plane. Any board-thickness variation above nominal 1.6 mm opens the joint by
  the difference; the shadow gap hides minor tolerance stack-up.

## Checks

`build.py check` on Rev 1, exact output:

```text
self-test: 20 of 20 known faults and sound shapes judged right
soundness: 50 of 50 parts are one valid closed solid
interference (at rest): 1225 pairs, 0 clashes
interference (keys and knob pressed (moving parts only)): 484 pairs, 0 clashes
  keycaps at rest to top shell: 2.634 mm (min 0.4)
  keycaps pressed to top shell: 0.828 mm (min 0.4)
  knob pressed to top shell: 0.3 mm (min 0.2)
  hot-swap sockets to base: 1.511 mm (min 0.3)
  side LEDs to base: 0.583 mm (min 0.2)
  side LEDs to light strip: 0.6 mm (min 0.2)
  side LEDs within light strip Z span: 0.3 mm (min 0.0)
  side LEDs within light strip front aperture X span: 1.0 mm (min 0.0)
  USB plug overmold to top shell: 0.25 mm (min 0.2)
  USB plug overmold to base: 0.25 mm (min 0.2)
  USB plug overmold above the case underside (table plane, feet excluded): 2.65 mm (min 0.0)
  USB plug overmold in the opening (radial, inside the back wall): 0.25 mm (min 0.2)
  standoff and base boss inside pcb.hole_keepout_diameter (radial margin): 0.2 mm (min 0.0)
  M2 screw tip below end of thread: 0.92 mm (min 0.2)
  M2 thread engagement in standoff: 2.08 mm (min 2.0)
wall top: thinnest 1.199 mm at [42.18, 39.85, 10.31] (6000 samples, min 1.0)
wall base: thinnest 1.099 mm at [60.28, 93.52, 5.92] (6000 samples, min 1.0)
wall knob: thinnest 1.0 mm at [49.87, 77.28, 34.0] (6000 samples, min 1.0)
metal between cuts top: 1.003 mm, key well / oled board pocket (min 1.0)
metal between cuts base: 1.416 mm, foot 4 / M2 countersunk 7 envelope (min 1.0)
metal between cuts knob: 1.062 mm, flutes / M3 set screw envelope (min 1.0)
inside corners top: smallest R1.5 (encoder pocket), 0 sharp, tool reach over 3.0 mm: encoder pocket R1.5 (6.8 from bottom), j2 pin pocket R1.5 (5.8 from bottom), key well R1.5 (3.5 from top), oled board pocket R1.5 (4.0 from bottom), oled glass pocket R1.5 (5.0 from bottom), oled window R1.5 (3.5 from top), switch 1 R1.5 (5.0 from top), switch 2 R1.5 (5.0 from top), switch 3 R1.5 (5.0 from top), switch 4 R1.5 (5.0 from top), switch 5 R1.5 (5.0 from top), switch 6 R1.5 (5.0 from top), switch 7 R1.5 (5.0 from top), switch 8 R1.5 (5.0 from top), switch 9 R1.5 (5.0 from top), cavity R2.0 (3.5 from bottom); exempt none
inside corners base: smallest R0.5 (light channel), 0 sharp, tool reach over 3.0 mm: interior pocket R2.0 (6.7 from top); exempt none
inside corners knob: smallest R3.025 (d bore), 0 sharp, tool reach over 3.0 mm: d bore R3.025 (15.6 from bottom); exempt {'flutes: ball end mill along the knob axis (4th axis or live tooling), not a vertical cutter': 30, 'D-bore flat corners: broached': 2}
screw holes top: 7, least metal 1.0 mm (M2 standoff 1, min 1.0)
screw holes base: 7, least metal 1.094 mm (M2 countersunk 1, min 1.0)
screw holes knob: 1, least metal 1.094 mm (M3 set screw, min 1.0)
```

`build.py export`: 4 part STEPs and `assembly.step` (50 solids) read back valid with volume errors
below 1e-13; 4 STLs watertight, volume within 3.8e-04 of the solid. Exact lines:

```text
  top.step: 1 solids, valid True, volume off by 1.6e-14
  top.stl: 26672 triangles, watertight True, volume off by 1.0e-05
  base.step: 1 solids, valid True, volume off by 4.2e-15
  base.stl: 17982 triangles, watertight True, volume off by 1.2e-05
  knob.step: 1 solids, valid True, volume off by 4.1e-14
  knob.stl: 9476 triangles, watertight True, volume off by 3.8e-04
  light_strip.step: 1 solids, valid True, volume off by 1.7e-16
  light_strip.stl: 36 triangles, watertight True, volume off by 1.9e-08
  assembly.step: 50 solids, valid True, volume off by 2.4e-14
exported 4 parts and assembly.step to cad/exports; 0 faults reading them back
```

What each check does:

| Check | How | Limit |
|---|---|---|
| Soundness | every case and reference part: one solid, valid, volume > 0 | - |
| Interference | all pairs: bounding boxes, then boolean common volume; again with keys and knob pressed | 0.001 mm^3 |
| Clearances | BRep distance between solids; plug also clipped to the back wall for the radial gap; plug underside above z 0; keepout margin from `board.toml` | keycaps 0.4, knob 0.2 (guess), sockets 0.3, plug 0.2, plug to table 0, keepout 0 |
| Walls | 6000 area-sampled surface points, ray along the inward normal to a near-parallel exit face | 1.0 |
| Metal between cuts | distance between every two cuts of a part that do not meet, and from each screw hole's metal envelope (thread major dia or countersink) to every cut | 1.0 |
| Inside corners | every concave vertical cylinder face that is not a full hole, plus vertical edges with no radius; tool reach from a ray up and down the air column over each corner | R0.5; R1.5 if the reach is over 3 mm; no vertical access fails |
| Screw holes | everything within t of the thread (major dia) or countersink, along the hole, must be metal; largest t searched | 1.0 |
| Self-test | the same functions on 20 shapes: overlapping vs touching boxes, 0.6 vs 1.5 walls, R0 / R0.3 / R1 / deep-R1 / deep-R1.5 pockets, R1 vs R1.5 pocket nested in another pocket (reach 4), M2 1.6 vs 4.0 from an edge, one vs two solids, pockets 0.5 vs 2.0 apart, parts 0.3 vs 0.6 apart, a pin through a plate | all judged right |

Limits of the checks: the wall check samples, so a very small thin spot can be missed; "metal between
cuts" skips cuts that meet, so a sliver left where two cuts overlap is only seen by the wall check;
reference parts are envelopes, not real parts; tool reach looks at one air column per corner and
assumes the stock's top or bottom face is the entry face. Nothing checks strength, thermal or anodise
build-up.

### Inside corners by feature

"Reach" is how far the cutter must go below the face it enters through (top face 17.6 or joint face
9.1 for the top shell), not the height of the corner wall. Nested pockets add up: the OLED glass
pocket wall is 1.0 tall (`z 13.1 to 14.1`) but sits 5.0 above the joint face.

| R | Feature | Wall | Reach, from | Tool |
|---|---|---|---|---|
| 0.5 | light channel behind the ears (base) | 2.9 | 2.9, top (base) | 1 mm end mill |
| 1.5 | switch cutout dog-bones | 1.5 | 5.0, either side (well or cavity) | 3 mm |
| 1.5 | OLED window (below 1.9 x 45 deg bevel) | 1.6 | 3.5, top | 3 mm + 90 deg chamfer mill |
| 1.5 | OLED board pocket | 0.5 | 4.0, bottom | 3 mm |
| 1.5 | OLED glass pocket | 1.0 | 5.0, bottom | 3 mm |
| 1.5 | J2 pin pocket | 1.8 | 5.8, bottom | 3 mm |
| 1.5 | key well | 3.5 | 3.5, top | 3 mm |
| 1.5 | encoder pocket | 3.3 | 6.8, bottom | 3 mm |
| 2.0 | cavity | 3.5 | 3.5, bottom | 3-4 mm |
| 2.0 | base interior pocket | 6.7 | 6.7, top | 4 mm |
| 3.025 | knob D-bore | 12.4 | 15.6, bottom (through the counterbore) | drill + broach |

Every corner the cutter reaches more than 3 mm for has R1.5 or more (checked per corner). Exempt by
design: the knob flutes (cut with a 1.2 ball end mill along the knob axis) and the two corners of the
D-bore flat (broached).

## Machine-shop note

- **Material** 6061-T6. **Finish** bead blast (fine glass bead), then Type II sulphuric anodise:
  shells graphite or black, knob clear. Mask or re-tap the M2 and M3 threads after anodising.
- **Tolerances** ISO 2768-mK unless stated. Edges break 0.1 to 0.2 unless chamfered in the model.
- **Fits that matter:** switch cutouts 14.00 +0.05/0 with R1.5 dog-bones; bushing hole dia 7.4 +0.1/0; knob D-bore
  6.05 / 4.55 across the flat, +0.02/0 (fits a 6.0 / 4.5 D-shaft, MEASURE the shaft); knob counterbore
  dia 8.4; OLED window 31.42 x 16.70 (R1.5) with 1.9 x 45 degree viewing bevel.
- **Threads.** Top shell: 7x M2x0.4 - 6H, tapped from below, 3.0 full thread, tap drill dia 1.6 x 3.5
  deep (118 degree point). Knob: 1x M3x0.5 - 6H radial, through to the bore, tap drill dia 2.5.
  Base: 7x dia 2.4 through, 90 degree countersink to dia 4.0, counterbore dia 4.0 x 1.1 deep from the
  underside.
- **Chamfers.** Top outer edge 0.6 x 45 degrees; OLED window mouth 1.9 x 45 degrees; base bottom outer
  edge 0.6 x 45 degrees; knob 0.4 bottom, 0.6 top.
- **Setups.** Top shell: underside (cavity, pockets, standoffs), top (well, cutouts,
  window + 45-degree bevel, outer chamfer), back face for the 0.3 USB notch. Base: inside (pocket, bosses,
  shadow gap, light channel), underside, back face for the USB opening (13 x 7, round ends, z 2.4 to 9.4 in the assembly).

## Hardware

7x ISO 10642 M2 x 10 (head dia 3.8 max, MEASURE), 1x ISO 4029 M3 x 3 cup-point grub screw, 4x 8 mm
round silicone bumpers in 8.4 x 0.6 pockets (MEASURE), frosted acrylic strip from 2.8 sheet (no
separate OLED lens).

## MEASURE

| What | Value used | Where |
|---|---|---|
| EC11 body | 12 x 12 x 6.5 above the PCB | `spec.EC11_BODY` |
| EC11 bushing | M7, 5.0 above the body | `spec.EC11_BUSHING` |
| EC11 shaft | 6.0 D, 4.5 across the flat, tip 24.5 above the PCB | `spec.EC11_SHAFT`, `EC11_SHAFT_TIP` |
| OLED board | 35.44 x 33.60 x 1.6 at (23.0, 77.75) (caliper-measured `1.30" IIC V2.2`, J2 at y = 92.65) | `spec.OLED_BOARD`, `spec.OLED_BOARD_CENTRE` |
| OLED glass | 34.4 x 22.0 x 1.8 at (23.0, 76.40) | `spec.OLED_GLASS`, `spec.OLED_GLASS_CENTRE` |
| OLED header height | module underside 1.3 above the PCB (short-pin mount) | `spec.OLED_HEADER` |
| OLED active area centre | (23.0, 79.0) | `pcb.oled_window_centre` |
| USB-C receptacle | HRO TYPE-C-31-M-12, 8.94 x 7.35 x 3.26, on the PCB bottom face, centre 1.6 below the PCB underside | `spec.USB_RECEPTACLE`, `spec.USB_CENTRE_FROM_PCB`, `pcb.usb_face` |
| USB-C mouth overhang | 0.5 past the back edge (from the PCB generator) | `pcb.usb_mouth_overhang` |
| USB-C plug overmold | 12.4 x 6.5, front face 0.1 beyond the receptacle mouth (guess) | `spec.USB_PLUG`, `spec.USB_PLUG_FRONT` |
| Keycap | 18 base, 7.5 tall, skirt 6.0 above the plate at rest, 2.0 pressed | `spec.KEYCAP` |
| MX switch | 13.95 below the plate, 15.6 housing above | `spec.SWITCH_*` |
| Kailh hot-swap socket | 11 x 6 x 1.85, offset (-0.64, 3.81) from the key centre (guess) | `spec.SOCKET` |
| M2 countersunk head | 3.8 dia | `spec.SCREW_HEAD` |
| Silicone bumpers | 8 mm | `spec.FOOT_DIAMETER` |

## Open points

1. **Bottom-face parts are not modelled** except the hot-swap sockets, J1, and the six edge LEDs. On
   the Rev 1 PCB, all SMT components sit on the bottom face with 5.1 mm of clearance to the base
   floor. This stock reference base omits external BOOT `(42.0, 63.6)` and RESET `(8.0, 87.0)` floor
   holes (use `QK_BOOT` on FN + bottom-right key or double-tap reset once assembled; the three
   Signature Edition case variants in [`VARIANTS.md`](VARIANTS.md) include Ø2.6 mm underside `BOOT`
   and `RESET` pinholes).
2. Per-key LEDs, the OLED header and the hot-swap socket pads are not modelled (the six bottom-mounted
   `SK6812 SIDE-A` edge LEDs are modelled as 4.0 x 1.6 x 1.0 envelopes at `y = 0..1.6`, `z = 6.5..7.5`).
3. **USB plug depth varies by cable.** The modelled overmold front face sits 0.1 past the mouth, 0.1
   inside the back wall. A cable whose overmold stops further out only gains clearance; one that goes
   deeper than the mouth does not fit any receptacle.
4. Screws clamp the PCB between the base bosses (dia 4.6) and top standoffs (dia 4.0); both faces of
   the Rev 1 PCB keep the 5.0 mm mounting-hole keepout clear.
5. **Tight:** the OLED board pocket keeps 1.003 mm to the key-well floor (limit 1.0). ISO 2768-m
   position tolerance could take it under 1.0.
6. No 2D drawings; the STEP files and this note are the order.

## Files

| Path | What |
|---|---|
| `build.py` | `check`, `export`, `render`, `all` |
| `greycode_case/spec.py` | reads `board.toml`; every case and bought-part dimension |
| `greycode_case/parts.py` | top shell, base, knob, light strip (direct-view 45-degree OLED window) |
| `greycode_case/reference.py` | PCB, switches, keycaps, sockets, EC11, OLED, USB-C, screws (envelopes) |
| `greycode_case/checks.py`, `measure.py` | checks, self-test, report |
| `greycode_case/export.py`, `render.py`, `raster.py` | STEP/STL with read-back; numpy rasteriser for the PNGs |
| `exports/` | `top`, `base`, `knob`, `light_strip` `.step` + `.stl`, `assembly.step`, `checks.json` |
