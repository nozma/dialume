// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H
#include "rgb_matrix_drivers.h"
#include "ws2812.h"
#include "wait.h"
#include "dial_rgb.h"
#include "transactions.h"
#include "usb_device_state.h"
#include "atomic_util.h"
#include "guard.h"

// GRB output uses PIO1 + DMA. The split serial link keeps PIO0.
// Distinct mode tags prevent both the old two-byte budget and a diagnostic
// image from enabling a display build. No raw Vial write bypasses this limit.
#if defined(DIALUME_SPLIT_BENCH)
enum { TAG = 0xE3 };
#elif defined(DIALUME_RIGHT_BENCH)
enum { TAG = 0xE2 };
#elif defined(DIALUME_LINK_PROBE)
enum { TAG = 0xE1 };
#else
enum { TAG = 0xE0 };
#endif
enum { LEFT_LEDS = 20, RIGHT_LEDS = 18, PWM_PER_KEY = 30,
       RAMP_MS = 180, BLACK_MS = 5, RESTART_MS = 1500, REFRESH_MS = 75, EXPIRE_MS = 240 };
enum { OFF, PANEL_ONLY, PREPARE, SHOW };
_Static_assert(LEFT_LEDS + RIGHT_LEDS == RGB_MATRIX_LED_COUNT && LEFT_LEDS == WS2812_LED_COUNT, "LED count");
#include "dial_led_map.h"

static uint8_t pixels[WS2812_LED_COUNT][3];
static bool ready, powered, visible, showing, peer_ready, cooling;
static uint8_t blacks, sent;
static volatile bool paused, acknowledged;
static volatile uint8_t grant;
static uint32_t last_announce, power_since, last_black, last_cut;
static volatile uint32_t last_received;

static void data_low(void) {
    // Disconnect the PIO output before cutting its receiver's supply, even
    // when a DMA frame is in progress. Do not drive a dead DIN high.
    gpio_write_pin_low(WS2812_DI_PIN);
    gpio_set_pin_output(WS2812_DI_PIN);
}

