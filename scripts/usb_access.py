"""Mechanical USB fit only. Shapes are conservative and coaxial. No USB electrical approval."""
from pathlib import Path
from itertools import product
import sys
import numpy as np
import trimesh
from mechanics import box, M, save
from manifold3d import Mesh
from pcba_fit import merge,read,desk,dims,switch_under,link_hardware,components
from mcu_fit import location,USB_Z
root=Path(__file__).resolve().parents[1]
poses=list(product((-.35,0.,.35),repeat=3))

def collar():
    # Optional cable-mounted open yoke. Y=0 is the metal/overmould shoulder.
    # Nominal 12 x 6 x 16 boot, 0.20 adhesive per cheek, straight neck OD <=4.
    part=box(0,-23.6,-3.4,15.6,15.2,6.4)-box(0,-23.6,-2.3,5,16,7)
    for sign in [-1,1]:
        part+=box(sign*7,-9,-3.4,1.6,14.4,6.4)
        for y in [-28,-25,-22,-19]:
            part+=box(sign*7.98,y,-3.4,.44,1,6.4)
    assert len(part.decompose())==1
    return part

def save_grip():
    m=collar().translate((0,0,3.4)).to_mesh()
    f=root/'mechanical/usb-grip.stl'
    trimesh.Trimesh(m.vert_properties[:,:3],m.tri_verts).export(f)
    result=trimesh.load(f)
    assert result.is_volume and result.body_count==1
    return M(Mesh(result.vertices.astype('f'),result.faces.astype('uint32'))).translate((0,0,-3.4))

def surrounding(side):
    for p in components(side):
        if dims(p):
            w,d,h=dims(p)
            yield p.ref,box(p.x,p.y,-1.6-h,w,d,h)
        elif p.ref.startswith('SW'):yield p.ref,switch_under(p)
        elif p.ref.startswith('H'):yield p.ref,link_hardware(p.x,p.y)[2]
        elif p.ref.startswith('EC'):
            yield p.ref,merge([box(p.x+x,p.y+y,-3.8,w,h,2.2) for _,_,x,y,w,h,_,_ in p.pins])
        elif p.ref=='JB1':yield p.ref,box(p.x,p.y+3.81,-4.1,2.54,10.16,2.5)

def fit(side,shell,grip,straight=False):
    x,start=location(side)
    face=start-1.35
    depth=face+2.8
    # The tolerance box moves the two mating parts together. The intersection
    # with a long extrusion covers the complete axial extraction, not just the end.
    def cylinder(r,length):
        return M.cylinder(length,r,r,128).rotate((90,0,0)).translate((x,length-face,USB_Z))
    key=next(p for p in components(side) if p.ref=='J1')
    trrs=box(key.x,-17.15,-2.2,10,30,10)
    neighbours=dict(surrounding(side))
    local=shell^box(x,0,-21,55,48,30)
    if not straight:
        neighbours['TRRS']=trrs
        # A solid witness spanning the overlap of the recessed jack and USB-C.
        # z=-3.38 is the top of the round passage, jack throat starts at -0.65.
        web=box(key.x,-1.2,-3.379,11.98,.598,2.728)
        assert (web-shell).volume()<1e-5,side
        print(side,'divider >=2.728 mm at the root')
    # Normal projection onto the PCB, not a measure of reach at arbitrary angles.
    slab=box(x,4.5,-19,16,9,17.39)
    opening=slab.project()-(shell^slab).project()
    for name,obj in neighbours.items():
        if name=='TRRS': continue
        visible=(obj.project()^opening).area()
        if visible>.001:
            print(side,'visible footprint mm2',name,round(visible,2))
            assert side=='left' and name=='SW6' and visible<34.5
    print(side,'open projection over board mm2',round(opening.area(),2))
    cable=box(x,face-19,USB_Z-3,14,38,6)
    magnet=cylinder(4.35,38)
    # Include axial overlap and the complete suspension displacement in the desk frame.
    for body in (cable,magnet):
        clearance=min(desk(body.translate(t)).bounding_box()[2] for t in poses)
        assert clearance>1.2
        print(side,'desk clearance, no feet',round(clearance,3))
    handle=grip.translate((x,-face,USB_Z))
    assert abs((handle^cylinder(2.,37)).volume())<1e-6
    hood=box(x,face-8,USB_Z-3,12,16,6)
    assert abs((handle^hood).volume())<1e-6
    # Seated collar occupies the deepest position. Sweep each portion independently.
    tool=box(x,face-20,USB_Z-3.4,15.6,36.4,6.4)+box(x,face-27,USB_Z-3.4,16.4,18,6.4)
    # With the keyboard lifted, follow the underside of a short boot straight out.
    # The contact point is 0.90 mm inside the rear wall, on the boot, not its cable.
    for h in (4.,6.):
        tip=M.sphere(8,60).translate((x,1.90,USB_Z-h/2-8))
        sweep=M.batch_hull([tip,tip.translate((0,16,0))])
        gap=min(sweep.translate(t).min_gap(local,3) for t in poses)
        print(side,'boot height',h,'underhand clearance',round(gap,3))
        assert gap>.50 and face-16 < -1.90 < face
        if not straight:assert sweep.min_gap(trrs,4)>1
    # Lateral pinch on the grip or a 26 mm long plug. A pair of 11 mm round tips.
    for name,part in [('14x6',cable),('8.7',magnet),('grip',tool)]:
        gap=min(part.translate(t).min_gap(local,2) for t in poses)
        near=min((part.min_gap(obj,3),ref) for ref,obj in neighbours.items())
        print(side,'straight' if straight else 'split',name,'case',round(gap,3),'nearest',near)
        assert gap>.25 and near[0]>.25
    for mode,w,a in [('long',14,22),('grip',16.4,23.6)]:
        tips=merge([M.sphere(5.5,48).translate((x+i*(w/2+5.5),a-face,USB_Z)) for i in (-1,1)])
        fgap=min(tips.translate(t).min_gap(local,10) for t in poses)
        if not straight:fgap=min(fgap,tips.min_gap(trrs,10))
        print(mode,'finger clearance',round(fgap,3))
        assert fgap>.25
    print('nominal depth, worst exposed length 16,26,31.2',round(depth,2),np.round(np.array([16,26,31.2])-depth-.35,2))

if __name__=='__main__':
    assert abs(location('left')[1]-location('right')[1])<1e-6
    grip=save_grip()
    for side in ['left','right']:
        tray=desk(read(side,'tray'),True)
        fit(side,tray+read(side,'cover'),grip)
        # Crop the production underside, keeping the original print angle.
        x,_=location(side)
        coupon=tray^box(x,7,-20,32,21,28)
        save(desk(coupon).translate((-x,7,0)),side+'-port-test')
    sys.path.insert(0,str(root/'variants/straight/smooth'))
    from body import assembly
    combo=merge(assembly())
    for side,dx in [('left',0),('right',-147.8)]:
        fit(side,combo.translate((dx,0,0)),grip,True)
