// QMK glue for the host link: raw HID in, default layer, LEDs and OLED out.
#include "greycode.h"

#include "dynamic_keymap.h"
#include "hostlink.h"
#include "raw_hid.h"
#include "via.h"

// Keep hostlink.c's pure-C QMK/Vial keycode decoder verified against QMK.
_Static_assert(KC_TRNS == 0x0001, "KC_TRNS value changed");
_Static_assert(KC_A == 0x0004 && KC_0 == 0x0027, "basic HID keycode mismatch");
_Static_assert(KC_MUTE == 0x00A8 && KC_MPLY == 0x00AE, "media keycode changed");
_Static_assert(QK_MODS == 0x0100 && QK_LAYER_TAP == 0x4000, "QK range changed");
_Static_assert(QK_MACRO == 0x7700 && QK_TAP_DANCE == 0x5700, "Vial range");
_Static_assert(RM_TOGG == 0x7842 && QK_BOOT == 0x7C00, "quantum keycode");
_Static_assert(HOST_0 == 0x7E00 && SK_CONSTR == 0x7E0B, "custom keycode");

static hl_state_t host;

void keyboard_post_init_kb(void) {
	hl_init(&host);
	keyboard_post_init_user();
}

// The app profile is the default layer, so FN (layer 15, momentary) stays on
// top and KC_TRNS in a profile falls through to layer 0.
static void apply_profile_layer(void) {
	uint8_t layer = host.layer == HL_NO_LAYER ? 0 : host.layer;
	default_layer_set((layer_state_t)1 << layer);
}

void raw_hid_receive_kb(uint8_t* data, uint8_t length) {
	if (length != HL_REPORT || data[0] != HL_ID) {
		data[0] = id_unhandled;
		return;
	}
	uint8_t changed =
	    hl_handle(&host, data, DYNAMIC_KEYMAP_LAYER_COUNT, timer_read32());
	if (changed & HL_CHANGED_LAYER) {
		apply_profile_layer();
	}
}

void housekeeping_task_kb(void) {
	if (hl_tick(&host, timer_read32()) & HL_CHANGED_LAYER) {
		apply_profile_layer();
	}
	housekeeping_task_user();
}

bool process_record_kb(uint16_t keycode, keyrecord_t* record) {
	if (keycode >= HOST_0 && keycode <= HOST_LAST) {
		uint8_t frame[HL_REPORT];
		hl_encode_host_key(frame, keycode - HOST_0,
				   record->event.pressed);
		raw_hid_send(frame, HL_REPORT);
		return false;
	}
	if (keycode >= SK_LINE && keycode <= SK_CONSTR) {
		static const char *const sketcher[] = {"gl", "gc", "gr", "gn"};
		if (record->event.pressed) {
			send_string(sketcher[keycode - SK_LINE]);
		}
		return false;
	}
	return process_record_user(keycode, record);
}

static void set_led(uint8_t index, hl_rgb_t c, uint8_t val) {
	rgb_matrix_set_color(index, c.r * val / 255, c.g * val / 255,
			     c.b * val / 255);
}

static bool in_range(uint8_t index, uint8_t led_min, uint8_t led_max) {
	return index >= led_min && index < led_max;
}

bool rgb_matrix_indicators_advanced_kb(uint8_t led_min, uint8_t led_max) {
	if (!rgb_matrix_indicators_advanced_user(led_min, led_max)) {
		return false;
	}
	uint8_t val = rgb_matrix_get_val();
	for (uint8_t k = 0; k < HL_KEYS; k++) {
		if ((host.key_mask & (1u << k)) &&
		    in_range(k, led_min, led_max)) {
			set_led(k, host.key_rgb[k], val);
		}
	}
	hl_rgb_t edge;
	if (!hl_edge_color(&host, timer_read32(), &edge)) {
		return true;
	}
	for (uint8_t i = 0; i < GREYCODE_EDGE_COUNT; i++) {
		uint8_t index = GREYCODE_EDGE_FIRST + i;
		if (in_range(index, led_min, led_max)) {
			set_led(index, edge, val);
		}
	}
	return true;
}

// Resolve a 3x3 key through active layers down to layer 0 on KC_TRNS.
static uint16_t resolve_key(layer_state_t mask, uint8_t top_layer, uint8_t row,
			    uint8_t col) {
	for (int8_t l = (int8_t)top_layer; l >= 0; l--) {
		if (l == 0 || (mask & ((layer_state_t)1 << l))) {
			uint16_t kc =
			    dynamic_keymap_get_keycode((uint8_t)l, row, col);
			if (kc != KC_TRNS) {
				return kc;
			}
		}
	}
	return KC_NO;
}

static uint16_t resolve_encoder(layer_state_t mask, uint8_t top_layer,
				bool clockwise) {
#ifdef ENCODER_MAP_ENABLE
	for (int8_t l = (int8_t)top_layer; l >= 0; l--) {
		if (l == 0 || (mask & ((layer_state_t)1 << l))) {
			uint16_t kc = dynamic_keymap_get_encoder((uint8_t)l, 0,
								 clockwise);
			if (kc != KC_TRNS) {
				return kc;
			}
		}
	}
#else
	(void)mask;
	(void)top_layer;
	(void)clockwise;
#endif
	return KC_NO;
}

// 21 x 8 characters: row 0 header, rows 2/4/6 labels, row 7 knob or alert.
// Standalone: reads live Vial keymap/encoder from EEPROM. When greyd connects,
// extended profile names, custom labels, and alerts layer cleanly on top.
bool oled_task_kb(void) {
	if (!oled_task_user()) {
		return false;
	}
	layer_state_t mask = layer_state | default_layer_state | 1;
	uint8_t top_layer = get_highest_layer(mask);
	hl_keymap_view_t km = {
	    .active_layer = top_layer,
	    .enc_ccw = resolve_encoder(mask, top_layer, false),
	    .enc_cw = resolve_encoder(mask, top_layer, true),
	};
	for (uint8_t k = 0; k < HL_KEYS; k++) {
		km.keys[k] = resolve_key(mask, top_layer, 1 + (k / 3), k % 3);
	}

	char lines[HL_OLED_ROWS][HL_OLED_COLS + 1];
	bool invert_alert = false;
	hl_format_oled(&host, &km, lines, &invert_alert);
	for (uint8_t row = 0; row < HL_OLED_ROWS - 1; row++) {
		oled_set_cursor(0, row);
		oled_write_ln(lines[row], false);
	}
	oled_set_cursor(0, HL_OLED_ROWS - 1);
	oled_write(lines[HL_OLED_ROWS - 1], invert_alert);
	return false;
}
