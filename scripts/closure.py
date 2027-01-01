"""Geometric cable fit, without forces or spring-back."""
from ffc import sweep
from scipy.optimize import least_squares
import numpy as np
from itertools import product

LIFT_POSITIONS=41

def cases(side,cfg,offset=(0.,0.,0.),length_delta=0.):
    # Rigid displacement of the sensor-side connector in CAD coordinates.
    offset=np.asarray(offset)
    initial=np.array(cfg['sensor']['bend_profiles'][side])
    length=cfg['sensor']['free_length'][side]+length_delta
    rule=cfg['sensor']['ribbon']
    lo=np.r_[np.tile([-1.10,-3.14,rule['min_radius'],.35],4),rule['min_exit_main']]
    lo[3]=rule['min_exit_sensor']
    hi=np.r_[np.tile([1.10,3.14,9.,19.],4),16]
    scales=np.r_[np.tile([2.,1.,.30,.20],4),.20]
    # Long left sample: keep the last bend clear of SW12 pin 2.
    # Short sample: use part of the straight beside the sensor. Even
    # a 7.5 mm backing protrudes only 3.1 mm at nominal insertion.
    if side=='left' and length_delta>0:
        hi[-1]=3.43
    short_left=side=='left' and length_delta<0
    if short_left:
        lo[3]=rule['short_exit_sensor']
    a=initial.copy()
    # Follow the previous solution during vertical assembly. Start each
    # suspension position from the same closed profile, never from +10 mm.
    for index,shift in enumerate(poses()):
        z=shift[2]
        if any(shift) or offset.any() or length_delta:
            if index>=LIFT_POSITIONS:a=initial.copy()
            ref=a.copy()
            baseline=sweep(side,initial,6)[0][1:-1]
            prev=sweep(side,ref,6)[0][1:-1]
            def obj(q):
                pts,e,l=sweep(side,q,6)
                sections=pts[1:-1]
                X,Y,Z=(sections+offset).reshape(-1,3).T
                bed=(-9.32 if side=='left' else -9.12)-(np.clip(np.minimum(13.7-X,-Y-45),0,1.10) if side=='left' else 0)
                ceil=np.maximum(baseline[:,:,2].ravel()+z,-4.55+z)
                return np.r_[e[:3]+offset-shift,e[3:]*6,l-length,np.maximum(0,Z-ceil)*.05,np.minimum(0,Z-bed)*.12,(q-ref)*scales*.009,(sections-prev).ravel()*.0018]
            a=least_squares(obj,a,bounds=(lo,hi),max_nfev=45 if short_left else 22).x
            def reg(q):
                _,e,l=sweep(side,q,5)
                return np.r_[e[:3]+offset-shift,e[3:]*5,l-length,.002*scales*(q-ref2)]
            ref2=a.copy()
            a=least_squares(reg,a,bounds=(lo,hi),max_nfev=115 if short_left else 28).x
        yield shift,a

def poses():
    yield from ((0,0,i/4) for i in range(LIFT_POSITIONS))
    yield from (v for v in product((-.35,0.,.35),repeat=3) if any(v))
