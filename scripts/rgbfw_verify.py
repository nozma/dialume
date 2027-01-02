"""Check row decoder mapping against the component generator and firmware, plus UF2 records."""
from pathlib import Path
import argparse
import re,json,struct
from rgbfw_build import MODES

if not __debug__:
    raise SystemExit('Run the verification with Python assertions enabled.')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--hardware-only', action='store_true', help='skip UF2 checks')
parser.add_argument('--board', action='store_true', help='also verify the KiCad pads of both halves')
args = parser.parse_args()
root=Path(__file__).resolve().parents[1]

fw=root/'firmware/dialume'
def validate(base):
    binary=base.read_bytes()
    assert binary and len(binary)%512==0
    payload=bytearray()
    for i in range(len(binary)//512):
        block=binary[i*512:i*512+512]
        assert struct.unpack_from('<8I',block)==(0x0A324655,0x9E5D5157,0x2000,0x10000000+i*256,256,i,len(binary)//512,0xe48bff56)
        assert struct.unpack_from('<I',block,508)[0]==0x0AB16F30
        payload.extend(block[32:288])
    assert not re.search(rb'/(?:Users|home|private|Volumes|tmp)/|[\w.-]+@[\w.-]+\.[a-z]+|20\d\d-\d\d-\d\d',payload)
    print('UF2 OK',base.name,len(payload),'payload bytes')
    return bytes(payload)
if not args.hardware_only:
    assert len({validate(root/'work'/('rgbfw_'+mode+'.uf2')) for mode in MODES}) == len(MODES)
from electronics import components,cfg
keys=json.loads((fw/'keyboard.json').read_text())
assert 'matrix_pins' not in keys and keys['matrix_size']==dict(rows=8,cols=6)
dec=(fw/'row_decoder.c').read_text()
cols=re.findall(r'GP\d+',re.search(r'cols\[\] = \{(.*?)\}',dec)[1])
configuration=(fw/'config.h').read_text()
assert re.search(r'^#define WS2812_DI_PIN GP20$',configuration,re.M)
assert re.search(r'^#define DIAL_LED_EN GP29$',configuration,re.M)
assert re.search(r'^#define WS2812_PIO_USE_PIO1$',configuration,re.M)
assert 'GP20' not in dec and 'GP29' not in dec
assert '#define RGB_MATRIX_SPLIT {20, 18}' in configuration
assert '#define SPLIT_TRANSACTION_IDS_USER DIAL_USB_STATUS, DIAL_LED_STATUS' in configuration
assert '#define WS2812_T0H 300' in configuration and '#define WS2812_T1H 650' in configuration
assert '#define WS2812_TRST_US 300' in configuration
assert json.loads((fw/'keymaps/vial/vial.json').read_text())['lighting']=='vialrgb'
assert cols==['GP26','GP27','GP28']
assert 'gpio_write_pin(GP4, bank & 1)' in dec and 'gpio_write_pin(GP5, (bank >> 1) & 1)' in dec and 'gpio_write_pin(GP22, (bank >> 2) & 1)' in dec
led_map=[[int(x) if x!='NO_LED' else None for x in line.strip(' {},').split(', ')] for line in (fw/'dial_led_map.h').read_text().splitlines()[4:12]]
assert sorted(i for r in led_map for i in r if i is not None)==list(range(38))
for side in ['left','right']:
    parts={p.ref:p for p in components(side)}
    pins={net:label for num,net,*_,label in parts['U1'].pins if net}
    assert [p[1] for p in parts['R33'].pins]==['LED_EN','GND']
    assert [p[1] for p in parts['C32'].pins]==['LED_CT','GND']
    assert pins['LINK']==keys['split']['serial']['pin']=='GP23'
    assert [pins[p] for p in ('RA','RB','RC','LED_DATA','LED_EN')]==['GP4','GP5','GP22','GP20','GP29']
    assert [pins['C'+str(i)] for i in range(3)]==cols
    assert [p[1] for p in parts['U12'].pins]=='RA RB RC GND GND 3V3 R7 GND R6 R5 R4 R3 R2 R1 R0 3V3'.split()
    assert ('D92' in parts)==(side=='right')
    if side=='right':assert [a[1] for a in parts['D92'].pins]==['R6','C2']
    assert [a[1] for a in parts['U13'].pins]==['LED_IN','GND','LED_EN','LED_CT','LED_QOD','LED_SW']
    assert {a[1] for a in parts['R39'].pins}=={'LED_SW','LED_QOD'}
    assert {a[1] for a in parts['R35'].pins}=={'LED_SW','BUFIN'}
    assert 'VLED' in {a[1] for a in parts['U15'].pins}
    assert [a[1] for a in parts['U14'].pins]==['3V3','GND','LED_DATA','LED_BUF','3V3','VLED']
    assert [a[1] for a in parts['R34'].pins]==['LED_BUF','LED0']
    checked=set()
    for k in keys['layouts']['LAYOUT']['layout']:
        row,c=k['matrix']
        if (row>=4)!=(side=='right'):continue
        m=led_map[row][c]
        assert (row%4,c)!=(3,2)
        x,y=[round(o+(k[key]+.5-offset)*cfg['pitch'],4) for o,key,offset in zip(cfg['origin'],'xy',[8 if row>=4 else 0,0])]
        p,=[p for p in parts.values() if p.x==x+(1.25 if p.ref.startswith('EC') else 0) and p.y==y and p.ref.startswith(('EC','SW'))]
        nets=[a[1] for a in p.pins if a[1]]
        assert 'C'+str(c%3) in nets
        key,={n for n in nets if n.startswith('K')}
        if p.ref.startswith('SW'):
            assert nets == ['C'+str(c%3),key]
        diode=parts['D'+key[1:]]
        assert [a[1] for a in diode.pins]==['R'+str(2*(row%4)+c//3),key]
        checked.add(diode.ref)
        if p.ref.startswith('SW'):
            led=parts['L'+p.ref[2:]]
            local=m-(20 if side=='right' else 0)
            assert led.value.startswith('SK6812MINI-EA-')
            assert [a[1] for a in led.pins]==['VLED',None if m in (19,37) else 'LED'+str(local+1),'GND','LED'+str(local)]
        else: assert m is None
    assert len(checked)==(22 if side=='left' else 18)
    print(side,'U12, D92, GP4/5/22, GP26/27/28, GP20/29, LED_EN, level translator, switch/diode pairs, encoder push and entire DIN/DOUT chain OK')
    if args.board:
        pcb=(root/'hardware'/side/'dialume.kicad_pcb').read_text()
        for block in pcb.split('\n(footprint ')[1:]:
            fp=block.split('\n)\n',1)[0]
            ref=re.search(r'\(property "Reference" "([^"]+)"',fp)[1]
            if ref not in parts:continue
            for n,net,*_ in parts.pop(ref).pins:
                if not n or not net:continue
                assert re.search(r'^\(pad "'+n+r'" .*\(net \d+ "'+net+r'"\)',fp,re.M),(side,ref,n,net)
        assert not parts,sorted(parts.keys())
        print('KiCad pad-net verification OK')
