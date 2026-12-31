"""A4 1:1 component templates for dry fitting."""
from electronics import components,cfg,layout,root,edge,point,is_sensor_supply
def left_template():
    side='left'
    items=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<g transform="translate(40 52)" fill="none" stroke="#244258" stroke-width=".16" font-family="sans-serif">']
    def txt(x,y,s,h=2.5):
        items.append(f'<text x="{x}" y="{y}" font-size="{h}" fill="#163a50" stroke="none" text-anchor="middle">{s}</text>')
    def rect(x,y,w,h):
        items.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}"/>')
    def circle(x,y,d,c='#38566b'):
        items.append(f'<circle cx="{x}" cy="{y}" r="{d/2}" stroke="{c}"/>')
    txt(65,-24,'DIALUME   /   '+side.upper()+'   /   REV 1C',5)
    txt(65,-15,'TOP VIEW     •     124 × 84 mm     •     FIT CHECK ONLY',3)
    txt(cfg['mcu_center_x'][side],-5,'U1 UNDER / ONE USB ONLY')
    items.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in edge(side))+'"/>')
    circle(*point(layout[side]['trackball']),cfg['ball_diameter'][side],'#be5935')
    for p in components(side):
        x,y=p.x,p.y
        if p.ref=='J2':rect(x,y-.95,8.6,5.9)
        if p.ref=='U1':rect(x,y,18,33)
        if p.ref.startswith('SW'):
            w=layout['thumb_switch']['plate_clearance_mm'] if p.value=='GLP3' else 14.1
            rect(x,y,w,w)
        if p.ref.startswith('EC'):
            rect(x,y,12.4,13.4)
            circle(x,y,15.2)
        if p.ref=='U1':txt(x+5.5,2+cfg['mcu_y_shift'][side],'1',1.7)
        if p.ref.startswith('H'):pass
        elif p.ref.startswith('D') and p.ref!='D91':txt(x,y+.6,'K '+p.ref,1.45)
        elif p.ref.startswith('SW'):txt(x,y+4.4,p.ref+(' 3PIN' if p.ref==cfg['three_pin_mx'][side] else ' LP3' if p.value=='GLP3' else ''),1.6)
        elif p.ref.startswith('EC'):txt(x,y+.65,p.ref,2)
        elif p.ref=='U1':txt(x,y,'U1')
        else:txt(x,y-1.6,p.ref,1.7)
        for number,net,a,b,w,h,d,label in p.pins:
            if d:circle(x+a,y+b,d,'#007972' if number else '#6e4c3f')
            else:rect(x+a,y+b,w,h)
    items.append('<path d="M15 156v-6m0 3h100m0 3v-6M-9 20h-6m3 0v100m-3 0h6" stroke-width=".3"/>')
    txt(65,161,'Check both bars = 100 mm   /   A4, print at 100%, no scaling',3)
    txt(65,171,'Teal = plated holes   •   Brown = non-plated   •   Vias omitted')
    items.append('</g></svg>')
    (root/'hardware'/side/'fit.svg').write_text('\n'.join(items)+'\n')

left_template()

def right_template():
    """Print the two copper faces at 1:1 with the USB edge at the top."""
    width, height = cfg['pcb']
    parts = components('right')
    ink, copper, alert = '#173546', '#167672', '#b44219'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<g font-family="sans-serif" text-anchor="middle">']
    def label(x, y, name, size=3, color=ink):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{name}</text>')
    label(105, 13, 'DIALUME    /    RIGHT    /    REV 1E', 5)
    label(105, 21, 'A4   •   100%   •   USB edge up   •   fit check only   •   vias omitted')
    for back, top in [(False, 34), (True, 154)]:
        def xx(x):
            return 105 + (width/2-x if back else x-width/2)
        def box(x, y, w, h, fill, stroke='none'):
            svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width=".14"/>')
        label(105, top-4, 'B.Cu    /    UNDERSIDE    /    J1, J2, U1' if back else 'F.Cu    /    KEY SIDE    /    R20 UNPOPULATED', 3.5)
        points=' '.join(f'{xx(x)},{top+y}' for x,y in edge('right'))
        svg.append(f'<polygon points="{points}" fill="#f3f8f8" stroke="{ink}" stroke-width=".16"/>')
        for p in parts:
            x,y=xx(p.x),top+p.y
            rear=p.ref in ('J1','J2') or is_sensor_supply(p.ref)
            if back and p.ref=='U1':
                box(x,y,18,33,'none','#8297a7')
                label(x,y,'U1',2)
            if not back and p.ref.startswith('SW'):
                w=layout['thumb_switch']['plate_clearance_mm'] if p.value=='GLP3' else 14.1
                box(x,y,w,w,'none','#8297a7')
                label(x,y+4.4,p.ref+(' 3PIN' if p.ref==cfg['three_pin_mx']['right'] else ' LP3' if p.value=='GLP3' else ''),1.6)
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
            if not back and p.ref in ('U7','U8','U9','U10','R20','D92'):
                label(x,y+.5,'K   D92' if p.ref=='D92' else p.ref,1.45, alert if p.ref in ('R20','D92') else ink)
        j3=next(p for p in parts if p.ref=='J3')
        label(xx(-6),top+j3.y-4.3,'J3 / 1',2.6,alert)
    label(105,124,'Orange: J3 pin 1 (X5), U1 pin 1 (GP10), D92 cathode (R3) and R20 pads.',2.9,alert)
    label(105,131,'J3 from top: X5 / GND / X3 / XRX / XTX.   Leave R20 out and JP1, JP2 open.',3)
    label(105,138,'Turn the board left to right to compare both faces. Check J1 on the underside.')
    label(105,247,'J2 pin 1 = 1.8 V only   •   X3 is separate from main 3V3   •   Do not power up.',3,alert)
    svg.append('<path d="M55 258v6m0 -3h100m0 -3v6M18 35h6m-3 0v100m-3 0h6" fill="none" stroke="#173546" stroke-width=".23"/>')
    label(105,271,'Both bars must measure 100 mm. Disable fit to page.',3.3)
    svg.append('</g></svg>')
    (root/'hardware/right/fit.svg').write_text('\n'.join(svg)+'\n')

right_template()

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
    text(105,16,'DIALUME    /    LEFT 1C  /  RIGHT 1E    /    SENSOR SUPPLY',5.4)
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
