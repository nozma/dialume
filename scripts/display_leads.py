"""Constant-length service loops for five loose wires. Dimensions in mm."""
from math import pi, sin, cos, hypot
from manifold3d import Manifold as M, OpType

def leads(lift=0,shift=(0,0,0)):
    # Loop passes around the inner edge of the right PCB to underside J3.
    # This model neglects gravity, stiffness and contact with the solder fillets.
    assert 0<=lift<=10
    dx,dy,dz=shift
    dy=-dy  # CAD Y points away from the operator
    for i,start_y in enumerate((5.18,7.72,10.26,15.34,17.88)):
        ax,ay,az=-1.25,start_y,10.475+lift
        bx,by,bz=2.2+dx,15.92+i*2.54+dy,-1.6+dz
        baseline=hypot(3.45,15.92+i*2.54-start_y)
        length=hypot(bx-ax,by-ay)
        z=-10.65+(lift+dz+length-baseline)/2
        radius=2.5
        assert z+radius<bz-1.0 and length>2*radius
        # Each 90 degree bend joins a straight vertical to a horizontal run.
        def point(d,h):
            return (ax+(bx-ax)*d/length,-ay-(by-ay)*d/length,h)
        path=[point(0,az)]
        for n in range(13):
            a=pi*n/24
            path.append(point(radius*(1-cos(a)),z+radius*(1-sin(a))))
        for n in range(13):
            a=pi*n/24
            path.append(point(length-radius+radius*sin(a),z+radius*(1-cos(a))))
        path.append(point(length,bz))
        yield path,az+bz-2*z+length+(pi-4)*radius

def tubes(paths):
    # Circumscribed keep-out for OD 0.55 including chord error.
    ball=M.sphere(.30,16)
    for path,_ in paths:
        points=[ball.translate(v) for v in path]
        yield M.batch_boolean([M.batch_hull([a,b]) for a,b in zip(points,points[1:])],OpType.Add)


def verify(tray,pcb,under,lid,display,retainer,check):
    from itertools import product
    ref=[length for _,length in leads()]
    print('nominal flexible lengths', [round(x,2) for x in ref])
    # The two straight tails end against their respective solder faces.
    # Cap the test volume inboard of these intended contacts only.
    guard=M.cube((1.5,13,.8)).translate((1.45,-27,-2))
    clip=M.cube((22,40,25.1)).translate((-10,-36,-16))
    local=tray+under
    for i in range(21):
        h=i*.5
        curves=list(leads(h))
        for j,(pts,length) in enumerate(curves):
            assert abs(length-ref[j])<1e-6
        # During straight lift the vertical runs are invariant in XY, and the
        # same two bends translate upwards by half the lift. Check the extrema
        # and an intermediate pose with full mesh booleans.
        if i not in (0,10,20):continue
        parts=list(tubes(curves))
        wires=M.batch_boolean(parts,OpType.Add)
        for j,t in enumerate(parts):
            for other in parts[j+1:]:check(t,other,'individual wires')
        check(wires,local,('wires vs lower',h))
        check(wires^clip.translate((0,0,h)),(lid+display+retainer).translate((0,0,h)),('wires vs cover',h))
        check(wires-guard,pcb,'wire loop around edge')
    for offset in product((-.35,.35),repeat=3):
        curves=list(leads(0,offset))
        for j,(pts,length) in enumerate(curves):
            assert abs(length-ref[j])<1e-6
        parts=list(tubes(curves))
        for j,t in enumerate(parts):
            for other in parts[j+1:]:check(t,other,'wire spacing at limits')
        wires=M.batch_boolean(parts,OpType.Add)
        check(wires,tray+under.translate(offset),'wires vs lower at limits')
        check(wires^clip,lid+display+retainer,'wires vs cover at limits')
        check(wires-guard.translate(offset),pcb.translate(offset),'wires vs floating PCB')
    print('5 lead paths: fixed lengths 21 lifts, solids at 0/5/10 mm and 8 travel corners')
