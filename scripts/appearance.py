"""Orthographic review renders. Uses STL and PCB pad coordinates. No image assets."""
import sys, math, collections
import numpy as np
import trimesh as tm
from shapely.geometry import Polygon
import mitsuba as mi
from PIL import Image
from electronics import rotate_xy,is_sensor_supply,supply_body,root,cfg,layout,components,edge,point

mi.set_variant('llvm_ad_rgb')
T=mi.ScalarTransform4f
out=root/'work'/'views'
out.mkdir(exist_ok=True,parents=True)
(root/'images').mkdir(exist_ok=True)
palette=dict(spark='B62433',film='9EB453',blue='238BEA',yellow='FFDD28',battery='FF8354',spacer='D9A343',fastener='C1CEDB',case='EDEFF1',lid='F1F3F5',rail='34495C',plate='7C9199',pcb='135651',cap='F2ECDC',alt='9EBCBD',metal='BAC4CA',gold='E6B461',black='141E29',board='28323B',ball='FAFAFA',screen='091A23',pixel='64F6EA',rubber='D99A4F',floor='BAC4C9')
def rgb(key):
    return {'type':'rgb','value':[(v/255)**2.2 for v in bytes.fromhex(palette[key])]}
def rounded_cap():
    rings=[]
    for z,half,r in [(0,8.95,1.4),(.55,9,1.4),(9.6,7.3,1.9),(10.3,6.9,1.75),(10.65,6.3,1.5)]:
        for i in range(4):
            for j in range(7):
                a=(i+j/6)*math.pi/2
                rings.append([(1 if i in [0,3] else -1)*(half-r)+r*math.cos(a),
                              (1 if i<2 else -1)*(half-r)+r*math.sin(a),z])
    return tm.convex.convex_hull(np.array(rings))
key=rounded_cap()
low_key=key.copy()
low_key.apply_scale([1,1,layout['thumb_switch']['preview_cap_height_mm']/10.65])
from math import radians

from collections import defaultdict
def optical(side):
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
        m.apply_transform(tm.transformations.rotation_matrix(radians(s["yaw"][side]),[0,0,1]))
        return m.apply_translation([bx,-by,z])
    def block(c,x,y,d,w,l,h):
        add(c,orient(tm.creation.box((w,l,h)).apply_translation([x,y,-r-d])))
    board=tm.creation.extrude_polygon(Polygon(edge('sensor')[:-1]),1.6,engine='earcut')
    add('147d70',orient(board.apply_translation([-8,-6,-r-7.4])))
    block('213444',0,3.45,8.225,12.4,16.6,1.65)
    from lm18 import lens
    geom=lens().translate((0,0,-r)).to_mesh()
    add('85c8e7',orient(tm.Trimesh(geom.vert_properties[:,:3],geom.tri_verts)))
    block('f4f2e2',s['socket_offset'][side],15.7,8.5,8.6,5.9,2.2)
    block('303746',s['socket_offset'][side],18.9,8.5,5.9,.5,2.2)
    from sensor_fit import passives
    for _,u,v,w,d,h in passives():
        block('cf995b',u,v,5.8-h/2,w,d,h)
    for i in range(8):
        for x in (-5.35,5.35):block('c3c7ca',x,1.78*i-3.18+(.89 if x>0 else 0),5.65,.85,.85,.3)
    from ffc import cable
    flex=cable(side,cfg).to_mesh()
    add('f3a22b',tm.Trimesh(flex.vert_properties[:,:3],flex.tri_verts,process=False))
    return meshes
