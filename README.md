# Dialume

Dialume は、左右の親指でトラックボールを操作できる有線分割キーボードです。左側には押し込み式のダイヤルを 2 基、右側には縦型の 1.47 インチタッチ液晶を配置します。名前はダイヤルの **Dial** と画面の光を表す **Lume** に由来します。

[![Dialume の組立モデル。左にダイヤル 2 基、右にタッチ液晶、手前に径の異なるトラックボール](images/angle-small.png)](docs/display.md)

**試作設計中。基板発注・実機通電は保留しています。** 画像の画面表示は操作イメージです。標準構成では右基板の R20 を実装せず、画面は点灯しません。左右判定に失敗した場合の給電許可と、表示を外した場合の UART 受信入力に[未解決の課題](docs/review.md)があります。

[3D プレビュー](preview/Dialume-Rev1E2.html) ・ [組立モデル（GLB）](preview/Dialume-Rev1E2.glb) ・ [試作前レビュー](docs/review.md) ・ [発注前チェックシート](docs/checklist.html)

## 配列と操作

![基本レイヤーの配列図。左20キー、右18キー。水色が低背スイッチ、橙がロータリーエンコーダ](images/layout.svg)

- **38 キー**にエンコーダの押し込み 2 個を加え、キーマトリクスは計 40 入力です。親指の 5 キーは Gateron Low Profile 3.0、ほかの 33 キーは MX 互換です。FFC を避けるため、**左 SW12 と右 SW14 は 3 ピン MX** を使います。
- 左の上ダイヤルは音量調整とミュート、下ダイヤルはスクロールと再生・一時停止です。左親指の Fn を押している間は、数字・矢印・マウスボタンを使えます。[初期キーマップ](firmware/dialume/keymaps/vial/keymap.c)
- 両方の球をポインターとして使う設定で起動します。画面の給電評価後は、中央のタップで右球をスクロールに切り替え、上下スワイプで感度を 5 段階に変える想定です。[表示内容と通信仕様](docs/display.md#接続と操作)

## ハードウェア

| 項目 | 設計内容 |
| --- | --- |
| キー配置 | 19 mm ピッチ。左 20・右 18。親指列は左 3・右 2。全スイッチはんだ付け |
| メインコントローラー | 左右に [RP2040 Pro Micro 16 MB](https://electronicwork.shop/items/6a683812700833161eb2bcff) を各 1 枚。主基板裏に 13 ピンのコンスルー各 2 列で着脱 |
| 左のダイヤル | EC12 互換 2 基。基準部品は Bourns PEC12R-4222F-S0024 |
| 右の表示器 | [XIAO nRF52840 Plus 搭載 IPS タッチ液晶](https://wiki.seeedstudio.com/getting_started_1.47_inch_touch_display_nrf52840/) を仮採用。縦 172 × 320 px。XIAO は表示・タッチ専用で、右 RP2040 と 5 線で接続 |
| トラックボール | 左 Ø25 mm・右 Ø34 mm。各 3 点ベアリング支持。球頂は机から約 31.3 mm・35.0 mm（足なし） |
| センサー | 各側 PMW3610DM-SUDU と LM18-LSI。専用子基板 16 × 24 mm、6 極 0.5 mm ピッチ FFC。**J2 の 1 番は 1.8 V 専用** |
| ケース | 左幅 142 mm・右幅 147.25 mm、前傾 2°。Tadpole マウント。球受けは底ケース、画面の窓枠は右上カバーと一体。液晶は裏から別体の押さえ枠で固定 |
| 左右間 | 4 極ストレート TRRS。GP23、RP2040 PIO 半二重。右ジャックは基板裏面、左右とも奥向き |
| PC 接続 | 左右どちらかの RP2040 に USB-C を 1 本だけ接続する設計。どちらの給電方向も実機評価待ち |

**左右同時の USB 接続と、通電中の TRRS・J3・FFC の着脱は禁止です。** XIAO の USB を使う場合も、先に全電源を外し、J3 の 5 本すべてを切り離します。初期状態では両側の JP1・JP2 を開放してください。

## 使用する設計データ

部位ごとに版番号が異なります。下表の組み合わせで 1 台分です。センサー子基板は同じものを 2 枚使います。

| 基板 | 版・枚数 | 設計・照合用ファイル |
| --- | --- | --- |
| 左主基板 | Rev.1C × 1 | [KiCad](hardware/left/dialume.kicad_pro) ・ [部品表](hardware/left/parts.csv) ・ [原寸図](hardware/left/fit.svg) |
| 右主基板 | Rev.1E × 1 | [KiCad](hardware/right/dialume.kicad_pro) ・ [部品表](hardware/right/parts.csv) ・ [表裏原寸図](hardware/right/fit.svg) |
| センサー子基板 | Rev.1C × 2 | [KiCad](hardware/sensor/dialume.kicad_pro) ・ [部品表](hardware/sensor/parts.csv) ・ [原寸図](hardware/sensor/fit.svg) |

- [ケース・プレート・試験片](mechanical/README.md)　右上カバーは **Rev.1E.2**。液晶には同じ版の押さえ枠を使います。
- [Vial-QMK](firmware/dialume/)　左右の RP2040 用です。[表示用スケッチ](firmware/touch/touch.ino) は XIAO 専用です。
- [キー配置](layout/dialume.json) ・ [基板と機構の設定](hardware/design.json) ・ [再生成と検査](docs/build.md)

## 立体で確認する

[HTML をダウンロード](preview/Dialume-Rev1E2.html)して WebGL 2 対応ブラウザで開くと、透明度 70% で右の液晶まわりを表示します。「全体に戻す」で左右を表示し、「ケース透過」で外観と内部を切り替えられます。「厚みを強調」は視線方向の奥行きを使うため、色から実際の肉厚は測れません。

[視点ごとの操作と静止画](docs/views.md) ・ [親指列とトラックボール](docs/thumb.md)

![同じ透明度での比較。左は均一な透過、右は厚みを強調](preview/thickness.png)

## 設計・試作の資料

| 確認したいこと | 資料 |
| --- | --- |
| 端子、部品、ベアリングとねじ | [試作仕様](docs/prototype.md) ・ [裏面のセンサー電源配置](hardware/supply.svg) |
| 画面の保持、J3 の 5 本、タッチ操作 | [右カバーとタッチ液晶](docs/display.md) ・ [配線図](images/j3.svg) |
| 球とレンズ、ケースを閉じるときの配線 | [光学系](docs/sensor.md) ・ [FFC の取り回し](docs/closure.md) |
| 電源と安全性、実機での合否判定 | [電源評価](docs/power.md) ・ [発注前チェック](docs/checklist.html) ・ [組み立てと初回試験](docs/bringup.md) |
