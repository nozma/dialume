"""Straight rigid link. Millimetres, looking down from the switches."""
from pathlib import Path
import csv,math,shutil,subprocess,tempfile
here=Path(__file__).resolve().parent
review=here.parents[2]/'hardware'
A,B=122.25,147.80+4.8
ys=[14,16.54,19.08,21.62]
outline=[(A-2.3,12.45),(A+2.1,12.45),(A+2.1,16.8),(B-2.3,16.8),(B-2.3,12.45),(B+2.3,12.45),(B+2.3,23.12),(B-2.3,23.12),(B-2.3,22.2),(A+2.1,22.2),(A+2.1,23.12),(A-2.3,23.12)]
names=['L_TX5','DATA','GND','R_TX5']
def xy(x,y):return f'{x-80:.4f} {y+22:.4f}'
def verify():
    for i,s in enumerate(['left','right']):
        path=review/s/'parts.csv'
        with path.open(encoding='utf-8-sig') as f:
            rows={r['Reference']:r for r in csv.DictReader(f)}
        j=rows['JB1']
        print(s,j)
        assert float(j['X_mm'])+i*147.80==[A,B][i] and float(j['Y_mm'])==14
        def nets(ref):return dict(x.split(':') for x in next(v for v in rows[ref].values() if ':' in v).split())
        j1=nets('J1')
        assert [j1[k] for k in ('R2','T','S','R1')]==[nets('JB1')[str(a)] for a in range(1,5)]==(['TX5','DATA','GND','RX5'] if not i else ['RX5','DATA','GND','TX5'])
def generate(out):
    verify()
    out.mkdir(exist_ok=True)
    source=review/'left'
    shutil.copyfile(source/'dialume.kicad_pro',out/'link.kicad_pro')
    shutil.copyfile(source/'fp-lib-table',out/'fp-lib-table')
    rows=(source/'dialume.kicad_pcb').read_text().splitlines()[:5]
    rows[1]=rows[1].replace('thickness 1.6','thickness 0.8')
    assert 'thickness 0.8' in rows[1]
    for i,n in enumerate(names,1):rows.append(f'(net {i} "{n}")')
    for p,q in zip(outline,outline[1:]+outline[:1]):
        rows.append(f'(gr_line(start {xy(*p)})(end {xy(*q)})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))')
    lib=out/'Dialume.pretty'
    lib.mkdir(exist_ok=True)
    for side,x in [('L',A),('R',B)]:
        pads=[]
        rows.append(f'(footprint "Dialume:XB4" (layer "F.Cu")(at {xy(x,14)})')
        rows.append(f'(property "Reference" "J{1 if side=="L" else 2}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))')
        rows.append('(property "Value" "XB4" (at 0 0)(layer "F.Fab") hide (effects(font(size 1 1)(thickness 0.15))))')
        for k,y in enumerate(ys,1):
            p=f'(pad "{k}" thru_hole circle(at 0 {y-14:.2f})(size 1.5 1.5)(drill 0.85)(layers "*.Cu" "*.Mask")'
            pads.append(p+')')
            rows.append(p+f'(net {k} "{names[k-1]}"))')
        rows.append(')')
        rows.append(f'(gr_text "1" (at {xy(x-1.47 if side=="L" else x+1.47,14)})(layer "F.SilkS")(effects(font(size .8 .8)(thickness .14))))')
    (lib/'XB4.kicad_mod').write_text('(footprint "XB4" (version 20240108)(generator "dialume")(layer "F.Cu")\n'+'\n'.join(pads)+'\n)\n')
    paths=[('F',.60,[(0,14),(1.43,15.43),(1.43,17.06),(1.97,17.60)]),
           ('F',.25,[(0,16.54),(0.78,17.32),(0.78,18.08),(1.95,19.25)]),
           ('B',1.45,[(0,19.08),(1,19.08)]),
           ('F',.85,[(0,21.62),(1,21.62),(1.38,21.24)])]
    for k,(face,w,pts) in enumerate(paths,1):
        chain=[(A+x,y) for x,y in pts]+[(B-x,y) for x,y in reversed(pts)]
        print(names[k-1],round(sum(map(lambda t: math.dist(*t),zip(chain,chain[1:])))*.01724/35/w,5))
        for p,q in zip(chain,chain[1:]):
            rows.append(f'(segment(start {xy(*p)})(end {xy(*q)})(width {w})(layer "{face}.Cu")(net {k}))')
    rows.append('(gr_text "DIALUME   TOP" (at 57.15 41.5)(layer "F.SilkS")(effects(font(size .82 .82)(thickness .14))))')
    (out/'link.kicad_pcb').write_text('\n'.join(rows+[')'])+'\n')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        generate(p)
        ret=subprocess.run(['kicad-cli','pcb','drc','--exit-code-violations','-o',str(p/'drc'),str(p/'link.kicad_pcb')])
        if ret.returncode:
            print((p/'drc').read_text())
            ret.check_returncode()
        for f in p.rglob('*'):
            if f.is_file() and f.name not in ('drc','link.kicad_prl'):
                target=here/f.relative_to(p)
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(f,target)
