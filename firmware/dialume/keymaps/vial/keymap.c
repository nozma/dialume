// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [0] = LAYOUT(
        KC_Q, KC_W, KC_E, KC_R, KC_T, KC_ESC,
        KC_A, KC_S, KC_D, KC_F, KC_G,
        KC_Z, KC_X, KC_C, KC_V, KC_B,
        KC_LSFT, KC_LCTL, MO(1), KC_SPC,
        KC_Y, KC_U, KC_I, KC_O, KC_P,
        KC_H, KC_J, KC_K, KC_L, KC_SCLN,
        KC_N, KC_M, KC_COMM, KC_DOT, KC_SLSH,
        KC_BSPC, KC_ENT, KC_RSFT,
        KC_MUTE, KC_MPLY),
    [1] = LAYOUT(
        KC_1, KC_2, KC_3, KC_4, KC_5, KC_GRV,
        KC_TAB, KC_LGUI, KC_LALT, KC_MINS, KC_EQL,
        KC_LBRC, KC_RBRC, KC_BSLS, KC_QUOT, KC_CAPS,
        _______, _______, _______, KC_BTN1,
        KC_6, KC_7, KC_8, KC_9, KC_0,
        KC_LEFT, KC_DOWN, KC_UP, KC_RGHT, KC_DEL,
        KC_HOME, KC_PGDN, KC_PGUP, KC_END, KC_INS,
        KC_BTN2, KC_BTN3, _______, _______, _______)
};

bool encoder_update_user(uint8_t index, bool clockwise) {
    if (index == 0) tap_code(clockwise ? KC_VOLU : KC_VOLD);
    else tap_code(clockwise ? KC_WH_D : KC_WH_U);
    return false;
}

report_mouse_t pointing_device_task_combined_user(report_mouse_t left, report_mouse_t right) {
    // A failed transfer leaves QMK's shared report untouched. Even on success
    // QMK can fetch the same slave sample repeatedly. Clear the local cache
    // and ignore already-consumed relative motion, preserving all buttons.
    static uint8_t consumed;
    pointing_device_set_shared_report((report_mouse_t){0});
    report_mouse_t *remote = is_keyboard_left() ? &right : &left;
    if (remote->report_id) { // Untagged reports include pre-tag firmware.
        if (remote->report_id == consumed) remote->x = remote->y = remote->h = remote->v = 0;
        consumed = remote->report_id;
    }
    left.report_id = right.report_id = 0;
    return pointing_device_combine_reports(left, right);
}
