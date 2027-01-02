# RGB 試作の製造データ

**発注前レビュー用。** 左右主基板各 1 枚、センサー基板 2 枚。一体型だけ [接続基板](../variants/straight/bridge/link.kicad_pcb) 1 枚を別途用意する。接続基板は厚さ 0.80 mm、2 層、端子間 30.35 mm、Ø0.85 mm 8 穴で手実装。[接続基板の Gerber とドリル](../variants/straight/bridge/gerber/)は主基板と混ぜず、別に扱う。

| 設計 | 基板製造用の 1 セット | 片面実装候補 | 工場実装から外すもの |
|---|---|---|---|
| 左主基板 | [left](gerber/left/) | [BOM](pcba/left/BOM.csv)・[CPL](pcba/left/CPL.csv) | [手作業](pcba/left/manual.csv) |
| 右主基板 | [right](gerber/right/) | [BOM](pcba/right/BOM.csv)・[CPL](pcba/right/CPL.csv) | [手作業・未実装](pcba/right/manual.csv) |
| センサー子基板 1F | [sensor](gerber/sensor/) | [BOM](pcba/sensor/BOM.csv)・[CPL](pcba/sensor/CPL.csv) | [手作業](pcba/sensor/manual.csv) |

## ファイルの扱い

- 一体型の接続基板は `variants/straight/bridge/fab.py` が出力する 7 ファイル（6 層とドリル 1 種）で 1 組。
- 左右主基板とセンサーの Gerber は基板別のフォルダー内の 11 ファイルで 1 組。銅箔・マスク・シルク・ペーストの表裏と外形の計 9 層、PTH・NPTH のドリル 2 種。主基板の表面と子基板の裏面はペーストなし。主基板と子基板は 1.60 mm、2 層 FR-4、銅厚 35 µm。主基板のコンスルー穴 Ø0.85 mm は標準条件の試作とし、納品後に嵌合を確認する。
- 実装は Economic 片面。**左右主基板は Bottom、子基板は Top**。同じ設計の BOM と CPL だけを組にする。manual.csv は組立用で、工場への実装指示に使わない。J1、丸ピン類、PMW3610 などは手実装。JP1・JP2 は裏面の銅箔とマスク開口のみ。穴・ペースト・搭載部品なしで初期開放、右 R20 は未実装・短絡禁止。
- [総部品表](../hardware/prototype-bom.csv)は 1 組の部材確認用。実装品の調達数量は実装枚数とロスを含めて見積もる。[部品の型番・調達条件](../docs/sourcing.md)と照合し、代替や手実装への移行時は回路・BOM・CPL・ペーストを一緒に更新する。
- 主基板の J1 と JB1 は排他。分割型は左右の表面に PJ320D、一体型は [JB1 とブリッジ](../docs/prototype.md#電気設計) を使う。右 TP5・TP6 の丸穴は測定用。

## 発注前の照合

1. [JLCPCB の実装条件](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service)で部品本体と基板端に必要な 2.5 mm を確認。外列のソケットやダイオード、LED、子基板は特に注意する。搬送辺・捨て基板・内側開口と分割位置は工場の DFM で確認する。銅箔の端距離とは別条件。ソケット用ランドの銅端から外形までの公称最小距離は左 SW1・7・12・17 と右 SW16 が 1.115 mm、左 SW18 が 1.751 mm、左 SW6・20 が 2.385 mm。工場が金具を含む輪郭で判定する場合は特に確認する。
2. 左右計 38 個の LED 開口は 3.90 × 3.50 mm、角 R0.40。左 L12 は縦向き。SK6812MINI-EA の推奨ランド 0.75 × 0.82 mm、中心 X±2.775、Y±0.755 mm。開口と自部品の銅端との公称間隔 0.45 mm。逆実装部品の供給方向、吸着、ペースト量、開口公差と実装可否は未承認。
3. [工場の実装プレビュー](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly)を [左実寸図](../hardware/left/fit.svg)・[右実寸図](../hardware/right/fit.svg) と比較する。[CPL](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) は EasyEDA 型番別の実装面を基準にした候補。工場の基準角度は別途照合する。USB 側を上にして裏から見ると、LED の 1 番 VDD は標準で右上、180°品は左下、左 L12 は右下。上面視 0/90/180° は CPL 180/90/0°。1N4148W の帯は行側、D92 は R6 側。C39 は正極が奥。
   - 全38個の [C41430893](https://jlcpcb.com/partdetail/HanElectricity-CPG151101S1116/C41430893) は Bottom、CPL 0°。上面基準の軸中心から X−0.635、Y−3.81 mm を実装中心とし、裏面から見て凹側を軸穴へ向ける。Ø3 mm の2穴とボスの重なりを全数照合する。[ソケット図面](https://datasheet.lcsc.com/datasheet/pdf/d953a8b0b623247f3341ebcfbaa2e88f.pdf?productCode=C41430893)に合わせ、上面視で端子 1 は (+6.09, −5.08)、端子 2 は (−7.36, −2.54) mm、双方 2.55 × 2.50 mm の専用ランドとする。
   - J2 は [C202118](https://jlcpcb.com/partdetail/HRS_Hirose-FH12_6S_0_5SH_55/C202118)。基板上面の座標で主基板はケーブル出口が奥、子基板は下端。1 番はすべて上面視で列の左端。CPL は主基板 Bottom 0°、子基板 Top 180°。ライブラリ原点は端子列と固定金具列の中間なので、設計原点から基板座標 Y を主基板 +0.225、子基板 −0.225 mm 補正する。6 端子と固定金具 2 個を同時に重ねて確認する。D91 は C51450、双方向、左右 Bottom 0°。主基板のペースト開口は左 386・右 429、子基板は表 32。
   - **J2 の外周距離**　[ヒロセの図面](../docs/closure.md#部品を決める前に)を基に閉じた本体を幅 7.10、奥行 5.60 mm とし、切り欠きを含む[外形との最短距離](../scripts/edge_review.py)を計算。左右主基板・子基板とも公称 2.80 mm。子基板の出口側は 2.90 mm。中心を固定して幅・奥行を各 0.30 mm 増やした場合も最短 2.65 mm。端子基準の偏り、実装ずれ、外形加工差を含む保証値ではない。ランドから外形までは左右 2.30、子基板 1.50 mm。
   - **面付け・分割の DFM**　2.5 mm は部品本体と外周の条件。内側の LED 窓、端に近いソケット・ダイオード・子基板の受動部品は個別に確認する。子基板外接寸法は 17.4 × 28.4 mm。[Economic の寸法条件](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)、搬送辺・捨て基板とタブ位置を確認し、分割工具が J2 や他の部品に触れず、基板に無理な曲げを掛けずに分割できること。工場受理前は発注保留。未搭載への自動変更は許可しない。
4. 工場の在庫・費用、本人の外観確認、試作判断が済むまで発注保留。実負荷や起動時の表示給電条件は [電源の確認手順](../docs/power.md) に従う。

## 再生成

[環境構築](../docs/build.md)後、リポジトリのルートで `sh scripts/check.sh` を実行する。KiCad 10 の CLI で ERC・DRC・回路図照合を実施し、部品表・実装座標・Gerber・ドリル・実寸図を更新する。出力前後の手編集は維持されない。全工程が正常終了した出力だけをレビューに使う。生の作画ファイル、ジョブ情報、検査ログは work/ に置き、共有対象に含めない。
