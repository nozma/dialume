"""DC design examples only. Supply current pulses, IC losses and cable tolerance are unbounded."""
from display_budget import PAIR_OHM, TARGET_V, branch, current_limits, EXTRA_OHM
from sensor_power import copper
from display_budget import REMOTE_CONTINUOUS_MA, LIMIT_MA

def split_bench(usb, screen=40, **kwargs):
    """DC envelope of the two supported display test directions."""
    return calc(usb, screen, 0 if usb=='left' else 360, **kwargs)


def calc(usb, screen, budget, raw=4.70, link=1.0, base=40):
    # 0.3 mA per pixel is typical. This is not a worst-case idle bound.
    left,right=[base+(.30*n+budget*3.5/255 if budget else 0) for n in (20,18)]
    far=right+screen if usb=='left' else left
    remote=raw-far*(link+PAIR_OHM)/1000
    t=(remote if usb=='left' else raw)-screen*(EXTRA_OHM+PAIR_OHM+sum(branch()))/1000
    return far,left+right+screen,remote,t if screen else None

if __name__=='__main__':
    for side in ('left','right'):
        for d,b in [(0,0),(0,1000),(40,360),(40,1000),(60,360)]:
            row=calc(side,d,b)
            print(side,d,b,[round(i,5) if i else '-' for i in row])
        print('VLED sum of all branches (mm, ohm) at nominal 35 um',copper(side,'VLED'))
        assert calc(side,40,360)[0]<current_limits(210)[0]
        assert calc(side,40,360)[3]>=TARGET_V
    for side in ('left','right'):
        print('SPLIT_BENCH', side, split_bench(side))
        assert split_bench(side)[0] <= REMOTE_CONTINUOUS_MA
    assert REMOTE_CONTINUOUS_MA < calc('left',40,360)[0] < LIMIT_MA
    assert calc('left',40,1000)[3]<TARGET_V
    assert calc('left',40,360,4.67)[3]<TARGET_V
    assert calc('left',40,360,link=1.25)[3]<TARGET_V
    assert calc('left',60,360)[0]>current_limits(210)[0]
