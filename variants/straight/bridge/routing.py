import re
from electronics import root,cfg,components
from shapely.geometry import Point,LineString,box
def inspect(side,off=1.90,y0=1.75):
    text=(root/'hardware'/side/'dialume.kicad_pcb').read_text()
    nets={v:n for v,n in re.findall(r'\(net (\d+) "([^"]+)"\)',text)}
    j=cfg['trrs_x'][side]
    copper=[]
    pads=[]
    for row in text.splitlines():
        if row.startswith('(segment') or row.startswith('(via'):
            f=re.findall(r'\((?:at|start|end|width|size|net) ([-\d.]+)\s*([-\d.]*)\)',row)
            ps=[(float(x)-25,float(y)-25) for x,y in f[:-2]]
            if min(abs(x-j) for x,y in ps)>12 or min(y for x,y in ps)>20:continue
            g=LineString(ps) if len(ps)>1 else Point(ps[0])
            copper.append((nets[f[-1][0]],'trace' if len(ps)>1 else 'via',g.buffer(float(f[-2][0])/2)))
    for p in components(side):
        for _,net,dx,dy,w,d,dr,_ in p.pins:
            x,y=p.x+dx,p.y+dy
            pads.append((p.ref,Point(x,y).buffer(w/2,quad_segs=96) if dr else box(x-w/2,y-d/2,x+w/2,y+d/2)))
    for k in range(4):
        center=Point(j+off,y0+k*2.54)
        print(side,k+1,round(min(center.distance(g)-.825 for _,g in pads),3),set((name,kind) for name,kind,g in copper if g.distance(center)<1.025))
if __name__=='__main__':
    for s in ['left','right']:inspect(s)
