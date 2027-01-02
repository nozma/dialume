"""Rev.1 prototype, dimensions in mm. PCB top Z=0, front is negative CAD Y."""
from lm18 import lens, POSTS, GAP, TIP
from electronics import components, edge, is_sensor_supply, supply_body
from math import sin, cos, radians, hypot
from pathlib import Path
import json, os
import trimesh
from manifold3d import Manifold as M, CrossSection as CS, OpType

root=Path(__file__).resolve().parents[1]
out=root/'mechanical'
out.mkdir(exist_ok=True)
cfg=json.loads((root/'hardware/design.json').read_text())
layout=json.loads((root/'layout/dialume.json').read_text())
def box(x,y,z,w,d,h):
    return M.cube((w,d,h),True).translate((x,-y,z+h/2))
def outlet_zone(side):
    # Restrict the reduced board-clearance criterion to a 6 mm corridor
    # along the straight run and first bend near the main FH12 connector.
    h=cfg['sensor']
    length=9 if side=='left' else 19
    return box(h['j2_x'][side],h['j2_y'][side]-3-length/2,-2,6,length,3)

def disk(x,y,z,r,h):
    return M.cylinder(h,r,r,64).translate((x,-y,z))
def link_hardware(x,y):
    # Both M2x3 lengths exclude the head.
    # Thread interfaces are represented by matching smooth cylinders.
    spec=cfg['right_spacers']
    h=spec['length_mm']
    brass=disk(x,y,0,spec['max_diameter_mm']/2,h)-disk(x,y,-.1,1,h+.2)
    top=disk(x,y,2,1,3)+disk(x,y,5,spec['head_diameter_mm']/2,spec['head_height_mm'])
    bottom=disk(x,y,-1.6,1,3)+disk(x,y,-2.6,1.75,1)
    return brass,top,bottom

def shaft(x,y,z,r,h):
    return M.cylinder(h,r,r,48,True).rotate((90,0,0)).translate((x,-y,z))
def lift_vectors():
    # In the PCB frame, a lift perpendicular to the desk leans towards +Y.
    a=radians(cfg['tilt_deg'])
    return ((0.,0.,36.),(0.,36*sin(a),36*cos(a)))

def lift_sweep(mid):
    return M.batch_hull([mid]+[mid.translate(v) for v in lift_vectors()])

def check(a,b,title):
    vol=(a^b).volume()
    assert vol<.00001,(title,vol,(a^b).bounding_box())
def save(s,name):
    assert len(s.decompose())==1,(name,[(round(z.volume(),3),z.bounding_box()) for z in s.decompose()][:4])
    mesh=s.to_mesh()
    path=out/(name+'.stl')
    trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts).export(path)
    test=trimesh.load(path)
    assert test.is_volume and test.body_count==1,name
    print(name,test.extents.round(2),round(test.volume))
def point(pt):
    return [o+t*cfg['pitch'] for o,t in zip(cfg['origin'],pt)]

sensor_cfg=cfg['sensor']

def optics(side,r,fit=0,approach=False):
    # Local axes: +Y rear, Z upward, optical axis through the sphere centre.
    # Bounds, not manufacturer STEP. The lens rim must be checked on hardware.
    h=sensor_cfg
    angle=h['incline'][side]
    t=h['board'][2]
    def body(x,y,near,far,width,length):
        return box(x,y,-r-far-fit,width+2*fit,length+2*fit,far-near+2*fit)
    # Retain the optical cutout as a conservative solid in the fit check.
    # The shoulder and tail follow the actual outline in PCB coordinates.
    shape=CS([[(x-8,y-6) for x,y in edge('sensor')[:-1]]])
    shape+=CS.square((16,24)).translate((-8,-6))
    if fit: shape=shape.offset(fit,quality=32)
    pcb=shape.extrude(t+2*fit).translate((0,0,-r-h['pcb_distance']-fit))
    assert h['optical_gap']==GAP
    optical=lens(fit).translate((0,0,-r))
    chip=body(0,-3.45,7.4,h['package_distance'],12.4,16.6)
    # FH12 pad origin is asymmetric. Front latch extends 4.4 mm
    # and the pad tails reach 2.5 mm in the opposite direction.
    socket=body(h["socket_offset"][side],-16.05,7.4,9.6,8.6,5.9)
    # Broad tail keepout for case design. Test the actual F.Cu components
    # independently on the exported case, including those outside this area.
    smd=body(0,-14.4,4.4,5.8,14,6.6)
    from sensor_fit import passives, body as passive
    devices=[passive(x,y,w,d,z,r) for _,x,y,w,d,z in passives()] if not fit else []
    axis_z=h["pcb_distance"]+h["ribbon"]["centre_height_mm"]
    straight=5.5 if fit or approach else h['ribbon']['min_exit_sensor']
    start=body(h["socket_offset"][side],-19.50-straight/2,axis_z-.20,axis_z+.20,4.6,straight)
    def place(v):
        return v.rotate((0,0,h["roll"][side])).rotate((0,-angle,0)).rotate((0,0,h["yaw"][side])).translate((0,0,h['centre_z'][side]-cfg['floor']))
    if approach:
        # Before fitting bearings or the main board, lower the module into
        # the empty cup then slide along the optical axis onto the two lands.
        route=M()
        for piece in (pcb,optical,chip,socket,smd,start,*devices):
            near=place(piece)
            far=place(piece.translate((0,0,11)))
            route+=M.batch_hull([near,far])+M.batch_hull([far,far.translate((0,0,32))])
        return route
    return place(pcb+optical+chip+socket+smd+sum(devices,M())),place(start)

def socket(r):
    # Local X points away from ball. Axle ends slide in from negative X.
    # A 1.50 axle bears at X = 0.76, seat radius 0.83.
    seat=shaft(-.07,0,0,.83,6.4)
    channel=box(-.37,0,-.78,.74,6.4,1.56)
    mouth=M.batch_hull([box(-.7,0,-.78,.06,6.4,1.56),
                        box(-3.5,0,-1.55,.08,6.4,3.1)])
    wheel=box(-3,0,-2.25,10.5,2.5,4.5)
    return seat+channel+mouth+wheel

def service():
    # Continuous insertion in an unmounted part, allowing 0.1 axial offset.
    return M.batch_hull([shaft(x,0,0,2.08,2.22) for x in (-7,0)])+M.batch_hull([shaft(x,0,0,.75,6.22) for x in (-7,0)])

def test_slot(solid,pose):
    for end in [-1,1]:
        stop=box(0,end*3.48,-.45,.75,.5,.9)
        back=box(1.04,end*2.2,-.25,.52,1.75,.50)
        for probe in [stop,back]:
            q=pose(probe)
            assert (q-solid).volume()<1e-6, 'axle end or back relief'
