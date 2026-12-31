"""Verify selected nets against the two MCU pinouts and draw the J3 wiring guide."""
from pathlib import Path
import csv, json
base = Path(__file__).resolve().parents[1]
board = base/'hardware/right'
with (board/'parts.csv').open() as f:
    rows = {r['Reference']:r for r in csv.DictReader(f)}
nets = {ref:dict(v.split(':') for v in r['Pin_Net'].split()) for ref,r in rows.items()}
for ref,expected in {
    'J1':{'T':'DATA','R1':'TX5','R2':'RX5','S':'GND'},
    'U1':{6:'XON',12:'DTX',13:'DRX',15:'5V',18:'3V3',25:'LINK'},
    'U7':{1:'XF',2:'GND',3:'XON',5:'XIL',6:'XD'},
    'U8':{1:'XD',2:'GND',3:'X5',5:'GND',6:'X5'},
    'U9':{2:'DTX',3:'GND',4:'XRX',5:'X3'},
    'U10':{2:'XTX',3:'GND',4:'DRX',5:'3V3'},
    'R20':{1:'5V',2:'XF'},'R21':{1:'XON',2:'GND'},'R22':{1:'XIL',2:'GND'},
    'J3':{1:'X5',2:'GND',3:'X3',4:'XRX',5:'XTX'}
}.items():
    for pin,n in expected.items():
        assert nets[ref][str(pin)] == n, (ref,pin,n)
# Check generated board coordinates as viewed through from the top. The two
# locator holes must not swap longitudinal positions when J1 moves underneath.
import re
jack=(board/'dialume.kicad_pcb').read_text().split('(footprint "Dialume:PJ320D" ',1)[1].split('\n)',1)[0]
assert jack.startswith('(layer "B.Cu")')
pads={key:(float(x),float(y)) for key,x,y in re.findall(r'\(pad "([^"]+)" smd rect\(at ([-.0-9]+) ([-.0-9]+)\)',jack)}
assert pads=={'T':(-3.25,3.825),'R1':(-3.25,-.175),'R2':(-3.25,-3.175),'S':(3.25,4.925)}
assert jack.count('(layers "B.Cu" "B.Paste" "B.Mask")')==4
for y in (-4.775,2.225):
    assert f'np_thru_hole circle(at 0 {y})' in jack
assert rows['R20']['Value'].startswith('DNP')
assert '(attr smd dnp exclude_from_pos_files)' in (board/'dialume.kicad_pcb').read_text()
fw=base/'firmware'
for file,items in {'dialume/config.h':['UART_TX_PIN GP8','UART_RX_PIN GP9','UART_DRIVER SIOD1'],
                   'touch/touch.ino':['Serial1.setPins(D11, D12)','Serial1.begin(115200)']}.items():
    text=(fw/file).read_text()
    assert all(item in text for item in items)
assert all(nets['U1'][str(i)]==value for i,value in [(4,'GND'),(5,'GND'),(16,'GND')])
panel=json.loads((base/'layout/dialume.json').read_text())['right']['display']
electrical=json.loads((base/'hardware/design.json').read_text())['display']
assert panel['power_on'] is electrical['default_power'] is False
assert panel['screen_center_mm']==electrical['screen_center']
assert panel['case_extension_mm']==electrical['extra_width']
print('J3, power branch, serial direction and default isolation checks passed')
svg=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 475" width="900" height="475">
<rect width="900" height="475" fill="#edf3f3"/>
<g font-family="sans-serif" fill="#173043">
<text x="36" y="44" font-size="24" font-weight="bold">Dialume  /  Rev.1E     •     J3 wired display</text>
<text x="36" y="74" font-size="16">Rear / USB edge up. View from the screen side through the board. Pin map only.</text>
<rect x="35" y="104" width="238" height="300" rx="14" fill="#182e3f"/>
<rect x="590" y="104" width="275" height="300" rx="14" fill="#19423f"/>
<g fill="white" font-size="18"><text x="55" y="137">Right PCB   /   J3</text>
<text x="606" y="137">XIAO   /   TP pads</text></g>''']
for i,(pad,net,desc,direction,color) in enumerate([
    (7,'VBUS','5 V   /   R20 OPEN','R','#b84139'),(8,'GND','COMMON','B','#223b4e'),
    (13,'3V3','U9 + R24 only','L','#925615'),(15,'D11   RX','GP8   /   U9','R','#246d9c'),
    (16,'D12   TX','GP9   /   U10','L','#06715e')]):
    a=174+45*i
    b=168+38*(i+(i>2))
    x,y,s=(562,b,1) if direction=='R' else (300,a,-1)
    svg.append(f'''<circle cx="252" cy="{a}" r="7" fill="#f3ce85"/><circle cx="612" cy="{b}" r="7" fill="#f3ce85"/>
<text x="56" y="{a+6}" font-size="18" fill="white">{i+1}　{nets["J3"][str(i+1)]}</text>
<text x="637" y="{b+6}" font-size="17" fill="white">TP{pad}　{net}</text>
<path d="M259 {a} H338 L535 {b} H605" stroke="{color}" stroke-width="3" fill="none"/>
<text x="432" y="{(a+b)/2-10}" text-anchor="middle" fill="{color}" font-size="15" font-weight="bold">{desc}</text>''')
    if direction!='B':
        svg.append(f'<path d="M{x} {y} l{-11*s} -7 v14 Z" fill="{color}"/>')
svg.append('''<circle cx="612" cy="282" r="6" fill="none" stroke="#a4bbb8" stroke-width="2"/>
<text x="637" y="288" font-size="16" fill="#a4bbb8">SKIP</text>
<text x="36" y="447" font-size="17" font-weight="bold" fill="#9a382f">Do not bridge 3V3 rails. Disconnect all five wires before using display USB.</text></g></svg>''')
(base/'images/j3.svg').write_text('\n'.join(svg)+'\n')
