"""Plate-mounted XIAO. All coordinates in mm, +Y towards thumbs."""
from manifold3d import Manifold as M

def block(x0,x1,y0,y1,z0,z1):
    return M.cube((x1-x0,y1-y0,z1-z0)).translate((x0,-y1,z0))

def pin(x,y,r,z0,z1):
    return M.cylinder(z1-z0,r,r,48).translate((x,-y,z0))

def battery_envelope(screen):
    keep=screen['battery_keepout']
    x,y=keep['center_mm']
    w,h=keep['size_mm']
    bottom=screen['screen_center_mm'][2]-keep['depth_from_glass_mm']
    assert abs(keep['depth_from_glass_mm']-screen['module_mm'][2])<1e-6
    return block(x-w/2,x+w/2,y-h/2,y+h/2,bottom,screen['plate_mount']['seat_z_mm']+.2)

def locator(spec):
    """Common removable seat. Flat faces +Y (toward the thumbs)."""
    z=spec['seat_z_mm']
    body=pin(0,0,2.08,5,z)-block(-3,3,1,3,4,11)
    foot=pin(0,0,spec['locator_foot_mm']/2,5-spec['locator_depth_mm'],5)
    return body+foot+pin(0,0,.94,z,9.75)


def posts(spec):
    part=locator(spec)
    return sum((part.translate((x,-y,0)) for x,y in spec['locator_xy_mm']),M())


def hardware(spec):
    z=spec['seat_z_mm']
    t=spec['washer_mm']
    assert (spec['spacer_mm'],t,z)==(3.5,.3,8.60)
    insulation=M()
    for x,y in spec['locator_xy_mm']:
        ring=pin(x,y,1.86,z,8.80)-pin(x,y,1.42,z-.1,8.9)
        insulation+=ring-block(x-2,x+2,y+.90,y+2,7.5,9.5)
    # (under-head length, radius, height, top insulator thickness)
    length,r,h,w=(3.5,1.75,1.,.20)
    z_head=10.4+w
    screws=M()
    brass=M()
    for x,y in spec['screw_xy_mm']:
        insulation+=pin(x,y,2,8.5,8.5+t)-pin(x,y,1.05,8.4,8.9)
        insulation+=pin(x,y,r,10.4,z_head)-pin(x,y,1.05,10.3,13.)
        brass+=pin(x,y,spec['spacer_od_mm']/2,5,8.5)-pin(x,y,1,4,11)
        # M2, pitch 0.4. Smooth nominal thread envelopes, lengths below head.
        top=pin(x,y,1,z_head-length,z_head)+pin(x,y,r,z_head,z_head+h)
        bottom=pin(x,y,1,3.5,6.5)+pin(x,y,2,3.2,3.5)
        assert abs(top.min_gap(bottom,2)-.6)<1e-6
        screws+=top+bottom
    return insulation,screws,brass


def pocket(lid,spec):
    # Screen rises out of the stationary cover with the moving plate.
    lid-=block(-5.5,24.45,-.65,53.65,4,11.42)
    # J3 solder relief, only on the inside. Allow for plate travel and tilt.
    lid-=M.batch_hull([pin(-1.25,y,2,11,12.15) for y in (5.18,17.88)])
    lid-=block(-6.2,24.25,1.15,58.9,4,9.30)
    lid-=block(-6.2,-3.5,1.15,51.8,6,10.5)
    lid-=block(.45,19.05,43.7,50.3,10,12.86)
    for x,y in spec['screw_xy_mm']:
        lid-=pin(x,y,3.15,10,12.52)
    return lid


def verify_mount(plate,detail,spec,check):
    insulation,screws,brass=hardware(spec)
    seats=posts(spec)
    check(seats,plate,'separate seats')
    for x,y in spec['locator_xy_mm']:
        # Check full vertical insertion and the bearing area under the shoulder.
        check(pin(x,y,.90,3.80,12),plate,'locator insertion')
        land=pin(x,y,2.08,4.95,5)-pin(x,y,1.01,4,6)-block(x-3,x+3,y+1,y+3,4,6)
        check(land,land-plate,'locator support')
    plate+=seats
    check(detail,plate+brass+screws+insulation,'display seating')
    check(insulation,plate+screws+brass,'insulation')
    check(screws,plate+brass,'screw access')
    check(plate,brass,'sleeve seating')
    lower=insulation^block(-6,26,0,55,7.5,9.5)
    centre=lower^block(-6,26,0,36,7.5,9.5)
    front=lower-centre
    check(centre,centre-plate.translate((0,0,.2)),'centre support')
    check(front,front-brass.translate((0,0,.30)),'front support')
    # Only the bearing annulus outside the carrier bore can touch the PCB.
    bearing=lower
    for x,y in spec['screw_xy_mm']:
        bearing-=pin(x,y,1.28,7.5,9.5)
    check(bearing,bearing-detail.translate((0,0,-.5)),'carrier under rings')
    for x,y in spec['screw_xy_mm']:
        check(pin(x,y,1.75,10.61,36),detail,'driver vs display')
        check(pin(x,y,2,-9,3.19),plate,'driver below bare plate')
    for i in range(41):
        check(detail.translate((0,0,.30*i)),plate+brass+lower,'display fitting')
    print('plate mount: 41 insertion positions, seating and driver OK')
    return insulation+screws+brass+seats


def verify_window(lid,display,mount):
    """Extra offset insertion and tipping scenarios, distinct from linear travel."""
    from itertools import product
    unit=display+mount
    gap=3.
    # Vertical cover removal and its reverse at every corner of the XY range.
    # Clearance sampled at 0.5 mm intervals also bounds the intervening travel.
    for x,y in product((-.35,.35),repeat=2):
        for i in range(51):
            gap=min(gap,unit.translate((x,y,.35-.5*i)).min_gap(lid,1.))
    print('offset lid path: 204 poses',round(gap,4))
    assert gap>=.449
    # Pitch and roll about the plate face under the centre of the screen.
    tilt_gap=3.
    for rx,ry in product((-.3,0,.3),repeat=2):
        if rx==ry==0:continue
        turned=unit.translate((-9.75,23,-5)).rotate((rx,ry,0)).translate((9.75,-23,5))
        for shift in product((-.35,.35),repeat=3):
            tilt_gap=min(tilt_gap,turned.translate(shift).min_gap(lid,1.))
    print('additional tilt cases: 64 poses',round(tilt_gap,4))
    assert tilt_gap>.30
