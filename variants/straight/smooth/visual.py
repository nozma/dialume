"""Run with PYTHONPATH set to the project scripts directory, from the study directory."""
from pathlib import Path
import electronics
from collections import defaultdict
from math import sin,cos,radians
from shapely.geometry import Polygon
from shapely import affinity
from shapely.ops import unary_union
import numpy as np, trimesh as tm
import sys
def pose(i,a,g=0.55):
    sign=(-1,1)[i]
    return tm.transformations.translation_matrix((sign*g/2,0,0)) @ tm.transformations.rotation_matrix(radians(sign*a),(0,0,1)) @ tm.transformations.translation_matrix(((-133,14.25)[i],-2.8,0))
def deskpose():
    cfg=electronics.cfg
    y=cfg['seat_y']
    return (tm.transformations.translation_matrix((0,-y,0)) @
            tm.transformations.rotation_matrix(radians(cfg['tilt_deg']),(1,0,0)) @
            tm.transformations.translation_matrix((0,y,cfg['seat_thickness']-cfg['floor'])))
def point3(i,a,x,y,z):
    return (pose(i,a)@deskpose()@[x,-y,z,1])[:3]
if __name__=='__main__':
    code=(electronics.root/'scripts/appearance.py').read_text()
    code=code.replace("out=root/'work'/'views'","out=Path('render-work')").replace("if p.ref=='J1':","if False:")
    base=code[:code.index("for name in sys.argv")]
    exec(base)
    import tempfile
    scratch=tempfile.TemporaryDirectory(dir=out)
    out=Path(scratch.name)
    name="top"
    meshes=defaultdict(list)
    for s in ['left','right']:make(s,0)
    saved=items3[:]
    for side in ['left','right']:
        for group in ['Base','Cover','MCU','Caps','Ball','Electronics']:
            geo=[m for ss,g,c,m in saved if ss==side and group==g]
            if geo:print(side,group,tm.util.concatenate(geo).bounds.round(2).tolist(),flush=True)
    render=code[code.index('    view=T.look_at'):code.index("    if name in ('ramp','mount','wiring','touch','angle'")]
    import textwrap
    from body import joined,top
    from ball_trial import desk
    current=desk(joined()).to_mesh()
    tray=tm.Trimesh(current.vert_properties[:,:3],current.tri_verts).apply_translation((-133.275,-2.8,0))
    current=desk(top()).to_mesh()
    lid=tm.Trimesh(current.vert_properties[:,:3],current.tri_verts).apply_translation((-133.275,-2.8,0))
    for arg in ['0','3D','Close','Front','Rear']:
        a=0;name='smooth'+arg
        meshes=defaultdict(list)
        for ss,g,c,m in saved:
            if g=='Base' or (g=='Cover' and c=='lid'):continue
            i=int(ss=='right')
            m=m.copy().apply_transform(pose(i,a)@deskpose())
            meshes[c].append(m)
        meshes['case'].append(tray.copy())
        meshes['lid'].append(lid.copy())
        dims=tm.util.concatenate(sum(meshes.values(),[])).bounds
        print(a,dims.round(2),flush=True)
        w,h=1728,856
        span=320
        direction=(0,0,1) if arg=="0" else (.24,-1,1.35)
        target=dims.mean(axis=0)
        if arg=='Close':span=113;direction=(.49,-1,.94);target=np.array([0,-44,18])
        if arg=='Front':span=100;direction=(.08,-1,.21);target=np.array([0,-72,17])
        if arg=='Rear':span=100;direction=(.07,1,.18);target=np.array([0,-15,18])
        correction=tm.transformations.translation_matrix((0,0,-14.2))
        for obj in sum(meshes.values(),[]):obj.apply_transform(correction)
        target[2]-=14.2
        exec(textwrap.dedent(render).replace('spp=10','spp=20'))
        (out/(name+'-small.png')).replace(Path('render-work')/(name+'-small.png'))
    scratch.cleanup()
