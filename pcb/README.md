# PCB

**Rev 1 (Final PCB) — Production-Verified on PCBWay.** 4 of 4 fabricated and bottom-side SMT-assembled
boards have been tested and verified with zero defects:

- 4-layer 1.6 mm FR-4 PCB, USB-C (`HRO TYPE-C-31-M-12`), 5.1 kΩ CC resistors, `USBLC6-2SC6` ESD
  protection, 27 Ω D+/D- series resistors, 500 mA polyfuse, `AP2112K-3.3` 3.3 V LDO, and RP2040
  internal 1.1 V VREG
- RP2040 MCU (with exposed-pad ground vias) and 12 MHz `ABM8-272-T3` crystal
- `W25Q128JVSIQ` 16 MB QSPI flash (UF2 flashing and boot verified on all 4 boards)
- QMK/Vial firmware (`firmware/dist/greycode_vial.uf2`) flashed and enumerated cleanly over USB
  (`1209:0001`, `worxbend` / `greycode`, `vial:f64c2b3c`) on all 4 boards
- `74LVC1T45` 3.3 V → 5 V level shifter, 330 Ω series resistor, and all 15 RGB LEDs per board
  (9 reverse-mount `SK6812MINI-E` in milled cutouts + 6 front-edge `SK6812 SIDE-A` = 60/60 LEDs
  across 4 boards) lit cleanly with correct polarity and zero defects
- `HanElectricity CPG151101S11-2` MX hot-swap sockets assembled on the bottom face

The board is fully generated from code. Nothing in `pcb/kicad/` is drawn by hand: `make -C pcb place`
writes the schematic, the placed and routed board, and the images in `docs/images/pcb/` from two
inputs — `board.toml` (outline, holes, positions, GPIOs) and `pcb/gen/circuit.py` (parts and nets).

<img src="../docs/images/pcb/render-top.png" alt="top face, bare board" width="48%"> <img src="../docs/images/pcb/render-bottom.png" alt="bottom face, bare board" width="48%">

<img src="../docs/images/pcb/assembled-angle.png" alt="populated board, key side" width="48%"> <img src="../docs/images/pcb/assembled-bottom.png" alt="populated board, underside" width="48%">

The 3D part models (`gen/models.py`) are simplified block models showing placement and board side,
not exact mechanical drawings for clearance measurement.

## Status

KiCad checks run with KiCad 9.0.9 in Docker; Python tests and Rev 1 hardware verified on 2026-12-29.

| Check | Result | Command |
|---|---|---|
| Real hardware (Rev 1) | **4 of 4 PCBWay-assembled boards verified (2026-12-29)** — 0 defects across USB-C, power rails, RP2040, crystal, QSPI flash, QMK/Vial boot, level shifter, 60/60 RGB LEDs, and hot-swap sockets | Hardware bring-up |
| Placement, routing | 96 footprints, 55 nets; 915 tracks, 221 vias, 1368.9 mm; **0 unrouted pads** | `make -C pcb place` |
| Placement self-checks | All 9 per-key LED pads match the datasheet lens view with silkscreen bar at pin 1; every plated slot is at least 2:1; no copper within 0.5 mm of the outer edge | `make -C pcb place` |
| Schematic ERC (all severities) | 0 errors, 0 warnings | `make -C pcb place` |
| Schematic netlist vs `circuit.py` | 272 pins match | `make -C pcb place` |
| DRC with schematic parity | 0 violations, 0 unconnected pads, 0 footprint errors | `make -C pcb check` |
| DRC at all severities | Only 3 accepted findings (J1, J2, and ENC1 intentionally differ from stock library copies: trimmed silkscreen on J1/J2, lengthened lug slots on ENC1) | `make -C pcb place` |
| Board vs `board.toml` | 8 groups match: outline, 7 holes with keep-outs, 9 keys, knob, OLED header (`OLED_PINS` order), USB-C (mouth 0.50 mm over), 15 LEDs, 15 GPIOs connected and 15 open | `make -C pcb check` |
| Rebuild repeatable | Two `place` runs produce byte-identical boards, sha256 `05e94342...c158` | `make -C pcb repeat` |
| Order files | 78 machine-placed parts on 22 BOM lines; Gerbers, drill files, BOM, and CPL agree with the board | `make -C pcb fab` |
| Plain tests | 51 pass (router 15, schematic writer 19, circuit vs `board.toml` and firmware 12, order files 5) | `make -C pcb test` |

