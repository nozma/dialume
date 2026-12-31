// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
typedef struct { uint8_t scroll, gain; int16_t dx, dy; } dial_motion_t;
static inline void dial_set(dial_motion_t *m, uint8_t scroll, uint8_t gain) {
    if (m->scroll != scroll || m->gain != gain) {
        m->scroll = scroll; m->gain = gain; m->dx = m->dy = 0;
    }
}
// Fractional counts survive slow motion. One wheel tick per 32 counts at 1x.
static inline int8_t dial_axis(int8_t v, int16_t *rem, const dial_motion_t *m) {
    int16_t divisor = m->scroll ? 128 : 4;
    int16_t n = v * (m->gain + 1) + *rem;
    *rem = n % divisor;
    int16_t q = n / divisor;
    return q < -127 ? -127 : q > 127 ? 127 : q;
}
