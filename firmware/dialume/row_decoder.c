// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H
#include "wait.h"

#if defined(MATRIX_ROW_PINS) || defined(MATRIX_COL_PINS) || defined(SPLIT_HAND_MATRIX_GRID)
#    error "The decoder PCB requires matrix_size without direct matrix pin definitions"
#endif

static const pin_t cols[] = {GP26, GP27, GP28};
enum { HALF_ROWS = 4, BANKS = 8, PINS_PER_BANK = 3, ID_BANK = 6, ID_COL = 2 };
_Static_assert(MATRIX_ROWS == 2 * HALF_ROWS && MATRIX_COLS == 2 * PINS_PER_BANK, "Vial split matrix dimensions disagree with U12");

static void choose(uint8_t bank) {
    gpio_write_pin(GP4, bank & 1);
    gpio_write_pin(GP5, (bank >> 1) & 1);
    gpio_write_pin(GP22, (bank >> 2) & 1);
    wait_us(30); // Allow released columns to rise after selecting the active-low output.
}

void matrix_init_custom(void) {
    for (uint8_t i = 0; i < PINS_PER_BANK; ++i) gpio_set_pin_input_high(cols[i]);
    gpio_write_pin_low(GP4);
    gpio_write_pin_low(GP5);
    gpio_write_pin_low(GP22);
    gpio_set_pin_output(GP4);
    gpio_set_pin_output(GP5);
    gpio_set_pin_output(GP22);
    choose(0);
}

// QMK probes before matrix_init. D92 connects Y6 to C2 only on the right.
bool is_keyboard_left_impl(void) {
    matrix_init_custom();
    choose(ID_BANK);
    bool left = gpio_read_pin(cols[ID_COL]);
    choose(0);
    return left;
}

bool matrix_scan_custom(matrix_row_t m[]) {
    matrix_row_t next[HALF_ROWS] = {0};
    // Gray code changes one address bit at a time, including Y4 -> Y0.
    for (uint8_t i = 0; i < BANKS; ++i) {
        uint8_t bank = i ^ (i >> 1);
        choose(bank);
        for (uint8_t col = 0; col < PINS_PER_BANK; ++col) {
            if (!gpio_read_pin(cols[col])) next[bank >> 1] |= 1u << (col + PINS_PER_BANK * (bank & 1));
        }
    }
    next[ID_BANK >> 1] &= ~(1u << ID_COL);
    bool changed = false;
    for (uint8_t r = 0; r < HALF_ROWS; ++r) {
        changed |= m[r] != next[r];
        m[r] = next[r];
    }
    return changed;
}
