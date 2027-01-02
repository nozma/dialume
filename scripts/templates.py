"""A4 1:1 component templates for dry fitting."""
from electronics import components,cfg,layout,root,edge,point,on_back
def main_template(side):
    """Print the two copper faces at 1:1 with the USB edge at the top."""
    width, height = cfg['pcb']
    parts = components(side)
    ink, copper, alert = '#173546', '#167672', '#b44219'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<g font-family="sans-serif" text-anchor="middle">']
    def label(x, y, name, size=3, color=ink):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{name}</text>')
    version=cfg['right_spacers']['board_mark']
    label(105, 13, f'DIALUME    /    {side.upper()}    /    {version}', 5)
    label(105, 21, 'A4   •   100%   •   USB edge up   •   fit check only   •   vias omitted')
    for back, top in [(False, 34), (True, 154)]:
        def xx(x):
            return 105 + (width/2-x if back else x-width/2)
        def box(x, y, w, h, fill, stroke='none'):
            svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width=".14"/>')
        title='B.Cu    /    UNDERSIDE    /    PCBA + U1' if back else (
              'F.Cu    /    SWITCHES + J1 (split) + '+('J3' if side=='right' else 'EC1, EC2'))
        label(105,top-4,title,3.5)
        points=' '.join(f'{xx(x)},{top+y}' for x,y in edge(side))
        svg.append(f'<polygon points="{points}" fill="#f3f8f8" stroke="{ink}" stroke-width=".16"/>')
        if side=='left':
            bx,by=point(layout[side]['trackball'])
            svg.append(f'<circle cx="{xx(bx)}" cy="{top+by}" r="{cfg["ball_diameter"][side]/2}" fill="none" stroke="{alert}" stroke-width=".14"/>')
        for p in parts:
            x,y=xx(p.x),top+p.y
            rear=on_back(side,p)
            if side=='left':
                if not back and p.ref.startswith('EC'):
                    box(x,y,12.4,13.4,'none','#8297a7')
                    svg.append(f'<circle cx="{x}" cy="{y}" r="7.6" fill="none" stroke="{ink}" stroke-width=".14"/>')
                    label(x,y+.65,p.ref,2)
            if back and p.ref=='J2':box(x,y-.95,8.6,5.9,'none','#8297a7')
            if back and p.ref in ('JP1','JP2'):
                label(x,y+2.65,p.ref,1.4)
            if p.ref.startswith('L'):
                w,h=(3.50,3.90) if p.value.endswith('-90') else (3.90,3.50)
                svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx=".4" fill="white" stroke="#816457" stroke-width=".12"/>')
                if back:label(x,y+.36,p.ref,1.13)
            if p.ref in ('H1','H2'):
                svg.append(f'<circle cx="{x}" cy="{y}" r="2" fill="none" stroke="{alert}" stroke-width=".15"/>')
            if not back and p.ref=='J1':
                box(x,y,6.6,13,'none','#8297a7')
                box(x,y-7.3,5.5,2.5,'none','#8297a7')
            if back and p.ref=='JB1':label(x,y-1.7,'JB1',1.3)
            if back and p.ref=='U1':
                box(x,y,17.78,33.02,'none','#8297a7')
                label(x,y,'U1',2)
            if not back and p.ref.startswith('SW'):
                thumbs=[tuple(point(q)) for q in layout[side]['thumb_keys']]
                w=layout['thumb_switch']['plate_clearance_mm'] if (p.x,p.y) in thumbs else 14.1
                box(x,y,w,w,'none','#8297a7')
                kind=' LP' if (p.x,p.y) in thumbs else ''
                # Keep references clear of the two socket holes.
                turn=cfg['socket_rot'][side].get(p.ref,0)
                label(x+(3.35 if turn else -3.35),y+(5.8 if turn else -5.1),p.ref+kind,1.30)
            for num,net,a,b,w,h,d,_ in p.pins:
                px,py=xx(p.x+a),y+b
                marked = (p.ref=='J3' or p.ref.startswith(('U','L')) or p.value.startswith('1N4148W') or p.ref=='C39' or p.ref=='J2') and num=='1'
                color = alert if marked or (p.ref=='U1' and num=='2') or p.ref=='R20' else copper
                if d:
                    ring=color if num else '#816457'
                    if num:svg.append(f'<circle cx="{px}" cy="{py}" r="{w/2}" fill="{color}"/>')
                    svg.append(f'<circle cx="{px}" cy="{py}" r="{d/2}" fill="white" stroke="{ring}" stroke-width=".08"/>')
                elif back==rear:
                    box(px,py,w,h,color)
            if (not back and p.ref=='J1') or (back and p.ref=='J2'):
                label(x,y+.7 if p.ref=='J1' else y+.24,p.ref,1.8 if p.ref=='J1' else 1.3)
            if back and p.ref in ('U2','U3','U4','U5','U6','U7','U8','U9','U10','U11','U12','U13','U14','U15','U16'):
                label(x,y+.29,p.ref,.78)
        if side=='right':
            j3=next(p for p in parts if p.ref=='J3')
            label(xx(-8),top+j3.y,'J3 / 1',2,alert)
    if side=='right':
        label(105,124,'Orange = J3 pin 1, GP0, IC and LED pin 1, J2 pin 1, diode cathodes and R20 (DNP).',2.9,alert)
        label(105,131,'J3 from top: X5 / GND / X3 / GND / XRX / XTX.   Leave R20 out and JP1, JP2 open.',3)
    else:
        label(105,124,'J1 on top, opening toward rear.   T = DATA   /   R1 = RX5   /   R2 = TX5   /   S = GND',2.9,alert)
        label(105,131,'Orange = GP0, IC and LED pin 1, J2 pin 1 and diode cathodes. Leave JP1 and JP2 open.',3)
    label(105,138,'Turn the board left to right to compare both faces. Split: J1 on top.   Straight: JB1 below, omit J1.')
    label(105,145,'MX = 5-pin socket    /    LP = Grey Heron + guide    /    L = RGB aperture',2.7)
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
            return cx+zoom*((width-1.4-x if back else x+1.4)-width/2),y0+y*zoom
        pts=' '.join(f'{a},{b}' for a,b in (xy(x,y) for x,y in edge('sensor')))
        svg.append(f'<polygon points="{pts}" fill="#f2f7f6" stroke="#173546" stroke-width=".15"/>')
        for part in parts:
            for num,net,a,b,w,h,d,label in part.pins:
                x,y=xy(part.x+a,part.y+b)
                color='#b5461b' if num=='1' and part.ref in ('U1','J2') else '#11726c'
                if d:
                    for dia,fill in ((w,color),(d,'white')):
                        svg.append(f'<circle cx="{x}" cy="{y}" r="{zoom*dia/2}" fill="{fill}"/>')
                elif not back:
                    svg.append(f'<rect x="{x-zoom*w/2}" y="{y-zoom*h/2}" width="{zoom*w}" height="{zoom*h}" fill="{color}"/>')
            if zoom>1 and not back and part.ref.startswith(('C','R')):
                # Print between the lands on the enlarged drawing only.
                x,y=xy(part.x,part.y)
                text(x,y+.51,part.ref,1.55)
        if zoom>1:
            text(cx,y0+30,'8.6 × 17.1',3)
            text(cx,y0+35,'CUTOUT',2.5)
            text(cx,y0+height*zoom+6,'U1 leads only' if back else 'J2 + C1–C8 + R1–R4 SMT / U1 manual',3)
    text(105,20,'DIALUME    /    SENSOR    /    REV 1F',5.5)
    text(105,29,'1.8 V ONLY     •     17.4 × 28.4 mm     •     A4 at 100%     •     FIT CHECK ONLY',3.3)
    for back,cx in [(False,62),(True,148)]:
        text(cx,44,'B.Cu   /   LENS' if back else 'F.Cu   /   PMW3610',3.7)
        board(cx,50,1,back)
        board(cx,108,4,back)
    text(105,64,'1 : 1',4.5)
    text(105,86,'Turn left to right to see the reverse face. Keep the open end at the top.')
    text(105,100,'4 : 1     /     PAD INSPECTION',3.7)
    text(105,235,'Orange = pin 1 of U1 or J2    •    White = 0.70 mm drill    •    Vias omitted')
    text(105,242,'Check the lens tabs, lead fit, FFC contacts and connector latch with actual parts.')
    svg.append('<path d="M55 249v6m0 -3h100m0 -3v6M16 106h6m-3 0v100m-3 0h6" fill="none" stroke="#173546" stroke-width=".22"/>')
    text(105,263,'Both reference bars must measure 100 mm. Disable fit to page.',3.3)
    svg.append('</g></svg>')
    (root/'hardware/sensor/fit.svg').write_text('\n'.join(svg)+'\n')

