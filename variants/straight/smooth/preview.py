"""Reuse Dialume's local mesh generator and viewer without writing into the project."""
from pathlib import Path
import sys,textwrap
from base64 import b64encode
from electronics import root
from visual import pose,deskpose
from body import joined,shape,top

from ball_trial import desk
code=(root/'scripts/appearance.py').read_text().replace("out=root/'work'/'views'","out=Path('render-work')").replace("if p.ref=='J1':","if False:")
exec(code[:code.index("for name in sys.argv")])
name='top'
meshes=collections.defaultdict(list)
for s in ('left','right'):make(s,0)
baseitems=items3
items3=[]
def addmesh(m,g,col):
    v=desk(m).to_mesh()
    w=tm.Trimesh(v.vert_properties[:,:3],v.tri_verts)
    w.apply_translation([-133.275,-2.8,-14.2])
    items3.append(('both',g,col,w))
for ss,g,c,m in baseitems:
    if g=='Base' or (g=='Cover' and c=='lid'):continue
    obj=m.copy().apply_transform(pose(int(ss=='right'),0)@deskpose()).apply_translation([0,0,-14.2])
    items3.append((ss,g,c,obj))
addmesh(joined(),'Base','case')
addmesh(top(),'Cover','lid')
palette['bridge']='00BBA3'
addmesh(shape(),'Rigid','bridge')
export=textwrap.dedent(code[code.index('        data=[(side,g,palette'):code.index('        s=tm.load(\'work/Dialume.glb')]).replace('work/Dialume.glb','smooth.glb')
exec(export)
viewer_bytes=Path('smooth.glb').read_bytes()
src=(root/'scripts/view.html').read_text()
src=src.replace('前下がり 4°','前下がり 4°　/　一体型')
src=src[:src.index('<small>')]+'''<small>一体型　/　前下がり 4°　/　開き角 0°　/　全38キー南向きMXソケット　/　中央は4極の接続基板</small>'''+src[src.index('</small>')+8:]
src=src.replace("const layers={","const layers={Rigid:'接続基板 1枚',")
src=src[:src.index('const presets=')]+"""
const presets=['俯瞰','上面','手前','背面','底面','接続基板 1枚','接続部とマイコン','溝と支持部','中央のつなぎ目','上カバー','底ケース','右側面'];
function preset(i){
 side='';yaw=[.25,0,0,Math.PI,0,.06,.06,0][i];
 pitch=[.92,Math.PI/2,.065,.08,-Math.PI/2,-1.32,-1.32,1.12][i];
 center=i<5?[2,4,5]:[2,-4,-31];size=i<5?323:108;dx=dy=0;
 for(let k in layers)$(k).checked=i<5?true:i===7?['Rigid','Base','Screw','Insert'].includes(k):['Electronics','Pins','Spacer','Leads','Socket','Screw','RGB','Rigid',i===5?'':'MCU'].includes(k);
 if(i>=8){size=i===8?105:320;center=i===8?[0,7,1]:[2,4,5];yaw=i===8?.35:.16;pitch=i===8?.84:1.12;for(let k in layers)$(k).checked=i===8?true:k===(i===9?'Cover':'Base')}
 if(i===11){size=124;center=[0,4,-1];yaw=Math.PI/2;pitch=0;for(let k in layers)$(k).checked=true}
 document.querySelectorAll('nav button').forEach((v,j)=>v.classList.toggle('on',i===j));
 $('hint').textContent=i===5?'緑は薄い接続基板の占有範囲。左右の沈み込みが連動する可能性があります。':i===6?'緑は4極の接続基板とコンスルーの占有範囲。左右のマイコンとあわせて表示。':i===7?'内側のねじと支持部を避けて、底ケースの壁に上から通す溝を配置。':'直線配置の検討用モデル　幅 289.8 mm　/　実物の嵌合は未確認';
 setTransparency(0); draw();
}
"""+src[src.index('presets.forEach'):]
src=src.replace('<html lang="ja">','<html lang="ja" data-thickness>')
src=src.replace('GLB64',b64encode(viewer_bytes).decode()).replace('PNG64',b64encode(Path('render-work/smooth0-small.png').read_bytes()).decode())
Path('smooth.html').write_text(src)
for n in doc['nodes']:
    assert n['name'].split('_')[1]+":" in src
print('checked groups',len(doc['nodes']))
