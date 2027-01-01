"""DEV-18288 placement and J4 route shared by CAD checks and assembly views.

Dimensions in mm, x right, y toward the user, PCB face z=0. Electrical
coordinates from SparkFun EAGLE; heights and overmoulds are fit assumptions.
"""
from itertools import product
from math import pi
import numpy as np
from manifold3d import Manifold as M, OpType
from electronics import cfg, components


def location(side):
    # Two rows of twelve. Row 2 lies 3.81 mm from the USB end, row 13 at 31.75.
    return cfg['mcu_center_x'][side], .07 + cfg['mcu_y_shift'][side]


def boxes(side):
    """group, colour, center x/y, base z, width/depth/height."""
    x, y = location(side)
    yield 'MCU', 'spark', x, y+16.51, -5.70, 17.78, 33.02, 1.6
    for sign in (-1, 1):
        yield 'Header', 'board', x+sign*7.62, y+17.78, -4.10, 2.54, 30.48, 2.50
    for i in range(4):
        yield 'JP14', 'gold', x+1.778*(i-1.5), y+1.651, -4.10, .9, 3, .005
    yield 'Film', 'film', x, y+2.5, -4.095, 10, 5, .055
    yield 'MCU', 'black', x, y+21.59, -6.85, 7, 7, 1.15
    for dx, colour in [(-5.08,'black'), (5.08,'blue')]:
        yield 'MCU', 'metal', x+dx, y+30.48, -7.1, 2.8, 4.6, 1.4
        yield 'MCU', colour, x+dx, y+30.48, -7.6, 1.8, 2, .5
    yield 'USB', 'metal', x, y+2.33, -9.10, 8.64, 7.35, 3.4
    yield 'MCU', 'black', x, y-1.35, -8.73, 8, .1, 2.65
    yield 'MCU', 'metal', x, y-1.42, -7.61, 6, .1, .42
    yield 'MCU', 'black', x, y+30.415, -8.60, 6.0, 4.25, 2.90
    yield 'Plug', 'cap', x, y+34.27, -8.35, 5.8, 3.46, 2.4


def j4(side):
    p = next(p for p in components(side) if p.ref == 'J4')
    assert [(n,net,label) for n,net,*_,label in p.pins] == [
        ('1','GND','GND'),('2','R0','GP16'),('3','R1','GP17')]
    return [(p.x+a, p.y+b) for num, _, a, b, *_ in p.pins if num]


def wires(side):
    """Insulated portion, from housing exit to J4. Red supply pin omitted."""
    x, y = location(side)
    z = -7.15
    start = y + 36
    turn = start + 7
    radius = 4
    theta = np.linspace(0, pi, 41)
    t = theta[:21]
    for (colour, dx), (end, ty) in zip([('black', 1.5), ('blue', -.5), ('yellow', -1.5)], j4(side), strict=True):
        r = (end-x-dx)/2
        assert r >= 4 and turn-ty >= radius
        points = [(x+dx, start, z)]
        points.extend(zip(x+dx+r*(1-np.cos(theta)), turn+r*np.sin(theta), np.full(41,z)))
        points.extend(zip(np.full(21,end), ty+radius*(1-np.sin(t)), z+radius*(1-np.cos(t))))
        points.append((end, ty, -1.6))
        yield colour, np.array(points), 7 + pi*r + turn-ty-radius + pi*radius/2 + (-1.6-z-radius)


def envelope(side):
    """Conservative bundles covering insulated wire OD 0.80 plus placement slack."""
    dx = np.array(list(product([-.55,.55], repeat=3)))
    points = np.stack([p for _, p, _ in wires(side)])
    # Cover short arc chords (sagitta <0.01); group all three wires across each.
    hulls = []
    for a, b in zip(points.transpose(1,0,2)[:-1], points.transpose(1,0,2)[1:]):
        cloud = np.vstack((a,b))[:,None]+dx
        cloud[:,:,2] = np.minimum(cloud[:,:,2], -1.6)
        hulls.append(M.hull_points(cloud.reshape(-1,3)*[1,-1,1]))
    return M.batch_boolean(hulls, OpType.Add)


def fit(side, shell, obstacles):
    from mechanics import box
    x,y = location(side)
    controller = next(p for p in components(side) if p.ref=='U1')
    actual = sorted((int(n),controller.x+a,controller.y+b) for n,_,a,b,*_ in controller.pins if n)
    expected = [(i+2+13*k,x+sign*7.62,y+3.81+2.54*i) for k,sign in enumerate((1,-1)) for i in range(12)]
    assert len(actual)==24 and np.allclose(actual,expected)
    # Shroud centred on USB-C, fully inserted, no external PCB assumed.
    usb = box(x,y-1.35-15,-10.4,14,30,6)
    plug = box(x,y+36.04,-8.90,7,7,3.2)
    film = box(x,y+2.5,-4.10,10,5,.06)
    lead = envelope(side)
    assert film.min_gap(obstacles,1) >= .239
    # The lower end of the through-hole and its solder crown must not contact
    # either the switch body, Z 0..3.5, or the plate. Allow 1 mm above PCB.
    from mechanics import disk
    for u,v in j4(side):
        cap = disk(u,v,0,.825,1)
        for sw in components(side):
            if sw.ref.startswith('SW'):
                assert cap.min_gap(box(sw.x,sw.y,0,14,14,3.5),1) > .2
    assert controller.value=='DEV-18288'
    for kind,_,u,v,z,w,d,h in boxes(side):
        if kind=='JP14':
            assert abs(u-x)+w/2 < 5 and y < v-d/2 and v+d/2 < y+5
        if kind=='Plug':
            assert (box(u,v,z,w,d,h)-plug).volume() < 1e-6
    assert min(lead.min_gap(obstacles,3),plug.min_gap(obstacles,3)) > .20
    # Boots with the solid portion extending beyond this plug are not modelled.
    # Use a sweep toward the user with the PCB already removed from the tray.
    extraction = box(x,y+39.04,-8.90,7,13,3.2)
    assert extraction.min_gap(obstacles,3) > .20
    poses = list(product([-.35,0,.35],repeat=3))
    gaps = [min(shell.min_gap(s.translate(t),4) for t in poses) for s in (usb,plug,lead)]
    assert min(gaps) > .2, (side,gaps)
    print(side,'DEV-18288: 27 poses USB / SH / leads', np.round(gaps,3),
          'J4 free lengths', np.round([q for _,_,q in wires(side)],2),flush=True)
    return plug + lead + film
