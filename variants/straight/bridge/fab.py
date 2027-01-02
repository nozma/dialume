"""Build review CAM for the optional 0.8 mm unpopulated board only."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import re
from link import here,verify,A,B,ys

verify()
pcb=here/'link.kicad_pcb'
assert 'thickness 0.8' in pcb.read_text()
target=here/'gerber'
target.mkdir(exist_ok=True)
with TemporaryDirectory() as tmp:
    work=Path(tmp)
    def execute(*args):
        run(['kicad-cli','pcb',*args,str(pcb)],check=True)
    execute('drc','--exit-code-violations','-o',str(work/'drc'))
    execute('export','gerbers','--no-netlist','--no-x2','-l',
            'F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts','-o',tmp+'/')
    execute('export','drill','-o',tmp+'/')
    files={}
    for f in work.glob('link*'):
        if f.suffix not in ('.gtl','.gbl','.gts','.gbs','.gto','.gm1','.drl'):continue
        rows=[s for s in f.read_text().splitlines() if not any(k in s for k in
              ('TF.CreationDate','TF.ProjectId','Created by KiCad','; DRILL file'))]
        assert rows[-1] in ('M30','M02*')
        files[f.name]='\n'.join(rows)+'\n'
    assert len(files)==7
    drill,=[t for name,t in files.items() if name.endswith('.drl')]
    assert re.findall(r'^T\d+C([\d.]+)',drill,re.M)==['0.850']
    coords=re.findall(r'^X([\d.]+)Y(-?[\d.]+)',drill,re.M)
    assert sorted((float(x),float(y)) for x,y in coords)==sorted(
        (round(x-80,2),round(-y-22,2)) for x in (A,B) for y in ys)
    for name,content in files.items():(target/name).write_text(content)
