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
static uint32_t received, sent;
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
    screen.drawString(ui.scroll ? "SCROLL" : "POINTER", 86, 156, 4);
    screen.setTextColor(TFT_WHITE, TFT_BLACK);
    screen.drawString("800", 86, 209, 4);
    screen.drawString("CPI   /   GAIN", 86, 246, 2);
    for (int i=0; i<5; ++i) screen.fillRect(20+27*i, 283, 23, 8, i<ui.gain ? TFT_ORANGE : TFT_DARKGREY);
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

void loop() {
    if (!ready) { delay(50); return; }
    uint32_t now = millis();
    for (int i=0; i<32 && Serial1.available(); ++i) {
        if (!dial_feed(&incoming, Serial1.read(), now, DIAL_STATUS)) continue;
        if (!online || layer != incoming.data[2] || caps != incoming.data[3]) dirty = true;
        layer = incoming.data[2]; caps = incoming.data[3];
        online = true; received = now;
    }
    if (online && now-received >= DIAL_LOST) {
        online = false;
        dial_reset(&ui);
        dirty = true;
    }
    if (online) {
        int32_t x=0, y=0;
        bool down = screen.getTouch(&x, &y);
        if (dial_gesture(&ui, down, x, y, now)) dirty = true;
        if (now-sent >= DIAL_PERIOD || dirty) {
            uint8_t frame[5];
            dial_frame(frame, DIAL_CONTROL, ui.scroll, ui.gain);
            Serial1.write(frame, sizeof frame);
            sent = now;
        }
    }
    if (dirty) { paint(); dirty = false; }
    delay(8);
}
