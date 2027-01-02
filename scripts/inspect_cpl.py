"""Independent Dialume trial BOM/CPL audit. No file generation, upload, or vendor rotation approval."""
import csv
from math import isclose
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'hardware/catalog.csv'
SIDES = ('left','right','sensor')
BOM_FIELDS = ['Comment','Designator','Footprint','LCSC Part #']
CPL_FIELDS = ['Designator','Mid X','Mid Y','Layer','Rotation']

def require(condition,*detail):
    if not condition:
        raise ValueError(detail)

def rows(path, header=None):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream)
        if header:
            require(reader.fieldnames==header,path.name,'columns',reader.fieldnames)
        return list(reader)

def table(path,header=None):
    result={}
    for row in rows(path,header):
        require(None not in row and all(v is not None for v in row.values()),path.name,'invalid fields')
        refs=row['Designator'].split(',')
        require(header!=CPL_FIELDS or len(refs)==1,path.name,'multiple placements')
        for ref in refs:
            ref=ref.strip()
            require(re.fullmatch(r'[A-Z]+[1-9]\d*',ref) and ref not in result,path.name,'duplicate or invalid reference',ref)
            result[ref]=row
    return result

def pads(block):
    data={}
    for line in block.splitlines():
        if not line.startswith('(pad ') or ' smd ' not in line: continue
        match=re.match(r'\(pad "([^"]+)" smd rect\(at (\S+) ([^)]+)\)\(size (\S+) ([^)]+)\)\(layers "([FB])\.Cu"(?: "\6\.Paste")? "\6\.Mask"\)',line)
        require(match,'SMD pad format/stackup mismatch',line)
        key,x,y,w,h,face=match.groups()
        require(key not in data,'duplicate pad',key)
        net=re.search(r'\(net \d+ "([^"]+)"\)',line)
        data[key]=(float(x),float(y),float(w),float(h),face,net[1] if net else '')
    return data

