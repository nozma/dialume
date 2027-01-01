"""Reuse Dialume's local mesh generator and viewer without writing into the project."""
from pathlib import Path
import sys,textwrap
from base64 import b64encode
from electronics import root
from visual import pose,deskpose
from body import joined,shape,top
from clearance import module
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
    if g=='Base' or (g=='Cover' and c=='rail'):continue
    obj=m.copy().apply_transform(pose(int(ss=='right'),0)@deskpose()).apply_translation([0,0,-14.2])
    items3.append((ss,g,c,obj))
addmesh(joined(),'Base','case')
addmesh(top(),'Cover','rail')
palette.update(bridge='00BBA3',adapter='F2B030',bundle='CE6A37')
for i,s in enumerate(('left','right')):
    d=(147.8*i,0,0)
    addmesh(shape(s,2.5).translate(d),'Rigid','bridge')
    m,w=module(s)
    addmesh(m.translate(d),'Harness','adapter')
    addmesh(w.translate(d),'Harness','bundle')
export=textwrap.dedent(code[code.index('        data=[(side,g,palette'):code.index('        s=tm.load(\'work/Dialume.glb')]).replace('work/Dialume.glb','smooth.glb')
full=items3
items3=[t for t in full if t[1]!='Harness']
exec(export)
items3=full
exec(export.replace("Path('smooth.glb').write_bytes(","viewer_bytes=("))
src=(root/'scripts/view.html').read_text()
src=src.replace('RGB 38　組立モデル','Straight　0° 機構比較')
src=src[:src.index('<small>')]+'''<small>一体型　/　開き角 0°　/　一体型の上カバーと底ケース　/　中央接続は仮形状</small>'''+src[src.index('</small>')+8:]
src=src.replace("const layers={","const layers={Rigid:'接続基板 1枚',Harness:'小基板と配線スペース',")
src=src[:src.index('const presets=')]+"""
const presets=['俯瞰','上面','手前','背面','底面','接続基板 1枚','小基板＋配線','溝と支持部','中央のつなぎ目','上カバー','底ケース'];
for(const id of ['Rigid','Harness'])$(id).onchange=()=>{if($(id).checked)$(id==='Rigid'?'Harness':'Rigid').checked=false;draw()};
function preset(i){
 side='';yaw=[.25,0,0,Math.PI,0,.06,.06,0][i];
 pitch=[.92,Math.PI/2,.065,.08,-Math.PI/2,-1.32,-1.32,1.12][i];
 center=i<5?[2,4,5]:[2,-4,-31];size=i<5?323:108;dx=dy=0;
 for(let k in layers)$(k).checked=i<5?k!='Harness':i===7?['Rigid','Base','Screw','Insert'].includes(k):['Electronics','Pins','Spacer','Leads','Socket','Screw','RGB',i===5?'Rigid':'Harness'].includes(k);
 if(i>=8){size=i===8?105:320;center=i===8?[0,7,1]:[2,4,5];yaw=i===8?.35:.16;pitch=i===8?.84:1.12;for(let k in layers)$(k).checked=i===8?k!=='Harness':k===(i===9?'Cover':'Base')}
 document.querySelectorAll('nav button').forEach((v,j)=>v.classList.toggle('on',i===j));
 $('hint').textContent=i===5?'緑は薄い接続基板の占有範囲。左右の沈み込みが連動する可能性があります。':i===6?'黄は着脱アダプター、橙は配線用の空間。ケーブルの曲げ形状は未確定です。':i===7?'内側のねじと支持部を避けて、底ケースの壁に上から通す溝を配置。':'直線配置の検討用モデル　幅 289.8 mm　/　実物の嵌合は未確認';
 setTransparency(0); draw();
}
"""+src[src.index('presets.forEach'):]
src=src.replace('preset(detail?12:28);','preset(0);')
src=src.replace('GLB64',b64encode(viewer_bytes).decode()).replace('PNG64',b64encode(Path('render-work/smooth0-small.png').read_bytes()).decode())
Path('smooth.html').write_text(src)
for n in doc['nodes']:
    assert n['name'].split('_')[1]+":" in src
print('checked groups',len(doc['nodes']))
