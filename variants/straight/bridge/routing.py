"""Check the four point-to-point copper paths directly on the bridge."""
from link import A,B,names,here,ys
from math import dist
import re
text=(here/'link.kicad_pcb').read_text()
for index,(net,y) in enumerate(zip(names,ys),1):
    expected=[(round(x-80,4),round(y+22,4)) for x in (A,B)]
    assert f'(net {index} "{net}")' in text
    pts=[]
    for line in text.splitlines():
        if not line.startswith('(segment') or not line.endswith(f'(net {index}))'):continue
        x0,y0,x1,y1,width,k=map(float,re.findall(r'\d+(?:\.\d+)?',line))
        assert width>=(.60,.25,1.45,.85)[index-1]
        if pts:assert pts[-1]==(x0,y0)
        else:pts.append((x0,y0))
        pts.append((x1,y1))
    assert [pts[0],pts[-1]]==expected
    assert text.count(f'(net {index} "{net}")')==3
    print(net,'mm',round(sum(map(dist,pts,pts[1:])),3))
