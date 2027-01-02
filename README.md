# Dialume

Dialume は、左右の親指でトラックボールを操作できる有線キーボードです。左側には押し込み式のダイヤルを 2 基、右側には縦型の 1.47 インチタッチ液晶を配置します。名前はダイヤルの **Dial** と画面の光を表す **Lume** に由来します。

**試作設計中。発注・実機通電は保留中です。** 左右いずれかの USB-C 1 本で使います。左右とも給電・通信の保護回路まで基板上で配線済みです。右 R20 は工場実装の 0 Ω で、通常は触りません。標準ファームは画面への給電と通信を停止します。液晶と RGB の併用は[給電試験](docs/power.md)後の評価対象です。

[4° 版の 3D プレビュー](preview/Dialume-Rev1E2.html) ・ [組立モデル（GLB）](preview/Dialume-Rev1E2.glb) ・ [試作前レビュー](docs/review.md) ・ [発注前・納品後チェックシート](docs/checklist.html)

[水平 16.9 mm 版の設計と確認事項](variants/flat169/README.md)　[分割型 3D](variants/flat169/split/flat.html) ・ [一体型 3D](variants/flat169/straight/flat.html) ・ [A1 mini 用の接合部 3D](variants/flat169/a1-mini/flat.html)

標準は手前が低い **4°** のケースです。水平版は基板を共用します。上下ケースと球受け試験片は選んだ版で揃えてください。

