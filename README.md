# Dialume

左右の親指でトラックボールを操作する、38 キーの有線キーボードです。左にダイヤルを 2 個、右にタッチ液晶を置き、各キーの下にフルカラー LED を入れます。

![4° の分割型。左に小さな球とダイヤル、右に大きな球と液晶](images/angle-small.png)

**初号機の発注前です。** 画像は組み立て予想図です。標準ファームは液晶への給電を止めています。画面と RGB の同時使用は実機での確認が残っています。

## 形を選ぶ

分割型と一体型には同じ左右 1 組の主基板を使います。標準ケースは手前が低い 4°。傾斜を脚で調節したい場合は [水平版](variants/flat169/README.md) を選べます。

| 使い方 | 左右のつなぎ方 | 4° のプレビュー |
|---|---|---|
| 左右を自由に置く | 4 極 TRRS ケーブル | [分割型](preview/Dialume-Rev1E2.html) |
| 横一列で使う | 内蔵の接続基板 | [一体型](variants/straight/smooth/smooth.html) ・ [構成](variants/straight/README.md) ・ [A1 mini で分割造形](variants/straight/a1-mini/README.md) |

HTML は保存してブラウザで開いてください。[表示の切り替え](docs/views.md) ・ [分割型の GLB](preview/Dialume-Rev1E2.glb) ・ [配列と仕様](docs/prototype.md)

## 作る順序

1. [発注前に決めること](docs/plan.md) と [部品表](docs/sourcing.md) を確認します。
2. [基板の発注データ](manufacturing/README.md) と [ケース・プレートの加工データ](mechanical/README.md) を選びます。
3. [組み立て手順](docs/bringup.md) に沿って、[初回書き込み](docs/firmware.md) と [通電確認](docs/power.md) を進めます。
4. [基本操作と配列変更](docs/usage.md) を試します。

**PC につなぐ USB は左右どちらか 1 本だけ。** 左右の接続や内部配線を変える前に USB を抜きます。通常のファーム更新では左右をつないだままにできます。

[印刷用チェックシート](docs/checklist.html) ・ [残っている確認](docs/review.md) ・ [設計と再検証の資料](docs/technical/README.md)
