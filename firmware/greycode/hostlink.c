#include "hostlink.h"

#include <stdio.h>
#include <string.h>

#define BLINK_HALF_MS 500
#define PULSE_PERIOD_MS 1000

static const hl_rgb_t level_rgb[HL_LEVEL_COUNT] = {
    [HL_LEVEL_NONE] = {0, 0, 0},    [HL_LEVEL_INFO] = {0, 120, 255},
    [HL_LEVEL_OK] = {0, 200, 60},   [HL_LEVEL_WARN] = {255, 140, 0},
    [HL_LEVEL_ERROR] = {255, 0, 0},
};

void hl_init(hl_state_t* s) {
	memset(s, 0, sizeof(*s));
	s->layer = HL_NO_LAYER;
}

// Host text is untrusted: stop at NUL, keep printable ASCII, always terminate.
static void copy_text(char* dst, const uint8_t* src, uint8_t max) {
	uint8_t i = 0;
	for (; i < max && src[i] != 0; i++) {
		dst[i] =
		    (src[i] >= 0x20 && src[i] <= 0x7E) ? (char)src[i] : '?';
	}
	dst[i] = '\0';
}

static hl_rgb_t rgb_at(const uint8_t* p) {
	return (hl_rgb_t){p[0], p[1], p[2]};
}

static bool is_black(hl_rgb_t c) { return c.r == 0 && c.g == 0 && c.b == 0; }

static bool reached(uint32_t now, uint32_t deadline) {
	return (int32_t)(now - deadline) >= 0;
}

static uint8_t set_profile(hl_state_t* s, const uint8_t* in,
			   uint8_t layer_count, uint8_t* status) {
	uint8_t layer = in[0];
	if (layer != HL_NO_LAYER && layer >= layer_count) {
		*status = HL_BAD_ARG;
		return 0;
	}
	s->layer = layer;
	s->accent = rgb_at(&in[1]);
	copy_text(s->name, &in[4], HL_NAME_LEN);
	memset(s->labels, 0, sizeof(s->labels));
	s->key_mask = 0;
	return HL_CHANGED_LAYER | HL_CHANGED_SCREEN;
}

static uint8_t set_label(hl_state_t* s, const uint8_t* in, uint8_t* status) {
	if (in[0] >= HL_KEYS) {
		*status = HL_BAD_ARG;
		return 0;
	}
	copy_text(s->labels[in[0]], &in[1], HL_LABEL_LEN);
	return HL_CHANGED_SCREEN;
}

static uint8_t set_alert(hl_state_t* s, const uint8_t* in, uint32_t now,
			 uint8_t* status) {
	uint8_t level = in[0], pattern = in[1];
	if (level >= HL_LEVEL_COUNT || pattern >= HL_PATTERN_COUNT) {
		*status = HL_BAD_ARG;
		return 0;
	}
	hl_alert_t* a = &s->alert;
	memset(a, 0, sizeof(*a));
	if (level == HL_LEVEL_NONE) {
		return HL_CHANGED_SCREEN;
	}
	uint16_t timeout_s = (uint16_t)(in[5] | (in[6] << 8));
	a->level = level;
	a->pattern = pattern;
	a->rgb = is_black(rgb_at(&in[2])) ? level_rgb[level] : rgb_at(&in[2]);
	a->started = now;
	a->timed = timeout_s != 0;
	a->until = now + (uint32_t)timeout_s * 1000u;
	copy_text(a->text, &in[7], HL_TEXT_LEN);
	return HL_CHANGED_SCREEN;
}

static void set_key_leds(hl_state_t* s, const uint8_t* in) {
	uint16_t mask =
	    (uint16_t)(in[0] | (in[1] << 8)) & ((1u << HL_KEYS) - 1);
	if (in[2] == 0) {
		s->key_mask &= (uint16_t)~mask;
		return;
	}
	s->key_mask |= mask;
	for (uint8_t k = 0; k < HL_KEYS; k++) {
		if (mask & (1u << k)) {
			s->key_rgb[k] = rgb_at(&in[3]);
		}
	}
}

