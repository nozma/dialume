from pathlib import Path
from manifold3d import Mesh
from mechanics import link_hardware
from ball_trial import desk
import numpy as np
from mechanics import (out,trimesh,M,point,layout,cfg,sensor_cfg,check,disk,optics,
                       test_slot,service,shaft,box,radians,sin,cos,save)
def read(s,f):
    q=trimesh.load(out/(s+'-'+f+'.stl'))
    assert q.is_volume and q.body_count==1
    return M(Mesh(q.vertices.astype('f'),q.faces.astype('uint32')))
def tab_checks(side,plate):
    # Check the final mesh at all twelve holes. Bore edge to outer edge
    # is 1.50 mm, including the rounded tips. Full 5 mm foot stays seated.
    ext=layout[side].get('display',{}).get('case_extension_mm',0)
    for sign in (-1,1):
        x=round(62+sign*65.6-(ext if sign<0 else 0),4)
        for y in cfg['tadpole_y']:
            check(plate,disk(x,y,3,1.499,3),'Tadpole bore')
            rim=disk(x,y,3.501,2.99,1.498)-disk(x,y,3,1.501,3)
            assert (rim-plate).volume()<1e-5,(side,x,y)
            for d in (-1,1):
                # Midpoint of each R1.5 arc plus small radial test offsets.
                for r,inside in ((1.48,True),(1.52,False)):
                    test=disk(x+sign*(1.5+r/2**.5),y+d*(2.5+r/2**.5),3.51,.006,1.48)
                    assert ((plate^test).volume()>.5*test.volume())==inside
    print(side,'6 bores, lands and 12 rounded tips OK')


