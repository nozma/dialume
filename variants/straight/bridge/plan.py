"""CAD plan of the proposed bridge, top-through view. Requires a Japanese typeface."""
from PIL import Image,ImageDraw,ImageFont
from electronics import components,cfg
from pcba_fit import dims
from visual import point3
from pathlib import Path
from math import pi,cos,sin
import os
def font(size,b=False):
    key='FONT_BOLD' if b else 'FONT_REGULAR'
    file=os.getenv(key)
    if not file:
        raise SystemExit("Specify Japanese fonts via FONT_REGULAR and FONT_BOLD")
    return ImageFont.truetype(file,size)
im=Image.new('RGB',(1700,1120),'#f5f7f9')
d=ImageDraw.Draw(im)
ink='#1d3446'
teal='#066e72'
def label(x,y,t,size=24,c=ink,b=False,anchor='lt'):
    d.text((x,y),t,fill=c,font=font(size,b),anchor=anchor)
def pad(x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),fill=c)
label(62,42,'DIALUME    /    STRAIGHT   0°',26,teal,True)
label(62,96,'一体型   奥側のケースと接続部',44,ink,True)
label(1635,129,'上面透視   ｜   上が USB 側',24,ink,False,'rs')
d.rounded_rectangle((42,174,1658,696),20,'#ffffff')
def pt(i,x,y):
    a,b,_=point3(i,0,x,y,-6)
    return (850+a*12.8,192-b*12.8)
def rect(i,x0,y0,x1,y1,c):
    d.polygon([pt(i,x,y) for x,y in ((x0,y0),(x0,y1),(x1,y1),(x1,y0))],fill=c)
def disk(i,x,y,r,c):
    pad(*pt(i,x,y),14*r,c)
col=['#eb7837','#097d76','#253e58','#905ca5']
for i,s in enumerate(['left','right']):
    x=cfg['trrs_x'][s]
    t=(127.6,-8.85)[i]
    f=(128.6,-9.85)[i]
    a,b=[(82,133),(-14.25,37)][i]
    rect(i,a,-2.8,b,32,'#b8c7ce')
    rect(i,a if not i else -3.15,0,124 if not i else b,31,'#dbeae9')
    for p in components(s):
        if p.x<a+2 or p.x>b-2 or p.y>29:continue
        if dims(p):
            w,h,z=dims(p)
            rect(i,p.x-w/2,p.y-h/2,p.x+w/2,p.y+h/2,'#bbd4d3')
    rect(i,f-5,16,f+5,23,'#fff4da')
    for y in [3,28]:
        disk(i,f,y,3.5,'#8299a6')
        disk(i,f,y,1.5,'#ebeff2')
    disk(i,t,12,2.5,'#daa448')
    disk(i,t,12,1.45,'#fff1cc')
    rect(i,x-2.45,.31,x+3.55,10.81,'#0e6664')
    for k in range(4):
        y=1.75+2.54*k
        disk(i,x+1.9,y,.8,'#f7c86d')
        disk(i,x+1.9,y,.375,'#382c28')
        disk(i,x-1.0,y,.64,'#fff5d9')
    label(*pt(i,x+(-5 if not i else 5),5.8),'L' if not i else 'R',30,ink,True,'mm')
for k,c in enumerate(col):
    p=[]
    for i,x in enumerate([100,22.2]):
        line=[pt(i,x-1,1.75+2.54*k),pt(i,x-1+(-1 if i else 1)*(2.8-.84*k),3.3+2.54*k),pt(i,x-1+(-1 if i else 1)*(2.8-.84*k),14),pt(i,x+(1 if not i else -1)*(1+k*.29),17.85+1.10*k),pt(i,(122,-3)[i],17.85+1.10*k),pt(i,(133,-14.25)[i],17.85+1.10*k)]
        p+=line if not i else line[::-1]
    d.line(p,fill=c,width=8,joint='curve')
label(850,670,'ケース側に幅 7 mm の溝    ｜    線は経路の模式図、端末の曲げは未確定',22,ink,False,'mm')
label(67,736,'共通メイン基板の追加穴',28,teal,True)
label(860,736,'4極を同じ番号で接続',28,teal,True)
for i in range(4):
    y=833+i*51
    pad(892,y,10,col[i])
    for x,t in zip([923,1030,1212,1400],[[str(i+1),'R2','TX5','RX5'],[str(i+1),'T','DATA','DATA'],[str(i+1),'S','GND','GND'],[str(i+1),'R1','RX5','TX5']][i]):
        label(x,y,t,24,ink,True,'lm')
for x,t in zip([923,1030,1212,1400],['奥から','J1','左','右']):label(x,790,t,19)
x0,y0=210,797
for k in [1.625,8.625]:pad(x0,y0+k*20,15,'#9babb3')
for x,y in [(-3.25,10.225),(-3.25,6.225),(-3.25,3.225),(3.25,11.325)]:
    d.rectangle((x0+x*20-25,y0+y*20-12,x0+x*20+25,y0+y*20+12),'#b0c2cb')
for k in range(4):
    y=y0+(1.75+2.54*k)*20
    pad(x0+38,y,16.5,teal)
    pad(x0+38,y,8.5,'white')
label(357,820,'青緑    追加する 4 極',23,teal,True)
label(357,870,'グレー    既存の J1 パッド・穴',22)
label(357,922,'穴径 0.85 mm    ピッチ 2.54 mm',22)
label(357,973,'分割型だけ J1 を実装',22)
label(860,1045,'一体型では左右とも J1 未実装。向き止めが必要。',22)
im.save('plan.png')
