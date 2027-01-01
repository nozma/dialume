# 試作 1 組の少量調達

左 1F、右 1F-P3、共通センサー基板 1C を対象とする。[必要数](../hardware/prototype-bom.csv)と[概算](../hardware/prototype-cost.csv)を照合するための資料。価格は商品ページに表示された参考額で、送料・輸入費用は含まない。在庫数は変わるため、必要数を同時に確保できるか再確認する。日本向け通販には海外発送を含む。販売ページでの取り扱いと設計への適合は別に判定する。

## 発注前に優先する確認

1. RP2040 モジュールの 5 V 経路と表示器の外部入力条件を確定する。型番や商品写真のみで逆流防止を判断しない。[給電の判定](power.md)までは JP1・JP2 開放、右 R20 未実装を維持する。
2. PMW3610 と専用レンズを各 2 個、J2 を 4 個確保できるか確認する。FFC は全長と接点面が未確定。現物のコネクタと補強板で経路を再現し、無給電で全線を照合する。
3. GLP3 の軸、キャップの裾、J3 の自然嵌合高さを試験片で確認する。商品のシリーズ名だけでフットプリントの一致を判定しない。

## マイコン、表示、操作部

| 部品・必要数 | 調達先と販売単位 | 選定条件 |
|---|---|---|
| RP2040 Pro Micro 16 MB ×2 | [電子工作ステーション](https://electronicwork.shop/items/6a683812700833161eb2bcff) 1 枚 900 円、注文表示あり。2 枚の同一版は未確認 | 33 × 18 mm。ヘッダー未実装で両側 13 穴、列間 15.24 mm、端子順、VBUS と 15 番の関係を照合。GP19 は使わない |
| 13P コンスルー ×4 | [遊舎工房](https://shop.yushakobo.jp/products/31) 1 本単位。13P 選択時の価格と在庫は再確認 | XB-3-2.5-13P、高さ 2.5 mm。[MAC8 適合条件](https://www.mac8sdk.co.jp/uploads/entry_meta/file_value/1117/mac8_2022r103_jp-xb.pdf)は接触側の仕上径 0.80～0.90 mm、厚さ 0.8～1.6 mm。主基板は指定 Ø0.85 mm で納品後に検査 |
| XIAO 1.47″ IPS nRF52840 Plus ×1 | [スイッチサイエンス](https://www.switch-science.com/products/11439) 1 台 3,721 円、在庫表示あり | 100004242。ESP32 版の端子は転用しない。表示器側 USB 使用前は全電源を外して J3 を切り離す |
| J3 ヘッダー・ソケット各 6 極 | 秋月の [6604P-40G-121](https://akizukidenshi.com/catalog/g/g101382/) 230 円と [6604S-40](https://akizukidenshi.com/catalog/g/g101591/) 150 円。各 40 極を 1 本、両方在庫表示あり | 各 6 極を切り出す。丸ピンの径と向き、端子加工、絶縁板は[表示器の手順](display.md)に従う。余りで嵌合を先に試す |
| Tadpole D3.0 80A ×12 | [遊舎工房](https://shop.yushakobo.jp/products/12313) 14 個 990 円、在庫表示あり | 1 袋で左右各 6 個と予備 2 個。径と硬度をそろえる |
| EC12 押し込み付き ×2 | [遊舎工房](https://shop.yushakobo.jp/products/3762) 1 個単位。指定品は高さ **22.5 mm**。[DigiKey](https://www.digikey.jp/ja/products/detail/bourns-inc/PEC12R-4222F-S0024/4699283) は同型番 1 個約 386 円（税込換算）、在庫表示あり | PEC12R-4222F-S0024。遊舎工房の初期表示 20 mm は別品。交換時は軸長、固定脚、押し込み量、ノブ外径 15.2 mm 以下を確認 |

### 親指の Gateron Low Profile 3.0 ×5

[NuPhy の軸別仕様](https://pay.nuphy.com/products/gateron-low-profile-3-0-switches)で Red / Brown は最大 3.5 mm、Silver は最大 3.4 mm、Blush は 3.2 + 0.2 mm。現行の[親指開口](prototype.md#親指の-gateron-low-profile-30)は 3.4 mm 動作時に仮のキャップ裾とプレートが 0.3 mm 離れる想定。初期高さが同じ場合でも 3.5 mm では 0.2 mm に減る。Silver を寸法照合の第一候補とし、打鍵荷重や軸は未決定。実物の接点 2 本と位置決め脚、キャップ全押し・復帰時の隙間を照合する。

- 国内量販店ではヨドバシの [Silver nano](https://www.yodobashi.com/product/100000001009892932/) が 36 個 3,660 円、在庫少。 [Red nano](https://www.yodobashi.com/product/100000001009892930/) は 36 個 2,930 円、取り寄せ。
- [NuPhy Japan](https://jp.nuphy.com/products/gateron-low-profile-3-0-switches?variant=68268070338711) の Red nano は 36 個で表示 1,600 円、通常 2,000 円、在庫表示あり。[海外から発送](https://jp.nuphy.com/pages/shipping-policy)。他の軸は価格を再確認する。

## センサーと FFC

- [TALPKEYBOARD](https://shop.talpkeyboard.com/products/pmw3610dm-sudu-lm18-lsi) の PA-TALSEPMW-001-01 は PMW3610DM-SUDU と LM18-LSI を各 1 個含む。900 円 ×2 組。商品ページには低在庫と売り切れの両表記があり、販売データでは購入可能。2 組分の引き当ては未確認。別売レンズを重複計上しない。実装済みの別基板では光軸・固定位置・電源が変わる。
- [ヒロセ FH12-6S-0.5SH(55)](https://www.hirose.com/ja/product/p/CL0586-0582-5-55) を左右の主基板・子基板で計 4 個。6 極、0.5 mm ピッチ、水平挿入、下接点、端末厚 0.30 mm。前面ロックを開く余裕も必要。[テイク・ラボ](https://store.shopping.yahoo.co.jp/take-labo/conn137.html) は 1 個 150 円、4 個同時には要確認。[マルツ](https://www.marutsu.co.jp/pc/i/2572910/) は 5 個単位取り寄せ。[DigiKey](https://www.digikey.jp/ja/products/detail/hirose-electric-co-ltd/FH12-6S-0-5SH-55/1089415) は在庫切れ表示があり、納期を再確認する。
- FFC は各側 1 本。[aitendo の 6 極品](https://www.aitendo.com/product/9158) は長さ・接点面の照会先。**購入仕様は未確定**。左 42.8 mm、右 52.8 mm は[コネクタ間の自由長](closure.md)。全長は両端の挿入分を加え、補強板が曲げ始めに届かず、ロックが閉じ、ケース閉鎖中も引っ張らないこと。6 極で両端が下接点でも向きにより線順が変わる。主基板 1 番→子基板 1 番から 6 番→6 番まで全線を無給電で確認する。逆順は 1.8 V と GND が入れ替わるため使用禁止。

## 球と支持部

- 左 Ø25 mm の試験候補は [TALPKEYBOARD の白色 POM 球](https://shop.talpkeyboard.com/products/25mm-pom-ball-1)（単品 200 円、約 11 g）。他機種での認識例だけでは PMW3610 の追従性は判断できない。試験球と最終的に使う球が異なる場合を考え、予算には交換分の余裕を残す。右は [遊舎工房の 34 mm 球](https://shop.yushakobo.jp/products/8020) が候補。在庫と直径を確認する。
- [DDL-415ZZ](https://product.minebeamitsumi.com/product/category/bearing/miniature_small/parts/DDL415ZZ.html) を [国内取扱先](https://axel.as-1.co.jp/asone/d/68-5680-79/) で 6 個。軸ピンは [モノタロウのステンレス平行ピン B 種 h7](https://www.monotaro.com/g/00427897/) の注文コード 42155556（Ø1.5 × 6、8 本入り）が候補。内輪に無理なく通ること、面取り後も両端が溝に掛かること、[上下試験片での保持と着脱](fit-review.md)を確認する。
- ケース固定は [M2.5 インサートの外径と長さ](prototype.md#上カバーの底面ねじ固定)、右側は [補強柱](spacers.md) と [表示支持用ねじ](display.md#プレートへの固定) を区別して照合する。ねじは呼び径だけで代替しない。

## 電源保護部品

国内向け通販のカットテープ単価を参考にする。以下は概算の「その他の実装部品・線材」に含める。追加加算しない。

| 指定部品・数量 | 販売単位と候補 | 代替時に必要な条件 |
|---|---|---|
| 左右 U2、右 U7 | [TPS2553DBVR-1](https://www.digikey.jp/ja/products/detail/texas-instruments/TPS2553DBVR-1/5143331) 1 個 173 円（税抜）×3、在庫表示あり | [TI 仕様](https://www.ti.com/lit/ds/symlink/tps2553.pdf)のラッチ遮断型、EN 極性、DBV 端子順を維持。末尾 -1 がない自動復帰型は不可。設定抵抗 210 kΩ は左右 R4 と右 R22 |
| 左右 U3、右 U8 | [LM66100DCKR](https://www.digikey.jp/ja/products/detail/texas-instruments/LM66100DCKR/10273183) 1 個 59 円（税抜）×3、在庫表示あり | [TI 仕様](https://www.ti.com/lit/ds/symlink/lm66100.pdf)の DCK、CE と出力の配線、逆流の閾値・動作時間を検証。USB 端子の分離は別に必要 |
| 左右 D91 | [Nexperia PESD3V3S1BA](https://www.nexperia.com/product/PESD3V3S1BA) ×2。少量在庫・単価未確定 | 双方向 SOD323。別メーカーの類似名はパッケージ、動作電圧、容量、クランプ特性を比較して再審査 |

主基板のセンサー用 IC は [TLV75518PDBVR](https://www.digikey.jp/en/products/detail/texas-instruments/TLV75518PDBVR/9356529)、[TPS22918DBVR](https://www.digikey.jp/en/products/detail/texas-instruments/TPS22918DBVR/5994601)、[SN74AXC4T245PWR](https://www.digikey.jp/en/products/detail/texas-instruments/SN74AXC4T245PWR/10060449) を各 2 個。右の表示には [TXU0101DBVR](https://www.digikey.jp/en/products/detail/texas-instruments/TXU0101DBVR/17748414) 2 個と [SN74LVC1G08DBVR](https://www.digikey.jp/en/products/detail/texas-instruments/SN74LVC1G08DBVR/385718) 1 個。販売例につき、カットテープの最小数と型番末尾、実装面、在庫の再照合が必要。

購入前に [BOM](../hardware/prototype-bom.csv) の未実装指定と端子数を照合する。1N4148 は右 D92 を含め 41 本。右 U7～U11 を実装し、給電経路の R20 は未実装とする。