def holder(r,side):
    zc=sensor_cfg['centre_z'][side]-cfg['floor']
    def supports():
        for angle,t in zip(sensor_cfg['az'][side][:2],sensor_cfg['bearing_deg'][side][:2]):
            yield angle,(r+2)*cos(radians(t)),zc-(r+2)*sin(radians(t))
    ball=M.sphere(r,112).translate((0,0,zc))
    clearance=M.sphere(r+.5,112).translate((0,0,zc))
    # Continuous annular rib and two supports, joined to the floor with 0.2 overlap.
    angles=sensor_cfg['az'][side]
    base=disk(0,0,0,r+1.35,3.35)
    # Small balls on outward-shifted axles settle lower than nominal.
    # Relieve only the top inside edge of the right annulus. Preserve
    # the bearing towers, the floor aperture and the lower 2.80 mm.
    if side=='right':
        relief=M.sphere(r+.90,112).translate((0,0,zc))
        old=base-clearance-disk(0,0,-1,11.65,10)
        assert (old^relief).bounding_box()[2]>2.80
        base-=relief
    else:
        base-=clearance
    base-=disk(0,0,-1,6 if side=="left" else 11.65,10)
    def spin(s,theta):return s.rotate((0,0,theta))
    rolling=M()
    for angle,dist,z in supports():
        tower=box(dist,0,1,5.6,8.4,z+.7)-clearance
        pitch=sensor_cfg['bearing_deg'][side][angles.index(angle)]
        tower=tower^disk(0,0,0,r+2.35,25)
        tool=M.sphere(.38,20)
        tower=tower.minkowski_difference(tool).minkowski_sum(tool)
        tower-=socket(r).rotate((0,pitch,0)).translate((dist,0,z))
        tower=tower^disk(0,0,0,r+2.35,25)
        base+=spin(tower,angle)
        rolling+=spin(shaft(dist,0,z,2,2)+shaft(dist,0,z,.75,6),angle)
    sensor,lead=optics(side,r)
    env,entry=optics(side,r,.25)
    base-=M.batch_hull([env,env.translate((0,0,-22))])
    beam=box(0,0,-r-2.4,9,11.4,4).rotate((0,0,sensor_cfg["roll"][side])).rotate((0,-sensor_cfg['incline'][side],0)).rotate((0,0,sensor_cfg["yaw"][side])).translate((0,0,zc))
    check(base+rolling,beam,'illumination clearance')
    check(sensor,rolling,'sensor vs bearings')
    check(lead,rolling+base,'cable start')
    check(base,sensor,'sensor envelope')
    check(ball,sensor,'optical gap')
    check(base,M.sphere(r+.35,112).translate((0,0,zc)),'ball + 0.35')
    for angle,dist,z in supports():
        pitch=sensor_cfg['bearing_deg'][side][angles.index(angle)]
        test_slot(base,lambda obj: spin(obj.rotate((0,pitch,0)).translate((dist,0,z)),angle))
        check(base,spin(service().rotate((0,pitch,0)).translate((dist,0,z)),angle),'slide pin and wheel')
    print('radial / height',round(dist,3),round(z,3))
    return base,ball,rolling+sensor+lead

def round_tadpole_tabs(plate,side,railx):
    """Round the tabs in XY only. Preserve the flat lands on both faces."""
    def corner(x,y,sx,sy,r,root=False):
        # Signs point into the plate at a tip, into air at a concave root.
        nonlocal plate
        z,h=(3.5,1.5) if root else (3,3)
        square=box(x+sx*r/2,y+sy*r/2,z,r,r,h)
        waste=square-disk(x+sx*r,y+sy*r,2,r,5)
        plate=plate+waste if root else plate-waste

    for sign in (-1,1):
        bore=round(railx(sign,65.6),4)
        edge=round(railx(sign,62),4)
        # One front tab per half meets the narrow strip at the thumb opening.
        narrow=sign==(1 if side=='left' else -1)
        for y in cfg['tadpole_y']:
            for direction in (-1,1):
                end=y+direction*4
                corner(round(bore+sign*3,4),end,-sign,-direction,1.5)
                if narrow and y==cfg['tadpole_y'][-1]:
                    if direction<0:
                        corner(edge+sign*2.5,end,sign,direction,1,True)
                    elif sign>0:
                        corner(122.25,end,1,-1,1.5)
                    else:
                        corner(edge+2,end,-1,1,1,True)
                else:
                    corner(edge,end,sign,direction,2.5,True)
        if narrow:
            corner(edge+sign*2.5,65.9,-sign,1,.8)
            corner(edge,65.9,sign,-1,.8,True)
    return plate


def scoop(x):
    # Finger pad entering from below. Flare into the rear slot so it can
    # follow a short plug outwards, retaining the floor under the SW6 socket.
    from mcu_fit import USB_Z
    finger=M.sphere(9.3,96).translate((x,1.90,USB_Z-10))
    lead=M.batch_hull([box(x,y,-21,w,.1,12.6) for y,w in [(-3.0,23.0),(-.55,18.),(.20,16.)]])
    lip=M.batch_hull([disk(x+i*6.5,y,-21,1.5,10.5) for i in (-1,1) for y in (0.,-4)])
    return finger+lead+lip

def port_shield(side,x):
    # Build a ceiling back from the divider. Top remains below the moving PCB.
    # Stop short of the left SW6 socket and the right R20 pads.
    def roof(u,v,end):
        return box(x+(u+v)/2,(end-1.45)/2,-4.30,v-u,end+1.45,1.98)
    if side=='left':
        return roof(-9.25,9.25,1.20)+roof(-9.25,2.85,4.20)+roof(-9.25,.40,8.70)
    return roof(-8.55,9.25,9.45)

def usb_throat(x):
    # Flared cheeks, round centre and a shallow pocket under the long plug.
    from mcu_fit import USB_Z as z
    def slit(y,w):
        return M.batch_hull([M.cylinder(.10,1.,1.,32).rotate((90,0,0)).translate((x+u,-y,z+v))
                            for u in (-w/2+1,w/2-1) for v in (-3.1,3.1)])
    opening=M.batch_hull([slit(-3,23),slit(-.55,18.0)])+M.batch_hull([slit(-.55,18.0),slit(.4,18.0)])
    centre=M.batch_hull([M.cylinder(18.5,4.67,4.67,96).rotate((90,0,0)).translate((x+u,3.5,z+v))
                         for u in (-.35,.35) for v in (-.35,.35)])
    return opening+centre+scoop(x)

def jackcut(j):
    return box(j,-5.75,-5.6,12.,8.5,15.)+box(j,-2.35,-.65,8.2,7.,7.)

