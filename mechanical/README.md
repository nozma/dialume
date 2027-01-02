# ケースとプレートを作る

標準の 4° 分割型は下表の組み合わせです。[水平版](../variants/flat169/README.md)・[一体型](../variants/straight/smooth/README.md)・[一体型の分割印刷](../variants/straight/a1-mini/README.md) は各ページでケースを選びます。

| 部品 | 左 | 右 |
|---|---|---|
| 底ケース | [tray](left-tray.stl) | [tray](right-tray.stl) |
| 上カバー | [cover](left-cover.stl) | [cover](right-cover.stl) |
| 親指の前縁カバー | [trim](left-trim.stl) | [trim](right-trim.stl) |
| 親指のガイド | [guide](left-glp-guide.stl) | [guide](right-glp-guide.stl) |
| 厚さ 1.5 mm の平板 | [左 DXF](left-plate.dxf) | [右 DXF](right-plate.dxf) |

プレートは無銅箔 FR-4 の CNC 加工、ケースは PETG での造形を想定しています。プレートと主基板（厚さ 1.6 mm）は厚さが異なります。

右には [液晶の支持座](right-display-seat.stl) を 2 個追加します。[液晶用の柱と絶縁板](../docs/display.md) と [基板固定用の柱](../docs/spacers.md) は別部品です。

## 本体を印刷する前に

[試験片](../docs/fit-review.md) でねじと軸のはまり具合を確認します。倍率 100%、積層 0.10 mm を出発点に、底ケースは底面を下、左上カバーは外観面を上に置きます。右は窓の試験片でサポートと反りを確認してください。

## ケースの固定

- 片側に Tadpole D3.0 80A を 6 個。プレートの下から通し、止まり穴に合わせます。
- 上カバーの裏から M2.5 熱圧入用黄銅インサートを片側 6 個。外径 3.5、長さ 3 mm、下穴径 3.3、深さ 3.65 mm です。
- 底から M2.5×16 を片側 6 本。平座面、頭径 5 mm 以下、高さ 2.1 mm 以下、座金なし。手で合わせてから均等に締めます。球受けはケースと一体です。

[組み立て](../docs/bringup.md) ・ [設計寸法と強度の確認](../docs/technical/case.md)
