// SPDX-License-Identifier: GPL-2.0-or-later
#include <Adafruit_TinyUSB.h>
#include <Seeed_GFX.h>
#include "board/boards/XIAO_LCD_Board.h"
#include "driver/tft/Driver_JD9853A.h"
#include "panel/Panel_TFT.h"
#include "touch/Touch_AXS5106L.h"
#include "dial_link.h"
#include "gesture.h"

Seeed_GFX screen;
Touch_AXS5106L panelTouch(-1, D7, Wire, 172, 320);
static dial_rx_t incoming;
static dial_ui_t ui = {};
static uint32_t received;
static uint8_t replied = DIAL_NO_ACK, requested = DIAL_NEUTRAL, applied = DIAL_NEUTRAL;
static bool released;
static uint8_t layer, caps;
static bool online, dirty, ready;

static void paint() {
    screen.fillScreen(TFT_BLACK);
    screen.setTextDatum(MC_DATUM);
    screen.setTextColor(TFT_WHITE, TFT_BLACK);
    if (!online) {
        screen.drawString("DIALUME", 86, 128, 4);
        screen.drawString("NO LINK", 86, 188, 2);
        return;
    }
    char title[24];
    snprintf(title, sizeof title, "LAYER  %02u   %s", (unsigned)layer, caps ? "CAPS" : "");
    screen.drawString(title, 86, 32, 2);
    screen.setTextColor(TFT_CYAN, TFT_BLACK);
    screen.drawString(layer ? "FN" : "BASE", 86, 80, 4);
    screen.fillRect(16, 117, 140, 2, TFT_DARKGREY);
    screen.drawString((applied & 8) ? "SCROLL" : "POINTER", 86, 156, 4);
    screen.setTextColor(TFT_WHITE, TFT_BLACK);
    screen.drawString("800", 86, 209, 4);
    screen.drawString("CPI   /   GAIN", 86, 246, 2);
    for (int i=0; i<5; ++i) screen.fillRect(20+27*i, 283, 23, 8, i<(applied & 7) ? TFT_ORANGE : TFT_DARKGREY);
}

void setup() {
    pinMode(D18, OUTPUT);
    digitalWrite(D18, LOW);
    Serial1.setPins(D11, D12);
    Serial1.begin(115200);
    // 38 = LCD reset on this Plus board. Manage the backlight independently.
    if (!screen.begin<Board_XIAO_1inch47_Touch_Display<38, -1>, Config_Seeed_1inch47_Touch_JD9853A>()) return;
    if (!screen.attachTouch(panelTouch, screen.panel().driver().bus())) return;
    dial_reset(&ui);
    paint();
    analogWriteResolution(8);
    analogWrite(D18, 24);
    ready = true;
}

static void lose_link() {
    if (online) dirty = true;
    online = released = false;
    replied = DIAL_NO_ACK;
    requested = applied = DIAL_NEUTRAL;
    dial_reset(&ui);
}

void loop() {
    if (!ready) { delay(50); return; }
    uint32_t now = millis();
    if (replied != DIAL_NO_ACK && now-received >= DIAL_LOST) lose_link();
    for (int i=0; i<32 && Serial1.available(); ++i) {
        if (!dial_feed(&incoming, Serial1.read(), now, DIAL_STATUS)) continue;
        const uint8_t *p = incoming.data;
        if (p[2] == replied) continue; // duplicates cannot keep the link alive
        // Only show an applied state confirmed by a complete round trip.
        if (replied == DIAL_NO_ACK || p[2] != ((replied + 1) & DIAL_MASK) ||
            p[3] != replied || p[6] != requested) {
            lose_link();
        } else {
            if (!online || layer != p[4] || caps != p[5] || applied != p[6]) dirty = true;
            layer = p[4]; caps = p[5]; applied = p[6];
            online = true;
        }
        received = now;
        replied = p[2];
        requested = dial_mode(ui.scroll, ui.gain);
        uint8_t frame[DIAL_SIZE];
        dial_frame(frame, DIAL_CONTROL, replied, DIAL_NO_ACK, 0, 0, requested);
        Serial1.write(frame, sizeof frame);
    }
    if (online) {
        int32_t x=0, y=0;
        bool down = screen.getTouch(&x, &y);
        if (!released) released = !down;
        else dial_gesture(&ui, down, x, y, now);
    }
    if (dirty) { paint(); dirty = false; }
    delay(8);
}
