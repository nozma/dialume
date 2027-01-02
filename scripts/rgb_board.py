"""38-key bottom-mount trial. Coordinates viewed from the switch side."""
from math import sqrt
chains={'left':[1,2,3,4,5,6,11,10,9,8,7,12,17,13,14,15,16,20,19,18],
        'right':[1,2,3,4,5,10,9,8,7,6,11,12,13,14,15,18,17,16]}
def rot(x,y,a):return [(x,y),(y,-x),(-x,-y)][a//90]
def install(s,parts,add,cfg):
    by={p.ref:p for p in parts}
    for p in parts:
        if p.ref.startswith(('SW','EC')):
            key=next(n for _,n,*_ in p.pins if n and n.startswith('K'))
            d=by['D'+key[1:]]
            c=int(next(n for _,n,*_ in p.pins if n and n.startswith('C'))[1:])
        elif p.ref=='D92': d=p;c=2
        else: continue
        r=int(d.pins[0][1][1:])
        d.pins[0]=('1','R'+str(2*r+c//3),*d.pins[0][2:])
        p.pins=[(i,'C'+str(c%3) if n=='C'+str(c) else n,*rest) for i,n,*rest in p.pins]
    def chip(ref,val,a,b):
        p=add(ref,val,0,0)
        pitch,w,h=(.50,.56,.62) if val.endswith('0402') else (.8,.85,.95)
        for i,n in enumerate([a,b]):p.pad(i+1,n,(2*i-1)*pitch,0,w,h,0)
    u=add('U12','SN74LVC138APWR',0,0)
    for i,n in enumerate('RA RB RC GND GND 3V3 R7 GND R6 R5 R4 R3 R2 R1 R0 3V3'.split()):
        u.pad(i+1,n,-2.85 if i<8 else 2.85,(3.5-min(i,15-i))*.65,1.5,.4,0,'A0 A1 A2 G0_L G1_L G2 Y7 GND Y6 Y5 Y4 Y3 Y2 Y1 Y0 VCC'.split()[i])
    for i,n in enumerate(['RA','RB','RC','LED_EN']):chip('R'+str(30+i),'47k-0603',n,'GND')
    for ref,val,nets,names in [('U13','TPS22918DBVR','LED_IN GND LED_EN LED_CT LED_QOD LED_SW','IN GND ON CT QOD OUT'),('U14','SN74LVC1T45DBVR','3V3 GND LED_DATA LED_BUF 3V3 VLED','VCCA GND A B DIR VCCB')]:
        u=add(ref,val,0,0)
        for i,n in enumerate(nets.split()):
            u.pad(i+1,n,-1.3 if i<3 else 1.3,[.95,0,-.95,-.95,0,.95][i],1.15,.6,0,names.split()[i])
    for i,(v,n) in enumerate([('100nF','3V3'),('1uF','LED_IN'),('10nF','LED_CT'),('100nF','3V3'),('100nF','VLED')]):
        chip('C'+str(30+i),v+'-0603',n,'GND')
    chip('R34','470R-0603','LED_BUF','LED0')
    for i,k in enumerate(chains[s]):
        sw=by['SW'+str(k)]
        a=180 if (s=='left' and k in [1,2,3,4,5,6,13,14,15,16] or s=='right' and k in [1,2,3,4,5,11,12,13,14,15]) else 0
        x,y=sw.x,sw.y+5.08
        if s=='left' and k==12:x+=1.80;y=sw.y+5.9;a=90
        if k in (13,14):y-=.15  # increase clearance to the ball recess
        if s=='left' and k==13:x+=1.95;y=sw.y+4.58
        p=add('L'+str(k),'SK6812MINI-EA-'+str(a),x,y)
        for j,(dx,dy,n) in enumerate([(-2.775,-.755,'VLED'),(-2.775,.755,f'LED{i+1}' if i+1<len(chains[s]) else None),(2.775,.755,'GND'),(2.775,-.755,f'LED{i}')]):
            p.pad(j+1,n,*rot(dx,dy,a),*((.82,.75) if a==90 else (.75,.82)),0,['VDD','DOUT','GND','DIN'][j])
        chip('C'+str(100+k),'100nF-0402','VLED','GND')
    for p in parts:
        if p.ref in cfg.get('rgb_xy',{}).get(s,{}):p.x,p.y=cfg['rgb_xy'][s][p.ref]
    import ea_supply
    ea_supply.install(s,parts,add)

def window(p,pcb,route):
    w,h=(3.5,3.9) if p.value.endswith('-90') else (3.9,3.5)
    route.append(f'-1 {p.x} {p.y} {w+.19} {h+.19} 2')
    a,b=w/2,h/2
    r=.4
    def xy(x,y):return f'{25+p.x+x:.6f} {25+p.y+y:.6f}'
    for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]:
        u,v=i*(a-r),j*(b-r)
        tail='(stroke(width 0.05)(type default))(layer "Edge.Cuts"))'
        pcb.append(f'(gr_arc(start {xy(u+i*r,v)})(mid {xy(u+i*r/sqrt(2),v+j*r/sqrt(2))})(end {xy(u,v+j*r)})'+tail)
        f,g=(xy(u,j*b),xy(-u,j*b)) if i==j else (xy(i*a,v),xy(i*a,-v))
        pcb.append(f'(gr_line(start {f})(end {g})'+tail)
