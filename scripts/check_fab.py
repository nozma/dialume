"""Read-only check for Dialume's KiCad Gerber previews and prototype parts.

Run after check.sh, review.py and prototype_bom.py. This deliberately targets
the generated unrotated pads and tented vias, not arbitrary KiCad/Gerber files.
It checks flashes, not trace or pour geometry. DRC and CAM review still apply.
"""
import csv
import json
import math
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sides = ('left', 'right', 'sensor')
functions = {
    'F_Cu.gtl': 'Copper,L1,Top', 'B_Cu.gbl': 'Copper,L2,Bot',
    'F_Mask.gts': 'Soldermask,Top', 'B_Mask.gbs': 'Soldermask,Bot',
    'F_Silkscreen.gto': 'Legend,Top', 'B_Silkscreen.gbo': 'Legend,Bot',
    'F_Paste.gtp':'Paste,Top','B_Paste.gbp':'Paste,Bot',
    'Edge_Cuts.gm1': 'Profile,NP',
    'PTH.drl': 'Plated,1,2,PTH', 'NPTH.drl': 'NonPlated,1,2,NPTH',
}
omit = ('TF.CreationDate', 'TF.ProjectId', 'Created by KiCad', '; DRILL file')


def read_output(side):
    raw = root/'work/fab-check'/side
    dest = root/'manufacturing/gerber'/side
    expected = {'dialume-' + ext for ext in functions}
    assert {f.name for f in dest.iterdir()} == expected, (side, 'unexpected preview contents')
    job = json.loads((raw/'dialume-job.gbrjob').read_text())
    assert job['GeneralSpecs']['LayerNumber'] == 2
    assert job['GeneralSpecs']['BoardThickness'] == 1.6
    stack = job['MaterialStackup']
    assert [x['Thickness'] for x in stack if x['Type'] == 'Copper'] == [0.035, 0.035]
    assert [x['Material'] for x in stack if x['Type'] == 'Dielectric'] == ['FR4']
    assert {item['Path'] for item in job['FilesAttributes']} == {
        name for name in expected if not name.endswith('.drl')}
    for ext, function in functions.items():
        name = 'dialume-' + ext
        src = (raw/name).read_text().splitlines()
        lines = (dest/name).read_text().splitlines()
        assert lines == [s for s in src if not any(k in s for k in omit)], (side, name)
        assert not re.search(r'(?i)creationdate|projectid|(?:19|20)\d\d-\d\d-\d\d|[\\/](?:home|users|private|volumes|tmp)[\\/]|[\w.+-]+@[\w.-]+\.[a-z]+', '\n'.join(lines)),name
        assert sum('TF.FileFunction,' + function in s for s in lines) == 1, name
        if ext.endswith('.drl'):
            assert 'METRIC' in lines and 'G90' in lines and lines[-1] == 'M30'
        else:
            assert '%MOMM*%' in lines and '%FSLAX46Y46*%' in lines and lines[-1] == 'M02*'
            if 'Profile' not in function:
                polarity = 'Negative' if 'Mask' in ext else 'Positive'
                assert 'G04 #@! TF.FilePolarity,' + polarity + '*' in lines
            if 'Legend' in function:
                empty = side == 'sensor' and function.endswith('Bot')
                widths = re.findall(r'%ADD\d+C,([\d.]+)\*%', '\n'.join(lines))
                assert any(s.endswith('D01*') for s in lines) == (not empty)
                assert empty or min(map(float, widths)) >= .15
            elif 'Profile' not in function:
                yield ext.split('.')[0], flashes(lines, 'Mask' in ext or 'Paste' in ext)


