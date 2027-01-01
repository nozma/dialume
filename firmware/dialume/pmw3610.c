// SPDX-License-Identifier: GPL-2.0-or-later
// PMW3610DM-SUDU, three-wire SPI mode 3. See PixArt datasheet rev 2.4.
// Polling keeps MOTION optional on both sides of the split.
#include "pointing_device.h"
#include "crc.h"
#include "gpio.h"
#include "keyboard.h"
#include "wait.h"
#include "pins.h"
#include "motion.h"
#include "guard.h"
extern dial_motion_t dial_motion;

#define CLK PMW3610_SCLK_PIN
#define DATA_PIN PMW3610_SDIO_PIN
#define SELECT_PIN PMW3610_CS_PIN
static pin_t direction, disable;
static bool ready;

// U6 bank 1 drives SCLK/CS. Only bank 2 changes direction. Release the
// current driver before the next one starts driving the shared SDIO line.
static void receive_mode(void) {
    gpio_set_pin_input(DATA_PIN);
    gpio_write_pin_low(direction);
}
static uint16_t resolution;

static void send_byte(uint8_t b) {
    for (uint8_t bit = 0x80; bit; bit >>= 1) {
        gpio_write_pin_low(CLK);
        gpio_write_pin(DATA_PIN, (b & bit) != 0);
        wait_us(1);
        gpio_write_pin_high(CLK);
        wait_us(1);
    }
}

static void start_command(uint8_t address) {
    gpio_write_pin_high(direction);
    wait_us(1);
    gpio_write_pin_high(DATA_PIN);
    gpio_set_pin_output(DATA_PIN);
    gpio_write_pin_low(SELECT_PIN);
    wait_us(1);
    send_byte(address);
}

static void put_reg(uint8_t reg, uint8_t data) {
    start_command(reg | 0x80);
    send_byte(data);
    wait_us(12);
    gpio_write_pin_high(SELECT_PIN);
    receive_mode();
    wait_us(50);
}

static void read_bytes(uint8_t reg, uint8_t *out, uint8_t count) {
    start_command(reg);
    receive_mode();
    wait_us(6);
    while (count--) {
        uint8_t byte = 0;
        for (uint8_t i = 0; i < 8; i++) {
            gpio_write_pin_low(CLK);
            wait_us(1);
            gpio_write_pin_high(CLK);
            byte = (byte << 1) | gpio_read_pin(DATA_PIN);
            wait_us(1);
        }
        *out++ = byte;
    }
    gpio_write_pin_high(SELECT_PIN);
    wait_us(3);
}

static uint8_t get_reg(uint8_t reg) {
    uint8_t data;
    read_bytes(reg, &data, 1);
    return data;
}

static void request_clock(void) {
    put_reg(0x41, 0xba);
    wait_us(350);
}

static void isolate(void) {
    gpio_write_pin_high(disable);
    receive_mode();
    ready = false;
    resolution = 0;
}

void pointing_device_driver_set_cpi(uint16_t cpi) {
    if (!ready) return;
    if (cpi < 200) cpi = 200;
    if (cpi > 3200) cpi = 3200;
    uint8_t step = (cpi + 100) / 200;
    request_clock();
    put_reg(0x7f, 0xff);
    // Do not copy orientation bits from a floating SDIO line.
    uint8_t current = get_reg(0x05);
    uint8_t requested = (current & 0xe0) | step;
    bool verified = (current & 0x1f) >= 1 && (current & 0x1f) <= 16;
    if (verified) {
        put_reg(0x05, requested);
        verified = get_reg(0x05) == requested;
    }
    put_reg(0x7f, 0);
    put_reg(0x41, 0xb5);
    // Confirm the page change as well. Suppress this sensor only on failure.
    ready = verified && get_reg(0) == 0x3e;
    if (ready) resolution = 200u * step;
    else isolate();
}

uint16_t pointing_device_driver_get_cpi(void) { return resolution; }

bool dial_sensor_ready(void) { return ready; }

