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
    rails='RAW TX5 RX5 VIN XF XD X5 VLED'.split()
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
                if abs(p.x+dx-a[0])<=w/2 and abs(p.y+dy-a[1])<=h/2 and (d or a[2]=='B'):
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
    values=dict(raw=p('U1.15','JP1.1'),tx=p('JP1.2','U2.1')+p('U2.6',tx),rx=p(rx,'U3.1')+p('U3.6','JP1.2'),led=p('JP1.1','U13.1'),tp=p('U1.15','TP2.1'))
    if side=='right':
        values.update(remoteX=p('JP1.1','R20.1'),localX=p('U1.15','R20.1'),display=p('R20.2','U7.1')+p('U7.6','U8.1')+p('U8.6','J3.1'))
    return values
if __name__=='__main__':
    for s in ('left','right'):
        print(s,{k:round(v,5) for k,v in report(s).items()})

def link_bound(sender,receiver):
    """Sum actual routed positive path sections, using longest downstream branch under full remote load."""
    return sender['raw']+sender['tx']+receiver['rx']+max(receiver['raw'],receiver['led'],receiver.get('remoteX',0.))

def evaluate(raw=4.70, external=.45, screen=40., body=40., budget=360., scale=1., pair=.275):
    # Assumptions, not guaranteed limits. External includes GND paths and two jumpers.
    l,r=report('left'),report('right')
    ll=6.+3.5*budget/255;rr=5.4+3.5*budget/255
    if budget==0:ll=rr=0.
    remote=body+screen+rr
    left_path=link_bound(l,r)
    # Extra drop using a full local LED path as an allowance for shared source traces.
    right_node=raw-((pair+external+scale*left_path)*remote+ll*scale*(l['raw']+l['led']))/1000
    left_tp7=right_node-screen*(pair+.25+scale*r['display'])/1000
    right_remote=body+ll
    right_tp7=raw-((right_remote+rr)*scale*max(r['raw']+r['led'],r['localX'])+
                   screen*(pair+.25+scale*(r['localX']+r['display'])))/1000
    return left_tp7,right_tp7,remote,right_remote

if __name__=='__main__':
    l,r=report('left'),report('right')
    print('L to R, R to L, display on R, ohm',link_bound(l,r),link_bound(r,l),r['display'])
    assert link_bound(l,r)<.24 and link_bound(r,l)<.32
    for kwargs in ({},{'raw':4.67},{'raw':4.62},{'screen':60},{'budget':1000},{'external':.75},{'scale':1.2},{'body':50},{'pair':.164}):
        print(kwargs,*[round(x,5) for x in evaluate(**kwargs)])
    for kwargs in ({},{'raw':4.67},{'raw':4.62},{'screen':60},{'external':.75}):
        print('SPLIT_BENCH left/right TP7',kwargs,
              round(evaluate(budget=0,**kwargs)[0],5),round(evaluate(**kwargs)[1],5))
    assert evaluate(budget=0)[2:]==(80.,40.)
    assert evaluate()[0]>4.58 and evaluate(raw=4.62)[0]<4.55
