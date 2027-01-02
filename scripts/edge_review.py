"""J2 edge distance, cover fastener and SW13 stiffness. CAD and linear estimates only."""
import argparse
from itertools import product
import numpy as np
import shapely as sh
from electronics import cfg, components, edge, point, layout
from ball_trial import read, desk
from mechanics import disk, box, optics, CS
import mx_flex as flex


def connectors():
    for side in ('left','right','sensor'):
        pcb=sh.Polygon(edge(side))
        p=next(p for p in components(side) if p.ref=='J2')
        def margin(extra):
            # Closed FH12, centred on the nominal body. Reverse the opening on B.Cu.
            y=p.y+(1.6 if side=='sensor' else -1.6)
            w,d=3.55+extra,2.8+extra
            body=sh.box(p.x-w,y-d,p.x+w,y+d)
            assert pcb.contains(body)
            return body.distance(pcb.boundary)
        pads=[sh.box(p.x+x-w/2,p.y+y-h/2,p.x+x+w/2,p.y+y+h/2)
              for _,_,x,y,w,h,_,_ in p.pins]
        assert all(pcb.contains(a) for a in pads)
        print(side,'J2 nominal / enlarged / land (mm)', np.round([
            margin(0),margin(.15),min(a.distance(pcb.boundary) for a in pads)],3))
        assert margin(0)>=2.799 and margin(.15)>=2.649


def boss():
    s=cfg['cover_mount']
    x,y=62-s['offset'],s['rows'][-1]
    tray=desk(read('left','tray'),True)
    cover=read('left','cover')
    split=s['seat']
    seat=split+s['engagement']-s['length']
    def ring(z,h,r,bore):
        return disk(x,y,z,r,h)-disk(x,y,z-.02,bore,h+.04)
    # Polygonal bores and STL conversion: allow 0.01 mm at a test surface.
    for obj,part in [(tray,ring(seat+.01,1.8,2.44,1.48)),
                     (tray,ring(.01,split-.02,2.49,1.46)),
                     (cover,ring(split+.01,s['depth'],2.99,s['pilot']/2+.01))]:
        assert (part-obj).volume()<1e-5
    shell=ring(1.,1.,3.50,s['clearance']/2)
    fraction=(tray^shell).volume()/shell.volume()
    # Measure the planar cut directly across the shaft in the exported part.
    inside=(box(x+2.1,y,1,1.2,.1,1)^tray).bounding_box()[3]-x
    web=inside-s['clearance']/2
    print('boss web mm, retained area, nominal mean stress factor',web,fraction,1/fraction)
    assert web>=1.04 and fraction>.89


def travel():
    for side in ('left','right'):
        x,y=point(layout[side]['trackball'])
        sensor=optics(side,cfg['ball_diameter'][side]/2)[0].translate((x,-y,cfg['floor']))
        board=CS([[(u,-v) for u,v in reversed(edge(side)[:-1])]]).extrude(1.6).translate((0,0,-1.6))
        plate=read(side,'plate')
        poses=list(product((-.35,0.,.35),repeat=3))
        for name,moving in [('plate',plate),('board',board)]:
            gap=min(sensor.min_gap(moving.translate(t),3) for t in poses)
            print(side,'sensor to',name,gap)
            assert gap>.30
        tray=desk(read(side,'tray'),True)
        rear=board^box(62,0,-2,150,4,3)
        rear_gap=min(tray.min_gap(rear.translate(t),1) for t in poses)
        print(side,'rear PCB to tray',rear_gap)
        assert rear_gap>.30
        if side=='left':
            web=desk(read(side,'tray'),True)^box(-3.6,62,0,5,10,5.5)
            gap=min(web.min_gap(board.translate(t),1) for t in poses)
            print('left board to Y62 boss',gap)
            assert gap>.30


def rim():
    poly=flex.outline('left',False)
    ref=poly.union(sh.box(23.,55.4,29.,56.))
    # Independently model a simply supported strip with a midpoint force.
    # Integrate M^2/EI along the changing rim width using actual STL slices.
    x=np.linspace(21.70,35.80,1411)[1:-1]
    arm=np.minimum(x-21.70,35.80-x)/2
    def strip(p):
        lines=sh.linestrings(np.stack([np.c_[x,x*0+54.05],np.c_[x,x*0+56]],axis=1))
        width=sh.length(sh.intersection(lines,p))
        assert width.min()>=1.449
        return .5*np.sum(arm**2/(2000*width*1.5**3/12))*.01
    print('rim only, midpoint deflection mm',strip(ref),strip(poly))
    key=np.nonzero(np.all(np.isclose(flex.sites('left'),[28.75,47]),axis=1))[0].item()
    for h in (.5,.25):
        board=flex.reduce_sheet('left',True,h)
        pair=[flex.reduce_sheet('left',False,h,poly=p) for p in (ref,poly)]
        for modulus in (2.,22.):
            print('plate GPa',modulus)
            peak=0.
            for support,tilt,scale in [(5,True,1),(1,True,1),(20,True,1),
                                        (5,False,1),(5,True,.5),(5,True,1.5)]:
                a,b=[flex.response(plate*(modulus/2.),board,support=support,tilt=tilt,scale=scale)[0]
                     for plate in pair]
                if (support,tilt,scale)==(5,True,1):
                    print('mesh, SW13 mm, max change mm',h,a[key],b[key],max(abs(b-a)))
                peak=max(peak,max(abs(b-a)))
            print('max change across scenarios mm',peak)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--flex',action='store_true')
    connectors()
    boss()
    travel()
    if parser.parse_args().flex:rim()
