# 設計資料と再検証

[作る人向けの手順](../../README.md) ・ [未確認の項目](../review.md)

設計を変更するときに使う図面、計算の前提、検査方法です。ここに記した公称値とシミュレーション結果は実測値ではありません。

| 調べたいこと | 資料 |
|---|---|
| 再生成と試験 | [実行手順](../build.md) ・ [検査結果と限界](review.md) ・ [スクリプト](../../scripts/) |
| 部品と基板 | [型番と出典](sourcing.md) ・ [製造公差と材料](plan.md) ・ [端距離・向き・面付け](pcba.md) |
| 回路と制御 | [端子表](prototype.md) ・ [電圧・電流](power.md) ・ [RGB](rgb.md) ・ [ファーム](firmware.md) |
| プレートとケース | [寸法と剛性](case.md) ・ [USB とマイコン](mcu-fit.md) ・ [補強柱](spacers.md) ・ [液晶](display.md) |
| トラックボール | [球径と軸の公差](ball.md) ・ [センサーとレンズ](sensor.md) ・ [FFC と光学距離](closure.md) |
| ケース別の検証 | [水平](flat.md) ・ [一体型](straight.md) ・ [接続基板](bridge.md) ・ [一体造形](smooth.md) ・ [分割造形](mini.md) |

変更した箇所の生成元と出力をそろえ、リポジトリのルートで `python3 scripts/check_docs.py` を実行します。製造用ファイルの確認は [製造手順](../../manufacturing/README.md) を参照してください。
