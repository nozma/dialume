from pathlib import Path
from manifold3d import Mesh
import numpy as np
from mechanics import (out,trimesh,M,point,layout,cfg,sensor_cfg,check,disk,optics,
                       test_slot,service,shaft,box,radians,sin,cos,save)
def read(s,f):
    q=trimesh.load(out/(s+'-'+f+'.stl'))
    assert q.is_volume and q.body_count==1
    return M(Mesh(q.vertices.astype('f'),q.faces.astype('uint32')))
for j,s in enumerate(('left','right')):
    bx,by=point(layout[s]['trackball'])
    r=cfg['ball_diameter'][s]/2
    zc=sensor_cfg['centre_z'][s]
    tray=read(s,'tray').translate((0,78,0)).rotate((-2,0,0)).translate((0,-78,-12.8))
    if j==0:
        for y in (28,62):
            for name,shape in [('tray',tray),('cover',read(s,'cover'))]:
                piece=(shape^box(-3,y,-25,13,16,50)).translate((4.6,y,0))
                if name=='tray':piece=piece.rotate((2,0,0))
                save(piece.translate((0,0,-piece.bounding_box()[2])),f'mount-{y}-{name}')
    check(tray,disk(bx,by,-22,[5.96,10.76][j],17),'ball aperture')
    for k in [-1,1]:
        plug=disk(bx,by+k*[10.8,14.65][j],-11.9,2.35,2)
        check(plug,plug-tray,'former counterbore')
    env,lead=optics(s,r,.25)
    obs=tray+read(s,'cover')+read(s,'plate')+(env+lead).translate((bx,-by,cfg['floor']))
    for a,t in zip(sensor_cfg['az'][s],sensor_cfg['bearing_deg'][s]):
        def pose(obj):
            return obj.translate((r+2,0,0)).rotate((0,t,0)).rotate((0,0,a)).translate((bx,-by,zc))
        test_slot(tray if t>0 else read(s,'cover'),pose)
        motion=pose(service())
        for radius,length in [(2.08,2.22),(.75,6.22)]:
            piece=pose(shaft(-7,0,0,radius,length))
            motion+=M.batch_hull([piece,piece.translate((0,0,40))])
        check(obs,motion,'mesh service')
        # A pair of thin curved tips approaching the sides of the race.
        for dy in [-1.09,1.09]:
            tip=box(-4,dy,-.34,6,.16,.68)
            check(tip,shaft(0,0,0,.75,6),'axle')
            jaw=pose(tip)
            stem=box(0,dy,0,.68,.16,32).rotate((0,0,a)).translate(((r-4.55)*cos(radians(t))*cos(radians(a))+bx,(r-4.55)*cos(radians(t))*sin(radians(a))-by,zc-(r-4.55)*sin(radians(t))-.12))
            shift=(-7*cos(radians(t))*cos(radians(a)),-7*cos(radians(t))*sin(radians(a)),7*sin(radians(t)))
            travel=M()
            for piece in (jaw,stem):
                travel+=M.batch_hull([piece,piece.translate(shift)])
                moved=piece.translate(shift)
                travel+=M.batch_hull([moved,moved.translate((0,0,40))])
            check(obs,travel,'tool clearance')
            print(s,a,dy,'tool overlap',round((obs^travel).volume(),4))