for j,s in enumerate(('left','right')):
    bx,by=point(layout[s]['trackball'])
    r=cfg['ball_diameter'][s]/2
    zc=sensor_cfg['centre_z'][s]
    tray=desk(read(s,'tray'),True)
    plate=read(s,'plate')
    tab_checks(s,plate)
    cover=read(s,'cover')
    from sensor_fit import verify as sensor_clearance
    sensor_clearance(s,tray,cover,plate)
    for x in (-3.6-layout[s].get('display',{}).get('case_extension_mm',0),127.6):
        for y in cfg['tadpole_y']:
            check(cover,disk(x,y,5.001,1.524,4.998),'shank clearance')
            roof=disk(x,y,10.001,1.524,.498)
            check(roof,roof-cover,'closed Tadpole end')
            bed=disk(x,y,.35,2.5,.049)
            check(bed,bed-tray,'lower Tadpole seat')
            land=disk(x,y,5.001,2.45,.05)-disk(x,y,4,1.54,2)
            check(land,land-cover,'upper Tadpole stop')
    if s=='left':
        # Complement the existing SW6 / rear-right plate coupon. Preserve its
        # hole spacing and the adjacent case fastener in both housing halves.
        for name,shape in [('tray',tray),('cover',cover)]:
            piece=(shape^box(119,7.75,-25,29,21.5,50)).translate((-104.5,0,0))
            if name=='tray':piece=piece.rotate((cfg['tilt_deg'],0,0))
            save(piece.translate((0,0,-piece.bounding_box()[2])),'left-tab-test-'+name)
    bounds=plate.bounding_box()
    assert abs(bounds[2]-3.5)<1e-5 and abs(bounds[5]-5)<1e-5
    flat=plate.slice(4.25).extrude(1.5).translate((0,0,3.5))
    assert (flat-plate).volume()+(plate-flat).volume()<.001
    if s=='right':
        # No bridge. The 1.60 mm margin ends at the J3 slot, and the
        # display-side rear and middle tabs match the opposite edge.
        for y in (19,28,48):
            slab=plate^box(-7.75,y,3,8.2,.2,3)
            assert abs(slab.volume()/.2-1.60*1.5)<.01,(y,slab.volume())
        for y in cfg['tadpole_y'][:2]:
            def section(x):
                return (plate^box(x,y,3,7.2,13,3)).translate((-x,0,0))
            left=section(-8.85).mirror((1,0,0))
            right=section(127.6)
            assert (left-right).volume()+(right-left).volume()<.002
        # Measure two access openings, the rear notch and six mounting holes on the exported mesh.
        infill=box(10.35,27,3.5,28,54,1.5)
        holes=(infill-plate).decompose()
        assert len(holes)==12  # Includes J1 notch, TP5 and a section of TP6.
        restored=plate
        seats=layout["right"]["display"]["plate_mount"]
        mounts=seats["screw_xy_mm"]+list(cfg["right_spacers"]["xy_mm"].values())
        for coords,bore_r in [(mounts,1.15),(seats["locator_xy_mm"],1.)]:
            for x,y in coords:
                check(plate,disk(x,y,3,bore_r-.001,3),"straight bore")
                ring=disk(x,y,3.501,bore_r+.04,1.498)-disk(x,y,3,bore_r+.002,3)
                assert (ring-plate).volume()<1e-8
                restored+=disk(x,y,3.5,bore_r+.001,1.5)
        seat=read(s,'display-seat').translate((0,0,5-seats['locator_depth_mm']))
        for x,y in seats["locator_xy_mm"]:
            check(plate,seat.translate((x,-y,0)),'removable seat')
        # Rotation is not keyed. Allow the full radial play of the seat
        # and M2 shank toward one another, with no manufacturing error.
        head=link_hardware(*cfg['right_spacers']['xy_mm']['B'])[1]
        x,y=seats['locator_xy_mm'][1]
        play=(seats['locator_bore_mm']-seats['locator_foot_mm']+
              cfg['right_spacers']['bore_mm']-2)/2
        gap=min(seat.rotate((0,0,a)).translate((x,-y,0)).min_gap(head,1)
                for a in range(-5,6))
        print('B head to seat, +/-5 deg, after radial play',round(gap-play,4))
        assert gap-play>.10
        # Verify the complete clipping region, including the two partial side cuts.
        assert abs((plate^infill).volume()/1.5-1125.083)<.02
        dims=[tuple(cfg['display']['contact']['slot_xywhR_mm'][:4]),(9.15,5.8,11.5,11.6),
              (4.24,34.2,11.4,10.5),(21.55,6.75,5.6,13.5)]
        from electronics import components
        for tp in components(s):
            if tp.ref in ('TP4','TP5','TP6'):
                check(plate,disk(tp.x,tp.y,3,1.599 if tp.ref=='TP4' else 1.149,3),tp.ref)
        usb=box(9.75,4.4,4.175,9,8.,4.625)
        print('display USB to plate',round(usb.min_gap(plate,1),4))
        assert usb.min_gap(plate,1)>.50
        for x,y,w,h in dims:
            expected=[x-w/2,-y-h/2,3.5,x+w/2,-y+h/2,5]
            assert any(np.allclose(o.bounding_box(),expected,atol=1e-4) for o in holes)
        print('right plate sections, USB notch and two openings, four M2 holes and two locator seats OK')
    if j==0:
        for y in (28,62):
            for name,shape in [('tray',tray),('cover',read(s,'cover'))]:
                piece=(shape^box(-3,y,-25,13,16,50)).translate((4.6,y,0))
                if name=='tray':piece=piece.rotate((cfg['tilt_deg'],0,0))
                save(piece.translate((0,0,-piece.bounding_box()[2])),f'mount-{y}-{name}')
    check(tray,disk(bx,by,-22,[5.96,10.76][j],17),'ball aperture')
    for k in [-1,1]:
        # Test continuous floor stock in the desk frame at both former screw positions.
        y=by+k*[10.8,14.65][j]
        a=radians(cfg['tilt_deg'])
        yy=cfg['seat_y']+(y-cfg['seat_y'])/cos(a)
        plug=desk(disk(bx,yy,.02,2.35,1.18),True)
        check(plug,plug-tray,'former counterbore')
    env,lead=optics(s,r,.25)
    obs=tray+read(s,'cover')+plate+(env+lead).translate((bx,-by,cfg['floor']))
    for a,t in zip(sensor_cfg['az'][s],sensor_cfg['bearing_deg'][s]):
        def pose(obj):
            return obj.translate((r+2,0,0)).rotate((0,t,0)).rotate((0,0,a)).translate((bx,-by,zc))
        test_slot(tray if t>0 else read(s,'cover'),pose)
        motion=pose(service())
        for radius,length in [(2.08,2.22),(.75,6.22)]:
            piece=pose(shaft(-7,0,0,radius,length))
            motion+=M.batch_hull([piece,piece.translate((0,0,40))])
        check(obs,motion,'mesh service')
        # A pair of thin curved tips approaching the sides of the race.
        for dy in [-1.09,1.09]:
            tip=box(-4,dy,-.34,6,.16,.68)
            check(tip,shaft(0,0,0,.75,6),'axle')
            jaw=pose(tip)
            stem=box(0,dy,0,.68,.16,32).rotate((0,0,a)).translate(((r-4.55)*cos(radians(t))*cos(radians(a))+bx,(r-4.55)*cos(radians(t))*sin(radians(a))-by,zc-(r-4.55)*sin(radians(t))-.12))
            shift=(-7*cos(radians(t))*cos(radians(a)),-7*cos(radians(t))*sin(radians(a)),7*sin(radians(t)))
            travel=M()
            for piece in (jaw,stem):
                travel+=M.batch_hull([piece,piece.translate(shift)])
                moved=piece.translate(shift)
                travel+=M.batch_hull([moved,moved.translate((0,0,40))])
            check(obs,travel,'tool clearance')
            print(s,a,dy,'tool overlap',round((obs^travel).volume(),4))