sensor_template()

def supply_map():
    """Show both backside regions at the same scale with pin one marked."""
    from electronics import is_sensor_supply, supply_body
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<rect width="210" height="297" fill="white"/>',
           '<g text-anchor="middle" font-family="sans-serif" fill="#163a50">']
    def text(x,y,t,h=3,c='#163a50'):
        lines.append(f'<text x="{x}" y="{y}" font-size="{h}" fill="{c}">{t}</text>')
    def rect(x,y,w,h,c):
        lines.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{c}"/>')
    text(105,16,'DIALUME    /    LEFT RGB  /  RIGHT RGB    /    SENSOR SUPPLY',5.4)
    text(105,25,'Main PCB    •    B.Cu viewed from below    •    USB edge at top    •    4 : 1 detail',3.2)
    for side,xo in [('left',55),('right',155)]:
        items=[p for p in components(side) if is_sensor_supply(p.ref)]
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
    """Assembly aid, not a dimensioned drawing. Back copper viewed from the underside, USB edge up."""
    parts={p.ref:p for p in components('right')}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="1140" viewBox="0 0 920 1140">',
         '<rect width="920" height="1140" fill="#f6f8f8"/>',
         '<g font-family="sans-serif" fill="#183646">']
    def label(x,y,t,size=17,color='#183646',anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{t}</text>')
    label(40,56,'DIALUME    /    RIGHT RGB',32)
    label(40,94,'Display circuit    •    underside    •    USB edge up    •    not to scale',20)
    svg.append('<rect x="40" y="144" width="423" height="944" rx="12" fill="#113d46"/>')
    label(62,178,'B.Cu    /    U7 to U11    •    J3 tails',18,'#def4f4')
    scale=15
    def xy(x,y):return 381-x*scale,217+y*scale
    for i,(x,y) in enumerate(cfg['right_spacers']['xy_mm'].values(),1):
        x,y=xy(x,y)
        svg.append(f'<circle cx="{x}" cy="{y}" r="{2*scale}" fill="#d9a343"/><circle cx="{x}" cy="{y}" r="{1.15*scale}" fill="#113d46"/>')
        label(x,y+5,'H'+str(i),15,'white','middle')
    refs=['J3']+[f'{k}{n}' for k,lo,hi in [('U',7,11),('R',20,29),('C',20,28)] for n in range(lo,hi+1)]
    for ref in refs:
        p=parts[ref]
        x,y=xy(p.x,p.y)
        ic=ref.startswith('U')
        for num,net,a,b,w,h,d,_ in p.pins:
            col='#ffa470' if num=='1' and (ic or ref=='J3') else '#81b4b8'
            cx,cy=x-a*scale,y+b*scale
            if d:
                svg.append(f'<circle cx="{cx}" cy="{cy}" r="{w*scale/2}" fill="{col}"/><circle cx="{cx}" cy="{cy}" r="{d*scale/2}" fill="#113d46"/>')
                label(cx+26,cy+6,num,15,'white','middle')
            else:
                svg.append(f'<rect x="{cx-w*scale/2}" y="{cy-h*scale/2}" width="{w*scale}" height="{h*scale}" fill="{col}"/>')
        if ref=='J3':
            label(x,y-39,'J3',19,'white','middle')
            continue
        fill='#a23321' if ref=='R20' else '#2b7e7a' if ref[0]=='C' else '#16252c'
        w,h=(24,41) if ic else (40,18)
        svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="4" fill="{fill}"/>')
        label(x,y+4,ref,11 if ic else 12,'white','middle')
    label(62,986,'J3 socket installs from the front.',18,'#def4f4')
    label(62,1018,'The pin tails are shown from below.',18,'#def4f4')
    label(62,1050,'Battery disconnected during testing.',18,'#def4f4')
    label(500,170,'R20   /   LEAVE OPEN',24,'#a23321')
    label(500,204,'Orange marks pin 1 of J3 and each IC.')
    label(500,235,'White numbers show the J3 pin order.')
    label(500,272,'J3    X5   /   GND   /   X3   /   GND   /   XRX   /   XTX',17,'#14706c')
    for n,ref in enumerate(refs[1:]):
        p=parts[ref]
        y=328+n*32+(18 if n>=5 else 0)+(18 if n>=15 else 0)
        label(500,y,ref,18,'#a23321' if ref=='R20' else '#14706c')
        label(573,y,p.value,17)
    svg.append('</g></svg>')
    (root/'hardware/right/display.svg').write_text('\n'.join(svg)+'\n')

display_detail()


def contact_template():
    """1:1 shim and drill references. Side elevation is enlarged."""
    c=cfg['display']['contact']
    ys=c['y_mm']
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
         '<rect width="210" height="297" fill="white"/>',
         '<g font-family="sans-serif" fill="#173546">']
    def text(x,y,t,size=3.4,fill='#173546'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}">{t}</text>')
    def rect(x,y,w,h,color):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
    text(16,21,'DIALUME    /    RIGHT RGB    /    J3',6)
    text(16,32,'6604P-40G-121 + 6604S-40   •   USB edge up   •   screen removed   •   mm   •   A4 at 100%')
    text(16,49,'01    /    Top view     1:1',4.4)
    for x,title,d in [(24,'Main PCB',c['drill_mm']),(91,'Display',.90)]:
        text(x-7,60,title)
        for i,y in enumerate(ys):
            color='#ac4325' if not i else '#173546'
            svg.append(f'<circle cx="{x}" cy="{66.27+y-ys[0]}" r="{d/2}" fill="none" stroke="{color}" stroke-width=".10"/>')
        text(x-6,88,f'Ø{d:.2f}')
    text(112,60,'1     X5        TP7     /     rear')
    text(112,66,'2     GND    TP8')
    text(112,72,'3     X3        TP13')
    text(112,78,'4     GND    TP14',3.4,'#ac4325')
    text(112,84,'5     XRX     TP15')
    text(112,90,'6     XTX     TP16')
    text(16,103,'1 × 6    /    2.54 pitch    /    12.70 between end centres    /    pin 1 at USB end')
    text(16,118,'02    /    From the centre of the keyboard     5:1',4.4)
    def layer(z,h,color,x=18,w=88):
        rect(x,198-5*(z+h),w,5*h,color)
    layer(12.385,1.44,'#263849')
    layer(c['height_mm'],1.6,'#23656c')
    layer(-1.6,1.6,'#23656c')
    t=c['socket_seat_mm']
    z=c['height_mm']
    shoulder=z-c['header_mm']
    assert abs(shoulder-t-c['socket_mm'])<1e-6
    layer(0,t,'#83b7a5',24,76.2)
    for i,y in enumerate(ys):
        x=24+5*(y-ys[0])
        layer(t-c['socket_tail_mm'],c['socket_tail_mm'],'#8297a4',x+5.075,2.55)
        layer(t,c['socket_mm'],'#60788b',x+3.25,6.2)
        layer(t+1.2,3,'#354554',x,12.7)
        layer(shoulder-c['contact_mm'],c['contact_mm'],'#d09436',x+5.175,2.35)
        layer(shoulder,c['header_mm'],'#d09436',x+2.925,6.85)
        layer(z,c['header_tail_mm'],'#d09436',x+4.725,3.25)
        layer(z-3.45,3,'#516d7f',x,12.7)
        text(x+5.1,165,str(i+1),4,'white')
    for y,label in [(134,'Touch glass (shared STEP estimate)'),(145,'0.40 exposed pin / joint ≤ 0.70'),
                     (152,'XIAO   /   PCB 1.60'),(163,'6604P-40G-121   /   4.05'),
                     (173,'Shoulder limit shown for reference'),
                     (184,'6604S-40   /   4.20'),(196,'Insulator t = 0.55 in this example'),
                     (204,'Main PCB   /   1.60'),(213,'Socket tail below PCB = 1.63 − t')]:
        text(112,y,label)
    text(16,223,'Fully mate by hand. Measure seating face to seating face H. Never force the shoulders together.')
    text(16,231,'Seat t = actual board gap (nominal 8.80) − H. Stop outside 0–0.80 or if tail below PCB is under 0.80.')
    text(16,239,'Trim Ø0.65 tails to 2.00 before fitting the display. Keep Ø0.47 mating pins intact. Verify all six contacts.')
    text(16,247,'Power off. R20 open. Plate omitted. Disconnect J3 before using display USB.')
    svg.append('<path d="M18 267h100 M191 167v100" stroke="#173546" stroke-width=".15" fill="none"/>')
    text(18,262,'100 mm     /     verify both axes')
    svg.append('</g></svg>')
    (root/'hardware/right/leads.svg').write_text('\n'.join(svg)+'\n')

contact_template()
