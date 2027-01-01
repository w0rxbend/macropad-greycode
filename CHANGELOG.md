# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2027-01-01

### Added
- **CAD Signature Edition Variants (`cad/VARIANTS.md`):** Added three new Rev 1 hardware-compatible case designs (`wedge` 6° ergonomic desk console, `monolith` two-tier floating-key studio console, and `halo` R10 soft-pill shell with 3-sided wrap-around light halo), each with underside `BOOT`/`RESET` access pinholes, the `Oleksandr B` Signature Edition fibre-laser mark (`signature_underside.svg`), automated clearance checks (`checks.json`), verified STEP/STL exports, and renders, leaving the stock CNC and FDM models untouched.
- **Pin & USB Contract (`tools/check_pins.py`):** Added udev rule (`host/udev/70-greycode.rules`) verification against `board.toml` alongside firmware and `greyd` (13 checks).
- **Release Packaging (`tools/package_release.py`):** Included `cad/VARIANTS.md` and `cad/exports_variants/` in verified release archives.

### Fixed
- **Firmware (`firmware/greycode/`):** Fixed OLED row-7 alert banner wrapping onto row 0 and overwriting the profile header (`hl_format_oled`), with native ASan/UBSan test coverage and rebuilt `firmware/dist/greycode_vial.uf2`.
- **Host Daemon (`greyd`):** Enforced `0600` owner-only permissions on `greyd.sock` (including `/tmp` fallback), 2 s read/write timeouts, a 4 KiB request line cap, and bounded concurrent client handling so a stalled peer cannot block `greyctl`, FreeCAD, or the configurator.
- **Configurator (`configurator/ui/font.js`):** Replaced QMK GPL-2.0 `glcdfont.c` preview glyphs with an original MIT-licensed 5×7 monospace ASCII bitmap font.
- **Documentation:** Synced `README.md`, `cad/README.md`, and `cad/PRINT.md` check/export transcripts with `v1.0.1` (`51` solids, `1,275` at-rest and `495` pressed pairs).

## [1.0.1] - 2026-12-29

### Fixed
- **CAD (CNC & FDM cases):** Moved the perimeter shadow gap, open-top front light channel, and diffuser light strip from the top shell (`z = 9.1–10.6 mm`, above the PCB) into the base (`z = 6.2–9.1 mm` CNC, `z = 6.1–9.1 mm` FDM) with a `2.8 mm` light strip so the six bottom-mounted `SK6812 SIDE-A` edge LEDs on the Rev 1 PCB (`z = 6.5–7.5 mm`) shine directly into the light strip instead of being blocked by the solid base wall.
- **CAD verification:** Added reference envelopes and automated clearance/optical-aperture alignment checks for all 6 bottom-mounted `SK6812 SIDE-A` edge LEDs, plus an FDM layer-boundary check on the `6.1 mm` base light-channel floor (zero added overhang/supports on the printed base).
- Regenerated all CNC (`cad/exports/`) and FDM (`cad/exports_print/`) STEP/STL exports, `checks.json` reports, and renders (`docs/images/cad/`, `docs/images/cad_print/`).

## [1.0.0] - 2026-12-29

First stable release of **greycode** — hardware-verified Rev 1 open-hardware 3 x 3 RP2040 macropad.

### Verified Hardware (Rev 1)
- 4-layer 1.6 mm FR-4 PCB (66 x 96 mm), fabricated and single-sided SMT-assembled by PCBWay with **4 of 4 boards verified and zero defects**.
- Verified power tree (`HRO TYPE-C-31-M-12`, 5.1k CC resistors, `USBLC6-2SC6` ESD, 500 mA polyfuse, `AP2112K-3.3` LDO), RP2040 + 12 MHz crystal + 16 MB QSPI flash (`W25Q128JVSIQ`), `74LVC1T45` 3.3 V -> 5 V level shifter, all 60/60 RGB LEDs (`SK6812MINI-E` per-key + `SK6812 SIDE-A` front edge), and Kailh MX hot-swap sockets.
- Production-verified Gerbers (`pcb/fab/greycode-gerbers.zip`), BOM (`bom-jlcpcb.csv`), and CPL (`cpl-jlcpcb.csv`) ready to order from PCBWay or JLCPCB.

### Added
- **Firmware:** QMK/Vial firmware for RP2040 (`firmware/dist/greycode_vial.uf2`, USB `1209:0001`, `vial:f64c2b3c`) with 16 layers, encoder map, OLED labels/alerts, VialRGB, and raw HID host-link protocol.
- **Host Daemon & CLI:** Linux `greyd` and `greyctl` with sway, Hyprland, and X11 focus backends, live TOML reload, alert banners, udev rule, and systemd user service.
- **Configurator:** `greyconf` Rust core + web UI + Tauri 2 desktop shell.
- **FreeCAD Add-on:** `GreycodeBridge` reporting active workbench and Sketcher state to `greyd`.
- **CAD Enclosures:** Parametric `build123d` CNC 6061-T6 case (`cad/exports/`) and FDM-printable case variant (`cad/exports_print/`) in STL and STEP formats with automated clearance checks.
- **Documentation:** Illustrated build guide PDF (`docs/greycode-build-guide.pdf`), schematic PDF (`docs/images/pcb/schematic.pdf`), architecture/protocol docs, and subsystem READMEs.
- **CI/CD & Release Pipeline:** GitHub Actions CI, firmware build workflow, deterministic release archive packager (`tools/package_release.py`), and automated tag-driven GitHub Releases.
