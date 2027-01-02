"""Geometric cable fit, without forces or spring-back."""
from ffc import sweep, exit_limit, main_exit_limit
from scipy.optimize import least_squares
import numpy as np
from itertools import product

LIFT_POSITIONS=41

def left_bends(a,t,off,d,cfg,strong=False):
    s="left"
    rule=cfg["sensor"]["ribbon"]
    lo=np.r_[np.tile([-1.10,-3.14,rule['min_radius'],.35],5),main_exit_limit(s,rule)]
    lo[3]=exit_limit(s,rule,d)
    hi=np.r_[np.tile([1.10,3.14,9.,19.],5),16.]
    hi[-1]=lo[-1]+.02;hi[-3]=1.825;lo[-5]=-.02-.017*max(0,t[2]-3.5);hi[-5]=.03
    scales=np.r_[np.tile([2.,1.,.30,.20],5),.20]
    pos=np.array(t)-off
    length=cfg["sensor"]["free_length"][s]+d
    ref=a.copy()
    def obj(q):
        pts,e,l=sweep(s,q,7)
        segments=pts[1:-1]
        X,Y,Z=(segments+off).reshape(-1,3).T
        bed=-8.57+np.clip(np.maximum(X-20.3,43.4+Y),0,1.25)
        sw=segments[-17:]
        # Two ribbon edges and the interior of each span near the outlet.
        # Penalise distance from the socket bottom and the near vertical edge.
        xx,yy,zz=(np.concatenate([sw,sw.mean(axis=1)[:,None]],axis=1)-pos).reshape(-1,3).T
        corner=np.maximum(0,np.minimum.reduce((yy+54.12,zz+4.53,9.3-xx,-yy-46.)))
        # Keep the first bend away from the left locator of SW13. Include
        # both edges and the projected envelope of the insulated strip.
        # This is a fit target only. Check all actual spans and solids
        # separately with mx_peg_fit.py and shim_check.py.
        # Include the free run between curves, especially at the stepped PCB edge.
        span=segments[7]+np.linspace(0,1,19)[:,None,None]*(segments[8]-segments[7])
        xx,yy,zz=(np.concatenate([segments[:17],span])-pos).reshape(-1,3).T
        tol=rule['allowance']
        dist=np.hypot(np.maximum(0.,np.abs(xx-23.67)-tol),np.maximum(0.,np.abs(yy+47)-tol))
        peg13=np.maximum(0,np.minimum(1.52-dist,zz+4.25))
        # Curve down before reaching the PCB edge at Y=51.6.
        margin=np.maximum(0,np.minimum(yy+52.08,zz+2.18))
        # Keep the second arc below the outer corner of the SW12 socket.
        u,v,w=(segments[8:24]-pos).reshape(-1,3).T
        # With extra length, seed a deeper loop under the socket toe.
        toe,depth,weight=(18.20,4.70,.85) if d>0 or (d==0 and off.any()) else (17.92,4.47,.4)
        blade=np.maximum(0,np.minimum.reduce((toe-u,-46.35-v,51.0+v,w+depth)))
        step=np.maximum(0,np.minimum.reduce((xx-25.90,yy+56.55,zz+2.2)))
        return np.r_[step*2.0,blade*weight,margin*1.4,peg13*.45,e[:3]-pos,e[3:]*6,l-length,np.maximum(0,Z-(-4.4+pos[2]))[25:60]*.35,
                     np.minimum(0,Z-bed)*.48,corner*.10,(q-ref)*scales*.009,
                     min(0.,q[-4]-1.35)*.40,q[-5]*.25,(q[-1]-lo[-1])*.022,(q[-3]-1.8)*.014]
    a=least_squares(obj,np.clip(a,lo,hi),bounds=(lo,hi),max_nfev=135 if strong else 42).x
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
    if side=='left':
        # The left ribbon runs below the socket and its contacts. Keep the
        # neutral cable in sync with the in-place model; solve the other poses.
        # Start from the same seed even when the nominal CSV/JSON profile
        # is rounded. Probe the resulting path against the actual solids.
        seed=np.array([-0.651605853, -1.121534208, 1.835067335, 5.961884255, 0.891498797, -1.119314758, 1.800150374, 5.14409834, -0.793341132, -2.815113339, 1.800051425, 0.350090379, 4.5219e-05, 1.000490244, 2.029276882, 0.532184093, 3.3])
        seed=np.r_[[-.35,-.84,1.2,2.1],seed]
        start=left_bends(seed,(0,0,0),offset,length_delta,cfg,True)

        a=start
        for index,shift in enumerate(poses()):
            if index:a=left_bends(a if index<LIFT_POSITIONS else start,shift,offset,length_delta,cfg)
            yield shift,a
        return
    length=cfg['sensor']['free_length'][side]+length_delta
    rule=cfg['sensor']['ribbon']
    lo=np.r_[np.tile([-1.10,-3.14,rule['min_radius'],.35],5),main_exit_limit(side,rule)]
    lo[3]=exit_limit(side,rule,length_delta)
    lo[5]=.40
    hi=np.r_[np.tile([1.10,3.14,9.,19.],5),16]
    scales=np.r_[np.tile([2.,1.,.30,.20],5),.20]
    initial=np.array([-0.30842579215111243, -1.0220909352764285, 1.3716536865522573, 1.8569156792542663, 0.17856354831763493, 1.0172408151506145, 1.3819849470066754, 4.360336431016823, 0.47482137521339574, -2.324128801012792, 1.0000000049751079, 0.3913256785596187, -0.09172972021424099, -1.6612774481371302, 1.00000001110432, 6.730693655814627, -1.0724992205773636, 1.6971759421775006, 1.0008709072386424, 0.4136092254490587, 6.1165962142116586])
    a=initial.copy()
    # Follow the previous solution during vertical assembly. Start each
    # suspension position from the same closed profile, never from +10 mm.
    for index,shift in enumerate(poses()):
        z=shift[2]
        if index>=LIFT_POSITIONS:
            a=initial.copy()
            # Bias the final fold past D14 (X=96.15, half-width 2.05) during suspension travel.
            if z<0 and shift[1]>0 and shift[0]>=0:a[-5]=-.90
        ref=a.copy()
        baseline=sweep(side,initial,6)[0][1:-1]
        prev=sweep(side,ref,6)[0][1:-1]
        def obj(q):
            pts,e,l=sweep(side,q,6)
            sections=pts[1:-1]
            X,Y,Z=(sections+offset).reshape(-1,3).T
            bed=-7.30 + .08*max(0.,length_delta)
            ceil=np.maximum(baseline[:,:,2].ravel()+z,-4.55+z)
            # Rounded centre post under SW14. Steer the outside edge
            # of the second curve and the adjacent span past its tip.
            span=sections[13]+np.linspace(0,1,14)[:,None,None]*(sections[14]-sections[13])
            u,v,w=(np.concatenate([sections[:22],span])+offset-shift).reshape(-1,3).T
            radius=np.hypot(u-92.875,v+47)
            post=np.maximum(0,np.minimum(3.15-radius,w+4.02))
            # Bias the first bend with a probe parallel to the outgoing run.
            # The full ribbon solids are checked separately.
            guide=sections[6]+np.linspace(0,1,13)[:,None,None]*(sections[14]-sections[13])
            u,v,w=(np.concatenate([sections[:15],guide])+offset-shift).reshape(-1,3).T
            edge=np.maximum(0,np.minimum(v+56.4,w+2.17))
            near=np.maximum(0,np.minimum.reduce((u-89.32,v+54.7,-v-49.,w+3.98)))
            p=sections[-9:]+offset-shift
            u,v,w=(p[:,0,None]+np.linspace(0,1,23)[None,:,None]*(p[:,1,None]-p[:,0,None])).reshape(-1,3).T
            diode=np.maximum(0,np.minimum.reduce((98.675-u,v+56.68,-v-53.98,w+3.48)))
            return np.r_[diode*.7,near*.65,edge*1.6,post*.30,e[:3]+offset-shift,e[3:]*6,l-length,np.maximum(0,Z-ceil)*.05,np.minimum(0,Z-bed)*.48,(q-ref)*scales*.009,(sections-prev).ravel()*.0018]
        a=least_squares(obj,a,bounds=(lo,hi),max_nfev=115).x
        def reg(q):
            _,e,l=sweep(side,q,5)
            return np.r_[e[:3]+offset-shift,e[3:]*5,l-length,.002*scales*(q-ref2)]
        ref2=a.copy()
        a=least_squares(reg,a,bounds=(lo,hi),max_nfev=70).x
        yield shift,a

def poses():
    yield from ((0,0,i/4) for i in range(LIFT_POSITIONS))
    yield from (v for v in product((-.35,0.,.35),repeat=3) if any(v))