def half(side,straight=False):
    def emit(obj,name):
        if not straight:save(obj,name)
    data=layout[side]
    screen=data.get('display',{})
    extx=screen.get('case_extension_mm',0)
    dx_screen=screen['carrier_center_mm'][0]-4 if side=='right' else 0
    def screen_box(x,*args):return box(x+dx_screen,*args)
    def screen_disk(x,*args):return disk(x+dx_screen,*args)
    def railx(sign,dist):
        return 62+dist*sign-(extx if sign<0 else 0)
    r=cfg['ball_diameter'][side]/2
    bx,by=point(data['trackball'])
    mount,ball,hardware=holder(r,side)
    step=cfg['seat_step']
    mount=mount^box(0,0,step-.2,80,80,40)
    floor=cfg['floor']
    gap=cfg['relief'][side]
    ps={p.ref:p for p in components(side)}; mx=ps['U1'].x
    mount=mount.translate((bx,-by,floor))
    hardware=hardware.translate((bx,-by,floor))
    check(mount,hardware,"socket hardware")
    module_model,tail=optics(side,r)
    ball=ball.translate((bx,-by,floor))
    def notch(z,h):
        return disk(bx,by,z,gap,h)+box(bx,by+12,z,2*gap,24,h)
    pcb=CS([[(x,-y) for x,y in reversed(edge(side)[:-1])]]).extrude(1.6).translate((0,0,-1.6))
    if side=='right':
        j=cfg['display']['contact']
        for y in j['y_mm']:
            pcb-=disk(j['x_mm'],y,-1.7,j['drill_mm']/2,2)
    assert pcb.volume()>12000
    plate=box(62-extx/2,42.25,3.5,124+extx,84.5,1.5)-notch(3,3)
    if side=='right':plate-=box(77,70.5,3,30,29,3)
    # Y=56 except for the shallow rounded clearance under SW13.
    if side=='left':plate-=box(34.5625,70.5,3,31.125,29,3)
    if side=='left':
        plate-=M.batch_hull([disk(x,56.5,3,1,3) for x in (24.3,27.4)])
    if side=='right':
        for x,y in cfg['right_spacers']['xy_mm'].values():
            pcb-=disk(x,y,-2,cfg['right_spacers']['bore_mm']/2,3)
    jx=ps['J1'].x
    caps=M()
    thumbs=M()
    thumb_pins=M()
    for row in data['key_rows']:
        for key in row:
            x,y=point(key)
            low=key in data['thumb_keys']
            w=layout['thumb_switch']['plate_clearance_mm'] if low else 14.1
            plate-=box(x,y,2,w,w,5)
            if low:
                thumbs+=box(x,y,0,15.2,15.2,6)
            # Full skirt travel including 3.4 mm down from Z8.7 on GLP3.
            keycap=box(x,y,5.3 if low else 5,18.3,18.3,
                       3.4+layout['thumb_switch']['preview_cap_height_mm'] if low else 15)
            check(caps,keycap,'cap spacing')
            caps+=keycap
    for pt in data.get('encoders',[]):
        x,y=ps['EC1'].x,point(pt)[1]
        knob=disk(x,y,6,7.6,20)
        check(caps,knob,'knob')
        caps+=knob
    xiao=M()
    if side=='right':
        # Screen up, USB toward rear. Reserve 12.6 mm overall, no microSD or battery.
        xiao=screen_box(4.6,26.5,2.9,26.4,51.4,12.6)
        # Cut back tabs before adding the infill. J1 is below the board. Preserve a continuous inner web.
        plate-=screen_box(4.6,25,3,28,58,3)
        web_width=extx+dx_screen+4.6-14
        print('plate inner web',round(web_width,2))
        assert web_width>=1.5
        check(xiao,caps,'touch vs keys')
    # Slot follows the ball. Only the front arc projects beyond the key bank.
    # Constant desk plane in plate coordinates. Both halves share the same datum.
    tilt=cfg['tilt_deg']
    sy=cfg['seat_y']
    bottom=floor-cfg['seat_thickness']
    def incline(z):
        return box(0,0,0,500,500,60).rotate((-tilt,0,0)).translate((62,-sy,z))
    outer=(box(62-extx/2,42.6,-28,142+extx,90.8,28.4)+disk(bx,by,-28,r+4.65,28.4))^incline(bottom)
    seat=floor+step
    cavity=box(62-extx/2,42.05,seat,126+extx,85.9,18)+disk(bx,by,seat,r+2.8,18)
    envelope,entry=optics(side,r,.25)
    envelope=envelope.translate((bx,-by,floor))
    entry=entry.translate((bx,-by,floor))
    pocket=M()
    outline=box(62-extx/2,42.6,0,132+extx,80.8,1).slice(.5).offset(5,quality=64)
    outline+=disk(bx,by,0,r+4.65,1).slice(.5)
    limit=outline.extrude(50).translate((0,0,-30))
    # Round only the perimeter at desk level. Keep the underside plane and mounting lands.
    footstock=limit^incline(bottom)
    footstock=footstock^box(62,42,-30,200,160,36)
    bead=M.sphere(.6,24)
    foot=footstock.minkowski_difference(bead).minkowski_sum(bead)
    outer=outer^foot
    # Hollow the deeper rear wedge, leaving a flat optical seat and FFC route.
    rear_void=box(62-extx/2,24.7,-25,125.6+extx,50,16)^incline(bottom+2.4)
    if side=='right':
        # Continue the rear recess under the power link with the same floor thickness.
        jp=ps['JP1']
        rear_void+=box(jp.x,jp.y,-25,9,6,16)^incline(bottom+2.4)
    # Retain a horizontal bed under the adapter even where it meets the rear recess.
    rear_void-=box(bx,by-25,-25,18,10,17)
    # Full-depth front and circular walls. Keep the common desk plane.
    tray=outer-(cavity+rear_void+pocket)
    tray+=box(62-extx/2,-1.85,0,142+extx,1.9,5.8)
    tray+=box(62-extx/2,86.5,0,142+extx,3,5.9)-disk(bx,by,-1,r+2.8,8)
    tray+=disk(bx,by,0,r+4.65,5.9)-disk(bx,by,-1,r+2.8,8)-box(62,25,-1,126,120,8)
    # Rear-facing J1 on the switch side. Leave the slot open for
    # vertical assembly of the split case. Straight omits both jacks.
    tray+=port_shield(side,mx)
    if not straight:tray-=jackcut(jx)
    tray-=usb_throat(mx)
    # Open the underside to the USB face. Round the two inner corners.
    tray-=M.batch_hull([disk(mx+i*7.45,y,-22,1.45,16) for i in (-1,1) for y in (-2,12.8)])
    # Reserve 3.60 mm beneath the controller, with a 1.20 mm floor.
    # Check the assembled controller before fitting; allow 0.35 mm travel.
    tray-=box(mx,ps['U1'].y,-20,20,36,13.7)^incline(bottom+1.20)


    tray-=disk(bx,by,-20,6 if side=='left' else 10.8,23)
    fast=cfg['cover_mount']
    rails=M()
    pads=M()
    stops=M()
    for sign in [-1,1]:
        x=railx(sign,65.6)
        rail=box(railx(sign,66.5),41.75,5.5,9,84.5,5)
        for y in cfg['tadpole_y']:
            plate+=box(x-1.2*sign,y,3.5,8.4,8,1.5)
            plate-=disk(x,y,3,1.5,3)
            stops+=box(x,y,5,6,7,.5)
            rail+=box(x,y,5,6,7,1)
            # GEON D3.0 in compression. Ø5 conservative foot envelope.
            pads+=disk(x,y,.4,2.5,3.1)+disk(x,y,3.5,1.50,6.5)
        tray+=box(railx(sign,70.1),41.75,0,1.8,86.5,5.5)
        for y in fast['rows']:
            sx=railx(sign,fast['offset'])
            tray+=disk(sx,y,0,3.5,5.5)

        rails+=rail
    # Tabs are added after the main opening. Trim only their inward tips.
    if side=='right':
        plate-=screen_box(4.6,25,3,28,58,3)
        # Leave the same separate 8 mm tabs as on the other edge.
        before_reinforcement=plate
        # Flat infill. Keep through access for the J3 connector, the deep
        # battery socket and the three link test points. Plate top Z=5.
        def aperture(x,y,w,h,r):
            return M.batch_hull([disk(x+i*(w/2-r),y+j*(h/2-r),3,r,3)
                                 for i in (-1,1) for j in (-1,1)])
        panel=screen_box(4.6,27,3.5,29.6,54,1.5)
        panel-=aperture(*cfg['display']['contact']['slot_xywhR_mm'])
        panel-=aperture(9.75,3.0,10.3,12.2,1.0)

        panel-=aperture(dx_screen-1.51,34.2,11.4,10.5,1)
        for tp in components(side):
            if tp.ref in ('TP4','TP5','TP6'):
                panel-=disk(tp.x,tp.y,3,1.6 if tp.ref=='TP4' else 1.15,3)
        for x,y in cfg['right_spacers']['xy_mm'].values():
            panel-=disk(x,y,3,cfg["right_spacers"]["bore_mm"]/2,3)
        from display_mount import locator,posts,pocket,verify_mount,verify_window
        seat=screen['plate_mount']
        plate+=panel
        for name in ('TP5','TP6'):
            tp=ps[name]
            plate-=disk(tp.x,tp.y,3,1.15,3)
        for x,y in seat['screw_xy_mm']:
            plate-=disk(x,y,3,1.15,3)
            panel-=disk(x,y,3,1.15,3)
        for x,y in seat['locator_xy_mm']:
            bore=disk(x,y,3,seat['locator_bore_mm']/2,3)
            plate-=bore
            panel-=bore
        emit(locator(seat).translate((0,0,seat['locator_depth_mm']-5)),'right-display-seat')
        reinforcement=plate-before_reinforcement
        check(reinforcement,pads+pcb,'reinforcement vs pads and PCB')
        pad_gap=reinforcement.min_gap(pads,3)
        print('added stock to pads',round(pad_gap,3))
        assert pad_gap>=1.099
    tray=tray^limit
    plate-=box(jx,6,3,7.4,15,3)
    # One top frame with integral rails. Keep the underside clear of floating parts.
    holes=caps.slice(8).offset(.95,quality=48)

    holes+=disk(bx,by,0,r+1.25,1).slice(.5)

    holes=holes.offset(1.05,quality=48).offset(-1.05,quality=48)
    face=(outline-holes).simplify(.003)
    lid=face.extrude(4.1).translate((0,0,6.4))
    rails=(rails^limit)-holes.extrude(7).translate((0,0,5.45))
    rails+=lid
    if side=='right':
        # Clearance for the plate-mounted module, open from below.
        rails-=screen_box(4.6,26.5,5.35,27.6,52.6,17)
    # Continuous lowered front lip across the LP cluster, away from side screws.
    centers=[point(k)[0] for k in data['thumb_keys']]
    tx=(min(centers)+max(centers))/2
    tw=max(centers)-min(centers)+20.2
    rails-=box(tx,84,5.35,tw,21,7)
    # Open the medial and front quadrant, with a rounded termination.
    sign=1 if side=='left' else -1
    start=by-r*.52
    notch2=box(bx+sign*11,start+24,0,34,48,1).slice(.5)
    notch2=notch2.offset(-3,quality=64).offset(3,quality=64)
    # z decreases as the cut progresses towards the inner side.
    bevel=box(0,0,0,100,120,40).rotate((0,sign*45,0)).translate((bx,-by,6.5))
    rails-=(notch2.extrude(16)^bevel)+box(bx+sign*11,by+22,6.3,25,22,8)
    tray-=notch2.extrude(12).translate((0,0,2.5))^bevel
    # Lower the rim on the hand-facing arc without changing its base.
    access=box(bx+sign*3,by+23,0,23,28,1).slice(.5).offset(-4,quality=48).offset(4,quality=48)
    rails-=access.offset(-.2,quality=48).extrude(16)
    tray-=access.extrude(12).translate((0,0,-1.6))
    tray-=box(bx+sign*14,by+19,-1.15,16,20,10)
    # Removable front insert, retained on the stationary tray with 0.2 mm film.
    tray-=box(tx,88,-1.4,tw,8,9)
    # Round convex contact edges locally with a rolling ball. Crop the
    # working volume well outside the actual cut to avoid false end caps.
    def soften(obj,xc,yc,lo,w,d,h,rad):
        cutter=M.sphere(rad,24)
        target=box(xc,yc,lo,w,d,h)
        stock=obj^box(xc,yc,lo-2.6,w+5.2,d+5.2,h+5.2)
        core=stock.minkowski_difference(cutter)
        rounded=core.minkowski_sum(cutter)
        print('rounded',side,rad,stock.num_tri(),rounded.num_tri(),flush=True)
        return (obj-(target-rounded))
    # Roll across the exposed top. The backing extends below the join so
    # the cutter cannot radius the mating edge along the perimeter.
    seam=rails.slice(6.41)
    land=tray.slice(5.48)^seam
    rim_band=outline-outline.offset(-1.35,quality=48)
    band=(rim_band^land)
    # Protect the matching edges during rounding. Where the lid starts
    # higher than the side rails, leave 0.15 mm above the lower wall.
    bridge=(band-rails.slice(5.6).offset(.12,quality=32)).simplify(.005)
    tray+=bridge.extrude(.86).translate((0,0,5.39))
    backing=(land+rails.slice(5.55)).simplify(.012).extrude(3.1).translate((0,0,3.35))
    def roll(obj,radius):
        tool=M.sphere(radius,24)
        return obj.minkowski_difference(tool).minkowski_sum(tool)
    cap=rails^box(62,44,6.4,190,150,8)
    print("cap",cap.num_tri(),flush=True)
    rolled=roll(cap+backing,.80)
    # Preserve rail seats and all six screw counterfaces.
    keep=box(62,42,0,190,150,6.395)
    rails=rails^(rolled+keep)
    for sign in [-1,1]:

        for y in cfg["tadpole_y"]:rails-=disk(railx(sign,65.6),y,4,1.525,6)
    sign=1 if side=='left' else -1
    # Keep the top of the bottom wall flat wherever a matching lid is present.
    guard=land.offset(.08,quality=32).extrude(3).translate((0,0,4.9))
    patch=box(bx,by+14,-2.5,2*r+18,32,10)
    tray-=patch-roll((tray+guard)^box(bx,by+14,-5.2,2*r+24,38,16),.53)
    # Round the exterior of the rear ports without shaving the joint.
    rear_target=box(62-extx/2,-2.61,-6.4,141+extx,.47,13.2)
    rear_stock=(tray+guard)^box(62-extx/2,-1,-13,149+extx,7,22)
    tray-=rear_target-roll(rear_stock,.38)
    # Both lid tongues stop short of the PCB edge.

    # Continuous thumb slot. Keep the outboard plate strip linking the last ear.
    plate-=box(tx,77,2,tw-4.2,23.75,5)
    plate-=box(bx+sign*13,78,2,26,25,4)
    # Widen the connection to the last Tadpole ear without extending into the post at Y62.
    sign=1 if side=='left' else -1
    plate+=box(railx(sign,63),69.95,3.5,3,8.1,1.5)
    plate-=box(railx(sign,62),83.5,3,4,5,3)
    plate=round_tadpole_tabs(plate,side,railx)
    for name in ('EC1','EC2'):
        if name in ps:
            ec=ps[name]
            plate-=box(ec.x-.5,ec.y,2,16,15,5)
    # Front at Z0.4, rising inward to a flat top under the caps. The overhang
    # slides in from the front underneath the ends of the plate.
    lipw=tw-.6
    lip=box(tx,86.55,-1.2,lipw,2.9,3.7)
    # Clip along the 1:1 bevel Y+Z=88.4
    lip=lip^box(0,0,-80,220,120,80).rotate((45,0,0)).translate((tx,-88,.4))
    mask=lip+box(tx,83.95,.9,lipw,3.1,1.6)
    mask=soften(mask,tx,78,0,tw+1,27,4,.60)
    tape=box(tx,86.6,-1.4,lipw-1,2,.2)
    check(mask,tray+rails,'insert fit')
    check(tape,mask+tray,'adhesive')
    check(tape,tape-tray.translate((0,0,.25)),'adhesive bed')
    check(tape,tape-mask.translate((0,0,-.25)),'adhesive land')
    emit(mask.translate((-tx,88,1.2)),side+'-trim')
    if side=='left':
        rails-=box(32,71.25,5.8,26,30.6,3.8)
        # Local hood around the left sensor. Clear the bearing access slot at the rear.
        dome=box(32.05,80.6,9.25,5.2,6.0,.68).minkowski_sum(M.sphere(2.45,36))
        rails+=dome^box(32,81,10.42,24,20,5)
        inner=box(32.05,80.6,9.25,5.2,6.,.68).minkowski_sum(M.sphere(1.55,36))
        rails-=box(32.05,80.6,8.5,7.25,8.8,2.76)
        rails+=box(32.05,80.72,9.6,7.25,8.56,1.66)-inner
    else:rails-=box(85,73,5.9,13.5,28,3.9)
    zc=sensor_cfg['centre_z'][side]
    t=radians(sensor_cfg['bearing_deg'][side][2])
    ux=bx-sign*(r+2)*cos(t)
    uz=zc-(r+2)*sin(t)
    upper=shaft(ux,by,uz,2,2)+shaft(ux,by,uz,.75,6)
    check(upper,tray+mount+hardware+plate+pcb,'upper wheel')
    print('wheel',ux,uz,flush=True)
    # Twin cheeks with an inward-facing service opening for a 4 x 2 wheel.
    # Leave the full lens and a vertical installation envelope clear.
    hood=box(ux,by,uz+1.1,4.4,8.6,2.55).minkowski_sum(M.sphere(.65,24))
    cheeks=box(ux,by,uz-1.55,5.2,8.4,4.55)
    ball_keep=M.sphere(r+.55,144).translate((bx,-by,zc))
    fork=(hood+cheeks)-ball_keep
    clear=M.batch_hull([envelope,envelope.translate((0,0,-24))])
    fork-=clear
    print('pin region cut', (shaft(ux,by,uz,1.45,6)^clear).volume())
    rails+=fork
    def radial(obj):
        return obj.rotate((0,sensor_cfg['bearing_deg'][side][2],0)).rotate((0,0,sensor_cfg['az'][side][2])).translate((ux,-by,uz))
    rails-=radial(socket(r))
    check(upper,rails,'upper pin fit')
    check(rails,ball_keep,'ball wall')
    # The backup rim follows the sphere and sits clear during rolling.
    rad=.6
    rise=5.95 if side=='left' else 6.78
    zs=[uz+2.95-zc+(zc+rise-rad-uz-2.95)*i/18 for i in range(19)]
    pts=[(((r+.55+rad)**2-u*u)**.5,u+zc) for u in zs]
    if zs[-1]>zs[0]:
        pts.extend([(r+2,zc+rise-rad),(r+2.45,uz+2.95)])
        lip=CS([list(reversed(pts))]).revolve(48,30).minkowski_sum(M.sphere(rad,24))
        lip=lip.rotate((0,0,(180 if side=='left' else 0)-15)).translate((bx,-by,0))
        check(lip,upper,'rim and roller')
        check(lip,M.sphere(r+.45,144).translate((bx,-by,zc)),'rim clearance')
        rails+=lip
    test_slot(rails,radial)
    check(rails,radial(service()),"upper bearing removal")
    # Blind holes from the underside; flat faces at the rail/tray split.
    bolts=M()
    split=fast['seat']
    bearing_z=split+fast['engagement']-fast['length']
    for direction in (-1,1):
        sx=railx(direction,fast['offset'])
        for y in fast['rows']:
            # Minimum 1.25 mm stock beyond the 3.50 mm knurl envelope.
            stock=disk(sx,y,split+.01,3.0,fast['depth']+1.28)
            check(stock,stock-rails,'insert stock')
            pilot=disk(sx,y,split-1,fast['pilot']/2,1+fast['depth'])
            rails-=pilot
            # Account for the brass envelope after heat setting.
            insert=disk(sx,y,split,fast['insert_od']/2,fast['insert_length'])
            check(insert,plate+pads+tray,'brass clearance')
            check(disk(sx,y,split-6,2.7,6),rails,'installation tool')
            tray-=disk(sx,y,-22,fast['clearance']/2,29)
            tray-=disk(sx,y,-22,fast['counterbore']/2,22+bearing_z)
            head=disk(sx,y,bearing_z-fast['head_height'],fast['head_max']/2,fast['head_height'])
            bolt=head+disk(sx,y,bearing_z,fast['screw_dia']/2,fast['length'])
            check(bolt,tray+rails+pads+plate,'fastener')
            check(head,head-incline(bottom+.5),'head vs desk')
            check(disk(sx,y,-24,2.58,24+bearing_z),tray,'bottom access')
            shoulder=disk(sx,y,bearing_z+.01,2.44,1.8)-disk(sx,y,bearing_z,1.48,2)
            check(shoulder,shoulder-tray,'screw bearing surface')
            bolts+=bolt+insert
    print('bottom screw seats and blind pockets OK',side)
    if side=='right':
        # Stationary shell. The display is carried by the switch plate.
        import numpy as np
        spec=screen['integral_cover']
        bw=spec['width_mm']
        left_edge=-9-extx
        cx=left_edge+bw*.5
        crown=spec['top_z_mm']
        start_y,end_y=screen['ramp_y_mm']
        def surface(vertices):
            x,y,z=vertices.T
            def ease(t):
                t=np.clip(t,0,1)
                return t*t*(3-2*t)
            # Flatten next to the glass. Let the inner edge descend gently
            # over the inactive strip above the Tadpole rail.
            inner=ease((x-left_edge)/11.7)
            front=1-ease((-y-start_y)/(end_y-start_y))
            finish=10.5+(crown-10.5-2.05*(1-inner))*front
            return np.column_stack((x,y,8+(z-8)*(finish-8)/(crown-8)))
        def window(extra,z,h):
            # R3.95 at the glass and radial allowance for Tadpole travel.
            r=screen['glass_radius_mm']
            opening=screen_box(4,23,0,22.05-2*r,41.96-2*r,1).slice(.5)
            return opening.offset(r+extra,quality=96).extrude(h).translate((0,0,z))
        # Roll the exposed edges only. The seating plane and post tops are flat.
        stock=box(cx,31.1,8,bw,67.8,crown-8)^limit
        stock=roll(stock,1.05)
        stock-=window(spec['window_clearance_mm'],6,13)
        stock=roll(stock,.29)
        skin=stock.refine_to_length(1.05).warp_batch(surface).simplify(.002)
        skin^=box(cx,29,9.7,bw+2,66.2,9)
        rails+=skin
        rails=pocket(rails,seat)
        for y in fast['rows']:
            pilot=disk(railx(-1,fast['offset']),y,split,fast['pilot']/2,fast['depth'])
            check(pilot,rails,'insert depth under display')
        for y in cfg['tadpole_y']:
            # The raised display skin starts at Z9.7. Re-open both blind holes.
            rails-=disk(railx(-1,65.6),y,4,1.525,6)
        # Carrier, glass and STEP component bounds, plus nRF pad keepouts.
        detail=screen_box(4,27,10.475,25,50,1.6)
        for x in (-.25,19.75):
            for y in (27,49.5):detail-=disk(x,y,10.1,1.25,2.35)
        # Seeed shared STEP: recessed LCD behind the wider touch glass.
        detail+=screen_box(4,23.965,12.075,19.39,36.28,1.985)
        detail+=window(0,14.06,1.44)
        buttons=screen_box(4,47,12.075,16,4,1.6)
        detail+=buttons
        detail+=screen_box(4,12.8,8.675,18.1,21.1,1.80)
        detail+=screen_box(4,4.4,5.85,9,8.,4.625)
        detail+=screen_box(4,15.7,7.475,15.1,14.7,3.0)
        detail+=screen_box(4.65,42.7,8.4,11.85,7.6,2.075)
        detail+=screen_box(14.95,34,8.3,5.6,8.4,2.175)
        detail+=screen_box(4,27,9.25,4,4,1.225)
        for x in (-7,15):
            for y in (5.18,7.72,10.26,12.8,15.34,17.88,20.42,39.046,41.586,44.126,46.666):
                if x<0 and y in (39.046,41.586,46.666):continue
                if x>0 and y in (15.34,17.88,20.42):continue
                if x<0 and y in j['y_mm']:
                    assert abs(x+dx_screen-j['x_mm'])<1e-6
                    detail-=screen_disk(x,y,10.4,.45,1.675)
                    continue
                detail+=screen_disk(x,y,9.15,.8,1.325)
        # A 3.5 mm brass post and 0.30 mm insulator set the PCB back at 8.80.
        lift=screen['screen_center_mm'][2]-15.5
        assert abs(lift+1.675)<1e-6
        from display_mount import battery_envelope
        battery=battery_envelope(screen)
        detail=detail.translate((0,0,lift))+battery
        package=verify_mount(plate,detail,seat,check)
        top=package^box(10,49.5,10.4,30,7,3)
        button_gap=buttons.translate((0,0,lift)).min_gap(top,1)
        print('head / washer to conservative button envelope',round(button_gap,4))
        assert button_gap>.30
        moving_fixings=package
        xiao=detail
        check(xiao+package,tray+bolts+caps,'installed display')
        check(rails,caps,'cover vs caps')
        glass=window(0,14.06+lift,1.44)
        print('glass to opening',round(glass.min_gap(rails,2),3))
        check(xiao+package,rails,'neutral cover')
        emit(rails^box(7,30,-1,38,68,20),'right-display-test')
        emit(plate^box(9.75,28,2,30,56,14),'right-display-plate-test')
    else:package=M()
    for sign in (-1,1):
        for y in cfg['tadpole_y']:
            px=railx(sign,65.6)
            check(disk(px,y,5,1.525,5),rails,'Tadpole blind bore')
            roof=disk(px,y,10,1.525,.499)
            check(roof,roof-rails,'Tadpole roof')
    # All six tabs should touch their stops at rest, not after upward travel.
    bearing=plate.translate((0,0,.01))^rails
    assert len(bearing.decompose())==6 and (bearing-stops).volume()<1e-6
    print(side,'Tadpole compressed seat 3.1, bore 3.05 x 5, six stops at rest')
    if not straight:rails-=jackcut(jx)
    emit(rails,side+'-cover')
    def local(part):
        return part.rotate((0,0,sensor_cfg["roll"][side])).rotate((0,-sensor_cfg['incline'][side],0)).rotate((0,0,sensor_cfg["yaw"][side])).translate((bx,-by,sensor_cfg['centre_z'][side]))
    # Support the clear sections beside the pin rows. Two front
    # fences locate the board in Y. Bond at the side edges after dry fit.
    saddle=local(box(0,-4,-r-11.2,18.6,20,4.9)-box(0,-4,-r-9.9,16.5,22,5))
    saddle+=local(box(0,-3,-r-11.2,15,15,1.6))
    for u in (-7.12,7.12):
        saddle+=local(box(u,-2.4,-r-10.5,1.25,12,3.1))
    for u in (-7.2,7.2):
        saddle+=local(box(u,6.8,-r-11.2,2.5,1.6,5.2))
    if side=="left":saddle-=box(bx,by,10.65,80,80,20)
    if side=="right":saddle-=box(106,by,-20,29.6,70,45)
    saddle=saddle^limit
    if side=="left":saddle-=box(bx,by,9.36,80,80,12)-box(32.05,80.6,9,6.8,8.0,4)
    tray+=(saddle^incline(bottom+1.1))-box(bx,by,8.82,80,80,20) if side=="right" else saddle^incline(bottom+1.1)
    tray-=envelope+entry
    # Datum lands, 0.10 mm allowance for insulating adhesive.
    for u in (-7.2,7.2):
        land=local(box(u,-2,-r-10.3,1.32,15.5,2.8))
        land=land^limit^incline(bottom+1.1)
        land-=box(bx,by,10.65 if side=='left' else 8.82,80,80,20)
        if side=='right':land-=box(106,by,-20,29.6,70,45)
        tray+=land
    if side=='left':
        # Shallow internal FFC relief only. Retain a continuous desk-facing skin.
        pocket=box(13,51,-9.0,24,18,3).minkowski_sum(M.sphere(.5,20))
        check(pocket,pocket-incline(bottom+1.2),'floor below cable relief')
        tray-=pocket
        tray-=box(35,69.5,-7.60,4,5,1.6)
    else:tray-=box(95,52,-8.80,25,23,3.5).minkowski_sum(M.sphere(.5,20))
    if side=='left':
        # Through the top for insertion, stop above the screw head seat.
        tray-=box(-1.015,62.55,-2.4,2.18,16.5,8.2)
    # Sensor 1F: leave the bond datum unchanged and relieve the top-side
    # chip bodies and solder toes locally. Coordinates are PCB top view.
    from sensor_fit import relief
    tray-=local(relief(r))^incline(bottom+1.01)  # keep at least 1 mm below the pockets
    check(tray,hardware,'sensor mounting lands')
    check(hardware,hardware-incline(bottom+.5),'desk')
    check(hardware,rails,'cover')
    check(tray,rails,'saddle cover')
    check(hardware,pcb+plate,'sensor against board')
    assert (tray^mount).volume()>25
    tray+=mount
    insert_path=optics(side,r,.08,True).translate((bx,-by,floor))
    tray-=insert_path
    # Extra sweep allowance around the projecting tail only. Do not
    # undercut the bonding lands or the end stops.
    tail_xy=CS([[(x-8,y-6) for x,y in edge('sensor')[:-1]]])-CS.square((16,24)).translate((-8,-6))
    tongue=tail_xy.offset(.25,quality=32).extrude(2.1).translate((0,0,-r-7.65))
    far=local(tongue.translate((0,0,11)))
    tray-=M.batch_hull([local(tongue),far])+M.batch_hull([far,far.translate((0,0,32))])
    check(tray,optics(side,r,0,True).translate((bx,-by,floor)),'sensor insertion')
    for u in (-7.2,7.2):
        pad=local(box(u,-2,-r-7.55,1.32,15.5,.05))
        stop=local(box(u,6.35,-r-7.4,1.2,.2,1.5))
        print(side,'bond land mm2 / stop mm3',u,round((tray^pad).volume()/.05,3),round((tray^stop).volume(),3),flush=True)
        assert (tray^pad).volume()>.52 and (tray^stop).volume()>.25,'sensor datum'
    check(tray,hardware,'integrated sockets')
    if straight:return tray,rails,plate,caps,pcb,hardware,bolts
    plug=box(jx,-17.15,-2.2,10,30,10)
    from mcu_fit import location, boxes
    _,start=location(side)
    plug+=box(mx,start-1.35-15,-11.4,14,30,6)
    check(plug,pcb+caps+plate,'plug vs moving parts')
    check(plug,tray,'plug insertion')
    # Board bottom -1.6, 3.5 header, 1.6 module, component envelope 3.6.
    module=box(mx,start+16.51,-10.3,17.78,33.02,5.2)+box(mx,start+2.33,-10.1,8.64,7.36,3.4)
    headers=box(mx-7.62,start+17.78,-5.1,2.54,30.48,3.5)+box(mx+7.62,start+17.78,-5.1,2.54,30.48,3.5)
    from pcba_fit import socket as hs_body, dims
    under=M()
    for p in components(side):
        if p.value.startswith('MX-HS-'):
            body=hs_body(p,0)
            for num,_,u,v,w,*_ in p.pins:
                if num or w==3.:continue
                depth=3.4
                body+=disk(p.x+u,p.y+v,-depth,w/2,depth-1.6)
            check(body,module+headers,'switch vs MCU '+p.ref)
            under+=body
            if (p.x,p.y) in map(point,data['thumb_keys']):thumb_pins+=body
    # Envelopes for rear connectors, underside solder links and passives.
    jack=box(jx,6.4,0,6.6,13,5.6)+box(jx,-.9,0,5.5,2.5,5.6)
    check(jack,module+headers+pcb,'top J1')
    # Test a 10 mm plug over its full straight approach and suspension travel.
    jack_sweep=box(jx,-17.15,-2.2,10,30,10)
    shell=tray+rails
    check(jack_sweep+jack,package+xiao,"plug vs display")
    jack_gap=jack_sweep.min_gap(shell,4)
    travel_gap=jack_gap
    for u in (-.35,0,.35):
        for v in (-.35,0,.35):
            for h in (-.35,0,.35):
                path=jack_sweep.translate((u,v,h))
                check(path,shell,'rear plug path')
                check(jack.translate((u,v,h)),shell,'rear jack travel')
                travel_gap=min(travel_gap,path.min_gap(shell,4))
    print(side,'jack clearance neutral / 27 poses',round(jack_gap,3),round(travel_gap,3))
    assert travel_gap>=.25
    rear=jack
    check(rear,caps+plate,'TRRS body')
    check(thumbs,plate+rear,'GLP3 body clearance')
    check(thumb_pins,headers+module,'GLP3 underside')
    switch_bodies=thumbs+thumb_pins
    for row in data['key_rows']:
        for key in row:
            if key not in data['thumb_keys']:switch_bodies+=box(*point(key),0,14,14,3.5)
    supply=M()
    jumpers={}
    for part in components(side):
        x,y=part.x,part.y
        if dims(part):
            w,d,h=dims(part)
            part_body=box(x,y,-1.6-h,w,d,h)
            check(part_body,module+headers,'SMT vs MCU '+part.ref)
            check(part_body,under,'SMT vs socket '+part.ref)
            if is_sensor_supply(part.ref):supply+=part_body
        elif part.ref.startswith('JP'):
            from electronics import JUMPER_SIZE
            w,d,h=JUMPER_SIZE
            part_body=box(x,y,-1.6-h,w,d,h)
            jumpers[part.ref]=part_body
            check(part_body,module+headers,'jumper vs MCU')
            check(part_body,under,'jumper vs sockets')
        elif part.ref=='J2':
            part_body=box(x,y-.95,-3.9,8.6,5.9,2.3)
            socket_body=part_body
            check(part_body,thumb_pins+headers+module,'J2')
        else:continue
        check(part_body,plate+caps+rear+switch_bodies,'rear components '+part.ref)
        rear+=part_body

    for u,v in data.get('encoders',[]):
        x,y=ps["EC1"].x,point((u,v))[1]
        body=box(x,y,0,12.4,13.4,6)
        check(body,switch_bodies+rear+plate,'encoder housing')
        switch_bodies+=body

    from itertools import product
    assert set(jumpers)=={'JP1','JP2'}
    for ref,jumper in jumpers.items():
        gap=min(jumper.translate(t).min_gap(shell,4) for t in product((-.35,0,.35),repeat=3))
        check(jumper,under,ref+' vs underside')
        print(side,ref,'solder link to case across 27 poses',round(gap,3))
        assert gap>=.59
    from itertools import product
    usb=box(mx,start-1.35-15,-11.4,14,30,6)
    assert min(usb.translate(t).min_gap(shell,2) for t in product((-.35,0,.35),repeat=3))>.20
    film=box(mx,start+2.5,-5.095,10,5,.055)
    check(film,under+rear,'JP14 film')
    check(jack,under,'J1 vs switch pins and diodes')
    check(M.batch_hull([jack,jack.translate((0,0,15))]),tray,'J1 vertical fit')
    if side=='right':
        check(panel^plate,pcb+rear+switch_bodies+module+headers+under,'panel vs populated board')
        spec=cfg['right_spacers']
        assert spec['length_mm']==3.5
        for label,(x,y) in spec['xy_mm'].items():
            spacer,top,base=link_hardware(x,y)
            assert .599<top.min_gap(base,1)<.601
            assert top.bounding_box()[5]<=5.301
            head_gap=top.min_gap(detail,5)
            seat_gap=top.min_gap(posts(seat),5)
            print('head to display / seat',label,round(head_gap,4),round(seat_gap,4))
            assert head_gap>.55 and seat_gap>.39
            check(detail,disk(x,y,-7,2,12.30),'display over head')
            check(spacer,top+base,'M2 threads '+label)
            joint=spacer+top+base
            check(joint,pcb+plate+rear+switch_bodies+module+headers+under+pads,'M2 stack '+label)
            # Driver access with the board outside the shell, capless and before inserting U1.
            tools=disk(x,y,5.31,2,24)+disk(x,y,-26.61,2,24)
            check(tools,posts(seat)+pcb+rear+switch_bodies+headers+under+pads,'driver '+label)
            print('M2',label,'populated clearance',round(joint.min_gap(rear+switch_bodies+under,4),3))
            rear+=joint
    def desk(m):
        return m.translate((0,sy,-bottom)).rotate((tilt,0,0)).translate((0,-sy,0))
    save(desk(tray),side+'-tray')
    if side=='right':
        from display_leads import verify
        gaps=[battery.min_gap(other,3) for other in (pcb,rear,plate)]
        print('battery envelope gaps to PCB / parts / plate', [round(g,4) for g in gaps])
        assert gaps[0]>1.20 and min(gaps[1:])>.50
        check(xiao+package,pcb+rear+headers+module+under+switch_bodies+pads,'module to parts')
        print('mount to main PCB parts',round(package.min_gap(pcb+rear+switch_bodies+under,4),3))
        harness=verify(pcb,under+module+headers+rear+pads,detail,package,check,plate)
        rear+=xiao+package+harness
    if os.environ.get('DIALUME_CLOSURE')=='1':
        from closure import cases, poses, LIFT_POSITIONS
        from ffc import cable
        # Include electrical pins, centre posts and both locator pegs.
        pins=under
        for part in components(side):
            if part.ref.startswith('D'):
                w,d,h=dims(part)
                pins+=box(part.x,part.y,-1.6-h,w,d,h)
        check(socket_body,pins,'J2 vs underside')
        check(supply,pins,'sensor supply vs switch pins and diodes')
        assert supply.volume()>0 and supply.min_gap(pins,1.)>=.15
        print(side,'supply-to-pin gap',supply.min_gap(pins,1.))
        # Treat the connector throats as mating interfaces. Check the
        # cable against the fixed solids, not its own reserved lead.
        stationary=tray+(hardware-tail.translate((bx,-by,floor)))
        # FH12 lever reaches 4.4 from pad origin. Include its outer corners
        # and leave the central ribbon opening free.
        for direction in (-1,1):
            lip=box(sensor_cfg['j2_x'][side]+direction*2.575,
                    sensor_cfg['j2_y'][side]-4.15,-3.9,.75,.5,2.3)
            check(lip,pins,'J2 latch corners')
            rear+=lip
        # Immediately outside the closed latch the gap is constrained by
        # the nominal FH12 height (0.70 mm minus the 0.16 envelope).
        free_board=pcb-outlet_zone(side)
        gaps={'floor':1.,'switches and diodes':1.,'main board':1.,'beyond latch':1.}
        traces=[]
        jumper_gap=100.
        rigid_drop=pcb+plate+module+headers+rear+switch_bodies+pins+pads
        lower=tray+hardware
        moving=pcb+pins+module+headers+rear+plate+pads
        for i,(shift,a) in enumerate(cases(side,cfg)):
            ribbon=cable(side,cfg,a,shift)
            check(ribbon,stationary,('FFC fixed',side,shift))
            check(ribbon,moving.translate(shift),('FFC moving',side,shift))
            for jumper in jumpers.values():
                jumper_gap=min(jumper_gap,ribbon.min_gap(jumper.translate(shift),100))
            if i==0: seated_cable=ribbon
            if i<LIFT_POSITIONS:
                check(rigid_drop.translate(shift),lower,('populated board descent',side,shift))
            if i==0 or i>=LIFT_POSITIONS:
                check(ribbon,rails+mask+tape+bolts+ball+upper,('FFC closed',side,shift))
            for name,obj in [('floor',tray),('switches and diodes',pins.translate(shift)),
                             ('main board',pcb.translate(shift)),('beyond latch',free_board.translate(shift))]:
                gaps[name]=min(gaps[name],ribbon.min_gap(obj,1.))
            traces.append(shift)
        assert traces==list(poses()) and len(traces)==67
        # 0.16 mm envelope per face. Check rigid edges separately from
        # rounded switch locators (see mx_peg_fit.py for the length sweep).
        assert min(gaps['floor'],gaps['main board'],gaps['beyond latch'])>=.25,(side,gaps)
        assert gaps['switches and diodes']>=.16,(side,gaps)
        print(side,'closure poses OK',len(traces),'min gaps',gaps,'jumpers',round(jumper_gap,3))
        assert jumper_gap>.3
    # Assemble without ball, covers or plugs. Support plate tabs at +10 mm.
    fixed_parts=mount+tray+hardware
    rigid=pcb+plate+module+rear+switch_bodies+under+headers
    moving_parts=rigid+pads
    if os.environ.get('DIALUME_CLOSURE')=='1':
        # Fit the preassembled upper wheel with the cover. The ball, plugs,
        # knobs, keycaps and screws must be absent at this step.
        below=rigid+tray+hardware+seated_cable+pads
        assembled=rails+upper
        for n in range(51):
            check(assembled.translate((0,0,n*.5)),below,
                  ('cover descent',side,n))
        print(side,'cover descent OK',n+1)
    for sign in (-1,1):
        for y in (12,77):
            jig=service_block().rotate((0,0,180 if sign<0 else 0)).translate((railx(sign,70.1),-y,5.5))
            check(jig,tray,'jig vs rim')
            check(jig,moving_parts.translate((0,0,10)),'jig vs suspended board')
            assert (jig^plate.translate((0,0,9.95))).volume()>.4
            assert (jig^tray.translate((0,0,.05))).volume()>.4
            check(M.batch_hull([jig,jig.translate((14*sign,0,0))])-box(railx(sign,70.1),y,9.9,50,5.7,5),
                  moving_parts.translate((0,0,10)),'jig removal')
    check(hardware,under+rear+switch_bodies+caps,'populated')
    check(hardware,tray+rails,"bearing vs shell")
    hardware+=upper
    fixed=bolts+tray+rails+mask+tape+mount+ball+hardware
    if side=='right':
        tray_gap=1
        gaps=dict(glass=2.,display=2.,hardware=2.,leads=2.,panel=2.)
        for dx in (-.35,0,.35):
            for dy in (-.35,0,.35):
                for dz in (-.35,0,.35):
                    shift=(dx,dy,dz)
                    extra=reinforcement.translate(shift)
                    check(extra,fixed,'reinforcement travel')
                    tray_gap=min(tray_gap,extra.min_gap(tray,1))
                    for name,obj in zip(gaps,(glass,detail,moving_fixings,harness,panel)):
                        test=obj.translate(shift)
                        check(test,fixed,('screen travel',name,shift))
                        gaps[name]=min(gaps[name],test.min_gap(rails,2))
        verify_window(rails,detail,moving_fixings+harness)
        print('cover clearance across 27 poses',gaps)
        print('added stock to tray across 27 poses',round(tray_gap,3))
        assert min(gaps.values())>=.449 and tray_gap>=.249
    # Rigid fingertip proxy. 0 degrees faces the opposite hand, 90 the user.
    # Follow the ball from above, report the last clear latitude at 1 degree.
    if os.environ.get('DIALUME_THUMB')=='1':
        obstacles=rails+mask+tray+mount+hardware+plate+pcb+caps+thumbs
        for az in (0,35,45,55,65,75,90):
            a=radians(az)
            for el in range(65,-26,-1):
                t=radians(el)
                x=bx+(r+7)*cos(t)*cos(a)*(1 if side=='left' else -1)
                y=by+(r+7)*cos(t)*sin(a)
                z=sensor_cfg['centre_z'][side]+(r+7)*sin(t)
                tip=M.sphere(7,40).translate((x,-y,z))
                if (tip^obstacles).volume()>.0001:
                    print(side,'probe',az,el+1,flush=True)
                    break
    # Two-segment removal path, inflated to bound sphere tessellation.
    sweep=M.sphere(r+.10,112).translate((bx,-by,sensor_cfg['centre_z'][side]))
    # Slide toward the other half while lifting, then lift vertically.
    shift=1.25
    outball=sweep.translate(((1 if side=="left" else -1)*shift,0,4.0))
    sweep=M.batch_hull([sweep,outball])+lift_sweep(outball)
    # Every bearing is tangent at rest. Confirm increasing separation
    # along both straight motions, using the true circular outer race.
    for angle,pitch in zip(sensor_cfg['az'][side],sensor_cfg['bearing_deg'][side]):
        a,t=radians(angle),radians(pitch)
        def margin(u,h):
            return hypot((r+2)*cos(t)-u*cos(a),(r+2)*sin(t)+h)-(r+2)
        dx=(1 if side=='left' else -1)*shift
        assert -dx*cos(a)*cos(t)+4*sin(t)>0
        # Minimum distance from the roller axis increases after the waypoint.
        for _,dy,dz in lift_vectors():
            assert ((r+2)*sin(t)+4)*dz > ((r+2)*cos(t)-dx*cos(a))*sin(a)*dy
        print(side,angle,'roller relief at 4mm',round(margin(dx,4),3))
    check(sweep,rails+mask+tray+mount+envelope+entry,'ball path')
    # Bounding volumes of a 25 mm slide, including 0.25 lift before bonding.
    insertion=box(tx,99.05,-1.2,lipw,27.9,3.95)
    insertion+=box(tx,96.45,.9,lipw,28.1,1.85)
    check(insertion,rails+tray,'insert access')
    for dy in (-.35,.35):
        for dx in (-.35,.35):
            floating=caps+plate+pcb+module+rear+headers+switch_bodies+film
            for dz in (-.35,0,.35):
                shift3=(dx,dy,dz)
                check(floating.translate(shift3),insertion,'insert vs moving assembly')

                check((rear+under+plate+pcb+switch_bodies).translate(shift3),hardware+mount,'travel')
                check(under.translate(shift3),hardware,'underside near optics')
                check(plug.translate(shift3),tray+rails,'plug opening')
                check(floating.translate(shift3),sweep,'ball removal')
            for dz in (-.35,0):
                check(floating.translate((dx,dy,dz)),fixed,'suspension clearance')
            # +Z offsets screen nearby parts only. The silicone is already
            # compressed and the plate rests on six rigid stops at Z5.00.
            contact=floating.translate((dx,dy,.35))^fixed
            assert len(contact.decompose())==6 and (contact-stops).volume()<1e-5
    check(plate,caps+mount+ball,'plate')
    check(ball,pcb+caps+tray,'ball vs integral floor')
    check(pads,pcb+plate+rails+tray,'tadpole')
    check(tray,rails,'rail seats')
    # With the ball removed, draw each assembled axle inward, then
    # lift clear of the complete assembly. Keep the two other races installed.
    poses=[]
    for a,t in zip(sensor_cfg['az'][side],sensor_cfg['bearing_deg'][side]):
        def pose(obj,a=a,t=t):
            return obj.translate((r+2,0,0)).rotate((0,t,0)).rotate((0,0,a)).translate((bx,-by,zc))
        poses.append(pose)
    for i,pose in enumerate(poses):
        travel=pose(service())
        for radius,length in [(2.08,2.22),(.75,6.22)]:
            part=pose(shaft(-7,0,0,radius,length))
            travel+=M.batch_hull([part,part.translate((0,0,40))])
        for j,other in enumerate(poses):
            if j!=i:check(travel,other(shaft(0,0,0,2,2)+shaft(0,0,0,.75,6)),'other bearing')
        check(travel,tray+rails+mask+tape+envelope+entry+bolts,'bearing service')
        for dx in (-.35,.35):
            for dy in (-.35,.35):
                for dz in (-.35,.35):
                    check(travel,(rigid+caps+film).translate((dx,dy,dz)),'bearing path vs keys')
        print(side,'slot',i,'service OK',flush=True)

    # Crop the same tray, including both integral sockets.
    coupon=tray^box(bx,by-4,floor-8,2*r+44,2*r+20,27)
    def on_desk(m):
        return m.translate((0,sy,-bottom)).rotate((tilt,0,0)).translate((0,-sy,0))
    save(on_desk(coupon).translate((-bx,by,0)),side+'-seat-test')
    save(plate,side+'-plate')

def service_block():
    # Outside is +X, bottom bears on the upper sidewall. Slot clears Tadpole.
    block=box(1,0,0,17,10,8)+box(3,0,-2,3,10,3)
    block-=box(-4,0,4,10,5.8,5)
    return block
if __name__=='__main__':
    save(service_block().translate((0,0,2)),'service-block')
    for side in ('left','right'):
        half(side)
