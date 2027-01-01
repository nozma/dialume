"""Compile the production limiter and power/heartbeat hooks against simulated board I/O."""
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from rgbfw_build import qmk_source
fw=Path(__file__).resolve().parents[1]/'firmware/dialume'
with TemporaryDirectory() as name:
    d=Path(name)
    for h in 'led_tables.h progmem.h util.h gpio.h ws2812.h rgb_matrix_drivers.h transactions.h usb_device_state.h atomic_util.h wait.h'.split():
        (d/h).touch()
    q=qmk_source()/'quantum'
    for f in ('color.h','color.c','rgb_matrix/animations/solid_color_anim.h','rgb_matrix/animations/cycle_all_anim.h',
              'rgb_matrix/animations/cycle_left_right_anim.h','rgb_matrix/animations/runners/effect_runner_i.h'):
        (d/Path(f).name).write_bytes((q/f).read_bytes())
    (d/'mock.h').write_text(r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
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
#include "color.c"
#define RGB_MATRIX_EFFECT_MAX 4
static bool erased=true;
static uint8_t rgb_matrix_get_mode(void){return erased?63:1;}
static uint8_t brightness=6;
static uint8_t rgb_matrix_get_val(void){return erased?255:brightness;}
static void eeconfig_update_rgb_matrix_default(void){erased=false;}
static uint32_t tick;
static bool left,master,enabled,valid,usb,sleeping,en,pio,settled;
static unsigned grants,denials,frames;
static uint8_t out[20][3];
static void (*handler)(uint8_t,const void*,uint8_t,void*);
static uint32_t timer_read32(void){return tick;}
bool dial_hand_valid(void){return valid;}
static bool is_keyboard_master(void){return master;}
static bool is_keyboard_left(void){return left;}
static bool rgb_matrix_get_suspend_state(void){return sleeping;}
static bool rgb_matrix_is_enabled(void){return enabled;}
static void rgb_matrix_disable_noeeprom(void){enabled=false;}
static int usb_device_state_get_configure_state(void){return usb;}
static void gpio_write_pin_low(int p){assert(p==20 || p==29); if(p==29){assert(!pio);en=settled=false;}}
static void gpio_set_pin_output(int p){assert(p==20 || p==29); if(p==20)pio=false;}
static void gpio_write_pin_high(int p){assert(p==29 && !en && !pio);en=true;}
static void ws2812_init(void){assert(!en);pio=true;}
static void palSetLineMode(int p,int mode){assert(p==20 && mode==7 && en && settled);pio=true;}
static void ws2812_set_color(int i,uint8_t r,uint8_t g,uint8_t b){assert(i>=0 && i<20);out[i][0]=r;out[i][1]=g;out[i][2]=b;}

static uint32_t output_sum(void){
    uint32_t total=0;
    for(unsigned i=0;i<20;++i)for(int c=0;c<3;++c){
        if(!left && i>=18)assert(out[i][c]==0);
        total+=out[i][c];
    }
    return total;
}
static void ws2812_flush(void){assert(pio&&en&&settled&&enabled&&!sleeping&&valid);assert(output_sum()<=LIMIT);frames++;}
static void transaction_register_rpc(int id,void (*cb)(uint8_t,const void*,uint8_t,void*)){assert(!master&&id==9);handler=cb;}
static uint8_t captured[2];
static void transaction_rpc_send(int id,int size,const uint8_t *data){
    assert(master && id==9 && size==2);
    memcpy(captured,data,2);
    if(data[0]){assert(enabled && usb && ((data[1]<<8)|data[0])==LIMIT);grants++;}
    else {assert(!data[1]);denials++;}
}
""")
    (d/'test.c').write_text(r"""
#include "dial_rgb.c"
// Run the three actual Vial-QMK effects, stepping time in hue units.
typedef struct { int iter; } effect_params_t;
static struct { hsv_t hsv; } rgb_matrix_config;
static uint8_t g_rgb_timer;
#define RGB_MATRIX_CUSTOM_EFFECT_IMPLS
#define RGB_MATRIX_EFFECT(name,...)
#define RGB_MATRIX_USE_LIMITS(lo,hi) uint8_t lo=left?0:20,hi=left?20:38
#define RGB_MATRIX_TEST_LED_FLAGS() ((void)0)
#define rgb_matrix_check_finished_leds(x) false
#define scale16by8(t,s) (t)
#define rgb_matrix_set_color(i,r,g,b) set_pixel(rgb_matrix_led_index(i),r,g,b)
#include "effect_runner_i.h"
#include "solid_color_anim.h"
#include "cycle_all_anim.h"
#include "cycle_left_right_anim.h"
static void render(void){
    flush();
    if(en&&!pio){
        tick+=29;flush();assert(!pio);
        ++tick;settled=true;flush();assert(pio);
    }
}
static void permit(void){uint8_t grant[]={LIMIT&255,LIMIT>>8}; if(!master)handler(2,grant,0,NULL);dial_rgb_task();}
static void dark(void){assert(!en && !pio && !powered);}
int main(int argc,char**argv){
    assert(argc==3||argc==4||argc==6);
    _Static_assert(WS2812_DI_PIN==20 && DIAL_LED_EN==29, "Data / enable pin");
    _Static_assert(PWM_BUDGET==LIMIT, "Incorrect target budget");
    left=atoi(argv[1]);master=atoi(argv[2]);
    tick=UINT32_MAX-100;
    enabled=valid=true;
    rgb_matrix_driver.init();dark();
    set_all(255,255,255);render();dark();
    dial_rgb_start();assert(!enabled&&!erased);dark();
    enabled=true;dial_rgb_task();render();dark();
    usb=master;
#ifdef DIALUME_SPLIT_BENCH
    if ((left && master) || (!left && !master)) {
        // Left USB: even maximum RGB requests, stale grants and repeated
        // wake-ups must leave EN low on both halves.
        for(int i=0;i<4;++i){
            brightness=32;tick+=250;permit();render();dark();
            dial_rgb_pause();dial_rgb_resume();permit();render();dark();
        }
        assert(!grants && !frames);
        if(argc==4){assert(master);printf("0 0");}
        if(argc==6){
            assert(!master && !atoi(argv[5]));
            uint8_t peer[2]={atoi(argv[3]),atoi(argv[4])};
            handler(2,peer,0,NULL);dial_rgb_task();render();dark();
        }
        return 0;
    }
#endif
    if(argc==4){
        assert(master);
        permit();
        printf("%u %u",captured[0],captured[1]);
        return 0;
    }
    if(argc==6){
        assert(!master);
        permit();render();assert(powered);
        uint8_t peer[2]={atoi(argv[3]),atoi(argv[4])};
        handler(2,peer,0,NULL);dial_rgb_task();render();
        assert(en==atoi(argv[5]));
        uint8_t off[]={0,0};
        handler(2,off,0,NULL);dial_rgb_task();dark();
        return 0;
    }
    permit();flush();assert(en&&!pio);enabled=false;dial_rgb_task();dark();
    enabled=true;permit();render();assert(en&&frames==1);
    assert(output_sum()==count()*3*WHITE);
    for(int i=0;i<count();i++)for(int j=0;j<3;j++) assert(out[i][j]==WHITE);
    for(int i=-1;i<40;i++){
        int expected=(left?(i>=0&&i<20?i:-1):(i>=20&&i<38?i-20:-1));
        assert(rgb_matrix_led_index(i)==expected);
    }
    tick+=75;permit();
    if(master){
        assert(grants==3);
        usb=false;dial_rgb_task();dark();assert(denials==2);
        usb=true;
    } else {
        tick+=239;dial_rgb_task();assert(en);
        tick++;dial_rgb_task();dark();
        uint8_t invalid[]={0x6a,0x95};handler(2,invalid,0,NULL);render();dark();
        handler(1,invalid,0,NULL);render();dark();
        handler(2,NULL,0,NULL);render();dark();
    }
    permit();render();assert(en);
    dial_rgb_pause();dark();permit();render();dark();
    dial_rgb_resume();dark();if(!master){render();dark();}
    permit();render();assert(en);
    // Brightness zero with RGB still enabled must immediately revoke the
    // remote lease even when QMK never delivers the new split config.
    unsigned before=denials;
    brightness=0;dial_rgb_task();dark();render();dark();
    tick+=100;dial_rgb_task();render();dark();
    if(master)assert(denials==before+1 && !captured[0] && !captured[1]);
    brightness=15;permit();render();assert(en);
    if (!master) {
        // Simulate missed zero-brightness matrix update, with no next frame.
        uint8_t zero[]={0,0};handler(2,zero,0,NULL);dial_rgb_task();dark();
        permit();render();assert(en);
    }
    sleeping=true;dial_rgb_task();dark();sleeping=false;
    permit();render();assert(en);
    valid=false;dial_rgb_task();dark();valid=true;
    permit();set_all(0,0,0);render();dark();
    effect_params_t params={0};
    for(int fx=0;fx<3;fx++)for(int v=1;v<=32;v++)for(int phase=0;phase<256;phase++){
        rgb_matrix_config.hsv=(hsv_t){phase,255,v};
        g_rgb_timer=phase;
        if(!fx)SOLID_COLOR(&params);
        else if(fx==1)CYCLE_ALL(&params);
        else CYCLE_LEFT_RIGHT(&params);
        render();
        uint32_t requested=0;
        for(int j=0;j<count();j++) {
            hsv_t hsv=rgb_matrix_config.hsv;
            if(fx==2)hsv.h=g_led_config.point[(left?0:20)+j].x-phase;
            rgb_t rgb=hsv_to_rgb_nocie(hsv);
            assert(pixels[j][0]==rgb.r && pixels[j][1]==rgb.g && pixels[j][2]==rgb.b);
            requested+=rgb.r+rgb.g+rgb.b;
            if(!fx && phase==85 && v==15) assert(out[j][0]==0&&out[j][1]==15&&out[j][2]==0);
        }
        assert(output_sum()==(requested>LIMIT?LIMIT:requested));
        if(LIMIT==360 && ((fx==1&&v==9) || (fx==2&&v==11)))
            printf("fx %d %d %d %u\n",fx,left,phase,output_sum());
        if((fx==1&&v<=9)||(fx==2&&v<=11))assert(requested<=LIMIT);
    }
    for(unsigned i=0;i<15000;i++){
        uint32_t sum=0;
        for(int j=0;j<count();j++){
            uint8_t r=rand()%256,g=rand()%256,b=rand()%256;
            set_pixel(j,r,g,b);sum+=r+g+b;
        }
        render();assert(output_sum()==(sum>LIMIT?LIMIT:sum));
    }
    for(int k=0;k<256;++k){
        set_all(k,k,k);render();
        if(!k){dark();continue;}
        assert(output_sum()==3*count()*(k>WHITE?WHITE:k));
        set_all(k,0,0);render();
        assert(output_sum()==(count()*k>LIMIT?LIMIT:count()*k));
    }
    enabled=false;dial_rgb_task();dark();
    return 0;
}
""")
    modes={'normal':1000,'LINK_PROBE':1000,'RIGHT_BENCH':360,'SPLIT_BENCH':360}
    stats={}
    for mode,budget in modes.items():
        opts=[] if mode=='normal' else ['-DDIALUME_'+mode]
        subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Werror','-I.',f'-I{fw}','-DQMK_KEYBOARD_H="mock.h"',*opts,
                        f'-DLIMIT={budget}',f'-DWHITE={budget//60}','test.c','-o',mode],cwd=d,check=True)
        for l in ['0','1']:
            for m in ['0','1']:
                data=subprocess.check_output(['./'+mode,l,m],cwd=d,text=True)
                if mode=='SPLIT_BENCH' and l!=m:
                    for row in data.splitlines():
                        if row.startswith('fx '):
                            _,fx,side,phase,val=row.split()
                            stats[fx,side,int(phase)]=int(val)
    for fx in ('1','2'):
        vals=[stats[fx,'1',i]+stats[fx,'0',i] for i in range(256)]
        print('effect',fx,'phase PWM sum min/mean/max',min(vals),sum(vals)/256,max(vals),
              'LED typ mA',*[round(11.4+2.9*x/255,3) for x in (min(vals),sum(vals)/256,max(vals))])
    print('PASS: 16 roles/builds, startup/sleep, USB, split timeout at timer wrap, legacy/invalid permissions, DIN before EN, 2 inhibited roles, 344064 QMK HSV/animation frames, 210000 RGB frames + all white/red values')
    for left in (0,1):
        for source,limit in modes.items():
            grant=subprocess.check_output(['./'+source,str(left),'1','capture'],cwd=d,text=True).split()
            for target,expected in modes.items():
                subprocess.run(['./'+target,str(1-left),'0',*grant,str(int(limit==expected and not (left and "SPLIT_BENCH" in (source,target))))],cwd=d,check=True)
    print('PASS: 32 directional firmware pairs, mismatch revokes prior authorisation, left USB display override enforced, off always revokes')
