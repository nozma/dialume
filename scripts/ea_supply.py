"""Per-half switched EA supply. All B.Cu coordinates viewed through the PCB from above."""


def install(s, parts, add):
    left = s == 'left'
    dx = 0 if left else 7.125
    by = {p.ref: p for p in parts}

    def chip(ref, value, x, y, a, b, vertical=False):
        pitch, w, h = (.95, 1.1, 1.4) if value.endswith('0805') else (.8, .85, .95)
        p = add(ref, value, x, y)
        for i, n in enumerate((a, b)):
            offset = (2*i-1)*pitch
            pad = (0, offset, h, w) if vertical else (offset, 0, w, h)
            p.pad(i+1, n, *pad, 0)

    # Free the converter's output capacitor area. Cathode faces the rear edge.
    d = by['D3' if left else 'D2']
    d.value = '1N4148W-90'
    d.x, d.y = 52.72+dx, 18.75
    d.pins = [(i, n, -y, x, h, w, drill, label) for i,n,x,y,w,h,drill,label in d.pins]

    # TI LM66100 DCK0006A. CE senses OUT for reverse-current blocking.
    p = add('U16', 'LM66100DCKR-90', 43.12+dx, 22.1)
    for i, (n, label) in enumerate(zip(('RAW','GND','LED_IN',None,'GND','LED_IN'),
                                      ('VIN','GND','CE_L','NC','ST','OUT'))):
        p.pad(i+1, n, (.65,0,-.65,-.65,0,.65)[i], 1.1 if i < 3 else -1.1, .4, .9, 0, label)
    chip('R35','1R-0805',37.5 if left else 44.45,18.5,'LED_SW','BUFIN',True)
    # TPS22918 §8.3.2.2 disallows direct QOD above 200 uF.
    chip('R39','330R-0805',42.8+dx,14.75,'LED_QOD','LED_SW',True)

    # TI TPS631000 DRL0008A, pitch 0.5 mm, 1.48 mm row spacing.
    p = add('U15','TPS631000DRLR',46.275+dx,19.45)
    for i, (n, label) in enumerate(zip(
            ('VLED','LX2','LX1','BUFIN','BOOST_EN','GND','GND','BOOST_FB'),
            ('VOUT','LX2','LX1','VIN','EN','MODE','GND','FB'))):
        p.pad(i+1,n,.75-.5*min(i,7-i),.74 if i < 4 else -.74,.30,.67,0,label)
    # Murata DFE252012P, 2.8 mm overall length with 1.2 mm gap.
    p = add('FB1','DFE252012P-1R0M=P2',46.6+dx,22.4)
    for i, n in enumerate(('LX1','LX2')):
        p.pad(i+1,n,2*i-1,0,.8,2,0)
    chip('C35','22uF-V-0805',43.825+dx,18.45,'GND','BUFIN',True)
    chip('C36','22uF-V-0805',48.725+dx,19.25,'GND','VLED',True)
    chip('C37','22uF-V-0805',50.625+dx,19.25,'GND','VLED',True)
    # 0.500 V * (1 + 130k/15k) = 4.833 V. Place FB and GND by pins 8 and 7.
    chip('R36','130k-0603',49.1+dx,16.85,'BOOST_FB','VLED')
    chip('R37','15k-0603',46.23+dx,16.85,'GND','BOOST_FB')
    chip('R38','220k-0603',52.6+dx,22.8,'BUFIN','BOOST_EN',True)
    chip('C38','1uF-0603',46.9+dx,24.7,'BOOST_EN','GND')

    # Panasonic D2E pattern. Pin 1 is the positive terminal, toward the rear.
    p = add('C39','6TPE330MAP',35.75 if left else 43.,34.25)
    p.pad(1,'BUFIN',0,-3.05,2.9,2.4,0,'POS')
    p.pad(2,'GND',0,3.05,2.9,2.4,0,'NEG')
