"""A4 1:1 component templates for dry fitting."""
from electronics import components,cfg,layout,root,edge,point,is_sensor_supply
def main_template(side):
    """Print the two copper faces at 1:1 with the USB edge at the top."""
    width, height = cfg['pcb']
    parts = components(side)
    ink, copper, alert = '#173546', '#167672', '#b44219'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<g font-family="sans-serif" text-anchor="middle">']
    def label(x, y, name, size=3, color=ink):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{name}</text>')
    version=cfg['right_spacers']['board_mark'] if side=='right' else '1F'
    label(105, 13, f'DIALUME    /    {side.upper()}    /    REV {version}', 5)
    label(105, 21, 'A4   •   100%   •   USB edge up   •   fit check only   •   vias omitted')
    for back, top in [(False, 34), (True, 154)]:
        def xx(x):
            return 105 + (width/2-x if back else x-width/2)
        def box(x, y, w, h, fill, stroke='none'):
            svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width=".14"/>')
        label(105, top-4, 'B.Cu    /    UNDERSIDE    /    J1, J2, U1' if back else 'F.Cu    /    KEY SIDE    /    '+('R20 UNPOPULATED' if side=='right' else 'EC1, EC2'), 3.5)
        points=' '.join(f'{xx(x)},{top+y}' for x,y in edge(side))
        svg.append(f'<polygon points="{points}" fill="#f3f8f8" stroke="{ink}" stroke-width=".16"/>')
        if side=='left':
            bx,by=point(layout[side]['trackball'])
            svg.append(f'<circle cx="{xx(bx)}" cy="{top+by}" r="{cfg["ball_diameter"][side]/2}" fill="none" stroke="{alert}" stroke-width=".14"/>')
        for p in parts:
            x,y=xx(p.x),top+p.y
            rear=p.ref in ('J1','J2') or is_sensor_supply(p.ref)
            if side=='left':
                if not back and p.ref.startswith('EC'):
                    box(x,y,12.4,13.4,'none','#8297a7')
                    svg.append(f'<circle cx="{x}" cy="{y}" r="7.6" fill="none" stroke="{ink}" stroke-width=".14"/>')
                    label(x,y+.65,p.ref,2)
                if back and p.ref.startswith('D') and p.ref!='D91':
                    label(x,y+.6,p.ref+' K',1.45)
                if back and p.ref=='J2':box(x,y-.95,8.6,5.9,'none','#8297a7')
                if not back and not rear and p.ref.startswith(('U','R','C','Q','JP','D91')):
                    label(x,y+(2.2 if p.ref=='JP1' else -1.6),p.ref,1.45)
            if p.ref in ('H1','H2'):
                svg.append(f'<circle cx="{x}" cy="{y}" r="2" fill="none" stroke="{alert}" stroke-width=".15"/>')
            if back and p.ref=='J1':
                box(x,y,6.6,13,'none','#8297a7')
                box(x,y-7.3,5.5,2.5,'none','#8297a7')
            if back and p.ref=='U1':
                box(x,y,18,33,'none','#8297a7')
                label(x,y,'U1',2)
            if not back and p.ref.startswith('SW'):
                w=layout['thumb_switch']['plate_clearance_mm'] if p.value=='GLP3' else 14.1
                box(x,y,w,w,'none','#8297a7')
                label(x,y+4.4,p.ref+(' 3PIN' if p.ref==cfg['three_pin_mx'][side] else ' LP3' if p.value=='GLP3' else ''),1.6)
            for num,net,a,b,w,h,d,_ in p.pins:
                px,py=xx(p.x+a),y+b
                color = alert if (p.ref in ('J3','D92','U1') and str(num)=='1') or p.ref=='R20' else copper
                if d:
                    ring=color if num else '#816457'
                    svg.append(f'<circle cx="{px}" cy="{py}" r="{d/2}" fill="white" stroke="{ring}" stroke-width=".16"/>')
                elif back==rear:
                    box(px,py,w,h,color)
            if back and p.ref in ('J1','J2'):
                label(x,y+ (9 if p.ref=='J1' else 4),p.ref,2.3)
            if not back and p.ref in ('U7','U8','U9','U10','U11','R20','D92'):
                label(x,y+.5,'K   D92' if p.ref=='D92' else p.ref,1.45, alert if p.ref in ('R20','D92') else ink)
        if side=='right':
            j3=next(p for p in parts if p.ref=='J3')
            label(xx(-6),top+j3.y-4.3,'J3 / 1',2.6,alert)
    if side=='right':
        label(105,124,'Orange: J3 pin 1 (X5), U1 pin 1 (GP10), D92 cathode (R3) and R20 pads.',2.9,alert)
        label(105,131,'J3 from top: X5 / GND / X3 / XRX / XTX.   Leave R20 out and JP1, JP2 open.',3)
    else:
        label(105,124,'J1 underside, opening toward rear.   T = DATA   /   R1 = RX5   /   R2 = TX5   /   S = GND',2.9,alert)
        label(105,131,'Orange: U1 pin 1 (GP10).   Teal: plated holes and pads.   Leave JP1 and JP2 open.',3)
    label(105,138,'Turn the board left to right to compare both faces. Check J1 on the underside.')
    label(105,247,'J2 pin 1 = 1.8 V only   •   '+('X3 is separate from main 3V3   •   ' if side=='right' else '')+'Do not power up.',3,alert)
    svg.append('<path d="M55 258v6m0 -3h100m0 -3v6M18 35h6m-3 0v100m-3 0h6" fill="none" stroke="#173546" stroke-width=".23"/>')
    label(105,271,'Both bars must measure 100 mm. Disable fit to page.',3.3)
    svg.append('</g></svg>')
    (root/'hardware'/side/'fit.svg').write_text('\n'.join(svg)+'\n')

