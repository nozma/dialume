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
// Logical R3-C2 is reserved for right identification (physical Y6-C2).
#define MATRIX_MASKED
#if defined(DIALUME_LINK_PROBE) + defined(DIALUME_RIGHT_BENCH) + defined(DIALUME_SPLIT_BENCH) > 1
#    error "Select only one Dialume evaluation mode"
#endif
// Keep the RPC slots and split shared-memory layout identical during updates.
#define SPLIT_TRANSACTION_IDS_USER DIAL_USB_STATUS, DIAL_LED_STATUS

#define RGB_MATRIX_LED_COUNT 38
#define RGB_MATRIX_SPLIT {20, 18}
#define RGB_MATRIX_SLEEP
#define RGB_MATRIX_DEFAULT_ON false
#define RGB_MATRIX_DEFAULT_MODE RGB_MATRIX_SOLID_COLOR
#define RGB_MATRIX_DEFAULT_VAL 6
#define RGB_MATRIX_MAXIMUM_BRIGHTNESS 103
#define RGB_MATRIX_LED_FLUSH_LIMIT 32
#define ENABLE_RGB_MATRIX_CYCLE_LEFT_RIGHT
#define ENABLE_RGB_MATRIX_CYCLE_ALL
#define RGB_MATRIX_KEYPRESSES
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_SIMPLE
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_WIDE
// Vial's raw direct colour buffer does not travel over QMK split transport.
#define VIALRGB_NO_DIRECT
#define WS2812_DI_PIN GP20
#define DIAL_LED_EN GP29
#define WS2812_LED_COUNT 20
#define WS2812_PIO_USE_PIO1
#define WS2812_T0H 300
#define WS2812_T1H 650
#define WS2812_TRST_US 300
#define RGB_MATRIX_LED_PROCESS_LIMIT RGB_MATRIX_LED_COUNT
