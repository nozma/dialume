"""Cross-check generated data. Write manufacturing previews without identifying metadata."""
import json, re, struct, sys
from pathlib import Path
from collections import Counter
from scipy.spatial.transform import Rotation
from electronics import root,components,cfg,layout,edge

fw=root/'firmware/dialume'
keyboard=json.loads((fw/'keyboard.json').read_text())
matrix=keyboard['layouts']['LAYOUT']['layout']
assert len(matrix)==40
sensor_cfg=cfg['sensor']
optics=layout['trackball_sensor']
assert (optics['pcb_revision'],optics['connector_supply_v'],optics['power_pin'])==('1F',1.8,1)
# The layout specifies the installed orientation relative to the desk.
# CAD builds the sensors in the tilted board frame: roll, -incline, yaw.
def check_orientation(side):
    actual = Rotation.from_euler('X', cfg['tilt_deg'], degrees=True) * Rotation.from_euler(
        'ZYZ', [sensor_cfg['yaw'][side], -sensor_cfg['incline'][side], sensor_cfg['roll'][side]], degrees=True)
    sign = 1 if side == 'left' else -1
    target = Rotation.from_euler(
        'ZYZ', [optics['yaw_deg'][side], sign * optics['inclination_from_bottom_deg'][side],
                optics['roll_deg'][side]], degrees=True)
    error = (target.inv() * actual).magnitude()
    assert error < 1e-7, (side, 'sensor rotation error in radians', error)

assert layout['preview']['pitch_mm']==cfg['pitch']
for hand,diameter in cfg['ball_diameter'].items():
    assert abs(layout['preview']['ball_diameter'][hand]*cfg['pitch']-diameter)<1e-6
    check_orientation(hand)
    assert optics[hand+'_direction']=='towards pinky'
    assert sensor_cfg['incline'][hand]*(-1 if hand=='left' else 1)>0
