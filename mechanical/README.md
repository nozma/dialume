# ケースと試験片

[全体仕様](../README.md) ・ [表示部の仮組み](../docs/display.md) ・ [FFC と球受け](../docs/closure.md)

STL は mm 単位。各部品のファイル名にある left と right は使用時の左右を示す。左右で球径、センサー角度、端子、上カバーが異なるので、反転コピーは使わない。

| 用途 | 左 | 右 |
| --- | --- | --- |
| 底ケース・下段の球受け | [tray](left-tray.stl) | [tray](right-tray.stl) |
| 上カバー・上段の球受け | [cover](left-cover.stl) | [cover Rev.1E.2](right-cover.stl) |
| スイッチプレート | [plate](left-plate.stl) | [plate](right-plate.stl) |
| 親指の前縁カバー | [trim](left-trim.stl) | [trim](right-trim.stl) |
| 任意の絶縁フィルム型紙 | [film](left-film.svg) | [film](right-film.svg) |
| 液晶の裏側の押さえ枠 | — | [retainer](right-retainer.stl) |

ケース固定は片側 M2.5×16 を 6 本。右の押さえ枠だけ別に M2×4 の低頭ねじ 2 本と短型インサート 2 個を使う。画面の表側の枠はカバーと一体。球受けの固定ねじは不要。previous 以下は旧形状の比較用で、本体の印刷対象から外す。

## 全体を印刷する前の確認

1. [共通試験片](fit-test.stl) と低背スイッチ用の [基板側](glp3-pcb-test.stl)・[プレート側](glp3-plate-test.stl) で爪、穴、押下時の戻りを確認する。
2. [左](left-seat-test.stl) と [右](right-seat-test.stl) の球受けで、子基板の着座と軸の保持を確認する。下段だけの試験片では上段を含む球の保持と抜き差しは判定できない。
3. [28 上](mount-28-cover.stl) と [28 下](mount-28-tray.stl)、[62 上](mount-62-cover.stl) と [62 下](mount-62-tray.stl) を組にしてインサートの圧入と締結を試す。
4. [液晶部試験片](right-display-test.stl) と本体用の右 retainer で爪・位置決め・ねじ・ガラス周囲を確認する。実際の曲面に合わせ、サポートの取り残しや細い壁の欠落をスライサーで点検する。
5. [組み立て治具](service-block.stl) は主基板を一時的に 10 mm 浮かせるために使う。FFC の反力と表示用配線の引っ掛かりは全体で確認する。ねじで無理に閉じない。