uint8_t hl_handle(hl_state_t* s, uint8_t frame[HL_REPORT], uint8_t layer_count,
		  uint32_t now) {
	uint8_t in[HL_REPORT - 2];
	memcpy(in, &frame[2], sizeof(in));
	memset(&frame[2], 0, HL_REPORT - 2);

	uint8_t status = HL_OK, changed = 0;
	switch (frame[1]) {
	case HL_HELLO:
		frame[3] = HL_PROTO;
		frame[4] = layer_count;
		frame[5] = HL_KEYS;
		break;
	case HL_HEARTBEAT:
		break;
	case HL_PROFILE:
		changed = set_profile(s, in, layer_count, &status);
		break;
	case HL_LABEL:
		changed = set_label(s, in, &status);
		break;
	case HL_ALERT:
		changed = set_alert(s, in, now, &status);
		break;
	case HL_KEY_LEDS:
		set_key_leds(s, in);
		break;
	default:
		status = HL_BAD_CMD;
	}
	frame[2] = status;
	if (!s->connected) {
		changed |= HL_CHANGED_SCREEN;
	}
	s->connected = true;
	s->last_seen = now;
	return changed;
}

uint8_t hl_tick(hl_state_t* s, uint32_t now) {
	if (s->connected && reached(now, s->last_seen + HL_TIMEOUT_MS)) {
		bool had_layer = s->layer != HL_NO_LAYER;
		hl_init(s);
		return HL_CHANGED_SCREEN | (had_layer ? HL_CHANGED_LAYER : 0);
	}
	if (s->alert.level && s->alert.timed && reached(now, s->alert.until)) {
		memset(&s->alert, 0, sizeof(s->alert));
		return HL_CHANGED_SCREEN;
	}
	return 0;
}

static uint8_t scale(uint8_t c, uint16_t k) {
	return (uint8_t)((c * k) / 255u);
}

bool hl_edge_color(const hl_state_t* s, uint32_t now, hl_rgb_t* out) {
	const hl_alert_t* a = &s->alert;
	if (a->level == HL_LEVEL_NONE) {
		*out = s->accent;
		return s->connected && s->layer != HL_NO_LAYER;
	}
	uint32_t t = now - a->started;
	uint16_t k = 255;
	if (a->pattern == HL_BLINK) {
		k = ((t / BLINK_HALF_MS) % 2) ? 0 : 255;
	} else if (a->pattern == HL_PULSE) {
		uint32_t p = t % PULSE_PERIOD_MS, half = PULSE_PERIOD_MS / 2;
		k = (uint16_t)((p < half ? p : PULSE_PERIOD_MS - p) * 255u /
			       half);
	}
	*out = (hl_rgb_t){scale(a->rgb.r, k), scale(a->rgb.g, k),
			  scale(a->rgb.b, k)};
	return true;
}

void hl_encode_host_key(uint8_t frame[HL_REPORT], uint8_t n, bool pressed) {
	memset(frame, 0, HL_REPORT);
	frame[0] = HL_ID;
	frame[1] = HL_EVT_HOST_KEY;
	frame[2] = n;
	frame[3] = pressed ? 1 : 0;
}