def flashes(lines, mask):
    tools, pads = {}, Counter()
    for s in lines:
        if s.startswith('%ADD') and 'FreePoly0' in s:
            from dual_window import shape
            from shapely.geometry import Polygon
            fields=''.join(lines).split('%AMFreePoly0*')[1].split('*')[0].split(',')
            assert fields[:2]==['4','1']
            n=int(fields[2])
            xy=[float(f) for f in fields[3:3+(n+1)*2]]
            macro=Polygon([(5.80+x,-6.10-y) for x,y in zip(xy[::2],xy[1::2])])
            assert macro.symmetric_difference(Polygon(shape())).area<.00005
            tools[s[4:].split('FreePoly0')[0]]='U',2.2,.90
        elif s.startswith('%ADD'):
            number, shape, w, h = re.fullmatch(r'%ADD(\d+)([CRO]),([\d.]+)(?:X([\d.]+))?\*%', s).groups()
            tools[number] = shape, float(w), float(h or w)
        elif re.fullmatch(r'D\d+\*', s):
            tool = tools[s[1:-1]]
        elif s.endswith('D03*'):
            x, y = re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*', s).groups()
            pads[int(x)/1e6, -int(y)/1e6, *tool] += 1
        elif mask:
            assert not s.startswith(('X', 'Y', 'G36', '%LPC')), 'unexpected mask geometry'
    return pads


def clearance(a, b):
    # Distance between circles or unrotated rectangles, including mixed pairs.
    if 'U' in (a[2],b[2]):
        from shapely.geometry import Polygon,Point,box,LineString
        from dual_window import shape
        def outline(p):
            x,y,k,w,h=p
            if k=='U':return Polygon([(x+u-5.8,y+v+6.10) for u,v in shape()])
            if k=='C':return Point(x,y).buffer(w/2)
            if k=='O':return LineString([(x-(w-h)/2,y),(x+(w-h)/2,y)]).buffer(h/2)
            return box(x-w/2,y-h/2,x+w/2,y+h/2)
        # The right toe deliberately joins pad 3 to make one shared land.
        p,q=(a,b) if a[2]=='U' else (b,a)
        if abs(q[0]-p[0]-2.3)<1e-5 and q[2]=='R' and q[3]==2.4 and 1.34<q[1]-p[1]<1.58:
            assert outline(p).distance(outline(q))<1e-6
            return 100.
        if abs(a[0]-b[0])+abs(a[1]-b[1])>10:return 5.
        return outline(a).distance(outline(b))
    x, y, r = abs(a[0]-b[0]), abs(a[1]-b[1]), 0.
    for _, _, shape, w, h in (a, b):
        if shape == 'O':
            x -= (w-h)/2
            r += h/2
        elif shape == 'C':
            r += w/2
        else:
            x -= w/2
            y -= h/2
    return math.hypot(max(x, 0), max(y, 0)) - r


