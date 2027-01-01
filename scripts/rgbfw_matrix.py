"""Build the real Vial-QMK split scanner, debounce, and wake logic on host."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from rgbfw_build import qmk_source
root=Path(__file__).resolve().parents[1]
q=qmk_source()
fw=root/'firmware/dialume'
with TemporaryDirectory() as path:
    d=Path(path)
    for header in ['gpio.h','keyboard.h','wait.h','suspend.h','timer.h','print.h','debug.h','split_common/split_util.h','split_common/transactions.h']:
        out=d/header
        out.parent.mkdir(exist_ok=True)
        out.touch()
    (d/'mock.h').write_text("""
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#define SPLIT_KEYBOARD
#define MATRIX_MASKED
#define MATRIX_COLS 6
#define MATRIX_ROWS 8
#define MATRIX_ROW_SHIFTER 1
#define waitInputPinDelay()
#define print(...)
#define print_hex8(...)
#define print_bin_reverse8(...)
typedef uint8_t matrix_row_t,pin_t;
typedef uint32_t fast_timer_t;
extern volatile bool isLeftHand;
extern unsigned tick;
#define timer_read_fast() tick
#define timer_elapsed_fast(t) (tick - (t))
void gpio_set_pin_input(pin_t);
void gpio_set_pin_input_high(pin_t);
void gpio_set_pin_input_low(pin_t);
void gpio_set_pin_output(pin_t);
void gpio_write_pin(pin_t pin,int high);
void wait_us(unsigned);
#define gpio_write_pin_low(p) gpio_write_pin(p,0)
bool gpio_read_pin(pin_t);
bool is_keyboard_left_impl(void);
bool is_keyboard_left(void);
bool is_keyboard_master(void);
bool transport_master_if_connected(matrix_row_t *,matrix_row_t *);
void transport_slave(matrix_row_t *,matrix_row_t *);
void matrix_init_custom(void);
bool matrix_scan_custom(matrix_row_t *);
bool suspend_wakeup_condition(void);
""" + ''.join(f'#define GP{n} {n}\n' for n in range(30)))
    (d/'matrix.h').write_text("""
#include "mock.h"
void matrix_scan_user(void);
void matrix_init_user(void);
void matrix_slave_scan_user(void);
void matrix_slave_scan_kb(void);
void matrix_init(void);
uint8_t matrix_scan(void);
matrix_row_t matrix_get_row(uint8_t);
bool matrix_is_on(uint8_t, uint8_t);
""")
    (d/'debounce.h').write_text("""
#include "mock.h"
void debounce_init(uint8_t);
bool debounce(matrix_row_t *,matrix_row_t *,uint8_t,bool);
""")
    (d/'main.c').write_text("""
#include "matrix.h"
#include "guard.h"
#include "pins.h"
volatile bool isLeftHand;
unsigned tick,scans;
static bool master, physical_left, valid_id, strap_broken, linked;
static uint8_t actual[4], remote[4], sent[4];
static unsigned active, selected, pull, output, cols;
const matrix_row_t matrix_mask[8]={63,63,63,59,63,63,63,59};
static const uint8_t col[3]={26,27,28};

