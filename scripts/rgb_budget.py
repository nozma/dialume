"""EA loads with the actual routed positive supply. Conditional PWM model, not a startup simulation."""
import sys
from electronics import root
from rail_paths import report, link_bound
from display_budget import setpoint
sys.path.insert(0,str(root/'studies'/'rgb-ea'))
from rails import simulate


def cases():
    l,r=report('left'),report('right')
    for left in (True,False):
        a,b=(l,r) if left else (r,l)
        for mode,opts in (('base',dict(panel=0)),('screen',{}),
                          ('stress',dict(drive=14.5,hz=1000,panel=60,eff=.8,body=50)),
                          ('low',dict(vport=4.75,diode=.30,line=.5))):
            for ch,level,count in ((1,0,(20,18)),(1,103,(5,5)),(1,30,(20,18)),(2,15,(20,18)),(3,10,(20,18))):
                # Upper envelope of the copper contribution in each path.
                # The remote branch includes overlapping sections conservatively.
                z,=simulate(left,[level],channels=ch,count=count,extra=264,steps=256,periods=28,
                            output=setpoint()[2],copper=link_bound(a,b),
                            branch=.34+max(d['raw']+d['led']+d['bulk'] for d in (a,b)),**opts)
                yield ('L' if left else 'R',mode,ch,level,*[round(float(z[k]),3) for k in
                       ('mean_mA','usb_pk_mA','u2_pk_mA','remote_V','boost_in_V','R_mW')],z['flag'])


if __name__=='__main__':
    print('USB case channels PWM mean_mA usbPeak_mA linkPeak_mA remote_V input_V R_mW flag')
    for row in cases():
        print(*row,flush=True)
