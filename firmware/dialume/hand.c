// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H

// Exclude the permanent R3-C2 identification contact from key events.
const matrix_row_t matrix_mask[MATRIX_ROWS] = {
    0x3f, 0x3f, 0x3f, 0x3b,
    0x3f, 0x3f, 0x3f, 0x3b
};

#ifdef OLED_ENABLE
#    include "i2c_master.h"

// GP2/3 belong to the sensor translator on the left. QMK calls the OLED
// transport init on both halves even when the left draw task does nothing.
void oled_driver_init(void) {
    if (!is_keyboard_left()) i2c_init();
}

bool oled_send_cmd(const uint8_t *data, uint16_t size) {
    return !is_keyboard_left() && i2c_transmit(OLED_DISPLAY_ADDRESS << 1, data, size, OLED_I2C_TIMEOUT) == I2C_STATUS_SUCCESS;
}

bool oled_send_data(const uint8_t *data, uint16_t size) {
    return !is_keyboard_left() && i2c_write_register(OLED_DISPLAY_ADDRESS << 1, 0x40, data, size, OLED_I2C_TIMEOUT) == I2C_STATUS_SUCCESS;
}
#endif
