"""Run the production power controller on paired simulated halves and actual QMK effects."""
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from rgbfw_build import qmk_source, MODES
fw=Path(__file__).resolve().parents[1]/'firmware/dialume'
with TemporaryDirectory() as name:
    d=Path(name)
    for h in 'led_tables.h progmem.h util.h gpio.h ws2812.h rgb_matrix_drivers.h transactions.h usb_device_state.h atomic_util.h wait.h'.split():
        (d/h).touch()
    q=qmk_source()/'quantum'
    effects=('solid_color_anim','cycle_all_anim','cycle_left_right_anim','solid_reactive_simple_anim','solid_reactive_wide',
             'runners/effect_runner_i','runners/effect_runner_reactive','runners/effect_runner_reactive_splash')
    for f in ('color.h','color.c',*('rgb_matrix/animations/'+n+'.h' for n in effects)):
        (d/Path(f).name).write_bytes((q/f).read_bytes())
    (d/'shared.h').write_text(r"""
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
typedef struct {
    bool master, left, enabled, valid, usb, sleeping, en, pio, panel_request, panel_reply;
    uint8_t brightness;
    uint32_t start, black, frames, sum, cut;
    bool was_on;
    uint8_t out[20][3];
    void (*handler)(uint8_t,const void*,uint8_t,void*);
} half_t;
extern half_t a[2];
extern uint32_t tick;
extern bool drop;
""")
    (d/'mock.h').write_text(r"""
#include "shared.h"
#define ctx a[SIDE]
#define GP20 20
#define GP29 29
#define USB_DEVICE_STATE_CONFIGURED 1
#define LED_FLAG_KEYLIGHT 4
#define NO_LED 255
#define DIAL_LED_STATUS 9
#define PAL_RP_PAD_SLEWFAST 1
#define PAL_RP_GPIO_OE 2
#define PAL_MODE_ALTERNATE_PIO1 4
#define ATOMIC_BLOCK_RESTORESTATE for (int _t=0; _t<1; ++_t)
#include "config.h"
typedef struct { uint8_t x,y; } point_t;
typedef struct { uint8_t matrix[8][6]; point_t point[38]; uint8_t flags[38]; } led_config_t;
typedef struct {void (*init)(void); void(*set_color)(int,uint8_t,uint8_t,uint8_t); void(*set_color_all)(uint8_t,uint8_t,uint8_t); void(*flush)(void);} rgb_matrix_driver_t;
#define PACKED __attribute__((packed))
#include "color.h"
#define RGB_MATRIX_EFFECT_MAX 6
static bool erased=true;
static uint8_t rgb_matrix_get_mode(void){return erased?63:1;}
static uint8_t rgb_matrix_get_val(void){return erased?255:ctx.brightness;}
static void eeconfig_update_rgb_matrix_default(void){erased=false;}
static uint32_t timer_read32(void){return tick;}
static void wait_ms(unsigned ms){assert(ms==2&&!ctx.sum);}
bool dial_hand_valid(void){
#ifdef DIALUME_RIGHT_BENCH
    return ctx.valid && !ctx.left;
#else
    return ctx.valid;
#endif
}
bool dial_display_requested(void){return ctx.panel_request;}
bool dial_display_ready(void){return ctx.panel_reply;}
static bool is_keyboard_master(void){return ctx.master;}
static bool is_keyboard_left(void){return ctx.left;}
static bool rgb_matrix_get_suspend_state(void){return ctx.sleeping;}
static bool rgb_matrix_is_enabled(void){return ctx.enabled;}
static void rgb_matrix_disable_noeeprom(void){ctx.enabled=false;}
static int usb_device_state_get_configure_state(void){return ctx.usb;}
static void gpio_write_pin_low(int p){
    assert(p==20 || p==29);
    if(p==29){assert(!ctx.pio);if(ctx.en){ctx.was_on=true;ctx.cut=tick;}ctx.en=false;ctx.sum=ctx.black=0;}
}
static void gpio_set_pin_output(int p){assert(p==20 || p==29); if(p==20)ctx.pio=false;}
static void gpio_write_pin_high(int p){
    assert(p==29 && !ctx.en && !ctx.pio && a[0].usb);
    if(ctx.was_on)assert(tick-ctx.cut>=1500);
    if(a[1-SIDE].en)assert(tick-a[1-SIDE].start>=180);
    ctx.en=true;ctx.start=tick;
}
static void ws2812_init(void){assert(!ctx.en);ctx.pio=true;}
static void palSetLineMode(int p,int mode){assert(p==20 && mode==7 && ctx.en && tick-ctx.start>=180);ctx.pio=true;}
static void ws2812_set_color(int i,uint8_t r,uint8_t g,uint8_t b){
    assert(i>=0 && i<20 && r<=103 && g<=54 && b<=75);
    ctx.out[i][0]=r;ctx.out[i][1]=g;ctx.out[i][2]=b;
}
static void ws2812_flush(void){
    assert(ctx.pio&&ctx.en&&tick-ctx.start>=180);
    ctx.sum=0;
    for(unsigned i=0;i<20;++i)for(int j=0;j<3;++j){
        if(!ctx.left && i>=18)assert(ctx.out[i][j]==0);
        ctx.sum+=ctx.out[i][j];
    }
    assert(ctx.sum<=(ctx.left?600:540));
    if(ctx.sum)assert(ctx.black>=2 && ctx.enabled && !ctx.sleeping && ctx.valid);
    else ctx.black++;
    ctx.frames++;
}
static void transaction_register_rpc(int id,void (*cb)(uint8_t,const void*,uint8_t,void*)){
    assert(!ctx.master&&id==9);ctx.handler=cb;
}
static bool transaction_rpc_exec(int id,int n,const uint8_t *data,int size,uint8_t *answer){
    assert(ctx.master && id==9 && n==2 && size==1);
    if(drop)return false;
    a[1].handler(n,data,size,answer);
    return true;
}
""")
    (d/'unit.c').write_text(r"""
#include "dial_rgb.c"
#define RGB_MATRIX_KEYREACTIVE_ENABLED
typedef struct { int iter; } effect_params_t;
static struct { hsv_t hsv; uint8_t speed; } rgb_matrix_config;
static struct { uint8_t count,index[8],x[8],y[8]; uint16_t tick[8]; } g_last_hit_tracker;
static uint8_t g_rgb_timer;
#define RGB_MATRIX_CUSTOM_EFFECT_IMPLS
#define RGB_MATRIX_EFFECT(name,...)
#define RGB_MATRIX_USE_LIMITS(lo,hi) uint8_t lo=ctx.left?0:20,hi=ctx.left?20:38
#define RGB_MATRIX_TEST_LED_FLAGS() ((void)0)
#define rgb_matrix_check_finished_leds(x) false
#define rgb_matrix_set_color(i,r,g,b) set_pixel(rgb_matrix_led_index(i),r,g,b)
static unsigned qadd8(unsigned x,unsigned y){return x+y>255?255:x+y;}
static unsigned qsub8(unsigned x,unsigned y){return x>y?x-y:0;}
static unsigned scale16by8(unsigned x,unsigned y){return (x*y)>>8;}
static unsigned scale8(unsigned x,unsigned y){return (x*y)>>8;}
static unsigned sqrt16(unsigned x){unsigned n=0;while((n+1)*(n+1)<=x)n++;return n;}
#include "effect_runner_i.h"
#include "effect_runner_reactive.h"
#include "effect_runner_reactive_splash.h"
#include "solid_color_anim.h"
#include "cycle_all_anim.h"
#include "cycle_left_right_anim.h"
#include "solid_reactive_simple_anim.h"
#include "solid_reactive_wide.h"
void init(void){
    _Static_assert(PWM_PER_KEY==30 && RGB_MATRIX_MAXIMUM_BRIGHTNESS==103, "limits");
    ctx.valid=ctx.enabled=true;
    ctx.brightness=103;
    driver_init();set_all(255,255,255);flush();assert(!ctx.en);
    dial_rgb_start();assert(!ctx.enabled&&!erased);
    for(int i=-1;i<40;i++) {
        int expected=(ctx.left?(i>=0&&i<20?i:-1):(i>=20&&i<38?i-20:-1));
        assert(rgb_matrix_led_index(i)==expected);
    }
}
void step(void){dial_rgb_task();flush();}
void effects_test(void){
    assert(visible);
    effect_params_t params={0};
    for(int fx=0;fx<3;fx++)for(int v=1;v<=103;v++)for(int phase=0;phase<256;phase++){
        rgb_matrix_config.hsv=(hsv_t){phase,255,v};
        rgb_matrix_config.speed=128;g_rgb_timer=phase;
        if(!fx)SOLID_COLOR(&params);
        else if(fx==1)CYCLE_ALL(&params);
        else CYCLE_LEFT_RIGHT(&params);
        flush();
        for(int j=0;j<count();j++) {
            for(int c=0;c<3;c++)assert((!ctx.out[j][c])==(!pixels[j][c]));
            if(!fx && phase==85 && v==15)assert(ctx.out[j][0]==0&&ctx.out[j][1]==15&&ctx.out[j][2]==0);
        }
    }
    rgb_matrix_config.hsv=(hsv_t){0,255,103};
    unsigned idx=ctx.left?0:20;
    g_last_hit_tracker.count=1;
    g_last_hit_tracker.index[0]=idx;
    g_last_hit_tracker.x[0]=g_led_config.point[idx].x;
    g_last_hit_tracker.y[0]=g_led_config.point[idx].y;
    SOLID_REACTIVE_SIMPLE(&params);flush();
    assert(ctx.sum==ctx.out[0][0] && ctx.sum>=101);
    SOLID_REACTIVE_WIDE(&params);flush();
    assert(ctx.sum>ctx.out[0][0] && ctx.out[0][0]>=101);
    g_last_hit_tracker.count=0;
    SOLID_REACTIVE_WIDE(&params);flush();assert(ctx.sum==0&&ctx.en);
    for(unsigned i=0;i<15000;i++){
        for(int j=0;j<count();j++)set_pixel(j,rand()%256,rand()%256,rand()%256);
        flush();
        for(int j=0;j<count();j++)for(int c=0;c<3;c++)
            assert((!ctx.out[j][c])==(!pixels[j][c]) && ctx.out[j][c]<=pixels[j][c]);
    }
    for(int k=0;k<256;++k){
        set_all(k,k,k);flush();assert(ctx.sum==3*count()*(k>10?10:k));
        set_all(k,0,0);flush();assert(ctx.sum==count()*(k>30?30:k));
    }
    set_all(1,1,1);
    for(int j=0;j<4;j++)set_pixel(j,255,0,0);
    flush();assert(ctx.sum==4*103+(count()-4)*3);
    set_all(255,255,255);flush();
}
""")
    (d/'test.c').write_text(r"""
#include "shared.h"
half_t a[2];
uint32_t tick=UINT32_MAX-125;
bool drop;
void init0(void),init1(void),step0(void),step1(void),effects_test0(void),effects_test1(void);
void dial_rgb_pause0(void),dial_rgb_pause1(void),dial_rgb_resume0(void),dial_rgb_resume1(void);
bool dial_rgb_stable0(void),dial_rgb_stable1(void);
static void run(unsigned ms){for(unsigned i=0;i<ms;i++){++tick;step0();step1();}}
static void dark(void){assert(!a[0].sum&&!a[1].sum);}
static void off(void){dark();assert(!a[0].en&&!a[1].en);}
int main(int argc,char **argv){
    assert(argc==4);
    unsigned left=atoi(argv[1]),master=atoi(argv[2]),slave=atoi(argv[3]);
    bool single=master==2,bench=master==3||single;
    a[0].master=true;a[0].left=left;a[1].left=!left;
    half_t *right=&a[left], *other=&a[!left];
    init0();init1();off();
    a[0].enabled=a[1].enabled=true;
    run(240);off();
    a[0].usb=true;
    if(master!=slave||(single&&left)){
        run(650);dark();assert(!a[1].en);return 0;
    }
    if(bench){
        right->panel_request=true;
        run(179);dark();assert(!other->en && right->en && !right->pio);
        run(21);dark();assert((left?dial_rgb_stable1():dial_rgb_stable0()));
        run(200);dark();assert(!other->en);
        right->panel_reply=true;
    }
    run(700);
    assert(a[0].sum==(left?600:540));
    effects_test0();
    if(!single){
        assert(a[1].sum==(left?540:600));effects_test1();
        drop=true; run(250);dark();assert(!a[1].en);
        drop=false;run(2500);assert(a[0].sum&&a[1].sum);
        uint8_t bad[]={0xe8,3},ack=255;
        a[1].handler(2,bad,1,&ack);assert(!ack);
        a[1].handler(1,bad,1,&ack);assert(!ack);
        a[1].handler(2,NULL,1,&ack);assert(!ack);step1();assert(!a[1].en);
        run(2500);assert(a[0].sum&&a[1].sum);
    }
    if(bench){
        right->panel_reply=false;
        run(100);dark();assert(right->en);
        right->panel_reply=true;run(2500);
        assert(a[0].sum);
    }
    // Lose the zero-brightness update to the remote half.
    a[0].brightness=0;run(100);dark();
    assert(right->en==bench&&!other->en);
    a[0].brightness=103;run(1000);if(!single)dark();run(1400);assert(a[0].sum);
    a[0].enabled=a[1].enabled=false;run(100);dark();assert(right->en==bench);
    a[0].enabled=a[1].enabled=true;run(2500);
    assert(a[0].sum);
    dial_rgb_pause0();dial_rgb_pause1();run(500);off();
    dial_rgb_resume0();dial_rgb_resume1();run(179);dark();
    run(2300);assert(a[0].sum);
    a[0].sleeping=true;run(250);off();
    a[0].sleeping=false;run(2500);assert(a[0].sum);
    a[0].valid=false;run(260);off();
    a[0].valid=true;run(2500);assert(a[0].sum);
    a[0].usb=false;run(250);off();
}
""")
    names=('init step effects_test g_led_config rgb_matrix_driver rgb_matrix_led_index rgb_matrix_hsv_to_rgb '
           'dial_display_requested dial_display_ready dial_hand_valid dial_rgb_start dial_rgb_task dial_rgb_stable '
           'dial_rgb_pause dial_rgb_resume SOLID_COLOR CYCLE_ALL CYCLE_LEFT_RIGHT SOLID_REACTIVE_SIMPLE '
           'SOLID_REACTIVE_WIDE effect_runner_i effect_runner_reactive effect_runner_reactive_splash').split()
    def run(*args):
        subprocess.run(args,cwd=d,check=True)
    cc=['cc','-std=gnu11','-O2','-Wall','-Werror','-I.',f'-I{fw}']
    run(*cc,'-DPACKED=__attribute__((packed))','-c','color.c')
    run(*cc,'-c','test.c')
    for mode in MODES:
        opts=[] if mode=='normal' else ['-DDIALUME_'+mode]
        for i in range(2):
            run(*cc,'-DQMK_KEYBOARD_H="mock.h"',*opts,f'-DSIDE={i}',*[f'-D{x}={x}{i}' for x in names],
                '-c','unit.c','-o',f'{mode}{i}.o')
    for i,m in enumerate(MODES):
        for j,s in enumerate(MODES):
            run('cc','test.o','color.o',m+'0.o',s+'1.o','-o','test')
            for left in range(2):
                run('./test',str(left),str(i),str(j))
    print('PASS: 32 directional pairs, staged power, black reset, shared display rail, wrong versions, timeout, suspend, reconnect, five QMK effects and EA channel/frame ceilings')