## Commands

| Command | Does | Time |
|---|---|---|
| `make -C pcb place` | Schematic, ERC, netlist compare, placement checks, routing, pours, DRC, length checks, contract, renders. Fails on any unrouted pad after writing `routing.txt`. | ~4 min |
| `make -C pcb check` | `kicad-cli pcb drc --schematic-parity`, fails on any error or unconnected item; then runs the `board.toml` contract check | ~30 s |
| `make -C pcb fab` | Generates Gerbers, drill files, `greycode-gerbers.zip`, BOM, and CPL into `pcb/fab/`, then verifies they match the board | ~30 s |
| `make -C pcb test` | Plain Python, no Docker: netlist self-check and 51 unit tests | ~2 s |
| `make -C pcb repeat` | Runs `place` twice and `cmp`s the resulting board files | ~8 min |
| `make -C pcb order` | Re-searches routing order after moving parts or pins; rewrites `gen/route_order.txt` | ~12 min |

KiCad runs in the pinned container `kicad/kicad:9.0.9` through `pcb/kicad.sh`.

## Circuit

[Schematic PDF](../docs/images/pcb/schematic.pdf), [SVG](../docs/images/pcb/schematic.svg). One A3 sheet,
generated from `circuit.py` with KiCad's stock library symbols (RP2040, W25Q128JVS, AP2112K-3.3,
USBLC6-2SC6, SN74LVC1T45DBV, USB-C 16P, EC11). `schematic.check_mcu_pins` verifies every RP2040 pin
in `circuit.py` against KiCad's RP2040 symbol.

