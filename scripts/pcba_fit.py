"""Feasibility envelopes only; run PYTHONPATH=scripts python scripts/pcba_fit.py."""
from itertools import product,combinations
import sys
from manifold3d import OpType
from mechanics import M, box,disk,cfg,components,link_hardware,optics,point,layout
from mcu_fit import boxes, verify_header
from ball_trial import read,desk
from electronics import rotate_xy,supply_body,is_sensor_supply,on_back
from closure import cases,LIFT_POSITIONS
from ffc import cable
def dims(p):
    # U12 is TSSOP-16 (SN74LVC138APWR). Include leads and mould clearance.
    # Dimensions are design envelopes, not component measurements.
    if p.ref=='U15':return (2.5,2.5,.8)
    if p.ref=='U16':return (2.45,3.1,1.25)
    if p.ref=='FB1':return (3.6,2.4,1.6)
    if p.value=='1N4148W-90':return (1.85,4.6,1.55)
    if p.ref=='R38':return (1,2.45,1)
    if p.ref=='C39':return (5,9.5,2.05)
    if p.ref in ('C35','C36','C37','R35','R39'):return (1.5,3,1.7)
    if p.ref=='U12':return (6.65,5.1,1.4)
    if p.ref in ('U13','U14'):return (3.8,3.1,1.6)
    if p.ref.startswith('L'):return (2.9,6,1.25) if p.value.endswith('-90') else (6,2.9,1.25)
    if p.value.endswith('0402'):return (1.2,.7,.75)
    if p.value.endswith('0603'):return (1.8,1,1)
    if p.ref in ('U3','U8'):return (2.6,2.45,1.25)
    # Semtech C81598 rev. dimensional limits 3.85 x 1.65 x 1.15.
    if p.ref=='D91':return (2.5,1.5,1.7)
    if p.ref.startswith('D'):return (4.1,1.85,1.55)
    if p.ref in ('U2','Q1','U7','U9','U10','U11'):return (3.8,3.1,1.6)
    if is_sensor_supply(p.ref):return supply_body(p.ref)
    if p.ref in ('R30','R31','C30'):return (1.8,1,1)
    if p.ref[0] in 'CR':return (2.5,1.5,1.7)
def merge(items):return M.batch_boolean(list(items),OpType.Add)
def socket(p,angle):
    pads=[(-8.70,-3.85,-6.03,-1.23),(4.76,-6.39,7.44,-3.77),(-6.13,-4.94,-1.45,-.77),(-4.30,-6.86,4.90,-2.67),(-2.,-5.4,1.45,-2.5)]
    shape=[]
    for x1,y1,x2,y2 in pads:
        u,v=rotate_xy((x1+x2)/2,(y1+y2)/2,angle)
        w,d=rotate_xy(x2-x1,y2-y1,angle)
        shape.append(box(p.x+u,p.y+v,-3.90,abs(w)+.24,abs(d)+.24,2.30))
    u,v=rotate_xy(-4.17,-4.84,angle)
    shape.append(disk(p.x+u,p.y+v,-3.9,2.14,2.30))
    return merge(shape)

def switch_under(p):
    """South-facing socket, centre post and both uncut locating pins.

    Depths are measured from the top of a 1.6 mm PCB. The two electrical
    contacts enter the socket instead of extending through to the case.
    """
    assert p.value=='MX-HS-0',p.ref
    features=[socket(p,0)]
    posts={(0.,0.,5.),(-5.08,0.,1.7),(5.08,0.,1.7)}
    for num,_,u,v,_,_,dr,_ in p.pins:
        if num or dr==3.:
            continue
        posts.remove((u,v,dr))
        depth=3.4
        features.append(disk(p.x+u,p.y+v,-depth,dr/2,depth-1.6))
    assert not posts,(p.ref,posts)
    return merge(features)

