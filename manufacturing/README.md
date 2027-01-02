# JLCPCB に渡すファイル

1 台分は左 1 枚、右 1 枚、センサー 2 枚です。2 台分の実装なら順に 2・2・4 枚。[基板製造は通常各 5 枚から、実装は各 2 枚から](../docs/technical/pcba.md#公開条件と実装データ)。面付け時はパネル数と個片数を区別します。

| 基板 | 製造用 | Economic 片面 | 実装用 | 手元で使う一覧 |
|---|---|---|---|---|
| 左 | [Gerber](gerber/left/) | Bottom 139 点 | [BOM](pcba/left/BOM.csv)・[CPL](pcba/left/CPL.csv) | [手作業](pcba/left/manual.csv) |
| 右 | [Gerber](gerber/right/) | Bottom 154 点 | [BOM](pcba/right/BOM.csv)・[CPL](pcba/right/CPL.csv) | [手作業](pcba/right/manual.csv) |
| センサー 1F | [Gerber](gerber/sensor/) | Top 13 点 | [BOM](pcba/sensor/BOM.csv)・[CPL](pcba/sensor/CPL.csv) | [手作業](pcba/sensor/manual.csv) |

1. それぞれ **別の注文** にし、各 Gerber フォルダー内のドリルを含む 11 ファイルを ZIP にします。2 層 FR-4、板厚 1.6 mm、銅厚 35 µm、緑のレジスト。マイコンの穴は標準加工で仕上がり径 0.85 mm を狙います。
2. 同じ行の BOM（型番）と CPL（位置・面・向き）を別途指定します。手作業一覧と総部品表は渡しません。
3. 一体型だけ [接続基板](../variants/straight/bridge/gerber/) を別に用意します。7 ファイルで 1 組、2 層、**厚さ 0.8 mm**、工場実装なしです。

## 個片の端距離

[端距離の図](../images/pcba-edges.svg) で左右の主基板は部品本体から端まで最小約 2.62 mm です。ソケットの金具まで含めると最小約 1.72 mm の見込みです。工場がどこまでを本体として扱うか、見積と実装プレビューで確認します。

**センサー基板は要確認です。** 17.4 × 28.4 mm の個片に、端から 2.5 mm 未満の受動部品が 12 点あります。最小は約 0.45 mm。[面付けの例](../images/sensor-panel.svg) は説明図です。見積で搬送用の枠、分割位置と部品の間隔を確認し、個片の端条件も受理されるまで確定しません。

## 発注前の照合

- 部品の在庫、必要数と予備、総額を確認します。FH12、SK6812MINI-EA、MX ソケットは Economic 対応品を選んでいます。
- [左](../hardware/left/fit.svg)・[右](../hardware/right/fit.svg)・[子基板](../hardware/sensor/fit.svg) と工場の最終配置を照合します。LED は開口からキー側に発光、ソケットはピン穴、FFC は差込口と 1 番を合わせます。左右の D91 と右 R20（0 Ω）も工場実装です。
- [部品別の向きと照合図](../docs/technical/pcba.md#向きと工程条件) ・ [部品表](../docs/sourcing.md) ・ [届いたら](../docs/bringup.md)