for side in ['left','right','sensor']:
    parts={p.ref:p for p in components(side)}
    if side!='sensor':
        switches=[p for p in parts.values() if p.ref.startswith('SW')]
        assert len(switches)==(20 if side=='left' else 18)
        for p in switches:
            assert p.value=='MX-HS-0'
            assert [(x,y,w,h,d) for _,_,x,y,w,h,d,_ in p.pins]==[(0,0,5,5,5),(-5.08,0,1.7,1.7,1.7),(5.08,0,1.7,1.7,1.7),(-3.81,-2.54,3,3,3),(2.54,-5.08,3,3,3),(6.09,-5.08,2.55,2.5,0),(-7.36,-2.54,2.55,2.5,0)]
            assert parts['L'+p.ref[2:]].y>p.y
        assert (parts['J2'].x,parts['J2'].y)==(cfg['sensor']['j2_x'][side],cfg['sensor']['j2_y'][side])
    else:
        assert parts['U1'].value==optics['part']
        assert (parts['U1'].x,parts['U1'].y)==(8,6)
        assert parts['J2'].y==21.1
        assert all(d==parts['J2'].x-parts['U1'].x for d in sensor_cfg['socket_offset'].values())
    prefix=root/'work/fab-check'/side
    preview=root/'manufacturing/gerber'/side
    preview.mkdir(exist_ok=True,parents=True)
    real={True:Counter(),False:Counter()}
    for ext in ['gtl','gbl','gts','gbs','gto','gbo','gtp','gbp','gm1','PTH.drl','NPTH.drl']:
        f,=prefix.glob('*.'+ext if '.' not in ext else '*-'+ext)
        lines=f.read_text().splitlines()
        lines=[s for s in lines if not any(k in s for k in ['TF.CreationDate','TF.ProjectId','Created by KiCad','; DRILL file'])]
        assert lines[-1] in ('M02*','M30')
        if ext.endswith('drl'):
            tools={}
            for s in lines:
                if s.startswith('T'):
                    if 'C' in s:
                        tool,d=s.split('C')
                        tools[tool]=float(d)
                    else:diameter=tools[s]
                if s.startswith('X'):
                    if 'G85' in s:
                        a,b=s.split('G85')
                        x,y=a[1:].split('Y')
                        u,v=b[1:].split('Y')
                        assert ext=='NPTH.drl' and float(v)==float(y) and diameter==1.90 and abs(float(u)-float(x)-.42)<1e-6
                        x=(float(x)+float(u))/2
                        real[False][round(x-25,4),round(-float(y)-25,4),(2.32,diameter)]+=1
                        continue
                    x,y=s[1:].split('Y')
                    real[ext=='PTH.drl'][round(float(x)-25,4),round(-float(y)-25,4),diameter]+=1
        if ext=='gm1':
            path=edge(side)
            assert len(path)==dict(left=38,right=33,sensor=15)[side] and path[0]==path[-1]
            expected_lines=[]
            for a,b in zip(path,path[1:]):
                for (x,y),cmd in [(a,2),(b,1)]:
                    expected_lines.append(f'X{round((x+25)*1e6)}Y-{round((y+25)*1e6)}D{cmd:02}*')
            # Contour first, followed by rounded LED windows. Gerber XY in nm, +Y up.
            commands=[s for s in lines if s.startswith('X')]
            assert commands[:len(expected_lines)]==expected_lines,(side,'perimeter')
            cuts=commands[len(expected_lines):]
            lights=[p for p in parts.values() if p.ref.startswith('L')]
            assert len(cuts)==16*len(lights) and lines.count('G02*')>=4*len(lights)
            assert 'G03*' not in lines
            for i,p in enumerate(lights):
                a,b=(1750000,1950000) if p.value.endswith('-90') else (1950000,1750000)
                cx,cy=round((25+p.x)*1e6),round((-25-p.y)*1e6)
                r=400000
                pts=[(a,-b+r),(a-r,-b),(-a+r,-b),(-a,-b+r),
                     (-a,b-r),(-a+r,b),(a-r,b),(a,b-r)]
                arc=['I-400000J0','','I0J400000','','I400000J0','','I0J-400000','']
                window=[]
                for j,(x,y) in enumerate(pts):
                    u,v=pts[(j+1)%8]
                    window += [f'X{cx+x}Y{cy+y}D02*',f'X{cx+u}Y{cy+v}{arc[j]}D01*']
                assert cuts[i*16:(i+1)*16]==window,(side,p.ref,'profile')

        (preview/f.name).write_text('\n'.join(lines)+'\n')
    expected={True:Counter(),False:Counter()}
    for p in parts.values():
        for num,n,x,y,w,h,d,label in p.pins:
            if d:expected[bool(num)][round(p.x+x,4),round(p.y+y,4),d if w==h else (w,d)]+=1
    # Never skip a drill by diameter. Check every via against the PCB,
    # including the smaller sensor drills. Pad openings on both faces
    # must also stay clear of untented holes.
    board=(root/'hardware'/side/'dialume.kicad_pcb').read_text()
    vias=re.findall(r'\(via\(at (\S+) ([^)]+)\)\(size [^)]+\)\(drill ([^)]+)\)',board)
    assert len(vias)==board.count('(via(')>0
    keepout=100
    for sx,sy,sd in vias:
        vx,vy,d=float(sx)-25,float(sy)-25,float(sd)
        assert d==(.25 if side=='sensor' else .30)
        expected[True][round(vx,4),round(vy,4),d]+=1
        for p in parts.values():
            for _,_,a,b,w,h,hole,_ in p.pins:
                if hole:continue
                dx=max(0,abs(vx-p.x-a)-w/2)
                dy=max(0,abs(vy-p.y-b)-h/2)
                keepout=min(keepout,(dx**2+dy**2)**.5-d/2)
    assert keepout>=.15,(side,keepout)
    assert real==expected,(side,[(real[k]-expected[k],expected[k]-real[k]) for k in expected])
    print(side,'outline, drills and',len(vias),'vias OK, minimum via hole to SMD land',round(keepout,3))
    if side=='sensor':continue
    pins={net:label for ref in ('U1',) for num,net,*_,label in parts[ref].pins if net}
    assert pins['LINK']==keyboard['split']['serial']['pin']
    assert [pins[n] for n in ['RA','RB','RC','C0','C1','C2','LED_DATA','LED_EN']]==[
        'GP4','GP5','GP22','GP26','GP27','GP28','GP20','GP29']
    assert parts['U12'].value=='SN74LVC138APWR'
    for k in matrix:
        row,c=k['matrix']
        if (row>=4)!=(side=='right'):continue
        x,y=[round(o+(k[key]+.5-offset)*cfg['pitch'],4) for o,key,offset in zip(cfg['origin'],'xy',[8 if row>=4 else 0,0])]
        p,=[p for p in parts.values() if p.x==x+(1.25 if p.ref.startswith('EC') else 0) and p.y==y and p.ref.startswith(('EC','SW'))]
        nets=[a[1] for a in p.pins if a[1]]
        assert 'C'+str(c%3) in nets
        key,={n for n in nets if n.startswith('K')}
        if p.ref.startswith('SW'):
            assert nets == ['C'+str(c%3),key]
        assert [(a[1],a[-1]) for a in parts['D'+key[1:]].pins]==[('R'+str(2*(row%4)+c//3),'K'),(key,'A')]
    print(side,'outline, drills, matrix and serial OK')
# Independent electrical and optical interface checks.
sensor={p.ref:p for p in components('sensor')}
def netmap(p):return [pin[1] for pin in p.pins]
expected=['1V8','SCLK','SDIO','MOTION','CS','GND']
assert netmap(sensor['J2'])[:6]==expected
assert netmap(sensor['U1'])==['LASERP','SDIO','SCLK',None,'CS','1V8','RESET','MOTION','VCP','LASERP','GND','CP','CN','1V8','LASERN','LASERN']
# PMW3610 reference figure 6. Check the exported board, not just router input.
assert sensor['C7'].value=='3u3-0805' and netmap(sensor['C7'])==['1V8','GND']
assert sensor['C4'].value=='10u-0805' and sensor['C3'].value=='10n-0402'
assert sensor['C2'].value=='100n-0402'
assert netmap(sensor['C3'])==netmap(sensor['C4'])==['VCP','GND']
assert netmap(sensor['C2'])==['CN','CP']
assert netmap(sensor['C1'])==netmap(sensor['C6'])==['GND','1V8']
assert netmap(sensor['C5'])==['GND','LASERP']
assert netmap(sensor['C8'])==['1V8','GND']
assert netmap(sensor['R1'])==['RESET','1V8']
for ref,signal in [('R2','CS'),('R3','SCLK'),('R4','SDIO')]:
    assert netmap(sensor[ref])==['1V8',signal]
from math import dist
from power_tracks import TRACK
pcb=(root/'hardware/sensor/dialume.kicad_pcb').read_text()
assert '(gr_text "'+optics['pcb_revision']+'"' in pcb
for net,pin,targets in [('CP',12,[('C2',2)]),('CN',13,[('C2',1)]),('VCP',9,[('C3',1),('C4',1)])]:
    num,=re.findall(r'\(net (\d+) "'+net+r'"\)', pcb.split('(footprint')[0])
    def pad_xy(ref,k):
        p=sensor[ref]
        _,n,x,y,*_=p.pins[k-1]
        assert n==net
        return (round(25+p.x+x,4),round(25+p.y+y,4))
    expected_pairs={frozenset((pad_xy('U1',pin),pad_xy(*t))) for t in targets}
    assert not any(s.startswith('(via(') and f'(net {num})' in s for s in pcb.splitlines())
    for a,b,c,d,w,face,i in TRACK.findall(pcb):
        if i!=num:continue
        start,end=(float(a),float(b)),(float(c),float(d))
        assert face=='F' and float(w)>.508 and dist(start,end)<5
        expected_pairs.remove(frozenset((start,end)))
    assert not expected_pairs,net
print('Sensor charge-pump traces: direct F.Cu links, length <5 mm, width >20 mil OK')
assert 'U2' not in sensor and not any('3V3' in netmap(p) for p in sensor.values())
for ref,net in zip(('R2','R3','R4'),('CS','SCLK','SDIO')):
    assert netmap(sensor[ref])==['1V8',net]
assert cfg['sensor']['ffc']==expected
assert (sensor['U1'].x,sensor['U1'].y)==(8,6)
assert sensor['J2'].x-sensor['U1'].x==-3 and round(sensor['J2'].y-sensor['U1'].y,2)==15.1
assert edge('sensor')==[(0,0),(3.7,0),(3.7,17.1),(12.3,17.1),(12.3,0),(16,0),(16,24),(11.4,24),(11.4,26.8),(9.8,28.4),(.2,28.4),(-1.4,26.8),(-1.4,18.7),(0,17.3),(0,0)]
assert cfg['sensor']['board']==[17.4,28.4,1.6] and cfg['sensor']['pitch']==.5
for side in ('left','right'):
    main={p.ref:p for p in components(side)}
    assert netmap(main['J2'])[:6]==['1V8','SCK_L','SD_L',None,'CS_L','GND']
    assert [main[r].value for r in ('U4','U5','U6')]==['TLV75518PDBVR','TPS22918DBVR','SN74AXC4T245PWR']
    assert netmap(main['U4'])==['3V3','GND','3V3',None,'RAW1V8']
    assert netmap(main['U5'])==['RAW1V8','GND','ON_DELAY','CT','1V8','1V8']
    assert set(netmap(main['R11']))=={'RAW1V8','ON_DELAY'} and main['R11'].value=='47k-0603'
    assert set(netmap(main['C14']))=={'ON_DELAY','GND'}
    assert main['C14'].value==('220nF-0603' if side=='left' else '2u2-0603')
    assert main['C9'].value=='4n7-0603' and netmap(main['C9'])==['CT','GND']
    assert netmap(main['U6'])==['3V3','3V3','DIR','SCLK','CS','SDIO','UNUSE_A','GND',
                               'GND','UNUSE_B','SD_L','CS_L','SCK_L','OE_N','OE_N','1V8']
    assert netmap(main['R7'])==['OE_N','3V3'] and netmap(main['R8'])==['DIR','GND']
    for net,gpio in cfg['sensor_control_gp'][side].items():
        assert any(a[1]==net and a[-1]=='GP'+str(gpio) for a in main['U1'].pins)
        assert f'PMW3610_{side.upper()}_{net}_PIN GP{gpio}' in (fw/'pins.h').read_text()
    for net,gpio in cfg['pmw_gp'].items():
        assert any(a[1]==net and a[-1]=='GP'+str(gpio) for a in main['U1'].pins)
        assert f'PMW3610_{net}_PIN GP{gpio}' in (fw/'pins.h').read_text()
print('PMW3610 sensor, FFC order, main board and firmware pins OK')
if len(sys.argv)>1:
    binary=Path(sys.argv[1]).read_bytes()
    assert binary and len(binary)%512==0
    payload=b''
    for i in range(len(binary)//512):
        block=binary[i*512:i*512+512]
        assert struct.unpack_from('<8I',block)==(0x0A324655,0x9E5D5157,0x2000,0x10000000+i*256,256,i,len(binary)//512,0xe48bff56)
        assert struct.unpack_from('<I',block,508)[0]==0x0AB16F30
        payload+=block[32:288]
    assert not re.search(rb'/(?:Users|home|private|Volumes)/|[\w.-]+@[\w.-]+\.[a-z]+|20\d\d-\d\d-\d\d',payload)
    print('UF2 OK',len(payload),'payload bytes')

# Check the two mirrored 12-pin strips  against DEV-18288 v11.
board=layout['controller_board']
assert (board['part_number'],board['schematic_revision'])==('DEV-18288','v11')
assert board['qwiic']=='unused' and board['decoder']=='SN74LVC138APWR'
assert board['mount']['pins_per_header']==12 and board['mount']['headers_per_board']==2
assert board['mount']['height_mm']==3.5 and board['mount']['drill_mm']==.85
labels='GP0 GP1 GND GND GP2 GP3 GP4 GP5 GP6 GP7 GP8 GP9 RAW GND RST 3V3 GP29 GP28 GP27 GP26 GP22 GP20 GP23 GP21'.split()
for side in ['left','right']:
    parts={p.ref:p for p in components(side)}
    assert parts['U1'].pins[0][2]==7.62 and parts['U1'].pins[12][2]==-7.62
    assert [a[-1] for a in parts['U1'].pins]==(
        'GP0 GP1 GND GND GP2 GP3 GP4 GP5 GP6 GP7 GP8 GP9 '
        'RAW GND RST 3V3 GP29 GP28 GP27 GP26 GP22 GP20 GP23 GP21').split()
    assert parts['U1'].value=='DEV-18288'
    assert [int(p[0]) for p in parts['U1'].pins]==[*range(2,14), *range(15,27)]
    for i,(_,net,x,y,_,_,drill,label) in enumerate(parts['U1'].pins):
        assert label==labels[i] and drill==.85 and x==(7.62 if i<12 else -7.62)
        assert abs(y-((i%12)-5)*2.54)<1e-6
        if label in ('GND','RAW','3V3','RST'):
            assert net==(None if label=='RST' else label)
    assert 'J4' not in parts
    def nets(ref):return tuple(a[1] for a in parts[ref].pins if a[0])
    assert nets('J1')==('DATA','RX5','TX5','GND') if side=='left' else nets('J1')==('DATA','TX5','RX5','GND')
    assert nets('C3')==('GND','VIN') and nets('C4')==('TX5','GND')
    assert nets('C5')==('GND','RX5') and nets('C6')==('VIN','GND')
    assert parts['U2'].value=='TPS2553DBVR-1'
    assert nets('U2')==('VIN','GND','VIN',None,'ILIM','TX5')
    assert parts['U3'].value=='LM66100DCKR'
    assert nets('U3')==('RX5','GND','VIN',None,'GND','VIN')
    assert nets('JP1')==('RAW','VIN') and nets('JP2')==('LINK','TEST')
    assert nets('R4')==('ILIM','GND') and parts['R4'].value=='82k-0805'
    assert nets('Q1')==('3V3','TEST','BUS') and nets('R1')==('BUS','DATA')
    assert nets('R5')==('3V3','TEST') and nets('R6')==('GND','3V3')
    assert ('D92' in parts)==(side=='right')
    if side=='right':assert nets('D92')==('R6','C2')
    assert 2 not in cfg['columns'][side][3]
    header={pin[1]:pin[-1] for pin in parts['U1'].pins}
    assert header['RB']=='GP5' and header['C2']=='GP28'
    if side=='left':
        for i,channels in enumerate(cfg['encoder_gp'],1):
            assert nets('EC'+str(i))[:3]==(f'E{i}A','GND',f'E{i}B')
            for letter,pin in zip('AB',channels):
                assert header[f'E{i}{letter}']==f'GP{pin}'
    else:
        assert nets('J3')==('X5','GND','X3','GND','XRX','XTX')
        assert [header[n] for n in ['XREQ','XARM','DTX','DRX']]==['GP2','GP3','GP8','GP9']
    assert 'ID_BANK = 6, ID_COL = 2' in (fw/'row_decoder.c').read_text()
    print(side,'U1, power paths, signal and handedness OK')
