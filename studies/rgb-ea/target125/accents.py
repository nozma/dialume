"""Independent node equations. Synchronous PWM within each half, exact switch boundaries."""
from eval125 import *
from scipy.integrate import solve_ivp
import numpy as np
def check(usb,kw,target,count,bg):
    far=int(usb=='L')
    V=kw.get('vport',5.)-kw.get('diode',.26)
    line=kw.get('line',.35)
    body=kw.get('body',40)*.001
    link=(.96237 if far else 1.03113)
    series=np.array([1.34,1.34])
    series[far]+=link
    bias=np.zeros(2)
    bias[far]=body*link
    hz=kw.get('hz',1200)
    idle=np.array([22,20+kw.get('panel',40)])
    n=np.array([20,18])
    assert np.all(count*sum(target)+(n-count)*sum(bg)<=30*n)
    def measure(v):
        bus=(V-line*body*2+line*np.sum((v+bias)/series,axis=0))/(1+line*np.sum(1/series))
        i=(bus-v-bias)/series+body
        return np.array([i.sum()*1000,i[far]*1000,-(bus-link*i[far])])
    def f(t,x):
        v=x[:2]
        bus=(V-line*body*2+line*np.sum((v+bias)/series))/(1+line*np.sum(1/series))
        i=(bus-v-bias)/series
        return [*((i-power/v)/270e-6),1000*hz*(2*body+i.sum())]
    v=np.array([4.3,4.2,0.])
    bounds=sorted({0,255,*target,*bg})
    for period in range(20):
        v[2]=0
        peaks=measure(v[:2])
        for a,b in zip(bounds,bounds[1:]):
            active=count*sum(c>a for c in target)+(n-count)*sum(c>a for c in bg)
            power=.001*(idle+kw.get('drive',12)*active)*4.90134/kw.get('eff',.85)
            res=solve_ivp(f,(a/255/hz,b/255/hz),v,atol=1e-10,rtol=1e-9)
            assert res.success
            v=res.y[:,-1]
            peaks=np.maximum(peaks,measure(v[:2]))
    return [round(y,4) for y in [v[2],peaks[0],peaks[1],-peaks[2]]]
if __name__=='__main__':
    rows=[]
    for name,kw in [('nominal',{}),('stress',stress),('low',cases['low'])]:
        for usb in 'LR':
            for rgb,count,bg in [((103,0,0),4,(1,1,1)),((54,54,54),3,(1,1,1)),((0,54,0),9,(1,1,1)),((0,0,75),6,(1,1,1)),((103,0,0),1,(0,0,0)),((10,10,10),0,(10,10,10))]:
                result=check(usb,kw,rgb,count,bg)
                if name!='low':assert result[1]<500 and result[2]<280.85 and result[3]>4.30
                rows.append([name,usb,*rgb,count,*bg,*result])
    with (here/'accents.csv').open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow('case usb r g b keys_per_half bgR bgG bgB mean_mA peak_mA U2_mA remote_V'.split())
        w.writerows(rows)