for side in ('left','right'):main_template(side)

def sensor_template():
    # Front is the IC side. Turn the board about its vertical axis for the lens side.
    parts=components('sensor')
    width,height,_=cfg['sensor']['board']
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
         '<g font-family="sans-serif" fill="#173546" text-anchor="middle">']
    def text(x,y,label,h=3,color='#173546'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{h}" fill="{color}">{label}</text>')
    def board(cx,y0,zoom,back):
        def xy(x,y):
            return cx+zoom*((width-x if back else x)-width/2),y0+y*zoom
        pts=' '.join(f'{a},{b}' for a,b in (xy(x,y) for x,y in edge('sensor')))
        svg.append(f'<polygon points="{pts}" fill="#f2f7f6" stroke="#173546" stroke-width=".15"/>')
        for part in parts:
            for num,net,a,b,w,h,d,label in part.pins:
                x,y=xy(part.x+a,part.y+b)
                color='#b5461b' if num=='1' and part.ref in ('U1','J2') else '#11726c'
                if d:
                    for dia,fill in ((w,color),(d,'white')):
                        svg.append(f'<circle cx="{x}" cy="{y}" r="{zoom*dia/2}" fill="{fill}"/>')
                elif back==(part.ref!='J2'):
                    svg.append(f'<rect x="{x-zoom*w/2}" y="{y-zoom*h/2}" width="{zoom*w}" height="{zoom*h}" fill="{color}"/>')
        if zoom>1:
            text(cx,y0+30,'8.6 × 17.1',3)
            text(cx,y0+35,'CUTOUT',2.5)
            text(cx,y0+height*zoom+6,'C1–C8   /   R1–R4' if back else 'U1   /   J2',3)
    text(105,20,'DIALUME    /    SENSOR    /    REV 1C',5.5)
    text(105,29,'1.8 V ONLY     •     16 × 24 mm     •     A4 at 100%     •     FIT CHECK ONLY',3.3)
    for back,cx in [(False,62),(True,148)]:
        text(cx,44,'B.Cu   /   LENS' if back else 'F.Cu   /   PMW3610',3.7)
        board(cx,50,1,back)
        board(cx,108,4,back)
    text(105,64,'1 : 1',4.5)
    text(105,86,'Turn left to right to see the reverse face. Keep the open end at the top.')
    text(105,100,'4 : 1     /     PAD INSPECTION',3.7)
    text(105,222,'Orange = pin 1 of U1 or J2    •    White = 0.70 mm drill    •    Vias omitted')
    text(105,230,'Check the lens tabs, lead fit, FFC contacts and connector latch with actual parts.')
    svg.append('<path d="M55 249v6m0 -3h100m0 -3v6M16 106h6m-3 0v100m-3 0h6" fill="none" stroke="#173546" stroke-width=".22"/>')
    text(105,263,'Both reference bars must measure 100 mm. Disable fit to page.',3.3)
    svg.append('</g></svg>')
    (root/'hardware/sensor/fit.svg').write_text('\n'.join(svg)+'\n')

sensor_template()

def supply_map():
    """Show both backside regions at the same scale with pin one marked."""
    from electronics import sensor_power, supply_body
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<rect width="210" height="297" fill="white"/>',
           '<g text-anchor="middle" font-family="sans-serif" fill="#163a50">']
    def text(x,y,t,h=3,c='#163a50'):
        lines.append(f'<text x="{x}" y="{y}" font-size="{h}" fill="{c}">{t}</text>')
    def rect(x,y,w,h,c):
        lines.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{c}"/>')
    text(105,16,'DIALUME    /    LEFT 1F  /  RIGHT 1F-M2    /    SENSOR SUPPLY',5.4)
    text(105,25,'Main PCB    •    B.Cu viewed from below    •    USB edge at top    •    4 : 1 detail',3.2)
    for side,xo in [('left',55),('right',155)]:
        items=sensor_power(side)
        x0=next(p.x for p in items if p.ref=='U4')
        text(xo,37,side.upper()+'    /    C14 = '+('220 nF' if side=='left' else '2.2 µF'),3.8,'#97401e')
        rect(xo,129,91,176,'#edf3f4')
        for p in components(side):
            for _,_,a,b,w,h,d,_ in p.pins:
                x,y=xo-4*(p.x+a-x0),26+4*(p.y+b)
                if d and abs(x-xo)+2*d<45 and y-2*d>41 and y+2*d<217:
                    lines.append(f'<circle cx="{x}" cy="{y}" r="{2*d}" fill="white" stroke="#a6bbc3" stroke-width=".25"/>')
        for p in items:
            x,y=xo-4*(p.x-x0),26+4*p.y
            w,h,_=supply_body(p.ref)
            ic=p.ref[0]=='U'
            rect(x,y,4*w,4*h,'#284b60' if ic else '#337971')
            for num,_,a,b,pw,ph,_,_ in p.pins:
                rect(x-4*a,y+4*b,4*pw,4*ph,'#ff8746' if ic and num=='1' else '#80bdb7')
            if not ic:rect(x,y,7.2,3.8,'#97401e' if p.ref=='C14' else '#195f5f')
            text(x,y+(.86 if ic else .78),p.ref,2.45 if ic else 2.15,'white')
    text(105,226,'Orange pads mark pin 1. Check the dot on the part. U6 has opposite orientations.',3.2)
    for j,t in enumerate(['U4   TLV75518PDBVR       /       U5   TPS22918DBVR       /       U6   SN74AXC4T245PWR',
                          'C7   4.7 µF     •     C8   22 µF (0805)     •     C9   4.7 nF     •     C11   1 µF',
                          'C10, C12, C13   100 nF     •     R7   4.7 kΩ     •     R8   10 kΩ     •     R9–R11   47 kΩ',
                          'All passives in this detail are 0603 except C8. Positions shown relative to nearby holes.']):
        text(105,238+j*7,t)
    rect(105,274,184,13,'#fcece2')
    text(105,275.3,'J2 PIN 1 = 1.8 V ONLY     /     Never connect a previous revision.',3.6,'#943916')
    lines.append('</g></svg>')
    (root/'hardware/supply.svg').write_text('\n'.join(lines)+'\n')

