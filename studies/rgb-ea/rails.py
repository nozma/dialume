"""SK6812MINI-EA. SI units internally. Python3 + numpy. No board or firmware changes."""
from pathlib import Path
import numpy as np
import csv

ROOT=Path(__file__).resolve().parent
def simulate(left, code, channels=1, drive=12., idle=1., hz=1200, panel=40., count=(20,18),
             extra=352., resistor=1., vport=5., diode=.26, line=.35, link=.45, eff=.85,
             body=40., phases=16, steps=128, periods=18, *, copper=None, output=4.90134, branch=.34):
    """Constant output power pulses and two coupled input buffers.
    Reserve 2mA output per side for logic and regulator. MLCC reserve 6 uF.
    Left/right PWM start delay is swept in increments 1/phases. Sampled, not a global bound.
    Source impedance includes cable and fuse. VRAW remote path includes U2/U3.
    """
    far=int(left)
    n=np.array([20.,18.])
    vout=output
    loss=branch+resistor
    path=.275+link+((.23737 if left else .30613) if copper is None else copper)
    Z=np.full((2,2),line)
    Z[far,far]+=path
    r=Z+np.eye(2)*loss
    ir=np.linalg.inv(r)
    base=np.array([body,body])*.001
    V=vport-diode-Z@base
    frames=np.array(code,dtype=float).reshape(-1,1,1)
    a=np.array(count,dtype=float)*channels*drive
    static=(idle*n+np.array([2.,2.+panel]))*.001*vout/eff
    phase=np.arange(phases)[:,None]/phases*np.array([0.,1.])
    C=(extra+6)*1.e-6
    eigen,q=np.linalg.eigh(r)
    dt=1/(hz*steps)
    def expm(t):
        return (q*np.exp(-t/(C*eigen)))@q.T
    E=expm(dt)
    H=expm(dt*.5)
    I=np.eye(2)
    vs=np.broadcast_to(V,(len(code),phases,2)).copy()
    demand=static+.001*vout/eff*a*frames/255
    for _ in range(16):
        vs=V-(demand/np.maximum(vs,2.))@r
    powers=[]
    # Preserve exact area when a PWM pulse terminates part-way through a time step.
    assert steps%phases==0
    for t in range(steps):
        f=np.clip(frames*steps/255-((t-phase*steps)%steps),0,1)
        powers.append(static+.001*vout/eff*a*f)
    assert np.allclose(np.mean(powers,axis=0),demand)
    lo=np.full((len(code),2),1e6)
    hi=np.zeros_like(lo)
    mean=np.zeros(len(code))
    rms=np.zeros((len(code),2))
    mincap=np.full(len(code),10.)
    minamp=np.full(len(code),1.e9)
    minbuffer=np.full(len(code),1.e9)
    last=vs.copy()
    for i in range(periods):
        if i==periods-1:last=vs.copy()
        for p in powers:
            if i==periods-1:
                branch=(V-vs)@ir
                amp=base+branch
                raw=vport-diode-amp@Z
                total=amp.sum(axis=-1)
                m=amp[:,:,far]
                hi=np.maximum(hi,np.column_stack([total.max(axis=1),m.max(axis=1)]))
                lo=np.minimum(lo,raw.min(axis=1))
                minamp=np.minimum(minamp,np.minimum(m,total).min(axis=1))
                minbuffer=np.minimum(minbuffer,branch.min(axis=(1,2)))
                mean+=total.mean(axis=1)/steps
                rms+=(branch**2).mean(axis=1)/steps
                mincap=np.minimum(mincap,vs.min(axis=(1,2)))
            # Midpoint predictor, exact linear RC part. A collapsed rail marks an invalid point.
            mid=vs@H+(V-(p/np.maximum(vs,1.6))@r)@(I-H)
            vs=vs@E+(V-(p/np.maximum(mid,1.6))@r)@(I-E)
    err=abs(vs-last).max(axis=(1,2))
    result=[]
    for k,v in enumerate(code):
        checks=[('low_converter',mincap[k]<1.6),('reverse',min(minamp[k],minbuffer[k])<-1e-6),('unsettled',err[k]>1e-5),('usb',hi[k,0]>.500),('U2',hi[k,1]>.28085),('raw',lo[k,far]<4.30),('U7',panel>108)]
        result.append(dict(code=v,mean_mA=mean[k]*1000,usb_pk_mA=hi[k,0]*1000,u2_pk_mA=hi[k,1]*1000,remote_V=lo[k,far],boost_in_V=mincap[k],R_mW=resistor*rms[k].max()*1e3,flag='|'.join(x for x,b in checks if b) or 'conditional'))
    return result
def show(z):
    return ' '.join(str(round(x,3)) if not isinstance(x,str) else x for x in z.values())
if __name__=='__main__':
    for r in (.47,1.,1.5,2.2):
        for x in (176,352,528):
            print(r,x,*[show(z) for z in simulate(True,[69,83,115],extra=x,resistor=r)],sep=' / ')
