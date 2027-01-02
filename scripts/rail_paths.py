"""Resistive path estimates for the routed positive supply only. No ground / contact / via resistance."""
from collections import defaultdict
from heapq import heappush,heappop
from math import hypot
import re
from electronics import components, root
from power_tracks import TRACK

def paths(side):
    pcb=(root/'hardware'/side/'dialume.kicad_pcb').read_text()
    netid=dict((int(i),k) for i,k in re.findall(r'^\(net (\d+) "([^"]*)"\)',pcb,re.M))
    rails='RAW TX5 RX5 XF XD X5 VLED LED_IN LED_SW BUFIN'.split()
    nodes=defaultdict(set)
    edges=defaultdict(list)
    def node(x,y,layer):return (round(float(x)-25,5),round(float(y)-25,5),layer)
    def connect(a,b,r):
        edges[a].append((b,r));edges[b].append((a,r))
    for line in pcb.splitlines():
        if line.startswith('(segment'):
            x,y,u,v,w,z,n=TRACK.fullmatch(line).groups();n=netid[int(n)]
            if n not in rails:continue
            a,b=node(x,y,z),node(u,v,z)
            nodes[n].update((a,b))
            connect(a,b,hypot(a[0]-b[0],a[1]-b[1])*.01724/35/float(w))
        if line.startswith('(via('):
            x,y,n=re.search(r'\(at (\S+) ([^)]+).*\(net (\d+)\)',line).groups();n=netid[int(n)]
            if n not in rails:continue
            connect(node(x,y,'F'),node(x,y,'B'),0)
    for p in components(side):
        for k,n,dx,dy,w,h,d,_ in p.pins:
            if n not in rails:continue
            for a in nodes[n]:
                if d and hypot(p.x+dx-a[0],p.y+dy-a[1])>w/2:continue
                if abs(p.x+dx-a[0])<=w/2 and abs(p.y+dy-a[1])<=h/2 and (d or a[2]==('F' if p.ref=='J1' else 'B')):
                    connect((p.ref,k),a,0)
    def path(start,end):
        start,end=tuple(start.split('.')),tuple(end.split('.'))
        q=[(0,0,start)];seen=set();count=0
        while q:
            r,_,a=heappop(q)
            if a in seen:continue
            if a==end:return r
            seen.add(a)
            for b,ohm in edges[a]:
                count+=1;heappush(q,(r+ohm,count,b))
        raise ValueError((side,start,end))
    return path

def report(side):
    p=paths(side)
    tx='J1.R2' if side=='left' else 'J1.R1'
    rx='J1.R1' if side=='left' else 'J1.R2'
    values=dict(raw=p('U1.15','U16.1'),tx=p('U1.15','U2.1')+p('U2.6',tx),
                rx=p(rx,'U3.1'),rx_mcu=p('U3.6','U1.15'),rx_led=p('U3.6','U16.1'),
                led=p('U16.6','U13.1')+p('U13.6','R35.1')+p('R35.2','U15.4'),bulk=p('C39.1','U15.4'),tp=p('U1.15','TP2.1'))
    if side=='right':
        values.update(display=p('U15.1','R20.1')+p('R20.2','U7.1')+p('U7.6','U8.1')+p('U8.6','J3.1'))
    return values
if __name__=='__main__':
    for s in ('left','right'):
        print(s,{k:round(v,5) for k,v in report(s).items()})

def link_bound(sender,receiver):
    """Sum actual routed positive path sections, using longest downstream branch under full remote load."""
    return sender['tx']+receiver['rx']+max(receiver['rx_mcu'],receiver['rx_led']+receiver['led'])

if __name__=='__main__':
    l,r=report('left'),report('right')
    print('L to R, R to L, display on R, ohm',link_bound(l,r),link_bound(r,l),r['display'])