supply_map()


def display_detail():
    """Assembly aid, not a dimensioned drawing. Front copper, USB edge up."""
    parts={p.ref:p for p in components('right')}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="1140" viewBox="0 0 920 1140">',
         '<rect width="920" height="1140" fill="#f6f8f8"/>',
         '<g font-family="sans-serif" fill="#183646">']
    def label(x,y,t,size=17,color='#183646',anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{t}</text>')
    label(40,56,'DIALUME    /    RIGHT 1F-M2',32)
    label(40,94,'Display circuit    •    component side    •    USB edge up    •    not to scale',20)
    svg.append('<rect x="40" y="144" width="423" height="944" rx="12" fill="#113d46"/>')
    label(62,178,'F.Cu    /    J3 + U7 to U11',18,'#def4f4')
    scale=19
    for i,(x,y) in enumerate(cfg['right_spacers']['xy_mm'].values(),1):
        x,y=40+x*scale,200+y*scale
        svg.append(f'<circle cx="{x}" cy="{y}" r="{2*scale}" fill="#d9a343"/><circle cx="{x}" cy="{y}" r="{1.15*scale}" fill="#113d46"/>')
        label(x,y+5,'H'+str(i),15,'white','middle')
    refs=['J3']+[f'{k}{n}' for k,lo,hi in [('U',7,11),('R',20,29),('C',20,28)] for n in range(lo,hi+1)]
    for ref in refs:
        p=parts[ref]
        x,y=40+p.x*scale,200+p.y*scale
        ic=ref.startswith('U')
        for num,net,a,b,w,h,d,_ in p.pins:
            col='#ffa470' if num=='1' and (ic or ref=='J3') else '#81b4b8'
            cx,cy=x+a*scale,y+b*scale
            if d:
                svg.append(f'<circle cx="{cx}" cy="{cy}" r="{w*scale/2}" fill="{col}"/><circle cx="{cx}" cy="{cy}" r="{d*scale/2}" fill="#113d46"/>')
                label(cx-32,cy+6,num,15,'white','middle')
            else:
                svg.append(f'<rect x="{cx-w*scale/2}" y="{cy-h*scale/2}" width="{w*scale}" height="{h*scale}" fill="{col}"/>')
        if ref=='J3':
            label(x,y-82,'J3',19,'white','middle')
            continue
        fill='#a23321' if ref=='R20' else '#2b7e7a' if ref[0]=='C' else '#16252c'
        w,h=(36,56) if ic else (44,27)
        svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="4" fill="{fill}"/>')
        label(x,y+5.6,ref,16,'white','middle')
    label(500,170,'R20   /   LEAVE OPEN',24,'#a23321')
    label(500,204,'Orange marks pin 1 of J3 and each IC.')
    label(500,235,'White numbers show the J3 pin order.')
    label(500,272,'J3    X5   /   GND   /   X3   /   XRX   /   XTX',17,'#14706c')
    for n,ref in enumerate(refs[1:]):
        p=parts[ref]
        y=328+n*32+(18 if n>=5 else 0)+(18 if n>=15 else 0)
        label(500,y,ref,18,'#a23321' if ref=='R20' else '#14706c')
        label(573,y,p.value,17)
    svg.append('</g></svg>')
    (root/'hardware/right/display.svg').write_text('\n'.join(svg)+'\n')

display_detail()


def harness_template():
    """Develop the two planar sections of each non-planar lead separately."""
    from display_leads import leads
    from math import hypot, degrees, atan2
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
         '<rect width="210" height="297" fill="white"/>',
         '<g font-family="sans-serif" fill="#173546">']
    def text(x,y,s,size=3.1,fill='#173546'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}">{s}</text>')
    def line(points,width=.22,color='#28556a'):
        pts=' '.join(f'{x:.4f},{y:.4f}' for x,y in points)
        svg.append(f'<polyline points="{pts}" stroke="{color}" stroke-width="{width}" fill="none" stroke-linecap="round"/>')
    text(19,21,'DIALUME    /    J3    /    RIGHT 1F-M2',6)
    text(19,31,'Five independent insulated leads    •    neutral position    •    A4 at 100%    •    mm')
    text(19,44,'The two bends lie in different planes. Match each section separately.',3.6,'#9e411f')
    text(19,52,'Measure between solder faces. Allow extra length for stripping and termination.')
    text(19,59,'Power off. Form free wire before soldering. Never pull on the pads to set a bend.')
    paths=list(leads())
    for row,idx in enumerate((0,3)):
        path,length=paths[idx]
        # The first vertical run ends at the start of the S. The second plane
        # starts at its exit. Inner and outer bends use equal chord counts.
        split=next(i-1 for i,v in enumerate(path) if abs(v[1]-path[0][1])>1e-6)
        split-=1
        a=path[split]
        b=path[-1]
        assert a[0]==path[split+1][0] and a[1]==path[split+1][1]
        dy=path[0][1]-b[1]
        dx=b[0]-a[0]
        y=76+row*78
        text(19,y,('J3  1, 2, 3    /    TP7, TP8, TP13' if not idx else 'J3  4, 5    /    TP15, TP16'),4.1)
        text(137,y,f'Free length   {length:.2f} mm',3.5,'#09685e')
        text(19,y+10,'01   /   X-Z   1:1')
        text(80,y+10,'02   /   loop   1:1')
        text(137,y+10,'03   /   top   1:1')
        text(19,y+17,'Inward to the left',2.8)
        text(80,y+17,'Exit of S to J3',2.8)
        text(137,y+17,'Rear edge up',2.8)
        first=[(39+x-path[0][0],y+23+path[0][2]-z) for x,_,z in path[:split+1]]
        loop=[(93+hypot(x-a[0],sy-a[1]),y+23+a[2]-z) for x,sy,z in path[split:]]
        top=[(150+x-path[0][0],y+23+path[0][1]-sy) for x,sy,_ in path]
        for pts in (first,loop,top):
            line(pts,.55,'#0c796d')
            for x,sy in (pts[0],pts[-1]):
                svg.append(f'<circle cx="{x}" cy="{sy}" r=".48" fill="#ce5826"/>')
        text(19,y+44,'Offset 1.25 over 4.00')
        text(80,y+44,'Bend radius 2.50')
        text(137,y+44,f'Run +{dx:.2f} X, +{dy:.2f} Y')
        text(19,y+51,'Start 6.00 below TP')
        text(80,y+51,'Lowest Z = -10.65')
        text(137,y+51,f'{degrees(atan2(dy,dx)):.1f}° from +X to +Y')
        line([(19,y+62),(19+length,y+62)],.55,'#0c796d')
        for x in (19,19+length):line([(x,y+60),(x,y+64)])
        text(80,y+63,'Straight reference    /    not the cut length',2.9)
    text(19,234,'Geometry check only. Confirm the rated bend radius and the actual solder protrusion.')
    text(19,242,'Stop if the cover or floating PCB pulls, traps or rubs the leads. Do not crease the wire.')
    line([(22,259),(122,259)])
    for x in (22,122):line([(x,257),(x,261)])
    line([(194,80),(194,180)])
    for y in (80,180):line([(192,y),(196,y)])
    text(22,270,'Both calibration bars must be 100 mm. Disable scaling and fit to page.')
    svg.append('</g></svg>')
    (root/'hardware/right/leads.svg').write_text('\n'.join(svg)+'\n')

harness_template()
