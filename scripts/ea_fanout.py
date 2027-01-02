"""Short, via-free converter loops on the assembly side, seen from the top."""
from math import hypot,ceil
def fanout(parts,ids,pcb,route):
    by={p.ref:p for p in parts}
    def pad(key):
        name,num=key.split('.')
        p=by[name]
        i,n,x,y,*_=p.pins[int(num)-1]
        assert i==num
        return n,(p.x+x,p.y+y)
    def link(key,*points,width=.26):
        n,a=pad(key)
        for dest in points:
            if isinstance(dest,str):
                m,b=pad(dest)
                assert n==m
            else:b=(by['U15'].x+dest[0],by['U15'].y+dest[1])
            x,y=a;u,v=b
            size=.24 if dest=="C36.1" else width
            pcb.append(f'(segment(start {25+x:.6f} {25+y:.6f})(end {25+u:.6f} {25+v:.6f})(width {size})(layer "B.Cu")(net {ids[n]}))')
            steps=ceil(hypot(x-u,y-v)/.10)
            for i in range(steps+1):
                route.append(f'{ids[n]} {x+(u-x)*i/steps} {y+(v-y)*i/steps} {width} {width} 6')
            a=b
    link('U15.1','C36.2','C37.2',width=.30)
    link('U15.2',(.25,1.27),(1.325,2.345),'FB1.2',width=.28)
    link('U15.3',(-.25,1.37),(-.675,1.795),'FB1.1',width=.28)
    link('U15.4',(-1.05,.74),(-1.84,-.05),'C35.2',width=.30)
    link('U15.5',(-1.25,-.74),width=.20)
    y=by["U15"].y-.74
    x=by['U15'].x-1.25
    pcb.append(f'(via(at {25+x} {25+y})(size 0.6)(drill 0.30)(layers "F.Cu" "B.Cu")(net {ids["BOOST_EN"]}))')
    route.append(f'{ids["BOOST_EN"]} {x} {y} .60 .60 0')
    route.append(f'{ids["BOOST_EN"]} {x} {y} .60 .60 6')
    link('U15.6','U15.7',width=.3)
    link('U15.6',(-.25,-1.46),(-.845,-2.055),'R37.1',width=.3)
    link('U15.8','R37.2','R36.1',width=.24)
    # Keep the switching return local even before copper pours are filled.
    link('U15.7',(.25,0),(1.30,0),'C36.1','C37.1',width=.32)
    link('R37.1','C35.1',width=.32)
