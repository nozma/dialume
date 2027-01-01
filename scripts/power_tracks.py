"""Widen only supply copper on the two main boards. Coordinates are millimetres."""
import math
import re
import shapely as sh

POWER = ('RAW','VIN','TX5','RX5','XF','XD','X5','RAW1V8','1V8')
TRACK = re.compile(r'\(segment\(start (\S+) ([^)]+)\)\(end (\S+) ([^)]+)\)\(width ([^)]+)\)\(layer "([FB]).Cu"\)\(net (\d+)\)\)')


def widen(rows, parts, ids, outline):
    """Keep existing fanouts. Budget room on both sides when adjacent rails grow."""
    rails={ids[n] for n in POWER if n in ids}
    boundary=sh.LineString([(x+25,y+25) for x,y in outline])
    obstacles=[]
    for p in parts:
        for _,_,dx,dy,w,h,*_ in p.pins:
            x,y=p.x+dx+25,p.y+dy+25
            # Treat even unplated and single-sided pads as keepouts on both sides.
            obstacles.append(sh.box(x-w/2,y-h/2,x+w/2,y+h/2))
    tracks={}
    by_layer={'F':[], 'B':[]}
    for i,row in enumerate(rows):
        if row.startswith('(via('):
            x,y=map(float,re.search(r'\(at (\S+) ([^)]+)',row).groups())
            obstacles.append(sh.Point(x,y).buffer(.35))
        elif '(keepout(' in row:
            obstacles.append(sh.Polygon([(float(x),float(y)) for x,y in re.findall(r'\(xy (\S+) ([^)]+)',row)]))
        elif row.startswith('(segment'):
            x,y,a,b,w,layer,net=TRACK.fullmatch(row).groups()
            line=sh.LineString([(float(x),float(y)),(float(a),float(b))])
            by_layer[layer].append((int(net),line,float(w)))
            if int(net) in rails:
                tracks[i]=(int(net),layer,line,float(w))
    fixed=sh.STRtree(obstacles)
    copper={k:sh.STRtree([q for _,q,_ in traces]) for k,traces in by_layer.items()}
    output=[]
    for i,row in enumerate(rows):
        if i not in tracks:
            output.append(row)
            continue
        net,layer,line,w=tracks[i]
        if line.length < 1.2:
            output.append(row)
            continue
        # Keep the route centreline and all existing branch points.
        spans=[]
        count=math.ceil(line.length/.8)
        for j in range(count):
            seg=sh.LineString([line.interpolate(k/count,normalized=True) for k in (j,j+1)])
            radius=min(.4,seg.distance(boundary)-.52,seg.distance(obstacles[fixed.nearest(seg)])-.26)
            for idx in copper[layer].query(seg,predicate='dwithin',distance=1.1):
                other,trace,width=by_layer[layer][idx]
                if net==other:continue
                spare=seg.distance(trace)-width/2-w/2-.21
                radius=min(radius,w/2+spare/(2 if other in rails else 1))
            width=max(d for d in (w,.32,.45,.60,.80) if d==w or d/2<=radius+1e-9)
            if spans and spans[-1][2]==width:spans[-1][1]=seg.coords[-1]
            else:spans.append([seg.coords[0],seg.coords[-1],width])
        if all(d==w for _,_,d in spans):
            output.append(row)
        else:
            for (x,y),(a,b),d in spans:
                output.append(f'(segment(start {x:.6f} {y:.6f})(end {a:.6f} {b:.6f})(width {d})(layer "{layer}.Cu")(net {net}))')
    return output
