"""Exercise the bench QMK task and the real display setup/loop with simulated I/O."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

fw = Path(__file__).resolve().parents[1] / 'firmware'
assert (fw / 'dialume/dial_link.h').read_bytes() == (fw / 'touch/dial_link.h').read_bytes()
with TemporaryDirectory() as folder:
    d = Path(folder)
    for name in ('uart.h', 'usb_device_state.h', 'Adafruit_TinyUSB.h', 'Seeed_GFX.h',
                 'board/boards/XIAO_LCD_Board.h', 'driver/tft/Driver_JD9853A.h',
                 'panel/Panel_TFT.h', 'touch/Touch_AXS5106L.h'):
        f = d / name
        f.parent.mkdir(exist_ok=True, parents=True)
        f.touch()
    (d/'mock.h').write_text(r'''
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
#include "dial_link.h"
#define MATRIX_ROWS 8
typedef uint8_t matrix_row_t;
#define is_keyboard_left() false
#define is_keyboard_master() true
bool dial_hand_valid(void) { return true; }
bool dial_sensor_ready(void) { return true; }
#define USB_DEVICE_STATE_CONFIGURED 2
#define usb_device_state_get_configure_state() USB_DEVICE_STATE_CONFIGURED
#define gpio_write_pin_low(p) ((void)0)
#define gpio_write_pin_high(p) ((void)0)
#define gpio_set_pin_output(p) ((void)0)
#define uart_init(b) assert((b)==115200)
#define get_highest_layer(x) 1
typedef struct {bool caps_lock;} led_t;
#define host_keyboard_led_state() ((led_t){true})
uint32_t tick;
#define timer_read32() tick
uint8_t status_frame[DIAL_SIZE], reply_frame[DIAL_SIZE];
int pos=DIAL_SIZE;
#define uart_available() (pos < DIAL_SIZE)
#define uart_read() reply_frame[pos++]
#define uart_transmit(p,n) memcpy(status_frame,p,n)
''')
    (d/'host.c').write_text(r'''
#define QMK_KEYBOARD_H "mock.h"
#include "hand.c"
void dial_boot_cancel(void) {}
void dial_probe_init(void) {}
int actual(void) { return dial_mode(dial_motion.scroll, dial_motion.gain); }
''')
    (d/'display.cpp').write_text(r'''
#include <stdint.h>
#include <cstdio>
#include <cstring>
#include <cassert>
#include "dial_link.h"
extern "C" {
    extern uint32_t tick;
    extern uint8_t status_frame[], reply_frame[];
    extern int pos;
    void keyboard_post_init_user(void);
    void housekeeping_task_user(void);
    int actual(void);
}
static bool finger;
static int finger_x = 86, finger_y = 156;
static const char *label;
enum {TFT_BLACK,TFT_WHITE,TFT_CYAN,TFT_DARKGREY,TFT_ORANGE,MC_DATUM,D7,D11,D12,D18,Wire,OUTPUT,LOW};
struct {
    int offset=DIAL_SIZE, writes=0;
    void begin(int b){assert(b==115200);}
    void setPins(int rx, int tx){assert(rx==D11 && tx==D12);}
    bool available(){return offset<DIAL_SIZE;}
    uint8_t read(){return status_frame[offset++];}
    void write(uint8_t *frame, int length){
        assert(length==DIAL_SIZE);
        memcpy(reply_frame,frame,length);
        ++writes;
    }
} Serial1;
struct Touch_AXS5106L {Touch_AXS5106L(int,int,int,int,int){}};
template<int RST,int BL>struct Board_XIAO_1inch47_Touch_Display {};
struct Config_Seeed_1inch47_Touch_JD9853A {};
struct Seeed_GFX {
    template<class A,class B> bool begin(){return true;}
    bool attachTouch(Touch_AXS5106L,int){return true;}
    Seeed_GFX& panel(){return *this;}
    Seeed_GFX& driver(){return *this;}
    int bus(){return 0;}
    bool getTouch(int32_t *x,int32_t *y){*x=finger_x;*y=finger_y;return finger;}
    void fillScreen(int){}
    void setTextDatum(int){}
    void setTextColor(int,int){}
    void drawString(const char *s,int,int y,int){if (y==156 || y==188) label=s;}
    void fillRect(int,int,int,int,int){}
};
void pinMode(int,int){}
void digitalWrite(int,int){}
void analogWriteResolution(int){}
void analogWrite(int,int){}
void delay(int){}
uint32_t millis(){return tick;}
#include "touch.ino"

uint32_t base = UINT32_MAX - 350;
void poll(unsigned ms, bool status=true, bool control=true){
    tick=base+ms;
    housekeeping_task_user();
    if(status) Serial1.offset=0;
    int before=Serial1.writes;
    loop();
    if(control && Serial1.writes!=before) {
        pos=0;
        ++tick;
        housekeeping_task_user();
    }
}
void touch(unsigned ms,bool down,int y=156){
    tick=base+ms; finger=down; finger_y=y; loop();
}
int main(){
    tick=base;
    keyboard_post_init_user(); housekeeping_task_user(); setup();
    assert(!strcmp(label,"NO LINK"));
    touch(50,true);
    poll(100);
    assert(!online && actual()==3);
    poll(200);
    touch(260,false); // Already pressed at link-up, must not count as a tap.
    poll(300);
    assert(online && !strcmp(label,"POINTER") && actual()==3);
    touch(310,true); finger_x=98; touch(340,true,144); finger_x=86; touch(375,false);
    poll(400); // millis wrapped, control applied but not confirmed yet
    assert(actual()==11 && !strcmp(label,"POINTER"));
    poll(500);
    assert(!strcmp(label,"SCROLL") && applied==actual());
    touch(510,true,190); touch(550,true,125); touch(570,false);
    poll(600); poll(700);
    assert(applied==12 && actual()==12);
    for(unsigned t=800;t<=1300;t+=100) poll(t,true,false); // reply wire missing
    assert(!online && !strcmp(label,"NO LINK") && actual()==3);
    touch(1320,true);
    poll(1400); poll(1500); touch(1530,false); poll(1600);
    assert(online && applied==3 && actual()==3);
    touch(1620,true); touch(1680,false); poll(1700); poll(1800);
    assert(actual()==11 && applied==11);
    for(unsigned t=1900;t<=2400;t+=100) poll(t,false,true); // status wire missing
    assert(!online && !strcmp(label,"NO LINK") && actual()==3);
    touch(2420,true);
    poll(2500); poll(2600); touch(2650,false); poll(2700);
    assert(online && applied==3 && actual()==3);
    int before=Serial1.writes;
    for(unsigned t=2800;t<=3300;t+=100) {
        tick=base+t; Serial1.offset=0; loop(); // replay one stale status
        if(t<3200) assert(Serial1.writes==before);
        assert(!online || t<3200);
    }
    poll(3400); poll(3500);
    assert(online && applied==actual());
    for(unsigned t=3600;t<=11000;t+=100) {
        poll(t); assert(online && applied==actual()); // sequence wraps
    }
    // Check each cancelled drag separately through the real control channel.
    touch(11010,true); touch(11035,true,225); touch(11055,true); touch(11080,false);
    poll(11100); poll(11200);
    assert(online && applied==3 && actual()==3 && !strcmp(label,"POINTER"));
    touch(11210,true); finger_x=150; touch(11235,true); finger_x=86;
    touch(11255,true); touch(11280,false);
    poll(11300); poll(11400);
    assert(online && applied==3 && actual()==3 && !strcmp(label,"POINTER"));
    touch(11410,true); touch(11480,false); poll(11500); poll(11600);
    assert(online && applied==11 && actual()==11 && !strcmp(label,"SCROLL"));
}
''')
    subprocess.run(['cc','-std=c11','-DDIALUME_RIGHT_BENCH','-I',d,'-I',fw/'dialume',
                    '-c',d/'host.c','-o',d/'host.o'],check=True)
    subprocess.run(['c++','-std=c++11','-I',d,'-I',fw/'touch',d/'display.cpp',
                    d/'host.o','-o',d/'run'],check=True)
    subprocess.run([d/'run'],check=True, cwd=d)
    print("Display/QMK round trips, held touch, cancelled drags, one-way faults, recovery, duplicates and wraps OK")
