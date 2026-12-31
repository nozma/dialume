"""Underside clamp for the display. All coordinates in mm, +Y towards thumbs."""
from manifold3d import Manifold as M

def block(x0,x1,y0,y1,z0,z1):
    return M.cube((x1-x0,y1-y0,z1-z0)).translate((x0,-y1,z0))

def pin(x,y,r,z0,z1):
    return M.cylinder(z1-z0,r,r,48).translate((x,-y,z0))

def mount_parts(lid,spec):
    # Keep the underside of the rail clear of moving plate and the five leads.
    lid-=block(-6.2,24.25,1.15,58.9,4,9.30)
    lid-=block(-6.2,-3.50,1.15,51.8,6,10.50)
    lid-=block(-3.6,23.95,1.5,52.6,5,12.42)
    # Two rear tongues, installed with the front lifted away from the lid.
    clamp=M()
    for x in (-4.18,21.45):
        lid+=block(x-1.99,x+1.99,-2.45,1.15,6.4,7.62)
        lid-=block(x-2.01,x+2.01,-1.55,1.85,7.62,10.32)
        clamp+=block(x-1.60,x+1.60,-1.15,3.45,7.80,9.20)
        clamp+=block(x-1.60,x+1.60,2.40,3.45,5.95,9.2)
    # Narrow support ribs lie along the unpopulated side margins,
    # parallel to the TP rows. Keep solder pads and leads exposed.
    clamp+=block(-3.55,-2.30,5.15,17.85,8.92,10.275)
    clamp+=block(21.84,22.98,5.15,12.8,8.1,10.275)
    # A fork leaves the wiring accessible on the inner side.
    clamp+=block(-5.82,-2.80,2.3,24.5,5.95,9.4)
    clamp+=block(-5.82,1.5,23.65,28.8,5.95,8.72)
    clamp+=block(-3.2,-.92,27,54.9,5.95,8.72)
    clamp+=block(19.2,23.45,2.25,55.7,5.95,8.7)
    clamp-=block(19,21.84,.8,14.1,8.58,10.6)
    clamp-=block(17.3,24,29.35,38.7,7.87,10)
    for x in (-.25,19.75):
        for y in (27,49.5):
            # Annular pads on the insulating spacer. No load on the glass.
            clamp+=pin(x,y,2.16,5.95,10.275)
            clamp-=pin(x,y,1.29,5,11)
    # Two locating pegs engage the centre holes and stay below the PCB face.
    for x in (-.25,19.75):clamp+=pin(x,27,1.50,6.0,9.25)+pin(x,27,.94,8.9,11.28)
    clamp-=pin(20.75,46.666,1.06,8.65,11)
    clamp+=block(-3.2,22.5,53.25,58.25,5.95,9.3)
    screws=M()
    for x,y in spec['screw_xy_mm']:
        clamp+=pin(x,y,2.83,5.95,9.3)
        clamp-=pin(x,y,2.19,5,7.30)+pin(x,y,1.13,7,10)
        lid-=pin(x,y,spec['pilot_mm']/2,8.8,11.78)
        screws+=pin(x,y,spec['insert_od_mm']/2,9.30,9.30+spec['insert_length_mm'])+pin(x,y,1,7.30,9.30)+pin(x,y,1.92,5.9,7.30)
    return lid,clamp,screws

def check_fit(lid,clamp,screws,detail,spec,check):
    check(clamp,lid,'retainer vs lid')
    check(clamp,detail,'retainer vs module')
    check(clamp,screws,'retainer vs hardware')
    check(detail,lid,'display vs shell')
    print('retainer to carrier gap',round(clamp.min_gap(detail,1),3),flush=True)
    # Check bearing areas. The 0.20 mm lower and 0.345 mm upper dimensions
    # are assembled thicknesses. The four rings cannot touch the glass.
    for x in (-.25,19.75):
        for y in (27,49.5):
            ring=pin(x,y,1.86,10.276,10.474)-pin(x,y,1.42,10,11)
            check(ring,lid+clamp+detail,'insulation ring')
            check(ring,ring-clamp.translate((0,0,.2)),'ring support')
            check(ring,ring-detail.translate((0,0,-.2)),'carrier under ring')
    for x0,x1,y0,y1 in [(-2.60,-1.86,24,30),(21.36,22.10,24,30),
                       (1,5,50.26,51.40),(14.5,18.5,50.26,51.40)]:
        pad=block(x0,x1,y0,y1,12.076,12.419)
        check(pad,lid+clamp+detail,'upper pad')
        check(pad,pad-lid.translate((0,0,-.345)),'pad to lid')
        check(pad,pad-detail.translate((0,0,.345)),'pad to PCB')
    for i in range(41):
        check(detail.translate((0,0,-i*.4)),lid,'display underside insertion')
    for x,y in spec['screw_xy_mm']:
        tool=pin(x,y,2.0,-14,7.29)
        check(tool,lid+clamp+detail,'driver access')
        check(pin(x,y,2.5,-14,9.299),lid,'installation tip')
        check(pin(x,y,1.65,11.79,12.59),pin(x,y,1.65,11.79,12.59)-lid,'roof')
    # At the final angle withdraw the rear tongues towards the front, then lift.
    # Five 0.8 mm diameter wire ends, kept perpendicular during fastening.
    # These are local keep-outs, not predictions of the closed service loop.
    leads=M()
    for y in (5.18,7.72,10.26,15.34,17.88):
        leads+=pin(-1.25,y,.40,-16,10.475)
    check(leads,lid+clamp,'lead slots')
    target=detail+lid+leads
    for n,k in enumerate(poses(clamp,spec)):
        check(k,target,('retainer path',n))
    print('underside insertion OK 41, retainer poses',n+1,flush=True)

def poses(clamp,spec):
    a=spec['tilt_deg']
    slide=spec['travel_mm']
    for n in range(31):
        t=n/30
        placed=clamp.translate((0,0,-7.8)).rotate((t*a,0,0)).translate((0,0,7.8+t*.45))
        yield placed
    for n in range(1,34):
        yield placed.translate((0,-slide*n/33,0))
    for n in range(1,42):
        yield placed.translate((0,-slide,-n*.38))
