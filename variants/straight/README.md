# Dialume Straight

左右のキー列を横一直線にそろえ、左右のプレートを独立して支える一体型案です。外寸は約290 × 103 × 39 mm。上カバーはノブから液晶まで緩やかにつながります。

![組立イメージ](smooth/render-work/smooth3D-small.png)

| 造形方法 | データ | 確認方法 |
| --- | --- | --- |
| 一体造形 | [上カバーと底ケース](smooth/README.md) | [3Dモデル](smooth/smooth.html) ・ [GLB](smooth/smooth.glb) |
| A1 miniで分割造形 | [左右のSTL・試験片・接着手順](a1-mini/README.md) | [分解操作](a1-mini/A1-mini.html) ・ [分解図](a1-mini/assembly.png) |

HTMLはダウンロードしてWebGL 2対応ブラウザで開きます。どちらも組み上がりは同じ形です。実物の嵌合と耐久性は未確認です。

## 組み立て

[共通の主基板と組立方法](../../docs/bringup.md)を参照。左右とも J1 を未実装にし、JB1 を[接続基板](bridge/README.md)でつなぎます。[一体型の部品表](bridge/straight-bom.csv)と左右共通の[製造手順](../../manufacturing/README.md)を併用してください。

[組み立てに戻る](../../docs/bringup.md) ・ [再現方法](../../docs/technical/straight.md)
