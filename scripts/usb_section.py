"""Dimensioned sections at the USB centreline. Uses the split tray and grip solids."""
from usb_access import root,box,read,desk,location,collar,USB_Z
from mcu_fit import boxes
from electronics import edge
from PIL import Image,ImageDraw,ImageFont
import os
ink='#173349'
teal='#177976'
orange='#be531e'
bg='#f3f6f7'
im=Image.new('RGB',(1650,1010),bg)
d=ImageDraw.Draw(im)
def label(x,y,t,size=24,c=ink,anchor='lm'):
    d.text((x,y),t,font=ImageFont.truetype(os.environ['JP_FONT'],size),anchor=anchor,fill=c)
label(74,63,'Dialume    /    USB-C の挿抜',38)
label(1574,65,'取付位置での断面　・　単位 mm',24,ink,'rm')
for i,s in enumerate(('left','right')):
    x,end=location(s)
    face=end-1.35
    dy=315+i*405
    def X(y):return 920-22*y
    def Z(z):return dy-20*(z-USB_Z)
    def side(obj,c):
        for poly in obj.rotate((0,-90,0)).slice(x).to_polygons():
            d.polygon([(X(-b),Z(-a)) for a,b in poly],fill=c)
    def rect(a,b,z,h,c):
        d.rectangle([X(b),Z(z+h),X(a),Z(z)],fill=c)
    label(76,dy-150,['左手','右手'][i],32)
    rect(min(y for _,y in edge(s)),26,-1.6,1.6,'#74928a')
    side(desk(read(s,'tray'),True)^box(x,8,-18,1,39,18),'#30475e')
    for name,col,u,v,z,w,t,h in boxes(s):
        if name in ('MCU','USB') and col in ('spark','metal'):
            if abs(x-u)<w/2:rect(v-t/2,min(v+t/2,26),z,h,'#a75455' if col=='spark' else '#608caa')
    if i==0:
        rect(face-16,face,USB_Z-3,6,'#4c9f99')
        rect(-29,face-16,USB_Z-2,4,'#90c8c4')
        side(collar().translate((x,-face,USB_Z)),orange)
        # Side ribs and cheeks projected to show the two lateral supports.
        for poly in collar().rotate((0,-90,0)).slice(7).to_polygons():
            d.line([(X(face-b),Z(USB_Z-a)) for a,b in [*poly,poly[0]]],fill=orange,width=6)
        label(76,dy,'16 mm の例',24,teal)
        label(76,dy+44,'後付けグリップ',24,orange)
        label(1435,dy+117,'外に 15.75 mm',23,orange,'rm')
    else:
        rect(-28,face,USB_Z-4.35,8.7,teal)
        label(76,dy-10,'外径 8.7 の',24,teal)
        label(76,dy+25,'通過範囲',24,teal)
        label(1328,dy,'円筒モデル',24,'white','mm')
    for v in [face,-2.8]:
        for a in range(-190,178,11):
            d.line((X(v),dy+a,X(v),dy+a+5),fill=ink,width=2)
    y=dy-191
    d.line((X(face),y,X(-2.8),y),fill=ink,width=2)
    label((X(face)+X(-2.8))/2,y-20,f'{face+2.8:.2f}',25,ink,'mm')
    label(X(-2.8)+15,y,'ケース外面',21)
    label(X(face)-14,y,'端子先端',21,ink,'rm')
label(74,947,'外側が右。左手のオレンジは側面の投影。右手は通路の確認用で、特定のアダプタ形状を示すものではありません。',23)
im.save(root/'images/usb-access.png')
