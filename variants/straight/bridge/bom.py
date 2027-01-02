"""Separate hand assembly for the straight case with identical PCBA."""
from link import here,review,A,B
import csv
with (review/'prototype-bom.csv').open(encoding='utf-8-sig') as f:
    rows=[r for r in csv.reader(f) if r[1] not in ('STRAIGHT','PJ320D','TRRS 4極ストレート')]
for row in rows:
    if row[1]=='ケース上下・前縁':
        row[2]='1組'
        row[-1]='一体型上下または分割印刷上下＋接合キー。前縁は左右1個ずつ。'
rows.extend([['接続','XB-3-2.5-4P',2,'JB1','JB1','','橋側だけにはんだ付け。J1は左右とも実装しない'],
             ['接続','link PCB 0.8 mm',1,'','','',f'端子中心間{B-A:.2f} mm。表面のTOP表示を主基板側へ']])
with (here/'straight-bom.csv').open('w',encoding='utf-8-sig',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows(rows)
