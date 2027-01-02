"""Widen only supply copper on the two main boards. Coordinates are millimetres."""
import math
import re
import shapely as sh

POWER = ('VLED','BUFIN','LED_IN','LED_SW','RAW','TX5','RX5','XF','XD','X5','RAW1V8','1V8')
TRACK = re.compile(r'\(segment\(start (\S+) ([^)]+)\)\(end (\S+) ([^)]+)\)\(width ([^)]+)\)\(layer "([FB])\.Cu"\)(?:\(uuid "[0-9a-f-]{36}"\))?\(net (\d+)\)\)')


def widen(rows, parts, ids, outline):
    """Keep existing fanouts. Budget room on both sides when adjacent rails grow."""
    rails={ids[n] for n in POWER if n in ids}
    boundary=sh.LineString([(x+25,y+25) for x,y in outline])
    obstacles={'F':[], 'B':[]}
    def keep(shape,net=-1,layer=None,clearance=.186):
        for z in ([layer] if layer else 'FB'):
            obstacles[z].append((shape,net,clearance))
    for p in parts:
        if p.ref.startswith('L'):keep(sh.box(p.x+23,p.y+23,p.x+27,p.y+27),clearance=.34)
        for _,n,dx,dy,w,h,drill,_ in p.pins:
            x,y=p.x+dx+25,p.y+dy+25
            # Leave thermal relief at SMD pins and maintain clearance to through holes.
            if drill:
                keep(sh.Point(x,y).buffer(w/2,quad_segs=24),ids.get(n,-1),clearance=.315 if not n else .205)
            else:
                keep(sh.box(x-w/2,y-h/2,x+w/2,y+h/2),-1,'F' if p.ref=='J1' else 'B')
    tracks={}
    by_layer={'F':[], 'B':[]}
    for i,row in enumerate(rows):
        if row.startswith('(via('):
            x,y=map(float,re.search(r'\(at (\S+) ([^)]+)',row).groups())
            keep(sh.Point(x,y).buffer(.31),int(re.search(r'\(net (\d+)\)',row)[1]))
        elif '(keepout(' in row:
            keep(sh.Polygon([(float(x),float(y)) for x,y in re.findall(r'\(xy (\S+) ([^)]+)',row)]))
        elif row.startswith('(segment'):
            x,y,a,b,w,layer,net=TRACK.fullmatch(row).groups()
            line=sh.LineString([(float(x),float(y)),(float(a),float(b))])
            by_layer[layer].append((int(net),line,float(w)))
            if int(net) in rails:
                tracks[i]=(int(net),layer,line,float(w))
    fixed={z:sh.STRtree([q for q,_,_ in v]) for z,v in obstacles.items()}
    copper={k:sh.STRtree([q for _,q,_ in traces]) for k,traces in by_layer.items()}
    output=[]
    for i,row in enumerate(rows):
        if i not in tracks:
            output.append(row)
            continue
        net,layer,line,w=tracks[i]
        if line.length < .04:
            output.append(row)
            continue
        # Keep the route centreline and all existing branch points.
        spans=[]
        count=math.ceil(line.length/.13)
        for j in range(count):
            seg=sh.LineString([line.interpolate(k/count,normalized=True) for k in (j,j+1)])
            radius=min(.72,seg.distance(boundary)-.4)
            for idx in fixed[layer].query(seg,predicate='dwithin',distance=1.68):
                shape,other,clearance=obstacles[layer][idx]
                if other!=net:radius=min(radius,seg.distance(shape)-clearance)
            for idx in copper[layer].query(seg,predicate='dwithin',distance=1.68):
                other,trace,width=by_layer[layer][idx]
                if net==other:continue
                spare=seg.distance(trace)-width/2-w/2-.186
                radius=min(radius,w/2+spare/(2 if other in rails else 1))
            width=max(d for d in (w,.21,.22,.23,.24,.25,.26,.28,.30,.32,.35,.38,.4,.42,.45,.5,.55,.60,.65,.7,.75,.80,.9,1.0,1.1,1.2,1.3,1.4) if d==w or d/2<=radius+1e-9)
            if spans and spans[-1][2]==width:spans[-1][1]=seg.coords[-1]
            else:spans.append([seg.coords[0],seg.coords[-1],width])
        if all(d==w for _,_,d in spans):
            output.append(row)
        else:
            for (x,y),(a,b),d in spans:
                output.append(f'(segment(start {x:.6f} {y:.6f})(end {a:.6f} {b:.6f})(width {d})(layer "{layer}.Cu")(net {net}))')
    return output
