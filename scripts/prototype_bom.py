"""Roll up one complete keyboard. Exclude pads/holes; preserve DNP and package names."""
import csv
from collections import defaultdict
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

notes={'1N4148W':'右 D92 を含む','PESD3V3L1BA':'D91 双方向 SOD323、DATA–GND','OPEN-power':'JP1 電源、裏面はんだジャンパ、初期開放、購入不要',
       'OPEN-signal':'JP2 通信、裏面はんだジャンパ、初期開放、購入不要',**{f'MX-HS-{a}':f'HanElectricity C41430893 ソケット、上面図で反時計回り{a}°' for a in (0,90,180)},
       'FH12-6S-0.5SH':'(55) 下接点。4個ともPCBA',
       'DNP-0R-0805':'右 R20 未実装・短絡禁止','PMW3610DM-SUDU':'手はんだ。LM18-LSIとセットの場合はレンズを重複購入しない',
       '10u-0805':'子基板 C4 VCP、X7R ±10%、6.3～16 V、例 GRM21BR71A106KA73L',
       '3u3-0805':'子基板 C7 VDD、16 V、0805B335K160NT、実効容量とESR確認',
       '100n-0402':'子基板、X7R ±10%、16 V、CL05B104KO5NNNC',
       '10n-0402':'子基板、X7R ±10%、16 V、例 GRM155R71C103KA01D',
       '1u-0402':'子基板 C8、CL05A105KA5NQNC、25 V X5R ±10%',
       '210k-0805':'±1%以内、右 U7 の電流制限抵抗',
       'STRAIGHT':'JB1 位置のみ。分割時は未実装。一体時はJ1と排他。接続基板別途','PJ320D':'分割時のみ両側とも表面、手実装','DEV-18288':'SparkFun Pro Micro RP2040 16 MB。RAW・F1・D2 と現物の版を照合',
       'SN74LVC138APWR':'U12 TSSOP-16'}
