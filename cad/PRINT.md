# greycode case, printed variant (FDM)

> **Status: export-ready FDM printed case variant (STEP & STL in `cad/exports_print/`) matched to the production Rev 1 PCB in `board.toml`.**
> All geometric, print-fit, overhang, and bed-orientation checks pass.
> Before slicing, measure your fasteners, update `[fasteners]` in `greycode_print/print.toml`, and
> regenerate with `just cad-print`.
> This variant builds directly on the shared `board.toml` contract and the CNC case
> ([README.md](README.md)).

**Before slicing:** buy the seven screws below, measure one with calipers, put head height, head
diameter, length, and point length into `greycode_print/print.toml`, then run `just cad-print`.

![hero](../docs/images/cad_print/hero.png)

## Print it

1. Buy the parts in [What to buy](#what-to-buy).
2. Measure a screw, edit `[fasteners]` in `print.toml`, run `just cad-print` (45 s measured). No
   `FAIL` line may appear.
3. Slice `cad/exports_print/*.stl` as they are. Each one already lies on its bed face. Settings are
   in [Slicer settings](#slicer-settings).
4. Print the base first (no supports). Measure the rows in [MEASURE](#measure).
5. Assemble: light strip into the base's front light channel, PCB onto the base bosses, top shell on, seven screws.

## Run it

```bash
cad/.venv/bin/python -B cad/build_print.py check    # all checks, writes cad/exports_print/checks.json, exit 1 on a failure
cad/.venv/bin/python -B cad/build_print.py export   # STEP + STL per part, assembly.step, each file read back
cad/.venv/bin/python -B cad/build_print.py render   # PNGs into docs/images/cad_print/
cad/.venv/bin/python -B cad/build_print.py all      # the three above (just cad-print; 45 s measured)
cad/.venv/bin/ruff check cad/greycode_print cad/build_print.py
```

`check` alone is `just cad-print-check` (21 s measured). `-B` keeps Python from rewriting the CNC
package's bytecode. The model reads `board.toml` and `greycode_print/print.toml` at run time.

## Parts

| Part | Made how | Face on the bed | Supports | Size on the bed (mm) | Volume |
|---|---|---|---|---|---|
| Top shell | printed, PETG | top face (turned over) | key well, lens recess | 77 x 107 x 8.5 | 28.31 cm^3 |
| Base | printed, PETG | underside | none | 77 x 107 x 9.1 | 28.66 cm^3 |
| Knob | printed, PETG | top face (turned over) | none | 22 dia x 16.6 | 5.67 cm^3 |
| Light strip | printed, translucent PETG | either wide face | none | 60 x 4.1 x 2.8 | 0.66 cm^3 |
| Lens | cut from 1.0 sheet | if printed: the face that shows | none | 34.02 x 19.3 x 1.0, R0.8 | 0.66 cm^3 |

Volumes are solid volumes from the check output: 62.64 cm^3 for the three PETG parts, before infill
savings and supports. PLA is allowed for them (guess: it cracks sooner round a formed thread).
The strip can also be frosted acrylic from 2.8 sheet, as in the CNC case. The lens can also
be printed in clear PETG (guess: its haze blurs the display, the lens sits 1.6 above the glass).

![parts on the bed](../docs/images/cad_print/print_orientation.png)

The five parts as they lie on the bed, seen from under it (left and right are swapped). Light: bed
contact. Orange: hangs over, so it needs support or bridges. A layout for the picture, not one job.

| | |
|---|---|
| ![exploded](../docs/images/cad_print/exploded.png) | ![top](../docs/images/cad_print/top.png) |
| ![section](../docs/images/cad_print/section_knob_oled.png) | ![underside](../docs/images/cad_print/underside.png) |

## What differs from the CNC case, and why

Rule: as the CNC case, unless a print would fail, fit badly or be weak, or the feature exists only
for a cutting tool. CNC values are from [README.md](README.md).

**Top shell**

| Feature | CNC | Print | Why |
|---|---|---|---|
| Switch cut-outs | 14.0, R1.5 dog-bones | 14.1, square corners | Printed openings come out small (guess 0.05 per side). Dog-bones exist for an end mill |
| Standoffs | dia 4.0 | dia 4.6 | 3 lines (1.2) round a formed thread; 4.0 leaves 1.0. Still 0.2 inside the 5.0 keep-out |
| Threads | M2 tapped 3.0 deep, drill 1.6 x 3.5 with point | blind pilot dia 1.8 x 4.2, flat end | A 0.4 pitch thread is two layers of plastic. The screw forms its own |
| Lens recess | 1.0 deep, ledge 1.7 thick | 1.3 deep, ledge 1.4 thick | The seat prints on support and sags; tape adds height (guess 0.3 together) |
| Bushing hole | dia 7.4 | dia 7.8 | Hole shrink, first-layer spread and seven printed bosses' position error |
| Mouths on the top face | edges broken 0.1 to 0.2 | 0.3 x 45 degree chamfer on key well, lens recess, bushing hole | These mouths lie on the bed; the first layer spreads into them |

**Base**

| Feature | CNC | Print | Why |
|---|---|---|---|
| Floor | 2.4 | 2.3 | 2.4 is between layers and can print as 2.5, which the CNC notes put 0.186 from the USB plug |
| Shadow gap, light channel | 2.9 tall (z 6.2 to 9.1); slot 56.2, ear pocket 60.2 | 3.0 tall (z 6.1 to 9.1); 56.4, 60.4 | Strip fit 0.2 per side and in height; floor at z 6.1 lands on a 0.2 layer boundary with zero overhang |
| Screw seats | dia 4.0 x 1.1 counterbore, 90 degree seat | dia 4.4 x 0.3 counterbore, 90 degree seat | Printed mouth shrinks; shallower so a 12 mm screw reaches further. Underside down the seat is a 45 degree cone: no support |
| USB opening | 13.0 x 7.0, z 2.4 to 9.4, 0.3 notch in the top shell | 13.4 x 7.4, z 2.2 to 9.6, 0.5 notch | 0.25 round a guessed overmold is inside print error |
| Boss foot | z 2.4 | z 2.3 | Follows the floor |

**Knob, lens, strip, screws**

| Feature | CNC | Print | Why |
|---|---|---|---|
| Knob D-bore | 6.05 / 4.55 across the flat | 6.2 / 4.7 | 0.025 radial is far under FDM tolerance; 0.10 slides on, the grub screw holds |
| Grub screw hole | M3 tapped, drill 2.5 | pilot dia 2.8 | The M3 x 3 grub screw forms its thread (guess) |
| Lens | 34.22 x 19.5, R0.9, flush | 34.02 x 19.3, R0.8, 0.3 under the top face | Fit 0.2 per side for a hand-cut or printed part |
| Light strip | laser-cut frosted acrylic (2.8 mm) | same solid, printed flat in translucent filament, 14 layers | Only the making changes |
| Screws | 7 x ISO 10642 M2 x 10 | 7 x thread-forming 2.0 x 12, countersunk | See [Fasteners](#fasteners) |

**Kept as the CNC case:** outline 77 x 107 with R6 corners; the z stack (base 0 to 9.1, PCB 7.5 to
9.1, top shell 9.1 to 17.6, plate top 14.1, web 1.5); 5.0 wall; both 0.6 chamfers; key well; cavity
and base pocket; OLED and encoder pockets and the window; feet pockets; base bosses dia 4.6; knob
body, chamfers, counterbore, flutes and grub-screw height (z 24.2); every inside-corner radius.
The CNC inside-corner check is not run: there is no cutter whose reach it could judge.

## Fasteners

One system: seven thread-forming screws for thermoplastics from the underside, through base boss
and PCB hole, into a printed pilot hole in each standoff. Same direction and stack as the CNC case.

1. **Seat.** The head's 90 degree cone sits on the base's 90 degree seat, so the head *height* sets
   the depth, not its diameter. Head 1.2 high: head face 0.3 above the underside, tip at z 12.3.
2. **In the standoff.** 3.2 with the point (min 3.0), 2.3 of full thread behind a 0.9 point (min 2.0).
   The tip stops 1.0 short of the pilot end (min 0.5). 0.8 of skin closes the key-well floor above.
3. **Head heights 0.9 to 1.3** still pass: worst 3.1, 2.2, 0.7, and a head face 0.2 above the underside.
4. **Round the thread.** 1.297 of plastic in the standoff (min 1.2). 0.1 radial play in the PCB hole.
5. **Tightening.** Until the head seats, then stop (guess: 0.1 to 0.15 N m). On re-assembly turn
   backwards until the screw drops into the old thread.

Note on engagement: standard thermoplastic thread-forming guidelines (e.g. EJOT PT) recommend 2d
(4.0 mm) engagement, which does not fit in the 5.0 mm standoff above the PCB once the 0.8 mm
key-well skin and tip margin are reserved. Because these seven screws only clamp the shells together
under light load, 3.2 mm total (2.3 mm full thread) is used instead.

The knob keeps its M3 x 3 grub screw onto the shaft's flat. Its thread only holds the knob on; the
D-bore carries the torque. The 1.094 between that thread and the counterbore is a skin in the layer
plane, judged against the 0.8 skin limit.

Rejected alternatives: heat-set inserts (an M2 insert requires a boss larger than the 5.0 mm PCB
keep-out); captive M2 nuts (4.6 mm across corners leaves no wall in a dia 4.6 standoff); pan heads
(their flat seat needs support).

## What to buy

1. **7 x thread-forming screw for thermoplastics:** thread dia 2.0, 90 degree countersunk, 12 long
   overall, **blunt tip** (PT type, or "flat tail"). Head up to dia 4.0 and 0.9 to 1.3 high.
   Typically sold as M2 x 12 countersunk self-tapping screws for plastic. Avoid ST2.2 (too wide for
   the 2.2 mm PCB mounting holes) and pointed gimlet tips (their tapered point consumes 1.5 to
   2.0 mm of the 3.2 mm standoff engagement and fails the full-thread check).
2. **1 x ISO 4029 M3 x 3 cup-point grub screw**, 1.5 mm hex key, as the CNC case.
3. **4 x 8 mm round silicone bumpers**, as the CNC case (MEASURE).
4. **Filament:** PETG for top, base, knob; translucent (natural or clear) PETG or PLA for the strip.
5. **Lens:** 1.0 clear or smoked acrylic or PETG sheet, cut to 34.02 x 19.3 with R0.8 corners.
   Double-sided tape or glue for the ledge.

## Slicer settings

The model assumes: 0.4 nozzle, 0.4 line width, 0.2 layers, bed at least 180 x 180, supports allowed.

| Part | First layer | Supports | Bridges without support |
|---|---|---|---|
| Top shell | 0.3 | Key well under the plate web: 1590.2 mm^2, 3.5 up. Lens recess under the ledge: 152.7 mm^2, 1.3 up | - |
| Base | 0.3 | none | Four feet-pocket ceilings (55.4 mm^2 each, 0.6 up); two upper arcs of the USB opening (the other 7.3 of 228.9) |
| Knob | 0.2 | none | Top of the grub-screw pilot (19.3 mm^2); 30 flute ends (0.4 each) |
| Light strip | 0.2 | none | - |
| Lens, if printed | 0.2 | none | - |

1. **First layer 0.3 on top and base.** It puts plate top, joint, floor and PCB seat on layer
   boundaries. With 0.2 the layer check fails on purpose.
2. **Plate web.** In the preview, look for 7 layers (1.4) in the web between the keys: with sag on
   the support it lands near 1.5. 8 layers (1.6) plus sag may keep a switch from latching (guess).
   Support Z gap: at most one layer (guess).
3. **Shrink.** Calibrate XY shrink compensation for the filament. 0.25 % of shrink uses up the
   0.1 play of the screws in the PCB holes.
4. **Walls.** Enough perimeters that the dia 4.6 standoffs and bosses print solid (guess: 3).
5. **Strip:** solid infill, so the light crosses it in the layer plane.

Other orientations were measured: the top shell joint-face down hangs over 4606.8 mm^2 (1742.9 as
chosen), the base turned over 6521.1 (228.9), the knob bottom-down 87.8 (32.4).

## Checks

`build_print.py check` on Rev 1 (`v1.0.1`), exact output:

```text
printing: FDM, 0.4 nozzle, 0.2 layers, PETG or PLA, bed 180.0 x 180.0, supports allowed
self-test, shared measures: 20 of 20 judged right
self-test, print measures: 29 of 29 judged right
soundness: 51 of 51 parts are one valid closed solid
interference (at rest): 1275 pairs, 0 clashes
interference (keys and knob pressed (moving parts only)): 495 pairs, 0 clashes
  keycaps at rest to top shell: 2.743 mm (min 0.4)
  keycaps pressed to top shell: 0.828 mm (min 0.4)
  knob pressed to top shell: 0.3 mm (min 0.2)
  hot-swap sockets to base: 1.511 mm (min 0.3)
  side LEDs to base: 0.64 mm (min 0.2)
  side LEDs to light strip: 0.6 mm (min 0.2)
  side LEDs within light strip Z span: 0.4 mm (min 0.0)
  side LEDs within light strip front aperture X span: 1.0 mm (min 0.0)
  USB plug overmold to top shell: 0.45 mm (min 0.2)
  USB plug overmold to base: 0.367 mm (min 0.2)
  USB plug overmold above the case underside (table plane, feet excluded): 2.65 mm (min 0.0)
  USB plug overmold in the opening (radial, inside the back wall): 0.367 mm (min 0.2)
  standoff and base boss inside pcb.hole_keepout_diameter (radial margin): 0.2 mm (min 0.0)
  lens to its recess wall (per side): 0.2 mm (min 0.2)
  lens top under the top face: 0.3 mm (min 0.2)
  light strip to base channel walls (per side): 0.2 mm (min 0.2)
  light strip top to top shell: 0.2 mm (min 0.2)
  PCB edge to base pocket wall: 0.5 mm (min 0.2)
  encoder shaft to knob bore (radial): 0.1 mm (min 0.1)
  bushing to its hole (radial): 0.4 mm (min 0.2)
  EC11 body to its pocket: 0.2 mm (min 0.2)
  OLED module to its pockets: 0.2 mm (min 0.2)
  switch bodies to their cut-outs (per side): 0.075 mm (min 0.05)
  switch bodies to standoffs and cavity wall: 0.675 mm (min 0.2)
  bed mouths stand back (key well, lens recess, bushing hole): 0.3 mm (min 0.3)
  screw in the standoff, point included: 3.2 mm (min 3.0)
  full thread in the standoff: 2.3 mm (min 2.0)
  screw tip below the pilot end: 1.0 mm (min 0.5)
  screw head face above the underside: 0.3 mm (min 0.2)
  screw in the standoff, point included, worst for heads 0.9 to 1.3 high: 3.1 mm (min 3.0)
  full thread in the standoff, worst for heads 0.9 to 1.3 high: 2.2 mm (min 2.0)
  screw tip below the pilot end, worst for heads 0.9 to 1.3 high: 0.7 mm (min 0.5)
  screw head face above the underside, worst for heads 0.9 to 1.3 high: 0.2 mm (min 0.2)
  skin above the pilot holes (key-well floor): 0.8 mm (min 0.8)
  screw thread in the PCB hole (radial play): 0.1 mm (min 0.05)
  screw head in its counterbore (radial): 0.3 mm (min 0.2)
  standoff diameter over twice the thread: 0.6 mm (min 0.0)
  M2 pilot to thread diameter: 0.9 (range 0.8 to 0.9)
  M3 grub-screw pilot to thread diameter: 0.933 (range 0.85 to 0.95)
  hole pattern: holes 1 and 7 are 80.32 mm apart; 0.25 % of shrink uses up the 0.1 mm play in the PCB holes
wall top: thinnest 0.8 mm at [61.91, 57.56, 14.1] (6000 samples, min 0.8)
wall base: thinnest 1.099 mm at [64.27, 56.66, 6.2] (6000 samples, min 0.8)
wall knob: thinnest 1.0 mm at [53.03, 77.7, 34.0] (6000 samples, min 0.8)
wall light strip: thinnest 1.9 mm at [62.39, -2.5, 8.15] (6000 samples, min 0.8)
wall lens: thinnest 1.0 mm at [32.54, 74.96, 17.3] (6000 samples, min 0.8)
plastic between cuts top: 0.8 mm, key well / M2 pilot 1 envelope (min 0.8)
plastic between cuts base: 1.216 mm, foot 4 / M2 countersunk 7 envelope (min 0.8)
plastic between cuts knob: 1.062 mm, flutes / M3 set screw envelope (min 0.8)
screw holes top: 7, least plastic 1.297 mm (M2 pilot 1, min 1.2)
screw holes base: 7, least plastic 1.094 mm (M2 countersunk 1, min 0.8)
screw holes knob: 1, least plastic 1.094 mm (M3 set screw, min 0.8)
plate top (printed, PETG): top face on the bed, 77.0 x 107.0 x 8.5 mm, 28.31 cm^3, first layer 0.3
  stl: 13834 triangles, watertight True, lowest point 0.0, bed contact 3780.9 mm^2, volume off by 1.6e-05
  overhang: 1742.9 mm^2 in 2 regions (max 1800; the other way up 4085.0): 1590.2 at height 3.5, 152.7 at height 1.3
  supports: key well, under the plate web; lens recess, under the ledge
  fit faces, must be on a layer boundary: plate top 3.5, joint 8.5
  WARN between layers: plate underside at 5.0: the 1.5 web is 7.5 layers: it prints 1.4 or 1.6 (MX plate 1.5 +/- 0.1, MEASURE)
  WARN between layers: USB notch at 8.0: the notch is 0.4 or 0.6 deep; the plug keeps its room either way
plate base (printed, PETG): bottom face on the bed, 77.0 x 107.0 x 9.1 mm, 28.66 cm^3, first layer 0.3
  stl: 17966 triangles, watertight True, lowest point 0.0, bed contact 7666.6 mm^2, volume off by 1.1e-05
  overhang: 227.7 mm^2 in 6 regions (max 240; the other way up 7040.1): 55.4 at height 0.6, 55.4 at height 0.6, 55.4 at height 0.6, 55.4 at height 0.6
  supports: none
  fit faces, must be on a layer boundary: floor 2.3, light channel floor 6.1, PCB seat 7.5, joint 9.1
  WARN between layers: feet pocket ceilings at 0.6: pockets 0.5 or 0.7 deep; soft bumpers take it
  WARN between layers: USB opening, lower edge at 2.2: it lands 0.1 low or high; at 2.3 it is level with the pocket floor
plate knob (printed, PETG): top face on the bed, 22.0 x 22.0 x 16.6 mm, 5.67 cm^3, first layer 0.2
  stl: 9520 triangles, watertight True, lowest point 0.0, bed contact 339.7 mm^2, volume off by 3.8e-04
  overhang: 32.4 mm^2 in 31 regions (max 40; the other way up 87.8): 19.3 at height 11.85, 0.4 at height 8.3, 0.4 at height 8.3, 0.4 at height 8.3
  supports: none
  WARN between layers: flute ends at 8.3: the fluted band starts 0.1 early or late; looks only
plate light strip (printed, translucent PETG): bottom face on the bed, 60.0 x 4.1 x 2.8 mm, 0.66 cm^3, first layer 0.2
  stl: 36 triangles, watertight True, lowest point 0.0, bed contact 236.8 mm^2, volume off by 4.0e-08
  overhang: 0.0 mm^2 in 0 regions (max 0; the other way up 0.0)
  supports: none
plate lens (sheet, 1.0 clear or smoked sheet): bottom face on the bed, 34.02 x 19.3 x 1.0 mm, 0.66 cm^3, first layer 0.2
  stl: 524 triangles, watertight True, lowest point 0.0, bed contact 656.0 mm^2, volume off by 1.3e-06
  overhang: 0.0 mm^2 in 0 regions (max 0; the other way up 0.0)
  supports: none
```

`build_print.py export`: STEP files are in case coordinates, the frame of `cad/exports/`, so the two
variants overlay. STL files lie on the bed face. Exact lines:

```text
  top.step: 1 solids, valid True, volume off by 1.6e-14
  top.stl: 13834 triangles, watertight True, top face on the bed (lowest point 0.0, contact 3780.9 mm^2), volume off by 1.6e-05
  base.step: 1 solids, valid True, volume off by 5.9e-15
  base.stl: 17966 triangles, watertight True, bottom face on the bed (lowest point 0.0, contact 7666.6 mm^2), volume off by 1.1e-05
  knob.step: 1 solids, valid True, volume off by 5.2e-14
  knob.stl: 9520 triangles, watertight True, top face on the bed (lowest point 0.0, contact 339.7 mm^2), volume off by 3.8e-04
  light_strip.step: 1 solids, valid True, volume off by 1.7e-16
  light_strip.stl: 36 triangles, watertight True, bottom face on the bed (lowest point 0.0, contact 236.8 mm^2), volume off by 4.0e-08
  lens.step: 1 solids, valid True, volume off by 2.6e-15
  lens.stl: 524 triangles, watertight True, bottom face on the bed (lowest point 0.0, contact 656.0 mm^2), volume off by 1.3e-06
  assembly.step: 51 solids, valid True, volume off by 2.4e-14
exported 5 parts and assembly.step to cad/exports_print; 0 faults reading them back
```

What each check does. Rows not listed work as in [README.md](README.md), on the print solids.

| Check | How | Limit |
|---|---|---|
| Walls, plastic between cuts | the CNC measures | 0.8: 2 lines, or 4 layers |
| Screw holes | plastic within t of the thread or seat, as the CNC measure | M2 pilots 1.2 (3 lines); base holes 0.8; knob grub screw 0.8 (a skin) |
| Printed fits | BRep distance. Lens lifted 0.5 and PCB lifted 1.0, so only the side gap counts. Encoder, switches and shell cut at a height to tell body, bushing and standoffs apart | drop-in 0.2, sliding 0.1, switch 0.05 per side |
| Bed mouths | the hole in the bed face against the cut it belongs to, four sides | 0.3 |
| Fasteners | arithmetic on `print.toml` and `board.toml`; again at both ends of `head_height_range` | in the standoff 3.0, full thread 2.0, tip 0.5, head face 0.2, skin 0.8 |
| Pilot ratios | pilot over thread diameter, as modelled | M2 0.80 to 0.90; M3 0.85 to 0.95 (guess) |
| Plate: STL | the mesh the export writes (0.01 mm), read back | closed, lowest point 0, bed contact, volume within 0.5 % |
| Plate: overhang | triangles of that mesh facing down more than 45 + 3 degrees from vertical, off the bed; regions by adjacency | budget per part in `print.toml` |
| Plate: bed | footprint plus 5.0 per side | 180 x 180 |
| Plate: layers | flat horizontal faces of the turned solid on the grid first layer + n x 0.2 | fit faces must be on it; any other face off it must be named in `[[off_grid]]` (WARN) |
| Self-test | 29 known shapes and numbers through the same functions | all judged right |

Limits of the checks: the overhang measure does not tell a bridge from a face that needs support;
that split is judgement. The layer check sees flat faces only. The mouth check compares bounding
boxes. The wall check samples. Nothing checks strength, warping or the formed threads.

**Rows with no margin** (limit equals value): skin above the pilots 0.8, with wall top and plastic
between cuts top (the same skin); M2 pilot ratio 0.90; lens, strip, EC11 body and OLED module 0.2;
shaft to bore 0.1; head face 0.2 for a head 1.3 high; bed mouths 0.3 (the chamfer itself).

## MEASURE

The bought screws, before printing:

| What | Value used | Where |
|---|---|---|
| Head height | 1.2 | `fasteners.head_height` |
| Head diameter | 3.8 (passes up to 4.0) | `fasteners.head_diameter` |
| Length overall | 12.0 | `fasteners.screw_length` |
| Point without full thread | 0.9 (guess) | `fasteners.point_length` |

The first print:

| What | Value used | Where |
|---|---|---|
| Pilot hole in a standoff | 1.8 modelled; 1.6 to 1.7 wanted (guess) | `fasteners.pilot_diameter` |
| One switch in a cut-out | 14.1 | `fit.switch_cutout` |
| Plate web at a cut-out | 1.5; expect 1.4 or 1.6 | open point 1 |
| Knob bore on the shaft; grub screw hole | 6.2 / 4.7; 2.8 | `fit.knob_bore`, `fasteners.set_screw_pilot` |
| Pilot 1 to pilot 7, centre to centre, both shells | 80.32 +/- 0.1 | slicer XY shrink compensation |
| Lens in its recess | 0.2 per side, 0.3 under the top face | `fit.lens`, `fit.lens_seat` |

Builder-supplied component checks from the CNC case ([README.md](README.md#measure)) also apply
here: EC11 encoder, OLED module and header, USB cable overmold, keycaps, switches, and bumpers.

## Open points

1. **Plate web lands between layers.** 1.5 is 7.5 layers: it prints 1.4 or 1.6, on a face that sits
   on support. 1.6 plus sag may keep a switch from latching. Modelling the web at 1.4 would fix the
   layer count but depart from the 1.5 mm MX plate standard; test-fit a switch on the first print.
2. **Skin over the pilots.** Its first layers print on support, so fewer than 4 sound layers are
   likely. Once the head is measured at 1.1 or more, `pilot_depth = 4.0` gives a 1.0 skin and still
   0.7 at the tip.
3. **Shrink against the PCB.** See slicer note 3. The PCB hole pattern is fixed by the Rev 1 PCB.
4. **Tight pockets.** OLED and encoder pockets keep the CNC case's 0.2 at their corners.
5. **No BOOT or RESET holes in this stock base floor**, as in the stock CNC case (PCB switches at
   `(42.0, 63.6)` and `(8.0, 87.0)`); see [`VARIANTS.md`](VARIANTS.md) for the three Signature
   Edition variants with Ø2.6 mm underside `BOOT` and `RESET` pinholes.

Not covered by automated checks: boss/thread mechanical strength, filament warping, and a standalone
fit-test coupon.

## Files

| Path | What |
|---|---|
| `build_print.py` | `check`, `export`, `render`, `all` |
| `greycode_print/print.toml` | every number of the variant: printing, limits, fits, fasteners, parts, accepted off-grid faces |
| `greycode_print/spec.py` | loads `print.toml`; sizes that follow from it; PCB contract through `greycode_case.spec` |
| `greycode_print/parts.py` | top shell, base, knob, lens (the strip is the CNC solid) |
| `greycode_print/reference.py`, `assembly.py` | thread-forming screws in place of the M2 screws; the whole pad |
| `greycode_print/plate.py` | bed orientation, slicer mesh, overhang, bed fit, layer boundaries |
| `greycode_print/checks.py` | checks, self-test, report |
| `greycode_print/export.py`, `render.py` | STEP/STL with read-back; pictures |
| `exports_print/` | `top`, `base`, `knob`, `light_strip`, `lens` `.step` + `.stl`, `assembly.step`, `checks.json` |