def check_board(side, bom):
    folder = root/'hardware'/side
    pcb = (folder/'dialume.kicad_pcb').read_text()
    with (folder/'parts.csv').open(encoding='utf-8-sig') as f:
        rows = {r['Reference']: r for r in csv.DictReader(f)}
        refs = {k: r['Value'] for k, r in rows.items()}
    board_parts = Counter()
    jumpers = Counter()
    output = dict(read_output(side))
    pads = {k: Counter() for k in output}
    with (root/'manufacturing/pcba'/side/'CPL.csv').open() as f:
        pick={r['Designator'] for r in csv.DictReader(f)}
    for s in pcb.splitlines():
        if s.startswith('(footprint '):
            face = re.search(r'\(layer "([FB])\.Cu"\)', s)[1]
            cx, cy = map(float, re.search(r'\(at ([^ ]+) ([^)]+)\)', s).groups())
        elif s.startswith('(property "Reference"'):
            ref = s.split('"')[3]
            board_parts[ref] += 1
            row = rows[ref]
            assert abs(float(row['X_mm']) + 25 - cx) < 1e-5
            assert abs(float(row['Y_mm']) + 25 - cy) < 1e-5
            if ref.startswith(('TP','H')):
                assert row['Mount_side']=='-'
            else:
                assert row['Mount_side']==face, (side,ref,face)
                if side=='sensor':
                    assert face==('B' if ref.startswith(('R','C')) else 'F')
                elif ref.startswith('EC') or ref in ('J1','J3'):
                    assert face=='F', (side,ref)
                else:
                    assert face=='B', (side,ref)
        elif s.startswith('(property "Value"'):
            assert refs[ref] == s.split('"')[3], (side, ref)
        elif s.startswith('(pad '):
            kind, shape, dx, dy, width, height = re.match(
                r'\(pad "[^"]*" (\w+) (rect|circle|oval|custom)\(at (\S+) ([^)]+)\)\(size (\S+) ([^)]+)\)', s).groups()
            if ref in ('JP1','JP2'):
                # Open on delivery. Only these two lands may be hand-bridged.
                assert kind=='smd' and shape=='rect' and ref not in pick
                assert '(layers "B.Cu" "B.Mask")' in s, (side,ref,s)
                jumpers[ref,s.split('"')[1],float(dx),float(dy),float(width),float(height)] += 1
            key = (round(cx+float(dx), 6), round(cy+float(dy), 6), ('U' if shape=='custom' else shape[0].upper()), float(width), float(height))
            for face in 'FB':
                if kind != 'smd' or f'"{face}.Cu"' in s:
                    if kind != 'np_thru_hole':
                        pads[face+'_Cu'][key] += 1
                    pads[face+'_Mask'][key] += 1
                    if kind=='smd':
                        assert ('.Paste' in s)==(ref in pick),(side,ref)
                        if ref in pick:
                            assert face=='B'
                            pads[face+'_Paste'][key]+=1
        elif s.startswith('(via('):
            x, y, w = map(float, re.match(r'\(via\(at (\S+) ([^)]+)\)\(size ([^)]+)\)', s).groups())
            for face in 'FB':
                pads[face+'_Cu'][round(x,6), round(y,6), 'C', w, w] += 1
    if side!='sensor':
        expected_links = Counter((j,p,x,0.,.95,1.50) for j in ('JP1','JP2')
                                 for p,x in [('1',-.60),('2',.60)])
        assert jumpers==expected_links, (side,jumpers)
        for j in ('JP1','JP2'):
            label, = [s for s in pcb.splitlines() if s.startswith(f'(gr_text "{j}" ')]
            assert '(layer "B.SilkS")' in label and '(justify mirror)' in label
            assert float(re.search(r'\(size [\d.]+ ([\d.]+)\)',label)[1]) >= 1.
    assert board_parts == Counter(refs.keys()), (side, 'footprint list')
    if side == 'right':
        assert refs.pop('J3') == 'XIAO6'
    assert Counter((ref, v) for ref, v in refs.items() if not ref.startswith(('TP','H'))) == bom, side
    for layer, actual in output.items():
        assert actual == pads[layer], (side, layer, actual-pads[layer], pads[layer]-actual)
    for face in 'FB':
        mask = output[face+'_Mask']
        assert max(mask.values()) == 1
        print(side,face,'paste openings',sum(output[face+'_Paste'].values()))
        gap = min(clearance(a,b) for a,b in combinations(mask, 2))
        assert gap >= 0.13 - 1e-6, (side, face, gap)
        print(f'{side} {face}: {sum(output[face+"_Cu"].values())} copper flashes, '
              f'{len(mask)} openings, minimum nominal mask web {gap:.3f} mm')
    small = [s for s in pcb.splitlines() if s.startswith('(gr_text ') and
             float(re.search(r'\(size [\d.]+ ([\d.]+)\)', s)[1]) < 1.]
    if small:
        print(f'NOTE {side}: {len(small)} silk texts under 1 mm. Check legibility in CAM.')


with (root/'hardware/prototype-bom.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.reader(f))[1:]
parts = [Counter() for side in sides]
for category, value, qty, left, right, sensor, note in rows:
    if category != '基板部品':
        continue
    count = 0
    for group, refs, boards in zip(parts, (left, right, sensor), (1,1,2)):
        group.update((ref, value) for ref in refs.split())
        count += boards * len(refs.split())
    assert int(qty) == (0 if value.startswith(('DNP-','OPEN-')) else count), value
assert parts[1]['R20', 'DNP-0R-0805'] == 1
assert [row[2] for row in rows if row[1] == '05-06-D-0050-A-4-06-4-G'] == ['2']
for item in ('6604P-40G-121', '6604S-40'):
    assert [row[2] for row in rows if row[1] == item] == ['1']
for side, group in zip(sides, parts):
    check_board(side, group)
print('33 preview files, solder mask, pad/via flashes and assembly BOM match')
