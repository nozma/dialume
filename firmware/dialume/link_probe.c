// SPDX-License-Identifier: GPL-2.0-or-later
// Observe split USB status only. No UART, GPIO, or display power control.
#include QMK_KEYBOARD_H
#include "atomic_util.h"
#include "transactions.h"
#include "usb_device_state.h"
#include "guard.h"

enum { PROBE_MS = 100, EXPIRE_MS = 350, FROM_LEFT = 0x51, ACK = 0x32 };
static uint32_t sent_at, received_at;
static uint8_t sequence, previous;
static bool paused, seen;
// Diagnostic observations for the debugger, never power permissions.
volatile bool dial_probe_remote, dial_probe_ack;

static void forget(void) {
    seen = false;
    dial_probe_remote = dial_probe_ack = false;
}

static void receive_status(uint8_t n, const void *data, uint8_t size, void *reply) {
    const uint8_t *p = data;
    uint8_t *answer = reply;
    if (size == 2) answer[0] = answer[1] = 0;
    uint32_t now = timer_read32();
    ATOMIC_BLOCK_RESTORESTATE {
        if (n != 4 || size != 2 || paused || is_keyboard_master() || is_keyboard_left() ||
            !dial_hand_valid() || !dial_sensor_ready() || p[0] != FROM_LEFT || p[2] > 1 ||
            p[3] != (uint8_t)(0xa5 ^ p[0] ^ p[1] ^ p[2])) {
            forget();
        } else if (!seen || (uint8_t)(p[1] - previous) == 1) {
            seen = true;
            previous = p[1];
            received_at = now;
            dial_probe_remote = p[2] == 1;
            answer[0] = ACK;
            answer[1] = p[1];
        } else if (p[1] != previous) {
            forget(); // Lost sequence. Resynchronise on the next packet.
        }
    }
}

void dial_probe_init(void) {
    if (!is_keyboard_master() && !is_keyboard_left() && dial_hand_valid())
        transaction_register_rpc(DIAL_USB_STATUS, receive_status);
}

void suspend_power_down_user(void) {
    ATOMIC_BLOCK_RESTORESTATE {
        paused = true;
        forget();
    }
}

void suspend_wakeup_init_user(void) {
    ATOMIC_BLOCK_RESTORESTATE {
        paused = false;
        forget();
    }
}

void housekeeping_task_user(void) {
    bool ok = dial_hand_valid() && dial_sensor_ready();
    if (!is_keyboard_master()) {
        ATOMIC_BLOCK_RESTORESTATE {
            if (!ok || paused || is_keyboard_left() || (seen && timer_read32() - received_at >= EXPIRE_MS)) forget();
        }
        return;
    }
    uint32_t now = timer_read32();
    bool live = ok && is_keyboard_left() && !paused &&
                usb_device_state_get_configure_state() == USB_DEVICE_STATE_CONFIGURED;
    if (!live) dial_probe_ack = false;
    if (!is_keyboard_left() || now - sent_at < PROBE_MS) return;
    sent_at = now;
    uint8_t msg[] = {FROM_LEFT, ++sequence, live, 0};
    msg[3] = 0xa5 ^ msg[0] ^ msg[1] ^ msg[2];
    uint8_t answer[2] = {0};
    bool received = transaction_rpc_exec(DIAL_USB_STATUS, sizeof msg, msg, sizeof answer, answer);
    dial_probe_ack = live && received && answer[0] == ACK && answer[1] == sequence;
}
