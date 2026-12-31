from pathlib import Path
from base64 import b64encode
s=Path(__file__).with_name('view.html').read_text()
for key,name in [('GLB64','Dialume.glb'),('PNG64','views/angle-small.png')]:
 s=s.replace(key,b64encode(Path('work',name).read_bytes()).decode())
Path('work/Dialume.html').write_text(s)
Path('work/Dialume-thickness.html').write_text(s.replace('<html lang="ja">', '<html lang="ja" data-thickness>', 1))
