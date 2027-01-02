"""Nominal PCBA body distance to routed perimeter, including open recesses.

inspect_cpl checks placements, review checks the Gerber perimeter. Internal
holes and reverse LED windows have separate tests. All dimensions are in mm.
"""
import csv
from pathlib import Path

from shapely.geometry import Polygon, box

from electronics import components, edge
from pcba_fit import dims

ROOT = Path(__file__).resolve().parents[1]


def body(side, part):
    ref, value = part.ref, part.value
    x, y = part.x, part.y
    if ref == 'J2':
        w, h = 7.1, 5.6
        y += 1.6 if side == 'sensor' else -1.6
    elif ref.startswith('SW'):
        assert value == 'MX-HS-0'
        w, h = 10.90, 5.89
        x -= .635
        y -= 3.81
    elif ref.startswith('L'):
        w, h = (2.8, 3.2) if value.endswith('-90') else (3.2, 2.8)
    elif ref[0] in 'CR' and ref != 'C39':
        w, h = {'0402': (1, .5), '0603': (1.6, .8), '0805': (2, 1.25)}[value[-4:]]
        if part.pins[0][3] != part.pins[1][3]:
            w, h = h, w
    elif ref == 'U12':
        w, h = 4.4, 5.0
    elif ref == 'D91':
        w, h = 1.7, 1.25
    elif ref.startswith('D'):
        w, h = (1.60, 2.65) if value.endswith('-90') else (2.65, 1.60)
    else:
        # Conservative mechanical envelopes for parts away from the edge.
        w, h, _ = dims(part)
    return box(x-w/2, y-h/2, x+w/2, y+h/2)


def check(side):
    outline = Polygon(edge(side))
    assert outline.is_valid
    parts = {p.ref: p for p in components(side)}
    with (ROOT/'manufacturing'/'pcba'/side/'CPL.csv').open() as file:
        refs = [row['Designator'] for row in csv.DictReader(file)]
    assert len(set(refs)) == len(refs) == {'left': 139, 'right': 154, 'sensor': 13}[side]
    gaps = {}
    for ref in refs:
        rect = body(side, parts[ref])
        assert outline.contains(rect), (side, ref)
        gaps[ref] = rect.distance(outline.boundary)
    short = {ref for ref, gap in gaps.items() if gap < 2.5-1e-6}
    closest = min(gaps, key=gaps.get)
    print(side, len(gaps), 'bodies, minimum mm', closest, round(gaps[closest], 4),
          'below 2.5 mm', sorted(short))
    if side == 'sensor':
        # Open DFM issue, NOT a pass against the individual-board criterion.
        assert short <= {'R1','R2','R3','R4', *(f'C{i}' for i in range(1, 9))}
        assert min(gaps.values()) >= .45-1e-6
        if short:
            print('WARNING: sensor panel and individual edges require factory review')
    else:
        assert not short, (side, short)


if __name__ == '__main__':
    for name in ('left', 'right', 'sensor'):
        check(name)
