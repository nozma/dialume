"""Compare the manufactured design source with the coordinates used in the visual sheet."""
from pathlib import Path
from collections import Counter
import re
from electronics import components
from rgb_board import window

for s in ('left','right'):
    text=Path(f'hardware/{s}/dialume.kicad_pcb').read_text()
    parts={p.ref:p for p in components(s)}
    physical={}
    lines=Counter(text.splitlines())
    for fp in text.split('(footprint "Dialume:')[1:]:
        ref=fp.split('(property "Reference" "')[1].split('"')[0]
        assert ref not in physical
        physical[ref]=fp
    for ref,p in parts.items():
        b=physical[ref]
        xy=tuple(float(x) for x in b.split('(at ')[1].split(')')[0].split())
        assert all(abs(a-b-25)<1e-6 for a,b in zip(xy,(p.x,p.y))),(s,ref,xy,p.x,p.y)
        if not ref.startswith('L'):continue
        assert b.startswith(p.value+'" (layer "B.Cu")')
        expected=[]
        window(p,expected,[])
        assert all(lines[l]==1 for l in expected),(s,ref)
        pads=[l for l in b.splitlines() if l.startswith('(pad "')]
        assert len(pads)==4
        for line,(n,net,u,v,w,h,*_) in zip(pads,p.pins):
            assert line.startswith(f'(pad "{n}" smd rect(at ')
            assert '(layers "B.Cu" "B.Paste" "B.Mask")' in line
            uvwh=tuple(map(float,re.search(r'\(at ([-.\d]+) ([-.\d]+)\)\(size ([.\d]+) ([.\d]+)\)',line).groups()))
            assert uvwh==(u,v,w,h)
            assert f'"{net}"' in line if net else f'unconnected-({ref}-DOUT-Pad2)' in line,(ref,net,line)
    print(s,'PCB coordinates',len(parts),'LED windows, pad coordinates, nets',sum(k.startswith('L') for k in parts))
