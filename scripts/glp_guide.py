"""Low profile PCB guide. Run after mechanics.py with python scripts/glp_guide.py.
Dimensions in mm, nominal soldermask top Z0. STL is in installed coordinates.
Print on the upper face to avoid bridging the lip. Remove any first-layer flare.
"""
from itertools import product
from math import sin, cos, radians

from ball_trial import read, desk
from mechanics import box, disk, save, point, layout, M, cfg
from electronics import components, edge
from shapely.geometry import Polygon, box as rect

BACK, FRONT = 64., 81.65
Y = 73.125
TAPE, LIP_BASE, TOP = .10, 1.30, 2.50
BORE, RELIEF = 14., 15.30
TRIM_Y = 82.40

def assembly(side):
    xy=[point(k) for k in layout[side]['thumb_keys']]
    assert all(y==Y for x,y in xy)
    xs=sorted(x for x,y in xy)
    assert all(b-a==19 for a,b in zip(xs,xs[1:]))
    x0,x1=xs[0]-9.25,xs[-1]+9.25
    w=x1-x0
    tx=(x0+x1)/2
    guide=box(tx,(BACK+FRONT)/2,TAPE,w,FRONT-BACK,TOP-TAPE)
    # R0.65 outside corners. Do not round the fit faces.
    guide=guide.slice(1).offset(-.65).offset(.65,quality=48).extrude(TOP-TAPE).translate((0,0,TAPE))
    for x in xs:
        guide-=box(x,Y,0,BORE,BORE,TOP+1)
        guide-=box(x,Y,0,RELIEF,RELIEF,LIP_BASE)
    # Tape only on rails. No film. Same tape height everywhere, no overlaps.
    tape=box(tx,64.75,0,w-1,1,TAPE)
    for x in [x0+.80,x1-.80]:
        tape+=box(x,Y,0,1,15,TAPE)
    for a,b in zip(xs,xs[1:]):
        tape+=box((a+b)/2,Y,0,3,15,TAPE)
    return guide,tape,tx,xs

def check(side):
    guide,tape,tx,xs=assembly(side)
    save(guide,side+'-glp-guide')
    guide=read(side,'glp-guide')
    plate=read(side,'plate')
    cover=read(side,'cover')
    tray=desk(read(side,'tray'),True)
    trim=read(side,'trim').translate((tx,-88,-1.2))
    assert abs(trim.bounding_box()[4]+TRIM_Y)<.005,trim.bounding_box()
    # STL coordinates are in the board frame. Report the heights seen on
    # the desk, including the actual rolled top edge of the installed trim.
    a=radians(cfg['tilt_deg'])
    def height(y,z):
        return (z-cfg['floor']+cfg['seat_thickness'])*cos(a)+(cfg['seat_y']-y)*sin(a)
    trim_y=-trim.bounding_box()[1]
    assert abs(trim_y-88)<.005 and abs(guide.bounding_box()[5]-TOP)<.005
    heights=(height(Y,plate.bounding_box()[5]),height(Y,guide.bounding_box()[5]),
             height(trim_y,.4),desk(trim).bounding_box()[5])
    print(side,'desk mm: front MX, thumb guide, trim bevel vertex, trim top',
          *(round(v,2) for v in heights))
    assert 0 < heights[2] < heights[3] < heights[1] < heights[0]
    part=guide+tape
    land=guide.slice(.15)
    assert (tape.slice(.05)-land).area()<1e-4
    assert abs((guide^tape).volume())<1e-4
    print('tape area mm²',round(tape.volume()/TAPE,2))
    perimeter=rect(xs[0]-9.25,BACK,xs[-1]+9.25,FRONT)
    assert Polygon(edge(side)).contains(perimeter)
    print('edge distance mm',round(perimeter.distance(Polygon(edge(side)).exterior),3))
    selected=[p for p in components(side) if p.value=='MX-HS-0' and p.y==Y and p.x in xs]
    assert sorted((p.x,p.y) for p in selected)==[(x,Y) for x in xs]
    for p in selected:
        bores={(u,v,d) for _,_,u,v,_,_,d,_ in p.pins if d}
        assert bores=={(0,0,5),(-5.08,0,1.7),(5.08,0,1.7),(-3.81,-2.54,3),(2.54,-5.08,3)}
        for u,v,d in bores:
            assert (disk(p.x+u,Y+v,0,d/2,2.5)^part).volume()<1e-5
    print('guide to plate, cap',round(guide.min_gap(plate,5),4),round(5.3-TOP,3))
    assert guide.min_gap(plate,5)>.99
    # Nominal clip envelope (deployed), body and shoulder, nominal only.
    # Lip edge motion while retracting the clips is not available in the drawing.
    # Nominal KS-33B drawing pp. 5 and 8. The 14 mm wall is a contact fit.
    head,release,stationary=M(),M(),M()
    tip_clear=M()
    for x in xs:
        deployed=box(x,Y,0,14.65,14.65,1.30)
        waist=box(x,Y,1.30,14,14,1.20)
        cap=box(x,Y,2.50,15.2,15.2,7)
        switch=deployed+waist+cap
        assert (switch^part).volume()<1e-4
        # Vertical LED window is unobstructed by the guide or bonding tape.
        assert box(x+.34,Y+5.15,0,4.60,2.20,4).min_gap(part,2)>.74
        # Approximate puller access outside a 15.0 mm housing.
        stationary+=box(x,Y,2.50,15,15,7)
        head+=box(x,Y,2.50,15.2,15.2,28)
        # Puller tips from above at both side faces. Tips pressed against the body.
        for sign in (-1,1):
            release+=box(x+sign*7.70,Y,2.50,.40,4,28)
            tip_clear+=box(x+sign*7.75,Y,2.50,.30,4,28)
    assert (release^stationary).volume()<1e-4
    assert (tip_clear^head).volume()<1e-4
    assert tip_clear.min_gap(plate,4)>.09
    # Do not assume an ordinary puller will fit the outer rail at the end keys.
    print('upper access to plate: housing, 0.4 mm tips',round(head.min_gap(plate,4),3),round(release.min_gap(plate,4),3))
    assert head.min_gap(plate,4)>.39
    assert release.min_gap(plate,4)>.09
    too_thick=box((max(xs)+8.) if side=='left' else (min(xs)-8.),Y,2.50,.8,4,28)
    print('0.8 mm tip outer rail clash mm³',round((too_thick^plate).volume(),3))
    # +0.35 included as a screen. Continuous trim insertion bounding volume includes lift.
    opening=box(tx,(TRIM_Y+110.5)/2,.9,max(xs)-min(xs)+19.6,110.5-TRIM_Y,1.85)
    poses=list(product([-.35,0.,.35],repeat=3))
    for n,obj in [('trim sweep',opening),('trim',trim),('cover',cover),('tray',tray)]:
        best=min((part.translate(t).min_gap(obj,8),t) for t in poses)
        print(n,round(best[0],3),best[1])
        assert best[0]>.39,(n,best)

