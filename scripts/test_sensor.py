"""Exercise the compiled PMW3610 init, readback and report paths with synthetic SDIO bits."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    d=Path(folder)
    for h in ['pointing_device','wait','gpio','keyboard']:
        (d/(h+'.h')).write_text('')
    (d/'test.c').write_text(r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
typedef struct { int8_t x,y; uint8_t buttons; } report_mouse_t;
static uint32_t bits;
static const uint8_t *rx;
static unsigned cursor, count;
static bool bit(void) {
    if (rx) {
        assert(cursor < count * 8);
        unsigned pos = cursor++;
        return !!(rx[pos / 8] & (0x80 >> (pos % 8)));
    }
    bool top=bits>>31;
    bits<<=1;
    return top;
}
typedef int pin_t;
enum {GP2=2, GP3, GP6=6, GP7, GP10=10, GP11, GP21=21};
static bool left, levels[32], driving[32];
static bool is_keyboard_left(void) { return left; }
static int dir(void) { return left?2:6; }
static int oe(void) { return left?3:7; }
static void check_bus(void) {
    if (driving[11]) assert(levels[dir()] && !levels[oe()]);
}
static bool sample(void) {
    assert(!driving[11] && !levels[dir()] && !levels[oe()]);
    return bit();
}
#define gpio_read_pin(p) sample()
#define gpio_write_pin(p,b) do { levels[p]=(b); check_bus(); } while(0)
#define gpio_write_pin_low(p) gpio_write_pin(p,0)
#define gpio_write_pin_high(p) gpio_write_pin(p,1)
#define gpio_set_pin_input(p) do { driving[p]=false; check_bus(); } while(0)
#define gpio_set_pin_output(p) do { driving[p]=true; check_bus(); } while(0)
#define wait_us(t) ((void)0)
#define wait_ms(t) ((void)0)
#include "pmw3610.c"
static void init_case(const uint8_t *data, unsigned bytes, bool success) {
    rx=data; count=bytes; cursor=0;
    pointing_device_driver_init();
    assert(cursor==bytes*8);
    assert(ready==success);
    assert(driving[dir()] && driving[oe()] && !levels[dir()]);
    assert(levels[oe()]!=success);
    assert(pointing_device_driver_get_cpi()==(success?800:0));
    rx=0;
}
#define INIT(ok, ...) do { const uint8_t data[]={__VA_ARGS__}; init_case(data,sizeof(data),ok); } while(0)
int main(void) {
    report_mouse_t r={11,22,3};
    r=pointing_device_driver_get_report(r);
    assert(!r.x && !r.y && r.buttons==3);
    // ID before/after reset, observation, ID, four motion registers,
    // original resolution, requested readback, final page-zero ID.
    for (int hand=0;hand<2;hand++) {
        left=hand;
        INIT(false, 0xff);
        INIT(false, 0x3e,0);
        INIT(false, 0x3e,0x3e,0x07);
        INIT(false, 0x3e,0x3e,0xff,0xff);
#define START 0x3e,0x3e,0x0f,0x3e,0,0,0,0
        INIT(false, START,0xff);
        INIT(false, START,6,0x1f);
        INIT(false, START,6,4,0xff);
        INIT(false, START,0x46,4);
        INIT(true, START,0x46,0x44,0x3e);
        INIT(true, START,6,4,0x3e);
    }
    for(int x=-2048;x<2048;x++) {
        int y=-1-x;
        bits=0x80000000u | ((x&255)<<16) | ((y&255)<<8) | ((x&3840)>>4) | ((y&3840)>>8);
        r=pointing_device_driver_get_report(r);
        assert(r.x==(x>127?127:x< -127?-127:x));
        assert(r.y==(y>127?127:y< -127?-127:y));
    }
    bits=0xffffffff;
    r=pointing_device_driver_get_report(r);
    assert(!r.x && !r.y && r.buttons==3);
    bits=0x007f820f;
    r=pointing_device_driver_get_report(r);
    assert(!r.x && !r.y && r.buttons==3);
}
''')
    subprocess.run(['cc','-std=c11','-I',d,'-I',root/'firmware/dialume',d/'test.c','-o',d/'test'],check=True)
    subprocess.run([d/'test'],check=True)
    print('PMW3610 startup, failed readback and synthetic burst cases passed')

    # Compile the actual OLED transport overrides against a fake I2C bus.
    (d/'board.h').write_text(r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#define OLED_ENABLE
#define OLED_DISPLAY_ADDRESS 0x3C
#define OLED_I2C_TIMEOUT 100
#define MATRIX_ROWS 8
typedef uint8_t matrix_row_t;
static bool left;
static bool is_keyboard_left(void) {return left;}
''')
    (d/'i2c_master.h').write_text(r'''
#define I2C_STATUS_SUCCESS 0
static int calls;
static void i2c_init(void) {assert(!left); calls++;}
static int i2c_transmit(int a, const uint8_t *d, int n, int t) {
    assert(!left && a==0x78 && n==1 && t==100 && *d==1);
    calls++;return 0;
}
static int i2c_write_register(int a, int r, const uint8_t *d, int n, int t) {
    assert(r==0x40);return i2c_transmit(a,d,n,t);
}
''')
    (d/'oled.c').write_text(r'''
#define QMK_KEYBOARD_H "board.h"
#include "hand.c"
int main(void) {
    const uint8_t b=1;
    left=true;
    oled_driver_init();
    assert(!oled_send_cmd(&b,1) && !oled_send_data(&b,1) && !calls);
    left=false;
    oled_driver_init();
    assert(oled_send_cmd(&b,1) && oled_send_data(&b,1) && calls==3);
}
''')
    subprocess.run(['cc','-std=c11','-I',d,'-I',root/'firmware/dialume',d/'oled.c','-o',d/'oled'],check=True)
    subprocess.run([d/'oled'],check=True)
    print('OLED I2C restricted to right hand in synthetic transport test')
