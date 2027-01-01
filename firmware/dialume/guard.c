// SPDX-License-Identifier: GPL-2.0-or-later
#include "gpio.h"
#include "wait.h"
#include "keyboard.h"
#include "guard.h"
#include "pins.h"

static bool sampled, valid, strap_left;

bool dial_hand_valid(void) {
    if (!sampled) {
        // R7 pulls left OE_N high. R27 pulls right XARM low. An open strap
        // follows the internal pulls instead. Keep XREQ passive throughout.
        gpio_set_pin_input_high(DIAL_ARM_PIN);
        wait_us(50);
        bool up = gpio_read_pin(DIAL_ARM_PIN);
        gpio_set_pin_input_low(DIAL_ARM_PIN);
        wait_us(50);
        bool down = gpio_read_pin(DIAL_ARM_PIN);
        gpio_set_pin_input(DIAL_ARM_PIN);
        strap_left = up;
        valid = up == down && up == is_keyboard_left();
#ifdef DIALUME_RIGHT_BENCH
        valid = valid && !up;
#endif
        sampled = true;
    }
    return valid && strap_left == is_keyboard_left();
}
