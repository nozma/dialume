"""Check the generated, re-imported split solids, turning the tray back into CAD coordinates."""
from itertools import product
import sys
import mechanics as cad
from mechanics import box,disk,check
from mcu_fit import boxes,location
from pcba_fit import merge,dims,socket
from electronics import components,edge as outline
from ball_trial import read,desk
from mechanics import link_hardware,layout,cfg,point
from display_mount import battery_envelope,posts,hardware
from display_leads import parts as leads
from manifold3d import Manifold
def verify(s):
    ps={p.ref:p for p in components(s)}
    x,y=ps['U1'].x,ps['U1'].y-16.51
    j=ps['J1'].x
    shell=desk(read(s,'tray'),True)+read(s,'cover')
    cover=read(s,'cover')
    plate=read(s,'plate')
    # Probe the continuous rear wall except for the two working openings.
    wall=box(62,-1.85,-9.9,122,.2,14.9)
    wall-=box(x,-2,-12,16.1,3,12)+box(j,-5.1,-3.2,12.1,8.2,12.)+box(j,-2.35,-.65,8.3,7.,7.)
    check(wall,wall-shell,'rear wall')
    def gap(a,b,travel=False):
        return min(a.translate(t).min_gap(b,5) for t in (product([-.35,0.,.35],repeat=3) if travel else [(0.,0.,0.)]))
    ox,oy=location(s)
    mcu=merge([box(u+x-ox,v+y-oy,z,w,d,h) for _,_,u,v,z,w,d,h in boxes(s)])
    usb=box(x,y-16.35,-10.4,14,30,6)
    jack=box(j,6.4,0,6.6,13,5.6)+box(j,-.9,0,5.5,2.5,5.6)
    plug=box(j,-17.15,-2.2,10,30,10)
    caps=merge([box(p.x,p.y,5.,18.3,18.3,16) for p in ps.values() if p.ref.startswith('SW')])
    print(s,'jack to plate, cap, plug separation',gap(jack,plate),gap(plug+jack,caps),gap(plug,usb))
    assert gap(jack,plate)>.399 and gap(plug+jack,caps)>.95 and gap(plug,usb)>2.19
    assert len(((plate.translate((0,0,.01)))^cover).decompose())==6
    for label,piece in [('USB',usb),('TRRS',plug),('jack',jack),('MCU',mcu),('caps',caps)]:
        d=gap(piece,shell,True)
        print(s,label,'clearance over 27 poses',round(d,4))
        assert d>.20
    pcb=cad.CS([[(u,-v) for u,v in reversed(outline(s)[:-1])]]).extrude(1.6).translate((0,0,-1.6))
    assert gap(pcb,shell,True)>.1
    if s=='right':
        for ref in ('TP4','TP5','TP6'):
            tp=ps[ref]
            check(disk(tp.x,tp.y,3,1.,3),plate,ref+' access')
    # Vertical module release with PCB out, J1/headers/carrier hardware on the main PCB.
    release=merge([Manifold.batch_hull([b,b.translate((0,0,-15))])
        for _,_,u,v,z,w,d,h in boxes(s) for b in [box(u+x-ox,v+y-oy,z,w,d,h)]])
    neighbours=[]
    sockets=[]
    for r,p in ps.items():
        if r.startswith('SW'):
            assert p.value=='MX-HS-0'
            o=socket(p,0)
            for _,_,a,b,w,h,d,_ in p.pins:
                if d and d!=3 and not (r in cfg['three_pin_mx'][s] and abs(a)==5.08):
                    depth=3.0 if s=='left' and r in ('SW12','SW13') and a==-5.08 else 3.4
                    o+=disk(p.x+a,p.y+b,-depth,d/2,depth-1.6)
            sockets.append((r,o))
            neighbours.append(o)
        if r=='J2':
            j2=box(p.x,p.y-.95,-3.9,8.6,5.9,2.3)
            for sign in [-1,1]:j2+=box(p.x+sign*2.575,p.y-4.15,-3.9,.75,.5,2.3)
            neighbours.append(j2)
        if r.startswith('EC'):
            knob=disk(p.x,p.y,6,7.6,20)
            body=box(p.x,p.y,0,13.4,12.4,6)
            print(r,'knob to cover, body to plate, knob to cap',gap(knob,cover,True),gap(body,plate),gap(knob,caps))
            assert gap(knob,cover,True)>.4 and gap(body,plate)>.75 and gap(knob,caps)>2
            for _,_,u,v,w,h,d,_ in p.pins:
                neighbours.append(disk(p.x+u,p.y+v,-3.8,w/2,2.2))
        if r.startswith('H'):neighbours.append(link_hardware(p.x,p.y)[2])
        if r.startswith('JP') or dims(p):
            w,d,h=dims(p) or (5.4,2.8,8.)
            if s=='left' and r=='JP1':h=7.
            neighbours.append(box(p.x,p.y,-1.6-h,w,d,h))
    assert len(sockets)==(20 if s=='left' else 18)
    for ref,obj in sockets:check(j2,obj,'J2 to '+ref)
    print(s,'J2 to nearest socket',min((round(gap(j2,o),4),r) for r,o in sockets))
    built=merge(neighbours)
    print(s,'module removal, USB vs installed, lower parts to case',gap(release,built),gap(usb,built),gap(built,shell,True))
    assert gap(release,built)>.01 and gap(usb,built)>.01 and gap(built,shell,True)>.01
    if s=='right':
        screen=layout[s]['display']
        seat=screen['plate_mount']
        display=box(9.75,27,8.8,25,50,1.6)+box(9.75,12.8,7,18.1,21.1,1.8)+box(9.75,4.4,4.175,9,8,4.625)+box(9.75,15.7,5.8,15.1,14.7,3)
        for v in (5.18,7.72,10.26,12.8):display+=disk(20.75,v,7.475,.8,1.325)
        display+=battery_envelope(screen)+posts(seat)+merge(hardware(seat))+merge(leads())
        print('display to jack',gap(jack,display))
        assert gap(jack,display)>1.4
    print(s,'PASS')
if __name__=='__main__':
    for side in sys.argv[1:] or ('left','right'):verify(side)
