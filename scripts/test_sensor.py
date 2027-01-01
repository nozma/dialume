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
typedef struct { int8_t x,y; uint8_t buttons; int8_t h,v; } report_mouse_t;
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
enum {GP0=0, GP1, GP2, GP3, GP6=6, GP7, GP21=21};
static bool left, levels[32], driving[32];
static bool is_keyboard_left(void) { return left; }
static int dir(void) { return left?2:6; }
static int oe(void) { return left?3:7; }
static void check_bus(void) {
    if (driving[GP1]) assert(levels[dir()] && !levels[oe()]);
}
static bool sample(void) {
    assert(!driving[GP1] && !levels[dir()] && !levels[oe()]);
    return bit();
}
static bool pull;
static int strap;
#define gpio_set_pin_input_high(p) do {driving[p]=false;pull=true;} while (0)
#define gpio_set_pin_input_low(p) do {driving[p]=false;pull=false;} while (0)
#define gpio_read_pin(p) ((p)==GP3 ? (strap==2?pull:strap) : sample())
#define gpio_write_pin(p,b) do { levels[p]=(b); check_bus(); } while(0)
#define gpio_write_pin_low(p) gpio_write_pin(p,0)
#define gpio_write_pin_high(p) gpio_write_pin(p,1)
#define gpio_set_pin_input(p) do { driving[p]=false; check_bus(); } while(0)
#define gpio_set_pin_output(p) do { driving[p]=true; check_bus(); } while(0)
#define wait_us(t) ((void)0)
#define wait_ms(t) ((void)0)
#include "guard.c"
#include "pmw3610.c"
dial_motion_t dial_motion = {0,3,0,0};
static void init_case(const uint8_t *data, unsigned bytes, bool success) {
    sampled=false; strap=left;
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
    // Right misread as left, left misread as right, and open strap.
    for (int role=0; role<2; ++role) {
        left=role;
        for (strap=0; strap<=2; ++strap) {
            if (strap==role) continue;
            sampled=false;
            pointing_device_driver_init();
            assert(!ready && !valid);
            for (int i=0;i<32;i++) assert(!driving[i] && !levels[i]);
        }
    }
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
    dial_set(&dial_motion, 1, 3);
    for(int hand=0; hand<2; hand++) {
        left=hand;
        driving[GP1]=false;
        INIT(true, START,6,4,0x3e);
        bits=0x80402000;
        r=(report_mouse_t){0};
        r=pointing_device_driver_get_report(r);
        if (left) assert(r.x==64 && r.y==32 && !r.h && !r.v);
        else assert(!r.x && !r.y && r.h==2 && r.v==-1);
    }
    r.buttons=3;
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

    assert (root/'firmware/dialume/dial_link.h').read_bytes() == (root/'firmware/touch/dial_link.h').read_bytes()
    (d/'uart.h').write_text('')
    (d/'usb_device_state.h').write_text('')
    (d/'board.h').write_text(r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#define MATRIX_ROWS 8
typedef uint8_t matrix_row_t;
static bool left, master, healthy, init, pull, levels[4], driven[4];
static int strap;
#include "dial_link.h"
static uint8_t usb, sent[DIAL_SIZE], message[DIAL_SIZE], pos=DIAL_SIZE;
static uint32_t now;
static bool is_keyboard_left(void) {return left;}
bool dial_sensor_ready(void) {return healthy;}
#define GP2 2
#define GP3 3
#define USB_DEVICE_STATE_CONFIGURED 2
#define is_keyboard_master() master
#define usb_device_state_get_configure_state() usb
#define gpio_set_pin_input_high(p) do {pull=true;} while (0)
#define gpio_set_pin_input_low(p) do {pull=false;} while (0)
#define gpio_set_pin_input(p) ((void)0)
#define gpio_read_pin(p) (strap==2?pull:strap)
#define wait_us(t) ((void)0)
#define gpio_write_pin_low(p) do {assert(!left); levels[p]=false;} while(0)
#define gpio_write_pin_high(p) do {assert(!left && master && healthy && usb==2 && !suspended); levels[p]=true;} while(0)
#define gpio_set_pin_output(p) do {assert(!left && !levels[p]);driven[p]=true;} while(0)
#define powered (levels[2] && levels[3])
#define uart_init(b) do {assert(!left && (b)==115200 && !powered); init=true;} while(0)
#define uart_available() (pos<DIAL_SIZE)
#define uart_read() message[pos++]
#define uart_transmit(p,n) do {assert(!left && (n)==DIAL_SIZE); memcpy(sent,p,DIAL_SIZE);} while(0)
#define get_highest_layer(x) 1
static uint32_t timer_read32(void) {return now;}
typedef struct {bool caps_lock;} led_t;
#define host_keyboard_led_state() ((led_t){true})
''')
    (d/'touch.c').write_text(r'''
#define QMK_KEYBOARD_H "board.h"
#include "hand.c"
#include "guard.c"
void dial_boot_cancel(void) {}
void dial_probe_init(void) {}
#include "dial_link.h"
#include "gesture.h"
static void send_frame(int mode, int gain, bool corrupt) {
    dial_frame(message,DIAL_CONTROL,sent[2],DIAL_NO_ACK,0,0,dial_mode(mode,gain));
    if(corrupt) message[7]^=1;
    pos=0;
    housekeeping_task_user();
}
int main(void) {
    master=true; usb=2; healthy=true;
    for (int role=0;role<2;role++) for (strap=0;strap<3;strap++) {
        if (!role && strap==0) continue;
        sampled=false; left=role;
        keyboard_post_init_user(); housekeeping_task_user();
        assert(!powered && !init && !driven[2] && !driven[3]);
    }
    left=false; strap=0; sampled=false; usb=1;
    keyboard_post_init_user(); housekeeping_task_user();
    assert(!powered && !init && driven[2] && driven[3]);
    usb=2; healthy=false; housekeeping_task_user();
    assert(!powered && !init);
    healthy=true; master=false; housekeeping_task_user();
    assert(!powered && !init);
    master=true; now=100; housekeeping_task_user();
#ifdef DIALUME_RIGHT_BENCH
    assert(powered && init);
    now=200; housekeeping_task_user();
    assert(sent[3]==DIAL_NO_ACK && sent[6]==DIAL_NEUTRAL);
    now=210; send_frame(1,4,false); // refuse non-neutral session start
    assert(!dial_motion.scroll && applied_seq==DIAL_NO_ACK);
    send_frame(0,3,false);
    uint8_t first=sent[2];
    now=300; housekeeping_task_user();
    assert(sent[3]==first && sent[6]==DIAL_NEUTRAL);
    now=310; send_frame(1,4,false);
    assert(dial_motion.scroll && dial_motion.gain==4);
    send_frame(0,1,false); // repeated response for same poll
    assert(dial_motion.scroll && dial_motion.gain==4);
    now=400; housekeeping_task_user();
    dial_rx_t r={0};
    for(int i=0;i<DIAL_SIZE;i++) assert(dial_feed(&r,sent[i],now,DIAL_STATUS)==(i==DIAL_SIZE-1));
    assert(r.data[3]==first+1 && r.data[4]==1 && r.data[5]==1 && r.data[6]==dial_mode(1,4));
    now=410; send_frame(0,0,false); send_frame(2,2,false); send_frame(0,6,false); send_frame(0,1,true);
    dial_frame(message,DIAL_CONTROL,first,DIAL_NO_ACK,0,0,DIAL_NEUTRAL);
    pos=0; housekeeping_task_user(); // stale response
    assert(powered && dial_motion.scroll && dial_motion.gain==4 && last_rx==310);
    now=500; send_frame(0,2,false); // on the deadline, too late
    assert(dial_motion.gain==4 && last_rx==310);
    now=710; housekeeping_task_user();
    now=810; housekeeping_task_user();
    assert(!dial_motion.scroll && dial_motion.gain==3 && sent[3]==DIAL_NO_ACK);
    dial_feed(&r,0xa5,0,DIAL_STATUS);
    for(int i=1;i<DIAL_SIZE;i++) assert(!dial_feed(&r,sent[i],50,DIAL_STATUS));
    now=820; send_frame(0,3,false);
    now=910; housekeeping_task_user(); send_frame(1,5,false);
    assert(dial_motion.scroll && dial_motion.gain==5);
    suspend_power_down_user(); housekeeping_task_user();
    assert(!levels[2] && !levels[3] && !dial_motion.scroll && applied_seq==DIAL_NO_ACK);
    pos=0;
    suspend_wakeup_init_user(); housekeeping_task_user();
    assert(powered && pos==DIAL_SIZE && !dial_motion.scroll);
    now=1010; housekeeping_task_user();
    assert(sent[3]==DIAL_NO_ACK && sent[6]==DIAL_NEUTRAL);
    pos=0; housekeeping_task_user();
    assert(applied_seq==DIAL_NO_ACK && !dial_motion.scroll);
    usb=1; housekeeping_task_user(); assert(!powered);
    usb=2; housekeeping_task_user(); assert(powered);
    master=false; housekeeping_task_user(); assert(!powered);
    master=true; housekeeping_task_user(); assert(powered);
    suspend_wakeup_init_user(); assert(!powered);
    housekeeping_task_user(); assert(powered && applied_seq==DIAL_NO_ACK);
    healthy=false; housekeeping_task_user(); assert(!powered);
#else
    send_frame(1,4,false);
    assert(!init && !levels[2] && !levels[3] && !dial_motion.scroll && pos==0);
#endif
    for(int gain=1;gain<=5;gain++) {
        dial_set(&dial_motion,0,gain);
        assert(dial_axis(4,&dial_motion.dx,&dial_motion)==gain+1);
        assert(dial_axis(-4,&dial_motion.dx,&dial_motion)==-gain-1);
    }
    assert(dial_axis(127,&dial_motion.dx,&dial_motion)==127);
    dial_ui_t u={0}; dial_reset(&u);
    dial_gesture(&u,true,80,150,0);
    assert(dial_gesture(&u,false,0,0,100) && u.scroll);
    dial_gesture(&u,true,80,190,200); dial_gesture(&u,true,82,120,300);
    assert(dial_gesture(&u,false,0,0,350) && u.gain==4 && u.scroll);
    dial_gesture(&u,true,80,140,400); dial_gesture(&u,true,80,200,480);
    assert(dial_gesture(&u,false,0,0,500) && u.gain==3 && u.scroll);
    dial_gesture(&u,true,80,80,600);
    assert(!dial_gesture(&u,false,0,0,700) && u.scroll);
}
''')
    for flags in ([], ['-DDIALUME_RIGHT_BENCH']):
        subprocess.run(['cc','-std=c11',*flags,'-I',d,'-I',root/'firmware/dialume',
                        '-I',root/'firmware/touch',d/'touch.c','-o',d/'touch'],check=True)
        subprocess.run([d/'touch'],check=True)
    print('UART status, control, rejection, timeout, gesture, gain and power gating tests passed')
