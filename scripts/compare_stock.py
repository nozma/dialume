"""Compare assumed plate moduli, holding all other parameters constant."""
from mx_flex import response, reduce_sheet
from electronics import root, components
import trimesh
import numpy as np

def plates(s):
    # The condensed matrix is linear in E at fixed Poisson ratio, mesh and thickness.
    for modulus in (2.,2.75,22.,70.):
        scale=modulus/2
        left=response(scale*s['lp'],s['lb'])[0]
        right=response(scale*s['rp'],s['rb'],'AB')[0]
        d=abs(left-right)
        print('GPa, mean L/R, mean and max difference (mm)',modulus,
              np.round([left.mean(),right.mean(),d.mean(),d.max()],5))

def stock():
    for side in ('left','right'):
        board=next(p for p in components(side) if p.ref=='U1')
        assert len(board.pins)==24 and all(p[6]==.85 for p in board.pins)
        for group in (('tray','cover','trim'),('ball-trial-base','ball-trial-top')):
            parts=[trimesh.load(root/'mechanical'/f'{side}-{p}.stl') for p in group]
            assert all(m.is_volume for m in parts)
            print(side,group[0],'solid cm3',round(sum(m.volume for m in parts)/1000,2))
    print('PTH range at 0.85 mm, two-layer standard',round(.85-.08,2),round(.85+.13,2))
    assert .80+.08 > .90-.13  # no nominal hole satisfies both general limits
    print('1.60 mm board range',round(1.6*.9,2),round(1.6*1.1,2))

if __name__=='__main__':
    stock()
    plates({side[0]+('b' if board else 'p'):reduce_sheet(side,board,.25)
            for side in ('left','right') for board in (True,False)})