items3=[]
def make(side,offset,explode=False):
    group='Base'

    data=layout[side]
    parts=components(side)
    def put(m,c,x=0,y=0,z=0):
        if side=='right' and group=='Display':
            x+=data['display']['carrier_center_mm'][0]-4
            z+=data['display']['screen_center_mm'][2]-15.5
        m.apply_translation([offset+x,-y,z])
        meshes[c].append(m)
        items3.append((side,group,c,m))
    def box(c,x,y,z,w,d,h):
        put(tm.creation.box([w,d,h]),c,x,y,z+h/2)
    def cyl(c,x,y,z,r,h,axis=0):
        m=tm.creation.cylinder(r,h,sections=64)
        if axis:m.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[1,0,0]))
        put(m,c,x,y,z+h/2 if not axis else z)
    def pt(v):return [q+u*cfg['pitch'] for q,u in zip(cfg['origin'],v)]
    for f,c in [('tray','case'),('trim','case'),('cover','lid'),('plate','plate')]:
        group={'tray':'Base','plate':'Plate','trim':'Cover','cover':'Cover'}[f]
        m=tm.load(root/'mechanical'/(side+'-'+f+'.stl'))
        if f=='tray':
            m.apply_translation([0,cfg['seat_y'],0])
            m.apply_transform(tm.transformations.rotation_matrix(-math.radians(cfg['tilt_deg']),[1,0,0]))
            m.apply_translation([0,-cfg['seat_y'],cfg['floor']-cfg['seat_thickness']])
        if f=='trim':
            xs=[pt(k)[0] for k in data['thumb_keys']]
            m.apply_translation([(min(xs)+max(xs))/2,-88-(22 if explode else 0),-1.2])
        m.face_attributes.clear()
        x,y=0,0
        lift=dict(tray=-45,trim=40,plate=30,cover=51)[f] if explode else 0
        put(m,c,x,y,lift)
    pcb_outline=Polygon([(x,-y) for x,y in edge(side)])
    if side=='right':
        from mechanics import link_hardware,box as block
        from shapely.geometry import Point
        j3=cfg['display']['contact']
        for y in j3['y_mm']:
            pcb_outline-=Point(j3['x_mm'],-y).buffer(j3['drill_mm']/2)
        group='Spacer'
        spec=cfg['right_spacers']
        for x,y in spec['xy_mm'].values():
            pcb_outline-=Point(x,-y).buffer(spec['bore_mm']/2)
            spacer,top,base=link_hardware(x,y)
            # Indicate the two drive recesses. Use full heads for clearance checks.
            for z in (5.16,-2.7):
                tool=block(x,y,z,1.95,.35,.42)+block(x,y,z,.35,1.95,.42)
                if z>0:top-=tool
                else:base-=tool
            for part,color in ((spacer,'spacer'),(top+base,'fastener')):
                mesh=part.to_mesh()
                put(tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts),color)
    from shapely.geometry import Point
    for p in parts:
        if p.ref.startswith('L'):
            from shapely.geometry import box as aperture
            a,b=(1.75,1.95) if p.value.endswith('-90') else (1.95,1.75)
            pcb_outline-=aperture(p.x-a+.4,-p.y-b+.4,p.x+a-.4,-p.y+b-.4).buffer(.4)
        if p.ref=='J3' or p.ref.startswith('H'):continue
        for _,_,dx,dy,w,h,d,_ in p.pins:
            if d:pcb_outline-=Point(p.x+dx,-p.y-dy).buffer(d/2,quad_segs=12)
    group='Electronics'
    put(tm.creation.extrude_polygon(pcb_outline,1.6,engine='earcut'),'pcb',0,0,-1.6)
    group='Guide'
    guide=tm.load(root/'mechanical'/f'{side}-glp-guide.stl')
    put(guide,'rail',0,0,15 if explode else 0)
    thumbs={tuple(pt(k)) for k in data['thumb_keys']}
    for p in parts:
        group='Electronics'
        x,y=p.x,p.y
        for num,n,a,b,w,h,d,label in p.pins:
            if num:
                if p.ref in ('J3','JB1'):
                    for z in (0,-1.6):
                        put(tm.creation.annulus(d/2,w/2,.04),'gold',x+a,y+b,z)
                elif d:cyl('gold',x+a,y+b,0,w/2,.08)
                else:box('metal',x+a,y+b,0 if p.ref=='J1' else -1.7,w,h,.1)
        if p.ref.startswith('L'):
            group='RGB'
            u,v=(2.8,3.2) if p.value.endswith('-90') else (3.2,2.8)
            box('cap',x,y,-2.54,u,v,1.68)
            cyl('pixel',x,y,-.86,1,.1)
            for num,n,a,b,w,h,d,label in p.pins:
                # OPSCO leads span 5.88 mm across 3.20 mm, 1.50 mm row pitch.
                tx=a if u<v else math.copysign(2.27,a)
                ty=math.copysign(2.27,b) if u<v else b
                box('gold' if num=='1' else 'metal',x+tx,y+ty,-1.87,*((.68,1.34) if u<v else (1.34,.68)),.17)
            continue
        if p.ref.startswith('SW'):
            group='Pins'
            assert p.value=='MX-HS-0'
            ang=0
            contour=[(-6.1,-4.85),(-5.85,-5.8),(-5.2,-6.52),(-4.15,-6.76),(4.25,-6.76),(4.8,-6.25),(4.8,-3.2),(4.3,-2.7),(-.5,-2.7),(-1.25,-2.45),(-2.05,-1.36),(-2.76,-.9),(-5.66,-.9),(-6.1,-1.35)]
            poly=Polygon([(a,-b) for a,b in [rotate_xy(i,j,ang) for i,j in contour]])
            palette['purple']='903BB4'
            for _,_,u,v,w,h,d,_ in p.pins:
                if d==3:
                    poly-=Point(u,-v).buffer(1.05,quad_segs=12)
                    cyl('gold',x+u,y+v,-3.43,1,1.79)
                elif not d:box('metal',x+u,y+v,-3.12,w*.87,h*.75,1.4)
            put(tm.creation.extrude_polygon(poly,1.85,engine='earcut'),'purple',x,y,-3.55)
            for number,_,u,v,w,h,d,label in p.pins:
                if not d or d==3:continue
                # Omit the plastic feet only at sites designated for three-pin MX.
                if p.ref in cfg['three_pin_mx'][side] and abs(u)==5.08:continue
                depth=3.4
                cyl('black',x+u,y+v,-depth,d/2,depth-1.6)
            group='Switches'
            low=(x,y) in thumbs
            if low:
                box('black',x,y,0,14,14,2.5)
                box('black',x,y,2.5,14.6,14.6,3.1)
                cyl('metal',x,y,5.6,2.85,3.1)
            else:box('black',x,y,.1,13.9,13.9,6)
            group='Caps'
            put((low_key if low else key).copy(),'alt' if low or x==114.25 else 'cap',
                x,y,(8.7 if low else 9.35)+(71 if explode else 0))
        if p.ref=='U1':
            from mcu_fit import boxes,location
            ox,oy=location(side)
            assert abs(x-ox)<.001 and abs(y-oy-16.51)<.001
            from shapely.geometry import Point
            lift=-16 if explode else 0
            for item,c,u,v,z,w,d,h in boxes(side):
                group='Insulation' if item=='Film' else 'MCU'
                box(c,u,v,z+lift,w,d,h)
            group='MCU'
            for num,n,a,b,w,h,d,label in p.pins:
                cyl('gold',x+a,y+b,lift-7.08,.76,.38)
        if p.ref=='J1':
            box('black',x,y,0,6.6,13,5.6)
            cyl('board',x,-1.125,2.8,2.65,2.05,1)
            cyl('screen',x,-2.16,2.8,1.8,.08,1)
        if p.ref.startswith('JP'):
            for a in [-1.27,1.27]:
                box('black',x+a,y,-3.6,2.5,2.5,2)
                box('gold',x+a,y,-8,.55,.55,4.4)
                cyl('metal',x+a,y,0,.925,1)
            # Optional shunt envelope only. Isolate both links at bring-up.
            group='Jumper'
            height=7 if side=='left' and p.ref=='JP1' else 8
            box('board',x,y,-1.6-height,5.4,2.8,height-2.05)
        if p.ref=='J2':
            group='Sensor'
            box('black',x,y-.95,-3.9,8.6,5.9,2.3)
            box('rail',x,y-4.15,-3.9,5.9,.5,2.3)
        if is_sensor_supply(p.ref):
            group='Supply'
            w,d,h=supply_body(p.ref)
            box('gold' if p.ref.startswith('C') else 'black',x,y,-1.6-h,w,d,h)
            continue
        from pcba_fit import dims
        if dims(p) and p.ref!='R20':
            w,d,h=dims(p)
            if p.ref.startswith('D'):group='Pins'
            box('gold' if p.ref.startswith('C') else 'black',x,y,-1.60-h,w,d,h)
            if p.value=='1N4148W-90' or p.ref=='C39':
                box('metal',x,y+p.pins[0][3]*.70,-1.68-h,w,.36,.08)
            elif p.value=='1N4148W':
                box('metal',x+p.pins[0][2]*.70,y,-1.68-h,.36,d,.08)
    for encoder in (p for p in parts if p.ref.startswith('EC')):
        x,y=encoder.x,encoder.y
        group='Electronics'
        box('metal',x,y,0,13.4,12.4,6)
        for _,_,a,b,w,h,d,_ in encoder.pins:
            cyl('metal',x+a,y+b,-3.8,.4 if d<2 else .95,2.2)
        cyl('metal',x,y,6,3,16.5)
        z=10+(70 if explode else 0)
        group='Caps'
        cyl('black',x,y,z,7.6,14)
        cyl('rail',x,y,z+14,7.25,.4)
        box('gold',x,y-4.7,z+14.41,.9,4,.1)
    group='Electronics'
    if side=='right':
        from shapely.geometry import box as outline
        from display_leads import parts as j3_parts
        male,female,plugs,barrels,seat_strip=j3_parts()
        for group,solid,c in (('Leads',male,'board'),('Socket',female,'black'),
                              ('Leads',plugs,'gold'),('Socket',barrels,'metal'),
                              ('Seat',seat_strip,'alt')):
            path=solid.to_mesh()
            put(tm.Trimesh(path.vert_properties[:,:3],path.tri_verts),c)
        from display_mount import hardware,block,posts,battery_envelope
        rings,screws,brass=hardware(data['display']['plate_mount'])
        for x,y in data['display']['plate_mount']['screw_xy_mm']:
            for z in (11.48,3.16):
                screws-=block(x-.86,x+.86,y-.16,y+.16,z,z+.16)
                screws-=block(x-.16,x+.16,y-.86,y+.86,z,z+.16)
        for item,c,group in ((battery_envelope(data['display']),'battery','Battery'),
                             (posts(data['display']['plate_mount']),'plate','Retainer'),
                             (rings,'alt','Retainer'),(brass,'gold','RetainerScrews'),
                             (screws,'metal','RetainerScrews')):
            mesh=item.to_mesh()
            put(tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts),c)
        group='Display'
        def slab(c,x,y,z,w,h,d,r):
            shape=outline(-w/2+r,-h/2+r,w/2-r,h/2-r).buffer(r)
            put(tm.creation.extrude_polygon(shape,d,engine="earcut"),c,x,y,z)
        pcb_shape=outline(-6,-22.5,14,22.5).buffer(2.5)
        from shapely.geometry import Point
        for y in j3['y_mm']:
            pcb_shape-=Point(-7,27-y).buffer(.45)
        for u in (-6,14):
            for v in (0,-22.5):
                pcb_shape=pcb_shape.difference(Point(u,v).buffer(1.25))
        put(tm.creation.extrude_polygon(pcb_shape,1.6,engine='earcut'),'board',0,27,10.475)
        slab('black',4,23.965,12.075,19.39,36.28,1.985,.5)
        slab('screen',4,23,14.06,22.05,41.96,1.44,data["display"]["glass_radius_mm"])
        # nRF carrier layout. Component shapes and heights are illustrative.
        box('board',4,12.8,8.875,17.78,20.955,1.6)
        box('metal',4,4.3,5.95,9,7.4,2.925)
        box('black',3.37,15.02,8.025,7,7,.85)
        box('gold',5.8,22.20,7.835,1.6,3.2,1.04)
        box('metal',4.65,42,8.95,11.25,7,1.525)
        box('black',14.75,33.7,8.9,4.25,6.7,1.575)
        box('black',4,27,9.615,3,2.5,.86)
        box('black',-1.1,28.4,9.575,1.6,.8,.90)
        box('gold',3.7,29.3,9.975,1,0.5,.5)
        box('gold',1.5,28.4,9.975,0.5,1,.5)
        box('gold',0.5,28.4,9.975,0.5,1,.5)
        box('gold',8.9,27.7,9.975,0.5,1,.5)
        box('gold',1.5,26.3,9.975,0.5,1,.5)
        box('gold',-2.7,28.4,9.975,0.5,1,.5)
        box('gold',10.9,27.7,9.975,0.5,1,.5)
        box('gold',9.9,27.7,9.975,0.5,1,.5)
        box('gold',0.5,26.3,9.975,0.5,1,.5)
        box('gold',-2.7,26.3,9.975,0.5,1,.5)
        for u in [-1.5,9.5]:box('black',u,47,12.075,2.5,4,1.5)
        for x in [-7,15]:
            for y in (5.18,7.72,10.26,12.8,15.34,17.88,20.42,39.046,41.586,44.126,46.666):
                if x<0 and y in (39.046,41.586,46.666):continue
                if x>0 and y in (15.34,17.88,20.42):continue
                if x<0 and y in j3['y_mm']:
                    put(tm.creation.annulus(.45,.75,.04),'gold',x,y,10.455)
                    put(tm.creation.annulus(.45,.75,.04),'gold',x,y,12.095)
                    continue
                cyl('gold',x,y,12.075,.74,.04)
                cyl('gold',x,y,10.435,.74,.04)
        # Pixel preview scaled to the STEP active rectangle.
        from PIL import ImageDraw,ImageFont
        def text(t,y,size,c):
            canvas=Image.new('1',(172,56))
            ImageDraw.Draw(canvas).text((86,28),t,anchor='mm',fill=1,font=ImageFont.load_default(size))
            for row,v in enumerate(np.array(canvas)):
                edges=np.flatnonzero(np.diff(np.r_[False,v,False]))
                for a,b in edges.reshape(-1,2):
                    box(c,4+((int(a)+int(b))/2-86)*.1011,y+(row-28)*.1011,15.5,(int(b)-int(a))*.1011,.102,.035)
        text('LAYER  00',10.9,22,'cap')
        text('BASE',15.5,46,'pixel')
        box('rail',4,19,15.5,14,.24,.04)
        text('POINTER',23,29,'pixel')
        text('800',28,48,'cap')
        text('CPI',31.7,19,'alt')
        for n in range(5):box('gold' if n<3 else 'rail',4+2.72*(n-2),35.5,15.5,2.36,.76,.045)
        group='Electronics'
    x,y=pt(data['trackball'])
    r=cfg['ball_diameter'][side]/2
    z=cfg['sensor']['centre_z'][side]
    for color,arr in optical(side).items():
        group='Flex' if color=='f3a22b' else 'Sensor'
        palette[color]=color
        for obj in arr:put(obj,color)
    group='Ball'
    if name not in ('openL','openR'):put(tm.creation.icosphere(subdivisions=5,radius=r),'ball',x,y,z+(94 if explode else 0))
    group='Holder'
    for i,angle in enumerate(cfg['sensor']['az'][side]):
        group='Upper' if i==2 else 'Holder'
        a=math.radians(angle)
        dist=(r+2)*math.cos(math.radians(cfg['sensor']['bearing_deg'][side][i]))
        for rad,length in [(2,2),(.75,6)]:
            m=tm.creation.cylinder(rad,length)
            for theta,axis in [(math.pi/2,[1,0,0]),(a,[0,0,1])]:m.apply_transform(tm.transformations.rotation_matrix(theta,axis))
            put(m,'metal',x+dist*math.cos(a),y-dist*math.sin(a),z-(r+2)*math.sin(math.radians(cfg['sensor']['bearing_deg'][side][i]))+((51 if i==2 else -45) if explode else 0))
    for sign in [-1,1]:
        f=cfg['cover_mount']
        from manifold3d import Manifold as M
        def hardware(solid,col,xx,yy,zz):
            mesh=solid.to_mesh()
            put(tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts),col,xx,yy,zz)
        for y in f['rows']:
            xx=62+f['offset']*sign-(layout['right']['display']['case_extension_mm'] if side=='right' and sign<0 else 0)
            group='Insert'
            brass=M.cylinder(f['insert_length'],1.75,1.75,48)-M.cylinder(4,1.25,1.25,48).translate((0,0,-.5))
            hardware(brass,'gold',xx,y,f['seat']+(51 if explode else 0))
            group='Screw'
            h=f['head_height']
            head=M.cylinder(.35,2.02,2.43,48)+M.cylinder(h-.35,2.43,2.43,48).translate((0,0,.35))
            head-=M.cylinder(1.48,1.15,1.15,6).translate((0,0,-.2))
            bolt=head+M.cylinder(f['length'],1.25,1.25,48).translate((0,0,h))
            hardware(bolt,'metal',xx,y,f['seat']+f['engagement']-f['length']-h+(-61 if explode else 0))
        group='Plate'
        for y in cfg['tadpole_y']:
            xx=62+65.6*sign-(layout['right']['display']['case_extension_mm'] if side=="right" and sign<0 else 0)
            # GEON D3.0: the lower barrel is shown compressed to 3.1 mm.
            pad=M.cylinder(1.45,1.0,2.4,48)
            pad+=M.cylinder(1.65,2.4,2.4,48).translate((0,0,1.45))
            pad+=M.cylinder(5.60,1.5,1.5,48).translate((0,0,3.1))
            pad+=M.cylinder(.90,1.5,.60,48).translate((0,0,8.70))
            hardware(pad,'rubber',xx,y,.4+(30 if explode else 0))

