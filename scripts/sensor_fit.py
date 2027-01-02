"""Sensor F.Cu passives in the same PCB frame as the LM18 reference.

Keep the real component check independent of the case cut. A newly moved
part must fit the existing seat and service route, not carve out a new one.
"""
from itertools import product
from manifold3d import Manifold as M
from electronics import cfg, layout, components, on_back, point


def passives():
    """Component centre and body limits, including the mounting height."""
    for p in components('sensor'):
        if not p.ref.startswith(('R','C')):
            continue
        assert not on_back('sensor',p)
        w,d,h = {'0402':(.70,1.20,.70), '0805':(1.45,2.20,1.55)}[p.value.split('-')[-1]]
        if p.pins[0][2] != p.pins[1][2]:
            w,d = d,w
        yield p.ref, p.x-8, p.y-6, w,d,h


def body(x,y,w,d,h,r,extra=0):
    return M.cube((w+2*extra,d+2*extra,h+2*extra), True).translate((x,y,-r-7.4-h/2))


def relief(r):
    # Fixed pockets in the saddle. Check parts against the exported STL
    # separately so edits to the BOM cannot silently enlarge the relief.
    from mechanics import box
    cuts=M()
    for x,y,w,d,h in (
        (.9,2.5,1.55,2.50,1.15), (.7,9.5,1.55,2.50,1.15),
        (1.1,14.4,1.55,2.50,1.15), (15.05,6.77,1.55,2.50,1.15),
        (14.85,9.94,1.55,2.50,1.15), (14.85,16.67,1.55,2.50,1.15),
        (13.35,19.95,2.35,3.85,1.98), (15.2,19.9,1.55,2.50,1.10),
        (13.25,22.9,3.30,2.50,1.15)):
        cuts+=box(x-8,6-y,-r-7.4-h,w,d,h+.4)
    return cuts


def verify(side, tray, lid, plate):
    from electronics import edge
    from manifold3d import CrossSection
    from lm18 import lens
    x,y = point(layout[side]['trackball'])
    s=cfg['sensor']
    r=cfg['ball_diameter'][side]/2
    def orient(q):
        return q.rotate((0,0,s['roll'][side])).rotate((0,-s['incline'][side],0)).rotate((0,0,s['yaw'][side])).translate((x,-y,s['centre_z'][side]))
    main=CrossSection([[(u,-v) for u,v in reversed(edge(side)[:-1])]]).extrude(1.6).translate((0,0,-1.6))
    keepout=lens(0).translate((0,0,-r))
    keepout+=body(0,3.45,12.4,16.6,1.65,r)
    keepout+=body(-3,16.05,8.6,5.9,2.2,r)
    limits=[]
    seen=set()
    solids=M()
    for ref,u,v,w,d,h in passives():
        seen.add(ref)
        part=body(u,v,w,d,h,r)
        assert part.min_gap(keepout,2)>.2,(side,ref,'lens or another part')
        keepout+=part
        solids+=part
        # Before the ball and bearings are fitted. Include 0.05..0.15 mm
        # bond thickness and the full 11 mm slide, then 32 mm vertical lift.
        near=orient(part.translate((0,0,-.05)))
        far=orient(part.translate((0,0,11.05)))
        path=M.batch_hull([near,far])+M.batch_hull([far,far.translate((0,0,32))])
        loaded=M.batch_hull([near,orient(part.translate((0,0,.05)))])
        limits.append((min(path.min_gap(tray,5),loaded.min_gap(lid,5)),ref))
    assert {'C1','C2','C3','C4','C5','C6','C7','C8'} <= seen
    assert min(limits)[0]>.25,(side,min(limits))
    for delta in (-.05,.05):
        parts=orient(solids.translate((0,0,delta)))
        assert parts.min_gap(M.sphere(r+.35,112).translate((x,-y,s['centre_z'][side])),5)>.35
        for shift in product((-.35,0,.35),repeat=3):
            assert parts.min_gap((plate+main).translate(shift),3)>.25
    print(side,'F.Cu sensor parts, limiting gap mm / ref',min(limits))
