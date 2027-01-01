"""Read current schematic exports in a scratch directory. No writes to project."""
from electronics import root
import os,subprocess,tempfile,shutil
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    Path('work').mkdir()
    for side in ('left','right','sensor'):
        a=Path('hardware')/side
        a.mkdir(parents=True)
        for f in ('parts.csv','dialume.kicad_pcb','dialume.kicad_sch'):
            shutil.copyfile(root/a/f,a/f)
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',f'work/{side}.xml',str(a/'dialume.kicad_sch')],check=True)
    code=(root/'scripts/check_link.py').read_text()
    exec(code)
    for s in sides:
        for idx,k in enumerate(('R2','T','S','R1'),1):
            pins[s,'JB',idx]=pins[s,'J1',k]
    assert [pins['left','JB',k][1] for k in range(1,5)]==['TX5','DATA','GND','RX5']
    assert [pins['right','JB',k][1] for k in range(1,5)]==['RX5','DATA','GND','TX5']
    exec(code[code.index('count=0'):].replace("('T','R1','R2','S')","(1,2,3,4)").replace("'J1'","'JB'"))