static bool basic_key_label(uint8_t kc, char out[HL_LABEL_LEN + 1]) {
	if (kc >= 0x04 && kc <= 0x1D) {
		out[0] = (char)('A' + (kc - 0x04));
		out[1] = '\0';
		return true;
	}
	if (kc >= 0x1E && kc <= 0x26) {
		out[0] = (char)('1' + (kc - 0x1E));
		out[1] = '\0';
		return true;
	}
	if (kc == 0x27) {
		strcpy(out, "0");
		return true;
	}
	if (kc >= 0x3A && kc <= 0x45) {
		snprintf(out, HL_LABEL_LEN + 1, "F%u",
			 (unsigned)((kc - 0x39) & 0x1F));
		return true;
	}
	if (kc >= 0x68 && kc <= 0x73) {
		snprintf(out, HL_LABEL_LEN + 1, "F%u",
			 (unsigned)((kc - 0x5B) & 0x1F));
		return true;
	}
	if (kc >= 0x59 && kc <= 0x61) {
		snprintf(out, HL_LABEL_LEN + 1, "KP%u",
			 (unsigned)((kc - 0x58) & 0x0F));
		return true;
	}
	switch (kc) {
	case 0x28:
		strcpy(out, "Ent");
		return true;
	case 0x29:
		strcpy(out, "Esc");
		return true;
	case 0x2A:
		strcpy(out, "Bksp");
		return true;
	case 0x2B:
		strcpy(out, "Tab");
		return true;
	case 0x2C:
		strcpy(out, "Space");
		return true;
	case 0x2D:
		strcpy(out, "-");
		return true;
	case 0x2E:
		strcpy(out, "=");
		return true;
	case 0x2F:
		strcpy(out, "[");
		return true;
	case 0x30:
		strcpy(out, "]");
		return true;
	case 0x31:
	case 0x64:
		strcpy(out, "\\");
		return true;
	case 0x32:
		strcpy(out, "#");
		return true;
	case 0x33:
		strcpy(out, ";");
		return true;
	case 0x34:
		strcpy(out, "'");
		return true;
	case 0x35:
		strcpy(out, "`");
		return true;
	case 0x36:
		strcpy(out, ",");
		return true;
	case 0x37:
		strcpy(out, ".");
		return true;
	case 0x38:
		strcpy(out, "/");
		return true;
	case 0x39:
		strcpy(out, "Caps");
		return true;
	case 0x46:
		strcpy(out, "PrtSc");
		return true;
	case 0x47:
		strcpy(out, "ScrLk");
		return true;
	case 0x48:
		strcpy(out, "Pause");
		return true;
	case 0x49:
		strcpy(out, "Ins");
		return true;
	case 0x4A:
		strcpy(out, "Home");
		return true;
	case 0x4B:
		strcpy(out, "PgUp");
		return true;
	case 0x4C:
		strcpy(out, "Del");
		return true;
	case 0x4D:
		strcpy(out, "End");
		return true;
	case 0x4E:
		strcpy(out, "PgDn");
		return true;
	case 0x4F:
		strcpy(out, "Right");
		return true;
	case 0x50:
		strcpy(out, "Left");
		return true;
	case 0x51:
		strcpy(out, "Down");
		return true;
	case 0x52:
		strcpy(out, "Up");
		return true;
	case 0x54:
		strcpy(out, "KP/");
		return true;
	case 0x55:
		strcpy(out, "KP*");
		return true;
	case 0x56:
		strcpy(out, "KP-");
		return true;
	case 0x57:
		strcpy(out, "KP+");
		return true;
	case 0x58:
		strcpy(out, "KPEnt");
		return true;
	case 0x62:
		strcpy(out, "KP0");
		return true;
	case 0x63:
		strcpy(out, "KP.");
		return true;
	case 0xA8:
		strcpy(out, "Mute");
		return true;
	case 0xA9:
		strcpy(out, "Vol+");
		return true;
	case 0xAA:
		strcpy(out, "Vol-");
		return true;
	case 0xAB:
		strcpy(out, "Next");
		return true;
	case 0xAC:
		strcpy(out, "Prev");
		return true;
	case 0xAD:
		strcpy(out, "Stop");
		return true;
	case 0xAE:
		strcpy(out, "Play");
		return true;
	case 0xBD:
		strcpy(out, "Bri+");
		return true;
	case 0xBE:
		strcpy(out, "Bri-");
		return true;
	case 0xE0:
		strcpy(out, "LCtrl");
		return true;
	case 0xE1:
		strcpy(out, "LShft");
		return true;
	case 0xE2:
		strcpy(out, "LAlt");
		return true;
	case 0xE3:
		strcpy(out, "LGui");
		return true;
	case 0xE4:
		strcpy(out, "RCtrl");
		return true;
	case 0xE5:
		strcpy(out, "RShft");
		return true;
	case 0xE6:
		strcpy(out, "RAlt");
		return true;
	case 0xE7:
		strcpy(out, "RGui");
		return true;
	default:
		return false;
	}
}

static const char* friendly_mod_shortcut(uint8_t mods, uint8_t base) {
	if (mods == 0x01) { // Ctrl
		switch (base) {
		case 0x04:
			return "All";
		case 0x06:
			return "Copy";
		case 0x09:
			return "Find";
		case 0x0F:
			return "URL";
		case 0x16:
			return "Save";
		case 0x17:
			return "NewTab";
		case 0x19:
			return "Paste";
		case 0x1A:
			return "Close";
		case 0x1B:
			return "Cut";
		case 0x1C:
			return "Redo";
		case 0x1D:
			return "Undo";
		case 0x27:
		case 0x62:
			return "Zoom0";
		case 0x2B:
			return "Tab+";
		case 0x2D:
		case 0x56:
			return "Zoom-";
		case 0x2E:
		case 0x57:
			return "Zoom+";
		default:
			return NULL;
		}
	}
	if (mods == 0x03) { // Ctrl + Shift
		switch (base) {
		case 0x17:
			return "Reopen";
		case 0x1D:
			return "Redo";
		case 0x2B:
			return "Tab-";
		default:
			return NULL;
		}
	}
	if (mods == 0x04) { // Alt
		switch (base) {
		case 0x4F:
			return "Fwd";
		case 0x50:
			return "Back";
		default:
			return NULL;
		}
	}
	return NULL;
}

