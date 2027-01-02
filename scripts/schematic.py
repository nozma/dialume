"""Create net-labelled KiCad schematics using the same component definitions as PCB."""
import electronics as e
from math import ceil
from xml.etree import ElementTree as ET

def fx(size=1,just=''):
    return f'(effects(font(size {size} {size})){just})'
def prop(name,v,x,y,hide=''):
    return f'(property "{name}" "{v}"(at {x} {y} 0){fx(1,hide)})'
def draw(side):
    root=e.uid(side,'root')
    folder=e.root/'hardware'/side
    parts=[p for p in e.components(side) if not p.ref.startswith('H')]
    revision='RGB - DEV-18288' if side!='sensor' else '1D - PROTOTYPE'
    prefix=f'(kicad_sch(version 20231120)(generator "dialume")(uuid "{root}")(paper "A2")(title_block(title "Dialume / {side}")(rev "{revision}"))'
    if side!="sensor":prefix=prefix.replace('(paper "A2")','(paper "A0")')
    symbols={}
    sheet=[]
    def note(x,y,s,h=2):
        sheet.append(f'(text "{s}" (exclude_from_sim no)(at {x} {y} 0){fx(h,"(justify left)")}(uuid "{e.uid(side,s)}"))')
    note(18,17,'DIALUME   /   '+side.upper()+'   /   REV '+revision.split()[0],3)
    if side=='sensor':
        note(18,26,'PMW3610 / LM18-LSI  |  1V8 ONLY / left RGB / right RGB  |  verify supply timing and cable orientation before power')
    else:
        note(18,26,'ONE USB ONLY. TRRS: T=DATA, R1=R to L, R2=L to R, S=GND. Power off to connect. JP1/JP2 solder links: open for test.',1.6)
        note(18,36,'01    RP2040  /  LINK  /  SENSOR')
        note(18,147,'DEV-18288    U1 pads 2-13: J3.12-1   /   15-26: J4.1-12.   Evaluation only. U12 drives R0 through R7.',1.6)
        note(18,159,'02    SWITCH MATRIX   /   COL2ROW   /   DIODE K TO ROW')
        note(18,380,'03    J1 TOP OR JB1 BOTTOM / ENCODER PUSH SWITCHES' if side=='left' else '03    J1 TOP OR JB1 BOTTOM / XIAO / R20 OPEN - NO USB ON DISPLAY / J3: TP7 TP8 TP13 TP14 TP15 TP16')
        note(18,434,'04    SENSOR POWER AND LEVEL SHIFT  /  BOTTOM  /  1V8 ONLY')
        note(18,551,'J2 PIN 1 = 1V8 ONLY. NEVER CONNECT A 3V3 SENSOR HARNESS OR A PREVIOUS BOARD REVISION.',1.8)
        note(18,562,'C14: LEFT 220 nF / RIGHT 2.2 uF. U6: 1DIR HIGH, 2DIR SELECTS SDIO. BOTH OUTPUT ENABLES ACTIVE LOW.',1.8)
    rgb=0
    astro=0
    extra=0
    supply=0
    for p in parts:
        ref=p.ref
        p.pins=[a for a in p.pins if a[0]]
        if ref=='U1':x,y=45,92
        elif side!='sensor' and e.is_sensor_supply(ref):
            if ref.startswith('U'):
                x,y={'U4':(59,489),'U5':(160,489),'U6':(262,489)}[ref]
            else:
                x,y=370+85*(supply%5),465+34*(supply//5)
                supply+=1
        elif ref.startswith('L') or ref in ('U12','U13','U14','U15','U16','FB1') or (ref[0] in 'RC' and int(ref[1:])>=30):
            x,y=80+96*(rgb%11),593+39*(rgb//11)
            rgb+=1
        elif ref.startswith('EC'):x,y=55+(int(ref[-1])-1)*110,400
        elif ref in ('U7','U8','U9','U10','U11') or (ref[0] in 'RC' and 20<=int(ref[1:])<=29):
            k=astro
            astro+=1
            x,y=125+64*(k%11),400+21*(k//11)
        elif ref=='J3':x,y=55,400
        elif ref.startswith('SW') or (ref.startswith('D') and int(ref[1:])<90):
            diode=ref.startswith('D')
            idx=int(ref[1:] if diode else ref[2:])
            n='K'+str(idx)
            pair=[k for k in parts if k.ref in ['SW'+str(idx),'D'+str(idx)]]
            r=int(next(k.pins[0][1][1:] for k in pair if k.ref[0]=='D'))
            c=int(next(a[1][1:] for k in pair for a in k.pins if a[1] and a[1].startswith('C'))) if len(pair)>1 else 5
            c=c%3+3*(r%2);r//=2
            x,y=48+94*c,176+50*r+int(diode)*20
        else:
            x,y=(133+87*(extra%5),59+33*(extra//5)) if side=='sensor' else (117+73*(extra%7),54+27*(extra//7))
            extra+=1
        x=round(x/1.27)*1.27;y=round(y/1.27)*1.27
        val=p.value
        width=12.7 if ref=='U1' else 10.16
        height=2.54*(ceil(len(p.pins)/2)+1)
        fp='Dialume:'+val
        ident='Dialume:'+val
        name=ref.rstrip('0123456789')
        props=prop('Reference',name,0,height+3.81)+prop('Value',val,0,height+1.27)+prop('Footprint',fp,0,0,'hide')
        geom=f'(rectangle(start {-width} {height})(end {width} {-height})(stroke(width 0.254)(type default))(fill(type background)))'
        pins=[]
        for j,(num,n,_,_,_,_,_,label) in enumerate(p.pins):
            half=ceil(len(p.pins)/2)
            sign=-1 if j<half else 1
            dx=(width+5.08)*sign
            dy=(half-1-2*(j%half))*2.54
            kind='passive'
            if ref in ('U1','U12') and n and side!='sensor':
                if (ref=='U1' and n in ('RA','RB','RC','LED_DATA','LED_EN')) or n in ['R0','R1','R2','R3','R4','R5','R6','R7','SCLK','CS','DIR','OE_N','DTX','XREQ','XARM']:kind='output'
                elif n in ('SDIO','LINK'):kind='bidirectional'
                elif n not in ('GND','RAW','3V3'):kind='input'
            pins.append(f'(pin {kind} line (at {dx} {dy} {0 if sign<0 else 180})(length 5.08)(name "{label}"{fx()})(number "{num}"{fx()}))')
            at=f'{x+dx:.3f} {y-dy:.3f}'
            u=e.uid(side,ref+'-'+num)
            if n:
                opts='(justify '+('right' if sign<0 else 'left')+')'
                sheet.append(f'(global_label "{n}" (shape passive)(at {at} {180 if sign<0 else 0}){fx(1.12,opts)}(uuid "{u}"))')
            else:sheet.append(f'(no_connect(at {at})(uuid "{u}"))')
        bom='no' if ref in ('JP1','JP2') else 'yes'
        symbols[ident]=f'(symbol "{ident}"(pin_names(offset 1))(in_bom {bom})(on_board yes){props}(symbol "{val}_0_1" {geom})(symbol "{val}_1_1" {" ".join(pins)}))'
        props=prop('Reference',ref,x,y-height-3.81)+prop('Value',val,x,y-height-1.27)+prop('Footprint',fp,x,y,'hide')
        dnp = ('(dnp yes)' if ref=='R20' else '(dnp no)') if side=='right' else ''
        sheet.append(f'(symbol(lib_id "{ident}")(at {x} {y} 0)(unit 1)(in_bom {bom})(on_board yes){dnp}(uuid "{e.uid(side,"sch"+ref)}"){props}(instances(project "dialume"(path "/{root}"(reference "{ref}")(unit 1)))))')
    syms='\n'.join(symbols.values())
    (folder/'dialume.kicad_sch').write_text(prefix+'\n(lib_symbols\n'+syms+')\n'+'\n'.join(sheet)+'\n(sheet_instances(path "/"(page "1"))))\n')
    (folder/'Dialume.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "dialume")\n'+syms.replace('(symbol "Dialume:', '(symbol "')+')\n')
    (folder/'sym-lib-table').write_text('(sym_lib_table\n  (version 7)\n  (lib (name "Dialume")(type "KiCad")(uri "${KIPRJMOD}/Dialume.kicad_sym")(options "")(descr "Dialume Rev.1")))\n')

for side in ('left','right','sensor'):
    draw(side)