bool is_keyboard_left(void){return isLeftHand;}
bool is_keyboard_master(void){return master;}
void gpio_set_pin_input(pin_t p){assert(p==GP3); pull=0;}
void gpio_set_pin_input_low(pin_t p){assert(p==GP3); pull=0;}
void gpio_set_pin_input_high(pin_t p){
 if(p==GP3){pull=1;return;}
 unsigned i=0;while(i<3 && col[i]!=p)i++;
 assert(i<3);cols|=1u<<i;
}
void gpio_set_pin_output(pin_t p){assert(p==4||p==5||p==22);output|=1u<<(p==22?2:p-4);}
void gpio_write_pin(pin_t p,int high){
 assert(p==4||p==5||p==22);assert(high==0||high==1);
 if(high)active|=1u<<(p==22?2:p-4);else active&=~(1u<<(p==22?2:p-4));
}
void wait_us(unsigned t){assert(t>=30); selected=active;}
bool gpio_read_pin(pin_t p){
 if(p==GP3)return strap_broken?pull:physical_left;
 assert(output==7 && cols==7 && selected==active);
 unsigned i=0;while(i<3&&col[i]!=p)i++;
 assert(i<3);
 scans++;
 return !((actual[active/2]&(1u<<(i+3*(active%2))))||((!physical_left)==valid_id && active==6 && i==2));
}
bool transport_master_if_connected(matrix_row_t *here,matrix_row_t *there){
 memcpy(sent,here,4);memcpy(there,remote,4);return linked;
}
void transport_slave(matrix_row_t *there,matrix_row_t *here){memcpy(sent,here,4);}
int main(int argc,char **argv){
 assert(argc==5);
 physical_left=atoi(argv[1]); master=atoi(argv[2]); valid_id=atoi(argv[3]); strap_broken=atoi(argv[4]);
 linked=true;
 actual[0]=4;
 isLeftHand=is_keyboard_left_impl();
 assert(isLeftHand==(physical_left==valid_id));
 matrix_init();
 assert(dial_hand_valid()==(valid_id&&!strap_broken));
 if (!valid_id||strap_broken) return 0;
 int local=isLeftHand?0:4, other=4-local;
 tick=0;assert(!matrix_scan());
 tick=1;actual[0]=0;assert(!matrix_scan());
 tick=2;actual[0]=4;assert(!matrix_scan());
 tick=6;assert(!matrix_scan());
 tick=7;assert(matrix_scan());assert(matrix_get_row(local)==4);
 tick=8;assert(!matrix_scan());assert(sent[0]==4);
 tick=9;actual[0]=0;assert(!matrix_scan());
 tick=14;assert(matrix_scan());assert(!matrix_get_row(local));
 tick=17;assert(!suspend_wakeup_condition());assert(!sent[0]);
 for(unsigned i=0;i<8;i++)assert(matrix_get_row(i)==0 && !matrix_is_on(i,2));
 tick=34;actual[0]=physical_left?33:34;assert(!suspend_wakeup_condition());
 tick=51;assert(suspend_wakeup_condition());assert(matrix_get_row(local)==actual[0]);
 tick=68;actual[0]=0;assert(suspend_wakeup_condition());
 tick=85;assert(!suspend_wakeup_condition());
 if(master){
  remote[1]=4;tick=102;assert(suspend_wakeup_condition());assert(matrix_get_row(other+1)==4);
  linked=false;tick=119;assert(!suspend_wakeup_condition());assert(!matrix_get_row(other+1));
  linked=true;tick=136;assert(suspend_wakeup_condition());assert(matrix_get_row(other+1)==4);
 }
 assert(scans==(1+24*(master?16:13)));
 matrix_row_t local_state[4]={0};
 memset(actual,0,sizeof(actual));
 for(unsigned r=0;r<4;r++){
   for(unsigned mask=0;mask<64;mask++){
     actual[r]=mask;
     assert(matrix_scan_custom(local_state)==(mask!=0 && !(r==3&&mask==4)));
     assert(local_state[r]==(mask & (r==3?59:63)));
     assert(!matrix_scan_custom(local_state));
     actual[r]=0;matrix_scan_custom(local_state);
   }
 }
 memset(actual,63,sizeof(actual));assert(matrix_scan_custom(local_state));
 for(unsigned r=0;r<4;r++)assert(local_state[r]==(r==3?59:63));
 assert(!matrix_scan_custom(local_state));
}
""")
    for source in ['quantum/matrix_common.c','quantum/debounce/sym_defer_g.c','platforms/suspend.c']:
        (d/Path(source).name).write_bytes((q/source).read_bytes())
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Werror','-Wno-bitwise-instead-of-logical','-include','mock.h','-I.',f'-I{fw}','-DQMK_KEYBOARD_H="mock.h"','main.c','matrix_common.c','sym_defer_g.c','suspend.c',str(fw/'guard.c'),str(fw/'row_decoder.c'),'-o','test'],cwd=d,check=True)
    for i in range(16):
        subprocess.run(['./test',*[str((i>>j)&1) for j in range(4)]],cwd=d,check=True)
    print("PASS: live QMK split matrix + debounce + suspend scanner, 16 role/identity combinations, held C2, chatter, wake, disconnect/reconnect")
