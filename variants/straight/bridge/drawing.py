"""Orthographic layout only. DXF units millimetres. Not for fabrication."""
from visual import point3
from electronics import components,edge,cfg,layout,point
from pathlib import Path
out=[]
def emit(*args):
    out.extend(str(round(v,5)) if isinstance(v,float) else str(v) for v in args)
def line(a,b,layer,color):
    emit(0,'LINE',8,layer,62,color,10,float(a[0]),20,float(a[1]),11,float(b[0]),21,float(b[1]))
def circ(a,r,layer,color):
    emit(0,'CIRCLE',8,layer,62,color,10,float(a[0]),20,float(a[1]),40,r)
def poly(pts,layer,color):
    for a,b in zip(pts,pts[1:]):line(a,b,layer,color)
emit(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1015',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES')
for i,s in enumerate(('left','right')):
    def pt(x,y,z=-1.6):return point3(i,0,x,y,z)
    def rect(x,y,w,h,layer,color,z=-1.6):
        poly([pt(x+a*w/2,y+b*h/2,z) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))],layer,color)
    poly([pt(x,y) for x,y in edge(s)],'MAIN_OUTLINE',7)
    for p in components(s):
        if p.ref.startswith('SW'):rect(p.x,p.y,18,18,'CAPS',8,9)
        if p.ref=='U1':rect(p.x,p.y,17.78,33.02,'MCU',3)
        if p.ref.startswith('EC'):circ(pt(p.x,p.y,12),7.6,'KNOB',5)
    circ(pt(*point(layout[s]['trackball']),cfg['sensor']['centre_z'][s]),cfg['ball_diameter'][s]/2,'BALL',5)
    for y in [12,40.5,77]:circ(pt((127.6,-8.85)[i],y,1),2.5,'TADPOLE',6)
    p=next(p for p in components(s) if p.ref=='JB1')
    for _,_,x,y,w,h,d,_ in p.pins:
        for r in (d/2,w/2):circ(pt(p.x+x,p.y+y),r,'JB1',2)
from link import outline
poly([point3(0,0,x,y,-4.1) for x,y in outline+[outline[0]]],'BRIDGE',5)
emit(0,'ENDSEC',0,'EOF')
Path('straight.dxf').write_text('\n'.join(out)+'\n')
