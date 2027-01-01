"""Exercise physical recovery positions independently of programmable Vial keycodes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess

fw = Path(__file__).resolve().parents[1]/'firmware/dialume'
board = json.loads((fw/'keyboard.json').read_text())
assert board['features']['bootmagic'] is False
matrix = [item['matrix'] for item in board['layouts']['LAYOUT']['layout']]
base = (fw/'keymaps/vial/keymap.c').read_text().split('[0] = LAYOUT(')[1].split('[1] = LAYOUT(')[0]
keys = [item.strip() for item in base.split(',')]
assert [matrix[keys.index('KC_'+k)] for k in ('Q','ESC','Y','P')] == [[0,0],[0,5],[4,1],[4,5]]
with TemporaryDirectory() as folder:
    d = Path(folder)
    (d/'usb_device_state.h').touch()
    (d/'mock.h').write_text(r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#define MATRIX_ROWS 8
#define MATRIX_COLS 6
#define USB_DEVICE_STATE_CONFIGURED 2
#define BOOTMAGIC_ENABLE
typedef uint8_t matrix_row_t;
typedef struct {struct {uint8_t row,col;} key; bool pressed; uint8_t type;} keyevent_t;
typedef struct {keyevent_t event;} keyrecord_t;
static uint8_t matrix[8], usb, reports, resets, col, row;
static bool master, valid, left;
static uint32_t clock_ms;
static keyevent_t events[16];
#define matrix_get_row(r) matrix[r]
#define IS_KEYEVENT(e) ((e).type==1)
#define reset_keyboard() (++resets)
#define is_keyboard_master() master
#define is_keyboard_left() left
bool dial_hand_valid(void){return valid;}
#define usb_device_state_get_configure_state() usb
#define timer_read32() clock_ms
static void action_exec(keyevent_t e);
''')
    (d/'test.c').write_text(r'''
#define QMK_KEYBOARD_H "mock.h"
#include "boot_chord.c"
static void action_exec(keyevent_t e){
    keyrecord_t record={.event=e};
    if (pre_process_record_user(0x4321,&record)){
        assert(reports<16);
        events[reports++]=e;
    }
}
static void tick(uint32_t t){clock_ms+=t; housekeeping_task_kb();}
static void key(uint8_t r,uint8_t c,bool down){
    if(down) matrix[r]|=(1u<<c);
    else matrix[r]&=~(1u<<c);
    action_exec((keyevent_t){{r,c},down,1});
}
static void init(void){
    state=WAIT_USB; blocked=reports=resets=0;
    master=valid=true; usb=2;
    clock_ms=UINT32_MAX-300;
    memset(matrix,0,sizeof matrix);
    row=left?0:4; col=left?0:1;
}
static void arm(void){init();tick(0);tick(40);}
static void both(void){key(row,col,true); tick(50); key(row,5,true);}
int main(void){
  for(int side=0;side<2;side++){
    left=side;
    arm(); both(); tick(1999); assert(!reports && !resets);
    tick(1); tick(500); assert(resets==1 && !reports);
    arm(); matrix[row]=(1<<col)|32; key(row,5,true); key(row,col,true);
    tick(2000); assert(resets==1 && !reports);
    arm(); both(); tick(500); key(row,col,false); key(row,5,false);
    tick(2500); assert(!resets && !reports);
    arm(); both(); key(2,2,true); key(2,2,false); tick(2000);
    key(row,5,false); key(row,col,false); assert(!resets && reports==2);
    arm(); key(row,col,true); tick(119); assert(!reports);
    tick(1); assert(reports==1 && events[0].pressed);
    key(row,5,true); tick(2000); assert(!resets && reports==2);
    arm(); key(row,5,true); tick(20); key(row,5,false);
    assert(reports==2 && events[0].pressed && !events[1].pressed);
    arm(); key(row,col,true); key(2,4,true);
    assert(reports==2 && events[0].key.row==row && events[1].key.row==2);
    arm(); tick(9960); both(); tick(2000); assert(!resets && reports==2);
    arm(); both(); usb=0; tick(100); usb=2; tick(2000); assert(!resets);
    arm(); both(); dial_boot_cancel(); tick(2000); assert(!resets);
    arm(); key(left?4:0,left?1:0,true); key(left?4:0,5,true);
    tick(2100); assert(!resets && reports==2);
    init(); key(row,col,true); assert(!bootmagic_should_reset()); tick(100);
    key(row,5,true); tick(3000); assert(!resets);
    for(int i=0;i<3;i++){
        init();
        if(i==0) valid=false;
        if(i==1) usb=0;
        if(i==2) master=false;
        tick(0); tick(40); both(); tick(3000); assert(!resets);
    }
  }
}
''')
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-I',d,'-I',fw,d/'test.c','-o',d/'test'],check=True)
    subprocess.run([d/'test'],check=True)
    print('Both local boot chords, delayed typing, cancellation, stale USB, side guards and wrap OK')

    # via.c includes version.h after the keyboard config and checks the lower
    # 24 bits of BUILD_ID. A fresh generated header must not reset this keymap.
    (d/'version.h').write_text('#pragma once\n#define BUILD_ID GENERATED_ID\n')
    (d/'format.c').write_text(r'''
#define VIAL_ENABLE
#include "keymaps/vial/config.h"
#include "version.h"
_Static_assert((BUILD_ID & 0xffffffu) == 0x444c01u, "Review Vial EEPROM format");
''')
    for i, flag in enumerate((None, 'DIALUME_LINK_PROBE', 'DIALUME_SPLIT_BENCH', 'DIALUME_RIGHT_BENCH')):
        subprocess.run(['cc', '-std=c11', '-fsyntax-only', '-I', d, '-I', fw,
                        '-DGENERATED_ID='+str(123456+i), *(['-D'+flag] if flag else []),
                        d/'format.c'],check=True)
    print('Vial EEPROM marker stable across four synthetic builds')
