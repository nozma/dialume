// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H
#include "rgb_matrix_drivers.h"
#include "ws2812.h"
#include "dial_rgb.h"
#include "transactions.h"
#include "usb_device_state.h"
#include "atomic_util.h"
#include "guard.h"

// GRB output uses PIO1 + DMA. The split serial link keeps PIO0.
// Reserve headroom on both halves whenever the display can be powered,
// including during startup and reconnection. Do not infer it from USB side.
#if defined(DIALUME_RIGHT_BENCH) || defined(DIALUME_SPLIT_BENCH)
enum { PWM_BUDGET = 360 };
#else
enum { PWM_BUDGET = 1000 };
#endif
enum { LEFT_LEDS = 20, RIGHT_LEDS = 18, RAMP_MS = 30, REFRESH_MS = 75, EXPIRE_MS = 240 };
_Static_assert(LEFT_LEDS + RIGHT_LEDS == RGB_MATRIX_LED_COUNT && LEFT_LEDS == WS2812_LED_COUNT, "LED count");
#include "dial_led_map.h"

static uint8_t pixels[WS2812_LED_COUNT][3];
static bool ready, paused, powered, streaming, announced;
static uint32_t last_announce, power_since;
static volatile bool authorised;
static volatile uint32_t last_received;

static void data_low(void) {
    // Disconnect the PIO output before cutting its receiver's supply, even
    // when a DMA frame is in progress. Do not drive a dead DIN high.
    gpio_write_pin_low(WS2812_DI_PIN);
    gpio_set_pin_output(WS2812_DI_PIN);
}

static void power_off(void) {
    data_low();
    gpio_write_pin_low(DIAL_LED_EN);
    powered = streaming = false;
}

static void driver_init(void) {
    gpio_write_pin_low(DIAL_LED_EN);
    gpio_set_pin_output(DIAL_LED_EN);
    ws2812_init();
    power_off();
}

static uint8_t count(void) {
    return is_keyboard_left() ? LEFT_LEDS : RIGHT_LEDS;
}

// QMK also calls set_color for all 38 indices when clearing the split matrix.
int rgb_matrix_led_index(int index) {
    if (index < 0 || index >= RGB_MATRIX_LED_COUNT) return -1;
    return is_keyboard_left() ? (index < LEFT_LEDS ? index : -1) : (index >= LEFT_LEDS ? index - LEFT_LEDS : -1);
}

static void set_pixel(int i, uint8_t r, uint8_t g, uint8_t b) {
    if (i < 0 || i >= count()) return;
    pixels[i][0] = r;
    pixels[i][1] = g;
    pixels[i][2] = b;
}

static void set_all(uint8_t r, uint8_t g, uint8_t b) {
    for (int i = 0; i < count(); ++i) set_pixel(i, r, g, b);
}

// Budget applies after colour conversion to every local RGB channel. Distribute
// fractional units across a frame, without temporal dithering or cumulative loss.
// Uniform white stays neutral even if that leaves a few PWM steps unused.
static bool limit_frame(void) {
    const uint8_t n = count();
    uint32_t sum = 0;
    bool uniform = true;
    for (uint8_t i = 0; i < n; ++i) {
        for (uint8_t j = 0; j < 3; ++j) {
            sum += pixels[i][j];
            if (pixels[i][j] != pixels[0][0]) uniform = false;
        }
    }
    if (!sum) return false;
    uint32_t remainder = sum / 2;
    for (uint8_t i = 0; i < n; ++i) {
        uint8_t v[3];
        for (uint8_t j = 0; j < 3; ++j) {
            if (uniform && pixels[i][j] > PWM_BUDGET / (3 * LEFT_LEDS)) v[j] = PWM_BUDGET / (3 * LEFT_LEDS);
            else if (sum <= PWM_BUDGET) v[j] = pixels[i][j];
            else {
                remainder += (uint32_t)pixels[i][j] * PWM_BUDGET;
                v[j] = remainder / sum;
                remainder %= sum;
            }
        }
        ws2812_set_color(i, v[0], v[1], v[2]);
    }
    for (uint8_t i = n; i < WS2812_LED_COUNT; ++i) ws2812_set_color(i, 0, 0, 0);
    return true;
}

// With a low 0..32 control range, QMK's 8-bit CIE curve would collapse
// most of the slider to zero or one. Apply the frame limiter after linear HSV.
rgb_t rgb_matrix_hsv_to_rgb(hsv_t hsv) {
    return hsv_to_rgb_nocie(hsv);
}

