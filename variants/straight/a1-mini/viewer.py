"""Local assembly and exploded views. Geometry is from the split solids."""
from split import *
from electronics import root
from base64 import b64encode
import collections,textwrap
items3=[]
palette={'tray':'455c70','lid':'688699','keypiece':'fa941c'}
for name,m in zip(('tray','cover'),assembly()):
    a,b,keys=pair(name,m)
    for obj,side in [(a,'left'),(b,'right')]+[(k,'key') for k in keys]:
        t=mesh(desk(obj) if name=='cover' else obj).apply_translation((-C,0,-14))
        g='Base' if name=='tray' else 'Cover'
        color='tray' if name=='tray' else 'lid'
        items3.append((side,g if side!='key' else g+'Key',color if side!='key' else 'keypiece',t))
code=(root/'scripts/appearance.py').read_text()
export=textwrap.dedent(code[code.index('        data=[(side,g,palette'):code.index('        s=tm.load(\'work/Dialume.glb')]).replace("Path('work/Dialume.glb').write_bytes(","viewer_bytes=(")
exec(export)
src=(root/'scripts/view.html').read_text()
src=src.replace('RGB 38　組立モデル','Straight / A1 mini')
src=src[:src.index('<small>')]+'''<small>一体型　/　A1 mini 分割造形　/　橙色は位置合わせ片</small>'''+src[src.index('</small>')+8:]
src=src[:src.index('外観確認用')]+'''接合部の検討用　実物の嵌合と接着強度は未確認'''+src[src.index('</span></footer>'):]
src=src[:src.index('const layers=')]+"""const layers={Cover:'上カバー',CoverKey:'上カバー用の片',Base:'底ケース',BaseKey:'底ケース用の片'};
"""+src[src.index('for(let [k,v] of Object.entries(layers)'):]
src=src.replace('<div id="shellControls"', '''<label>分解 <input id="gap" type="range" min="0" max="100" value="100" aria-label="左右の間隔"></label><div id="shellControls"''')
src=src.replace('    if(!depthOnly)g.uniform3fv(tint,x.rgb);',"""    const amt=$('gap').valueAsNumber*.01,dir=x.side==='key'?0:x.side==='left'?-1:1;
    const y=x.group.startsWith('Cover')?-1:1;
    g.uniform3fv(g.getUniformLocation(g.getParameter(g.CURRENT_PROGRAM),'center'),[center[0]-dir*18*amt,center[1],center[2]-(spread?y*60*amt:0)]);
    if(!depthOnly)g.uniform3fv(tint,x.rgb);""")
src=src[:src.index('const presets=')]+"""
let spread=false;
$('gap').oninput=draw;
const presets=['分解図','接合後','上カバー','底ケース','上の接合部','下の接合部','内部透視'];
function preset(i){
 side='';spread=i===0;yaw=[.06,.31,.21,.18,.72,.72,.32][i];
 pitch=[1.22,.86,1.13,1.07,.52,.58,1.07][i];
 center=[2,0,1];size=[456,323,362,362,145,150,123][i];dx=dy=0;
 $('gap').value=(i===1||i===6)?0:100;
 for(let k in layers)$(k).checked=i===2||i===4?k.startsWith('Cover'):i===3||i===5?k.startsWith('Base'):true;
 document.querySelectorAll('nav button').forEach((v,j)=>v.classList.toggle('on',i===j));
 $('hint').textContent=i===0?'上カバーと底ケースをそれぞれ接着し、上下はねじで固定します。':i===1?'横幅 289.8 mm　分解スライダーで接合部を確認できます。':i===6?'橙の位置合わせ片は左右の内側に収まります。':i%2===0?'上カバー用 8 × 4.8 × 1.6 mm　平らな面を下に向けます。':'底ケース用 10 × 6 × 4 mm　平らな面を下に向けます。';
 setTransparency(i===6?75:0);
}
"""+src[src.index('presets.forEach'):]
src=src.replace('preset(detail?12:28);','preset(0);')
src=src.replace('GLB64',b64encode(viewer_bytes).decode()).replace('PNG64',b64encode(Path('assembly-small.png').read_bytes()).decode())
Path('A1-mini.html').write_text(src)
assert len(doc['nodes'])==6