def led_order(side):
    # Read the firmware's actual lookup table rather than duplicating the routed chain.
    text=(ROOT/'firmware/dialume/dial_led_map.h').read_text()
    matrix=re.findall(r'\{([\d,\sNO_LED]+)\}',text)[:8]
    offset=0 if side=='left' else 20
    rows=matrix[:4] if side=='left' else matrix[4:]
    require(len(rows)==4 and all(len(r.split(','))==6 for r in rows),side,'firmware LED matrix')
    wired=[(int(v)-offset,2*r+c//3,c%3) for r,row in enumerate(rows)
           for c,v in enumerate(row.split(',')) if v.strip()!='NO_LED']
    count=20 if side=='left' else 18
    require(sorted(i for i,_,_ in wired)==list(range(count)),side,'firmware LED coverage')
    return wired

# Public EasyEDA component-face CAD, dimensions in mm, X right and Y down.
# https://easyeda.com/api/products/C5378731/components?version=6.4.19.5
# Query by the corresponding LCSC code. These are library pin-1 vectors
# from package center, independent of the generator and its angle table.
# Confirm JLC's machine-specific zero and cathode marks in placement review.
LIBRARY_PIN1={
    'C5378731':(-2.705,.750), 'C41430893':(-6.725,-1.270),
    'C81598':(-1.735,0), 'C75547':(1.235,.950),
    'C111738':(-.950,1.149), 'C2869734':(-.650,1.100),
    'C2877863':(1.100,.950), 'C131941':(1.350,.950),
    'C2867798':(-2.275,2.866), 'C485077':(-2.275,2.866),
    'C7666':(1.300,.950), 'C7136368':(-.950,1.200),
    'C202118':(1.250,1.625), 'C7843':(1.350,.950), 'C5219190':(-.750,.640), 'C79112':(3.511,0),
}

def placement_angles(side,ref,code,lands,mid=(0.,0.)):
    # Mirror left/right once to see the mounted underside with USB edge up.
    x,y=lands['1'][:2]
    target=(x-mid[0] if side=='sensor' else mid[0]-x, y-mid[1])
    u,v=LIBRARY_PIN1[code]
    allowed=[]
    for angle in range(0,360,90):
        # Pad lengths differ from the library, e.g. the custom SOT-23 toe.
        # The board geometry itself is checked exactly by verify_pattern.
        # The Panasonic land length is customized to D2E. Audit its exact
        # coordinates below and compare direction with the library positive end.
        tolerance=.48 if code=='C79112' else .21
        if max(abs(u-target[0]),abs(v-target[1]))<tolerance:
            allowed.append(angle)
        u,v=v,-u
    require(len(allowed)==1,side,ref,'unknown component-face pin 1',code,target)
    return tuple(allowed)

def verify_pattern(side,ref,val,lands):
    # Bottom placement, viewed from the board top, as drawn in KiCad (+Y down).
    # Compare positive-Y-down pad geometry against reference package orientations.
    # Sensor RC bodies are unpolarized and stand vertically on the board.
    def pin(k,x,y,w,h,net=None):
        actual=lands[str(k)]
        require(all(isclose(a,b,abs_tol=1e-5) for a,b in zip(actual[:4],(x,y,w,h))),side,ref,k,'pad geometry',actual)
        if net is not None: require(actual[5]==net,side,ref,k,'net',net,actual[5])
    def count(n):
        require(len(lands)==n,side,ref,'pad count',len(lands),n)
    if ref=='C39':
        count(2)
        require(val=='6TPE330MAP',side,ref,'polarized capacitor')
        pin(1,0,-3.05,2.9,2.4,'BUFIN')
        pin(2,0,3.05,2.9,2.4,'GND')
        return None
    if ref=='FB1':
        count(2)
        require(val=='DFE252012P-1R0M=P2',side,ref,'inductor')
        pin(1,-1,0,.8,2,'LX1')
        pin(2,1,0,.8,2,'LX2')
        return (0,180)
    if ref[0] in 'RC':
        count(2)
        sep,w,h={'0402':(.5,.55,.55),'0603':(.8,.85,.95),'0805':(.95,1.1,1.4)}[val[-4:]]
        if side!='sensor' and val=='100nF-0402': sep,w,h=.50,.56,.62
        if side!='sensor':
            power={
                'R30':('47k-0603','RA','GND'), 'R31':('47k-0603','RB','GND'),
                'R32':('47k-0603','RC','GND'), 'R33':('47k-0603','LED_EN','GND'),
                'R34':('470R-0603','LED_BUF','LED0'),
                'C30':('100nF-0603','3V3','GND'), 'C31':('1uF-0603','LED_IN','GND'),
                'C32':('10nF-0603','LED_CT','GND'), 'C33':('100nF-0603','3V3','GND'),
                'C34':('100nF-0603','VLED','GND'),
                'R4':('82k-0805','ILIM','GND'),'R22':('210k-0805','XIL','GND'),
                'R35':('1R-0805','LED_SW','BUFIN'), 'R39':('330R-0805','LED_QOD','LED_SW'),
                'R36':('130k-0603','BOOST_FB','VLED'), 'R37':('15k-0603','GND','BOOST_FB'),
                'R38':('220k-0603','BUFIN','BOOST_EN'),
                'C35':('22uF-V-0805','GND','BUFIN'), 'C36':('22uF-V-0805','GND','VLED'),
                'C37':('22uF-V-0805','GND','VLED'), 'C38':('1uF-0603','BOOST_EN','GND'),
            }.get(ref)
            if ref.startswith('C') and int(ref[1:])>100:power=('100nF-0402','VLED','GND')
            if power:require((val,lands['1'][5],lands['2'][5])==power,side,ref,'RGB passive',power)
        vertical = side=='sensor' or ref in ('R35','R38','R39','C35','C36','C37')
        for k,dx in enumerate((-sep,sep),1):
            if vertical: pin(k,0,dx,h,w)
            else: pin(k,dx,0,w,h)
        return (90,270) if vertical else (0,180)
    if ref.startswith('L'):
        count(4)
        order=led_order(side)
        i,_,_=order[int(ref[1:])-1]
        angle={(-2.775,-.755):0,(-.755,2.775):90,(2.775,.755):180}[lands['1'][:2]]
        require(val==f'SK6812MINI-EA-{angle}',side,ref,'LED footprint')
        out=f'LED{i+1}' if i+1<len(order) else None
        if out is None:require(lands['2'][5].startswith('unconnected-'),side,ref,'DOUT end')
        for k,(x,y,net) in enumerate(((-2.775,-.755,'VLED'),(-2.775,.755,out),(2.775,.755,'GND'),(2.775,-.755,f'LED{i}')),1):
            w,h=.75,.82
            if angle==90:x,y,w,h=y,-x,h,w
            if angle==180:x,y=-x,-y
            pin(k,x,y,w,h,net)
        return None
    if ref=='D91':
        count(2)
        require(val=='PESD3V3L1BA',side,ref,val)
        pin(1,-1.05,0,.95,.6,'DATA')
        pin(2,1.05,0,.95,.6,'GND')
        return (0,180)
    if ref[0]=='D':
        count(2)
        if (side,ref) in (('left','D3'),('right','D2')):
            require(val=='1N4148W-90' and re.fullmatch('R[0-7]',lands['1'][5]),side,ref,'rear cathode')
            pin(1,0,-1.55,1.2,1.5)
            pin(2,0,1.55,1.2,1.5,'K'+ref[1:])
            return None
        require(val=='1N4148W' and re.fullmatch('R[0-7]',lands['1'][5]),side,ref,'diode cathode')
        pin(1,-1.55,0,1.5,1.2,'R6' if ref=='D92' else None)
        pin(2,1.55,0,1.5,1.2,'C2' if ref=='D92' else 'K'+ref[1:])
        return None
    if ref=='Q1':
        count(3)
        pin(1,-.95,-1.05,.7,1.1,'3V3')
        pin(2,.95,-1.05,.7,1.1,'TEST')
        pin(3,0,1.05,.7,1.1,'BUS')
        return None
    if ref=='J2':
        require(val=='FH12-6S-0.5SH',side,ref,val)
        count(8)
        top=side=='sensor'
        nets=('1V8','SCLK','SDIO','MOTION','CS','GND') if top else ('1V8','SCK_L','SD_L',None,'CS_L','GND')
        for k,net in enumerate(nets,1): pin(k,(k-3.5)*.5,-1.85 if top else 1.85,.3,1.3,net)
        for k in (1,2): pin('MP'+str(k),(2*k-3)*3.15,1.4 if top else -1.4,1.8,2.2)
        return None
    if ref in ('U15','U16'):
        if ref=='U15':
            require(val=='TPS631000DRLR',side,ref,'regulator')
            matrix=[['VLED','LX2','LX1','BUFIN'],['BOOST_FB','GND','GND','BOOST_EN']]
            h,w,sep,pitch=.67,.30,.74,.50
        else:
            require(val=='LM66100DCKR-90',side,ref,'ideal diode')
            matrix=[['RAW','GND','LED_IN'],['LED_IN','GND',None]]
            h,w,sep,pitch=.9,.4,1.1,.65
        n=len(matrix[0])
        count(2*n)
        for j in range(n):
            x=((n-1)/2-j)*pitch
            pin(1+j,x,sep,w,h,matrix[0][j])
            pin(2*n-j,x,-sep,w,h,matrix[1][j])
        if ref=='U16':require(lands['4'][5].startswith('unconnected-'),side,ref,'NC')
        return None
    pin_nets={
        'U2': 'VIN GND VIN - ILIM TX5',
        'U3': 'RX5 GND VIN - GND VIN',
        'U4': '3V3 GND 3V3 - RAW1V8',
        'U5': 'RAW1V8 GND ON_DELAY CT 1V8 1V8',
        'U6': '3V3 3V3 DIR SCLK CS SDIO UNUSE_A GND GND UNUSE_B SD_L CS_L SCK_L OE_N OE_N 1V8',
        'U7': 'XF GND XON - XIL XD',
        'U8': 'XD GND X5 - GND X5',
        'U9': '3V3 GND DTX XRX X3 X3',
        'U10': 'X3 GND XTX DRX 3V3 3V3',
        'U11': 'XREQ XARM GND XON 3V3',
        'U12': 'RA RB RC GND GND 3V3 R7 GND R6 R5 R4 R3 R2 R1 R0 3V3',
        'U13': 'LED_IN GND LED_EN LED_CT LED_QOD LED_SW',
        'U14': '3V3 GND LED_DATA LED_BUF 3V3 VLED',
    }[ref].split()
    count(len(pin_nets))
    if ref=='U6': dx,pitch,w,h=2.9,.65,1.5,.4
    elif ref=='U12': dx,pitch,w,h=2.85,.65,1.5,.4
    elif ref in ('U3','U8'): dx,pitch,w,h=1.1,.65,.9,.4
    else: dx,pitch,w,h=1.3,.95,(1.15 if ref in ('U4','U5','U13','U14') else 1.1),.6
    half=(len(pin_nets)+1)//2
    flip=-1 if side=='left' and ref=='U6' else 1
    for k,net in enumerate(pin_nets,1):
        j=k-1 if k<=half else len(pin_nets)-k
        if len(pin_nets)==5 and k==4:j=2  # empty center pad on the two-pin edge
        pos=(-dx if k<=half else dx)*flip,((half-1)/2-j)*pitch*flip
        if net=='-':require(lands[str(k)][5].startswith('unconnected-'),side,ref,k,'unexpected net')
        pin(k,*pos,w,h,net if net!='-' else None)
    return None

def board(side):
    catalog={r['value']:r['code'] for r in rows(CATALOG)}
    design=ROOT/'hardware'/side
    pcb=(design/'dialume.kicad_pcb').read_text()
    active={}
    nets={}
    for block in pcb.split('\n(footprint ')[1:]:
        block=block.split('\n)\n',1)[0]
        ref=re.search(r'\(property "Reference" "([^"]+)"',block)[1]
        val=re.search(r'\(property "Value" "([^"]+)"',block)[1]
        lands=pads(block)
        nets[ref]={num:net for num,net in re.findall(r'^\(pad "([^"]+)" .*?\(net \d+ "([^"]+)"\)',block,re.M)}
        for line in block.splitlines():
            if line.startswith('(pad ') and ' smd ' in line:
                require(('.Paste"' in line)==(ref not in ('R20','J1','JP1','JP2')),side,ref,'solder paste mismatch')
        if ref in ('JP1','JP2'):
            require(f'(gr_text "{ref}" ' in pcb and any(f'(gr_text "{ref}" ' in line and '(layer "B.SilkS")' in line and '(justify mirror)' in line for line in pcb.splitlines()),side,ref,'underside marking')
            require('exclude_from_pos_files exclude_from_bom' in block and block.count('(pad ')==2,side,ref,'solder jumper')
            pair=('RAW','VIN') if ref=='JP1' else ('LINK','TEST')
            require(lands=={str(i+1):(x,0,.95,1.5,'B',pair[i]) for i,x in enumerate((-.6,.6))},side,ref,'bottom open lands')
            continue
        if ref=='R20':
            require(' dnp exclude_from_pos_files' in block,side,'R20 DNP flag')
            continue
        if not lands or ref=='J1':continue
        head=block.splitlines()[0]
        mount='F' if side=='sensor' else 'B'
        require(f'(layer "{mount}.Cu")' in head and all(p[4]==mount for p in lands.values()),side,ref,'mount side')
        require(' dnp ' not in block and 'exclude_from_pos_files' not in block,side,ref,'DNP')
        x,y=map(float,re.search(r'\(at (\S+) ([^)]+)\)$',head).groups())
        model=pads((design/'Dialume.pretty'/(val+'.kicad_mod')).read_text())
        require(model.keys()==lands.keys(),side,ref,'footprint pin map')
        for k,(u,v,w,h,face,_) in model.items():
            require(face=='F' and lands[k][:4]==(u,v if mount=='F' else -v,w,h),side,ref,k,'library face mismatch')
        if val.startswith('MX-HS-'):
            require(val=='MX-HS-0' and catalog[val]=='C41430893',side,ref,'socket part')
            for pin,pos in [('1',(6.09,-5.08)),('2',(-7.36,-2.54))]:
                require(tuple(lands[pin][:4])==(*pos,2.55,2.50),side,ref,'socket land',pin)
            holes=re.findall(r'np_thru_hole circle\(at (\S+) ([^)]+)\).*?\(drill ([^)]+)\)',block)
            require(sorted(tuple(map(float,h)) for h in holes)==sorted([
                (0,0,5),(-5.08,0,1.7),(5.08,0,1.7),(-3.81,-2.54,3),(2.54,-5.08,3)]),
                side,ref,'MX switch hole pattern')
            mid=[(a+b)/2 for a,b in zip(lands['1'][:2],lands['2'][:2])]
            angles=placement_angles(side,ref,catalog[val],lands,mid)
            active[ref]=(val,x+mid[0],-y-mid[1],angles)
        else:
            angles=verify_pattern(side,ref,val,lands)
            mid=(0.,0.)
            if ref=='J2':
                require(catalog[val]=='C202118',side,ref,'FH12 part')
                mid=(0.,(lands['1'][1]+lands['MP1'][1])/2)
            if ref=='D91': require(catalog[val]=='C51450',side,ref,'TVS part')
            if angles is None:angles=placement_angles(side,ref,catalog[val],lands,mid)
            active[ref]=(val,x,-y-mid[1],angles)
    if side!='sensor':
        for i,(_,r,c) in enumerate(led_order(side),1):
            require(nets[f'D{i}']['1']==f'R{r}' and nets[f'SW{i}']['1']==f'C{c}' and
                    nets[f'SW{i}']['2']==f'K{i}',side,i,'firmware matrix mismatch')
            require(f'L{i}' in active and f'C{100+i}' in active,side,i,'missing LED or bypass')
        for num,net in [(8,'RA'),(9,'RB'),(23,'RC'),(19,'LED_EN'),(24,'LED_DATA'),(20,'C2'),(21,'C1'),(22,'C0')]:
            require(nets['U1'][str(num)]==net,side,num,'RP2040 signal mismatch')
        require(('D92' in active)==(side=='right'),side,'identification diode mismatch')
    require(len(active)=={'left':139,'right':153,'sensor':13}[side],side,'unexpected number of SMD footprints',len(active))
    return active

def inspect(side,active,catalog,pcba):
    require({f.name for f in pcba.iterdir()}=={'BOM.csv','CPL.csv','manual.csv'},side,'unexpected output files')
    bom=table(pcba/'BOM.csv',BOM_FIELDS)
    codes=[b['LCSC Part #'] for b in rows(pcba/'BOM.csv')]
    require(len(set(codes))==len(codes),side,'split purchasing row for one part number')
    cpl=table(pcba/'CPL.csv',CPL_FIELDS)
    require(bom.keys()==cpl.keys(),side,'BOM/CPL mismatch',sorted(bom.keys()^cpl.keys()))
    require(not (cpl.keys()-active.keys()),side,'DNP/manual or unknown refs',sorted(cpl.keys()-active.keys()))
    manual=rows(pcba/'manual.csv',['Ref','Value','Disposition'])
    manual_map={entry['Ref']:entry for entry in manual}
    require(len(manual_map)==len(manual) and not manual_map.keys()&cpl.keys(),side,'duplicate manual or outsourced placement')
    parts=rows(ROOT/'hardware'/side/'parts.csv')
    board_refs={entry['Reference']:entry['Value'] for entry in parts if not entry['Reference'].startswith(('TP','H'))}
    faces={entry['Reference']:entry['Mount_side'] for entry in parts}
    require(board_refs.keys()==cpl.keys()|manual_map.keys(),side,'parts outside placement + manual lists',sorted(board_refs.keys()^(cpl.keys()|manual_map.keys())))
    for ref,entry in manual_map.items():
        require(board_refs[ref]==entry['Value'],side,ref,'manual value mismatch')
        face,action=entry['Disposition'].split(' - ',1)
        require({'front':'F','back':'B'}.get(face)==faces[ref],side,ref,'wrong assembly face')
        if ref=='R20':require('DNP' in action,side,ref,'R20 must remain unpopulated')
        if ref in ('JP1','JP2'):require('leave open' in action,side,ref,'open during test')
        if ref=='J1':require('split only' in action,side,ref)
        if ref=='JB1':require('Straight only' in action and 'bridge only' in action,side,ref)
        if ref=='U1' and side!='sensor':require('removable' in action,side,ref)
    omitted=sorted(active.keys()-cpl.keys())
    require(not omitted,side,'unexpected PCBA omissions',omitted)
    warnings=set()
    for ref,b in bom.items():
        val,x,y,angles=active[ref]
        cat=catalog[val]
        code=b['LCSC Part #']
        require(code==cat['code'] and re.fullmatch(r'C[1-9]\d*',code),side,ref,'bad LCSC number',code,val)
        require(b['Comment']==cat['mpn'],side,ref,'part comment',b['Comment'],val)
        package={'1N4148W-90':'1N4148W','22uF-V-0805':'22uF-0805','LM66100DCKR-90':'LM66100DCKR'}.get(val,val)
        if val.startswith('SK6812MINI-EA-'):package='SK6812MINI-EA'
        if val.startswith('MX-HS-'):package='CPG151101S11-16'
        require(b['Footprint']==package and val==board_refs[ref],side,ref,'footprint mismatch')
        require(cat['category'] in ('Basic','Extended') and cat['stock']!='0',side,ref,'unavailable/unconfirmed outsourced part',val)
        if not cat['stock']:warnings.add(val)
        c=cpl[ref]
        require(c['Layer'].strip().lower()==('top' if side=='sensor' else 'bottom'),side,ref,'wrong layer')
        for field,target in [('Mid X',x),('Mid Y',y)]:
            actual=float(c[field].strip().removesuffix('mm'))
            require(isclose(actual,target,abs_tol=.00051),side,ref,field,target,actual)
        angle=float(c['Rotation'])%360
        require(angle in angles,side,ref,'rotation',angle,'expected',angles)
    print(side,len(cpl),'placements checked, manual exceptions',omitted,'no stock estimate',sorted(warnings))

if __name__=='__main__':
    cat={r['value']:r for r in rows(CATALOG)}
    for s in SIDES:
        active=board(s)
        print(s,'KiCad geometry + mirrored library + nets OK',len(active))
        if '--geometry-only' not in sys.argv:inspect(s,active,cat,ROOT/'manufacturing/pcba'/s)
    print('Checked relative to EasyEDA component-face pin 1. JLCPCB machine offsets and final placement preview remain unverified.')
