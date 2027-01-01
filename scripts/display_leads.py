"""Constant-length service loops for five loose wires. Dimensions in mm."""
from math import pi, sin, cos, hypot, atan
from manifold3d import Manifold as M, OpType

def leads():
    # Loop passes around the inner edge of the right PCB to underside J3.
    # This model neglects gravity, stiffness and contact with the solder fillets.
    for i,start_y in enumerate((5.18,7.72,10.26,15.34,17.88)):
        # A shallow S below the carrier fans the bundle away from the PCB edge.
        # Two tangent arcs meet at the midpoint and end vertically.
        terminal=-1.25
        shift_x,drop=1.25,4.0
        arc=(drop**2+shift_x**2)/(4*shift_x)
        sweep=2*atan(shift_x/drop)
        ax,ay,az=terminal-shift_x,start_y,10.50
        bx,by,bz=2.2,15.92+i*2.54,-1.6
        length=hypot(bx-ax,by-ay)
        z=-10.65
        radius=2.5
        assert z+radius<bz-1.0 and length>2*radius
        # Each 90 degree bend joins a straight vertical to a horizontal run.
        def point(d,h):
            return (ax+(bx-ax)*d/length,-ay-(by-ay)*d/length,h)
        assert arc>=radius
        start=az-6
        assert start-drop>z+radius
        path=[(terminal,-ay,az)]
        for n in range(9):
            a=sweep*n/8
            path.append((terminal-arc*(1-cos(a)),-ay,start-arc*sin(a)))
        for n in range(7,-1,-1):
            a=sweep*n/8
            path.append((ax+arc*(1-cos(a)),-ay,start-drop+arc*sin(a)))
        for n in range(13):
            a=pi*n/24
            path.append(point(radius*(1-cos(a)),z+radius*(1-sin(a))))
        for n in range(13):
            a=pi*n/24
            path.append(point(length-radius+radius*sin(a),z+radius*(1-cos(a))))
        path.append(point(length,bz))
        yield path,az+bz-2*z+length+(pi-4)*radius+2*arc*sweep-drop

def tubes(paths):
    # Circumscribed keep-out for OD 0.55 including chord error.
    ball=M.sphere(.30,16)
    for path,_ in paths:
        points=[ball.translate(v) for v in path]
        yield M.batch_boolean([M.batch_hull([a,b]) for a,b in zip(points,points[1:])],OpType.Add)


def verify(pcb,under,display,fixings,check,plate):
    # Both ends now travel with the plate. No loop motion relative to J3.
    curves=list(leads())
    print('nominal flexible lengths', [round(length,2) for _,length in curves])
    parts=list(tubes(curves))
    wires=M.batch_boolean(parts,OpType.Add)
    gap=min(t.min_gap(other,1.) for j,t in enumerate(parts) for other in parts[j+1:])
    guard=M.cube((1.5,13,.8)).translate((1.45,-27,-2))
    clip=M.cube((22,40,25.1)).translate((-10,-36,-16))
    check(wires-guard,pcb,'J3 loop around edge')
    check(wires,plate+under+fixings,'wires vs plate and components')
    check(wires^clip,display,'wires below solder ends')
    plate_gap=wires.min_gap(plate,3.)
    print('5 wires: separation / plate',round(gap,3),round(plate_gap,3))
    assert gap>=.30 and plate_gap>=.449
    return wires
