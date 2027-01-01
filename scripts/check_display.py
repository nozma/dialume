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
    'U1':{6:'XREQ',7:'XARM',12:'DTX',13:'DRX',15:'RAW',18:'3V3',25:'LINK'},
    'U7':{1:'XF',2:'GND',3:'XON',5:'XIL',6:'XD'},
    'U8':{1:'XD',2:'GND',3:'X5',5:'GND',6:'X5'},
    'U9':{1:'3V3',2:'GND',3:'DTX',4:'XRX',5:'X3',6:'X3'},
    'U10':{1:'X3',2:'GND',3:'XTX',4:'DRX',5:'3V3',6:'3V3'},
    'U11':{1:'XREQ',2:'XARM',3:'GND',4:'XON',5:'3V3'},
    'R23':{1:'DTX',2:'3V3'},'R24':{1:'XTX',2:'X3'},
    'R25':{1:'DRX',2:'3V3'},'R26':{1:'XRX',2:'X3'},
    'R27':{1:'XARM',2:'GND'},'R28':{1:'XREQ',2:'GND'},'R29':{1:'X3',2:'GND'},
    **{'C'+str(i):{1:v,2:'GND'} for i,v in enumerate(('X3','3V3','3V3','X3','3V3'),24)},
    'R20':{1:'VLED',2:'XF'},'R21':{1:'XON',2:'GND'},'R22':{1:'XIL',2:'GND'},
    'J3':{1:'X5',2:'GND',3:'X3',4:'GND',5:'XRX',6:'XTX'}
}.items():
    for pin,n in expected.items():
        assert nets[ref][str(pin)] == n, (ref,pin,n)
assert rows['U9']['Value']==rows['U10']['Value']=='TXU0101DBVR'
assert rows['U11']['Value']=='SN74LVC1G08DBVR'
for i in range(23,30):
    assert rows[f'R{i}']['Value']==('10k-0805' if i in (24,26) else '4k7-0805')
for net,expected in {'XON':{'R21','U7','U11'},'XREQ':{'U1','U11','R28'},
                     'XARM':{'U1','U11','R27'},'XTX':{'U10','R24','J3'},
                     'DRX':{'U1','U10','R25'},'XRX':{'U9','R26','J3'},
                     'DTX':{'U1','U9','R23'},'XF':{'R20','C20','U7'}}.items():
    assert {ref for ref,pins in nets.items() if net in pins.values()}==expected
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
assert panel['revision']=='RGB'
# Seeed carrier coordinates: X=103.50, origin (92.50,115.00).
c=electrical['contact']
assert c['type']=='6604P-40G-121' and c['socket']=='6604S-40' and c['pads']==[7,8,13,14,15,16]
assert c['type'] in panel['connector'] and c['socket'] in panel['connector']
assert abs(c['header_mm']+c['socket_mm']+c['socket_seat_mm']-c['height_mm'])<1e-6
assert 0 < c['socket_seat_mm'] <= c['socket_seat_limit_mm']
assert c['socket_tail_mm'] - c['socket_seat_limit_mm'] - 1.6 >= .8
assert c['header_tail_mm'] < c['uncut_header_tail_mm'] and 1.9 <= c['header_tail_mm'] <= 2.1
assert c['x_mm']==panel['carrier_center_mm'][0]-11==-1.25
assert c['y_mm']==[5.18,7.72,10.26,12.80,15.34,17.88]
assert abs(c['height_mm']-panel['plate_mount']['seat_z_mm']-.2)<1e-6
foot=(board/'dialume.kicad_pcb').read_text().split('(footprint "Dialume:XIAO6"',1)[1].split('\n)',1)[0]
assert '(at 23.75 30.18)' in foot.splitlines()[0]
pads=[line for line in foot.splitlines() if line.startswith('(pad ')]
assert len(pads)==6
for k,(line,y) in enumerate(zip(pads,c['y_mm']),1):
    dy=round(y-5.18,2)
    assert line.startswith(f'(pad "{k}" thru_hole circle(at 0 {dy})(size 1.5 1.5)(drill 0.85)')
    assert line.endswith(f'"{nets["J3"][str(k)]}"))')
assert electrical['enable_request']==2 and electrical['enable_arm']==3
assert electrical['uart1']=={'tx':8,'rx':9}
pins=(fw/'dialume/pins.h').read_text()
assert 'DIAL_ARM_PIN GP3' in pins and 'DIAL_REQ_PIN GP2' in pins
assert panel['power_on'] is electrical['default_power'] is False
assert panel['screen_center_mm']==electrical['screen_center']
assert panel['case_extension_mm']==electrical['extra_width']
print('J3, power branch, serial direction and default isolation checks passed')
svg=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 475" width="900" height="475">
<rect width="900" height="475" fill="#edf3f3"/>
<g font-family="sans-serif" fill="#173043">
<text x="36" y="44" font-size="24" font-weight="bold">Dialume  /  RGB  •     J3    /    6604P-40G-121 + 6604S-40    /    1 × 6</text>
<text x="36" y="74" font-size="16">Rear / USB edge up. View from the screen side through the board. Pin map only.</text>
<rect x="35" y="104" width="238" height="300" rx="14" fill="#182e3f"/>
<rect x="590" y="104" width="275" height="300" rx="14" fill="#19423f"/>
<g fill="white" font-size="18"><text x="55" y="137">Right PCB   /   J3</text>
<text x="606" y="137">XIAO   /   TP pads</text></g>''']
for i,(pad,net,desc,direction,color) in enumerate([
    (7,'VBUS','5 V   /   R20 OPEN','R','#b84139'),(8,'GND','COMMON','B','#223b4e'),
    (13,'3V3','U9 / U10   X3','L','#925615'),(14,'GND','COMMON','B','#223b4e'),(15,'D11   RX','GP8   /   U9','R','#246d9c'),
    (16,'D12   TX','GP9   /   U10','L','#06715e')]):
    a=168+38*i
    b=168+38*i
    x,y,s=(562,b,1) if direction=='R' else (300,a,-1)
    svg.append(f'''<circle cx="252" cy="{a}" r="7" fill="#f3ce85"/><circle cx="612" cy="{b}" r="7" fill="#f3ce85"/>
<text x="56" y="{a+6}" font-size="18" fill="white">{i+1}　{nets["J3"][str(i+1)]}</text>
<text x="637" y="{b+6}" font-size="17" fill="white">TP{pad}　{net}</text>
<path d="M259 {a} H338 L535 {b} H605" stroke="{color}" stroke-width="3" fill="none"/>
<text x="432" y="{(a+b)/2-10}" text-anchor="middle" fill="{color}" font-size="15" font-weight="bold">{desc}</text>''')
    if direction!='B':
        svg.append(f'<path d="M{x} {y} l{-11*s} -7 v14 Z" fill="{color}"/>')
svg.append('''<text x="36" y="447" font-size="17" font-weight="bold" fill="#9a382f">Do not bridge 3V3 rails. Remove display from J3 before using its USB.</text></g></svg>''')
(base/'images').mkdir(exist_ok=True)
(base/'images/j3.svg').write_text('\n'.join(svg)+'\n')
