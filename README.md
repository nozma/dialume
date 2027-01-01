# Dialume

Dialume は、左右の親指でトラックボールを操作できる有線キーボードです。左側には押し込み式のダイヤルを 2 基、右側には縦型の 1.47 インチタッチ液晶を配置します。名前はダイヤルの **Dial** と画面の光を表す **Lume** に由来します。

[![Dialume の組立モデル。左にダイヤル 2 基、右にタッチ液晶、手前に径の異なるトラックボール](images/angle-small.png)](docs/display.md)

**試作設計中。基板発注・実機通電は保留しています。** 画像の画面表示は操作イメージです。XIAO は基板間 8.80 mm を維持し、Neltron の丸ピン 6 極で着脱します。自然に嵌合した高さを測り、ソケット下の絶縁板で調整します。[部品・断面と組み立て手順](docs/display.md#接続と操作) を参照してください。両主基板は RGB 版。USB は左右どちらか 1 本で使う設計です。画面の電源は右の 2 信号で制御します。標準構成では R20 を実装せず、表示通信も停止します。標準版は左右どちらの USB でも 38 灯を使う設計です。[左右接続での液晶評価](docs/rgb.md) では両方向とも画面の起動確認後に RGB を併用します。画面を点灯させる前に、[給電・信号・機構の実機試験](docs/review.md) が必要です。

[3D プレビュー](preview/Dialume-Rev1E2.html) ・ [組立モデル（GLB）](preview/Dialume-Rev1E2.glb) ・ [試作前レビュー](docs/review.md) ・ [発注前・納品後チェックシート](docs/checklist.html)

[試作の判断・材料・費用](docs/plan.md) ・ [部品表](hardware/prototype-bom.csv) ・ [予算表](hardware/prototype-cost.csv) ・ [球受け試験片](docs/closure.md#上下を合わせる球受け試験片)

[部品の少量調達](docs/sourcing.md) ／ [無通電での機構試験](docs/fit-review.md) ／ [基板・ファームの検証結果](docs/review.md)

## 一体型と照明の設計検討

[![横一直線の一体型](variants/straight/smooth/render-work/smooth3D-small.png)](variants/straight/README.md)

- [Dialume Straight](variants/straight/README.md) は左右を横一列に配置した一体型案です。[一体造形用](variants/straight/smooth/README.md)と [A1 mini 用の分割造形](variants/straight/a1-mini/README.md)を用意しています。接続基板用の穴は現行の主基板に未反映です。
- [SK6812MINI-EA と電源](docs/rgb.md)を左右の主基板・実装データ・ファームウェアに反映しました。打鍵時は少数のキーを明るく光らせ、同時点灯が多い場合は左右ごとに減光します。[比較モデル](studies/rgb-ea/README.md) は設計根拠の参照用です。

## 配列と操作

![基本レイヤーの配列図。左20キー、右18キー。水色が低背スイッチ、橙がロータリーエンコーダ](images/layout.svg)

- **38 キー**にエンコーダの押し込み 2 個を加え、キーマトリクスは計 40 入力です。親指の 5 キーは Gateron Low Profile 3.0、ほかの 33 キーは MX 互換です。FFC を避けるため、**左 SW12 と右 SW14 は 3 ピン MX** を使います。
- 左の上ダイヤルは音量調整とミュート、下ダイヤルはスクロールと再生・一時停止です。左親指の Fn を押している間は、数字・矢印・マウスボタンを使えます。[初期キーマップ](firmware/dialume/keymaps/vial/keymap.c)
- 両方の球をポインターとして使う設定で起動します。画面の給電評価後は、中央のタップで右球をスクロールに切り替え、上下スワイプで感度を 5 段階に変える想定です。[表示内容と通信仕様](docs/display.md#接続と操作)

## ハードウェア

| 項目 | 設計内容 |
| --- | --- |
| キー配置 | 19 mm ピッチ。左 20・右 18。親指列は左 3・右 2。全 38 キー交換式。29 MX と親指 5 個は裏面ソケット、マイコンと重なる MX 4 個は Mill-Max |
| [個別照明](docs/rgb.md) | 38 灯。Vial から単色・色変化を設定。初期消灯。表示試験版では電流をさらに制限 |
| メインコントローラー | 左右に [SparkFun Pro Micro RP2040 16 MB（DEV-18288）](https://www.sparkfun.com/sparkfun-pro-micro-rp2040.html) を各 1 枚。主基板裏に 12 ピンのコンスルー各 2 列で着脱。GP4・5・22 で行を選択。マイコンの補助ケーブルは不要。[U1 の取り付け](docs/mcu-fit.md)。左右主基板は [JLCPCB 標準条件](docs/plan.md#主基板の製造公差) で 2 層 FR-4、板厚 1.60 mm、U1 は Ø0.85 mm の丸穴 |
| 左のダイヤル | EC12 互換 2 基。基準部品は Bourns PEC12R-4222F-S0024 |
| 右の表示器 | [XIAO nRF52840 Plus 搭載 IPS タッチ液晶](https://wiki.seeedstudio.com/getting_started_1.47_inch_touch_display_nrf52840/) を仮採用。縦 172 × 320 px。XIAO は表示・タッチ専用で、右主基板の [J3 丸ピンソケット](docs/display.md#接続と操作) に差し込む。表示基板に 6604P-40G-121、主基板に 6604S-40 を各 6 極はんだ付け |
| トラックボール | 左 Ø25 mm・右 Ø34 mm。各 3 点ベアリング支持。球頂は机から約 31.3 mm・35.0 mm（足なし） |
| センサー | 各側 PMW3610DM-SUDU と LM18-LSI。試作では [IC を手はんだ](docs/sensor.md#pmw3610-の手はんだ)。専用子基板 16 × 24 mm、6 極 0.5 mm ピッチ FFC。**J2 の 1 番は 1.8 V 専用** |
| ケース | 左幅 142 mm・右幅 147.25 mm、前傾 2°。Tadpole マウント。球受けは底ケース、画面の窓枠は右上カバーと一体。液晶は黄銅スペーサー 2 個と中央の別体樹脂座 2 個で右プレートに固定 |
| 左右間 | 4 極ストレート TRRS。GP23、RP2040 PIO 半二重。[左右のジャック](images/ports-small.png) はいずれも基板裏面・奥向き |
| PC 接続 | 左右どちらかの RP2040 に USB-C を 1 本だけ接続する設計。どちらの給電方向も実機評価待ち |

**左右同時の USB 接続と、通電中の TRRS・J3・FFC の着脱は禁止です。** XIAO の USB を使う場合も、先に全電源を外し、表示基板を J3 から完全に抜きます。初期状態では両側の JP1・JP2 を開放してください。

## 使用する設計データ

部位ごとに版番号が異なります。下表の組み合わせで 1 台分です。センサー子基板は同じものを 2 枚使います。

| 基板 | 版・枚数 | 設計・照合用ファイル |
| --- | --- | --- |
| 左主基板 | RGB × 1 | [KiCad](hardware/left/dialume.kicad_pro) ・ [部品表](hardware/left/parts.csv) ・ [原寸図](hardware/left/fit.svg) |
| 右主基板 | RGB × 1 | [KiCad](hardware/right/dialume.kicad_pro) ・ [部品表](hardware/right/parts.csv) ・ [表裏原寸図](hardware/right/fit.svg) ・ [表示回路の実装図](hardware/right/display.svg) |
| センサー子基板 | Rev.1D × 2 | [KiCad](hardware/sensor/dialume.kicad_pro) ・ [部品表](hardware/sensor/parts.csv) ・ [原寸図](hardware/sensor/fit.svg) |

- [ケース・プレート・試験片](mechanical/README.md)　左右の上カバーと左底ケースは **Rev.1G**。左右の[平板プレート（左 1E.4、右 1E.6）](mechanical/README.md#平板プレート-rev1e4) は厚さ 1.50 mm。切り出し用の DXF（[左](mechanical/left-plate.dxf)・[右](mechanical/right-plate.dxf)）と STL を用意しました。液晶は [長さ 3.5 mm の黄銅スペーサー](docs/display.md#プレートへの固定) で右プレートに固定します。[左右の Tadpole 取付部](mechanical/README.md#右プレートの補強) は各 6 点。液晶横も独立した丸い形状です。その下では [黄銅スペーサー 2 個と M2 ねじ 4 本](docs/spacers.md) で主基板とプレートをつなぎます。右は専用の穴がある RGB 版の主基板 を使います。
- [Vial-QMK](firmware/dialume/)　左右の RP2040 用です。初回は単体で書き込みます。配列とマクロを左右別々に保存し、更新で保存形式が変わった場合や全消去後に復元します。以後は TRRS をつないだまま、書き込む側のみに USB を挿し、認識直後に左 Q＋Esc または右 Y＋P を 2 秒長押しします。[操作条件](docs/firmware.md)。[表示用スケッチ](firmware/touch/touch.ino) は XIAO 専用です。
- [キー配置](layout/dialume.json) ・ [基板と機構の設定](hardware/design.json) ・ [再生成と検査](docs/build.md)

[製造確認用 Gerber・ドリル](manufacturing/gerber/) ・ [裏面 PCBA の BOM・CPL と手実装一覧](manufacturing/pcba/)。発注時の LED 在庫、反転実装と基板端の工場確認、外観承認は未了です。

## 立体で確認する

[3D プレビュー](preview/Dialume-Rev1E2.html) を WebGL 2 対応ブラウザで開き、「RGB 表」「RGB 裏」で発光位置と実装面を、「俯瞰」で組立状態を確認します。水色は位置表示で、実際の明るさは未確認です。

[視点ごとの操作と静止画](docs/views.md) ・ [親指列とトラックボール](docs/thumb.md)

![同じ透明度での比較。左は均一な透過、右は厚みを強調](preview/thickness.png)

## 設計・試作の資料

| 確認したいこと | 資料 |
| --- | --- |
| 端子、部品、ベアリングとねじ | [試作仕様](docs/prototype.md) ・ [裏面のセンサー電源配置](hardware/supply.svg) |
| 画面の保持、J3 の着脱、タッチ操作 | [電池コネクタの確認図](images/battery-small.png) ・ [右カバーとタッチ液晶](docs/display.md) ・ [端子対応](images/j3.svg) ・ [端子断面と原寸図](hardware/right/leads.svg) |
| 球とレンズ、ケースを閉じるときの配線 | [光学系](docs/sensor.md) ・ [FFC の取り回し](docs/closure.md) |
| 電源と安全性、実機での合否判定 | [電源評価](docs/power.md) ・ [発注前・納品後チェック](docs/checklist.html) ・ [組み立てと初回試験](docs/bringup.md) |
