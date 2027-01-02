"""Check both USB paths and bridge travel in the actual straight shell meshes."""
import sys
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parents[2]/'scripts'))
import electronics
from pcba_fit import dims
def parts(s):return {p.ref:p for p in electronics.components(s)}
from link import outline,A,B,ys
from pathlib import Path
from itertools import product
from manifold3d import Manifold as M,CrossSection as CS,Mesh
from ball_trial import desk
from mechanics import box,disk,cfg
from functools import lru_cache
import numpy as np
import trimesh as tm
def linkfit(tray,lid):
    pcb=CS([(x,-y) for x,y in outline[::-1]]).extrude(.8).translate((0,0,-4.9))
    assert abs(pcb.volume())>100
    region=box(137,18,-16,42,19,46)
    tr=tray^region
    roof=lid^region
    link=pcb
    for x in [A,B]:
        link+=box(x,17.81,-4.1,2,10.16,2.5)
        for y in ys:link+=disk(x,y,-7.1,.49,8.5)
    poses=list(product([-.35,0,.35],repeat=3))
    print('link gap',min(link.translate(t).min_gap(tr+roof,4) for t in poses))
    print('sweep',min(link.translate((dx,dy,dz)).min_gap(tr,4) for dx,dy in product([-.35,0,.35],repeat=2) for dz in [0.,1,2,3,4,5,6,7,8,9,10,12,15,20]))
    print('overlap', (link^tr).volume(),(link^tr).bounding_box())
    for i,s in enumerate(('left','right')):
        u=parts(s)['U1']
        plug=box(u.x+i*147.8,u.y-32.86,-11.4,14,30,6)
        port=box(u.x+i*147.8,1,-14,23,16,27)^(tray+lid)
        print(s,'USB',min(plug.translate(t).min_gap(port,3) for t in poses))
        for r,p in parts(s).items():
            if not dims(p):continue
            w,d,h=dims(p)
            gap=link.min_gap(box(p.x+147.8*i,p.y,-1.6-h,w,d,h),1.6)
            if gap<1.2:print('link vs SMD',s,r,gap)
            assert gap>.19
    assert min(link.translate(t).min_gap(tr+roof,4) for t in poses)>.19

def read(part):
    m=tm.load(home.parent/'smooth'/('smooth-'+part+'.stl'))
    assert m.is_volume and m.body_count==1
    return desk(M(Mesh(np.array(m.vertices,dtype=np.float32),np.array(m.faces,dtype=np.uint32))),True)
if __name__=='__main__':
    linkfit(read('tray'),read('cover'))
