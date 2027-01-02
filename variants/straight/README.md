# Dialume Straight

左右のキー列を横一直線にそろえ、左右のプレートを独立して支える一体型案です。外寸は約290 × 103 × 39 mm。上カバーはノブから液晶まで緩やかにつながります。

![組立イメージ](smooth/render-work/smooth3D-small.png)

| 造形方法 | データ | 確認方法 |
| --- | --- | --- |
| 一体造形 | [上カバーと底ケース](smooth/README.md) | [3Dモデル](smooth/smooth.html) ・ [GLB](smooth/smooth.glb) |
| A1 miniで分割造形 | [左右のSTL・試験片・接着手順](a1-mini/README.md) | [分解操作](a1-mini/A1-mini.html) ・ [分解図](a1-mini/assembly.png) |

HTMLはダウンロードしてWebGL 2対応ブラウザで開きます。どちらも組み上がりは同じ形です。実物の嵌合と耐久性は未確認です。

## 組み立て

[共通の主基板と組立方法](../../docs/prototype.md)を参照。左右とも J1 を未実装にし、JB1 を[接続基板](bridge/README.md)でつなぎます。[一体型の部品表](bridge/straight-bom.csv)と左右共通の[製造手順](../../manufacturing/README.md)を併用してください。

## 再現方法

プロジェクトのルートから、[生成環境](../../docs/build.md)で実行します。上カバーと底ケースを再生成する場合は verify.py に `--generate` を加えます。

```sh
export PYTHONPATH="$PWD/scripts:$PWD/variants/straight/smooth"
cd variants/straight
(cd bridge && python3 link.py && python3 nets.py && python3 routing.py && python3 fab.py && python3 power.py && python3 bom.py && python3 drawing.py && python3 plan.py)
(cd smooth && python3 verify.py && python3 visual.py && python3 preview.py)
(cd bridge && python3 fit.py)
(cd a1-mini && python3 split.py && python3 recheck.py && python3 diagram.py && python3 viewer.py)
```
