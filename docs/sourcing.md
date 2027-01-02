# 1 台分の部品

分割型は [総部品表 CSV](../hardware/prototype-bom.csv) と [予算表](../hardware/prototype-cost.csv) を使います。一体型は [一体型専用の総部品表](../variants/straight/bridge/straight-bom.csv) を使います。工場実装品は二重に買わず、手元で取り付ける物を [実装面別の一覧](../manufacturing/README.md) と照合します。

| 部位 | 用意するもの |
|---|---|
| 主基板 | 左右各 1 枚。[SparkFun DEV-18288](https://www.switch-science.com/products/7441) 2 枚、XB-3-3.5-12P 4 本、JP14 用耐熱絶縁フィルム |
| 左右接続 | 分割は PJ320D 2 個と 4 極ストレート TRRS。一体は [接続基板と 4 ピン端子](../variants/straight/bridge/README.md) |
| キー | MX 33 個、Gateron LP 3.0 Grey Heron **KS-33BHB10B050NW-G13** 5 個。各 1U キャップ、親指は低背 |
| 左ダイヤル | PEC12R-4222F-S0024 2 個、外径 15.2 mm 以下のノブ 2 個 |
| 光学部 | センサー基板 1F 2 枚、[PMW3610 と LM18-LSI の組](https://shop.talpkeyboard.com/products/pmw3610dm-sudu-lm18-lsi) 2 組、下記 FFC 2 本 |
| 球受け | 25 mm と 34 mm の球各 1 個、DDL-415ZZ 6 個、径 1.5 × 長さ 6 mm の軸 6 本 |
| 右画面 | [XIAO nRF52840 Plus 搭載液晶](https://www.switch-science.com/products/11439) 1 台、[丸ピン・支持部品](display.md) |
| 外装 | [プレート、ケース、ねじ、Tadpole](../mechanical/README.md) と [右の補強柱](spacers.md) |
| PC 接続 | [USB-C データケーブル](mcu-fit.md) 1 本 |

## センサー用 FFC

GCT 05-06-D-0050-A-4-06-4-G 相当。**6 極、0.5 mm ピッチ、異面接点、50 mm**。同じ長さでも接点の面に注意します。

- 全長は左 49.5～50.5 mm、右 48.5～51.5 mm。露出は 3.5 mm 以上。
- 補強板は 4.5～6 mm、右主基板側だけ 7.5 mm まで。[端末の図面と確認方法](technical/sourcing.md#センサー用-ffc)

[購入先と型番の照合](technical/sourcing.md) ・ [2 台分の実装数と予備の目安](pcba-stock.csv) ・ [基板の発注](../manufacturing/README.md)