views={'thumb':((.16,-1,.74),86,1500,760),'front':((0,-1,.13),337,2140,448),'angle':((.38,-1,.97),348,2080,1050),'top':((0,0,1),337,2140,810),
       'rear':((0,1,.09),337,2140,432),'side':((1,0,.025),129,1424,650),
       'bottom':((0,0,-1),337,1800,800),'exploded':((.45,-1,.48),245,1380,1450)}
views.update(lt=((.57,-1,.69),69,1100,760),rt=((-0.57,-1,.69),76,1100,760),thin=((.35,-1,.12),170,1380,475))
views.update(openL=((.63,-.64,1.25),58,1080,850),openR=((-0.63,-.64,1.25),65,1080,850))
views['battery']=((-.98,-.16,.26),32,1450,870)
views['wiring']=((-1,.32,.28),33,1450,870)
views['mount']=((-.72,-1,.58),78,1440,1050)
views['ramp']=((-.88,-1,.47),92,1440,960)
views['ports']=((0,1,-.64),121,1560,620)
views['jack']=((.18,1,.14),92,1450,680)
views['mcu']=((0,.10,-.97),92,1400,1040)
views['touch']=((-.4,-.65,1.4),89,1280,1090)
for name in sys.argv[1:] or views:
    items3=[]
    meshes=collections.defaultdict(list)
    (direction,span,w,h)=views[name]
    if name=='mcu':
        make('left',-cfg['mcu_center_x']['left']-13)
        make('right',-cfg['mcu_center_x']['right']+13)
    elif name in ('battery','wiring'):make('right',0)
    elif name=='mount':make('right',-10)
    elif name=='ramp':make('right',-8)
    elif name=='jack':make('right',-32)
    elif name=='touch':make('right',-11)
    elif name in ('lt','openL'):make('left',-50.125)
    elif name in ('rt','openR'):make('right',-62)
    elif name=='thin':make('left',-62)
    elif name=='thumb':make('left',-95.25)
    elif name in ['side','exploded']:make('right' if name=='side' else 'left',-62,name=='exploded')
    else:
        make('left',-142)
        make('right',18)
    if name in ['mount','wiring','battery','mcu']:
        meshes=collections.defaultdict(list)
        for _,g,c,m in items3:
            show=('Retainer','RetainerScrews','Display','Plate','Spacer','Leads') if name=='mount' else ('Retainer','RetainerScrews','Display','Leads','Plate','Electronics','Spacer')
            if name=='wiring':show=tuple(k for k in show if k!='Plate')
            if 'Leads' in show:show+=('Socket','Seat')
            if name=='battery':show=('Battery','Electronics','Spacer','Retainer')
            if name=='mcu':
                show=('MCU','Insulation')
            if g in show or (g=='Battery' and name!='mcu'):meshes[c].append(m)
    for items in meshes.values():
        for m in items:
            m.apply_translation([0,cfg['seat_y'],cfg['seat_thickness']-cfg['floor']])
            m.apply_transform(tm.transformations.rotation_matrix(math.radians(cfg['tilt_deg']),[1,0,0]))
            m.apply_translation([0,-cfg['seat_y'],-14.2])
    if name=='angle':
        data=[(side,g,palette[c],m.vertices.view(np.ndarray),m.faces.view(np.ndarray)) for side,g,c,m in items3]
        import json,struct
        from pathlib import Path
        groups=collections.defaultdict(list)
        for side,g,col,v,f in data:groups[side,g,col].append(tm.Trimesh(v,f,process=False))
        doc={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'bufferViews':[],'accessors':[],'materials':[]}
        buf=bytearray()
        def add(v):
            t=v.dtype==np.float32
            x=dict(bufferView=len(doc['bufferViews']),type='VEC3' if t else 'SCALAR',componentType=5126 if t else 5125,count=len(v))
            if t:x.update(min=v.min(axis=0).tolist(),max=v.max(axis=0).tolist())
            doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=v.nbytes,target=34962 if t else 34963))
            doc['accessors'].append(x);buf.extend(v.tobytes())
            return len(doc['accessors'])-1
        for (side,g,c),items in groups.items():
            m=tm.util.concatenate(items)
            m.apply_translation([0,46,0])
            m=tm.graph.smooth_shade(m,angle=np.radians(28)) if hasattr(tm.graph,'smooth_shade') else m
            def conv(v):
                a=np.asarray(v)[:,[0,2,1]].astype('f');a[:,2]*=-1;return a
            v=conv(m.vertices)/1000
            n=conv(m.vertex_normals)
            assert np.allclose(np.linalg.norm(n,axis=1),1,atol=.001)
            a=add(v);b=add(n);f=add(m.faces.flatten().astype('uint32'))
            color=[(x/255)**2.2 for x in bytes.fromhex(c)]+[1.]
            i=len(doc['nodes'])
            node_name=side+'_'+g+'_'+c
            doc['materials'].append(dict(pbrMetallicRoughness=dict(baseColorFactor=color,metallicFactor=0.04,roughnessFactor=.58),doubleSided=True))
            doc['nodes'].append(dict(name=node_name,mesh=i));doc['scenes'][0]['nodes'].append(i)
            doc['meshes'].append(dict(name=node_name,primitives=[dict(attributes=dict(POSITION=a,NORMAL=b),indices=f,material=i)]))
        doc['buffers']=[dict(byteLength=len(buf))]
        j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
        Path('work/Dialume.glb').write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(buf)+len(j),len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\x00')+buf)
        s=tm.load('work/Dialume.glb')
        print(len(s.geometry),s.bounds)
    target=np.array([0,-45,32 if name=='exploded' else 0 if name=='top' else 8 if name in ['side','rear'] else 4])
    if name in ("thumb","lt","rt","thin","openL","openR"):target=np.array([0,-76,3])
    if name=='battery':target=np.array([6,-34,4])
    if name=='wiring':target=np.array([-1,-12,5])
    if name=='mount':target=np.array([0,-29,9])
    if name=='ramp':target=np.array([0,-36,13])
    if name=='ports':target=np.array([0,-7,-5])
    if name=='jack':target=np.array([0,-5,5])
    if name=='mcu':target=np.array([0,-29,-6])
    if name=='touch':target=np.array([0,-33,9])
    view=T.look_at(origin=target+np.array(direction)*550,target=target,up=[0,1,0] if direction[2] in [1,-1] else [0,0,1])
    scene={'type':'scene','integrator':{'type':'path','max_depth':4},
           'sensor':{'type':'orthographic','to_world':view @ T.scale([span/2]*3),'far_clip':3000,
                     'film':{'type':'hdrfilm','width':w,'height':h,'rfilter':{'type':'gaussian'}}},
           'sky':{'type':'constant','radiance':{'type':'rgb','value':[.68,.71,.77]}},
           'key':{'type':'directional','direction':[.45,-.32,-1],'irradiance':{'type':'rgb','value':[1.8,1.68,1.55]}}}
    if name not in ['ports','bottom','exploded','side','rear','mount','wiring','battery','mcu']:meshes['floor'].append(tm.creation.box([3000,3000,1]).apply_translation([0,0,-14.71]))
    for k,objects in meshes.items():
        path=out/(k+'.ply')
        tm.util.concatenate(objects).export(path)
        mat={'type':'diffuse','reflectance':rgb(k)}
        if k in ('ball','black','metal','cap','alt','rail','lid','screen'):
            mat={'type':'roughplastic','diffuse_reflectance':rgb(k),'alpha':.15 if k in ['metal','ball'] else .29}
        scene[k]={'type':'ply','filename':str(path),'face_normals':k!='ball','bsdf':mat}
    if name=='battery':scene['key']['direction']=[1,.35,-.65]
    if name=='wiring':scene['key']['direction']=[1,.35,.3]
    if name=='mount':scene['key']['direction']=[.7,.8,-.65]
    if name=='ports':scene['key']['direction']=[.15,-.64,1]
    if name=='mcu':scene['key']['direction']=[.3,-.24,.8]
    pixels=np.array(mi.render(mi.load_dict(scene),spp=10))
    img=Image.fromarray(np.uint8(np.clip(pixels,0,1)**(1/2.2)*255))
    img.save(out/(name+'.png'))
    img.thumbnail((800,500))
    img.save(out/(name+'-small.png'))
    if name in ('ramp','mount','wiring','touch','angle','jack','ports','battery','mcu'):
        img.save(root/'images'/(name+'-small.png'))
    print(name,flush=True)
