// SPDX-License-Identifier: GPL-2.0-or-later
// A local recovery gesture does not depend on the current Vial keymap.
#include QMK_KEYBOARD_H
#include "usb_device_state.h"
#include "guard.h"

#ifdef BOOTMAGIC_ENABLE
// Vial's VIA dependency may force Bootmagic back on, despite keyboard.json.
// Keep the debounce scans, but never invalidate EEPROM with one held key.
bool bootmagic_should_reset(void) { return false; }
#endif

enum { WINDOW_MS = 10000, IDLE_MS = 40, PAIR_MS = 120, HOLD_MS = 2000 };
static enum { WAIT_USB, WAIT_IDLE, ARMED, FIRST_KEY, BOTH_KEYS, DONE } state;
static uint32_t configured_at, idle_since, started;
static keyevent_t first;
static matrix_row_t blocked;

// Left Q + Esc, right Y + P. R3-C2 identification is already masked by QMK.
static uint8_t boot_row(void) { return is_keyboard_left() ? 0 : 4; }
static matrix_row_t pair(void) { return is_keyboard_left() ? 0x21 : 0x22; }

static bool exact_keys(matrix_row_t expected) {
    for (uint8_t row = 0; row < MATRIX_ROWS; ++row)
        if (matrix_get_row(row) != (row == boot_row() ? expected : 0)) return false;
    return true;
}

static bool local_usb(void) {
    return is_keyboard_master() && dial_hand_valid() &&
           usb_device_state_get_configure_state() == USB_DEVICE_STATE_CONFIGURED;
}

void dial_boot_cancel(void) {
    if (state != WAIT_USB) state = DONE;
    // Releases for suppressed presses must not reach QMK.
}

static void replay_first(void) {
    state = DONE;
    blocked = 0;
    action_exec(first);
}

bool pre_process_record_user(uint16_t keycode, keyrecord_t *record) {
    (void)keycode;
    keyevent_t e = record->event;
    if (!IS_KEYEVENT(e)) return true;
    matrix_row_t bit = e.key.row == boot_row() && e.key.col < MATRIX_COLS ? (1u << e.key.col) & pair() : 0;
    uint32_t now = timer_read32();
    if (state == FIRST_KEY) {
        if (!local_usb()) dial_boot_cancel();
        else if (e.pressed && bit && !(blocked & bit) && now - started < PAIR_MS && exact_keys(pair())) {
            blocked = pair();
            started = now;
            state = BOTH_KEYS;
            return false;
        } else {
            replay_first();
        }
    }
    if (state == BOTH_KEYS) dial_boot_cancel(); // Any further matrix change cancels.
    if (bit & blocked) {
        if (!e.pressed) blocked &= ~bit;
        return false;
    }
    if (state == ARMED) {
        if (e.pressed && bit && now - configured_at < WINDOW_MS && local_usb() &&
            (exact_keys(bit) || exact_keys(pair()))) {
            first = e;
            blocked = bit;
            started = now;
            state = FIRST_KEY;
            return false;
        }
        state = DONE;
    } else if (state == WAIT_IDLE && e.pressed) {
        idle_since = now;
    }
    return true;
}

void housekeeping_task_kb(void) {
    if (state == DONE) return;
    if (!local_usb()) {
        if (state != WAIT_USB) dial_boot_cancel();
        return;
    }
    uint32_t now = timer_read32();
    if (state == WAIT_USB) {
        configured_at = idle_since = now;
        state = WAIT_IDLE;
    }
    if (state == WAIT_IDLE) {
        if (!exact_keys(0)) idle_since = now;
        else if (now - idle_since >= IDLE_MS) state = ARMED;
    }
    if ((state == ARMED || state == WAIT_IDLE) && now - configured_at >= WINDOW_MS) state = DONE;
    if (state == FIRST_KEY && now - started >= PAIR_MS) replay_first();
    if (state == BOTH_KEYS) {
        if (!exact_keys(pair())) dial_boot_cancel();
        else if (now - started >= HOLD_MS) {
            state = DONE;
            reset_keyboard(); // QK_BOOT path, no EEPROM reset.
        }
    }
}
