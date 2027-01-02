"""Check the MX locating posts nearest the FFC. Run python scripts/mx_peg_fit.py.

All dimensions are in mm. Test the two end lengths and nominal length at
nominal sensor seating. The post envelope is measured from the PCB top.
No cable forces, continuous flex motion or manufacturing tolerances are modelled.
"""
import argparse
from closure import cases, poses
from electronics import cfg, components, layout, point
from mechanics import optics
from ffc import cable, main_exit_limit
from pcba_fit import box, disk, socket, read, desk

LENGTHS = {'left': (49.5, 50., 50.5), 'right': (48.5, 50., 51.5)}
CHECKS = {'left': ('SW12', 'SW13'), 'right': ('SW14',)}
CONNECTORS = {'left': (4.90, 63.40), 'right': (98.35, 74.)}


def geometry(side):
    parts = {p.ref: p for p in components(side)}
    s = cfg['sensor']
    x, y = CONNECTORS[side]
    j = parts['J2']
    assert (x, y) == (j.x, j.y) == (s['j2_x'][side], s['j2_y'][side])
    assert main_exit_limit(side, s['ribbon']) == (1.8 if side == 'left' else 3.3)
    if side == 'left':
        body = box(x, y-.95, -3.9, 8.6, 5.9, 2.3)
        tails = box(x, y+1.85, -2., 2.8, 1.3, .4)
        neighbour = socket(parts['SW17'], 0)
        assert body.min_gap(neighbour, 1.) > .74
        assert tails.min_gap(neighbour, 1.) > .24

    watch = {}
    for ref in CHECKS[side]:
        p = parts[ref]
        assert p.value == 'MX-HS-0'
        watch[ref+' socket'] = socket(p, 0)
        watch[ref+' centre'] = disk(p.x, p.y, -3.4, 2.5, 1.8)
        holes = {(dx, dy, drill) for pin, _, dx, dy, _, _, drill, _ in p.pins if not pin}
        for dx in (-5.08, 5.08):
            assert (dx, 0., 1.70) in holes, (side, ref, dx)
            watch[f'{ref} locator {dx:+}'] = disk(p.x+dx, p.y, -3.4, .85, 1.8)
    if side=='left':
        # Report sensitivity separately. A rounded plastic post can brush a
        # flexible strip without compressing the latch or the stiffener.
        for ref in CHECKS[side]:
            p=parts[ref]
            for depth in (3.5,3.6,3.8,4.0):
                watch[f'{ref} extra {depth}']=disk(p.x-5.08,p.y,-depth,.85,depth-1.6)
    return watch, desk(read(side, 'tray'), True)


def check(side, length, watch, tray):
    delta = length - 50.
    gaps = {name: 2. for name in watch}
    gaps['tray'] = 1.
    # The daughterboard extends past the latch. Include the overhang
    # under the ribbon in the length sweep, excluding the mating lead.
    x,y=point(layout[side]['trackball'])
    fixed=optics(side,cfg['ball_diameter'][side]/2)[0].translate((x,-y,cfg['floor']))
    gaps['sensor']=1.
    tested = []
    for shift, profile in cases(side, cfg, length_delta=delta):
        strip = cable(side, cfg, profile, shift, delta)
        gaps['tray'] = min(gaps['tray'], strip.min_gap(tray, 1.))
        gaps['sensor']=min(gaps['sensor'],strip.min_gap(fixed,1.))
        moving = strip.translate(tuple(-v for v in shift))
        for name, part in watch.items():
            gaps[name] = min(gaps[name], part.min_gap(moving, 2.))
        tested.append(shift)
    assert tested == list(poses()) and len(tested) == 67
    print(side, length, 'poses', len(tested), 'minimum gaps (tray capped at 1, other at 2)',
          {k: round(v, 3) for k, v in gaps.items()}, flush=True)
    rigid=[v for k,v in gaps.items() if 'locator' not in k and 'extra' not in k and k!='sensor']
    assert gaps['sensor']>0,(side,length,gaps)
    assert min(rigid)>=.30,(side,length,gaps)
    # Nominal fit regression. This is not an acceptance test for individual switches.
    assert min(v for k,v in gaps.items() if 'locator' in k)>0,(side,length,gaps)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--side', choices=LENGTHS)
    parser.add_argument('--length', type=float)
    args = parser.parse_args()
    sides = [args.side] if args.side else list(LENGTHS)
    if args.length is not None and any(args.length not in LENGTHS[s] for s in sides):
        parser.error('Use --side left with 49.5/50/50.5 or --side right with 48.5/50/51.5')
    for hand in sides:
        setup = geometry(hand)
        for length in ([args.length] if args.length is not None else LENGTHS[hand]):
            check(hand, length, *setup)