| Block | Parts |
|---|---|
| MCU | RP2040 (QFN-56, bottom face), W25Q128JVSIQ on QSPI, ABM8-272-T3 12 MHz crystal with 15 pF load caps and 1 kΩ series resistor, per "Hardware design with RP2040" |
| MCU supply | 100 nF on each IOVDD, DVDD, USB_VDD, and ADC_AVDD pin; 1 µF on VREG_VIN and VREG_VOUT (internal 1.1 V regulator); TESTEN to GND |
| USB & power | HRO TYPE-C-31-M-12 (bottom face, centred on `usb_x`), 5.1 kΩ on CC1/CC2, USBLC6-2SC6 ESD, 27 Ω on D+/D-, TECHFUSE nSMD050 500 mA polyfuse, AP2112K-3.3 LDO |
| Buttons | BOOT: QSPI_SS to GND through 1 kΩ. RESET: RUN to GND (uses RUN's internal pull-up). Both TS-1187A on the bottom face |
| Keys | 9 MX hot-swap sockets on the bottom face, each between its GPIO and GND, no diodes. HanElectricity CPG151101S11-2 (LCSC C49352235) on Kailh CPG151101S11-compatible footprint |
| Knob | Alps EC11E18244AU (or compatible 20 mm D-shaft vertical EC11 with switch) at `pcb.knob`: A, B, push to GPIO 12/13/11, C and S2 to GND (internal pull-ups); top face, hand-soldered |
| OLED | 1x4 header `GND, VCC (3.3 V), SCL, SDA` on GPIO 15/14 (I2C1), 4.7 kΩ pull-ups; top face, hand-soldered |
| LEDs | 74LVC1T45 (A at 3.3 V, B at 5 V, DIR high) then 330 Ω series resistor, driving one chain: 9 × SK6812MINI-E reverse-mounted under the keys, then 6 × SK6812 SIDE-A on the front edge, 100 nF each. Chain order matches `keyboard.json` (checked by tests) |
| Probe pads | SWCLK, SWDIO, GND, 5V, 3V3, 1V1 on the bottom face |

## Board

66 × 96 mm, 1.5 mm corner radius, 1.6 mm thick, 4 layers, seven M2 mounting holes with 5 mm keep-outs
on every copper layer (rule areas), all driven from `board.toml`. Every SMT component sits on the
bottom face for single-side assembly. The EC11 rotary encoder and 1.3" OLED header are top-side
through-hole parts soldered by the builder.

| Layer | Use |
|---|---|
| F.Cu | Crossing signals, ground pour |
| In1.Cu | 5 V plane; 3.3 V island over the strip behind the keys; 1.1 V island under the MCU with a lobe to its decoupling capacitors |
| In2.Cu | Unbroken ground plane |
| B.Cu | All machine-placed SMT parts, most tracks, ground pour |

Drawings: [top](../docs/images/pcb/copper-top.svg), [power](../docs/images/pcb/copper-power.svg),
[ground](../docs/images/pcb/copper-ground.svg), [bottom](../docs/images/pcb/copper-bottom.svg),
assembly [top](../docs/images/pcb/assembly-top.svg), [bottom, mirrored](../docs/images/pcb/assembly-bottom.svg).

Design rules (`layout.py`, written into `kicad/greycode.kicad_pro`): 0.15 mm track and clearance,
0.6/0.3 mm vias, 0.5 mm copper to the outer edge (clears V-cut tooling rails cleanly), and 0.3 mm
from pads and pours to the milled LED cutouts.

Routing: `gen/router.py` is a two-layer grid router. `gen/route.py` runs it in deterministic stages:
four ground vias in the MCU exposed pad, every MCU supply pin with its capacitor and hand-placed
vias, crystal and ESD ground vias, SWD/RUN escapes, USB and crystal nets, VBUS, QSPI flash, plane
fan-out vias for remaining supply pads, LED links within each row, MCU signal escapes one pin at a
time, and remaining signals shortest-first. `gen/route_order.txt` (found by `make -C pcb order`)
schedules `I2C_SCL`, `I2C_SDA`, and `ENC_B` first.

Routed lengths (`routing.txt`): USB connector to MCU D+ 23.42 mm, D- 21.32 mm; XIN 6.40 mm, XOUT
8.10 mm, XTAL_DRIVE 3.75 mm; QSPI 4.86 to 15.73 mm. The 15 mm QSPI limit (`route.QSPI_LENGTH_LIMIT`)
holds for every QSPI net except `QSPI_SS` (15.73 mm), which continues past the flash to the BOOT
button's 1 kΩ resistor.

## Order files (`pcb/fab/`)

Ready-to-order manufacturing outputs, production-verified on PCBWay and compatible with JLCPCB:

- `greycode-gerbers.zip` — 11 Gerber layers plus PTH and NPTH drill files (flat archive, no subfolder or `.gbrjob`)
- `bom-jlcpcb.csv` — 22 SMT BOM lines (78 machine-placed parts) with LCSC Part #, Manufacturer, and Manufacturer Part #
- `cpl-jlcpcb.csv` — pick-and-place coordinates and bottom-face rotations (`Designator, Mid X, Mid Y, Layer, Rotation`)
- `board-sha256.txt` — SHA-256 of `kicad/greycode.kicad_pcb` when the fab files were exported (`make -C pcb test` verifies they stay in sync)

Hand-soldered top-side parts (not in the SMT BOM):

- Rotary encoder: **Alps EC11E18244AU** (LCSC `C202365`), or any compatible 20 mm D-shaft vertical EC11 with push switch
- Display: **1.3" 128×64 SH1106 I2C OLED module** with 4-pin header (`GND, VCC, SCL, SDA` left-to-right); break off 4 pins from a standard 2.54 mm header strip (e.g. LCSC `C2337`) only if your module arrives without pins

## Ordering at PCBWay (verified)

These exact settings produced 4/4 defect-free Rev 1 boards on PCBWay:

1. Upload `pcb/fab/greycode-gerbers.zip`: **4 layers, 1.6 mm FR-4**.
2. Select **SMT Assembly — bottom side only** and upload `pcb/fab/bom-jlcpcb.csv` and `pcb/fab/cpl-jlcpcb.csv`.
3. During pre-production review, verify component orientation against
   [assembly-bottom.svg](../docs/images/pcb/assembly-bottom.svg): pin-1 marks on U1–U5, J1's mouth
   overhanging the back edge by 0.5 mm, and the silkscreen pin-1 bar at the chamfered corner (pin 1,
   GND) of each reverse-mount SK6812MINI-E.
4. Request baking for moisture-sensitive LEDs before reflow (SK6812MINI-E is MSL 5a; SK6812 SIDE-A
   is MSL 3).
5. After delivery, hand-solder the top-side EC11 encoder and 1.3" SH1106 4-pin OLED module, then
   flash `firmware/dist/greycode_vial.uf2` over USB-C while holding `BOOT`.

### Ordering at JLCPCB (compatible)

`pcb/fab/greycode-gerbers.zip`, `bom-jlcpcb.csv`, and `cpl-jlcpcb.csv` are already formatted for
JLCPCB's Standard PCBA workflow (LCSC part numbers, negative-Y coordinates, and bottom-face
rotations):

