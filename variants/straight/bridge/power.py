"""Static/PWM estimates for the populated internal link, not measured limits."""
from pathlib import Path
import re, math, sys,runpy
from link import here
sys.path.insert(0,str(here.parents[2]/'scripts'))
import electronics as e
from rail_paths import paths,report,link_bound
from display_budget import setpoint
from rgb_budget import simulate
legs=[]
for s in ('left','right'):
    ps={p.ref:p for p in e.components(s)}
    j=ps['JB1']
    q=paths(s)
    values=report(s)
    tx,rx=('1','4') if s=='left' else ('4','1')
    assert [a[1] for a in j.pins]==(['TX5','DATA','GND','RX5'] if s=='left' else ['RX5','DATA','GND','TX5'])
    values['tx']=q('JP1.2','U2.1')+q('U2.6','JB1.'+tx)
    values['rx']=q('JB1.'+rx,'U3.1')+q('U3.6','JP1.2')
    legs.append(values)
r=[0.]*4
for line in (here/'link.kicad_pcb').read_text().splitlines():
    if not line.startswith('(segment'):continue
    a,b,x,y,w,n=map(float,re.findall(r'\d+(?:\.\d+)?',line))
    r[int(n)-1]+=math.hypot(x-a,y-b)*.01724/35/w
assert 0<max(r)<.07 and min(r)>0
import csv
table=[['usb','link_ohm','copper_ohm','input_V','channels','code','nL','nR','usb_pk_mA','u2_pk_mA','remote_V','boost_in_V']]
for left in (True,False):
    copper=link_bound(*legs[::1 if left else -1])
    link=r[0 if left else 3]+r[2]+4*.030
    print('L' if left else 'R',round(copper,5),round(link,5))
    for vport,diode,line in ((5.,.26,.35),(4.75,.30,.50)):
        for ch,v,count in [(3,10,(20,18)),(1,103,(5,5))]:
            z,=simulate(left,[v],channels=ch,count=count,extra=264,steps=256,periods=28,
                 output=setpoint()[2],copper=copper,link=link,
                 branch=.34+max(a['raw']+a['led']+a['bulk'] for a in legs),
                 vport=vport,diode=diode,line=line)
            print(vport,ch,v,*(round(float(z[k]),3) for k in ['usb_pk_mA','u2_pk_mA','remote_V']))
            table.append(['L' if left else 'R',round(link,5),round(copper,5),vport,ch,v,*count,
                          *(round(float(z[k]),3) for k in ['usb_pk_mA','u2_pk_mA','remote_V','boost_in_V'])])
with (here/'power.csv').open('w',newline='') as file:
    csv.writer(file,lineterminator='\n').writerows(table)
