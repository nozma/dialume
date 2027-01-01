"""Compile the split RPC on two simulated MCUs, including the real right display task."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

fw = Path(__file__).resolve().parents[1]/'firmware/dialume'
with TemporaryDirectory() as directory:
    here = Path(directory)
    for name in ('transactions', 'usb_device_state', 'atomic_util', 'uart'):
        (here/(name+'.h')).touch()
    (here/'mock.h').write_text(r'''
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#define DIAL_USB_STATUS 16
#define ATOMIC_BLOCK_RESTORESTATE for (int once=1;once;once=0)
#define USB_DEVICE_STATE_CONFIGURED 2
extern bool valid[2], ready[2];
extern uint8_t usb[2];
extern uint32_t now;
void transaction_register_rpc(int,void (*)(uint8_t,const void*,uint8_t,void*));
bool transaction_rpc_exec(int,uint8_t,const void*,uint8_t,void*);
#define is_keyboard_left() (SIDE==0)
#define is_keyboard_master() (SIDE==0)
#define timer_read32() now_clock()
static inline uint32_t now_clock(void){return now;}
#define usb_device_state_get_configure_state() usb[SIDE]
#define MATRIX_ROWS 8
typedef uint8_t matrix_row_t;
#define GP2 2
#define GP3 3
#define gpio_set_pin_output(p) assert(!pins[p])
#define gpio_write_pin_low(p) (pins[p]=false)
#define gpio_write_pin_high(p) (pins[p]=true)
#define uart_init(b) assert((b)==115200)
#define uart_available() false
#define uart_read() 0
#define uart_transmit(p,n) ((void)0)
#define get_highest_layer(x) 1
typedef struct {bool caps_lock;} led_t;
#define host_keyboard_led_state() ((led_t){true})
''')
    (here/'left.c').write_text(r'''
#define SIDE 0
#define QMK_KEYBOARD_H "mock.h"
#define dial_display_ready left_display_ready
#define dial_display_requested left_display_requested
#define dial_probe_init left_init
#define dial_probe_task left_rpc_task
#define dial_probe_suspend left_rpc_suspend
#define dial_probe_resume left_rpc_resume
#define dial_probe_permit left_permit
#define dial_probe_remote left_remote
#define dial_probe_ack left_ack
#define dial_hand_valid left_valid
#define dial_sensor_ready left_ready
#include "link_probe.c"
#define keyboard_post_init_user left_post_init
#define housekeeping_task_user left_task
#define suspend_power_down_user left_suspend
#define suspend_wakeup_init_user left_resume
#define shutdown_user left_shutdown
#define matrix_mask left_mask
#define dial_motion left_motion
static bool pins[4];
#include "hand.c"
#if !defined(DIALUME_LINK_PROBE) && !defined(DIALUME_SPLIT_BENCH)
volatile bool left_ack;
#endif
bool dial_hand_valid(void){return valid[0];}
bool dial_sensor_ready(void){return ready[0];}
''')
    (here/'right.c').write_text(r'''
#define SIDE 1
#define QMK_KEYBOARD_H "mock.h"
#include "link_probe.c"
static bool pins[4];
#include "hand.c"
bool dial_hand_valid(void){return valid[1];}
bool dial_sensor_ready(void){return ready[1];}
void dial_boot_cancel(void){}
void left_post_init(void),left_task(void),left_suspend(void),left_resume(void);
extern volatile bool left_ack;
bool valid[2]={true,true},ready[2]={true,true},drop,bad;
uint32_t now, sent;
uint8_t usb[2]={2,0},wire[4],ack[2];
static void (*target)(uint8_t,const void*,uint8_t,void*);
void transaction_register_rpc(int id,void (*fn)(uint8_t,const void*,uint8_t,void*)){
    assert(id==DIAL_USB_STATUS && !target); target=fn;
}
bool transaction_rpc_exec(int id,uint8_t n,const void *p,uint8_t k,void *a){
    assert(id==DIAL_USB_STATUS && n==4 && k==2);
    sent++; memcpy(wire,p,4);
    if(drop) return false;
    target(4,wire,2,ack);
    if(bad) ack[1]++;
    memcpy(a,ack,2);
    return true;
}
static void check(bool allow){
    housekeeping_task_user();
#if defined(DIALUME_LINK_PROBE) || defined(DIALUME_SPLIT_BENCH)
    assert(dial_probe_permit()==allow);
#else
    assert(!allow);
#endif
#ifndef DIALUME_SPLIT_BENCH
    allow=false;
#endif
    assert(pins[2]==allow && pins[3]==allow);
}
static void tick(bool allow){ now+=100; left_task(); check(allow); }
int main(void){
    left_post_init(); assert(!target);
    valid[1]=false; dial_probe_init(); assert(target);
    ack[0]=0x34; ack[1]=1;
    target(4,wire,2,ack); assert(!ack[0] && !ack[1]); target=0;
    valid[1]=true; keyboard_post_init_user(); assert(target);
    check(false);
    ack[0]=0x34; ack[1]=1;
    target(4,0,2,ack); assert(!ack[0] && !ack[1]);
    target(4,wire,2,0);
    if (!MATCH_ACTIVE) {
        for(int i=0;i<8;i++){
            ack[0]=0x34; ack[1]=i+1;
            tick(false);
            assert(!left_ack && sent==(LEFT_ACTIVE ? i+1 : 0));
            if (LEFT_ACTIVE) assert(!ack[0] && !ack[1]);
        }
        return 0;
    }
    tick(false); assert(left_ack);
    for(int i=0;i<260;i++){tick(true); assert(left_ack);}
    bad=true; tick(true); assert(!left_ack); tick(false); bad=false;
    tick(false); tick(true);
    usb[0]=1; left_task(); check(false); assert(!left_ack);
    usb[0]=2; tick(false); tick(true);
    drop=true; tick(true); assert(!left_ack);
    drop=false; tick(false); assert(!left_ack);
    tick(false); tick(true);
    now+=349; target(4,wire,2,ack); assert(!ack[0]); check(true);
    now++; check(false);
    now=UINT32_MAX-120; tick(false); tick(true);
    drop=true; tick(true); assert(!left_ack);
    now+=250; check(false);
    drop=false; tick(false); tick(true);
    wire[3]^=1; target(4,wire,2,ack); assert(!ack[0]); check(false);
    wire[3]^=1; target(4,wire,2,ack); check(false);
    target(3,wire,2,ack); assert(!ack[0]); check(false);
    tick(false); tick(true);
    wire[0]^=2; wire[3]^=2; target(4,wire,2,ack); assert(!ack[0]); check(false);
    tick(false); tick(true);
    left_suspend(); check(false);
    left_resume(); tick(false); tick(true);
    drop=true; left_suspend(); check(true); now+=350; check(false);
    drop=false; left_resume(); tick(false); tick(true);
    suspend_power_down_user(); check(false); tick(false);
    suspend_wakeup_init_user(); check(false); tick(false); tick(true);
    valid[0]=false; tick(false); valid[0]=true; tick(false); tick(true);
    ready[1]=false; check(false); tick(false);
    ready[1]=true; tick(false); tick(true);
    assert(shutdown_user(true)); check(false);
}
''')
    active = ('DIALUME_LINK_PROBE', 'DIALUME_SPLIT_BENCH')
    modes = (None, 'DIALUME_RIGHT_BENCH', *active)
    cc = ['cc','-std=c11','-I',here,'-I',fw]
    for left in modes:
        subprocess.run([*cc,*(['-D'+left] if left else []),'-c',here/'left.c',
                        '-o',here/'left.o'],check=True)
        for right in modes:
            flags = ['-D'+right] if right else []
            flags += ['-DLEFT_ACTIVE='+str(int(left in active)),
                      '-DMATCH_ACTIVE='+str(int(left == right and left in active))]
            subprocess.run([*cc,*flags,here/'left.o',here/'right.c','-o',here/'test'],check=True)
            subprocess.run([here/'test'],check=True)
    print('All 16 left-master/right-slave mode pairs, ACK loss, stale/invalid frames, expiry, wrap, suspend and shutdown OK')
