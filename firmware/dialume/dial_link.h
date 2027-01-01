// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stdbool.h>

// New kinds keep legacy 5-byte packets from operating either endpoint.
// A5, kind, poll sequence, last applied sequence or NO_ACK, layer, Caps,
// mode (bit 3 scroll, low 3 bits gain), XOR of bytes 1..6 seeded with 55.
enum { DIAL_STATUS = 3, DIAL_CONTROL = 4, DIAL_PERIOD = 100, DIAL_LOST = 500,
       DIAL_SIZE = 8, DIAL_MASK = 63, DIAL_NO_ACK = 127, DIAL_NEUTRAL = 3 };
typedef struct { uint8_t data[DIAL_SIZE], count; uint32_t last; } dial_rx_t;

static inline uint8_t dial_mode(uint8_t scroll, uint8_t gain) {
    return (scroll << 3) | gain;
}
static inline uint8_t dial_check(const uint8_t *p) {
    return 0x55 ^ p[1] ^ p[2] ^ p[3] ^ p[4] ^ p[5] ^ p[6];
}
static inline void dial_frame(uint8_t *p, uint8_t kind, uint8_t seq, uint8_t ack,
                              uint8_t layer, uint8_t caps, uint8_t mode) {
    p[0]=0xa5; p[1]=kind; p[2]=seq; p[3]=ack;
    p[4]=layer; p[5]=caps; p[6]=mode; p[7]=dial_check(p);
}
// No valid payload or check byte has its high bit set.
static inline bool dial_feed(dial_rx_t *r, uint8_t b, uint32_t now, uint8_t kind) {
    if (now - r->last > 30 || b == 0xa5) r->count = 0;
    r->last = now;
    if (!r->count && b != 0xa5) return false;
    uint8_t *p = r->data;
    p[r->count++] = b;
    if (r->count < DIAL_SIZE) return false;
    r->count = 0;
    if (p[1] != kind || dial_check(p) != p[7] || p[2] > DIAL_MASK) return false;
    if (p[6] > 13 || (p[6] & 7) < 1 || (p[6] & 7) > 5) return false;
    if (kind == DIAL_STATUS)
        return p[4] <= 31 && p[5] <= 1 &&
               (p[3] <= DIAL_MASK || (p[3] == DIAL_NO_ACK && p[6] == DIAL_NEUTRAL));
    return kind == DIAL_CONTROL && p[3] == DIAL_NO_ACK && !p[4] && !p[5];
}
