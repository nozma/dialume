"""A4 landscape RGB fit sheet. Run with PYTHONPATH=scripts python scripts/led_fit_view.py."""
from pathlib import Path
from xml.etree import ElementTree as ET
from electronics import components,edge,cfg
from rgb_board import chains
from html import escape

out=Path(__file__).resolve().parents[1]/'images'/'rgb.svg'
navy='#12324a'; slate='#4d6679'; bg='#edf4f5'; mint='#007769'; pale='#daf0e9'; amber='#a4430b'; warm='#ffebd6'; white='#ffffff'
a=['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">','<rect width="297" height="210" fill="#ffffff"/>','<g font-family="sans-serif" fill="'+navy+'">']
def text(x,y,t,size=2.45,color=navy,anchor='start',bold=False):
    a.append(f'<text x="{x:.4f}" y="{y:.4f}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{color}">{escape(str(t))}</text>')
def rect(x,y,w,h,fill,stroke='none',sw=.14,r=0):
    a.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def circ(x,y,r,fill,stroke='none',sw=.14):
    a.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x,y,u,v,color=slate,w=.14):
    a.append(f'<path d="M{x} {y} L{u} {v}" fill="none" stroke="{color}" stroke-width="{w}"/>')
text(13,10,'DIALUME    /    RGB FIT CHECK',4.5,bold=True)
text(13,15,'A4   /   100%   /   1:1   /   Switch side up   /   USB edge at top   /   All dimensions in mm',2.4,slate)
text(162,10,'SK6803MINI-E-001     •     38 LEDs',3.2,bold=True)
text(162,15,'Pin 1 = GND     /     Orientation from above, not pick-and-place rotation',2.35,slate)
for i,side in enumerate(('left','right')):
    ref={p.ref:p for p in components(side)}
    bx=15+i*145;by=25
    text(bx,21,side.upper()+'    /    '+str(len(chains[side]))+' KEYS',2.7,bold=True)
    text(bx+124,21,'(0,0) at PCB datum    /    X right    /    Y down',2.2,slate,'end')
    a.append(f'<g transform="translate({bx} {by})">')
    pts=' '.join(f'{x:.4f},{y:.4f}' for x,y in edge(side))
    a.append(f'<polygon points="{pts}" fill="{bg}" stroke="{navy}" stroke-width=".18"/>')
    line(-1,0,2,0);line(0,-1,0,2)
    for k in sorted(chains[side]):
        p=ref[f'SW{k}'];q=ref[f'L{k}']
        x,y=p.x,p.y
        low=p.value.startswith('GLP')
        note=abs(q.x-x)>.005 or abs(q.y-y-5.08)>.005
        ink=amber if note else mint
        rect(x,y,14 if low else 14.1,14 if low else 14.1,white,ink,.16)
        if low:rect(x+.34,y+5.15,4.60,2.20,pale,mint,.12)
        for pin,_,dx,dy,w,h,drill,_ in p.pins:
            if drill:circ(x+dx,y+dy,drill/2,bg,slate,.12)
        text(x,y+.70,k,2.15,navy,'middle',True)
        if low:text(x-4.8,y-5.0,'LP',1.65,mint,'middle',True)
        turn=q.value.endswith('-90')
        u,v=q.x,q.y
        rect(u,v,3.50 if turn else 3.90,3.90 if turn else 3.50,warm if note else pale,ink,.15,.4)
        for pin,_,dx,dy,w,h,*_ in q.pins:
            rect(u+dx,v+dy,w,h,navy if str(pin)=='1' else '#a9b8c5')
        line(u-.75,v,u+.75,v,ink,.17);line(u,v-.75,u,v+.75,ink,.17)
    if side=='left':
        for enc in ('EC1','EC2'):
            p=ref[enc];circ(p.x,p.y,7.6,'none',slate,.16);text(p.x,p.y+.65,enc,2.1,slate,'middle')
    a.append('</g>')
    cols=[0,17,34,51,68,85,104,119]
    for dx,title in zip(cols,('SW / L','SW X','SW Y','LED X','LED Y','ANGLE','TYPE','CHAIN')):
        text(bx+dx,116,title,2.25,bold=True)
    for j,k in enumerate(sorted(chains[side])):
        p=ref[f'SW{k}'];q=ref[f'L{k}']
        note=abs(q.x-p.x)>.005 or abs(q.y-p.y-5.08)>.005
        y=121+3.67*j
        if note or not j%2:rect(bx+64,y-.88,132,3.67,warm if note else bg)
        fmt=lambda f:f'{f:.3f}'
        vals=(k,fmt(p.x),fmt(p.y),fmt(q.x),fmt(q.y),q.value.split('-')[-1]+'°','GLP3' if p.value.startswith('GLP') else 'MX',chains[side].index(k)+1)
        for dx,v in zip(cols,vals):text(bx+dx,y,v,2.4,amber if note else navy,bold=not dx)
text(15,198,'Orange = offset or reversed LED. Dark pad = pin 1. Check diode and socket clearances in PCB CAD.',2.35,slate)
text(15,202,'Squares show individual switch fit, not the finished plate. The cross marks the center of the routed window.',2.35,slate)
line(185,200,285,200,navy,.24)
for x in range(185,286,10):line(x,198 if x in (185,285) else 199,x,201,navy,.18)
text(235,198,'100 mm',2.2,navy,'middle',True)
a.append('</g></svg>')
out.write_text('\n'.join(a)+'\n',encoding='utf-8')
ET.parse(out)
print(out.name)
