"""Read-only fit study. Run from the Dialume root with PYTHONPATH=scripts."""
from pathlib import Path
import csv
from itertools import product
from shapely.geometry import Polygon,box as sb,Point
from shapely.ops import unary_union
from pcba_fit import dims,socket,merge
from mechanics import box,cfg,components,optics,layout,point
from ball_trial import read,desk
from electronics import edge
from display_leads import parts
from mcu_fit import boxes
from closure import cases,LIFT_POSITIONS
from ffc import cable

out=Path(__file__).resolve().parent
def rect(x,y,w,h):
    return sb(x-w/2,y-h/2,x+w/2,y+h/2)

def bx(m):
    x,y,z,u,v,b=m.bounding_box()
    return sb(x,-v,u,-y)

def original(s,dual=False):
    # Guard against accidentally running this against a different PCB placement.
    text=Path('hardware',s,'dialume.kicad_pcb').read_text()
    footprints={}
    for chunk in text.split('(footprint "Dialume:')[1:]:
        ref=chunk.split('(property "Reference" "')[1].split('"')[0]
        footprints[ref]=tuple(float(t)-25 for t in chunk.split('(at ')[1].split(')')[0].split())
    ps={}
    for p in components(s):
        x,y=p.x,p.y
        assert max(abs(a-b) for a,b in zip((x,y),footprints[p.ref]))<1e-5
        rr=[]
        if p.ref.startswith('L'):
            window=(4.0,3.6) if dual else (3.9,3.5)
            rr.append(rect(x,y,*(window[::-1] if p.value.endswith('-90') else window)))
        if dims(p):rr.append(rect(x,y,*dims(p)[:2]))
        if p.ref=='J1':rr.append(rect(x,y,6.6,13))
        if p.ref=='J2':rr.append(rect(x,y-.95,8.6,6.4))
        if p.ref.startswith('H'):rr.append(Point(x,y).buffer(2))
        if p.ref.startswith('JP'):rr.append(rect(x,y,5.4,2.8))
        if '-HS' in p.value:rr.append(bx(socket(p,180 if p.value.endswith('-180') else 0)))
        for n,net,dx,dy,w,d,dr,label in p.pins:
            rr.append(Point(x+dx,y+dy).buffer(w/2) if dr else rect(x+dx,y+dy,w,d))
        ps[p.ref]=unary_union(rr)
    for i,(name,colour,x,y,z,w,d,h) in enumerate(boxes(s)):
        if z+h>-3.65:ps[name+str(i)]=rect(x,y,w,d)
    if s=='right':ps['J3 join']=unary_union([bx(m) for m in parts() if m.bounding_box()[2]<-1.6])
    return ps

def refdesign(s,variant):
    # Projected through top, positive Y toward thumb. XYZ extents include land reserves.
    n=0 if s=='left' else 7.125
    p=[('Rs',37.5 if s=='left' else 44.45,18.5,1.5,3,1.7)]
    if variant=='near':
        p += [('Bulk',46.6+n,18.75,9.5,5,2.05),
              ('D3' if s=='left' else 'D2',52.75+n,18.75,1.85,4.6,1.55)]
    elif variant=='far':
        p.append(('Bulk',35.9+n,34.2,5,9.5,2.05))
    elif variant=='pair':
        p += [('Ca',44.2+n,17.95,4.5,3.2,2.05),('Cb',44.2+n,21.6,4.5,3.2,2.05)]
    elif variant=='boost':
        p=[('D3' if s=='left' else 'D2',52.3+n,18.75,1.85,4.6,1.55),
           ('Bic',47.2+n,19.4,3,3,1.2),
           ('Bl',47.1+n,22.3,2.7,1.9,1.6),
           ('Bi',49.9+n,19.4,1.5,3,1.7),
           ('Bo1',42.6+n,19.4,1.5,3,1.7),
           ('Bo2',44.5+n,19.4,1.5,3,1.7),
           ('BP1',43.2+n,16.85,2.45,1,1),
           ('BP2',46.15+n,16.85,2.45,1,1),
           ('BP3',49.1+n,16.85,2.45,1,1),
           ('BP4',43.2+n,21.85,2.45,1,1),
           ('BP5',43.2+n,23.3,2.45,1,1)]
    elif variant=='dual':
        # Mirror of the component view, LX1/LX2 row toward the thumb.
        # No additional display converter in this option.
        return [('D3' if s=='left' else 'D2',52.72+n,18.75,1.85,4.6,1.55),
                ('IC',46.275+n,19.45,2.5,2.5,.8),
                ('L',46.6+n,22.4,3.6,2.4,1.6),
                ('Ci',43.825+n,18.45,1.5,3,1.7),
                ('Co1',48.725+n,19.25,1.5,3,1.7),
                ('Co2',50.625+n,19.25,1.5,3,1.7),
                ('Di',43.12+n,22.1,2.45,3.1,1.25),
                ('P1',37.5 if s=='left' else 44.4,18.3,1,2.45,1),
                ('P2',46.23+n,16.85,2.45,1,1),
                ('P3',49.1+n,16.85,2.45,1,1),
                ('P4',52.6+n,22.8,1,2.45,1),
                ('P5',46.9+n,24.7,2.45,1,1)]
    if s=='right':
        p += [
            ('Q1',27.0,18.95,3.8,3.2,1.6),
            ('R1',26.5,14.2,3,1.5,1.7),
            ('R6',27.4,16.1,3,1.5,1.7),
            ('IC',19.5,18.9,3,3,1.2),
            ('L',23.0,18.6,3.2,3.6,2.0),
            ('Ci',19.5,16.2,3,1.5,1.7),
            ('Co1',19.5,21.6,3,1.5,1.7),
            ('Co2',19.5,23.6,3,1.5,1.7),
            ('P1',22.7,21.4,2.45,1,1),
            ('P2',22.7,22.9,2.45,1,1),
            ('P3',22.7,24.4,2.45,1,1),
            ('P4',16.9,19,1,2.45,1),
            ('P5',16.9,21.9,1,2.45,1)]
    return p

