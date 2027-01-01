"""Sensor supply screening calculations. These do not simulate a regulator or a USB port."""
from math import log1p, hypot
from itertools import product
import re
from electronics import components,root

def copper(side,net):
    pcb=(root/'hardware'/side/'dialume.kicad_pcb').read_text()
    n,=re.findall(r'\(net (\d+) "'+net+r'"\)',pcb.split('(footprint')[0])
    pattern=r'\(segment\(start ([^ ]+) ([^)]+)\)\(end ([^ ]+) ([^)]+)\)\(width ([^)]+)\)\(layer "[FB].Cu"\)\(net '+n+r'\)\)'
    tracks=[tuple(map(float,row)) for row in re.findall(pattern,pcb)]
    assert tracks and all(w>=.15 for *_,w in tracks)
    # Sum all branches of the positive trace, 35 um copper at 20 deg C.
    # Excludes vias, connectors, component resistance and the return path.
    lengths=[(hypot(a-x,b-y),w) for x,y,a,b,w in tracks]
    return sum(d for d,w in lengths),sum(d/w for d,w in lengths)*.01724/35

def check():
    ranges=[]
    low,high=1.8*.98,1.8*1.02
    for side in ('left','right'):
        parts={p.ref:p for p in components(side)}
        assert parts['R11'].value=='47k-0603' and parts['C9'].value=='4n7-0603'
        c={'220nF-0603':.22,'2u2-0603':2.2}[parts['C14'].value]
        # ms. Ideal supply step, 1% R, +/-25% effective C, 0.1 uA leakage
        # assumption. Values bracket ON between the two logic thresholds.
        delay=[]
        for v,r,t,ith,h in product((low,high),(.99,1.01),(.75,1.25),(-.1,.1),(.5,1.0)):
            delay.append(-47*r*c*t*log1p(-h/(v-ith*.047*r)))
        ranges.append((min(delay),max(delay)))
        length,res=copper(side,'1V8')
        child_l,child_r=copper('sensor','1V8')
        print(side,'ON ms',round(min(delay),2),round(max(delay),2),
              '1V8 positive traces mm',round(length+child_l,2),'ohm',round(res+child_r,3),
              'CT mm',round(copper(side,'CT')[0],2),'RAW1V8 mm',round(copper(side,'RAW1V8')[0],2))
    # TI TPS22918 Table 2 (typical tR), not a guaranteed maximum.
    rise_ms=4.485
    assert ranges[0][1]+rise_ms<ranges[1][0]
    assert ranges[1][1]+rise_ms<160
    print('illustrative VDD current step 60 mA, available total resistance at 1.7 V floor',
          round((low-1.7)/.060,3),'ohm before noise allowance')

def display_budget():
    # Synthetic low-supply corner, not a rating. TP2 already includes the
    # board-to-board path. Count only the downstream branch here.
    runs=[copper('right',net) for net in ('XF','XD','X5')]
    trace=sum(r for _,r in runs)
    print('X5 branch total copper mm', round(sum(l for l,_ in runs),2),
          'ohm',round(trace,3))
    tp2=4.40-.35-.080*(1+.135+.140)
    # 80 mA is the total remote load, not an additional display allowance.
    for ma in (20,40,60):
        estimate=tp2-ma/1000*(.135+.140+trace)
        print('illustrative display mA',ma,'X5 V',round(estimate,3),
              'input floor must not exceed V',round(estimate-.20,3))
    # R29 and the two local capacitors only. No attached module or leakage.
    from math import log
    print('X3 ideal discharge ms to 0.10 V',round(4700*.2e-6*log(3.3/.1)*1000,2))

if __name__=='__main__':
    check()
    display_budget()
