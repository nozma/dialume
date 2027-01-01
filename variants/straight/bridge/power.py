"""Evaluate link voltage with the candidate power path."""
from pathlib import Path
import csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"studies/rgb-ea"))
from rails import simulate
out=[]
for link in [.45,.22,.12]:
    for source in ['L','R']:
        for tag,kw,codes in [('normal',{},[10,21]),('high',dict(vport=5.25,diode=.15,line=.2,panel=0),[0]),('low',dict(vport=4.75,diode=.3,line=.5),[10]),('stress',dict(drive=14.5,hz=1000,panel=60,eff=.80,body=50),[10])]:
            for row in simulate(source=='L',codes,channels=3,link=link,extra=264,steps=512,periods=24,**kw):
                if row['remote_V']>5:row['flag']='high'
                out.append(dict(ohm=link,usb=source,scenario=tag,**{k:round(float(v),4) if not isinstance(v,str) else v for k,v in row.items()}))
with open('power.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=out[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
