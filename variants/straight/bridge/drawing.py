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
    x=cfg['trrs_x'][s]
    for y in (1.625,8.625):circ(pt(x,y),.75,'J1_NPTH',8)
    for u,v in ((-3.25,3.225),(-3.25,6.225),(-3.25,10.225),(3.25,11.325)):rect(x+u,v,2.5,1.2,'J1_EXISTING',8)
    for k in range(4):
        for r in (.425,.825):circ(pt(x+1.9,1.75+2.54*k),r,'JB_PROPOSAL',2)
    rect(x+.55,5.56,6,10.5,'ADAPTER',3,-4.1)
    for y in [12,40.5,77]:circ(pt((127.6,-8.85)[i],y,1),2.5,'TADPOLE',6)
    f=(128.6,-9.85)[i]
    for y in (3,28,62):circ(pt(f,y,1),3.5,'BOSS',1)
    rect(f,19.5,13,7,'CASE_CHANNEL',4,-7.5)
    rect((f+x)/2,19.5,abs(f-x)+4,5.4,'FLEX_SPACE',2,-7.5)
    # Outline of the 0.8 mm single-PCB option in a separate layer
    xx=x+1.90
    end=(133.275,-14.525)[i]
    rect(xx,11.255,4.6,21.89,'RIGID_ARM',5,-4.1)
    rect((xx+end)/2,19.5,abs(end-xx),5.4,'RIGID_BEAM',5,-4.1)
    rect((133,-14.25)[i],42.6,0.05,90.8,'INNER_FACE',7,0)
emit(0,'ENDSEC',0,'EOF')
Path('straight.dxf').write_text('\n'.join(out)+'\n')