def coupons():
    # The left outermost key is the tightest puller check. Keep its outer
    # perimeter and both lip heights. The adjacent divider ends at midpitch.
    guide,_,_,xs=assembly('left')
    x=xs[-1]
    coupon=guide^box(x-.125,Y,0,18.75,22,3)
    coupon=coupon.translate((-x,Y,-TAPE))
    save(coupon,'glp3-guide-test')
    # Dry fit only. Slots face the operator; the notch is at the rear left.
    def blank(h):
        return box(0,0,0,22,22,h)-box(-10.5,-10.5,-1,4,4,4)
    seat=blank(1.60)
    parts={p.ref:p for p in components('left')}
    sw=parts['SW20']
    assert sw.value=='MX-HS-0' and sw.x==x and sw.y==Y
    for _,_,u,v,_,_,d,_ in sw.pins:
        if d:seat-=disk(u,v,-1,d/2,4)
    led=parts['L20']
    assert not led.value.endswith('-90')
    outline=box(led.x-x,led.y-Y,-1,3.1,2.7,4).slice(0).offset(.40,quality=48)
    seat-=outline.extrude(4).translate((0,0,-1))
    save(seat,'glp3-pcb-test')
    width=layout['thumb_switch']['plate_clearance_mm']
    gauge=blank(1.5)-box(0,0,-1,width,width,4)
    save(gauge,'glp3-plate-test')
    # Re-read all three solids with the production tape and plate spacing.
    plate=read('glp3','plate-test').translate((0,0,3.5))
    pcb=read('glp3','pcb-test').translate((0,0,-1.6))
    frame=read('glp3','guide-test').translate((0,0,TAPE))
    assert .999 < frame.min_gap(plate,2) < 1.001
    assert .099 < frame.min_gap(pcb,2) < .101
    assert (box(0,0,2.5,15.2,15.2,5)^plate).volume()<1e-5
    assert len(pcb.slice(-.8).to_polygons())==7

if __name__=='__main__':
    coupons()
    for side in ('left','right'):
        check(side)
