"""Nominal developable FFC. CAD XYZ, +Y toward the rear.
Each quadruple is the crease angle to transverse, signed rotation
(both radians), neutral radius and free straight after edge clearance
(mm). Last number is the straight at the main connector.
"""
import numpy as np
from manifold3d import Manifold as M, OpType
from math import sin,cos,radians
from electronics import cfg,point,layout

def main_exit_limit(side,rule):
    # 4.4 mm insertion and 0.2 mm clearance to the first bend leave
    # 6.0 mm for the left stiffener and 7.5 mm for the right one.
    return rule['left_exit_main' if side=='left' else 'min_exit_main']

def exit_limit(side,rule,length_delta):
    # The left socket shortens the straight near the sensor. A 7.5 mm
    # stiffener extends 3.1 mm beyond the 4.4 mm insertion.
    if side=='left':
        return rule['short_exit_sensor'] if length_delta<0 else 4.8
    return rule['min_exit_sensor']

def sweep(side,a,steps=24):
    s=cfg['sensor']
    bx,by=point(layout[side]['trackball'])
    ang=radians(s['incline'][side])
    yaw=radians(s['yaw'][side])
    U=np.array([cos(ang)*cos(yaw),cos(ang)*sin(yaw),sin(ang)])
    V=np.array([-sin(yaw),cos(yaw),0.])
    roll=radians(s['roll'][side])
    U,V=cos(roll)*U+sin(roll)*V,cos(roll)*V-sin(roll)*U
    # Hirose EDC3-150229-11, enlarged a. Nominal 0.55 + half 0.30,
    # excluding solder lift. Closed latch extends 4.40 from PCB pad datum.
    centre=s['ribbon']['centre_height_mm']
    p=np.array([bx,-by,s['centre_z'][side]])+s["socket_offset"][side]*U+19.15*V-(cfg['ball_diameter'][side]/2+s['pcb_distance']+centre)*np.cross(U,V)
    w=s['ribbon']['width']/2
    pts=[p+np.array([-w,w])[:,None]*U]
    n=len(a)//4
    dist=0
    for i in range(n):
        t,ang,r,g=a[4*i:4*i+4]
        A=cos(t)*U+sin(t)*V
        B=cos(t)*V-sin(t)*U
        C=np.cross(A,B)
        ds=w*abs(np.tan(t))
        g+=ds
        p=p+g*V
        j=np.linspace(0,ang,steps+1)
        L=np.sign(ang)*r
        arc=L*(np.sin(j)[:,None]*B+(1-np.cos(j))[:,None]*C)
        # On a skew crease the ribbon advances along the cylinder axis
        # as well as around it. Without this term the last cross section
        # jumps axially, stretching the edges in the following straight.
        v=L*ang/cos(t)
        advance=(L*j*np.tan(t))[:,None]*A
        pts.extend((p+arc+advance)[:,None,:]+np.array([-w,w])[:,None]*A/cos(t))
        p=p+arc[-1]+v*sin(t)*A
        D=cos(ang)*B+sin(ang)*C
        U=cos(t)*A-sin(t)*D
        V=sin(t)*A+cos(t)*D
        p=p+ds*V
        dist+=v+g+ds
    target=np.array([s['j2_x'][side],-(s['j2_y'][side])+4.4,-1.6-centre])
    p=p+a[-1]*V
    pts.append(p+np.array([-w,w])[:,None]*U)
    return np.array(pts),np.r_[p-target,U-[1,0,0],V-[0,-1,0]],dist+a[-1]

def cable(side,cfg,profile=None,shift=(0,0,0),length_delta=0.):
    a=cfg['sensor']['bend_profiles'][side]
    if profile is not None:a=profile
    pts,e,l=sweep(side,a)
    # At both ends pin 1 is at -U. Boards contact opposite faces.
    assert np.allclose(pts[-1,1]-pts[-1,0], [cfg['sensor']['ribbon']['width'],0,0],atol=.006)
    assert abs(cfg['sensor']['free_length'][side]+2*cfg['sensor']['ribbon']['insertion_mm']-50.)<.001
    assert abs(length_delta)<=(.5 if side=='left' else 1.5)
    assert not length_delta or profile is not None
    e[:3]-=shift
    rule=cfg['sensor']['ribbon']
    assert max(abs(e))<.002 and abs(l-cfg['sensor']['free_length'][side]-length_delta)<.01
    assert min(a[2::4])>=rule['min_radius'] and min(a[3::4])>=0
    limit=exit_limit(side,rule,length_delta)
    assert a[3]>=limit and a[-1]>=main_exit_limit(side,rule)
    if side=='left':assert a[-1]<=main_exit_limit(side,rule)+.02
    # Both edges of this developable strip must have the specified length.
    # Chordal approximation slightly underestimates curved intervals.
    lengths=np.linalg.norm(np.diff(pts,axis=0),axis=2).sum(axis=0)
    assert max(abs(lengths-l))<.01 and abs(lengths[0]-lengths[1])<1e-6,(side,shift,lengths,l)
    tol=rule['allowance']
    # Conservative 0.32 mm thickness with 0.16 mm lateral allowance.
    parts=[]
    for u,v in zip(pts[:-1],pts[1:]):
        xyz=np.vstack((u,v))
        delta=np.array([[x,y,z] for x in (-tol,tol) for y in (-tol,tol) for z in (-tol,tol)])
        parts.append(M.hull_points((xyz[:,None]+delta).reshape(-1,3)))
    if profile is None:print(side,'FFC length',round(l,3),'max residual',round(max(abs(e)),6))
    # Check separated runs (allow 1.2 mm of local overlap at the folds).
    travel=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=2).min(axis=1))]
    bounds=np.array([p.bounding_box() for p in parts])
    for i,p in enumerate(parts):
        hits=np.logical_and(bounds[:,:3]<bounds[i,3:],bounds[:,3:]>bounds[i,:3]).all(axis=1)
        for j in np.flatnonzero(hits & (travel[:-1]>travel[i+1]+1.2)):
            assert (p^parts[j]).volume()<1e-6,(side,i,j)
    return M.batch_boolean(parts,OpType.Add)
