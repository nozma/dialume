// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "pins.h"
#define SPLIT_USB_DETECT
#define SPLIT_LAYER_STATE_ENABLE
#define SPLIT_LED_STATE_ENABLE
#define SPLIT_POINTING_ENABLE
#define POINTING_DEVICE_COMBINED
#define NUM_ENCODERS_RIGHT 0
#define ENCODER_A_PINS_RIGHT { NO_PIN, NO_PIN }
#define ENCODER_B_PINS_RIGHT { NO_PIN, NO_PIN }
#define ENCODER_RESOLUTION 4
#define OLED_DISPLAY_128X32
#define OLED_DISPLAY_ADDRESS 0x3C
#define I2C_DRIVER I2CD1
#define PICO_FLASH_SIZE_BYTES (16 * 1024 * 1024)
// R3-C2 is empty on both halves. Right has the identification diode.
#define SPLIT_HAND_MATRIX_GRID GP5, GP28
#define MATRIX_MASKED
