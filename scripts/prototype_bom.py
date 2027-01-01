"""Roll up one complete keyboard. Exclude pads/holes; preserve DNP and package names."""
import csv
from collections import defaultdict
from math import ceil
from pathlib import Path

root=Path(__file__).resolve().parents[1]
hardware=root/'hardware'
sides=('left','right','sensor')
items=defaultdict(lambda:[[],[],[]])
for i,side in enumerate(sides):
    with (hardware/side/'parts.csv').open() as stream:
        for row in csv.DictReader(stream):
            ref=row['Reference']
            if ref.startswith(('TP','H')) or ref=='J3':
                continue
            value=row['Value']
            if value.startswith('DNP'):
                assert (side,ref)==('right','R20')
            items[value][i].append(ref)

notes={'1N4148':'右 D92 を含む','OPEN-power':'JP1 2P とシャント、初期開放',
       'OPEN-signal':'JP2 2P とシャント、初期開放','MX-1U':'左 SW12・右 SW14 は 3 ピン',
       'GLP3':'Gateron Low Profile 3.0','FH12-6S-0.5SH':'(55) 候補、接点面を確認',
       'DNP-0R-0805':'右 R20 未実装・短絡禁止','PMW3610DM-SUDU':'レンズと組で計上',
       '10u-0805':'子基板 C4 VCP、X7R ±10%、6.3～16 V、例 GRM21BR71A106KA73L',
       '3u3-0805':'子基板 C7 VDD、16 V、例 GCM21BR71C335KA73K、実効容量とESR確認',
       '100n-0402':'子基板、X7R ±10%、16 V、例 CC0402KRX7R7BB104',
       '10n-0402':'子基板、X7R ±10%、16 V、例 GRM155R71C103KA01D',
       '1u-0402':'子基板 C8、例 GRM155R61A105KE15D',
       '210k-0805':'±1%以内、左右 U2・右 U7 の電流制限抵抗',
       'PJ320D':'両側とも裏面','DEV-18288':'SparkFun Pro Micro RP2040 16 MB。RAW・F1・D2 と現物の版を照合',
       'Qwiic-rows':'秋月115885 SH相当4極150 mmを加工。3V3 は絶縁し、GND・SDA・SCL のみ実装'}
extra=[
('基板','左右の主基板','各1','左1G／右1G'),('基板','共通子基板 1D',2,'1.8 V 専用'),
('機構','平板 1.50 mm',2,'左・右 各1'),('機構','ケース上下・前縁','各2','左右各1組'),
('接続','12P コンスルー 2.5 mm',4,'主基板はØ0.85 mm丸穴・板厚1.60 mm、納品後に嵌合と全端子を検査'),
('接続','JP14ポリイミド粘着フィルム',2,'10 × 5 mm、粘着層込み0.06 mm以下。Qwiic余線は別途絶縁'),
('接続','TRRS 4極ストレート',1,'極性と抵抗を確認'),('接続','USB-C データケーブル',1,'PC接続は片側のみ'),
('操作','1U キャップ MX',33,''),('操作','1U キャップ GLP3',5,'低背・干渉確認'),
('操作','EC12 ノブ',2,'外径15.2 mm以下'),('光学','LM18-LSI',2,'IC とのセットの場合は重複購入不要'),
('光学','05-06-D-0050-A-4-06-4-G',2,'GCT 6極 0.5 mm 異面 50 mm、左49.5～50.5／右48.5～51.5 mm。両端露出3.5以上、補強4.5～7.5 mm、端末寸法と全線導通を確認'),
('光学','球 25 mm／34 mm','各1','左25／右34'),('光学','DDL-415ZZ',6,''),
('光学','軸ピン Ø1.5 × 6 mm',6,''),('光学','絶縁固定材・抜け止めテープ',1,'固定後の総厚0.10 mm基準'),
('表示','XIAO IPS nRF52840 Plus',1,'100004242、標準は給電停止'),
('表示','6604P-40G-121',1,'40極から6極切り出し。Ø0.65側のみ実装前に2.00 mmに短縮。Ø0.47側は加工しない'),
('表示','6604S-40',1,'40極から6極切り出し。右主基板J3に実装。自然嵌合時の高さを実測'),
('表示','J3用耐熱絶縁板','0～1','完成厚は実測板間距離から嵌合高さを引く。0～0.80 mm'),('表示','別体樹脂座＋切欠きリング',2,'厚さ0.20 mmのリング'),
('表示','黄銅 M2 両めねじ 3.5 mm',2,'外径4 mm以下'),('表示','M2 × 3 低頭',2,'FX-0230E'),
('表示','M2 × 3.5 小径なべ',2,'SNZ3S-M2-3.5 相当'),('表示','絶縁ワッシャー 0.30／0.20 mm','各2','柱の上／上側ねじ下'),
('補強','黄銅 M2 両めねじ 3.5 mm',2,'外径4 mm以下'),('補強','M2 × 3 低頭',2,'FX-0230E'),
('補強','M2 × 3 小径なべ',2,'SNZ3S-M2-3 相当'),('固定','Tadpole D3.0 80A',12,'片側6個'),
('固定','M2.5 × 16',12,'頭径5、高さ2.1 mm以下'),('固定','M2.5 インサート',12,'外径3.5、長さ3 mm'),
('固定','前縁接着材・滑り止め・必要に応じ絶縁フィルム',1,'一式')]
rows=[]
for name,(l,r,s) in sorted(items.items()):
    qty=0 if name.startswith('DNP') else len(l)+len(r)+2*len(s)
    rows.append(['基板部品',name,qty,' '.join(l),' '.join(r),' '.join(s),notes.get(name,'')])
qty={r[1]:r[2] for r in rows}
assert qty['DEV-18288']==qty['Qwiic-rows']==2
assert [qty[k] for k in ('MX-1U','GLP3','1N4148','FH12-6S-0.5SH','PMW3610DM-SUDU','DNP-0R-0805')]==[33,5,41,4,2,0]
with (hardware/'prototype-bom.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['区分','部品','左右合計必要数','左 Ref','右 Ref','子基板1枚のRef（2枚分を合計）','注意'])
    writer.writerows(rows)
    writer.writerows([group,name,count,'','','',note] for group,name,count,note in extra)

# Read editable assumptions separately. A reference price does not establish availability.
totals=[0,0]
allowance=[0,0]
with (hardware/'prototype-cost.csv').open(encoding='utf-8-sig') as stream:
    for r in csv.DictReader(stream):
        n=ceil(int(r['必要数'])/int(r['販売単位']))
        cost=[n*int(r[key]) for key in ('単位下限円','単位上限円')]
        assert 0<=cost[0]<=cost[1]
        totals=[a+b for a,b in zip(totals,cost)]
        if r['種別']=='仮予算':
            allowance=[a+b for a,b in zip(allowance,cost)]
        print(r['費目'],*cost)
print('Reference JPY',*(a-b for a,b in zip(totals,allowance)))
print('Allowance JPY',*allowance)
print('Estimated JPY',*totals)
