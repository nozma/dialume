"""Generate trial PCBA lists (not vendor-approved rotations). Run from the trial root."""
import csv
import argparse
from electronics import *
from collections import defaultdict
# Angles are candidate orientations against the public EasyEDA component face,
# not an assertion about JLC's pick-and-place machine library. Positive is CCW.
# https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly
# https://github.com/bennymeg/Fabrication-Toolkit/blob/master/plugins/process.py
# The layouts encode the turn directly in pad coordinates. Board XY is still
# from the top. Looking at the *component* side reverses the relative turn.
def placement(side,p,code):
    dx=dy=0
    if p.ref=='J2':
        # C202118 origin is midway between the contact and anchor rows.
        # Pin 1 (+1.25,+1.625) on the part face. Front socket points +Y.
        dy=-.225 if side=='sensor' else .225
        angle=180 if side=='sensor' else 0
    elif p.value.startswith('MX-HS-'):
        turn=cfg['socket_rot'][side].get(p.ref,0)
        dx,dy=rotate_xy(-.635,-3.81,turn)
        angle=(-turn)%360
    elif p.value.startswith('SK6812MINI-EA-'):
        turn=int(p.value.rsplit('-',1)[1])
        if turn not in (0,90,180):raise ValueError((side,p.ref,turn))
        angle=(180-turn)%360
    elif p.value=='1N4148W-90':
        angle=270
    elif p.value=='LM66100DCKR-90':
        angle=0
    elif p.value=='6TPE330MAP':
        angle=90  # positive terminal faces the rear, on the component side
    elif p.value in ('1R-0805','330R-0805','220k-0603','22uF-V-0805'):
        angle=90
    elif p.ref[0] in 'RC':
        angle=270 if side=='sensor' else 0
    else:
        # Each row is tied to a specific footprint and part number. Do not
        # silently use 0 for a substitute or a newly added polarized part.
        angle={
            'C51450':0,  # bidirectional SOD323
            'C81598':180,  # Cathode faces right when looking at the underside.
            'C75547':90,
            'C111738':90, 'C2869734':90, 'C2877863':0, 'C131941':0,
            'C2867798':270 if side=='left' else 90,
            'C7666':0, 'C7136368':90, 'C485077':90, 'C7843':0,
            'C5219190':0, 'C882955':0,
        }[code]
    return dx,dy,angle

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--output',type=Path,default=root/'manufacturing/pcba')
output=cli.parse_args().output
catalog={r['value']:r for r in csv.DictReader((root/'hardware/catalog.csv').open(encoding='utf-8-sig', newline=''))}
for side in ('left','right','sensor'):
    folder=output/side;folder.mkdir(parents=True,exist_ok=True)
    rows=defaultdict(list);cpl=[];skip=[];packages={}
    manual={
        'JB1':'Straight only - plug in bridge, solder pins on bridge only',
        'J1':'split only - fit jack',
        'R20':'DNP - do not bridge',
        'JP1':'solder bridge - leave open for test, no parts',
        'JP2':'solder bridge - leave open for test, no parts',
        'U1':'manual after power checks' if side=='sensor' else 'removable - do not solder to main PCB',
        'EC1':'manual before controller',
        'EC2':'manual before controller',
        'J3':'manual - check socket and shim fit',
    }
    for p in components(side):
        if p.ref.startswith(('TP','H')):continue
        if p.ref in manual:
            face='back' if on_back(side,p) else 'front'
            skip.append((p.ref,p.value,face+' - '+manual[p.ref]))
            continue
        if on_back(side,p)!=(side!='sensor') or not any(not a[6] and a[0] for a in p.pins):
            raise ValueError((side,p.ref,'missing manual assembly instruction'))
        part=catalog[p.value]
        if not part['code'] or part['category']=='Unverified' or part['stock']=='0':
            raise ValueError((side,p.ref,'PCBA part unavailable',p.value))
        assert on_back(side,p)==(side!='sensor')
        dx,dy,rot=placement(side,p,part['code'])
        # A rotated footprint is a placement variant of the same supplied part.
        code=part['code']
        package={'C5378731':'SK6812MINI-EA','C41430893':'CPG151101S11-16',
                 'C81598':'1N4148W','C2869734':'LM66100DCKR','C45783':'22uF-0805'}.get(code,p.value)
        spec=(part['mpn'],package,part['category'])
        if packages.setdefault(code,spec)!=spec:raise ValueError((side,code,'inconsistent part metadata'))
        rows[code].append(p.ref)
        cpl.append((p.ref,f'{25+p.x+dx:.4f}mm',f'{-25-p.y-dy:.4f}mm','Top' if side=='sensor' else 'Bottom',rot))
    def write(n,h,items):
        with (folder/n).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(h);w.writerows(items)
    write('BOM.csv',['Comment','Designator','Footprint','LCSC Part #'],[(packages[code][0],','.join(refs),packages[code][1],code) for code,refs in rows.items()])
    write('CPL.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],cpl)
    write('manual.csv',['Ref','Value','Disposition'],skip)
    print(side,len(cpl),'placements',len(rows),'types',sum(meta[2]=='Extended' for meta in packages.values()),'extended')
