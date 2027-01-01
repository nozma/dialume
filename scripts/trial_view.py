"""Exploded trial parts from the exported STL meshes and bearing axes."""
import numpy as np
import trimesh
import mitsuba as mi
from PIL import Image
from ball_trial import desk, read, sensor, cfg, layout, point, shaft, out, M
from mechanics import optics

mi.set_variant('llvm_ad_rgb')
T=mi.ScalarTransform4f
folder=out.parent/'work'/'trial'
folder.mkdir(parents=True,exist_ok=True)
target=np.array([0,1,24])
view=T.look_at(origin=target+[40,-450,290],target=target,up=[0,0,1])
scene={'type':'scene','integrator':{'type':'path','max_depth':5},
       'sensor':{'type':'orthographic','to_world':view @ T.scale([93]*3),'far_clip':3000,
                 'film':{'type':'hdrfilm','width':1600,'height':832}},
       'sky':{'type':'constant','radiance':.64},
       'key':{'type':'directional','direction':[.5,.3,-1],'irradiance':{'type':'rgb','value':[2,1.9,1.7]}}}

def add(name,obj,color):
    mesh=obj.to_mesh()
    path=folder/(name+'.ply')
    trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts).export(path)
    scene[name]={'type':'ply','face_normals':True,'filename':str(path),'bsdf':{'type':'diffuse',
                 'reflectance':{'type':'rgb','value':color}}}

for side,dx in [('left',-44),('right',40)]:
    x,y=point(layout[side]['trackball'])
    r=cfg['ball_diameter'][side]/2
    z=sensor['centre_z'][side]
    def place(m,dz=0):
        return desk(m).translate((dx-x,y,dz))
    add(side+'tray',read(side,'ball-trial-base').translate((dx,0,0)),[.073,.157,.226])
    add(side+'lid',read(side,'ball-trial-top').translate((dx,0,29)),[.18,.43,.46])
    unit=optics(side,r)[0].translate((x,-y,cfg['floor']))
    add(side+'sensor',place(unit),[.11,.43,.30])
    for i,(angle,pitch) in enumerate(zip(sensor['az'][side],sensor['bearing_deg'][side])):
        race=shaft(0,0,0,2,2)+shaft(0,0,0,.75,6)
        m=race.translate((r+2,0,0)).rotate((0,pitch,0)).rotate((0,0,angle)).translate((x,-y,z))
        add(side+str(i),place(m,29 if pitch<0 else 0),[.95,.52,.10])
add('floor',M.cube([1500,1500,1],True).translate((0,0,-.6)),[.76,.82,.88])
im=np.array(mi.render(mi.load_dict(scene),spp=18))
Image.fromarray(np.uint8(np.clip(im,0,1)**(1/2.2)*255)).resize((1200,624),Image.Resampling.LANCZOS).save(out.parent/'images'/'ball-trial.png')
