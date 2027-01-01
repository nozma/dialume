"""Local slicing check only. No hardware actions, no published machine files."""
import os,subprocess,sys,tempfile,re,json
from pathlib import Path
import zipfile
root=Path(__file__).resolve().parent
exe=Path(os.environ['BAMBU_CLI'])
config=Path(os.environ['BAMBU_BBL'])
def load(k,name):
    v=json.loads((config/k/(name+'.json')).read_text())
    return {**(load(k,v.pop('inherits')) if 'inherits' in v else {}),**v}
def check(name):
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        machine=load('machine','Bambu Lab A1 mini 0.4 nozzle')
        mat=load('filament','Bambu PLA Basic @BBL A1M')
        proc=load('process','0.20mm Standard @BBL A1M')
        case=name.startswith(('tray-','cover-'))
        proc.update(enable_support=str(int(case)),support_type='normal(auto)',support_on_build_plate_only='1',brim_type='outer_only' if case else 'no_brim',brim_width='5',wall_loops='3')
        assert machine['printable_area']==['0x0','180x0','180x180','0x180']
        for file,obj in [('printer',machine),('process',proc),('material',mat)]:
            (t/(file+'.json')).write_text(json.dumps(obj))
        cmd=[str(exe),'--datadir',str(t/'local'),'--load-settings','printer.json;process.json','--load-filaments','material.json','--arrange','1','--orient','0','--slice','0','--outputdir',str(t),'--export-3mf','check.3mf',str(root/'STL'/(name+'.stl'))]
        result=subprocess.run(cmd,cwd=t,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=150)
        txt=result.stdout.decode(errors='replace').replace(str(t),'.').replace(str(root),'.')
        print(name,result.returncode,flush=True)
        if result.returncode or not (t/'check.3mf').exists():
            return False
        with zipfile.ZipFile(t/'check.3mf') as z:
            n=next(k for k in z.namelist() if k.endswith('.gcode'))
            g=z.read(n).decode(errors='ignore')
            for term in ['total layer number','printer_model','printer_settings_id','enable_support','brim_type','support_on_build_plate_only','model printing time','total filament weight']:
                print(next((v[:128] for v in g.splitlines() if v.startswith('; '+term+' ')),''),end=' ')
            print('support moves',g.count('; FEATURE: Support'),flush=True)
            assert 'A1 mini' in g
            assert 'Bambu PLA Basic' in g

        return True
if __name__=='__main__':
    for name in sys.argv[1:]:
        if not check(name):sys.exit(1)
