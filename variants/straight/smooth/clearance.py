"""Layout proposal. All dimensions in mm, J1 centre in board coordinates."""
from mechanics import box,disk,components,layout,cfg,point,link_hardware,M
from ball_trial import read,desk
from pcba_fit import socket,dims,merge
from display_leads import parts
from mcu_fit import boxes
from itertools import product
from visual import point3,pose,deskpose
import numpy as np
from math import sin,pi,radians,degrees,asin
from pathlib import Path
from electronics import root
import csv
def module(s):
    j=cfg['trrs_x'][s]
    # Proposed populated interposer and solder / insulation envelope
    small=box(j+.55,5.56,-5.7,6,10.5,1.6)
    head=box(j+1.9,5.56,-4.1,2.1,10.16,2.5)
    for k in range(4):
        y=1.75+2.54*k
        head+=disk(j+1.90,y,-7.4,.48,8.8)
    work=box(j+.55,5.56,-7.6,6,10.5,1.9)
    # Rear to centre bend, and swept path of a loose 4-wire bundle
    stem=box(j+.55,12.9,-9,6,18.6,1.4)
    end=133 if s=='left' else -14.25
    route=box((end+j)/2,19.5,-9,abs(end-j)+3,5.4,3)
    return head+small+work,stem+route
def obstacles(s):
    ins={}
    for p in components(s):
        x,y=p.x,p.y
        if dims(p):
            w,d,h=dims(p)
            ins[p.ref]=box(x,y,-1.6-h,w,d,h)
        if '-HS' in p.value:
            ins[p.ref]=socket(p,cfg['socket_rot'][s].get(p.ref,0))+box(x,y,0,14,14,6)
        if p.ref.startswith('H'):ins[p.ref]=link_hardware(x,y)[2]
        if p.ref.startswith('JP'):ins[p.ref]=box(x,y,-9.6,5.4,2.8,10.6)
        if p.ref=='J3':ins[p.ref]=merge(parts())
        if p.ref=='J2':ins[p.ref]=box(x,y,-3.9,8.6,8,2.3)
    for idx,(name,c,x,y,z,w,d,h) in enumerate(boxes(s)):ins['u1.'+str(idx)]=box(x,y,z,w,d,h)
    return ins
def check(s):
    a,b=module(s)
    pack=a+b
    o=obstacles(s)
    print(s,'nearest',sorted((round(pack.min_gap(v,6),3),k) for k,v in o.items())[:4])
    assert all(pack.min_gap(v,3)>.25 for v in o.values())
    x=128.6 if s=='left' else -9.85
    tray=desk(read(s,'tray'),True)
    # Top-opening groove between the Tadpole and screw.
    channel=box(x,19.5,-10.35,13,7,23)
    print('stock cut',round((channel^tray).volume(),2))
    tray-=channel
    for y in (3,28,62):
        assert channel.min_gap(disk(x,y,-20,3.6,25),10)>1.35
    plate=read(s,'plate')
    print('plate',a.min_gap(plate,4))
    assert a.min_gap(plate,4)>1
    # Inspect only the adjacent rear region of the full case.
    wall=tray^box(x,10,-16,85,42,23)
    print('tray min', min((round(pack.translate(shift).min_gap(wall,4),4),shift) for shift in product((-.35,0,.35),repeat=3)))
    for y in cfg['tadpole_y']:
        assert channel.min_gap(disk(x,y,-1,2.5,12),5)>1.4
    print('drop min',min(round(pack.translate((0,0,z)).min_gap(wall,4),4) for z in range(0,21)))
    print('interposer gap',a.min_gap(wall,5))
    # 4.60 mm stack below PCB plus solder & insulation envelope, no jack.
    assert (pack^wall).volume()<1e-5
    for shift in product((-.35,0,.35),repeat=3):
        assert pack.translate(shift).min_gap(wall,4)>.3
if __name__=='__main__':
    for s in ['left','right']:check(s)
