from eval125 import *
def evaluate():
    for name,kw in [('nominal',{}),('screen60',dict(panel=60)),('stress',stress),('low',cases['low']),('no_screen',cases['no_screen'])]:
        for left in (True,False):
            for ch,codes,n in [(1,[0,28,30,33,34,39,41,45,47,49,54,57,63,64,68,73,75,78,87,94,103],(20,18)),
                               (2,[15,32],(20,18)),(3,[10,21],(20,18)),(1,[103],(12,11)),(1,[75],(17,15)),
                               (1,[103],(5,5)),(1,[54],(11,10)),(1,[75],(8,7))]:
                for z in simulate(left,codes,channels=ch,extra=264,steps=512,periods=24,count=n,**kw):
                    yield dict(case=name,usb='L' if left else 'R',nL=n[0],nR=n[1],ch=ch,**{k:round(float(v),5) if not isinstance(v,str) else v for k,v in z.items()})
if __name__=='__main__':
    rows=list(evaluate())
    with (here/'practical.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    differences=[]
    for row in rows:
        if row['case']=='nominal' and row['nL']==20 and (row['ch'],row['code']) in [(1,64),(1,103),(1,54),(1,75),(2,32),(3,10),(3,21)]:
            pk=reference(row['usb']=='L',row['ch'],row['code'],extra=264)
            differences.append(abs(row['usb_pk_mA']-pk))
        if (row['case']=='nominal' and row['ch']*row['code']*row['nL']<=64*20 or
            row['case']=='stress' and row['ch']*row['code']*row['nL']<=30*20):
            assert row['flag']=='conditional',row
    print(len(rows),len(differences),max(differences))
    assert max(differences)<.7
