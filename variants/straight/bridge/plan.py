"""Front-side projection, in main PCB coordinates, from the production bridge outline."""
from PIL import Image, ImageDraw, ImageFont
from link import outline,A,B,ys,names,here
im=Image.new('RGB',(1440,750),'#f3f6f8')
d=ImageDraw.Draw(im)
def label(x,y,t,n=24,c='#163343',anchor='lm'):
    d.text((x,y),t,font=ImageFont.load_default(size=n),fill=c,anchor=anchor)
def xy(p):return (720+32*(p[0]-(A+B)/2),390+32*(p[1]-18))
label(74,57,'DIALUME   /   STRAIGHT     +     MX',32)
label(74,112,'JB1    /    Switch side up     /     USB edge at top     /     TOP silk toward main boards',23)
d.polygon([xy(p) for p in outline],fill='#16545a')
for x in [A,B]:
    for y in ys:
        u,v=xy((x,y))
        d.ellipse((u-24,v-24,u+24,v+24),fill='#dfb664')
        d.ellipse((u-13.6,v-13.6,u+13.6,v+13.6),fill='#f3f6f8')
for i,y in enumerate(ys,1):
    x1,v=xy((A,y));x2,_=xy((B,y))
    label(x1-102,v,str(i),26)
    label(x2+90,v,str(i),26)
    d.line((x1+29,v,x2-29,v),fill='#94b9b8',width=2)
    d.rounded_rectangle((615,v-23,825,v+23),radius=10,fill='#233846')
    label(720,v,names[i-1],24,'white','mm')
label(720,177,f'{B-A:.2f} mm between rows',25,anchor='mm')
label(74,636,'L   122.25, 14.00 mm',25)
label(1366,636,'R   4.80, 14.00 mm',25,anchor='rm')
label(74,689,'XB-3-2.5-4P   x 2    /    Pitch 2.54 mm    /    PTH 0.85 mm    /    PCB 0.80 mm    /    Net map only',22)
im.save(here/'plan.png')