1. Upload `pcb/fab/greycode-gerbers.zip`: 4 layers, 1.6 mm FR-4.
2. Select **Standard PCBA, bottom side** (`SK6812MINI-E` / `C5149201` requires Standard PCBA).
3. Because Standard PCBA requires at least 70 × 70 mm and this board is 66 × 96 mm, request tooling
   rails on the two **96 mm side edges** (the USB-C mouth overhangs the back edge by 0.5 mm and the
   six edge LEDs sit flush with the front edge).
4. Enable "Confirm Parts Placement", check the bottom placement preview against
   [assembly-bottom.svg](../docs/images/pcb/assembly-bottom.svg), and request LED baking before
   reflow.

## Assembly & design notes

- **Check OLED pin order before soldering.** Header J2 is wired `GND, VCC (3.3 V), SCL, SDA` left to
  right when looking at the top face (`circuit.OLED_PINS`). Some 1.3" SH1106 modules ship with `VCC`
  and `GND` swapped — always verify the silkscreen on your module first.
- **Measure builder-supplied parts before machining a case.** Through-hole dimensions (`MEASURE` tags
  in `board.toml` for the OLED module outline/active window and EC11 shaft) vary slightly across
  vendors; check your bought parts with calipers before CNC machining or 3D printing an enclosure.
- **LED power budget.** All 15 SK6812 LEDs at full white draw up to ~0.9 A, while F1 is a 500 mA
  polyfuse (`nSMD050`). The firmware caps `max_brightness` at 160/255 by default to stay comfortably
  within USB bus and fuse limits.
- **Underside buttons.** `BOOT` sits at `board.toml` `(42.0, 63.6)` mm and `RESET` at `(8.0, 87.0)`
  mm on the bottom face; any enclosure floor needs access holes or standoffs clearing them.
- **USB-C receptacle placement.** J1 sits on the bottom face with its mouth 0.5 mm past the back
  edge (`pcb.usb_mouth_overhang` in `board.toml`).
- **Encoder lug slots.** ENC1 mounting lug slots are 3.0 × 1.5 mm in 3.6 × 2.0 mm pads to satisfy
  2:1 plated-slot fabrication minimums (~0.2 mm play per side for standard Alps EC11 lugs).
- **Decoupling & layout details.** Four ground vias sit in U1's exposed pad with paste windows kept
  0.15 mm clear of each ring (verified clean on 4/4 PCBWay boards). The 1.1 V decoupling caps
  (C8–C10) and IOVDD pin 10 cap (C2) connect through the inner power islands on `In1.Cu`. Three 1 mm
  fiducials sit on the bottom face; there are no teardrops, and thermal reliefs are on through-hole
  pads.

## Files

| Path | What |
|---|---|
| `gen/circuit.py` | Every part, its LCSC and manufacturer number, position, rotation, and nets (pure Python) |
| `gen/layout.py` | Footprints, outline, planes, keep-outs, design rules, exposed-pad paste windows, placement checks |
| `gen/router.py`, `gen/route.py`, `gen/route_order.txt` | Grid router, routing plan, routing order |
| `gen/schematic.py`, `gen/sheet_layout.py`, `gen/symlib.py`, `gen/sexpr.py` | Schematic writer |
| `gen/contract.py` | Checks the routed board against `board.toml` |
| `gen/silk.py`, `gen/models.py` | Silkscreen text, block 3D models |
| `gen/fab.py` | BOM and CPL generator and consistency checks |
| `gen/build.py` | Build entry points: `place`, `order`, `contract`, `fab` |
| `gen/test_*.py` | Plain Python unit tests |
| `kicad/` | Generated KiCad 9 project |
| `lib/` | Project footprints (`lib/SOURCES.txt`) and generated block models |
| `fab/` | Production-verified order files |
| `routing.txt`, `netlist.txt` | Generated routing report and netlist |
