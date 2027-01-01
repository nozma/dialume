"""Paired coupons from production meshes. +Y in layout coordinates points forward."""
from manifold3d import Mesh
import numpy as np
from mechanics import (M, out, cfg, layout, point, check, save, service, disk, shaft,
                       box, optics, test_slot, trimesh, sensor_cfg as sensor)

def read(side,name):
    m=trimesh.load(out/f'{side}-{name}.stl')
    assert m.body_count==1 and m.is_volume
    return M(Mesh(m.vertices.astype('f'),m.faces.astype('uint32')))

def desk(m,inverse=False):
    y=cfg['seat_y']
    z=cfg['floor']-cfg['seat_thickness']
    angle=cfg['tilt_deg']
    if inverse:
        return m.translate((0,y,0)).rotate((-angle,0,0)).translate((0,-y,z))
    return m.translate((0,y,-z)).rotate((angle,0,0)).translate((0,-y,0))

def trial(side):
    x,y=point(layout[side]['trackball'])
    r=cfg['ball_diameter'][side]/2
    z=sensor['centre_z'][side]
    crop=box(x,y-4,-20,2*r+44,2*r+20,42)
    lo=desk(read(side,'tray'),True)^crop
    hi=read(side,'cover')^crop
    # Exclude the thin remnant of the unrelated display rim.
    if side=='right':
        hi-=box(20,60,-20,14,70,42)
    top,bottom=hi,lo
    # Two locating pins and a third flat support. No fasteners in the cup.
    feet={'left':[(19.5,61),(79.5,60),(19.5,80)],
          'right':[(32,60),(96,60),(96,80)]}[side]
    for i,(u,v) in enumerate(feet):
        post=disk(u,v,-10.6,3.4,16.6)
        pad=disk(u,v,6,4,4.5)
        assert (post^lo).volume()>4 and (pad^hi).volume()>3,(side,i)
        check(post,hi,'post vs lid')
        check(pad,lo,'pad vs base')
        if i<2:
            post+=disk(u,v,6,1.5,2.5)
            bore=disk(u,v,5,1.65,14)
            if i==1:
                bore=M.batch_hull([bore.translate((dx,0,0)) for dx in (-.35,.35)])
            hi-=bore
            pad-=bore
        hi+=pad
        lo+=post
    check(lo,hi,'trial fit')
    # Entire centre volume (including all three sockets) is unmodified.
    keep=disk(x,y,-18,r+9,41)
    for a,b in ((top,hi),(bottom,lo)):
        assert (((a-b)+(b-a))^keep).volume()<1e-5
    module,lead=optics(side,r)
    entry=optics(side,r,0,True)
    at=(x,-y,cfg['floor'])
    check(lo,entry.translate(at),'sensor insertion')
    check(lo+hi,(module+lead).translate(at),'sensor fit')
    for lift in np.linspace(0,12,49):
        check(hi.translate((0,0,lift)),lo,'trial descent')
    ball=M.sphere(r+.10,112).translate((x,-y,z))
    mid=ball.translate((1.25 if side=='left' else -1.25,0,4))
    path=M.batch_hull([ball,mid])+M.batch_hull([mid,mid.translate((0,0,36))])
    check(path,lo+hi,'ball removal')
    for a,t in zip(sensor['az'][side],sensor['bearing_deg'][side]):
        def pose(m):
            return m.translate((r+2,0,0)).rotate((0,t,0)).rotate((0,0,a)).translate((x,-y,z))
        test_slot(lo if t>0 else hi,pose)
        travel=pose(service())
        for radius,length in [(2.08,2.22),(.75,6.22)]:
            part=pose(shaft(-7,0,0,radius,length))
            travel+=M.batch_hull([part,part.translate((0,0,40))])
        check(travel,lo+hi,'bearing access')
    for part,name in [(lo,'base'),(hi,'top')]:
        # Common desk coordinates preserve the assembly transform in a CAD viewer.
        m=desk(part).translate((-x,y,0))
        save(m,f'{side}-ball-trial-{name}')
        actual=read(side,'ball-trial-'+name)
        assert abs(actual.volume()-m.volume())<.01
    print(side,'three supports, ball path, lens fit and 49 lid positions OK')

if __name__=='__main__':
    for hand in ('left','right'):
        trial(hand)