void hl_keycode_label(uint16_t kc, char out[HL_LABEL_LEN + 1]) {
	memset(out, 0, HL_LABEL_LEN + 1);
	if (kc <= 0x0001) {
		return;
	}
	if (kc <= 0x00FF && basic_key_label((uint8_t)kc, out)) {
		return;
	}
	if (kc >= 0x0100 && kc <= 0x1FFF) {
		uint8_t mods = (uint8_t)((kc >> 8) & 0x0F);
		uint8_t base = (uint8_t)(kc & 0xFF);
		const char* named = friendly_mod_shortcut(mods, base);
		if (named) {
			snprintf(out, HL_LABEL_LEN + 1, "%.6s", named);
			return;
		}
		char key[HL_LABEL_LEN + 1] = {0};
		if (!basic_key_label(base, key)) {
			snprintf(key, sizeof(key), "%02X", (unsigned)base);
		}
		char prefix[5] = {0};
		uint8_t p = 0;
		if (mods & 0x01) {
			prefix[p++] = '^';
		}
		if (mods & 0x02) {
			prefix[p++] = '+';
		}
		if (mods & 0x04) {
			prefix[p++] = '!';
		}
		if (mods & 0x08) {
			prefix[p++] = '#';
		}
		char combined[16];
		snprintf(combined, sizeof(combined), "%.4s%.6s", prefix, key);
		snprintf(out, HL_LABEL_LEN + 1, "%.6s", combined);
		return;
	}
	if (kc >= 0x2000 && kc <= 0x3FFF) {
		if ((kc & 0xFF) && basic_key_label((uint8_t)(kc & 0xFF), out)) {
			return;
		}
		strcpy(out, "ModTap");
		return;
	}
	if (kc >= 0x4000 && kc <= 0x4FFF) {
		if ((kc & 0xFF) && basic_key_label((uint8_t)(kc & 0xFF), out)) {
			return;
		}
		snprintf(out, HL_LABEL_LEN + 1, "LT(%u)",
			 (unsigned)((kc >> 8) & 0x0F));
		return;
	}
	if (kc >= 0x5200 && kc <= 0x521F) {
		snprintf(out, HL_LABEL_LEN + 1, "TO(%u)",
			 (unsigned)(kc & 0x1F));
		return;
	}
	if (kc >= 0x5220 && kc <= 0x523F) {
		uint8_t layer = (uint8_t)(kc & 0x1F);
		if (layer == 15) {
			strcpy(out, "FN");
		} else {
			snprintf(out, HL_LABEL_LEN + 1, "MO(%u)", layer);
		}
		return;
	}
	if (kc >= 0x5240 && kc <= 0x525F) {
		snprintf(out, HL_LABEL_LEN + 1, "DF(%u)",
			 (unsigned)(kc & 0x1F));
		return;
	}
	if (kc >= 0x5260 && kc <= 0x527F) {
		snprintf(out, HL_LABEL_LEN + 1, "TG(%u)",
			 (unsigned)(kc & 0x1F));
		return;
	}
	if (kc >= 0x5280 && kc <= 0x529F) {
		snprintf(out, HL_LABEL_LEN + 1, "OSL%u", (unsigned)(kc & 0x1F));
		return;
	}
	if (kc >= 0x52C0 && kc <= 0x52DF) {
		snprintf(out, HL_LABEL_LEN + 1, "TT(%u)",
			 (unsigned)(kc & 0x1F));
		return;
	}
	if (kc >= 0x5700 && kc <= 0x57FF) {
		snprintf(out, HL_LABEL_LEN + 1, "TD%u", (unsigned)(kc & 0xFF));
		return;
	}
	if (kc >= 0x7700 && kc <= 0x777F) {
		snprintf(out, HL_LABEL_LEN + 1, "M%u", (unsigned)(kc & 0x7F));
		return;
	}
	if (kc >= 0x7E00 && kc <= 0x7E07) {
		snprintf(out, HL_LABEL_LEN + 1, "Host%u",
			 (unsigned)(kc & 0x07));
		return;
	}
	switch (kc) {
	case 0x7840:
		strcpy(out, "RGBOn");
		return;
	case 0x7841:
		strcpy(out, "RGBOff");
		return;
	case 0x7842:
		strcpy(out, "RGB");
		return;
	case 0x7843:
		strcpy(out, "Mode+");
		return;
	case 0x7844:
		strcpy(out, "Mode-");
		return;
	case 0x7845:
		strcpy(out, "Hue+");
		return;
	case 0x7846:
		strcpy(out, "Hue-");
		return;
	case 0x7847:
		strcpy(out, "Sat+");
		return;
	case 0x7848:
		strcpy(out, "Sat-");
		return;
	case 0x7849:
		strcpy(out, "Bri+");
		return;
	case 0x784A:
		strcpy(out, "Bri-");
		return;
	case 0x784B:
		strcpy(out, "Spd+");
		return;
	case 0x784C:
		strcpy(out, "Spd-");
		return;
	case 0x7C00:
		strcpy(out, "Boot");
		return;
	case 0x7C01:
		strcpy(out, "Reboot");
		return;
	case 0x7C03:
		strcpy(out, "EEClr");
		return;
	case 0x7E08:
		strcpy(out, "Line");
		return;
	case 0x7E09:
		strcpy(out, "Circle");
		return;
	case 0x7E0A:
		strcpy(out, "Rect");
		return;
	case 0x7E0B:
		strcpy(out, "Constr");
		return;
	default:
		snprintf(out, HL_LABEL_LEN + 1, "0x%04X", kc);
	}
}

