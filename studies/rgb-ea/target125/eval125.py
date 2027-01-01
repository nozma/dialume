"""Run from this folder with Python, NumPy and SciPy."""
import csv,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from rails import simulate
from verify import reference
stress=dict(drive=14.5,hz=1000,panel=60,eff=.80,body=50)
cases={'nominal':{}, 'low':dict(vport=4.75,line=.5,diode=.30),
       'no_screen':dict(panel=0),'screen60':dict(panel=60),'stress':stress,
       '220':dict(extra=176),'330':dict(extra=264),'470':dict(extra=376),
       '2x330':dict(extra=528),'eff90':dict(eff=.90),
       **{str(x)+'_stress':dict(stress,extra=x*.80) for x in [220,330,470]}}
profiles=[('primary',1,[0,39,54,75,84,90,96,103],(20,18)),('mix',2,[19,27,37,45],(20,18)),
          ('white',3,[13,18,25,30],(20,18)),('red13',1,[103],(7,6)),('red27',1,[103],(14,13)),
          ('green27',1,[54],(14,13)),('blue19',1,[75],(10,9))]
def run():
    for name,kwargs in cases.items():
        for left in [True,False]:
            for mode,ch,codes,n in profiles:
                if name!='nominal' and name!='stress' and n!=(20,18):continue
                for z in simulate(left,codes,channels=ch,count=n,steps=512,periods=32,**kwargs):
                    yield dict(case=name,usb='L' if left else 'R',mode=mode,nL=n[0],nR=n[1],channels=ch,
                               **{k:round(float(v),5) if not isinstance(v,str) else v for k,v in z.items()})
if __name__=='__main__':
    diffs=[]
    for left in [True,False]:
        for ch,c in [(1,54),(1,75),(1,103),(2,37),(3,13),(3,25)]:
            pk=reference(left,ch,c)
            z=simulate(left,[c],channels=ch,steps=512,periods=32,phases=1)[0]
            diffs.append(abs(pk-z['usb_pk_mA']))
    print('Independent checks',len(diffs),max(diffs),flush=True)
    assert max(diffs)<.6
    rows=list(run())
    with (here/'sweep.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('Rows',len(rows))
    for r in rows:
        if r['case'] in ('nominal','stress') and (r['channels']*r['code']<=39 or r['mode'] in ('red13','green27','blue19')):
            assert r['flag']=='conditional',r
