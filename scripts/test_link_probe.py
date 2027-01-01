"""Host test of the opt-in split observer. No GPIO or UART APIs provided."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

fw=Path(__file__).resolve().parents[1]/'firmware/dialume'
with TemporaryDirectory() as directory:
    here=Path(directory)
    for name in ('transactions','usb_device_state','atomic_util'):
        (here/(name+'.h')).write_text('')
    (here/'mock.h').write_text(r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#define DIAL_USB_STATUS 14
#define ATOMIC_BLOCK_RESTORESTATE for (int once=1;once;once=0)
#define USB_DEVICE_STATE_CONFIGURED 2
static bool left,master,valid=true,ready=true,drop,bad;
static uint32_t now;
static uint8_t usb=2,wire[4],ack[2];
static void (*target)(uint8_t,const void*,uint8_t,void*);
static void transaction_register_rpc(int id,void (*fn)(uint8_t,const void*,uint8_t,void*)){
    assert(id==14 && !target); target=fn;
}
bool dial_hand_valid(void) {return valid;}
bool dial_sensor_ready(void) {return ready;}
#define is_keyboard_master() master
#define is_keyboard_left() left
static uint32_t timer_read32(void){return now;}
#define usb_device_state_get_configure_state() usb
static bool transaction_rpc_exec(int id,uint8_t n,const void *p,uint8_t k,void *a){
    assert(id==14 && n==4 && k==2 && master && left);
    memcpy(wire,p,4);
    if(drop) return false;
    master=left=false;
    target(4,wire,2,ack);
    if(bad) ack[1]++;
    memcpy(a,ack,2);
    master=left=true;
    return true;
}
''')
    (here/'test.c').write_text(r'''
#define QMK_KEYBOARD_H "mock.h"
#include "link_probe.c"
static void tick(void){ now+=100; housekeeping_task_user(); }
int main(void){
    valid=false; dial_probe_init(); assert(!target);
    valid=true; dial_probe_init(); assert(target);
    master=left=true;
    for(int i=0;i<260;i++){tick(); assert(dial_probe_ack && dial_probe_remote);}
    bad=true; tick(); assert(!dial_probe_ack); bad=false;
    usb=1; tick(); assert(!dial_probe_ack && !dial_probe_remote);
    usb=2; tick(); assert(dial_probe_ack && dial_probe_remote);
    drop=true; tick(); assert(!dial_probe_ack);
    drop=false; tick(); assert(!dial_probe_ack && !dial_probe_remote);
    tick(); assert(dial_probe_ack && dial_probe_remote);
    master=left=false; now+=340;
    target(4,wire,2,ack); assert(!ack[0]); // Duplicate cannot extend the window.
    now+=10; housekeeping_task_user(); assert(!dial_probe_remote);
    now=UINT32_MAX-120; master=left=true; tick(); assert(dial_probe_remote);
    drop=true; tick(); assert(!dial_probe_ack);
    master=left=false; now+=250; housekeeping_task_user(); assert(!dial_probe_remote);
    drop=false; master=left=true; tick(); assert(dial_probe_ack);
    master=left=false;
    wire[3]^=1; target(4,wire,2,ack); assert(!ack[0] && !dial_probe_remote);
    wire[3]^=1; target(4,wire,2,ack); assert(dial_probe_remote);
    target(3,wire,2,ack); assert(!ack[0] && !dial_probe_remote);
    ready=false; target(4,wire,2,ack); assert(!ack[0]);
    ready=true; suspend_power_down_user(); target(4,wire,2,ack); assert(!dial_probe_remote);
    suspend_wakeup_init_user(); assert(!dial_probe_remote);
    master=left=true; valid=false; tick(); assert(!dial_probe_ack && !dial_probe_remote);
}
''')
    subprocess.run(['cc','-std=c11','-I',here,'-I',fw,here/'test.c','-o',here/'test'],check=True)
    subprocess.run([here/'test'],check=True)
    print('USB status, bad frames, duplicate, timeout, timer rollover and suspend OK')
