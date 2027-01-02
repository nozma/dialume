"""Geometric cable fit, without forces or spring-back."""
from ffc import sweep, exit_limit, main_exit_limit
from scipy.optimize import least_squares
import numpy as np
from itertools import product

LIFT_POSITIONS=41

def left_bends(a,t,off,d,cfg,strong=False):
    s="left"
    rule=cfg["sensor"]["ribbon"]
    lo=np.r_[np.tile([-1.10,-3.14,rule['min_radius'],.35],4),main_exit_limit(s,rule)]
    lo[3]=exit_limit(s,rule,d)
    hi=np.r_[np.tile([1.10,3.14,9.,19.],4),16.]
    hi[-1]=lo[-1]+.02;hi[-3]=1.825;lo[-5]=-.02-.017*max(0,t[2]-3.5);hi[-5]=.03
    scales=np.r_[np.tile([2.,1.,.30,.20],4),.20]
    pos=np.array(t)-off
    length=cfg["sensor"]["free_length"][s]+d
    ref=a.copy()
    def obj(q):
        pts,e,l=sweep(s,q,7)
        segments=pts[1:-1]
        X,Y,Z=(segments+off).reshape(-1,3).T
        bed=-9.32-np.clip(np.minimum(13.7-X,-Y-45),0,1.10)
        sw=segments[-17:]
        # Two ribbon edges and the interior of each span near the outlet.
        # Penalise distance from the socket bottom and the near vertical edge.
        xx,yy,zz=(np.concatenate([sw,sw.mean(axis=1)[:,None]],axis=1)-pos).reshape(-1,3).T
        corner=np.maximum(0,np.minimum.reduce((yy+54.12,zz+4.53,9.3-xx,-yy-46.)))
        # Keep the first bend away from the left locator of SW13. Include
        # both edges and the projected envelope of the insulated strip.
        # This is a fit target only. Check all actual spans and solids
        # separately with mx_peg_fit.py and shim_check.py.
        xx,yy,zz=(segments[:9,:,:]-pos).reshape(-1,3).T
        tol=rule['allowance']
        dist=np.hypot(np.maximum(0.,np.abs(xx-23.67)-tol),np.maximum(0.,np.abs(yy+47)-tol))
        peg13=np.maximum(0,np.minimum(1.52-dist,zz+4.25))
        return np.r_[peg13*.65,e[:3]-pos,e[3:]*6,l-length,np.maximum(0,Z-(-4.65+pos[2]))[:44]*.35,
                     np.minimum(0,Z-bed)*.12,corner*.10,(q-ref)*scales*.009,
                     min(0.,q[-4]-1.35)*.40,q[-5]*.25,(q[-1]-lo[-1])*.022,(q[-3]-1.8)*.014]
    a=least_squares(obj,np.clip(a,lo,hi),bounds=(lo,hi),max_nfev=90 if strong else 27).x
    ref2=a.copy()
    def reg(q):
        _,e,l=sweep(s,q,5)
        return np.r_[e[:3]-pos,e[3:]*5,l-length,.001*scales*(q-ref2)]
    a=least_squares(reg,a,bounds=(lo,hi),max_nfev=130 if strong else 98).x
    _,e,l=sweep(s,a)
    e[:3]-=pos
    assert max(abs(e))<.002 and abs(l-length)<.010, (t,e,l-length)
    return a

def cases(side,cfg,offset=(0.,0.,0.),length_delta=0.):
    # Rigid displacement of the sensor-side connector in CAD coordinates.
    offset=np.asarray(offset)
    initial=np.array(cfg['sensor']['bend_profiles'][side])
    if side=='left':
        # The left ribbon runs below the socket and its contacts. Keep the
        # neutral cable in sync with the in-place model; solve the other poses.
        # Start from the same seed even when the nominal CSV/JSON profile
        # is rounded. Probe the resulting path against the actual solids.
        seed=np.array([-0.651605853, -1.121534208, 1.835067335, 5.961884255, 0.891498797, -1.119314758, 1.800150374, 5.14409834, -0.793341132, -2.815113339, 1.800051425, 0.350090379, 4.5219e-05, 1.000490244, 2.029276882, 0.532184093, 3.3])
        start=left_bends(seed,(0,0,0),offset,length_delta,cfg,True)
        if not (length_delta or offset.any()):assert np.max(abs(start-initial))<.0001
        a=start
        for index,shift in enumerate(poses()):
            if index:a=left_bends(a if index<LIFT_POSITIONS else start,shift,offset,length_delta,cfg)
            yield shift,a
        return
    length=cfg['sensor']['free_length'][side]+length_delta
    rule=cfg['sensor']['ribbon']
    lo=np.r_[np.tile([-1.10,-3.14,rule['min_radius'],.35],4),main_exit_limit(side,rule)]
    lo[3]=exit_limit(side,rule,length_delta)
    hi=np.r_[np.tile([1.10,3.14,9.,19.],4),16]
    scales=np.r_[np.tile([2.,1.,.30,.20],4),.20]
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
                bed=-9.12
                ceil=np.maximum(baseline[:,:,2].ravel()+z,-4.55+z)
                return np.r_[e[:3]+offset-shift,e[3:]*6,l-length,np.maximum(0,Z-ceil)*.05,np.minimum(0,Z-bed)*.12,(q-ref)*scales*.009,(sections-prev).ravel()*.0018]
            a=least_squares(obj,a,bounds=(lo,hi),max_nfev=22).x
            def reg(q):
                _,e,l=sweep(side,q,5)
                return np.r_[e[:3]+offset-shift,e[3:]*5,l-length,.002*scales*(q-ref2)]
            ref2=a.copy()
            a=least_squares(reg,a,bounds=(lo,hi),max_nfev=28).x
        yield shift,a

def poses():
    yield from ((0,0,i/4) for i in range(LIFT_POSITIONS))
    yield from (v for v in product((-.35,0.,.35),repeat=3) if any(v))
