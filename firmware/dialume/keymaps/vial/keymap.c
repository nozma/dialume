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
    return pointing_device_combine_reports(left, right);
}

oled_rotation_t oled_init_user(oled_rotation_t rotation) { return OLED_ROTATION_90; }
bool oled_task_user(void) {
    if (!is_keyboard_left()) {
        oled_set_cursor(0, 0);
        oled_write_ln_P(PSTR("DIAL"), false);
        oled_write_ln_P(PSTR("UME"), false);
        oled_set_cursor(0, 4);
        oled_write_ln_P(PSTR("LAYER"), false);
        oled_write_char('0' + get_highest_layer(layer_state), true);
        oled_set_cursor(0, 8);
        oled_write_P(PSTR("CAPS"), host_keyboard_led_state().caps_lock);
    }
    return false;
}
