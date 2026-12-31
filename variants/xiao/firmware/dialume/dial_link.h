// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stdbool.h>
enum { DIAL_STATUS = 1, DIAL_CONTROL = 2, DIAL_PERIOD = 100, DIAL_LOST = 500 };
typedef struct { uint8_t data[5], count; uint32_t last; } dial_rx_t;
// All valid payload bytes and check bytes are distinct from the sync marker.
static inline void dial_frame(uint8_t *p, uint8_t kind, uint8_t a, uint8_t b) {
    p[0]=0xa5; p[1]=kind; p[2]=a; p[3]=b; p[4]=0x55 ^ kind ^ a ^ b;
}
static inline bool dial_feed(dial_rx_t *r, uint8_t b, uint32_t now, uint8_t kind) {
    if (now - r->last > 30 || b == 0xa5) r->count = 0;
    r->last = now;
    if (!r->count && b != 0xa5) return false;
    uint8_t *p = r->data;
    p[r->count++] = b;
    if (r->count < 5) return false;
    r->count = 0;
    if (p[1] != kind || (0x55 ^ kind ^ p[2] ^ p[3]) != p[4]) return false;
    if (kind == DIAL_STATUS) return p[2] <= 31 && p[3] <= 1;
    return kind == DIAL_CONTROL && p[2] <= 1 && p[3] >= 1 && p[3] <= 5;
}