def led_windows(side):
    """Check the generated Edge.Cuts against package, switch and PCB pad geometry."""
    import re
    from electronics import edge
    from rgb_board import window
    from shapely.geometry import Point, Polygon, box as rectangle
    from shapely.ops import unary_union
    parts={p.ref:p for p in components(side)}
    outline=Polygon(edge(side))
    thumbs={tuple(point(k)) for k in layout[side]['thumb_keys']}
    def rect(x,y,w,d):
        return rectangle(x-w/2,y-d/2,x+w/2,y+d/2)
    pads={}
    for p in parts.values():
        pads[p.ref]=unary_union([Point(p.x+u,p.y+v).buffer(w/2,quad_segs=64) if drill else
                                rect(p.x+u,p.y+v,w,h) for _,_,u,v,w,h,drill,_ in p.pins])
    nearest=[]
    for p in parts.values():
        if not p.ref.startswith('L'):continue
        x,y=p.x,p.y
        turn=p.value.endswith('-90')
        w,h=(3.50,3.90) if turn else (3.90,3.50)
        hole=rect(x,y,w-.8,h-.8).buffer(.4,quad_segs=64)
        # Test the emitted arcs/segments; led_fit_board.py ties these to the KiCad file.
        edges=[]
        window(p,edges,[])
        assert len(edges)==8
        for piece in edges:
            coords=re.findall(r'\((?:start|mid|end) ([-.\d]+) ([-.\d]+)\)',piece)
            assert len(coords)==(3 if 'gr_arc' in piece else 2)
            for a,b in coords:
                assert hole.boundary.distance(Point(float(a)-25,float(b)-25))<1e-4
        # 3.20 x 2.80 +/-0.10, plus 0.10 placement allowance per side.
        body=rect(x,y,w-.4,h-.4)
        assert hole.covers(body) and hole.boundary.distance(body)>.116
        assert abs(hole.distance(pads[p.ref])-.45)<1e-5
        footprint=hole.union(pads[p.ref])
        assert outline.covers(footprint)
        assert outline.boundary.distance(footprint)>.299
        for name,pad in pads.items():
            if name==p.ref:continue
            nearest.append((hole.distance(pad),p.ref,name))
        sw=parts['SW'+p.ref[1:]]
        assert sw.value=='MX-HS-0' and y>sw.y
        if (sw.x,sw.y) in thumbs:
            # Gateron KS-33B p.8 PCB layout, rotated 180 degrees.
            aperture=rect(sw.x+.34,sw.y+5.15,4.60,2.20)
            assert aperture.contains(Point(x,y).buffer(1.0))
    print(side,'LED window to adjacent pad',min(nearest))
    assert min(nearest)[0]>=.299

