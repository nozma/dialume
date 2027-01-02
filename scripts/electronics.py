"""Generate KiCad boards, schematics and component lists for Dialume Rev.1."""
import math, csv, json, subprocess, uuid
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass, field

root=Path(__file__).resolve().parents[1]
layout=json.loads((root/'layout/dialume.json').read_text())
cfg=json.loads((root/'hardware/design.json').read_text())
def uid(side,key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'dialume/v1/'+side+'/'+key))
@dataclass
class Part:
    ref:str
    value:str
    x:float
    y:float
    pins:list=field(default_factory=list)
    def pad(self,num,net,x,y,w=1.7,h=None,drill=.9,name=None):
        self.pins.append((str(num),net,x,y,w,h or w,drill,name or str(num)))
    def hole(self,x,y,d):self.pad('',None,x,y,d,d,d)

def point(pt):return [round(o+v*cfg['pitch'],4) for o,v in zip(cfg['origin'],pt)]
def edge(side):
    if side=='sensor':
        return [(0,0),(3.7,0),(3.7,17.1),(12.3,17.1),(12.3,0),(16,0),(16,24),(11.4,24),(11.4,26.8),(9.8,28.4),(0.2,28.4),(-1.4,26.8),(-1.4,18.7),(0,17.3),(0,0)]
    w,h=cfg['pcb']
    bx,by=point(layout[side]['trackball'])
    r=cfg['relief'][side]
    arc=[(round(bx+r*math.cos(i*math.pi/32),4),round(by-r*math.sin(i*math.pi/32),4)) for i in range(33)]
    if side=='right':
        return [(0,0),(w,0),(w,h),(92,h),(92,56),(89.5,56),(88.9,55.4),(80,55.4),(79.4,56),(62,56),*arc[16:],(arc[-1][0],h),(0,h),(0,30.15),(-3.15,27),(-3.15,0),(0,0)]
    nx,ny=cfg["left_notch"]
    return [(0,0),(w,0),(w,h),(arc[0][0],h),*arc[:17],(bx,56),(30.6,56),(30,55.4),(nx,55.4),(nx,ny),(19,ny),(19,65.6),(19.7,65.6),(19.7,71.6),(19,71.6),(19,h),(0,h),(0,70),(-1.45,68.55),(-1.45,56.5),(0,55.05),(0,0)]

def sensor_parts():
    parts=[]
    def add(*args):
        p=Part(*args);parts.append(p);return p
    # PMW3610 datasheet Fig.5. Optical axis (8,6); 0.89 mm stagger.
    p=add('U1','PMW3610DM-SUDU',8,6)
    nets=['LASERP','SDIO','SCLK',None,'CS','1V8','RESET','MOTION','VCP','LASERP','GND','CP','CN','1V8','LASERN','LASERN']
    for i,n in enumerate(nets):
        y=(i if i<8 else 15-i)*1.78-3.18+(.89 if i>=8 else 0)
        p.pad(i+1,n,-5.35 if i<8 else 5.35,round(y,3),1.1,drill=.7,name=n or 'NC')
    s=cfg['sensor']
    p=add('J2',s['connector'],5,21.1)
    for i,n in enumerate(s['ffc']):
        p.pad(i+1,n,(i-2.5)*s['pitch'],-1.85,.3,1.3,0,n)
    for i,x in enumerate([-3.15,3.15]):p.pad('MP'+str(i+1),None,x,1.4,1.8,2.2,0)
    for ref,value,x,y,a,b in [
        ('R1', '51k', 1.1, 14.4, 'RESET', '1V8'),
        ('C1', '100n', 0.7, 9.5, '1V8', 'GND'),
        ('C2', '100n', 14.85, 9.94, 'CN', 'CP'),
        ('C3', '10n', 14.85, 16.67, 'VCP', 'GND'),
        ('C4', '10u', 13.35, 19.95, 'VCP', 'GND'),
        ('C5', '10n', 0.9, 2.5, 'LASERP', 'GND'),
        ('C6', '100n', 15.05, 6.77, '1V8', 'GND'),
        ('C7', '3u3', 10.85, 19.95, '1V8', 'GND'),
        ('C8', '1u', 15.2, 19.9, '1V8', 'GND'),
        ('R2', '47k', 10.7, 22.9, '1V8', 'CS'),
        ('R3', '47k', 12.4, 22.9, '1V8', 'SCLK'),
        ('R4', '47k', 14.1, 22.9, '1V8', 'SDIO'),
    ]:
        large=ref in ('C4','C7')
        p=add(ref,value+('-0805' if large else '-0402'),x,y)
        for i,n in enumerate([a,b]):
            if large:p.pad(i+1,n,0,(2*i-1)*.95,1.4,1.1,0)
            else:
                sign=-1 if ref in ('C1', 'C5', 'C6') else 1
                p.pad(2-i if sign<0 else i+1,n,0,sign*(2*i-1)*.5,.55,.55,0)
        p.pins.sort(key=lambda pin: pin[0])
    return parts

def is_sensor_supply(ref):
    return ref.startswith(('U','C','R')) and ref[1:].isdigit() and int(ref[1:])<(7 if ref[0]=='U' else 20) and int(ref[1:])>=(4 if ref[0]=='U' else 7)

def on_back(side, part):
    """Side of the component body, including hand-fitted through-hole parts."""
    if side == 'sensor':
        return False
    return part.value.startswith('MX-HS-') or part.ref in ('U1','JB1','J2','JP1','JP2','FB1') or part.ref.startswith(('U','C','R','D','Q','L'))


# Solder envelope of a closed link including fillet allowance, from the mask.
JUMPER_SIZE = (2.45, 1.8, .8)

def supply_body(ref):
    # Component envelopes (mm), excluding the PCB land extension.
    return {'U4':(3.1,3.1,1.5),'U5':(3.1,3.1,1.5),'U6':(6.65,5.1,1.2),
            'C8':(2.2,1.45,1.45)}.get(ref,(1.8,1,1))

