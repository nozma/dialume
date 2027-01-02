// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stdbool.h>
typedef struct {
    uint8_t scroll, gain;
    bool pressed, tap_candidate;
    int16_t x0, y0, x1, y1;
    uint32_t start;
} dial_ui_t;

static inline void dial_reset(dial_ui_t *u) {
    u->pressed = u->tap_candidate = false;
    u->scroll = 0;
    u->gain = 3;
}
static inline bool dial_gesture(dial_ui_t *u, bool down, int x, int y, uint32_t now) {
    if (down) {
        if (!u->pressed) {
            u->pressed = true;
            u->start = now;
            u->x0 = x; u->y0 = y;
            u->tap_candidate = y>=120 && y<192;
        }
        // Returning to the start after a drag must not turn it into a tap.
        if (x<u->x0-12 || x>u->x0+12 || y<u->y0-12 || y>u->y0+12)
            u->tap_candidate = false;
        u->x1 = x; u->y1 = y;
        return false;
    }
    if (!u->pressed) return false;
    u->pressed = false;
    int dx=u->x1-u->x0, dy=u->y1-u->y0;
    uint32_t ms=now-u->start;
    if (ms<24 || ms>900 || dx>32 || dx< -32) return false;
    if (dy<=-36 && u->gain<5) ++u->gain;
    else if (dy>=36 && u->gain>1) --u->gain;
    else if (u->tap_candidate && ms<=320) u->scroll ^= 1;
    else return false;
    return true;
}
