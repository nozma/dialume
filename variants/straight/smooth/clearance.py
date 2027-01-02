"""Clearance of the Straight assembly over joint travel, millimetres."""
from mechanics import box,disk,components,layout,cfg,point,link_hardware,M
from ball_trial import read,desk
from pcba_fit import socket,dims,merge
from display_leads import parts
from mcu_fit import boxes
from itertools import product
from pathlib import Path
from straight import shape,left_x,right_x,ys
import numpy as np

def obstacles(s):
    ins={}
    for p in components(s):
        x,y=p.x,p.y
        if dims(p):
            w,d,h=dims(p)
            ins[p.ref]=box(x,y,-1.6-h,w,d,h)
        if p.value=='MX-HS-0':
            ins[p.ref]=socket(p,0)+box(x,y,0,14,14,6)
        if p.ref.startswith('H'):ins[p.ref]=link_hardware(x,y)[2]
        if p.ref.startswith('JP'):
            from electronics import JUMPER_SIZE
            w,d,h=JUMPER_SIZE
            ins[p.ref]=box(x,y,-1.6-h,w,d,h)
        if p.ref=='J3':ins[p.ref]=merge(parts())
        if p.ref=='J2':ins[p.ref]=box(x,y,-3.9,8.6,8,2.3)
        if p.ref.startswith('EC'):
            ins[p.ref]=merge([disk(x+a,y+b,-3.8,w/2,2.2) for _,_,a,b,w,h,d,_ in p.pins])
    for idx,(name,c,x,y,z,w,d,h) in enumerate(boxes(s)):ins['u1.'+str(idx)]=box(x,y,z,w,d,h)
    return ins

def verify_link(tray,lid):
    pcb=shape()
    poses=list(product([-.35,0,.35],repeat=3))
    local=box(137,18,-16,42,19,46)
    stock=(tray+lid)^local
    around=min(pcb.translate(t).min_gap(stock,4) for t in poses)
    sweep=min(pcb.translate((x,y,z)).min_gap(tray^local,4) for x,y in product([-.35,0,.35],repeat=2) for z in range(21))
    print('bridge to case / installation path',around,sweep)
    assert min(around,sweep)>.19
    for i,s in enumerate(('left','right')):
        ps={p.ref:p for p in components(s)}
        x=147.8*i
        jb=ps['JB1']
        assert abs(jb.x+x-(left_x,right_x)[i])<.001 and np.allclose([jb.y+v for _,_,_,v,*_ in jb.pins],ys)
        m=ps['U1']
        plug=box(m.x+x,m.y-32.86,-11.4,14,30,6)
        g=min(plug.translate(t).min_gap(tray+lid,4) for t in poses)
        near=sorted((round(pcb.min_gap(obj.translate((x,0,0)),4),4),ref) for ref,obj in obstacles(s).items())
        print(s,'USB',g,'bridge to components',near[:5])
        assert g>.20 and near[0][0]>.19
if __name__=='__main__':
    from body import assembly
    verify_link(*assembly())
