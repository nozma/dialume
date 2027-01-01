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
#define UART_DRIVER SIOD1
#define UART_TX_PIN GP8
#define UART_RX_PIN GP9
#define UART_TX_PAL_MODE 2
#define UART_RX_PAL_MODE 2
#define PICO_FLASH_SIZE_BYTES (16 * 1024 * 1024)
// R3-C2 is empty on both halves. Right has the identification diode.
#define SPLIT_HAND_MATRIX_GRID GP5, GP28
#define MATRIX_MASKED
#ifdef DIALUME_LINK_PROBE
#    ifdef DIALUME_RIGHT_BENCH
#        error "Split link probe must never be combined with the powered bench build"
#    endif
#    define SPLIT_TRANSACTION_IDS_USER DIAL_USB_STATUS
#endif