def sensor_power(side):
    # B.Cu, viewed from above. Local Y is mirrored; rotate the right translator
    # 180 degrees to put its sensor bank towards the outside of the keyboard.
    parts=[]
    def add(*args):
        p=Part(*args);parts.append(p);return p
    x=19.2 if side=='left' else 83.4
    s=cfg['translator'][side]['sign']
    y0=cfg['translator'][side]['y']
    def passive(ref,value,dx,y,net,other='GND',large=False):
        p=add(ref,value+('-0805' if large else '-0603'),x+dx,y)
        # Keep each supply or unused pin on the adjacent land.
        if ref in ('C12','C13','R9','R10') and dx>0:net,other=other,net
        if (side,ref) in (('left','C14'),('right','R11')):
            net,other=other,net
        for i,n in enumerate((net,other)):
            p.pad(i+1,n,(i*2-1)*(.95 if large else .8),0,1.1 if large else .85,1.4 if large else .95,0)
    # 1.8 V regulator upstream of a slew-controlled load switch.
    for ref,val,y,nets,labels in [
        ('U4','TLV75518PDBVR',11,['3V3','GND','3V3',None,'RAW1V8'],['IN','GND','EN','NC','OUT']),
        ('U5','TPS22918DBVR',20,['RAW1V8','GND','ON_DELAY','CT','1V8','1V8'],['IN','GND','ON','CT','QOD','OUT'])]:
        u=add(ref,val,x,y)
        for i,(n,label) in enumerate(zip(nets,labels)):
            u.pad(i+1,n,(-1 if i<3 else 1)*1.3,.95*([1,0,-1,-1,0,1] if len(nets)==6 else [1,0,-1,-1,1])[i],1.15,.6,0,name=label)
    passive('C7','4u7',-1.8,7.7,'3V3')
    passive('C8','22uF',1.7,14.7,'RAW1V8',large=True)
    passive('C9','4n7',1.8,17.4,'CT')
    passive('C10','100nF',-1.8,17.4,'RAW1V8')
    # Stagger the two load-switch enables. Keep C10 at VIN.
    delay_x=-8.2 if side=='left' else -5.4
    passive('R11','47k',delay_x,19.2 if side=='left' else 18.8,'RAW1V8','ON_DELAY')
    passive('C14','220nF' if side=='left' else '2u2',delay_x,20.7,'ON_DELAY')
    passive('C11','1uF',1.7,22.9,'1V8')
    # 1DIR is fixed A -> B. 2DIR controls SDIO only. Separate weak
    # terminations keep the two ends of unused channel 2 from floating.
    u=add('U6','SN74AXC4T245PWR',x,y0)
    nets=['3V3','3V3','DIR','SCLK','CS','SDIO','UNUSE_A','GND',
          'GND','UNUSE_B','SD_L','CS_L','SCK_L','OE_N','OE_N','1V8']
    labels='VCCA 1DIR 2DIR 1A1 1A2 2A1 2A2 GND GND 2B2 2B1 1B2 1B1 2OE_N 1OE_N VCCB'.split()
    for i,(net,label) in enumerate(zip(nets,labels)):
        u.pad(i+1,net,s*(-2.9 if i<8 else 2.9),s*(3.5-min(i,15-i))*.65,1.5,.4,0,name=label)
    passive('C12','100nF',-2*s,y0+4.1*s,'3V3')
    passive('C13','100nF',2*s,y0+4.1*s,'1V8')
    passive('R7','4k7',1.7,24.9,'OE_N','3V3')
    passive('R8','10k',-1.7,24.9,'DIR')
    passive('R9','47k',-1.7*s,y0-4.1*s,'UNUSE_A')
    passive('R10','47k',1.7*s,y0-4.1*s,'UNUSE_B')
    return parts


def rotate_xy(x,y,rot):
    return [(x,y),(y,-x),(-x,-y),(-y,x)][int(rot/90)%4]
