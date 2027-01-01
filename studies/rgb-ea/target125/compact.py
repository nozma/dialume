from eval125 import *
def scan():
    for name,case in [('nominal',{}),('stress',stress),('low',cases['low']),('no_screen',cases['no_screen'])]:
        for extra,r in [(352,1.),(176,1.),(176,2.2),(176,3.3),(264,1.),(264,1.5),(264,2.2)]:
            for left in [True,False]:
                for ch,levels in [(1,[0,33,34,39,47,54,60,64,73,75,82,94,103]),(2,[15,16,18,19,24,30,32,36]),(3,[10,11,12,13,16,20,21,24])]:
                    for z in simulate(left,levels,channels=ch,extra=extra,resistor=r,steps=256,periods=28,**case):
                        yield dict(case=name,uF=round(extra/.8),ohm=r,usb='L' if left else 'R',ch=ch,
                                    **{k:round(float(v),4) if not isinstance(v,str) else v for k,v in z.items()})
if __name__=='__main__':
    rows=list(scan())
    print(len(rows))
    with (here/'compact.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
