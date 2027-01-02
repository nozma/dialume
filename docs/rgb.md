# Dialume RGB 38　電源と実装

左20キー、右18キー。MX 33個とGateron LP 3.0 5個は全て交換式。エンコーダーの押下2点には照明を付けない。主基板各1枚、共通センサー基板 Rev.1F 2枚。部品の現物確認、外観の承認、工場の受理、実機での評価はいずれも未完了。購入・製造・通電の指示には使わないこと。

## 図と組み立て

- [3D ビューア](../preview/Dialume-Rev1E2.html) で上下の実装面を確認する。発光位置の表示から光量や透過率は判定できない。
- SparkFun DEV-18288は裏に12Pコンスルー2列で取り付ける。補助ケーブル不要。両側ともGP4/5/22でU12 SN74LVC138APWRを選択し、GP26/27/28で読み取る。物理8行3列、論理4行6列ずつ。右D92は物理R6/C2。旧基板・旧ファームウェアと混用しない。
- 全 38 個に HanElectricity C41430893（左 20、右 18）を使用し、裏面 PCBA に含める。軸は全て南向きで、軸穴へソケットの凹側を向ける。左 SW12・SW13 も一般的な 5 ピン MX を無加工で取り付ける想定。右 SW14 を含め、5 ピンの適合は[寸法と試験条件](closure.md)で判断する。ダイオード C81598 は左 22、右 19 個。帯はシルク短線側（K）。
- 全キーの中央穴は Ø5.00、位置決め穴は X±5.08 に Ø1.70、ソケットの穴は Ø3.00 mm。通常 MX の位置はプレートと位置決め脚で確認。親指は [Gateron Grey Heron KS-33BHB10B050NW-G13](https://www.gateron.com/u_file/2506/10/file/GATERONKS-33LowProfile30GreyHeronSwitch-KS-33BHB10B050NW-G13.pdf#page=8) と専用ガイドを組み合わせる。
- 親指の左右ガイドは14.00 mm角、爪が掛かる厚み1.20 mm、下面逃げ15.30 mm角。PCB上に厚み0.10 mmの絶縁両面テープで固定し、上面高さ2.50 mmを狙う。ガイドSTLは組付座標。14 mm開口面を下にして造形する候補。初層の広がり、爪の掛かり、反発、キャップを抜いたときに浮かないかを最初の1個で確認。前縁トリムとは固定を分ける。
- 親指外端の左SW20・右SW16は厚さ0.8 mmのプラー先端が平板に当たる。カバーを外し、先端厚0.3 mm程度の工具を使うか、無理をせず平板を分離して交換。交換時はソケット裏を支え、爪を解放して垂直に抜き差しする。左SW17はキーキャップの裾とハウジングの底打ちを試す。キャップや部品は仮形状。
- センサーは異面接点 FFC で接続。[両側の補強板と長さ](closure.md)を選別する。J2 は全て工場実装、PMW3610 は手実装。
- 組み立て開始時はJP1・JP2を開放し、R20は未実装、短絡禁止。片側USBのみ、通電中のTRRS抜き差し禁止。左右電源・通信、スイッチ、センサー、起動と復帰の順に段階確認する。表示は電源・電圧・電流・逆給電の確認まで給電しない。4.55 Vは比較目標であり保証下限ではない。

## 常用の設定例

[SK6812MINI-EA（C5378731）](https://jlcpcb.com/partdetail/OPSCOOptoelectronics-SK6812MINIEA/C5378731) を裏面から反転実装する。[メーカー資料 p.4–5](https://atta.szlcsc.com/upload/public/pdf/source/20260416/06649CDD3352A94368C5FAB79FAACA32.pdf#page=4) の発光面から見て 1 VDD、2 DOUT、3 GND、4 DIN。開口とランド、部品ごとの回転は [製造照合表](../manufacturing/README.md) と [調達条件](sourcing.md) を参照。基板の短線は LED では VDD と DOUT の側、ダイオードではカソードを表す。

GP20 → U14 SN74LVC1T45 → 470 Ω → 各側の先頭 DIN。各灯に 100 nF。GP29 → U13、47 kΩ で初期オフ。電源構成と測定点は [電源](power.md)。表示を載せる場合も **標準版では R20 未実装**。評価版でのみ [表示の段階試験](display.md#給電と試作前の判定) を行う。

[Vial-QMK](firmware.md) は初期消灯。打鍵反応から試す。制限は電流センサーを使わず、送信直前の 8 bit PWM 値で行う。少数点灯時の各原色の上限は赤 103・緑 54・青 75。Keyball の V125 相当を目安にした[光度比較](../studies/rgb-ea/target125/README.md)。CIE 補正を重ねない。混色は各 LED の比率を保つよう調整後、片側ごとの合計（左 600、右 540）を超えると、その側全体を減光する。既に点灯している各チャネルに最低 1 を残すため、量子化による色差や左右の差はあり得る。

| 点灯例 | 最終 PWM の例 |
| --- | --- |
| 左右各 5 灯の赤、他は黒 | 103 |
| 全 38 灯が同じ原色 | 30 |
| 全灯を等量 2 色で混色 | 各 15 |
| 全灯を等量の白 | 各 10 |

## 常用時の電圧余裕と判断

[電源計算](../scripts/rgb_budget.py)では実配線の正側抵抗、入力側 1 Ω、330 µF の容量下限とセラミック実効容量を合計した 270 µF を使用する。電流と電圧はモデル値。ケーブル・接点・GND・温度による差と起動過渡を含む実機保証はない。

標準試算は本体各 40 mA、表示 40 mA、効率 85%、LED 各色 12 mA、静止分 1 mA/灯、制御分各 2 mA、PWM 1.2 kHz。高負荷例は各 50 mA、表示 60 mA、80%、14.5 mA/色、1 kHz。部品の保証最大値や実測値ではない。下表は液晶併用・全白各色 PWM 10 時の遠端 RAW と、送電側 USB 入力ピークの試算。

| 条件 | 左 USB | 右 USB |
|---|---:|---:|
| 標準 5 V | 4.456 V / 305 mA | 4.503 V / 301 mA |
| 高負荷例 5 V | 4.345 V / 417 mA | 4.429 V / 407 mA |
| 4.75 V・ダイオード 0.30 V・線路 0.50 Ω | 4.103 V / 319 mA | 4.156 V / 314 mA |

[主基板の正側配線](../scripts/rail_paths.py)を銅厚 35 µm とした分割型の J1 経路は左→右 0.318 Ω、右→左 0.344 Ω、右表示枝は 0.208 Ω の試算。接点・ケーブル・帰路・素子の抵抗は別に考慮する。

[電源試験](power.md)で左右どちらからも確認する。初回は画面なしで消灯、単色、打鍵、全灯の順に試す。両側の TP2 と TP3 を測り、受電側 RAW が選別目標 4.30 V を下回れば消灯だけで合格扱いにせず、USB 電源・ケーブル・左右接続を確認する。

全白の瞬間に出力側では左 20 × 3 × 12 = 720 mA、右 648 mA の LED 駆動分が重なる可能性がある。入力電流の試算は出力側の瞬時降下、制御ループ、スイッチング波形、突入、起動や USB 適合を保証しない。輝度を下げてもパルス高さは下がらない。遠端のちらつき・再起動・発熱・遮断があれば停止して波形を確認する。

## 検証済みの範囲

- 片面 PCBA 候補は左裏 139 点、右裏 153 点、子基板の表 1 枚あたり 13 点。[実装面と角度の確認](../manufacturing/README.md)を参照。
- LED の入出力順とソケット方向を別々に確認する。左 L12 の 90° 回転は LED の実装角で、スイッチは全て南向き。
- 4 種の UF2 をビルド。左右の 32 通り、5 効果、起動・休止・復帰・通信断、3D ビューアのモデルと 32 視点をソフトウェアで検査。実物の光量・光軸・はんだ、光学干渉は未確認。

## 発注判断前

[工場の受理条件](../manufacturing/README.md) と [チェックシート](checklist.html) を参照。左 SW12/13/17 の光の偏り、親指部の透過と交換方法を確認。部品の在庫表示は確保を意味しない。

## 試作後の順序

[組み立てと初回確認](bringup.md) に従い、電源と通信、消灯、単色、打鍵、低輝度全灯、休止と復帰の順に確認する。表示評価時は右単体、右 USB の分割、左 USB の分割の順で、左右とも有効な表示応答を確認してから発光を試す。

## 参照

- [SN74LVC138A](https://www.ti.com/lit/ds/symlink/sn74lvc138a.pdf)・[SN74LVC1T45](https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf)・[TPS22918](https://www.ti.com/lit/ds/symlink/tps22918.pdf)・[TPS2553-1](https://www.ti.com/lit/ds/symlink/tps2553-1.pdf)
- [マイコン](https://learn.sparkfun.com/tutorials/pro-micro-rp2040-hookup-guide)・[表示モジュール](https://wiki.seeedstudio.com/display_gadgets/)
- [JLCPCB加工条件](https://jlcpcb.com/capabilities/pcb-capabilities)・[実装費の内訳](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype)
- [GLP3寸法](https://www.gateron.com/u_file/2506/10/file/GATERONKS-33LowProfile30GreyHeronSwitch-KS-33BHB10B050NW-G13.pdf)
- [ソケット外形](https://datasheet.lcsc.com/datasheet/pdf/d953a8b0b623247f3341ebcfbaa2e88f.pdf?productCode=C41430893)
- [JLCPCB実装規約](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service)
- [配置の確認](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly)
