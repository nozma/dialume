"""CAD review of both pockets. Run after mechanics.py with Mitsuba, Pillow, Shapely and mapbox-earcut."""
from pathlib import Path
from collections import defaultdict
from math import radians,cos,sin
import numpy as np
from PIL import Image
import mitsuba as mi
import trimesh as tm
from shapely.geometry import Polygon
from electronics import components,cfg,edge,point,layout,root
from ffc import sweep
mi.set_variant('llvm_ad_rgb')
T=mi.ScalarTransform4f
out=root/'work'/'optics'
out.mkdir(exist_ok=True,parents=True)
def render(side,closed):
    meshes=defaultdict(list)
    def add(c,m):meshes[c].append(m)
    def box(c,pos,dims):add(c,tm.creation.box(dims).apply_translation(pos))
    bx,by=point(layout[side]['trackball'])
    s=cfg['sensor']
    z=s['centre_z'][side]
    r=cfg['ball_diameter'][side]/2
    def orient(m):
        m.apply_transform(tm.transformations.rotation_matrix(radians(s['roll'][side]),[0,0,1]))
        m.apply_transform(tm.transformations.rotation_matrix(-radians(s['incline'][side]),[0,1,0]))
        m.apply_transform(tm.transformations.rotation_matrix(radians(s['yaw'][side]),[0,0,1]))
        return m.apply_translation([bx,-by,z])
    def block(c,x,y,d,w,l,h):
        add(c,orient(tm.creation.box((w,l,h)).apply_translation([x,y,-r-d])))
    board=tm.creation.extrude_polygon(Polygon(edge('sensor')[:-1]),1.6,engine='earcut')
    add('147d70',orient(board.apply_translation([-8,-6,-r-7.4])))
    block('213444',0,3.45,8.225,12.4,16.6,1.65)
    from lm18 import lens
    geom=lens().translate((0,0,-r)).to_mesh()
    add('85c8e7',orient(tm.Trimesh(geom.vert_properties[:,:3],geom.tri_verts)))
    block('f4f2e2',s['socket_offset'][side],16.05,8.5,8.6,5.9,2.2)
    block('303746',s['socket_offset'][side],19.25,8.5,5.9,.5,2.2)
    from sensor_fit import passives
    for _,u,v,w,d,h in passives():
        block('cf995b',u,v,7.4+h/2,w,d,h)
    for i in range(8):
        for x in (-5.35,5.35):block('c3c7ca',x,1.78*i-3.18+(.89 if x>0 else 0),5.65,.85,.85,.3)
    pts,_,_=sweep(side,s['bend_profiles'][side])
    for a,b in zip(pts,pts[1:]):
        corners=np.vstack((a,b))
        n=np.cross(a[1]-a[0],b[0]-a[0]);n=n*.1/np.linalg.norm(n)
        add('f3a22b',tm.convex.convex_hull(np.vstack((corners+n,corners-n))))
    box('f4f2e2',[s['j2_x'][side],-(s['j2_y'][side])+.95,-2.75],[8.6,5.9,2.3])
    box('303746',[s['j2_x'][side],-s['j2_y'][side]+4.15,-2.75],[5.9,.5,2.3])
    def stl(name):return tm.load(root/'mechanical'/(side+'-'+name+'.stl'))
    tray=stl('tray').apply_translation([0,cfg["seat_y"],0])
    tray.apply_transform(tm.transformations.rotation_matrix(radians(-cfg["tilt_deg"]),[1,0,0]))
    add('384b61',tray.apply_translation([0,-cfg["seat_y"],cfg["floor"]-cfg["seat_thickness"]]))
    if closed:
        for a,t in zip(s['az'][side][:2],s['bearing_deg'][side][:2]):
            a=radians(a)
            q=(r+2)*cos(radians(t))
            for rad,h in [(2,2),(.75,6)]:
                m=tm.creation.cylinder(rad,h,sections=40)
                for ang,ax in [(radians(90),[1,0,0]),(a,[0,0,1])]:m.apply_transform(tm.transformations.rotation_matrix(ang,ax))
                add('b9c3cf',m.apply_translation([bx+q*cos(a),-by+q*sin(a),z-(r+2)*sin(radians(t))]))
    span=74 if not closed else 67
    target=np.array([bx+(-21 if side=='left' else 14),-58,-3]) if not closed else np.array([bx+(6 if side=='right' else 0),-by+5,-2])
    v=([-0.58,-.67,1.25] if closed else [-.38,-.32,1.8])
    view=T.look_at(origin=target+np.array(v)*400,target=target,up=[0,1,0])
    scene={'type':'scene','integrator':{'type':'path','max_depth':4},'sensor':{'type':'orthographic','to_world':view @ T.scale([span/2]*3),'film':{'type':'hdrfilm','width':940,'height':720}},'sky':{'type':'constant','radiance':{'type':'rgb','value':[.72,.77,.82]}},'key':{'type':'directional','direction':[.3,-.25,-1],'irradiance':{'type':'rgb','value':[2,1.95,1.9]}}}
    for k,items in meshes.items():
        path=out/(k+'.ply')
        tm.util.concatenate(items).export(path)
        scene[k]={'type':'ply','filename':str(path),'face_normals':True,'bsdf':{'type':'diffuse','reflectance':{'type':'rgb','value':[(b/255)**2.2 for b in bytes.fromhex(k)]}}}
    pic=np.array(mi.render(mi.load_dict(scene),spp=20))
    image=Image.fromarray(np.uint8(np.clip(pic,0,1)**(1/2.2)*255))
    image.save(out/f'{side}-{closed}.png')
    if not closed:
        image.save(root/'images'/'rev1'/f'{side}-ffc.png')
for closed in (False,True):
    for side in ('left','right'):render(side,closed)
