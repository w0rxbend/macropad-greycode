# greycode

A 3 x 3 open-hardware macropad with a rotary encoder, OLED, and per-app profile switching.
Focus FreeCAD: the keys become views, undo, and visibility, the OLED shows their labels, and the
front edge glows orange. A build fails: the edge blinks red and shows why.

Keymaps are edited live in [Vial](https://get.vial.today). App profiles, OLED labels, accent
colours, and host actions live in one TOML file that the Linux daemon `greyd` reloads on save.

<img src="docs/images/cad/hero.png" alt="Render of the milled aluminium case: graphite shells, nine keys in a well, OLED window, knurled knob, orange light line in the front gap" width="100%">

*Render of the CNC aluminium case model.*

> **Hardware verified (Rev 1 — final PCB):** Fabricated and SMT-assembled by **PCBWay** with
> **4 of 4 boards tested and verified with zero issues** (power, USB-C, RP2040, 16 MB QSPI flash,
> QMK/Vial firmware, 3.3 V -> 5 V LED level shifter, and all 60/60 RGB LEDs across 4 boards).
> Production-verified Gerbers, drill files, BOM, and CPL are ready to order in [`pcb/fab/`](pcb/fab/).

## Status

Verified on 2026-12-29 on Rev 1 hardware and via `just test`.

| Part | State | Check |
|---|---|---|
| Real hardware (Rev 1 PCB) | **4 / 4 PCBWay-assembled boards verified, zero defects.** 4-layer 1.6 mm FR-4, USB-C (`HRO TYPE-C-31-M-12`), 5.1k CC, `USBLC6-2SC6` ESD, 27 ohm D+/D-, 500 mA polyfuse, `AP2112K-3.3` LDO, RP2040 + internal 1.1 V VREG + 12 MHz `ABM8-272-T3` crystal, `W25Q128JVSIQ` 16 MB QSPI flash, QMK/Vial firmware (`1209:0001`, `worxbend` / `greycode`, `vial:f64c2b3c`), `74LVC1T45` level shifter + 330 ohm resistor, all 60 / 60 RGB LEDs (9 `SK6812MINI-E` + 6 `SK6812 SIDE-A` per board), and bottom-side `CPG151101S11-2` MX hot-swap sockets | Hardware bring-up (4/4) |
| Firmware | QMK/Vial for RP2040 (`firmware/dist/greycode_vial.uf2`, vial-qmk `dd43959a`); UF2 flashing, boot, and USB/Vial enumeration verified on all 4 boards | `just firmware` |
| Host link (pad side) | 12 native C tests pass under ASan + UBSan (including standalone Vial keycode/OLED decoding) | `just test-firmware` |
| `greyd`, `greyctl` | 47 Rust tests pass; clippy and rustfmt clean. sway backend verified live; Hyprland and X11 tested in unit/socket tests | `just test-host` |
| Configurator | 32 Rust core tests and 9 Node UI tests pass; desktop Tauri shell builds on systems with `webkit2gtk-4.1` | `just test-configurator` |
| FreeCAD add-on | 11 unittest tests pass against a mock `greyd` (logic tested standalone; not yet run inside FreeCAD) | `just test-freecad` |
| PCB & order files | Generated KiCad 9 4-layer board (66 x 96 mm; 915 tracks, 221 vias, 0 unrouted pads; DRC, ERC, and `board.toml` contract clean; 51 generator tests pass). Gerbers, drill files, BOM, and CPL in `pcb/fab/` are production-verified on PCBWay and compatible with JLCPCB | `just pcb`, `just pcb-test`, `just pcb-fab` |
| Case (CNC, FDM & variants) | Parametric build123d models matching the verified Rev 1 PCB and caliper-measured `1.30" IIC V2.2` OLED (direct-view 45° bezel, no acrylic lens). CNC 6061-T6 (`cad/`) passes 20 / 20 self-tests with 0 clashes across 1225 at-rest and 484 pressed part pairs (50 / 50 solids); FDM variant in `cad/PRINT.md`; 3 additional Signature Edition variants (`wedge`, `monolith`, `halo`) with underside `BOOT`/`RESET` pinholes in [`cad/VARIANTS.md`](cad/VARIANTS.md) | `just cad`, `just cad-print` |
| Pin contract | 13 checks confirm firmware, `greyd`, and udev rule agree with `board.toml` | `just check` |

## What it is

| | |
|---|---|
| MCU | RP2040 (QFN-56 with exposed-pad ground vias), 12 MHz `ABM8-272-T3` crystal, `W25Q128JVSIQ` 16 MB QSPI flash |
| USB & Power | Bottom-side USB-C (`HRO TYPE-C-31-M-12`), 5.1k CC resistors, `USBLC6-2SC6` ESD, 27 ohm D+/D-, 500 mA polyfuse, `AP2112K-3.3` 3.3 V LDO |
| Keys | 9 x MX on bottom-side `CPG151101S11-2` hot-swap sockets, one GPIO each (no diodes) |
| Knob | Through-hole EC11 with push (`Alps EC11E18244AU` or compatible 20 mm D-shaft vertical EC11). Tap: mute. Hold: FN layer |
| Display | Through-hole 1.3" 128 x 64 I2C OLED (SH1106, 4-pin header `GND, VCC, SCL, SDA` left-to-right): standalone live Vial layer, 9 key labels & knob actions out of the box; extended app profile names, custom labels & alert banners when `greyd` is running |
| Lighting | `74LVC1T45` 3.3 V -> 5 V level shifter + 330 ohm resistor driving 15 RGB LEDs: 9 reverse-mount `SK6812MINI-E` per-key + 6 front-edge `SK6812 SIDE-A` |
| Firmware | QMK + Vial: 16 layers, encoder map, macros, tap dance, combos, VialRGB (`1209:0001`, `vial:f64c2b3c`) |
| Host | `greyd` (Linux: sway, Hyprland, X11), `greyctl`, FreeCAD add-on, Tauri configurator |
| PCB | 4-layer 1.6 mm FR-4, 66 x 96 mm, single-sided bottom SMT assembly, 7 x M2 mounting holes |
| Case | Export-ready CNC 6061-T6 top shell (integrated switch plate & direct-view 45° OLED bezel) + base + knurled knob + frosted light strip (77 x 107 x 17.6 mm, 35.0 mm to knob top, 7 x M2 x 10 screws); FDM-printable variant in `cad/PRINT.md` |

## Stock keymap

Layer 0 is the base; layers 1-14 are app profiles; 15 is FN (hold the knob).
Edit any of it live in Vial; `KC_TRNS` in a profile falls through to the base layer.

| Layer | Keys, row by row | Knob |
|---|---|---|
| 0 Base | Prev Play Next / Copy Paste Undo / HOST0 HOST1 HOST2 | Volume |
| 1 FreeCAD | Iso Front Right / Top Hide Delete / Undo Redo Esc | Zoom |
| 2 KiCad PCB | Route Drag Move / Rotate Via Props / Fill Delete Esc | Zoom (F1/F2) |
| 3 Browser | Reopen New Close / Back URL Forward / Zoom- Zoom0 Zoom+ | Tabs |
| 4 Sketcher | Line Circle Rect / Coincident Horizontal Vertical / Dimension Construction Esc | Zoom |
| 15 FN | RGB on/off, next effect, hue / sat, speed, brightness / -, -, **bootloader** | Brightness |

## Order & build

1. **Order the Rev 1 PCB.** Upload [`pcb/fab/greycode-gerbers.zip`](pcb/fab/greycode-gerbers.zip),
   [`pcb/fab/bom-jlcpcb.csv`](pcb/fab/bom-jlcpcb.csv), and [`pcb/fab/cpl-jlcpcb.csv`](pcb/fab/cpl-jlcpcb.csv)
   to **PCBWay** (production-verified on Rev 1, 4/4 boards with zero defects) or **JLCPCB**.
   All 78 SMT parts—including the RP2040, QSPI flash, USB-C receptacle, 15 RGB LEDs, and MX hot-swap
   sockets—are assembled on the bottom side. See [`pcb/README.md`](pcb/README.md) for fabrication
   details and part notes.
2. **Hand-solder top-side parts.** Solder the two through-hole components on the top face:
   - **Rotary encoder:** `Alps EC11E18244AU` (or compatible 20 mm D-shaft vertical EC11 with push switch)
   - **OLED module:** 1.3" 128 x 64 SH1106 I2C OLED soldered on short (~1.3 mm) header pins with `GND, VCC, SCL, SDA` pinout left-to-right (on `1.30" IIC V2.2` modules with `VCC, GND` default jumpers, swap the back 0-ohm `VDD`/`GND` jumpers)
3. **Add switches, keycaps, and case.** Snap 9 MX switches into the hot-swap sockets. Export-ready
   enclosure files matching Rev 1 are in [`cad/`](cad/README.md) (CNC 6061-T6) and
   [`cad/PRINT.md`](cad/PRINT.md) (FDM printable). Verify your bought OLED, EC11, and fastener
   dimensions before machining or printing.

## Use it

1. **Flash firmware.** Hold BOOT while plugging in USB-C (or double-tap RESET), then copy
   [`firmware/dist/greycode_vial.uf2`](firmware/dist/greycode_vial.uf2) to the `RPI-RP2` drive.
   The pad boots and enumerates as `1209:0001` (`worxbend` / `greycode`, `vial:f64c2b3c`).
   **Standalone mode works immediately:** the OLED displays the active layer, all 9 live key labels,
   and rotary knob actions directly from Vial's keymap (updating live whenever you remap keys in
   [Vial](https://get.vial.today)).
2. **(Optional) Install `greyd` for extended host capabilities.** Follow [`host/README.md`](host/README.md)
   to unlock automatic per-app & FreeCAD workbench switching, custom TOML profile labels, edge RGB
   accent colours, `HOST_0..HOST_7` shell actions, and `greyctl` alert banners (`*` appears in the
   OLED top-right corner while `greyd` is linked).
3. **Configure profiles (when using `greyd`).** Copy [`host/config.example.toml`](host/config.example.toml) to
   `~/.config/greycode/config.toml` and edit your app rules, labels, colours, and HOST actions.
4. **Edit keymaps.** Open [Vial](https://get.vial.today) and modify any layer; changes apply immediately
   on both the keys and the standalone OLED view.
5. **Send alerts.** Run `greyctl alert error "CI failed" --timeout 60` from scripts or CI hooks.
6. **FreeCAD states.** Install the add-on ([`freecad/README.md`](freecad/README.md)): entering a
   sketch switches the pad to the Sketcher layer automatically.

## Work on it

| Command | Does | Needs |
|---|---|---|
| `just test` | Firmware hostlink, `greyd`, configurator, FreeCAD add-on, PCB generator, pin checks (under a minute) | gcc, Rust, Python 3.11+, node |
| `just cad` | CNC case checks, STEP/STL exports, renders (about 1 minute) | `cad/.venv` (see [`cad/README.md`](cad/README.md)) |
| `just cad-print` | FDM case checks, STEP/STL exports, renders | `cad/.venv` (see [`cad/PRINT.md`](cad/PRINT.md)) |
| `just pcb` | Schematic, placement, routing, DRC, contract, order files | Docker, `kicad/kicad:9.0.9` |
| `just firmware` | Fetch pinned vial-qmk (first run), build UF2 in the QMK container | Docker |
| `just host-run` | Run `greyd` from source with the example config | Rust, sway |

[`board.toml`](board.toml) is the single source of truth for pins, geometry, and parts. Update pins
there and in `firmware/greycode/`, then run `just check`.

## Where things are

| Path | What |
|---|---|
| [`board.toml`](board.toml) | Pins, geometry, and parts shared across firmware, host, PCB, and case |
| `firmware/greycode/` | QMK/Vial keyboard: `keyboard.json`, `greycode.c`, `hostlink.c` (pure C protocol), `keymaps/vial/` |
| `firmware/dist/` | Prebuilt Vial firmware (`greycode_vial.uf2`) verified on Rev 1 hardware |
| `firmware/test/` | Native C tests and protocol test vectors shared with `greyd` |
| [`pcb/`](pcb/README.md) | Board generator (`gen/`), generated KiCad 9 project, production-verified Rev 1 fab files in `fab/` |
| [`cad/`](cad/README.md) | Parametric CNC 6061-T6 case model, clearance checks, STEP/STL in `exports/`, machine-shop notes |
| [`cad/PRINT.md`](cad/PRINT.md) | Export-ready FDM-printable case variant (`cad/greycode_print/`, STEP/STL in `cad/exports_print/`) |
| [`cad/VARIANTS.md`](cad/VARIANTS.md) | Three additional Signature Edition case designs (`wedge`, `monolith`, `halo`) with `BOOT`/`RESET` pinholes and `Oleksandr B` laser mark |
| [`configurator/`](configurator/README.md) | Tauri configurator: `core` (Rust logic), `ui` (HTML/JS), `src-tauri` (shell) |
| [`freecad/`](freecad/README.md) | FreeCAD add-on reporting workbench and Sketcher state to `greyd` |
| [`host/`](host/README.md) | `greyd` and `greyctl` (Rust), example config, udev rule, systemd unit |
| [`docs/architecture.md`](docs/architecture.md) | System architecture, failure behaviour, and design notes |
| [`docs/protocol.md`](docs/protocol.md) | Raw HID host-link wire format |
| `docs/legacy/` | Photos of the hand-wired Pro Micro prototype |
| `tools/check_pins.py` | Verifies firmware and `greyd` against `board.toml` |

## License

Released under the MIT License. See [`LICENSE`](LICENSE).