def proposed(s,variant):
    d=refdesign(s,'dual')
    # Keep the 0805 series resistor in the unused P1 slot, slightly enlarged.
    d=[row if row[0]!='P1' else ('Rs',37.5 if s=='left' else 44.45,18.5,1.5,3,1.7) for row in d]
    d.append(('Cbuf1',35.75 if s=='left' else 43.,34.25,5,9.5,2.05))
    return d

def draw(s,ps,adds,variant):
    lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 43" width="1280" height="860">',
           '<rect width="64" height="43" fill="#fcfcfb"/>',
           '<g font-family="sans-serif" text-anchor="middle" font-size=".7">']
    for name,f in ps.items():
        if name in adds:continue
        for g in getattr(f,'geoms',[f]):
            if g.is_empty:continue
            pts=' '.join(f'{x:.3f},{y:.3f}' for x,y in g.exterior.coords)
            lines.append(f'<polygon fill="#dee4e9" stroke="#93a6b8" stroke-width=".04" points="{pts}"/>')
        x,y=f.centroid.coords[0]
        if name not in ('U1','J3 join') and not name.startswith('Header'):
            lines.append(f'<text x="{x}" y="{y+.23}" font-size=".58" fill="#334866">{name}</text>')
    for name,q in adds.items():
        x,y,u,v=q.bounds
        col='#bc5721' if name in ps else '#076b69'
        lines.append(f'<rect x="{x}" y="{y}" width="{u-x:.3f}" height="{v-y:.3f}" fill="{col}" rx=".09"/>')
        lines.append(f'<text x="{(x+u)/2}" y="{(y+v)/2+.22}" fill="#ffffff">{name}</text>')
    lines+=['</g></svg>']
    (out/f'{s}-{variant}.svg').write_text('\n'.join(lines)+'\n')

def run(s,writer):
    ps=original(s)
    edgepoly=Polygon(edge(s))
    tray=desk(read(s,'tray'),True)
    cover=read(s,'cover')
    x,y=point(layout[s]['trackball'])
    optic=merge(optics(s,cfg['ball_diameter'][s]/2)).translate((x,-y,cfg['floor']))
    chassis=tray+cover+optic
    mcu=merge([box(x,y,z,w,d,h) for _,_,x,y,z,w,d,h in boxes(s)])
    all_variants=[]
    for variant in ('dual',):
        if variant=='dual':ps=original(s,True)
        comp=proposed(s,variant)
        adds={n:rect(x,y,w,d) for n,x,y,w,d,h in comp}
        if variant in ('near','boost','dual'):draw(s,ps,adds,variant)
        fixed={**ps,**adds}
        for name,x,y,w,d,h in comp:
            env=box(x,y,-1.6-h,w,d,h)
            all_variants.append(env)
            f=adds[name]
            dist,other=min((f.distance(q),r) for r,q in fixed.items() if r!=name)
            border=edgepoly.boundary.distance(f)
            assert dist>=.3999 and edgepoly.contains(f) and border>2.5,(s,name,other,dist,border)
            m=env.min_gap(mcu,5)
            a=min(env.translate(t).min_gap(chassis,5) for t in product([-.35,0,.35],repeat=3))
            assert min(a,m)>.3999,(s,name,m,a)
            writer.writerow([s,variant,name,'move' if name in ps else 'new',x,y,w,d,h,other,*[f'{v:.3f}' for v in (dist,border,m,a)]])
    # Union of alternatives. Disjointness against all obstacles implies each variant passes.
    env=merge(all_variants)
    flex=[]; insertion=[];closing=[]
    fixed=tray+optic
    for i,(t,a) in enumerate(cases(s,cfg)):
        moved=env.translate(t)
        flex.append(moved.min_gap(cable(s,cfg,a,t),5))
        if i<LIFT_POSITIONS:insertion.append(moved.min_gap(fixed,5))
    for j in range(51):
        closing.append(env.min_gap(cover.translate((0,0,j*.5)),5))
    assert (len(flex),len(insertion),len(closing))==(67,41,51)
    print(s,'combined minima (mm, capped at 5)',[round(min(v),3) for v in (flex,insertion,closing)])
    assert min(flex+insertion+closing)>.3999

if __name__=='__main__':
    with (out/'positions.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow('board option id action X Y W D H nearest XY_gap outer_edge MCU_gap_max5 shell_gap_max5'.split())
        for side in ('left','right'):run(side,w)