void pointing_device_driver_init(void) {
    if (!dial_hand_valid()) {
        ready = false;
        resolution = 0;
        return;
    }
    direction = is_keyboard_left() ? PMW3610_LEFT_DIR_PIN : PMW3610_RIGHT_DIR_PIN;
    disable = is_keyboard_left() ? PMW3610_LEFT_OE_N_PIN : PMW3610_RIGHT_OE_N_PIN;
    isolate();
    gpio_set_pin_output(disable);
    gpio_set_pin_output(direction);
    gpio_write_pin_high(SELECT_PIN);
    gpio_set_pin_output(SELECT_PIN);
    gpio_write_pin_high(CLK);
    gpio_set_pin_output(CLK);
    // R7 holds both banks off during reset. This delay does not substitute
    // for checking the supply ramp with the actual sensor load.
    wait_ms(160);
    gpio_write_pin_low(disable);
    wait_us(10);
    gpio_write_pin_low(SELECT_PIN);
    wait_us(200);
    gpio_write_pin_high(SELECT_PIN);
    wait_us(10);
    if (get_reg(0) != 0x3e) { isolate(); return; }
    put_reg(0x3a, 0x5a);
    wait_ms(12);
    if (get_reg(0) != 0x3e) { isolate(); return; }
    request_clock();
    put_reg(0x2d, 0);
    wait_ms(12);
    if ((get_reg(0x2d) & 15) == 15 && get_reg(0) == 0x3e) {
        for (int reg = 2; reg <= 5; reg++) get_reg(reg);
        put_reg(0x11, 0x0d);
        put_reg(0x1b, 4);
        put_reg(0x1c, 4);
        put_reg(0x1d, 15);
        ready = true;
    }
    put_reg(0x41, 0xb5);
    if (ready) pointing_device_driver_set_cpi(800);
    else isolate();
}

static int16_t axis(uint8_t low, uint8_t high) {
    int16_t v = low | ((high & 15) << 8);
    if (v >= 2048) v -= 4096;
    return v < -127 ? -127 : v > 127 ? 127 : v;
}

// QMK copies the slave driver's packed report directly into split memory.
// The USB report ID is only assigned later by host_mouse_send on the master.
#ifndef MOUSE_SHARED_EP
#    error "Dialume requires the shared mouse endpoint for split motion tags"
#endif
_Static_assert(sizeof(report_mouse_t) == 6, "Review the split mouse format");

static uint8_t generation, last_motion_crc;

static void tag_motion(report_mouse_t *report) {
    report->report_id = 0;
    if (is_keyboard_master() || !(report->x || report->y || report->h || report->v)) return;

    // QMK may reuse its previous payload when CRCs match. A single varying
    // byte yields distinct CRC8 values, so three candidates avoid two values.
    // Keep idle reports constant to avoid polling six extra bytes at rest.
    const report_mouse_t idle = {0};
    uint8_t idle_crc = crc8(&idle, sizeof idle);
    for (uint8_t i = 0; i < 3; ++i) {
        if (++generation == 0) generation = 1;
        report->report_id = generation;
        uint8_t next = crc8(report, sizeof *report);
        if (next != idle_crc && next != last_motion_crc) {
            last_motion_crc = next;
            return;
        }
    }
}

report_mouse_t pointing_device_driver_get_report(report_mouse_t report) {
    report.x = report.y = 0;
    if (ready) {
        uint8_t b[4];
        read_bytes(0x12, b, sizeof b);
        if ((b[0] & 0x80) && b[0] != 0xff) {
            report.x = axis(b[1], b[3] >> 4);
            report.y = axis(b[2], b[3]);
        }
    }
    if (!is_keyboard_left()) {
        report.h = report.v = 0;
        int8_t x = dial_axis(report.x, &dial_motion.dx, &dial_motion);
        int8_t y = dial_axis(report.y, &dial_motion.dy, &dial_motion);
        if (dial_motion.scroll) {
            report.h = x; report.v = -y;
            report.x = report.y = 0;
        } else {
            report.x = x; report.y = y;
        }
    }
    tag_motion(&report);
    return report;
}
