"""Render the actual split solids with separate keys. Run in the study directory."""
import collections,math,sys,textwrap,tempfile
import numpy as np,trimesh as tm
import mitsuba as mi
from PIL import Image
from electronics import root
from split import *
mi.set_variant('llvm_ad_rgb')
T=mi.ScalarTransform4f
palette={'tray':'EDEFF1','lid':'F1F3F5','keypiece':'fa941c','floor':'BAC4C9'}
def rgb(k):
    return {'type':'rgb','value':[(v/255)**2.2 for v in bytes.fromhex(palette[k])]}
if __name__=='__main__':
    items=[]
    for name,solid in zip(('tray','cover'),assembly()):
        a,b,keys=pair(name,solid)
        for part,side in [(a,-1),(b,1)]+[(k,0) for k in keys]:
            items.append((name,side,mesh(part)))
    code=(root/'scripts/appearance.py').read_text()
    render=textwrap.dedent(code[code.index('    view=T.look_at'):code.index("    if name in ('ramp','mount','wiring','touch','angle'")])
    render=render.replace('spp=10','spp=18').replace('if name not in [','if not close and name not in [')
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        for name in ('assembly','detail'):
            close=name=='detail'
            direction=(.68,-.9,.67) if close else (.09,-.68,1.66)
            meshes=collections.defaultdict(list)
            span,w,h=(118,1460,1096) if close else (366,1880,1304)
            target=np.array([0.,0.,7. if close else -8.])
            for n,side,part in items:
                if close and n=='cover':continue
                obj=part.copy()
                y0=(0 if close else (58 if n=='cover' else -53))
                z0=(-14.2 if not close else 0)-(5 if n=='cover' else 0)
                obj.apply_translation((-C+side*(16 if close else 14),44+y0,z0))
                meshes['keypiece' if not side else ('lid' if n=='cover' else 'tray')].append(obj)
            exec(render)
            for suffix in ('.png','-small.png'):
                (out/(name+suffix)).replace(OUT/(name+suffix))