void hl_default_layer_name(uint8_t layer, char out[HL_NAME_LEN + 1]) {
	switch (layer) {
	case 0:
		strcpy(out, "greycode");
		break;
	case 1:
		strcpy(out, "FreeCAD");
		break;
	case 2:
		strcpy(out, "KiCad");
		break;
	case 3:
		strcpy(out, "Browser");
		break;
	case 4:
		strcpy(out, "Sketcher");
		break;
	case 15:
		strcpy(out, "FN");
		break;
	default:
		snprintf(out, HL_NAME_LEN + 1, "Layer %u", layer);
		break;
	}
}

static bool has_host_labels(const hl_state_t* s) {
	for (uint8_t i = 0; i < HL_KEYS; i++) {
		if (s->labels[i][0] != '\0') {
			return true;
		}
	}
	return false;
}

void hl_format_oled(const hl_state_t* s, const hl_keymap_view_t* km,
		    char lines[HL_OLED_ROWS][HL_OLED_COLS + 1],
		    bool* invert_alert) {
	memset(lines, 0, HL_OLED_ROWS * (HL_OLED_COLS + 1));
	uint8_t layer = km ? km->active_layer : 0;
	bool on_profile =
	    s->connected && s->layer != HL_NO_LAYER && layer == s->layer;

	char fallback_name[HL_NAME_LEN + 1];
	hl_default_layer_name(layer, fallback_name);
	const char* name = (on_profile && s->name[0]) ? s->name : fallback_name;
	snprintf(lines[0], HL_OLED_COLS + 1, "%-15.15s L%-2u%c", name, layer,
		 s->connected ? '*' : ' ');

	char key_labels[HL_KEYS][HL_LABEL_LEN + 1] = {{0}};
	if (on_profile && has_host_labels(s)) {
		memcpy(key_labels, s->labels, sizeof(key_labels));
	} else if (km) {
		for (uint8_t k = 0; k < HL_KEYS; k++) {
			hl_keycode_label(km->keys[k], key_labels[k]);
		}
	}
	for (uint8_t row = 0; row < 3; row++) {
		const char (*l)[HL_LABEL_LEN + 1] = &key_labels[row * 3];
		snprintf(lines[2 + row * 2], HL_OLED_COLS + 1,
			 "%-6.6s %-6.6s %-6.6s", l[0], l[1], l[2]);
	}

	if (s->connected && s->alert.level != HL_LEVEL_NONE) {
		snprintf(lines[7], HL_OLED_COLS + 1, "%-21.21s", s->alert.text);
		*invert_alert = s->alert.level >= HL_LEVEL_WARN;
		return;
	}
	*invert_alert = false;
	char ccw[HL_LABEL_LEN + 1] = {0}, cw[HL_LABEL_LEN + 1] = {0};
	if (km) {
		hl_keycode_label(km->enc_ccw, ccw);
		hl_keycode_label(km->enc_cw, cw);
	}
	if (ccw[0] || cw[0]) {
		char knob_line[32];
		snprintf(knob_line, sizeof(knob_line), "Knob: %.6s / %.6s",
			 ccw[0] ? ccw : "-", cw[0] ? cw : "-");
		snprintf(lines[7], HL_OLED_COLS + 1, "%-21.21s", knob_line);
	} else {
		snprintf(lines[7], HL_OLED_COLS + 1, "%-21s", "");
	}
}
