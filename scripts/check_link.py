"""Directed DC reachability from the KiCad exports. No analogue device simulation."""
from xml.etree import ElementTree as ET
from pathlib import Path
from itertools import product
from collections import defaultdict

pins={}
sides=('left','right')
for side in sides:
    doc=ET.parse(Path('work')/(side+'.xml'))
    for net in doc.findall('./nets/net'):
        for node in net.findall('node'):
            pins[side,node.get('ref'),node.get('pin')]=(side,net.get('name'))
    for ref,expected in {'U2':{1:'VIN',2:'GND',3:'VIN',5:'ILIM',6:'TX5'},
                         'U3':{1:'RX5',2:'GND',3:'VIN',5:'GND',6:'VIN'},
                         'U4':{1:'3V3',2:'GND',3:'3V3',5:'RAW1V8'},
                         'U5':{1:'RAW1V8',2:'GND',3:'ON_DELAY',4:'CT',5:'1V8',6:'1V8'},
                         'U6':{1:'3V3',2:'3V3',3:'DIR',4:'SCLK',5:'CS',6:'SDIO',8:'GND',9:'GND',
                               11:'SD_L',12:'CS_L',13:'SCK_L',14:'OE_N',15:'OE_N',16:'1V8'},
                         'J2':{1:'1V8',2:'SCK_L',3:'SD_L',5:'CS_L',6:'GND'},
                         'Q1':{1:'3V3',2:'TEST',3:'BUS'},'R1':{1:'BUS',2:'DATA'},
                         'JP2':{1:'LINK',2:'TEST'},'U1':{15:'5V',25:'LINK'}}.items():
        for num,name in expected.items():
            assert pins[side,ref,str(num)]==(side,name)
    for pin,n in zip(('T','R1','R2','S'),('DATA','RX5','TX5','GND') if side=='left' else ('DATA','TX5','RX5','GND')):
        assert pins[side,'J1',pin]==(side,n)
count=0
for source,connected,jl,jr,tl,tr in product(range(2),repeat=6):
    # j: fitted power shunt, t: transmitter enabled (not tripped).
    graph=defaultdict(set)
    for s,j,t in zip(sides,(jl,jr),(tl,tr)):
        if j:
            for a,b in (('1','2'),('2','1')):
                graph[pins[s,'JP1',a]].add(pins[s,'JP1',b])
        for ref in (('U2','U3') if t else ('U3',)):
            graph[pins[s,ref,'1']].add(pins[s,ref,'6'])
    if connected:
        for a,b in (sides,sides[::-1]):
            for pin in ('T','R1','R2','S'):
                graph[pins[a,'J1',pin]].add(pins[b,'J1',pin])
    live={pins[sides[source],'U1','15']}
    while True:
        new=live.union(*(graph[node] for node in live))
        if live==new:break
        live=new
    assert (pins[sides[1-source],'U1','15'] in live)==bool(connected and jl and jr and (tl,tr)[source])
    assert all(n in ('5V','VIN','TX5','RX5') for _,n in live)
    count+=1
print(count,'single-source topology cases OK')
