"""SK6812MINI-EA input filter sweep and independent periodic cross-check."""
from rails import *
from scipy.integrate import solve_ivp

# Separate integration with exact pulse boundaries (in-phase) and no matrix exponential.
def reference(left,ch,code,extra=352,drive=12,hz=1200,panel=40):
    far=int(left)
    Rp=(.275+.45+(.23737 if left else .30613))
    def currents(v):
        # scalar KCL, solve for common cable voltage and then branch currents
        R=np.array([1.34,1.34])
        R[far]+=Rp
        bias=np.zeros(2)
        bias[far]=.04*Rp
        vc=(4.74-.35*.08+.35*np.sum((v+bias)/R))/(1+.35*np.sum(1/R))
        branch=(vc-v-bias)/R
        return branch
    v=np.array([4.3,4.2])
    for i in range(24):
        peak=0
        for on,duration in [(1,code/255/hz),(0,(1-code/255)/hz)]:
            p=(np.array([20,18])*(1+on*ch*drive)+np.array([2,2+panel]))*.001*4.90134/.85
            z=solve_ivp(lambda t,x:(currents(x)-p/x)/((extra+6)*1.e-6),(0,duration),v,atol=1e-10,rtol=1e-9)
            assert z.success
            v=z.y[:,-1]
            peak=max(peak,(currents(v).sum()+.08)*1000)
    return peak
