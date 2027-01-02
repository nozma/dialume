"""Check the delivered STL independently of mesh construction."""
from pathlib import Path
import numpy as np
import trimesh as tm
from manifold3d import Manifold as M,Mesh
from itertools import product
from ball_trial import desk, cfg
base=Path(__file__).resolve().parent
smooth=base.parent/'smooth'
def read(p):
    t=tm.load(p)
    assert t.is_volume and t.is_watertight and t.body_count==1,p
    return M(Mesh(t.vertices.astype('f'),t.faces.astype('uint32')))
c=133.275
for n,height,ys,key_z in [
        ('tray',0,(10.5,44,75),6.5),
        ('cover',5,(19.5,51,70),8)]:
    p=smooth/('smooth-'+n+'.stl')
    old=read(p)
    if n=='cover':
        old=desk(old,True)
    pieces=[]
    for i,ref in enumerate(['L','R']):
        part=read(base/'STL'/(n+'-'+ref+'.stl'))
        # Restore Y from the unchanged front/back contour of each half.
        bounds=old.split_by_plane((1,0,0),c)[1-i].bounding_box()
        a=part.bounding_box()
        assert np.allclose(np.array(a[3:])-a[:3],np.array(bounds[3:])-bounds[:3],atol=.0001)
        dy=bounds[1]-a[1]
        pieces.append(part.translate((c-(a[3] if i==0 else a[0]),dy,height)))
    assert abs((pieces[0]^pieces[1]).volume())<.001
    restored=pieces[0]+pieces[1]
    extra=(restored-old).volume()
    print(n,'extra vol',round(extra,5))
    assert abs(extra)<.3
    # Only the six isolated internal pockets should remove appreciable volume.
    removed=old-restored
    cavities=[obj for obj in removed.decompose() if obj.volume()>1]
    print('voids',len(cavities),[round(q.volume(),3) for q in cavities])
    assert len(cavities)==3
    for y in ys:
        ty=-y
        if n=='tray':
            angle=np.deg2rad(cfg['tilt_deg'])
            ty=((-y+cfg['seat_y'])-key_z*np.sin(angle))/np.cos(angle)-cfg['seat_y']
        pin=read(base/'STL/single'/(n+'-key.stl'))
        pin=pin.translate((c,ty,key_z-pin.bounding_box()[5]/2))
        for j,part in enumerate(pieces):
            assert pin.min_gap(part,.3)>.16
            for depth in np.arange(0,6.01,.25):
                assert abs((part^pin.translate(((-1 if j else 1)*depth,0,0))).volume())<.00001
    print(n,'fit and insertion OK')
