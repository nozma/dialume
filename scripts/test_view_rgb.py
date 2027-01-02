import re,json,struct,base64,subprocess
from pathlib import Path
from collections import Counter
page=Path('preview/Dialume-Rev1E2.html').read_text()
s=page.split('<script>')[1].split('</script>')[0]
subprocess.run(['node','--check'],input=s,text=True,check=True)
b=base64.b64decode(re.search(r"atob\('([^']+)'\)",s)[1])
assert b==Path('preview/Dialume-Rev1E2.glb').read_bytes()
doc=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
groups=set()
for node in doc['nodes']:
    side,group,c=node['name'].split('_')
    groups.add(group)
    if group=='RGB':
        acc=doc['accessors'][doc['meshes'][node['mesh']]['primitives'][0]['indices']]
        print(side,c,acc['count']//3)
        if c=='F2ECDC':assert acc['count']==36*(20 if side=='left' else 18)
assert {'RGB','Switches','Guide'}<=groups
assert all(k+':' in s.split('const layers={')[1].split('};')[0] for k in groups)
js="const c={clientHeight:600,clientWidth:960},document={querySelectorAll(){return []}},state={},$=k=>state[k]??={},draw=()=>{};let side,yaw,pitch,center,size,dx,dy;\n"
js+=s[s.index('const layers='):s.index(';',s.index('const layers='))+1]+'\n'+s[s.index('const presets='):s.index('presets.forEach')]
js+="""
if(presets.length!==32)throw Error('view count');
for(let i=0;i<presets.length;i++){
  preset(i);
  if(!Number.isFinite(size+yaw+pitch+center[0]))throw Error(i);
  if(i>=28 && i<=29 && (!state.RGB.checked||side||!state.Electronics.checked||state.Caps.checked||state.Switches.checked))throw Error(i)
}
console.log("32 preview presets OK")
"""
subprocess.run(['node'],input=js,text=True,check=True)
