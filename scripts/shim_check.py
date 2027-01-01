"""Screen equal shims at the two sensor lands. Geometry only, not a focus rating."""
import numpy as np
from math import radians, sin, cos
from ball_trial import desk, read
from mechanics import (sensor_cfg as s, cfg, layout, point, optics, check,
                       components, edge, M, CS, box, disk, outlet_zone)
from closure import cases
from ffc import cable
from pcba_fit import socket, dims

def evaluate(side,length_delta=0.):
    x,y=point(layout[side]['trackball'])
    r=cfg['ball_diameter'][side]/2
    board=CS([[(u,-v) for u,v in reversed(edge(side)[:-1])]]).extrude(1.6).translate((0,0,-1.6))
    free_board=board-outlet_zone(side)
    pins=M()
    for part in components(side):
        if part.ref.startswith('SW'):
            hs=part.value.startswith(('MX-HS-','GLP3-HS'))
            if hs:pins+=socket(part,cfg['socket_rot'][side].get(part.ref,0))
            for num,_,u,v,w,*_ in part.pins:
                if hs and (num or w==3.):continue
                if not num and abs(u)==5.08 and part.ref==cfg['three_pin_mx'][side]:
                    continue
                pins+=disk(part.x+u,part.y+v,-3.8,w/2,2.2)
        elif dims(part):
            w,d,h=dims(part)
            pins+=box(part.x,part.y,-1.6-h,w,d,h)
    lower=desk(read(side,'tray'),True)
    upper=read(side,'cover')
    plate=read(side,'plate')
    sensor,lead=optics(side,r)
    a,b=map(radians,(s['incline'][side],s['yaw'][side]))
    axis=np.array([-sin(a)*cos(b),-sin(a)*sin(b),cos(a)])
    for thickness in (.05,.10,.15):
        delta=thickness-.10
        off=axis*delta
        unit=(sensor+lead).translate(np.array([x,-y,cfg['floor']])+off)
        check(unit,lower+upper,'shim seating')
        check(unit,M.sphere(r+.35,112).translate((x,-y,s['centre_z'][side])),'ball')
        gaps=np.ones(4)
        count=0
        for shift,curve in cases(side,cfg,off,length_delta):
            strip=cable(side,cfg,curve,np.array(shift)-off,length_delta).translate(off)
            check(unit,(board+plate+pins).translate(shift),'moving electronics')
            gaps=np.minimum(gaps,[strip.min_gap(obj,1.) for obj in
                                  (lower,pins.translate(shift),board.translate(shift),free_board.translate(shift))])
            count+=1
        print(side,'total mm',50+length_delta,thickness,'gap',round(s['optical_gap']-delta,2),'poses',count,
              'FFC floor / pins / board / beyond latch',gaps.round(4),flush=True)
        assert count==67 and min(gaps)>=.30 and gaps[2]>=.50 and gaps[3]>=.60

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--length',type=float,choices=(48.5,49.5,50.,50.5,51.5),default=50.)
    parser.add_argument('--side',choices=('left','right'))
    args = parser.parse_args()
    if args.length in (48.5,51.5) and args.side != 'right':
        parser.error("Use --side right for supplier limits. Screen left cables to 49.5–50.5 mm.")
    for hand in ([args.side] if args.side else ('left','right')):
        evaluate(hand,args.length-50.)
