// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H

// Exclude the permanent R3-C2 identification contact from key events.
const matrix_row_t matrix_mask[MATRIX_ROWS] = {
    0x3f, 0x3f, 0x3f, 0x3b,
    0x3f, 0x3f, 0x3f, 0x3b
};

#include "uart.h"
#ifdef DIALUME_RIGHT_BENCH
#    include "usb_device_state.h"
void suspend_power_down_user(void) {
    if (!is_keyboard_left()) gpio_write_pin_low(GP2);
}
#endif
#include "motion.h"
#include "dial_link.h"

dial_motion_t dial_motion = {0, 3, 0, 0};
static dial_rx_t incoming;
static uint32_t last_tx, last_rx;

void keyboard_post_init_user(void) {
    if (is_keyboard_left()) return;  // GP2, GP8, GP9 have other functions here.
    gpio_write_pin_low(GP2);        // XON inhibited until power qualification
    gpio_set_pin_output(GP2);
    uart_init(115200);
}

void housekeeping_task_user(void) {
    if (is_keyboard_left()) return;
#ifdef DIALUME_RIGHT_BENCH
    // Bench only. Remote power via TRRS remains disabled until qualified.
    gpio_write_pin(GP2, is_keyboard_master() &&
                         usb_device_state_get_configure_state() == USB_DEVICE_STATE_CONFIGURED);
#endif
    uint32_t now = timer_read32();
    for (int n = 0; n < 16 && uart_available(); ++n) {
        if (dial_feed(&incoming, uart_read(), now, DIAL_CONTROL)) {
            dial_set(&dial_motion, incoming.data[2], incoming.data[3]);
            last_rx = now;
        }
    }
    if (now - last_rx >= DIAL_LOST) dial_set(&dial_motion, 0, 3);
    if (now - last_tx >= DIAL_PERIOD) {
        uint8_t packet[5];
        dial_frame(packet, DIAL_STATUS, get_highest_layer(layer_state | default_layer_state),
                   !!host_keyboard_led_state().caps_lock);
        uart_transmit(packet, sizeof packet);
        last_tx = now;
    }
}