def evaluate(s,full=False):
    # All gaps saturate at 1 mm, a lower bound for larger clearances.
    led_windows(s)
    smd={}; oth={}; holes={}; switches={}; faults=[]
    for p in components(s):
        x,y=p.x,p.y
        if dims(p):
            w,d,h=dims(p)
            smd[p.ref]=box(x,y,-1.6-h,w,d,h)
            if not on_back(s,p) and p.ref!='R20': faults.append((p.ref,'F.Cu'))
            continue
        if p.ref.startswith('SW'):
            switches[p.ref]=switch_under(p)
        elif p.ref=='U1':
            verify_header(s,p)
        elif p.ref=='J1':
            assert not on_back(s,p)
            oth[p.ref]=box(x,y,0,6.6,13,5.6)+box(x,-.9,0,5.5,2.5,5.6)
        elif p.ref=='J2':
            oth[p.ref]=box(x,y-.95,-3.9,8.6,5.9,2.3)
            for sign in (-1,1):oth[p.ref]+=box(x+sign*2.575,y-4.15,-3.9,.75,.5,2.3)
        elif p.ref.startswith('JP'):
            from electronics import JUMPER_SIZE
            w,d,h=JUMPER_SIZE
            oth[p.ref]=box(x,y,-1.6-h,w,d,h)
        elif p.ref=='JB1':
            # Straight variant only. Check the mating header against the
            # components shared with the split variant, not against J1.
            oth[p.ref]=box(x,y+3.81,-4.1,2.54,10.16,2.5)
        elif p.ref.startswith('H'):
            oth[p.ref]=link_hardware(x,y)[2]
        else:
            for i,(num,net,dx,dy,w,d,dr,label) in enumerate(p.pins):
                if not dr:continue
                holes[f'{p.ref}.{i}']=disk(x+dx,y+dy,-3.8,w/2,2.2)
    for i,(name,colour,x,y,z,w,d,h) in enumerate(boxes(s)):
        oth[f'{name}{i}']=box(x,y,z,w,d,h)
    print(s,'SMD count incl. R20 placeholder, excluding J1/J2',len(smd),'front:',faults,flush=True)
    def gap(a,b,n,m):
        g=a.min_gap(b,1)
        if g<1e-5:
            v=(a^b).volume()
            if v>1e-6:
                print('CLASH',s,n,m,g,'volume',v,(a^b).bounding_box(),flush=True);faults.append((n,m))
        return (round(g,4),n,m)
    near=[gap(a,b,n,m) for (n,a),(m,b) in combinations(smd.items(),2)]
    assert len(switches)==(20 if s=='left' else 18)
    for d in (oth,holes,switches):
        near.extend(gap(a,b,n,m) for n,a in smd.items() for m,b in d.items())
    near.extend(gap(a,b,n,m) for n,a in switches.items() for m,b in oth.items())
    near.extend(gap(a,b,n,m) for (n,a),(m,b) in combinations(switches.items(),2))
    print('nearest',sorted(near)[:15],flush=True)
    union=merge(smd.values())
    tray=desk(read(s,'tray'),True)
    cover=read(s,'cover')
    shell=tray+cover
    if s=='right':
        from display_leads import parts
        joint=merge(parts())
        print('J3',gap(union,joint,s,'J3'))
        for key,(x,y) in cfg['right_spacers']['xy_mm'].items():
            driver=disk(x,y,-26.61,2,24)
            print('driver',key,gap(union,driver,key,'driver'))
    # Work on the bare PCBA before seating U1, switches and the bridge.
    # Include the socket bodies and exclude the diode being soldered.
    # J2 signal leads exit towards +Y. Approach their exposed toes instead
    # of the pad centres, which lie partly underneath the housing.
    fixtures=union+merge(socket(p,0) for p in components(s) if p.ref.startswith('SW'))
    access={}
    tails=[]
    for p in components(s):
        if p.ref.startswith(('EC','TP','J3','J1','J2','JP','JB','D91')):
            for num,net,dx,dy,w,d,dr,label in p.pins:
                if not num:continue
                top=on_back(s,p) if dr else not on_back(s,p)
                target=fixtures
                if p.ref=='D91':
                    target=fixtures-smd['D91']
                if p.ref=='J2' and not num.startswith('MP'):
                    assert not top and abs(dy-1.85)<1e-6 and d>=1.30
                    tool=disk(p.x+dx,p.y+dy+.50,-4.6,.20,3.)
                    tails.append(tool)
                else:
                    tool=disk(p.x+dx,p.y+dy,0 if top else -20,.5,18.4)
                access[p.ref+'.'+str(num)]=gap(target,tool,p.ref,num)
    print('normal tip approach vs PCBA',min(access.values()))
    assert len(tails)==6
    tip=merge(tails)
    plastic=tip.min_gap(oth['J2'],1)
    nearby=tip.min_gap(fixtures,2)
    print(s,'J2 tip to housing / PCBA',round(plastic,3),round(nearby,3))
    assert plastic>=.149 and nearby>=.19,(s,plastic,nearby)
    if s=='right':
        print('C1 vs header',gap(smd['C1'],oth['Header2'],'C1','header'))
    for n in (1,2):
        jump=oth['JP'+str(n)]
        print('JP',n,gap(union,jump,'smd',str(n)))
    x,y=point(layout[s]['trackball'])
    r=cfg['ball_diameter'][s]/2
    board,lead=optics(s,r)
    optic=(board+lead).translate((x,-y,cfg['floor']))
    for name,target in [('shell',shell),('optics',optic)]:
        gp=min((gap(union.translate(t),target,t,name) for t in product([-.35,0,.35],repeat=3)))
        print(name,gp,flush=True)
    if full:
        from sensor_fit import verify
        verify(s,tray,cover,read(s,'plate'))
        # The cover is off during main board descent. The bare cover is
        # lowered after the internal assembly is seated.
        gl=[];gd=[];gc=[]
        for i,(t,a) in enumerate(cases(s,cfg)):
            moved=union.translate(t)
            ribbon=cable(s,cfg,a,t)
            gl.append(gap(moved,ribbon,t,'FFC'))
            if i<LIFT_POSITIONS:gd.append(gap(moved,tray+optic,t,'insertion'))
        for j in range(51):
            gc.append(gap(union,cover.translate((0,0,.5*j)),j,'cover'))
        assert (len(gl),len(gd),len(gc))==(67,41,51)
        print('cover',len(gc),min(gc))
        print('FFC',len(gl),min(gl),'insertion',len(gd),min(gd),flush=True)
    return faults
if __name__=='__main__':
    # Sensor U1 is installed from the front after the back-side passives.
    # Verify tool access to all 16 solder joints before mounting the lens.
    from sensor_fit import passives
    chip,=[p for p in components('sensor') if p.ref=='U1']
    assert len(chip.pins)==16
    tool=merge(disk(chip.x+dx,chip.y+dy,-4.6,.5,3) for _,_,dx,dy,*_ in chip.pins)
    clearance,near=min((tool.min_gap(box(x+8,y+6,-1.6-h,w,d,h),3),r)
                 for r,x,y,w,d,h in passives())
    print('PMW3610 solder tip to passives',round(clearance,3),near)
    assert clearance>.5
    faults=[evaluate(side,'--full' in sys.argv) for side in ('left','right')]
    assert not any(faults),faults
