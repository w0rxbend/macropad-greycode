# Architecture and roadmap

## The pad

3 x 3 MX hot-swap keys, one EC11 knob with push, a 1.3" 128 x 64 OLED, 9 per-key RGB LEDs and
6 edge LEDs that light a slot in the case. RP2040, USB-C. Pins: [`board.toml`](../board.toml).

## How the parts fit

```mermaid
flowchart LR
    sway[sway IPC] -->|focused app_id, title| greyd
    cfg[~/.config/greycode/config.toml] -->|watched, reloaded on save| greyd
    greyctl[greyctl, scripts, CI hooks] -->|JSON over Unix socket| greyd
    conf[Configurator] -->|writes atomically| cfg
    fc[FreeCAD add-on] -->|state: Sketcher| greyd
    greyd <-->|raw HID 0xC7 frames| pad[greycode firmware]
    vial[Vial GUI] <-->|raw HID, Vial protocol| pad
    pad -->|HOST_n pressed| greyd -->|sh -c| cmd[profile action]
```

Two kinds of live configuration, each owned by one program:

| What | Owner | Stored | Applies |
|---|---|---|---|
| What each key, knob turn and layer does | **Vial** | on the pad (flash) | at once, as in any Vial board |
| Which app selects which layer, labels, colours, HOST actions | **greyd** config | on the PC (TOML) | within 1 s of saving the file |

That split is the core decision. Vial already gives live keymap editing, macros, tap dance, combos
and RGB control; rewriting that would cost months. greyd only has to say "layer 1 now", "show these
labels", "light the edge red".

### App-aware layers

1. sway reports a focus change, for example `app_id = "org.freecad.FreeCAD"`.
2. greyd matches it against the profiles (substring of app id or title, first match wins).
3. greyd sends PROFILE (layer 1, accent, name) and the nine LABELs.
4. The firmware makes layer 1 the default layer. Keys set to `KC_TRNS` in Vial fall through to the
   base layer, so a profile only needs the keys it changes.
5. With no match greyd sends PROFILE with no layer: back to the base layer.

The profile is the *default* layer, not a momentary one, so the FN layer (15, hold the knob) stays
above every profile.

### Alerts and key colours

`greyctl alert error "CI failed" --timeout 60` lights the edge slot and writes the text on the
OLED's last row. `greyctl keys 0,1 #00ff00` colours two keys until `greyctl keys 0,1 off`.
Anything that can run a command can use it: a CI watcher, a build script, a FreeCAD macro.

### Failure behaviour

| Event | Result |
|---|---|
| No `greyd` installed / other OS | Standalone mode: OLED shows active layer, all 9 live Vial key labels (with `KC_TRNS` fallthrough), and knob CCW/CW actions directly from EEPROM |
| `greyd` stops or crashes | Pad times out after 5 s: base layer, lights back to the RGB effect, OLED seamlessly returns to standalone live Vial labels |
| Pad unplugged | `greyd` keeps running, finds it again within 1 s of replug, resends the extended profile (`*` indicator lights up) |
| Momentary `FN` held while `greyd` linked | OLED temporarily displays `FN`'s live Vial RGB/Boot labels and knob brightness actions until released |
| Config file broken | `greyd` logs the error and keeps the last good config |
| Vial in front | `greyd` pauses (no frames); pad shows its standalone live Vial keymap |
| Not on sway / Hyprland / X11 | `greyd` logs it; alerts and HOST keys work, app profiles do not |

### Security

- HOST actions are shell commands from the user's own config file. The pad sends only an index;
  it cannot choose a command.
- The control socket (`0600` owner-only permissions, also when `$XDG_RUNTIME_DIR` is unset and it
  falls back to `/tmp`) enforces a 2 s read/write deadline, a 4 KiB line cap, and bounded concurrent
  client slots so a stalled local client cannot block `greyctl`, FreeCAD, or the configurator, and
  has no request that runs a command.
- The firmware treats every host byte as untrusted: layer and key bounds are checked, text is
  clipped and limited to printable ASCII.

## Roadmap

| # | Slice | State |
|---|---|---|
| 1 | Firmware + host core | Running on Rev 1 hardware. QMK/Vial firmware (`firmware/dist/greycode_vial.uf2`) flashed and verified on 4/4 boards (`1209:0001`, `worxbend` / `greycode`, `vial:f64c2b3c`) with standalone live Vial OLED labels + optional `greyd` extended mode; host link (12 C tests), `greyd` + `greyctl` (47 Rust tests), and pin/USB contract (13 checks across firmware, `greyd`, and udev) clean |
| 2 | PCB ([`pcb/`](../pcb/README.md)) | **Final Rev 1 — ordered & SMT-assembled at PCBWay (4/4 boards verified, 0 defects)**, ready to order from [`pcb/fab/`](../pcb/fab/) (PCBWay-verified, JLCPCB-compatible); 51 generator tests clean |
| 3 | Enclosures ([`cad/`](../cad/README.md), [`VARIANTS.md`](../cad/VARIANTS.md)) | Export-ready build123d stock CNC, FDM (`PRINT.md`), and 3 Signature Edition variants (`wedge`, `monolith`, `halo` with `BOOT`/`RESET` pinholes and `Oleksandr B` laser mark), automated checks, STEP/STL, and renders matching Rev 1 PCB. Verify bought OLED, EC11, and screw dimensions (`MEASURE` tags) before machining or printing |
| 4 | Configurator ([`configurator/`](../configurator/README.md)) | Core and UI logic tested (32 Rust + 9 Node tests). Building the Tauri desktop window requires `webkit2gtk-4.1` |
| 5 | App state ([`freecad/`](../freecad/README.md), `[[profile.state]]`) | FreeCAD add-on reports workbench and Sketcher state (11 unit tests pass against a mock `greyd` socket); firmware layer 4 is the Sketcher layer. GUI integration requires installing into FreeCAD's `Mod` folder |
| 6 | Focus backends | sway (live), Hyprland and X11 (implemented and unit-tested). No KDE or GNOME Wayland backend yet |

## Open points

- **USB IDs** use the pid.codes private test pair `1209:0001`. Before public hardware distribution,
  request an assigned PID from [pid.codes](https://pid.codes), update `[board].usb` in `board.toml`,
  `firmware/greycode/keyboard.json`, `host/src/device.rs`, and `host/udev/70-greycode.rules`, and
  run `just check` (`tools/check_pins.py` verifies all four stay in lockstep).
- **OLED burn-in.** The OLED never blanks (`OLED_TIMEOUT 0`) so profile labels stay visible. Tune
  timeout or dimming based on long-term use.
- **Vial GUI and greyd share the interface.** Pausing while Vial has focus covers the common case;
  leaving Vial open in the background while `greyd` is active needs testing.
