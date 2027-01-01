# RGB 試作の製造データ

3 設計とも **発注前レビュー用**。各設計を分けて扱う。必要数は左右各 1 枚、子基板 2 枚。工場の最低発注数、面付け、部品の調達状況、実装面の受理は未確認。

| 設計 | 基板製造用の 1 セット | 裏面実装候補 | 工場実装から外すもの |
|---|---|---|---|
| 左主基板 | [left](gerber/left/) | [BOM](pcba/left/BOM.csv)・[CPL](pcba/left/CPL.csv) | [手作業](pcba/left/manual.csv) |
| 右主基板 | [right](gerber/right/) | [BOM](pcba/right/BOM.csv)・[CPL](pcba/right/CPL.csv) | [手作業・未実装](pcba/right/manual.csv) |
| センサー子基板 1D | [sensor](gerber/sensor/) | [BOM](pcba/sensor/BOM.csv)・[CPL](pcba/sensor/CPL.csv) | [手作業](pcba/sensor/manual.csv) |

## ファイルの扱い

- Gerber は基板別のフォルダー内の 11 ファイルで 1 組。銅箔・マスク・シルク・ペーストの表裏と外形の計 9 層、PTH・NPTH のドリル 2 種。表面のペーストは空。主基板は 1.60 mm、2 層 FR-4、銅厚 35 µm、コンスルー穴 Ø0.85 mm は標準条件の試作とし、納品後に嵌合を確認する。
- 実装は Economic 片面の裏面を想定。同じ設計の BOM と CPL だけを組にする。manual.csv は組立用で、工場への実装指示に使わない。D91、J1、J2、丸ピン類、PMW3610 などは手実装。JP1・JP2 は初期開放、右 R20 は未実装・短絡禁止。
- [総部品表](../hardware/prototype-bom.csv)は 1 組の部材確認用。実装品の調達数量は実装枚数とロスを含めて見積もる。[部品の型番・調達条件](../docs/sourcing.md)と照合し、代替や手実装への移行時は回路・BOM・CPL・ペーストを一緒に更新する。

## 発注前の照合

1. [JLCPCB の実装条件](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service)を確認する。外形から 2.5 mm を下回る可能性のある候補は左 D12・18〜20、L13・14、SW1・2・4〜7・12・17・18・20、右 D12・14・16〜18、L13・14、SW1・3・4・16、子基板全 12 点。銅箔の端距離と部品搬送の余裕は別項目。工具穴・搬送辺・内側切り欠きと分割位置を工場で確認する。
2. 左右計 38 個の LED 開口は 3.90 × 3.50 mm、角 R0.40。左 L12 は縦向き。SK6812MINI-EA の推奨ランド 0.75 × 0.82 mm、中心 X±2.775、Y±0.755 mm。開口と自部品の銅端との公称間隔 0.45 mm。逆実装部品の供給方向、吸着、ペースト量、開口公差と実装可否は未承認。
3. [工場の実装プレビュー](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly)を [左実寸図](../hardware/left/fit.svg)・[右実寸図](../hardware/right/fit.svg) と比較する。[CPL](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) は EasyEDA 型番別の実装面を基準にした候補。工場の基準角度は別途照合する。USB 側を上にして裏から見ると、LED の 1 番 VDD は標準で右上、180°品は左下、左 L12 は右下。上面視 0/90/180° は CPL 180/90/0°。左 D3 と右 D2 は帯が奥、C39 は正極が奥。ダイオードの帯が各行側、D92 は R6 側。ソケットの凹側を軸穴へ向け、左 SW17 のみ 180°回転する。
4. 工場の在庫・費用、本人の外観確認、試作判断が済むまで発注保留。実負荷や起動時の表示給電条件は [電源の確認手順](../docs/power.md) に従う。

## 再生成

[環境構築](../docs/build.md)後、リポジトリのルートで `sh scripts/check.sh` を実行する。KiCad 10 の CLI で ERC・DRC・回路図照合を実施し、部品表・実装座標・Gerber・ドリル・実寸図を更新する。出力前後の手編集は維持されない。全工程が正常終了した出力だけをレビューに使う。生の作画ファイル、ジョブ情報、検査ログは work/ に置き、共有対象に含めない。