[試作の判断・材料・費用](docs/plan.md) ・ [部品表](hardware/prototype-bom.csv) ・ [予算表](hardware/prototype-cost.csv) ・ [球受け試験片](docs/closure.md#上下を合わせる球受け試験片)

[部品の少量調達](docs/sourcing.md) ／ [無通電での機構試験](docs/fit-review.md) ／ [基板・ファームの検証結果](docs/review.md)

## 分割型と一体型

- **分割型**は[左右の主基板](hardware/)の表側に J1 を奥向きに取り付け、4 極ストレート TRRS で接続します。JB1 は未実装です。
- **一体型**は同じ主基板を横一列に並べ、J1 を付けずに左右 JB1 を[接続基板](variants/straight/bridge/link.kicad_pcb)で結びます。[一体造形](variants/straight/smooth/)と [A1 mini 用の分割造形](variants/straight/a1-mini/)から選びます。
- [SK6812MINI-EA と電源](docs/rgb.md)を左右の主基板・実装データ・ファームウェアに反映しました。打鍵時は少数のキーを明るく光らせ、同時点灯が多い場合は左右ごとに減光します。

## 配列と操作

- 左20・右18の **38 キー**と左のダイヤル押し込み2個の計40入力。全キー南向きで、同一のMX用ホットスワップソケットを使います。通常33キーはMX、親指5キーはGateron Grey Heronです。[樹脂脚とキャップの条件](docs/rgb.md#図と組み立て)を確認してください。
- 左の上ダイヤルは音量調整とミュート、下ダイヤルはスクロールと再生・一時停止です。左親指の Fn を押している間は、数字・矢印・マウスボタンを使えます。[初期キーマップ](firmware/dialume/keymaps/vial/keymap.c)
- 両方の球をポインターとして使う設定で起動します。画面の給電評価後は、中央のタップで右球をスクロールに切り替え、上下スワイプで感度を 5 段階に変える想定です。[表示内容と通信仕様](docs/display.md#接続と操作)

## 基板の対応範囲

この設計は **MX 系専用** です。Choc V1／V2 は別基板で扱う予定です。現行の発注候補は [製造データ](manufacturing/) を参照してください。共用ランドや評価用の単キー基板は使用しません。

## ハードウェア

| 項目 | 設計内容 |
| --- | --- |
| キー配置 | 19 mm ピッチ。親指列は左 3、右 2。全 38 個の C41430893 を裏面 PCBA の候補とする |
| [個別照明](docs/rgb.md) | 38 灯。Vial から単色・色変化を設定。初期消灯。表示試験版では電流をさらに制限 |
| メインコントローラー | 左右に [SparkFun Pro Micro RP2040 16 MB（DEV-18288）](https://www.sparkfun.com/sparkfun-pro-micro-rp2040.html) を各 1 枚。左右とも USB-C の奥行きは 15.45 mm。背面から底へ続く指掛けと基板裏の覆いを設ける。主基板裏に高さ 3.5 mm の 12 ピンコンスルー各 2 列で着脱。GP4・5・22 で行を選択。マイコンの補助ケーブルは不要。[U1 の取り付け](docs/mcu-fit.md)・[USB の断面図](images/usb-access.png)。左右主基板は [JLCPCB 標準条件](docs/plan.md#主基板の製造公差) で 2 層 FR-4、板厚 1.60 mm、U1 は Ø0.85 mm の丸穴 |
| 左のダイヤル | EC12 互換 2 基。基準部品は Bourns PEC12R-4222F-S0024 |
| 右の表示器 | [XIAO nRF52840 Plus 搭載 IPS タッチ液晶](https://wiki.seeedstudio.com/getting_started_1.47_inch_touch_display_nrf52840/) を仮採用。縦 172 × 320 px。XIAO は表示・タッチ専用で、右主基板の [J3 丸ピンソケット](docs/display.md#接続と操作) に差し込む。表示基板に 6604P-40G-121、主基板に 6604S-40 を各 6 極はんだ付け |
| トラックボール | 左 Ø25 mm・右 Ø34 mm。各 3 点ベアリング支持。球頂は机から約 31.3 mm・35.0 mm（足なし） |
| センサー | 各側 PMW3610DM-SUDU と LM18-LSI。試作では [IC を手はんだ](docs/sensor.md#pmw3610-の手はんだ)。専用子基板 17.4 × 28.4 mm、6 極 0.5 mm ピッチ FFC。**J2 の 1 番は 1.8 V 専用** |
| ケース | 左幅 142 mm・右幅 147.25 mm、前下がり 4°。Tadpole マウント。球受けは底ケース、画面の窓枠は右上カバーと一体。液晶は黄銅スペーサー 2 個と中央の別体樹脂座 2 個で右プレートに固定 |
| 左右間 | GP23、RP2040 PIO 半二重。分割は J1、一体型は JB1 を使用。[左右接続の仕様](docs/prototype.md#電気設計) |
| PC 接続 | 左右どちらかの RP2040 に USB-C を 1 本だけ接続する設計。どちらの給電方向も実機評価待ち |

**左右同時の USB 接続と、通電中の TRRS・接続基板・J3・FFC の着脱は禁止です。** XIAO の USB を使う場合も、先に全電源を外し、表示基板を J3 から完全に抜きます。初回は表示基板を外し、左右をつなぐ前に各側を単体で確認します。

## 使用する設計データ

部位ごとに版番号が異なります。下表の組み合わせで 1 台分です。センサー子基板は同じものを 2 枚使います。

| 基板 | 版・枚数 | 設計・照合用ファイル |
| --- | --- | --- |
| 左主基板 | RGB × 1 | [KiCad](hardware/left/dialume.kicad_pro) ・ [部品表](hardware/left/parts.csv) ・ [原寸図](hardware/left/fit.svg) |
| 右主基板 | RGB × 1 | [KiCad](hardware/right/dialume.kicad_pro) ・ [部品表](hardware/right/parts.csv) ・ [表裏原寸図](hardware/right/fit.svg) ・ [表示回路の実装図](hardware/right/display.svg) |
| センサー子基板 | Rev.1F × 2 | [KiCad](hardware/sensor/dialume.kicad_pro) ・ [部品表](hardware/sensor/parts.csv) ・ [原寸図](hardware/sensor/fit.svg) |

- [ケース・プレート・試験片](mechanical/README.md)　平板プレートは厚さ 1.50 mm、Tadpole は片側 6 点。[左 DXF](mechanical/left-plate.dxf) と [右 DXF](mechanical/right-plate.dxf) を用意します。右は主基板とプレートの[補強用黄銅柱](docs/spacers.md) 2 本、表示器の[支持用黄銅柱](docs/display.md#プレートへの固定) 2 本を使います。
- [Vial-QMK](firmware/dialume/)　左右の RP2040 用です。初回は単体で書き込みます。配列とマクロを左右別々に保存し、更新で保存形式が変わった場合や全消去後に復元します。以後は左右をつないだまま、書き込む側のみに USB を挿し、認識直後に左 Q＋Esc または右 Y＋P を 2 秒長押しします。[操作条件](docs/firmware.md)。[表示用スケッチ](firmware/touch/touch.ino) は XIAO 専用です。
- [キー配置](layout/dialume.json) ・ [基板と機構の設定](hardware/design.json) ・ [再生成と検査](docs/build.md)

[製造確認用 Gerber・ドリル](manufacturing/gerber/) ・ [片面 PCBA の BOM・CPL と手実装一覧](manufacturing/pcba/)。主基板は裏面、センサー基板は表面を指定します。FFC コネクタ J2 は全 4 個、保護ダイオード D91 は左右とも工場実装の指定です。発注時の部品在庫、反転実装と基板端の工場確認、外観承認は未了です。

## 立体で確認する

[4° 版の 3D プレビュー](preview/Dialume-Rev1E2.html) を WebGL 2 対応ブラウザで開き、「RGB 表」「RGB 裏」で発光位置と実装面を、「俯瞰」で組立状態を確認します。水色は位置表示で、実際の明るさは未確認です。

[視点ごとの操作](docs/views.md) ・ [親指列とトラックボール](docs/thumb.md)

## 設計・試作の資料

| 確認したいこと | 資料 |
| --- | --- |
| 端子、部品、ベアリングとねじ | [試作仕様](docs/prototype.md) ・ [裏面のセンサー電源配置](hardware/supply.svg) |
| 画面の保持、J3 の着脱、タッチ操作 | [右カバーとタッチ液晶](docs/display.md) ・ [端子断面と原寸図](hardware/right/leads.svg) |
| 球とレンズ、ケースを閉じるときの配線 | [光学系](docs/sensor.md) ・ [FFC の取り回し](docs/closure.md) |
| 電源と安全性、実機での合否判定 | [電源評価](docs/power.md) ・ [発注前・納品後チェック](docs/checklist.html) ・ [組み立てと初回試験](docs/bringup.md) |
