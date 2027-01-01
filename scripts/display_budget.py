"""Conditional DC screen for a future R20-fitted evaluation circuit, never an approval."""
from itertools import product
from sensor_power import copper
from electronics import components

# Datasheet screening points, not universal upper bounds. See docs/power.md.
PAIR_OHM = .135 + .140  # TPS2553DBVR-1 and LM66100DCKR
TARGET_V = 4.55         # provisional USB comparison for XIAO, not its input rating

def estimate(side,port,usb_drop,half_ma,screen_ma,link_ohm,extra_ohm,trace):
    # half_ma excludes the display. Assume identical non-display loads.
    assert side in ('left','right')
    assert min(usb_drop,half_ma,screen_ma,link_ohm,extra_ohm,trace)>=0
    pair=PAIR_OHM
    remote_ma=half_ma+(screen_ma if side=='left' else 0)
    local=port-usb_drop
    remote=local-remote_ma/1000*(pair+link_ohm)
    right=remote if side=='left' else local
    tp7=right-screen_ma/1000*(pair+trace+extra_ohm)
    return remote, tp7, remote_ma, half_ma*2+screen_ma

def left_limits(port, usb_drop, half_ma, screen_ma, link_ohm, extra_ohm, trace):
    """Independent bounds at fixed loads/resistance. Negative means infeasible.

    The link includes both main boards, jumper contacts, TRRS and return.
    USB loss ends at source TP2. Extra resistance is local to the display.
    Peak values are DC stress cases only, not a model of inrush.
    """
    if half_ma + screen_ma <= 0:
        raise ValueError('left link requires a nonzero remote load')
    _, voltage, remote, _ = estimate('left', port, usb_drop, half_ma, screen_ma,
                                      link_ohm, extra_ohm, trace)
    margin = voltage - TARGET_V
    return (usb_drop + margin,
            link_ohm + margin * 1000 / remote,
            screen_ma + margin * 1000 / (2 * PAIR_OHM + link_ohm + trace + extra_ohm))

def stress_cases(trace):
    print('Left USB. Independent TP7 bounds. N/A = impossible. No input approval.')
    print('port V, drop V, link ohm, display mA, TP7 V, max drop V, max link ohm,'
          ' voltage-only display max mA, remote mA, total mA')
    for port, drop, link in ((4.40, .35, 1), (4.75, .10, 1),
                             (4.75, .05, 1.25), (5., .15, 1.25)):
        for display in (20, 40, 60):
            args = (port, drop, 40, display, link, .25, trace)
            _, v, remote, total = estimate('left', *args)
            limits = left_limits(*args)
            print(port, drop, link, display, round(v, 4),
                  *(round(n, 4) if n >= 0 else 'N/A' for n in limits), remote, total)
    # Do not add this positive copper sum on top of the assumed link.
    # It includes unloaded stubs, excludes grounds, vias and contacts.
    for side, net in (('left', 'TX5'), ('right', 'RX5')):
        r = sum(copper(side, n)[1] for n in ('5V', 'VIN', net))
        print(side, 'positive link tracks incl. branches, ohm', round(r, 4))
    # PMW3610 Table 3 specifies a 60 mA transient during VDD ramp.
    # If one ramp draws 60 mA at USB via linear regulators, only 40 mA
    # remains for everything else under the 100 mA pre-configuration limit.
    # USB startup/inrush compliance requires measured waveforms, not this sum.
    print('Pre-configuration stress: one 60 mA ramp leaves 40 mA total for other loads.')
    print('Two such ramps overlap at 120 mA before other loads. Keep display off.')
    # Check a synthetic 60 mA load *after* ramp at a -2% source voltage.
    # 88 mOhm U5 at 1.8 V, -40 to +105 C. Remaining budget must include
    # FFC, both connectors, return, vias, droop and negative noise peaks.
    for side in ('left', 'right'):
        r = (copper(side, 'RAW1V8')[1] + .088 + copper(side, '1V8')[1]
             + copper('sensor', '1V8')[1])
        room_mv = 1000 * (1.8 * .98 - 1.7) - 60 * r
        print(side, '1V8 60 mA stress, remaining mV', round(room_mv, 2))

if __name__=='__main__':
    for side in ('left','right'):
        parts={p.ref:p.value for p in components(side)}
        assert (parts['U2'],parts['U3'])==('TPS2553DBVR-1','LM66100DCKR')
        assert parts['R4'].startswith('210k-') and parts['JP1']=='OPEN-power'
        if side=='right':
            assert parts['R20'].startswith('DNP') and parts['U7']==parts['U2'] and parts['U8']==parts['U3']
            assert parts['R22']==parts['R4']
    trace=sum(copper('right',net)[1] for net in ('XF','XD','X5'))
    assert .169<trace<.171
    # J3-1 before contact and return losses.
    assert abs(estimate('left',4.4,.35,40,40,1,0,trace)[1]-3.930)<.001
    print('USB port assumed drop, receiving TP2, TP7, margin vs 4.55 V, remote mA, total mA')
    for port,loss in [(4.40,.35),(4.75,.35),(4.75,.10),(5.,.15)]:
        for side in ('left','right'):
            u,v,i,total=estimate(side,port,loss,40,40,1,.25,trace)
            print(side,port,loss,round(u,3),round(v,3),round(v-4.55,3),i,total)
    for base,display,link,extra in product((20,40,60),(0,20,40,60),(0.25,1,2),(.1,.25,.5)):
        a,b=[estimate(s,4.75,.1,base,display,link,extra,trace) for s in ('left','right')]
        assert a[3]==b[3]==2*base+display and a[2]-b[2]==display
        assert abs(b[1]-a[1]-(base+display)*(.275+link)/1000)<1e-8
    stress_cases(trace)
    print('108 source pairs compared. Ratings, startup and protection remain unverified.')
