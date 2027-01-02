"""Split the continuous Dialume case. Lengths in mm. No writes to the source model."""
from pathlib import Path
from itertools import product
from math import hypot
import hashlib
import numpy as np
import trimesh as tm
from manifold3d import Manifold as M, CrossSection as CS, Mesh
from body import assembly,C,desk,cfg
OUT=Path(__file__).resolve().parent
STL=OUT/'STL'
positions={'tray':(10.5,44,75),'cover':(19.5,51,70)}
h={'tray':4.,'cover':1.6}
width={'tray':6.,'cover':4.8}
length={'tray':10.,'cover':8.}
def translate(m,v):return m.translate(tuple(v))
def box(x,y,z,w,d,t):return M.cube((w,d,t),True).translate((x,y,z))
def profile(name,clearance=0):
    # Horizontal short bridge on top, tapered shoulders. Flat bottom prints on bed.
    half=width[name]/2+clearance
    height=h[name]/2+clearance
    r=1.7 if name=='tray' else .45
    pts=[(-half,-height),(half,-height),(half,height-r),(half-r,height),(-half+r,height),(-half,height-r)]
    return CS([pts])
def key(name,pocket=False,shrink=0):
    depth=length[name]+(.60 if pocket else 0)
    cross=profile(name,.2 if pocket else -shrink)
    # Start profile coordinates Y,Z and extrude along X.
    return cross.extrude(depth).rotate((90,0,90)).translate((-depth/2,0,0))
def anchor(name,y):
    if name=='cover':return np.array([C,-y,8.])
    # Orient tray sockets horizontally in the print frame.
    z=6.5
    a=np.deg2rad(cfg['tilt_deg'])
    return np.array([C,(cfg['seat_y']-y)/np.cos(a)-cfg['seat_y']-z*np.tan(a),z])
def cut(m):
    return m.split_by_plane((1,0,0),C)[::-1]
def mesh(m):
    a=m.to_mesh()
    return tm.Trimesh(a.vert_properties[:,:3],a.tri_verts)
def write(name,m,count=1):
    geo=mesh(m)
    assert geo.is_volume and geo.body_count==count,(name,geo.is_volume,geo.body_count)
    lo,hi=geo.bounds
    geo.apply_translation([-(hi[0]+lo[0])/2,-(hi[1]+lo[1])/2,-lo[2]])
    assert max(geo.extents[:2])+12<180 and geo.extents[2]<180
    p=STL/(name+'.stl')
    p.parent.mkdir(parents=True,exist_ok=True)
    geo.export(p)
    check=tm.load(p)
    print(name,check.extents.round(3),check.body_count,flush=True)
    assert check.is_volume and check.is_watertight and check.body_count==count,(name,check.euler_number)
    assert abs(check.volume-geo.volume)<.06
def pair(name,whole):
    # Flat bottom of tray parallel to print bed. Underside of cover supports parallel to print bed.
    body=desk(whole) if name=='tray' else whole
    slots=M()
    keys=[]
    for y in positions[name]:
        v=anchor(name,y)
        slot=translate(key(name,True),v)
        piece=translate(key(name),v)
        assert abs((slot-body).volume())<1e-5,(name,y,'pocket escapes')
        # Lower bound for residual material at each hidden mortise.
        def enlarged(r):return slot.minkowski_sum(M.sphere(r,24))
        l,r=0.,4.
        for _ in range(10):
            mid=(l+r)/2
            if (enlarged(mid)-body).volume()>1e-6:r=mid
            else:l=mid
        print(name,y,'wall approx',round(l,3))
        assert l>=1.19
        assert abs((piece-slot).volume())<1e-6
        slots+=slot
        keys.append(piece)
    mortised=body-slots
    # The input is a float32 STL. Bound Boolean remeshing error separately
    # from the split and recheck the six pockets on the exported meshes.
    assert abs(mortised.volume()+slots.volume()-body.volume())<.01
    left,right=cut(mortised)
    assert abs(left.volume()+right.volume()-mortised.volume())<1e-3
    assert abs((left^right).volume())<1e-5
    keys=tuple(keys)
    for k in keys:
        assert k.min_gap(left+right,.5)>.12
    return left,right,keys
def coupon(name):
    # Same socket and print height relative to the bed as the full case.
    z=6.5 if name=='tray' else 3
    w=9 if name=='tray' else 7
    thick=12 if name=='tray' else 5
    body=box(0,0,thick/2,w*2,12,thick)-key(name,True).translate((0,0,z))
    a,b=body.split_by_plane((1,0,0),0)
    return a.translate((3,0,0))+b.translate((-3,0,0))+key(name).translate((0,13,h[name]/2))
def generate():
    pairs={}
    for name,m in zip(('tray','cover'),assembly()):
        a,b,keys=pair(name,m)
        pairs[name]=(a,b,keys)
        for side,piece in zip(('L','R'),[a,b]):
            write(name+'-'+side,piece)
        write('single/'+name+'-key',key(name))
        write('single/'+name+'-looser',key(name,shrink=.1))
    set6=M()
    for i in range(3):
        for j,name in enumerate(('tray','cover')):
            set6+=key(name).translate(((i-1)*16,j*13,h[name]*.5))
    write('keys-3plus3',set6,6)
    write('fit-test',coupon('tray')+coupon('cover').translate((33,0,0)),6)
    return pairs
if __name__=='__main__':generate()