extra=[
('基板','左右の主基板','各1','RGB 38灯・全キー交換式・左右専用'),('基板','共通子基板 1F',2,'1.8 V 専用'),
('機構','平板 1.50 mm',2,'左・右 各1'),('機構','ケース上下・前縁','各2','左右各1組'),
('機構','GLP3 ソケット用ガイド',2,'左3キー分・右2キー分。各側1枚'),
('機構','ガイド固定用絶縁両面テープ',1,'厚み0.10 mm。組付け上面の高さ2.50 mmを確認'),
('接続','12P コンスルー 3.5 mm',4,'U1 は XB-3-3.5-12P。主基板はØ0.85 mm丸穴・板厚1.60 mm、納品後に嵌合と全端子を検査'),
('接続','JP14ポリイミド粘着フィルム',2,'10 × 5 mm、粘着層込み0.06 mm以下'),
('接続','TRRS 4極ストレート',1,'極性と抵抗を確認'),('接続','USB-C データケーブル',1,'PC接続は片側のみ。幅14 × 厚さ6 mm以下、つまみ長26 mm推奨'),
('操作','Gateron Low Profile 3.0',5,'Grey Heron KS-33BHB10B050NW-G13、低背キャップ'),('操作','MX スイッチ',33,'標準例。5ピン無加工。左SW12・13はFFCの圧迫と端子の浮きがないこと'),('操作','1U キャップ MX',33,''),('操作','1U キャップ GLP3',5,'低背・干渉確認'),
('操作','EC12 ノブ',2,'外径15.2 mm以下'),('光学','LM18-LSI',2,'IC とのセットの場合は重複購入不要'),
('光学','05-06-D-0050-A-4-06-4-G',2,'GCT 6極 0.5 mm 異面 50 mm、左49.5～50.5／右48.5～51.5 mm。両端露出3.5以上、補強4.5～6.0 mm（右主基板側のみ7.5 mmまで）、端末寸法と全線導通を確認'),
('光学','球 25 mm／34 mm','各1','左25／右34'),('光学','DDL-415ZZ',6,''),
('光学','軸ピン Ø1.5 × 6 mm',6,''),('光学','絶縁固定材・抜け止めテープ',1,'固定後の総厚0.10 mm基準'),
('表示','XIAO IPS nRF52840 Plus',1,'100004242、標準は給電停止'),
('表示','6604P-40G-121',1,'40極から6極切り出し。Ø0.65側のみ実装前に2.00 mmに短縮。Ø0.47側は加工しない'),
('表示','6604S-40',1,'40極から6極切り出し。右主基板J3に表から実装。自然嵌合時の高さを実測'),
('表示','J3用耐熱絶縁板','0～1','完成厚は実測板間距離から嵌合高さを引く。0～0.80 mm'),('表示','別体樹脂座＋切欠きリング',2,'厚さ0.20 mmのリング'),
('表示','黄銅 M2 両めねじ 3.5 mm',2,'外径4 mm以下'),('表示','M2 × 3 低頭',2,'FX-0230E'),
('表示','M2 × 3.5 小径なべ',2,'SNZ3S-M2-3.5 相当'),('表示','絶縁ワッシャー 0.30／0.20 mm','各2','柱の上／上側ねじ下'),
('補強','黄銅 M2 両めねじ 3.5 mm',2,'外径4 mm以下'),('補強','M2 × 3 低頭',2,'FX-0230E'),
('補強','M2 × 3 小径なべ',2,'SNZ3S-M2-3 相当'),('固定','Tadpole D3.0 80A',12,'片側6個'),
('固定','M2.5 × 16',12,'平座面、頭径5 mm以下・高さ2.1 mm以下、座金なし'),('固定','M2.5 インサート',12,'熱圧入用黄銅、外径3.5、長さ3 mm。下穴径3.3、深さ3.65 mm'),
('固定','前縁接着材・滑り止め・必要に応じ絶縁フィルム',1,'一式')]
for angle in (0,90,180):
    notes['SK6812MINI-EA-'+str(angle)]=f'OPSCO、上面視で基準から反時計回り{angle}°。1番VDDは基準姿勢で左上。CPL候補{(180-angle)%360}°'
with (hardware/'catalog.csv').open(encoding='utf-8-sig') as source:
    catalog={row['value']:row for row in csv.DictReader(source)}
assert not set(catalog)-set(items)
rows=[]
for name,(l,r,s) in sorted(items.items()):
    qty=0 if name.startswith(('DNP','OPEN-')) else len(l)+len(r)+2*len(s)
    note=notes.get(name,'')
    if name in catalog:
        entry=catalog[name]
        status='主基板裏面・子基板表面PCBA候補' if s and (l or r) else '表面PCBA候補' if s else '裏面PCBA候補'
        if not note:note=entry['note']
        note=' / '.join([status,entry['mpn'],entry['code'],note])
    rows.append(['基板部品',name,qty,' '.join(l),' '.join(r),' '.join(s),note])
qty={r[1]:r[2] for r in rows}
assert sum(q for k,q in qty.items() if k.startswith('SK6812MINI-EA-'))==38
assert qty['OPEN-power']==qty['OPEN-signal']==0
assert qty['DEV-18288']==qty['SN74LVC138APWR']==2
assert qty['MX-HS-0']==38
assert [qty[k] for k in ('1N4148W','1N4148W-90','FH12-6S-0.5SH','PMW3610DM-SUDU','DNP-0R-0805')]==[39,2,4,2,0]
assert all(qty[k]==2 for k in ('TPS631000DRLR','LM66100DCKR-90','DFE252012P-1R0M=P2','6TPE330MAP','82k-0805','130k-0603','15k-0603'))
assert qty['22uF-V-0805']==6 and qty['210k-0805']==1
with (hardware/'prototype-bom.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['区分','部品','左右合計必要数','左 Ref','右 Ref','子基板1枚のRef（2枚分を合計）','注意'])
    writer.writerows(rows)
    writer.writerows([group,name,count,'','','',note] for group,name,count,note in extra)
