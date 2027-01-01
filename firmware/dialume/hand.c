// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H

// Exclude the permanent R3-C2 identification contact from key events.
const matrix_row_t matrix_mask[MATRIX_ROWS] = {
    0x3f, 0x3f, 0x3f, 0x3b,
    0x3f, 0x3f, 0x3f, 0x3b
};

#include "guard.h"
#include "pins.h"
#include "motion.h"

dial_motion_t dial_motion = {0, 3, 0, 0};
static bool right_ok;

#ifdef DIALUME_RIGHT_BENCH
#    include "uart.h"
#    include "usb_device_state.h"
#    include "dial_link.h"
static dial_rx_t incoming;
static uint32_t last_tx, last_rx;
static bool running, suspended, awaiting;
static uint8_t poll_seq, applied_seq = DIAL_NO_ACK;

static void display_off(void) {
    if (right_ok) {
        gpio_write_pin_low(DIAL_ARM_PIN);
        gpio_write_pin_low(DIAL_REQ_PIN);
    }
    running = awaiting = false;
    applied_seq = DIAL_NO_ACK;
    incoming = (dial_rx_t){0};
    dial_motion = (dial_motion_t){0, 3, 0, 0};
}

void suspend_power_down_user(void) {
    suspended = true;
    display_off();
}

void suspend_wakeup_init_user(void) { suspended = false; }
#endif

#ifdef DIALUME_LINK_PROBE
void dial_probe_init(void);
#endif

void keyboard_post_init_user(void) {
#ifdef DIALUME_LINK_PROBE
    dial_probe_init();
#endif
    right_ok = dial_hand_valid() && !is_keyboard_left();
    if (!right_ok) return;
    gpio_write_pin_low(DIAL_REQ_PIN);
    gpio_write_pin_low(DIAL_ARM_PIN);
    gpio_set_pin_output(DIAL_REQ_PIN);
    gpio_set_pin_output(DIAL_ARM_PIN);
}

#ifdef DIALUME_RIGHT_BENCH
void housekeeping_task_user(void) {
    if (!right_ok) return;
    if (suspended || !is_keyboard_master() || !dial_hand_valid() || !dial_sensor_ready() ||
        usb_device_state_get_configure_state() != USB_DEVICE_STATE_CONFIGURED) {
        if (running) display_off();
        return;
    }
    uint32_t now = timer_read32();
    if (!running) {
        uart_init(115200);
        // Do not reuse bytes collected before suspend or a lost USB session.
        for (int n = 0; n < 32 && uart_available(); ++n) (void)uart_read();
        if (uart_available()) return;
        last_tx = last_rx = now;
        gpio_write_pin_high(DIAL_REQ_PIN);
        gpio_write_pin_high(DIAL_ARM_PIN);
        running = true;
        return;
    }
    if (now - last_rx >= DIAL_LOST && applied_seq != DIAL_NO_ACK) {
        dial_motion = (dial_motion_t){0, 3, 0, 0};
        applied_seq = DIAL_NO_ACK;
        awaiting = false;
    }
    for (int n = 0; n < 16 && uart_available(); ++n) {
        if (!dial_feed(&incoming, uart_read(), now, DIAL_CONTROL)) continue;
        // Only one fresh reply per poll. A new session must start neutral.
        if (!awaiting || now - last_tx >= DIAL_PERIOD || incoming.data[2] != poll_seq) continue;
        uint8_t mode = incoming.data[6];
        if (applied_seq == DIAL_NO_ACK && mode != DIAL_NEUTRAL) continue;
        dial_set(&dial_motion, mode >> 3, mode & 7);
        applied_seq = poll_seq;
        awaiting = false;
        last_rx = now;
    }
    if (now - last_tx >= DIAL_PERIOD) {
        uint8_t packet[DIAL_SIZE];
        poll_seq = (poll_seq + 1) & DIAL_MASK;
        dial_frame(packet, DIAL_STATUS, poll_seq, applied_seq,
                   get_highest_layer(layer_state | default_layer_state),
                   !!host_keyboard_led_state().caps_lock,
                   dial_mode(dial_motion.scroll, dial_motion.gain));
        uart_transmit(packet, sizeof packet);
        last_tx = now;
        awaiting = true;
    }
}
#endif