def components(side):
    if side=='sensor':return sensor_parts()
    left=side=='left'
    board=layout[side]
    parts=[]
    def add(*args):
        p=Part(*args);parts.append(p);return p
    def jumper(ref,value,a,b):
        # Bottom copper only. Two 0.95 x 1.50 mm lands, 0.25 mm open gap.
        p=add(ref,value,*cfg['socket_moves'][side][ref])
        for i,n in enumerate((a,b)):
            p.pad(i+1,n,(i-.5)*1.2,0,.95,1.5,0)
    gp={cfg['serial_gp']:'LINK'}
    for key,prefix in [('col_gp','C')]:
        gp.update({pin:prefix+str(i) for i,pin in enumerate(cfg[key])})
    for name,pin in cfg['pmw_gp'].items(): gp[pin]=name
    if left:
        for i,pair in enumerate(cfg['encoder_gp']):
            gp.update(dict(zip(pair,[f'E{i+1}A',f'E{i+1}B'])))
    else:
        panel=cfg['display']
        gp.update({panel['enable_request']:'XREQ',panel['enable_arm']:'XARM',
                   panel['uart1']['tx']:'DTX',panel['uart1']['rx']:'DRX'})
    for name,pin in cfg['sensor_control_gp'][side].items():
        assert pin not in gp
        gp[pin]=name
    gp.update(dict(zip(cfg['decoder_gp'],('RA','RB','RC'))))
    gp.update({20:'LED_DATA',29:'LED_EN'})
    m=add('U1','DEV-18288',cfg['mcu_center_x'][side],16.58+cfg["mcu_y_shift"][side])
    for k,col in enumerate([[0,1,'GND','GND',2,3,4,5,6,7,8,9],['RAW','GND','RST','3V3',29,28,27,26,22,20,23,21]]):
        for i,pin in enumerate(col, start=1):
            n=gp.get(pin) if isinstance(pin,int) else (None if pin=='RST' else pin)
            m.pad(13*k+i+1,n,(1-2*k)*7.62,(i-6)*2.54,1.65,drill=.85,name=f'GP{pin}' if isinstance(pin,int) else pin)
    # Existing U1 pad identifiers 2..13 / 15..26. No pads for the two front positions.
    assert len(gp)==18
    x=cfg['trrs_x'][side]
    p=add('J1','PJ320D',x,6.4)
    # Jack opens towards the rear edge (rotate local -X into board -Y).
    for i,n,a,b in [('T','DATA',3.825,-3.25),('R1','RX5' if left else 'TX5',-.175,-3.25),('R2','TX5' if left else 'RX5',-3.175,-3.25),('S','GND',4.925,3.25)]:
        p.pad(i,n,-b,a,2.5,1.2,0)
    for a in [-4.775,2.225]:p.hole(0,a,1.5)
    jumper('JP2','OPEN-signal','LINK','TEST')
    jumper('JP1','OPEN-power','RAW','VIN')
    px=100 if left else 10
    ty=21 if left else 44.5
    ry=30.6 if left else 40.7
    # Separate directions. TX5 feeds only the opposite RX5.
    for ref,value,y,dx,dy,w,h,pins in [
        ('U2','TPS2553DBVR-1',ty,1.3,.95,1.1,.6,
         [('IN','VIN'),('GND','GND'),('EN','VIN'),('FAULT',None),('ILIM','ILIM'),('OUT','TX5')]),
        ('U3','LM66100DCKR',ry,1.1,.65,.9,.4,
         [('VIN','RX5'),('GND','GND'),('CE_L','VIN'),('NC',None),('ST','GND'),('OUT','VIN')])]:
        u=add(ref,value,px,y)
        for i,(label,n) in enumerate(pins):
            u.pad(i+1,n,dx*(-1 if i<3 else 1),dy*[-1,0,1,1,0,-1][i],w,h,0,name=label)
    def chip(ref,value,cx,cy,a,b):
        c=add(ref,value,cx,cy)
        c.pad(1,a,-.95,0,1.1,1.4,0)
        c.pad(2,b,.95,0,1.1,1.4,0)
    chip('C3','1uF-0805',px-4.4,ty-.5,'GND','VIN')
    chip('C4','1uF-0805',px+4.4,ty-.5,'TX5','GND')
    chip('C5','1uF-0805',px-4.4,ry,'GND','RX5')
    chip('C6','1uF-0805',px+4.4,ry,'VIN','GND')
    chip('R4','82k-0805',px+4,ty+2.8,'ILIM','GND')
    # Local source and gate. An unpowered board faces the bus at the drain.
    qx,qy=(100,41) if left else (22,23)
    q=add('Q1','BSS138P',qx,qy)
    for i,n,dx,dy,label in [(1,'3V3',-.95,1.05,'G'),(2,'TEST',.95,1.05,'S'),(3,'BUS',0,-1.05,'D')]:
        q.pad(i,n,dx,dy,.7,1.1,0,name=label)
    chip('R5','4k7-0805',qx,qy+4,'3V3','TEST')
    chip('R6','10k-0805',qx-4.5 if left else 26.2,qy,'GND','3V3')
    if not left:
        ident=add('D92','1N4148W',10,57)
        ident.pad(1,'R3',-1.55,0,1.50,1.2,0,name='K')
        ident.pad(2,'C2',1.55,0,1.50,1.2,0,name='A')
    p=add('D91','PESD3V3L1BA',x+.8,14.2)
    p.pad(1,'DATA',-1.05,0,.95,.60,0)
    p.pad(2,'GND',1.05,0,.95,.60,0)
    chip('R1','220R-0805',x+.5,17,'BUS','DATA')
    chip('C1','100nF-0805',60 if left else 65.8,18.5,'3V3','GND')
    chip('C2','1uF-0805',65 if left else 70,18.5,'RAW','GND')
    for i,n in enumerate(['GND','RAW','3V3','DATA','TX5','RX5']):
        tx=([19,24,36,110,106.5,100] if left else [82,87,91,5,15,10])[i]
        ty=(3 if i!=5 else 50) if left else (3 if i<3 else 10)
        add('TP'+str(i+1),n,tx,ty).pad(1,n,0,0,2,drill=1)
    bx,by=point(board['trackball'])
    # Back-side FH12, cable exits toward rear. Pin order viewed through PCB.
    s=cfg['sensor']
    parts.extend(sensor_power(side))
    p=add('J2',s['connector'],s['j2_x'][side],s['j2_y'][side])
    for i,n in enumerate(s['ffc']):
        p.pad(i+1,{'MOTION':None,'SCLK':'SCK_L','SDIO':'SD_L','CS':'CS_L'}.get(n,n),(i-2.5)*s['pitch'],1.85,.3,1.3,0,n)
    for i,x in enumerate([-3.15,3.15]):p.pad('MP'+str(i+1),None,x,-1.4,1.8,2.2,0)
    if not left:
        # Six machine contacts including the second ground at TP14.
        pads=panel['contact']
        p=add('J3','XIAO6',pads['x_mm'],pads['y_mm'][0])
        for i,n in enumerate(('X5','GND','X3','GND','XRX','XTX')):
            p.pad(i+1,n,0,round(pads['y_mm'][i]-p.y,3),pads['diameter_mm'],drill=pads['drill_mm'],name=n)
        # Supply off at startup. Leave R20 open until bench validation.
        chip('R20','DNP-0R-0805',14,3,'VLED','XF')
        chip('R21','47k-0805',6.1,17,'XON','GND')
        chip('R22','210k-0805',13.6,17,'XIL','GND')
        for ref,value,x,y,dx,dy,w,h,nets in [
          ('U7','TPS2553DBVR-1',10,13.8,1.3,.95,1.1,.6,['XF','GND','XON',None,'XIL','XD']),
          ('U8','LM66100DCKR',10,20.5,1.1,.65,.9,.4,['XD','GND','X5',None,'GND','X5']),
          ('U9',panel['uart_isolation'],10,26,1.3,.95,1.1,.6,['3V3','GND','DTX','XRX','X3','X3']),
          ('U10',panel['uart_isolation'],11.8,33,1.3,.95,1.1,.6,['X3','GND','XTX','DRX','3V3','3V3']),
          ('U11',panel['enable_gate'],10,4.6,1.3,.95,1.1,.6,['XREQ','XARM','GND','XON','3V3'])]:
            t=add(ref,value,x,y)
            for i,n in enumerate(nets):
                t.pad(i+1,n,dx*(-1 if i<3 else 1),dy*([-1,0,1,1,0,-1] if len(nets)==6 else [-1,0,1,1,-1])[i],w,h,0,name=({'U7':'IN GND EN FAULT ILIM OUT','U8':'VIN GND CE_L NC ST OUT'}.get(ref,'A B GND Y VCC' if ref=='U11' else 'VCCA GND A BY OE VCCB').split()[i]))
        for i,(x,y,n) in enumerate([(4.9,12.9,'XF'),(15.8,13.4,'XD'),(5.6,20.5,'XD'),(14.4,20.5,'X5'),(15.6,25.3,'X3'),(15.5,32.05,'3V3'),(5.55,25,'3V3'),(11.4,29.75,'X3'),(14.4,6,'3V3')]):
            chip('C'+str(20+i),'1uF-0805' if i<4 else '100nF-0805',x,y,n,'GND')
        chip('R23','4k7-0805',5.3,27.5,'DTX','3V3')
        chip('R24','10k-0805',11.1,36.7,'XTX','X3')
        # Local idle levels on isolated outputs, separate from the opposite rail.
        chip('R25','4k7-0805',15.8,35,'DRX','3V3')
        chip('R26','10k-0805',14.4,27.6,'XRX','X3')
        chip('R27','4k7-0805',6.3,5.85,'XARM','GND')
        chip('R28','4k7-0805',5.2,7.6,'XREQ','GND')
        chip('R29','4k7-0805',15,37.5,'X3','GND')
    def diode(i,x,y,r,c):
        n='K'+str(i)
        p=add('D'+str(i),'1N4148W',x+({12:3.5,13:cfg["left_d13_x"]-x}.get(i,0) if left else 0),y+(4.0 if left and i==12 else 6.6))
        if i in (13,14): p.y=52.3
        p.pad(1,'R'+str(r),-1.55,0,1.50,1.2,0,name='K')
        p.pad(2,n,1.55,0,1.50,1.2,0,name='A')
        return n,'C'+str(c)
    i=0
    for r,row in enumerate(board['key_rows']):
        for c,pt in zip(cfg['columns'][side][r],row):
            i+=1;x,y=point(pt)
            a,b=diode(i,x,y,r,c)
            ref='SW'+str(i)
            # HanElectricity CPG151101S11-16, rear contacts, south RGB.
            # KS-33B Grey Heron needs the larger centre opening.
            p=add(ref,'MX-HS-0',x,y)
            p.hole(0,0,5.)
            for dx in (-5.08,5.08):p.hole(dx,0,1.70)
            for dx,dy in ((-3.81,-2.54),(2.54,-5.08)):p.hole(dx,dy,3.)
            p.pad(1,b,6.09,-5.08,2.55,2.50,0)
            p.pad(2,a,-7.36,-2.54,2.55,2.50,0)
    for k,pt in enumerate(board.get('encoders',[]),1):
        i+=1;x,y=point(pt);r,c=cfg['push'][k-1]
        a,b=diode(i,x-14,y-6.6,r,c)
        p=add('EC'+str(k),'PEC12R-4222F-S0024',x,y)
        for j,ch in enumerate('ACB'):
            p.pad(ch,'GND' if ch=='C' else 'E'+str(k)+ch,2.5*(j-1),7.5,1.9,drill=1.1)
        p.pad('S1',a,-2.5,-7,1.9,drill=1.1);p.pad('S2',b,2.5,-7,1.9,drill=1.1)
        for j,dx in enumerate([-5.6,5.6]):p.pad("MP"+str(j+1),"GND",dx,0,4.1,drill=3.1)
        p.x+=board["encoder_spec"]["centre_offset_mm"][0]
        p.pins=[(i,n,-v,u,w,h,d,l) for i,n,u,v,w,h,d,l in p.pins]
    if side=='right':
        mount=cfg['right_spacers']
        for i,(x,y) in enumerate(mount['xy_mm'].values(),1):
            add('H'+str(i),'M2-NPTH',x,y).hole(0,0,mount['bore_mm'])
    for p in parts:
        if p.ref in ('Q1','U2','U3','U7','U8','U9','U10','U11'):
            p.pins=[(num,n,x,-y,w,h,d,label) for num,n,x,y,w,h,d,label in p.pins]
    import rgb_board
    rgb_board.install(side,parts,add,cfg)
    bridge=add('JB1','STRAIGHT',cfg['bridge_x'][side],14.0)
    for i,n in enumerate(['TX5' if left else 'RX5','DATA','GND','RX5' if left else 'TX5']):
        bridge.pad(i+1,n,0,2.54*i,1.65,drill=.85)
    for p in parts:
        if p.ref in cfg['socket_moves'][side]:p.x,p.y=cfg['socket_moves'][side][p.ref]
    return parts

