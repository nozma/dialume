// SPDX-License-Identifier: GPL-2.0-or-later
// Split USB status. No UART or GPIO APIs here.
#include QMK_KEYBOARD_H
#include "atomic_util.h"
#include "transactions.h"
#include "usb_device_state.h"
#include "guard.h"
#include "link_probe.h"

// The QMK response buffer is reused. Never leave stale ACK bytes on a denial.
static void deny_status(uint8_t n, const void *data, uint8_t size, void *reply) {
    (void)n;
    (void)data;
    uint8_t *answer = reply;
    if (answer && size >= 1) answer[0] = 0;
    if (answer && size >= 2) answer[1] = 0;
}

#if defined(DIALUME_LINK_PROBE) || defined(DIALUME_SPLIT_BENCH)
// Separate wire tags ensure a diagnostic master cannot authorise a powered slave.
#ifdef DIALUME_SPLIT_BENCH
enum { FROM_LEFT = 0x53, ACK = 0x34 };
#else
enum { FROM_LEFT = 0x51, ACK = 0x32 };
#endif
enum { PROBE_MS = 100, EXPIRE_MS = 350, OFF = 0, PING = 1, LIVE = 2 };
static uint32_t sent_at, received_at;
static uint8_t sequence, previous;
static bool paused, seen;
// Debugger observations. Only the split bench build consumes remote status.
volatile bool dial_probe_remote, dial_probe_ack;

static void forget(void) {
    seen = false;
    dial_probe_remote = dial_probe_ack = false;
}

static void receive_status(uint8_t n, const void *data, uint8_t size, void *reply) {
    const uint8_t *p = data;
    uint8_t *answer = reply;
    deny_status(n, data, size, reply);
    uint32_t now = timer_read32();
    ATOMIC_BLOCK_RESTORESTATE {
        if (seen && now - received_at >= EXPIRE_MS) forget();
        if (!p || !answer || n != 4 || size != 2 || paused || is_keyboard_master() || is_keyboard_left() ||
            !dial_hand_valid() || !dial_sensor_ready() || p[0] != FROM_LEFT || p[2] > LIVE ||
            p[3] != (uint8_t)(0xa5 ^ p[0] ^ p[1] ^ p[2])) {
            forget();
        } else if (!seen || (uint8_t)(p[1] - previous) == 1) {
            dial_probe_remote = seen && p[2] == LIVE;
            seen = p[2] != OFF;
            previous = p[1];
            received_at = now;
            answer[0] = ACK;
            answer[1] = p[1];
        } else if (p[1] != previous) {
            forget(); // Lost sequence. Resynchronise on the next packet.
        }
    }
}

static void send_status(bool live) {
    uint32_t now = timer_read32();
    // After loss, require a new ping, a matching ACK and a consecutive frame.
    uint8_t status = live ? (dial_probe_ack && now - sent_at < EXPIRE_MS ? LIVE : PING) : OFF;
    sent_at = now;
    uint8_t msg[] = {FROM_LEFT, ++sequence, status, 0};
    msg[3] = 0xa5 ^ msg[0] ^ msg[1] ^ msg[2];
    uint8_t answer[2] = {0};
    bool received = transaction_rpc_exec(DIAL_USB_STATUS, sizeof msg, msg, sizeof answer, answer);
    dial_probe_ack = live && received && answer[0] == ACK && answer[1] == sequence;
}

void dial_probe_suspend(void) {
    // Best-effort revocation. Never rely on this frame reaching the slave.
    bool notify = !paused && is_keyboard_master() && is_keyboard_left() && dial_hand_valid();
    ATOMIC_BLOCK_RESTORESTATE {
        paused = true;
        forget();
    }
    if (notify) send_status(false);
}

void dial_probe_resume(void) {
    ATOMIC_BLOCK_RESTORESTATE {
        paused = false;
        forget();
    }
}

bool dial_probe_permit(void) {
    bool permit;
    ATOMIC_BLOCK_RESTORESTATE {
        permit = !paused && seen && dial_probe_remote && timer_read32() - received_at < EXPIRE_MS;
    }
    return permit;
}

void dial_probe_task(void) {
    bool ok = dial_hand_valid() && dial_sensor_ready();
    if (!is_keyboard_master()) {
        ATOMIC_BLOCK_RESTORESTATE {
            if (!ok || paused || is_keyboard_left() || (seen && timer_read32() - received_at >= EXPIRE_MS)) forget();
        }
        return;
    }
    if (!is_keyboard_left() || paused) return;
    bool live = ok && usb_device_state_get_configure_state() == USB_DEVICE_STATE_CONFIGURED;
    if ((!live && dial_probe_ack) || timer_read32() - sent_at >= PROBE_MS) send_status(live);
}
#endif

void dial_probe_init(void) {
    if (is_keyboard_master()) return;
#if defined(DIALUME_LINK_PROBE) || defined(DIALUME_SPLIT_BENCH)
    if (!is_keyboard_left() && dial_hand_valid()) {
        transaction_register_rpc(DIAL_USB_STATUS, receive_status);
        return;
    }
#endif
    transaction_register_rpc(DIAL_USB_STATUS, deny_status);
}
