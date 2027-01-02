"""Directed DC reachability from the KiCad exports. No analogue device simulation."""
from xml.etree import ElementTree as ET
from pathlib import Path
import csv, re
from itertools import product
from collections import defaultdict

pins={}
sides=('left','right')
for side in (*sides,'sensor'):
    doc=ET.parse(Path('work')/(side+'.xml'))
    for net in doc.findall('./nets/net'):
        for node in net.findall('node'):
            pins[side,node.get('ref'),node.get('pin')]=(side,net.get('name'))
    # Check every terminal, including unused pads, against the KiCad netlist.
    with (Path('hardware')/side/'parts.csv').open() as stream:
        expected={(row['Reference'],pin):net for row in csv.DictReader(stream)
                  for field in row['Pin_Net'].split() for pin,net in [field.split(':')]}
    actual={(ref,pin):('NC' if net.startswith('unconnected-(') else net)
            for (board,ref,pin),(_,net) in pins.items() if board==side}
    assert expected==actual,(side,expected.items()^actual.items())
    print(side,len(actual),'terminals match KiCad')
    if side=='sensor':continue
    for ref,expected in {'U2':{1:'RAW',2:'GND',3:'RAW',5:'ILIM',6:'TX5'},
                         'U3':{1:'RX5',2:'GND',3:'RAW',5:'GND',6:'RAW'},
                         'U4':{1:'3V3',2:'GND',3:'3V3',5:'RAW1V8'},
                         'U5':{1:'RAW1V8',2:'GND',3:'ON_DELAY',4:'CT',5:'1V8',6:'1V8'},
                         'U6':{1:'3V3',2:'3V3',3:'DIR',4:'SCLK',5:'CS',6:'SDIO',8:'GND',9:'GND',
                               11:'SD_L',12:'CS_L',13:'SCK_L',14:'OE_N',15:'OE_N',16:'1V8'},
                         'J2':{1:'1V8',2:'SCK_L',3:'SD_L',5:'CS_L',6:'GND'},
                         'Q1':{1:'3V3',2:'LINK',3:'BUS'},'R1':{1:'BUS',2:'DATA'},
                         'R5':{1:'3V3',2:'LINK'},'U12':{1:'RA',2:'RB',3:'RC',4:'GND',5:'GND',6:'3V3',7:'R7',8:'GND',**{15-i:'R'+str(i) for i in range(7)},16:'3V3'},'U13':{1:'LED_IN',2:'GND',3:'LED_EN',4:'LED_CT',5:'LED_QOD',6:'LED_SW'},
                         'U15':dict(enumerate('VLED LX2 LX1 BUFIN BOOST_EN GND GND BOOST_FB'.split(),1)),
                         'U16':{1:'RAW',2:'GND',3:'LED_IN',5:'GND',6:'LED_IN'},
                         'C39':{1:'BUFIN',2:'GND'},
                         'U14':{1:'3V3',2:'GND',3:'LED_DATA',4:'LED_BUF',5:'3V3',6:'VLED'},
                         'U1':{19:'LED_EN',20:'C2',21:'C1',22:'C0',23:'RC',24:'LED_DATA',2:'SCLK',3:'SDIO',8:'RA',9:'RB',15:'RAW',25:'LINK'}}.items():
        for num,name in expected.items():
            assert pins[side,ref,str(num)]==(side,name)
    # Check generated board coordinates as viewed through from the top. The two
    # locator holes must not swap longitudinal positions on the component side.
    jack=(Path('hardware')/side/'dialume.kicad_pcb').read_text().split('(footprint "Dialume:PJ320D" ',1)[1].split('\n)',1)[0]
    assert jack.startswith('(layer "F.Cu")')
    pads={key:(float(x),float(y)) for key,x,y in re.findall(r'\(pad "([^"]+)" smd rect\(at ([-.0-9]+) ([-.0-9]+)\)',jack)}
    assert pads=={'T':(3.25,3.825),'R1':(3.25,-.175),'R2':(3.25,-3.175),'S':(-3.25,4.925)}
    assert jack.count('(layers "F.Cu" "F.Mask")')==4 and ".Paste" not in jack
    for y in (-4.775,2.225):
        assert f'np_thru_hole circle(at 0 {y})' in jack
    for pin,n in zip(('T','R1','R2','S'),('DATA','RX5','TX5','GND') if side=='left' else ('DATA','TX5','RX5','GND')):
        assert pins[side,'J1',pin]==(side,n)
    for pin,n in enumerate(('TX5','DATA','GND','RX5') if side=='left' else ('RX5','DATA','GND','TX5'),1):
        assert pins[side,'JB1',str(pin)]==(side,n)
count=0
for connector,contacts in [('J1',('T','R1','R2','S')),('JB1',('1','2','3','4'))]:
    for source,connected,tl,tr in product(range(2),repeat=4):
        # Each transmitter may have tripped. U3 conducts only toward RAW.
        graph=defaultdict(set)
        enabled=(tl,tr)
        for s,t in zip(sides,enabled):
            for ref in (('U2','U3') if t else ('U3',)):
                graph[pins[s,ref,'1']].add(pins[s,ref,'6'])
        if connected:
            for a,b in (sides,sides[::-1]):
                for pin in contacts:
                    graph[pins[a,connector,pin]].add(pins[b,connector,pin])
        live={pins[sides[source],'U1','15']}
        while True:
            new=live.union(*(graph[node] for node in live))
            if live==new:break
            live=new
        remote=sides[1-source]
        fed=bool(connected and enabled[source])
        assert ((remote,'RAW') in live)==fed
        assert ((remote,'TX5') in live)==bool(fed and enabled[1-source])
        assert ((sides[source],'RX5') in live)==bool(fed and enabled[1-source])
        assert all(n in ('RAW','TX5','RX5') for _,n in live)
        count+=1
print(count,'single-source topology cases OK')
