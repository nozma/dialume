# 試作 1 組の少量調達

RGB 左右主基板を各 1 枚、センサー子基板 1D を 2 枚使う。[1 組分の総部品表](../hardware/prototype-bom.csv)は部品を数えるための資料で、工場向け BOM は基板別に分けてある。[予算表](../hardware/prototype-cost.csv)の円価格は掲載時の参考額。販売単位で切り上げ、表示・代表・参考価格のみの小計は約 25,069 円。仮予算や空欄の要見積項目、送料・輸入費用を含まず、総額は未確定。日本向けの海外発送も含む。掲載時の在庫と価格は各販売元で再確認する。

## 発注前に優先する確認

1. [DEV-18288 の回路とパッド配置](power.md)に対応した主基板を使用する。表示器は給電条件を確認してから試す。初回は JP1・JP2 開放、右 R20 未実装。
2. PMW3610 と専用レンズを各 2 個、J2 を 4 個、下記の 50 mm FFC を 2 本。PMW3610 は子基板に [1 枚ずつ手はんだ](sensor.md#pmw3610-の手はんだ)する。
3. GLP3 の軸、キャップの裾、J3 の自然嵌合高さを試験片で確認する。商品のシリーズ名だけでフットプリントの一致を判定しない。

## マイコン、表示、操作部

| 部品・必要数 | 調達先と販売単位 | 選定条件 |
|---|---|---|
| SparkFun Pro Micro RP2040 16 MB ×2 | [スイッチサイエンス](https://www.switch-science.com/products/7441) 1 枚 2,332 円、確認時は在庫 1 枚。[DigiKey](https://www.digikey.jp/ja/products/detail/sparkfun-electronics/18288/15216111) は 1 枚から税込換算約 2,081 円、在庫表示あり | **DEV-18288**。左右とも 12 極×2 列、側面の + が RAW。[公式回路図 v11](https://cdn.sparkfun.com/assets/4/a/6/d/6/SparkFun_Pro_Micro_RP2040_Schematic.pdf)を照合。裏の USB パッドは配線しない |
| 12P コンスルー ×4 | [遊舎工房](https://shop.yushakobo.jp/products/31) 1 本単位。12P 高さ 2.5 mm 選択時の価格と在庫を再確認 | XB-3-2.5-12P を 1 枚 2 本。[MAC8 適合条件](https://www.mac8sdk.co.jp/uploads/entry_meta/file_value/1117/mac8_2022r103_jp-xb.pdf)は接触側の仕上径 0.80～0.90 mm、厚さ 0.8～1.6 mm。主基板は指定 Ø0.85 mm で納品後に検査 |
| XIAO 1.47″ IPS nRF52840 Plus ×1 | [スイッチサイエンス](https://www.switch-science.com/products/11439) 1 台 3,721 円、在庫表示あり | 100004242。ESP32 版の端子は転用しない。表示器側 USB 使用前は全電源を外して J3 を切り離す |
| J3 ヘッダー・ソケット各 6 極 | 秋月の [6604P-40G-121](https://akizukidenshi.com/catalog/g/g101382/) 230 円と [6604S-40](https://akizukidenshi.com/catalog/g/g101591/) 150 円。各 40 極を 1 本、両方在庫表示あり | 各 6 極を切り出す。丸ピンの径と向き、端子加工、絶縁板は[表示器の手順](display.md)に従う。余りで嵌合を先に試す |
| Tadpole D3.0 80A ×12 | [遊舎工房](https://shop.yushakobo.jp/products/12313) 14 個 990 円、在庫表示あり | 1 袋で左右各 6 個と予備 2 個。径と硬度をそろえる |
| EC12 押し込み付き ×2 | [遊舎工房](https://shop.yushakobo.jp/products/3762) 1 個単位。指定品は高さ **22.5 mm**。[DigiKey](https://www.digikey.jp/ja/products/detail/bourns-inc/PEC12R-4222F-S0024/4699283) は同型番 1 個約 386 円（税込換算）、在庫表示あり | PEC12R-4222F-S0024。遊舎工房の初期表示 20 mm は別品。交換時は軸長、固定脚、押し込み量、ノブ外径 15.2 mm 以下を確認 |

### 交換式スイッチ 38 個

- [HanElectricity C41430893](https://jlcpcb.com/partdetail/HanElectricity-CPG151101S1116/C41430893) は裏面 PCBA 候補。MX 29 個と親指 5 個で計 34 個。CPG151101S11-16 の同名品をメーカー違いで置き換えない。凹部を中央軸穴へ向ける。左 SW17 のみ 180°回転する。
- 左 SW3・SW9、右 SW2・SW7 はコンスルー側の隙間を確保するため [Mill-Max 3305-0-15-80-47-27-10-0](https://www.digikey.jp/ja/products/detail/mill-max-manufacturing-corp/3305-0-15-80-47-27-10-0/13901970) を各 2 本、計 8 本。1 本売りの税込換算 89.10 円を参考にする。高さの異なる末尾違いに注意。主基板の穴径 1.65 mm は試作値。1 キーで嵌合、位置決め、底面の突き出し量を試してから残りを手実装する。
- MX は計 33 個。左 SW12 と右 SW14 は 3 ピン品を使う。発光部が隠れない透過窓のある軸とキャップを選ぶ。交換は無通電でソケット裏を支え、親指用の[ガイドと試験片](../mechanical/README.md)で爪の掛かりと抜けやすさを確認する。

### 親指の Gateron Low Profile 3.0 ×5

[NuPhy の軸別仕様](https://pay.nuphy.com/products/gateron-low-profile-3-0-switches)で Red / Brown は最大 3.5 mm、Silver は最大 3.4 mm、Blush は 3.2 + 0.2 mm。現行の[親指開口](prototype.md#親指の-gateron-low-profile-30)は 3.4 mm 動作時に仮のキャップ裾とプレートが 0.3 mm 離れる想定。初期高さが同じ場合でも 3.5 mm では 0.2 mm に減る。Silver を寸法照合の第一候補とし、打鍵荷重や軸は未決定。実物の接点 2 本と位置決め脚、キャップ全押し・復帰時の隙間を照合する。

- 国内量販店ではヨドバシの [Silver nano](https://www.yodobashi.com/product/100000001009892932/) が 36 個 3,660 円、在庫少。 [Red nano](https://www.yodobashi.com/product/100000001009892930/) は 36 個 2,930 円、取り寄せ。
- [NuPhy Japan](https://jp.nuphy.com/products/gateron-low-profile-3-0-switches?variant=68268070338711) の Red nano は 36 個で表示 1,600 円、通常 2,000 円、在庫表示あり。[海外から発送](https://jp.nuphy.com/pages/shipping-policy)。他の軸は価格を再確認する。

## センサーと FFC

- [TALPKEYBOARD](https://shop.talpkeyboard.com/products/pmw3610dm-sudu-lm18-lsi) の PA-TALSEPMW-001-01 は PMW3610DM-SUDU と LM18-LSI を各 1 個含む。900 円 ×2 組。商品ページには低在庫と売り切れの両表記があり、販売データでは購入可能。2 組分の引き当ては未確認。別売レンズを重複計上しない。実装済みの別基板では光軸・固定位置・電源が変わる。
- [ヒロセ FH12-6S-0.5SH(55)](https://www.hirose.com/ja/product/p/CL0586-0582-5-55) を左右の主基板・子基板で計 4 個。6 極、0.5 mm ピッチ、水平挿入、下接点、端末厚 0.30 mm。前面ロックを開く余裕も必要。[テイク・ラボ](https://store.shopping.yahoo.co.jp/take-labo/conn137.html) は 1 個 150 円、4 個同時には要確認。[マルツ](https://www.marutsu.co.jp/pc/i/2572910/) は 5 個単位取り寄せ。[DigiKey](https://www.digikey.jp/ja/products/detail/hirose-electric-co-ltd/FH12-6S-0-5SH-55/1089415) は在庫切れ表示があり、納期を再確認する。
### センサー用 FFC

- [GCT 05-06-D-0050-A-4-06-4-G](https://www.digikey.jp/en/products/detail/gct/05-06-D-0050-A-4-06-4-G/26775978) を左右各 1 本。日本向け通販の掲載単価は税込 374 円、2 本 748 円（送料別）。取得時の在庫表示あり。必要本数の引当や寸法選別は含まない。見積額に試験用の予備は含めていない。
- [GCT の型番図](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8944/GCT-FFCCableDrawing.pdf#page=1) で 0.5 mm ピッチ、6 極、D＝異面露出、50 mm、A＝導体 0.035 × 0.30 mm、両端露出 4 mm、両端補強板 6 mm、末尾 G＝金めっき。端末厚 0.30 ±0.03 mm。全長やピッチだけで他製品に置換しない。
- **入荷後に選別**。[GCT 公差表](https://gct.co/files/specs/gct-flat-flex-cables-spec_reva.pdf#page=2) と [FH12 推奨端末図の 3・5 ページ](https://s3.amazonaws.com/snapeda/datasheet/FH12-22S-05SH-55-_Hirose_Connector.pdf#page=3) を照合。公称は一致するが公差全域での適合保証はない。補強長は 6 mm の区分が重なるため広い側で評価する。

| 確認箇所 | ケーブル仕様（mm） | 使用する条件（mm） |
|---|---|---|
| 全長 | 50 ±1.5 | 左 49.5～50.5 を優先して選別、右 48.5～51.5。長さは引っ張らず測る |
| 補強板長 | 6 ±1.5 と仮定 | 両端各 4.5～7.5、最初の曲げに掛からない |
| 導体露出 | 4 ±1 | 両端各 3.5 以上。余分な露出が周囲に触れない |
| 端末幅 | 3.50 ±0.08 | 3.50 ±0.07。中心ずれ・斜め挿入・ロック浮きなし |
| 導体幅・厚み | 幅 0.30 ±0.03、端末厚 0.30 ±0.03 | FH12 は導体幅 0.30 ±0.03、端末厚 0.30 ±0.05。切断面とピッチも推奨図に照合 |

外れた個体を切り詰めたり被覆を剥いたりしない。[経路と受入条件](closure.md#部品を決める前に)に従い、無給電で 1→1 から 6→6 の導通、隣接短絡なし、閉鎖時の反力を確認。逆順は 1.8 V と GND が入れ替わるため使用禁止。

### 子基板のコンデンサ

[子基板の実装図](../hardware/sensor/fit.svg) 上の番号。必要数は 2 枚分。[裏面 PCBA の部品表](../manufacturing/pcba/sensor/BOM.csv)にある指定候補と、代替時に守る値を照合する。

| 位置 | 数量 | 静電容量・定格 | PCBA 候補 |
|---|---:|---|---|
| C1・C2・C6 | 6 | 0402、100 nF、16 V、X7R ±10% | CL05B104KO5NNNC [C1525](https://jlcpcb.com/partdetail/C1525) |
| C3・C5 | 4 | 0402、10 nF、16 V、X7R ±10% | GRM155R71C103KA01D [C85735](https://jlcpcb.com/partdetail/MurataElectronics-GRM155R71C103KA01D/C85735) |
| C4 | 2 | 0805、10 µF、10 V、X7R ±10% | GRM21BR71A106KA73L [C117956](https://jlcpcb.com/partdetail/119216-GRM21BR71A106KA73L/C117956) |
| C7 | 2 | 0805、3.3 µF、16 V、X7R ±10% | 0805B335K160NT [C38332](https://jlcpcb.com/partdetail/39315-0805B335K160NT/C38332) |
| C8 | 2 | 0402、1 µF、25 V、X5R ±10% | CL05A105KA5NQNC [C52923](https://jlcpcb.com/partdetail/C52923) |

C2・C3・C4 は [図 6](https://trackballs.eu/media/Nakabayashi/Digio2/PMW3610DM-SUDU.pdf#page=7) の C13・C11・C10 に対応。X7R ±10%、6.3〜16 V の指定を守る。C7 は図の有極 C17 と同じ公称容量の積層セラミックを使う試作案。直流バイアス後の実効容量、ESR、起動・リップルへの影響は要確認。型番を替える場合は特に 0805 の実装後高さ 1.55 mm 以内を確認する。

## 球と支持部

- 左 Ø25 mm の試験候補は [TALPKEYBOARD の白色 POM 球](https://shop.talpkeyboard.com/products/25mm-pom-ball-1)（単品 200 円、約 11 g）。他機種での認識例だけでは PMW3610 の追従性は判断できない。試験球と最終的に使う球が異なる場合を考え、予算には交換分の余裕を残す。右は [遊舎工房の 34 mm 球](https://shop.yushakobo.jp/products/8020) が候補。在庫と直径を確認する。
- [DDL-415ZZ](https://product.minebeamitsumi.com/product/category/bearing/miniature_small/parts/DDL415ZZ.html) を [国内取扱先](https://axel.as-1.co.jp/asone/d/68-5680-79/) で 6 個。軸ピンは [モノタロウのステンレス平行ピン B 種 h7](https://www.monotaro.com/g/00427897/) の注文コード 42155556（Ø1.5 × 6、8 本入り）が候補。内輪に無理なく通ること、面取り後も両端が溝に掛かること、[上下試験片での保持と着脱](fit-review.md)を確認する。
- ケース固定は [M2.5 インサートの外径と長さ](prototype.md#上カバーの底面ねじ固定)、右側は [補強柱](spacers.md) と [表示支持用ねじ](display.md#プレートへの固定) を区別して照合する。ねじは呼び径だけで代替しない。

## 電源保護部品

U2・U3・U7・U8・U16 は PCBA 候補。以下の小売単価は別途調達する場合の参考で、工場の実装費と重複計上しない。D91 は両側とも手実装。

| 指定部品・数量 | 販売単位と候補 | 代替時に必要な条件 |
|---|---|---|
| 左右 U2、右 U7 | [TPS2553DBVR-1](https://www.digikey.jp/ja/products/detail/texas-instruments/TPS2553DBVR-1/5143331) 1 個 173 円（税抜）×3、在庫表示あり | [TI 仕様](https://www.ti.com/lit/ds/symlink/tps2553.pdf)のラッチ遮断型、EN 極性、DBV 端子順を維持。末尾 -1 がない自動復帰型は不可。設定抵抗は左右 R4 に [82 kΩ](https://jlcpcb.com/partdetail/18528-0805W8F8202T5E/C17840)、右 R22 に 210 kΩ |
| 左右 U3・U16、右 U8 | [LM66100DCKR](https://www.digikey.jp/ja/products/detail/texas-instruments/LM66100DCKR/10273183) 1 個 59 円（税抜）×5、在庫表示あり | [TI 仕様](https://www.ti.com/lit/ds/symlink/lm66100.pdf)の DCK、CE と出力の配線、逆流の閾値・動作時間を検証。USB 端子の分離は別に必要 |
| 左右 D91 | [Nexperia PESD3V3S1BA](https://www.nexperia.com/product/PESD3V3S1BA) ×2。[DigiKey のカットテープ品 1727-PESD3V3S1BAXCT-ND](https://www.digikey.com/en/products/detail/nexperia-usa-inc/PESD3V3S1BAX/29290731)を候補とし、日本向けの少量在庫・単価は未確定 | 双方向 SOD323。別メーカーの類似名はパッケージ、動作電圧、容量、クランプ特性を比較して再審査 |

主基板のセンサー用 IC は [TLV75518PDBVR](https://www.digikey.jp/en/products/detail/texas-instruments/TLV75518PDBVR/9356529)、[TPS22918DBVR](https://www.digikey.jp/en/products/detail/texas-instruments/TPS22918DBVR/5994601)、[SN74AXC4T245PWR](https://www.digikey.jp/en/products/detail/texas-instruments/SN74AXC4T245PWR/10060449) のうち U4 と U6 は各 2 個、U5 と U13 に共用する TPS22918DBVR は計 4 個。右の表示には [TXU0101DBVR](https://www.digikey.jp/en/products/detail/texas-instruments/TXU0101DBVR/17748414) 2 個と [SN74LVC1G08DBVR](https://www.digikey.jp/en/products/detail/texas-instruments/SN74LVC1G08DBVR/385718) 1 個。販売例につき、カットテープの最小数と型番末尾、実装面、在庫の再照合が必要。

## JLCPCB の実装候補

[部品対応表](../hardware/catalog.csv) の code は JLCPCB の部品コード、category は検索時の区分、stock と price は検索時の参考在庫と米ドル単価。空欄は未確認。0 在庫や区分の変更、実装制限の可能性があるため、見積時に指定メーカー・型番・必要数を再確認する。LCSC の小売在庫とは区別する。

| 基板 | 1 枚あたりの実装点数 | 部品種数（Extended） | 手作業・未実装 |
|---|---:|---:|---|
| [左](../manufacturing/pcba/left/BOM.csv) | 135 | 37（16） | [一覧](../manufacturing/pcba/left/manual.csv) |
| [右](../manufacturing/pcba/right/BOM.csv) | 149 | 41（19） | [一覧](../manufacturing/pcba/right/manual.csv) |
| [子基板](../manufacturing/pcba/sensor/BOM.csv) | 12 | 7（3） | [一覧](../manufacturing/pcba/sensor/manual.csv) |

- U12 は [SN74LVC138APWR C485077](https://jlcpcb.com/partdetail/TexasInstruments-SN74LVC138APWR/C485077)、U14 は [SN74LVC1T45DBVR C7843](https://jlcpcb.com/partdetail/TexasInstruments-SN74LVC1T45DBVR/C7843)。いずれも左右各 1 個。電圧変換 IC の DIR と両電源の向きを確認する。
- [OPSCO SK6812MINI-EA C5378731](https://jlcpcb.com/partdetail/OPSCOOptoelectronics-SK6812MINIEA/C5378731) は左 20 個・右 18 個。Economic / Standard 対応の Extended 掲載品。[メーカー資料](https://atta.szlcsc.com/upload/public/pdf/source/20260416/06649CDD3352A94368C5FAB79FAACA32.pdf#page=6)と照合し、1 VDD、2 DOUT、3 GND、4 DIN を確認する。EA 末尾を省略しない。
- [TPS631000DRLR C5219190](https://jlcpcb.com/partdetail/TexasInstruments-TPS631000DRLR/C5219190) と [DFE252012P-1R0M=P2 C882955](https://jlcpcb.com/partdetail/MurataElectronics-DFE252012P_1R0MP2/C882955) は左右に各 1 組。FB1 は電源用 1 µH インダクタ。R36 は [130 kΩ C351684](https://jlcpcb.com/partdetail/RESI-PTFR0603B130KP9/C351684)、R37 は [15 kΩ C478879](https://jlcpcb.com/partdetail/RESI-PTFR0603B15K0P9/C478879) とし、両方とも ±0.1%、±25 ppm/℃ の精密品を使う。
- C39 は左右各 1 個の [Panasonic 6TPE330MAP C79112](https://jlcpcb.com/partdetail/PANASONIC-6TPE330MAP/C79112)。[メーカー仕様](https://industrial.panasonic.com/ww/products/pt/poscap/models/6TPE330MAP)は有極性、6.3 V、330 µF ±20%、7.3 × 4.3 × 1.8 mm。C35～37 と C8 は同じ [CL21A226MAQNNNE C45783](https://jlcpcb.com/partdetail/C45783) として同じ BOM 行にまとめる。代替品は直流電圧を加えたときの実効容量、実装高さを再確認する。
- LED、U12、U15、U16、FB1、C39、R36、R37、ソケットは JLCPCB の公開ページで在庫表示を確認。2 組なら LED 76 個、ソケット 68 個に加え工場指定の予備が必要。見積時の在庫、Economic での正式な実装受理、反転 LED と基板端の条件は未確認。
- 1N4148W は左右合計 41 個。右 D92 は左右判定用。J2 の FH12 は 4 個とも手実装。右 J3 は表面から取り付ける。右 R20 は部品数ゼロで、短絡やはんだブリッジを加えない。

### 裏面の向き

USB を奥にして実装面から見る。[EasyEDA 公開部品の座標](https://easyeda.com/api/products/C5378731/components?version=6.4.19.5)と [CPL の角度仕様](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly)に基づく候補で、工場の機械原点は未確認。[実装プレビュー](../manufacturing/README.md)で各品の端子を照合する。

- LED の上面透視図の角度 0°／90°／180° に対し、CPL は 180°／90°／0°。裏面から見て 1 番 VDD は順に右上／右下／左下。発光面は基板の開口を通じてスイッチ側を向く。
- U15、U16 はどちらも 1 番が左下。C39 はプラスの帯が奥、左 D3・右 D2 はカソードの帯が奥。その他の 1N4148W はカソードが右を向く。逆極性や半田面の取り違えは製造前に修正する。