def generate(side,parts,folder):
    nets=defaultdict(list)
    for p in parts:
        for a in p.pins:
            if a[1]:nets[a[1]].append((p,a))
    assert all(len(v)>1 for v in nets.values()),[k for k,v in nets.items() if len(v)<2]
    # Congestion-aware order for this compact board.
    order=cfg.get('routing',{}).get(side,[])
    if side!='sensor' and 'RA' not in order:order=['RA','RB']+order
    if side=='sensor':order=cfg['sensor'].get('order',list(nets))
    assert set(order)==set(nets)
    ids={key:i+1 for i,key in enumerate(order)}
    j3_escape=[]
    route=[str(len(ids))]
    if side!='sensor':
        bx,by=point(layout[side]['trackball'])
        r=cfg['relief'][side]
        route.append(f'-1 {bx} {by} {r} 0 4')
    if side=='left':
        route.extend(['-1 34.5625 70 31.725 28.6 2', '-1 22.7 58.6 8 14.5 2','-1 23.05 68.6 7.4 6 2','-1 22.7 78 8 13 2'])
    if side=='right':
        # Keep tracks off the stepped sensor cut and out of the open
        # JP1 gap. The virtual routing taps straddle its exposed lands.
        jp=next(p for p in parts if p.ref=='JP1')
        route.extend(['-1 77 70 30.6 28.6 2','-1 84.45 56 10.3 1.6 2',
                      f'-1 {jp.x:g} {jp.y:g} .8 1.6 1'])
    pcb=['(kicad_pcb (version 20240108) (generator "dialume")','(general (thickness 1.6)) (paper "A4")',
         '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user "B.Paste") (35 "F.Paste" user "F.Paste") (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (49 "F.Fab" user))',
         '(setup (pad_to_mask_clearance 0))','(net 0 "")']
    for n,i in ids.items():pcb.append(f'(net {i} "{n}")')
    for p in parts:
        for num,n,*_,label in p.pins:
            if num and not n:
                key=f'unconnected-({p.ref}-'+(label+'-' if label!=num else '')+'Pad'+num+')'
                ids[key]=len(ids)+1
                pcb.append(f'(net {len(ids)} "{key}")')
    def txt(label,x,y):
        size=1.0
        pcb.append(f'(gr_text "{label}" (at {x+25} {y+25}) (layer "F.SilkS") (effects(font(size {size} {size})(thickness 0.15))))')
    outline=edge(side)
    for (x,y),(a,b) in zip(outline,outline[1:]):
        pcb.append(f'(gr_line(start {25+x} {25+y})(end {25+a} {25+b})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))')
    if side!='sensor':
        txt('MX 38',5 if side=='left' else 100.5,57.35 if side=='left' else 66.5)
        txt('ONE USB ONLY',10 if side=='left' else 112,1.75)
        txt('TRRS OFF',9 if side=='left' else 98,65 if side=='left' else 69.5)
        txt('1 J2 1V8',cfg['sensor']['j2_x'][side] if side!='left' else 8,63 if side=='left' else 78)
        if side=='right':txt('1',-1.25,2.9)
    lib=folder/'Dialume.pretty'
    lib.mkdir(exist_ok=True)
    (folder/'fp-lib-table').write_text('(fp_lib_table (version 7)(lib (name "Dialume")(type "KiCad")(uri "${KIPRJMOD}/Dialume.pretty")(options "")(descr "Dialume Rev.1")))'+chr(10))
    if side=='sensor' or not (folder/'dialume.kicad_pro').exists():
        (folder/'dialume.kicad_pro').write_text(json.dumps({'board':{'design_settings':{'rules':{'min_clearance':0.18,'min_copper_edge_clearance':0.30,'min_track_width':0.2}}},'net_settings':{'classes':[{'name':'Default','clearance':0.18,'track_width':0.2,'via_diameter':0.7,'via_drill':0.35}],'meta':{'version':3}}},indent=2)+chr(10))
    if side!='sensor':
        from ea_fanout import fanout as fixed_converter
        fixed_converter(parts,ids,pcb,route)
    jumper_taps=[]
    for p in parts:
        pads=[];fanout=[]
        if p.ref.startswith('L'):
            from rgb_board import window
            window(p,pcb,route)
        back=on_back(side,p)
        layer='B' if back else 'F'
        pcb.append(f'(footprint "Dialume:{p.value}" (layer "{layer}.Cu")(uuid "{uid(side,p.ref)}")(at {25+p.x} {25+p.y})')
        pcb.append(f'(property "Reference" "{p.ref}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))')
        pcb.append(f'(property "Value" "{p.value}" (at 0 0)(layer "F.Fab") hide (effects(font(size 1 1)(thickness 0.15))))')
        if p.ref=='R20':pcb.append('(attr smd dnp exclude_from_pos_files)')
        if p.ref in ('JP1','JP2'):pcb.append('(attr smd exclude_from_pos_files exclude_from_bom)')
        if p.ref.startswith('H'):pcb.append('(attr board_only exclude_from_pos_files exclude_from_bom)')
        pcb.append(f'(path "/{uid(side,"sch"+p.ref)}")')
        for num,n,x,y,w,h,d,label in p.pins:
            if side!='sensor' and (p.ref in ('U15','FB1') or n=='BOOST_FB' or (p.ref=='C37' and num=='2')):
                route.append(f'{ids[n]} {x+p.x} {y+p.y} {w} {h} 6')
            elif side=='sensor' and n in ('CP','CN','VCP'):
                # The pump network uses direct, wide F.Cu links, not grid routing.
                route.append(f'-1 {p.x+x} {p.y+y} {w} {h} {2 if d else 0}')
                if p.ref!='U1':
                    src,=[pin for pin in parts[0].pins if pin[1]==n]
                    a,b=round(parts[0].x+src[2],4),round(parts[0].y+src[3],4)
                    c,e=round(p.x+x,4),round(p.y+y,4)
                    route.append(f'-1 {(a+c)/2} {(b+e)/2} {abs(a-c)+.55} {abs(b-e)+.55} 0')
                    fanout.append(f'(segment(start {25+a:.4f} {25+b:.4f})(end {25+c:.4f} {25+e:.4f})(width 0.55)(layer "F.Cu")(net {ids[n]}))')
            elif p.ref=='J3' and num=='4':
                # This row is outside the ground pours. Return TP14 to TP8 on B.Cu.
                pts=[(p.x,p.y+y),(-2.40,11.65),(-2.40,8.87),(p.x,7.72)]
                for (a,b),(c,e) in zip(pts,pts[1:]):
                    fanout.append(f'(segment(start {25+a:.4f} {25+b:.4f})(end {25+c:.4f} {25+e:.4f})(width 0.25)(layer "B.Cu")(net {ids[n]}))')
            elif p.ref=='J3':
                # Preserve the validated M2 router fanout. The former wire
                # holes become vias, fed by parallel front-side tracks.
                k=int(num)-1-(int(num)>4)
                yy=round(15.92+2.54*k,2)
                route.append(f'{ids[n]} 2.2 {yy} 1.7 1.7 2')
                ey=round(yy*5)/5
                lane=(1.6,1.1,.6,.1,-1.25)[k]
                ay=round(p.y+y,2)
                pts=[(p.x,ay),(lane,ay+lane-p.x),(lane,ey-1),(lane+1,ey),(2.2,ey)]
                if k==0:pts[2:]=[(lane,ey-.6),(2.2,ey)]
                for (a,b),(c,e) in zip(pts,pts[1:]):
                    if abs(a-c)+abs(b-e)<1e-6:continue
                    fanout.append(f'(segment(start {25+a:.4f} {25+b:.4f})(end {25+c:.4f} {25+e:.4f})(width {0.20 if k==0 else 0.25})(layer "F.Cu")(net {ids[n]}))')
                j3_escape.append((ids[n],ey))
            elif back and p.ref=='J2' and w==.3:
                # Escape to 0.8 mm pitch before joining the coarse router grid.
                if side=='left':
                    ex=p.x-1.5+.6*(int(num)-1)
                    ey=p.y-.75
                    if n:
                        route.append(f'{ids[n]} {ex} {ey} 0.2 0.2 1')
                        fanout.append(f'(segment(start {25+p.x+x} {25+p.y+1.25})(end {25+ex} {25+ey})(width 0.2)(layer "B.Cu")(net {ids[n]}))')
                    if num=='1':route.append(f'-1 {p.x} {p.y+1.45} 3.7 3.0 1')
                else:
                    spread=cfg['ffc_fanout'][side]
                    ex=p.x+spread[int(num)-1]
                    ey=p.y+4.4
                    if n:
                        route.append(f'{ids[n]} {ex} {ey} 0.2 0.2 1')
                        fanout.append(f'(segment(start {25+p.x+x} {25+p.y+2.45})(end {25+ex} {25+ey})(width 0.2)(layer "B.Cu")(net {ids[n]}))')
                    if num=='1':route.append(f'-1 {p.x+(-.3 if side=="left" else 0)} {p.y+2.4} 4 2.8 1')
            elif p.ref in ('JP1','JP2'):
                # Reserve both layers around the escape so that the main power
                # trunks stay put. Only add a via when a trace arrives on F.Cu.
                sign=-1 if num=='1' else 1
                tap=p.x+sign*1.27
                route.append(f'{ids[n]} {tap} {p.y} 1.85 1.85 2')
                jumper_taps.append((ids[n],round(tap*5),round(p.y*5),sign,p.x+x,p.y))
            else:
                route.append(f'{ids.get(n,-1)} {x+p.x} {y+p.y} {w} {h} {2 if d else int(back)}')
            kind='smd rect' if not d else 'thru_hole circle' if num else 'np_thru_hole circle'
            drill=f'(drill {d})' if d else ''
            if not num and d and w!=h:
                assert h==d and w>h
                kind='np_thru_hole oval'
                drill=f'(drill oval {w} {h})'
            layers='"*.Cu" "*.Mask"' if d else '"F.Cu" "F.Paste" "F.Mask"'
            if p.ref in ('J1','R20','JP1','JP2'):
                layers=layers.replace(' "F.Paste"','')
            if back:layers=layers.replace('F.', 'B.')
            net=f'(net {ids[n]} "{n}")' if n else ''
            if num and not n:
                key=next(k for k in ids if k.startswith('unconnected-('+p.ref+'-') and k.endswith('Pad'+num+')'))
                net=f'(net {ids[key]} "{key}")'
            pcb.append(f'(pad "{num}" {kind}(at {x} {y})(size {w} {h}){drill}(layers {layers}){net})')
            land=pcb[-1].replace(net,'') if net else pcb[-1]
            if back:land=land.replace('B.','F.').replace(f'(at {x} {y})',f'(at {x} {-y})')
            pads.append(land)
        if p.ref=='R20':pads.insert(0,'(attr smd dnp exclude_from_pos_files)')
        if p.ref in ('JP1','JP2'):pads.insert(0,'(attr smd exclude_from_pos_files exclude_from_bom)')
        (lib/(p.value+'.kicad_mod')).write_text(f'(footprint "{p.value}" (version 20240108)(generator "dialume")(layer "F.Cu")'+chr(10)+chr(10).join(pads)+')'+chr(10))
        pcb.append(')')
        pcb.extend(fanout)
        if p.ref.startswith('H'):
            # Cut back both planes and exclude all tracks and vias under the metal.
            import math
            r=cfg['right_spacers']['keepout_radius_mm']
            route.append(f'-1 {p.x} {p.y} {r} 0 5')
            poly=''.join(f'(xy {25+p.x+r*math.cos(a)/math.cos(math.pi/48):.5f} {25+p.y+r*math.sin(a)/math.cos(math.pi/48):.5f})'
                         for a in [i*math.pi/24 for i in range(48)])
            pcb.append(f'(zone (net 0)(net_name "")(layers "F.Cu" "B.Cu")(hatch edge 0.5)(connect_pads(clearance 0))(min_thickness 0.2)(keepout(tracks not_allowed)(vias not_allowed)(pads allowed)(copperpour not_allowed)(footprints allowed))(polygon(pts{poly})))')
            continue
        if p.ref=='J2':
            layer='B.SilkS' if back else 'F.SilkS'
            px=25+p.x-2.4; py=25+p.y+(1.9 if back else -1.9)
            pcb.append(f'(gr_circle(center {px} {py})(end {px+.22} {py})(stroke(width .15)(type default))(fill yes)(layer "{layer}"))')
        if side=='sensor':
            if p.ref=='U1':txt('1',2.65,1.05);txt('1V8',7.8,17.89);txt(layout['trackball_sensor']['pcb_revision'],6,22.4)
            continue
        if p.value=='1N4148W-90' or p.ref=='C39':
            x,y=25+p.x,25+p.y
            if p.ref=='C39':
                x+=1.95;y-=3.05
                pcb.append(f'(gr_line(start {x} {y-.35})(end {x} {y+.35})(stroke(width .16)(type default))(layer "B.SilkS"))')
            else:y-=2.55
            pcb.append(f'(gr_line(start {x-.4} {y})(end {x+.4} {y})(stroke(width .16)(type default))(layer "B.SilkS"))')
            continue
        if p.value=='1N4148W':
            if side=='left' and p.ref=='D12':
                pcb.append('(gr_line(start 39.0 82.23)(end 39.9 82.23)(stroke(width .17)(type default))(layer "B.SilkS"))')
                continue
            xx=25+p.x-2.62; yy=25+p.y
            pcb.append(f'(gr_line(start {xx} {yy-.55})(end {xx} {yy+.55})(stroke(width .17)(type default))(layer "B.SilkS"))')
            continue
        if p.ref.startswith('L'):
            # A short pin-1-side bar between the VDD / DOUT lands.
            from rgb_board import rot
            a=int(p.value.split('-')[-1])
            x,y=rot(-2.45,0,a)
            u,v=rot(-3.12,0,a)
            pcb.append(f'(gr_line(start {25+p.x+x} {25+p.y+y})(end {25+p.x+u} {25+p.y+v})(stroke(width .16)(type default))(layer "B.SilkS"))')
        if p.ref.startswith('U') and p.ref!='U1':
            a,b=p.pins[0][2:4]
            xx=25+p.x+a*(.46 if p.ref in ('U6','U12') else .14); yy=25+p.y+b
            if p.ref=='U15':xx=25+p.x+1.28
            if p.ref=='U16':xx=25+p.x+a+.72
            pcb.append(f'(gr_circle(center {xx} {yy})(end {xx+.16} {yy})(stroke(width .12)(type default))(fill yes)(layer "B.SilkS"))')
            continue
        if p.ref.startswith(('R','C','Q','D','L','FB')) or p.ref.startswith('SW'):continue

        elif p.ref=='D91':txt(p.ref,p.x,p.y+1.4)
        elif p.ref.startswith('D'):txt('K '+p.ref,p.x,p.y)
        elif p.ref=='TP3':txt(p.value,p.x,1.45) if side=='left' else txt(p.value,p.x,p.y+2.1)
        elif side=='right' and p.ref=='TP6':txt(p.value,p.x,p.y+2.1)
        elif side=='left' and p.ref=='TP6':txt(p.value,p.x-2.7,p.y)
        elif side=='right' and p.ref=='TP2':txt(p.value,p.x,1.45)
        elif side=='right' and p.ref in ('TP1','TP3'):txt(p.value,p.x-2.5,p.y)
        elif p.ref.startswith('TP'):txt(p.value,p.x,p.y-2 if p.y>=2.8 else p.y+2)
        elif p.ref=='R1':txt(p.ref,p.x+3 if side=='left' else p.x,p.y if side=='left' else p.y+1.5)
        elif p.ref=='R5':txt(p.ref,p.x+2.85,p.y)
        elif p.ref=='R4':txt(p.ref,p.x,p.y+2)
        elif side=='right' and p.ref in ('R23','R26','C27','R24'):
            txt(p.ref,{'R23':2.02,'R26':18.15,'C27':7.7,'R24':7.75}[p.ref],p.y+{'R23':.7,'R26':-.55}.get(p.ref,0))
        elif side=='right' and p.ref in ('R29','C6'):txt(p.ref,17.95,p.y)
        elif p.ref=='C28':txt(p.ref,p.x,4.5)
        elif p.ref=='C25':txt(p.ref,15.15,30.3)
        elif p.ref=='R25':txt(p.ref,p.x,33.52)
        elif p.ref=='R28':txt(p.ref,10.7,1.5)
        elif p.ref=='R27':txt(p.ref,2.1,6.15)
        elif p.ref=='R21':txt(p.ref,4.8,15.59)
        elif p.ref in ('C20','C21'):txt(p.ref,p.x+1.8,p.y+1.48)
        elif p.ref in ('C1','C2'):txt(p.ref,p.x,p.y+1.6)
        elif p.ref in ('JP1','JP2'):
            # Identify the two links while looking at the actual solder side.
            yy=25+p.y+(1.65 if side=='left' and p.ref=='JP1' else -1.65)
            pcb.append(f'(gr_text "{p.ref}" (at {25+p.x} {yy}) (layer "B.SilkS") (effects(font(size 1 1)(thickness .15))(justify mirror)))')
        elif p.ref.startswith(('R','C')):txt(p.ref,p.x,p.y-1.75)
        elif side=='left' and p.ref=='SW12':txt(p.ref,2.5,57)
        elif p.ref.startswith('SW'):txt(p.ref,p.x,p.y+3.8)
    if side=='sensor':
        fine=[route[0]]
        for row in route[1:]:
            i,x,y,w,h,z=map(float,row.split())
            # Reserve half-grid snap error for the FH12 contact rows.
            if z==0 and w==.3 and h==1.3:
                h+=.10
            # Include snap error at the two half-grid FH12 hold-downs.
            if z==0 and w==1.8 and h==2.2:
                w+=.10
                h+=.10
            fine.append(f'{int(i)} {x*2} {y*2} {w*2} {h*2} {int(z)}')
        route=fine
    data='\n'.join(route)+'\n'
    (root/'work'/(side+'.grid')).write_text(data)
    import hashlib
    cache=folder/'routing.txt'
    tag=hashlib.sha256(data.encode()).hexdigest()
    if side!='sensor' and cache.exists() and cache.read_text().splitlines()[0]==tag:
        run=subprocess.CompletedProcess([],0,cache.read_text().split('\n',1)[1],'')
    else:
        run=subprocess.run([root/('work/fine' if side=='sensor' else 'work/negotiate'),'33'],input=data,capture_output=True,text=True)
        if not run.returncode and side!='sensor':cache.write_text(tag+'\n'+run.stdout)
    if run.returncode:
        print(side,run.stderr.strip())
        (root/'work'/(side+'.order')).write_text(json.dumps(order))
        raise RuntimeError(side)
    # A branch can join the middle of a routed trace. Split at the
    # exact grid coordinate, retaining the width of the parent segment.
    routes=[tuple(map(int,line.split())) for line in run.stdout.splitlines()]
    nodes=defaultdict(set)
    for i,z,x,y,u,v in routes:
        if z==2:
            for layer in (0,1):nodes[i,layer].add((x,y))
        else:nodes[i,z].update(((x,y),(u,v)))
    for i,tx,ty,sign,px,py in jumper_taps:
        front=(tx,ty) in nodes[i,0]
        assert front or (tx,ty) in nodes[i,1]
        ax,ay=25+tx/5,25+ty/5
        if front:
            # Offset the tented via away from the exposed solder land.
            vx=round(ax+sign*.2,4)
            pcb.append(f'(via(at {vx} {ay})(size 0.6)(drill 0.30)(layers "F.Cu" "B.Cu")(net {i}))')
            for layer in 'FB':
                pcb.append(f'(segment(start {ax} {ay})(end {vx} {ay})(width 0.3)(layer "{layer}.Cu")(net {i}))')
        pcb.append(f'(segment(start {ax} {ay})(end {25+px:.4f} {25+py:.4f})(width 0.3)(layer "B.Cu")(net {i}))')
    # J3 enters from F.Cu. Add a via only if the router actually used B.Cu.
    for i,ey in j3_escape:
        if (11,round(ey*5)) in nodes[i,1]:
            pcb.append(f'(via(at 27.2 {25+ey})(size 0.7)(drill 0.35)(layers "F.Cu" "B.Cu")(net {i}))')
    scale=10 if side=='sensor' else 5
    for i,z,x,y,u,v in routes:
        if z==2:
            pcb.append(f'(via(at {25+x/scale} {25+y/scale})(size 0.7)(drill 0.35)(layers "F.Cu" "B.Cu")(net {i}))')
            continue
        width=.15 if side=='sensor' else .2
        points=sorted((a,b) for a,b in nodes[i,z] if (a-x)*(v-y)==(b-y)*(u-x)
                      and min(x,u)<=a<=max(x,u) and min(y,v)<=b<=max(y,v))
        for (a,b),(c,d) in zip(points,points[1:]):
            pcb.append(f'(segment(start {25+a/scale} {25+b/scale})(end {25+c/scale} {25+d/scale})(width {width})(layer "{"FB"[z]}.Cu")(net {i}))')
    if side != "sensor":
        pcb=[t.replace('(size 0.7)(drill 0.35)','(size 0.6)(drill 0.30)') for t in pcb]
        from power_tracks import widen
        pcb = widen(pcb,parts,ids,outline)
    for layer in ['F.Cu','B.Cu']:
        pcb.append(f'(zone (net {ids["GND"]})(net_name "GND")(layer "{layer}")(hatch edge 0.5)(connect_pads yes (clearance 0.25))(min_thickness 0.25)(fill yes (thermal_gap 0.3)(thermal_bridge_width 0.35))(polygon(pts(xy 25 25)(xy 149 25)(xy 149 109)(xy 25 109))))')
    pcb.append(')')
    if side=='sensor':
        pcb=[t.replace('(size 0.7)(drill 0.35)','(size 0.5)(drill 0.25)').replace('(xy 149 25)(xy 149 109)(xy 25 109)','(xy 41 25)(xy 41 53.4)(xy 25 53.4)') for t in pcb]
        pro=folder/'dialume.kicad_pro'
        setup=json.loads(pro.read_text())
        setup['board']['design_settings']['rules'].update(min_through_hole_diameter=.25,min_clearance=.15,min_copper_edge_clearance=.3,min_track_width=.15)
        setup['net_settings']['classes'][0].update(clearance=.15,track_width=.15,via_diameter=.5,via_drill=.25)
        pro.write_text(json.dumps(setup,indent=2)+chr(10))
    (folder/'dialume.kicad_pcb').write_text('\n'.join(pcb)+'\n')
    with (folder/'parts.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['Reference','Value','X_mm','Y_mm','Pin_Net','Mount_side'])
        for p in parts:w.writerow([p.ref,p.value,round(p.x,5),round(p.y,5),' '.join(str(a[0])+':'+str(a[1] or 'NC') for a in p.pins if a[0]),
                                 '-' if p.ref.startswith(('TP','H')) else 'B' if on_back(side,p) else 'F'])
    print(side,len(parts),len(nets),'nets',len(run.stdout.splitlines()),'route elements')

if __name__=='__main__':
    for side in ['left','right','sensor']:
        folder=root/'hardware'/side
        folder.mkdir(exist_ok=True)
        parts=components(side)
        generate(side,parts,folder)