static void black(void);
static void power_off(void) {
    if (showing) {
        black();
        wait_ms(2); // 20 GRB words plus reset. DIN must stay connected until latched.
    }
    data_low();
    gpio_write_pin_low(DIAL_LED_EN);
    if (powered) {
        last_cut = timer_read32();
        cooling = true; // Allow the input reservoir and EN delay network to drain.
    }
    powered = visible = showing = acknowledged = false;
    blacks = 0;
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

// Reserve one count for every nonzero component, then scale the rest.
// Clip highlights first, then fit the whole local scene. Never change QMK's
// source buffer, or successive flushes would dim a static frame repeatedly.
static uint8_t scale_channel(uint8_t value, uint32_t num, uint32_t den) {
    return value ? 1u + (value - 1u) * num / den : 0;
}

static void limit_frame(void) {
    static const uint8_t cap[] = {103, 54, 75};
    const uint8_t n = count();
    const uint32_t budget = n * PWM_PER_KEY;
    uint8_t v[WS2812_LED_COUNT][3] = {0};
    uint32_t total = 0, lit = 0;
    for (uint8_t i = 0; i < n; ++i) {
        uint32_t num = 1, den = 1;
        for (uint8_t j = 0; j < 3; ++j) {
            uint8_t c = pixels[i][j];
            if (c > cap[j] && (c - 1u) * num > (cap[j] - 1u) * den) {
                num = cap[j] - 1u;
                den = c - 1u;
            }
        }
        for (uint8_t j = 0; j < 3; ++j) {
            v[i][j] = scale_channel(pixels[i][j], num, den);
            total += v[i][j];
            lit += v[i][j] != 0;
        }
    }
    for (uint8_t i = 0; i < WS2812_LED_COUNT; ++i) {
        if (total > budget) {
            for (uint8_t j = 0; j < 3; ++j)
                v[i][j] = scale_channel(v[i][j], budget - lit, total - lit);
        }
        ws2812_set_color(i, v[i][0], v[i][1], v[i][2]);
    }
}

// The published ceilings are final linear PWM bytes, independent of QMK CIE.
rgb_t rgb_matrix_hsv_to_rgb(hsv_t hsv) {
    return hsv_to_rgb_nocie(hsv);
}

static bool valid_session(void) {
    if (!ready || paused || !dial_hand_valid() || rgb_matrix_get_suspend_state()) return false;
    if (is_keyboard_master()) return usb_device_state_get_configure_state() == USB_DEVICE_STATE_CONFIGURED;
    bool live;
    ATOMIC_BLOCK_RESTORESTATE {
        live = grant && timer_read32() - last_received < EXPIRE_MS;
        if (!live) grant = OFF;
    }
    return live;
}

static bool requested(void) {
    return rgb_matrix_is_enabled() && rgb_matrix_get_val() != 0;
}

static void black(void) {
    for (uint8_t i = 0; i < WS2812_LED_COUNT; ++i) ws2812_set_color(i, 0, 0, 0);
    ws2812_flush();
    showing = false;
}

// The housekeeping task owns GP29. An all-black reactive frame, a disabled
// effect or a zero V must never reset a display using this same converter.
static void flush(void) {
    if (!visible || !valid_session() || !requested() || (!is_keyboard_master() && grant != SHOW)) return;
    limit_frame();
    ws2812_flush();
    showing = true;
}

const rgb_matrix_driver_t rgb_matrix_driver = {
    .init = driver_init, .set_color = set_pixel, .set_color_all = set_all, .flush = flush,
};

// Never drive pins in the RPC callback. A new session requires preparation
// before SHOW. Absence of an ACK keeps the master dark.
static void receive(uint8_t n, const void *data, uint8_t size, void *reply) {
    const uint8_t *msg = data;
    uint8_t *answer = reply;
    uint8_t cmd = n == 2 && msg && msg[0] == TAG && msg[1] <= SHOW ? msg[1] : OFF;
    uint32_t now = timer_read32();
    ATOMIC_BLOCK_RESTORESTATE {
        if (now - last_received >= EXPIRE_MS) grant = OFF;
        if (paused || !answer || size != 1 || (cmd == SHOW && !grant)) cmd = OFF;
        if (!cmd) acknowledged = false;
        grant = cmd;
        last_received = now;
        if (answer && size) answer[0] = acknowledged && cmd ? TAG : 0;
    }
}

static void announce(uint8_t cmd) {
    uint8_t msg[] = {TAG, cmd}, answer = 0;
    last_announce = timer_read32();
    sent = cmd;
    bool ok = transaction_rpc_exec(DIAL_LED_STATUS, sizeof msg, msg, 1, &answer);
    peer_ready = cmd && ok && answer == TAG;
}

bool dial_rgb_stable(void) {
    return powered && blacks == 2 && timer_read32() - last_black >= BLACK_MS && valid_session();
}

static void start_rail(void) {
    uint32_t now = timer_read32();
    if (!powered) {
        if (cooling) return;
        gpio_write_pin_high(DIAL_LED_EN);
        power_since = now;
        powered = true;
        return;
    }
    if (blacks == 2 || now - power_since < RAMP_MS || (blacks && now - last_black < BLACK_MS)) return;
    if (!blacks) palSetLineMode(WS2812_DI_PIN, PAL_RP_PAD_SLEWFAST | PAL_RP_GPIO_OE | PAL_MODE_ALTERNATE_PIO1);
    black();
    last_black = now;
    ++blacks;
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
        grant = OFF;
    }
    power_off();
    if (sent) announce(OFF);
}

void dial_rgb_resume(void) {
    dial_rgb_pause();
    paused = false;
}

void dial_rgb_task(void) {
    const bool master = is_keyboard_master();
    const bool session = valid_session();
    const bool rgb = session && requested() && (master || grant >= PREPARE);
    bool panel = false, panel_ready = true, right_first = false, standalone = false;
#if defined(DIALUME_RIGHT_BENCH) || defined(DIALUME_SPLIT_BENCH)
    panel = session && !is_keyboard_left() && dial_display_requested();
    panel_ready = is_keyboard_left() || (panel && dial_display_ready());
#    ifdef DIALUME_SPLIT_BENCH
    // Left host: the remote display must boot even when the effect is off.
    right_first = master && is_keyboard_left();
#    else
    standalone = true;
#    endif
#endif
    if (timer_read32() - last_announce >= EXPIRE_MS) peer_ready = false;
    if (cooling && timer_read32() - last_cut >= RESTART_MS) cooling = false;
    const bool run = panel || (rgb && (!right_first || peer_ready));
    if (run) start_rail();
    else if (powered) power_off();

    bool local = dial_rgb_stable() && panel_ready;
    if (master && !standalone) {
        uint8_t cmd = OFF;
        if (session && right_first && !rgb) cmd = PANEL_ONLY;
        else if (rgb && (right_first || local)) cmd = local && peer_ready ? SHOW : PREPARE;
        if (cmd != sent || (cmd && timer_read32() - last_announce >= REFRESH_MS)) announce(cmd);
    }
    acknowledged = local;
    visible = local && rgb && (standalone || (master ? peer_ready && sent == SHOW : grant == SHOW));
    if (!visible && showing) black();
}