static bool allowed(void) {
    if (!ready || paused || !dial_hand_valid() || rgb_matrix_get_suspend_state()) return false;
#ifdef DIALUME_SPLIT_BENCH
    // A left USB host supplies the display over TRRS. In this test build,
    // both ends independently keep the LED rail off on that path. A stale
    // permission alone must never power up the right slave.
    const bool left_usb = is_keyboard_master() ? is_keyboard_left() : !is_keyboard_left();
    if (left_usb) return false;
#endif
    // Vial can select value zero without disabling the effect. Revoke the
    // lease independently of delivery of QMK's RGB configuration packet.
    if (!rgb_matrix_is_enabled() || rgb_matrix_get_val() == 0) return false;
    if (is_keyboard_master()) return usb_device_state_get_configure_state() == USB_DEVICE_STATE_CONFIGURED;
    bool live;
    ATOMIC_BLOCK_RESTORESTATE {
        live = authorised && timer_read32() - last_received < EXPIRE_MS;
        if (!live) authorised = false;
    }
    return live;
}

static void flush(void) {
    if (!allowed() || !limit_frame()) {
        if (powered) power_off();
        return;
    }
    if (!powered) {
        gpio_write_pin_high(DIAL_LED_EN);
        power_since = timer_read32();
        powered = true;
    }
    if (!streaming) {
        // TPS22918, CT = 4.7 nF: typical 10–90% rise 12.05 ms at 5 V.
        // Hold DIN low across startup, SK6803 reset and any previous DMA.
        // Defer the first frame instead of blocking scans and split traffic.
        if (timer_read32() - power_since < RAMP_MS) return;
        palSetLineMode(WS2812_DI_PIN, PAL_RP_PAD_SLEWFAST | PAL_RP_GPIO_OE | PAL_MODE_ALTERNATE_PIO1);
        streaming = true;
    }
    ws2812_flush();
}

const rgb_matrix_driver_t rgb_matrix_driver = {
    .init = driver_init, .set_color = set_pixel, .set_color_all = set_all, .flush = flush,
};

// QMK's split RGB state can remain enabled indefinitely after transport loss.
// Only a live, configured USB master issues a short renewable permission.
static void receive(uint8_t n, const void *data, uint8_t size, void *reply) {
    (void)size;
    (void)reply;
    const uint8_t *msg = data;
    // A mismatched or previous-generation master must never enable this
    // half. Zero revokes the lease. The master can still bench-test alone.
    const uint16_t budget = n == 2 && msg ? (uint16_t)msg[0] | ((uint16_t)msg[1] << 8) : 0;
    ATOMIC_BLOCK_RESTORESTATE {
        authorised = !paused && budget == PWM_BUDGET;
        last_received = timer_read32();
    }
}

static void announce(bool on) {
    const uint16_t budget = on ? PWM_BUDGET : 0;
    const uint8_t msg[] = {(uint8_t)budget, (uint8_t)(budget >> 8)};
    last_announce = timer_read32();
    announced = on;
    transaction_rpc_send(DIAL_LED_STATUS, sizeof msg, msg);
}

void dial_rgb_start(void) {
    // Vial's 8x6 keymap and EEPROM offsets are unchanged. Older builds may
    // leave QMK's reserved RGB field erased. Initialise only that field.
    if (rgb_matrix_get_mode() >= RGB_MATRIX_EFFECT_MAX || rgb_matrix_get_val() > RGB_MATRIX_MAXIMUM_BRIGHTNESS) {
        eeconfig_update_rgb_matrix_default();
    }
    // Explicit opt-in on every boot, including after Vial saved an enabled effect.
    rgb_matrix_disable_noeeprom();
    if (!is_keyboard_master()) transaction_register_rpc(DIAL_LED_STATUS, receive);
    ready = true;
}

void dial_rgb_pause(void) {
    ATOMIC_BLOCK_RESTORESTATE {
        paused = true;
        authorised = false;
    }
    power_off();
    if (announced) announce(false);
}

void dial_rgb_resume(void) {
    dial_rgb_pause();
    paused = false;
}

void dial_rgb_task(void) {
    bool on = allowed();
    if (!on && powered) power_off();
    if (is_keyboard_master() && (on != announced || (on && timer_read32() - last_announce >= REFRESH_MS))) announce(on);
}
