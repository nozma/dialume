# Dialume Straight

左右のキー列を横一直線にそろえ、左右のプレートを独立して支える一体型案です。外寸は約290 × 103 × 39 mm。上カバーはノブから液晶まで緩やかにつながります。

![組立イメージ](smooth/render-work/smooth3D-small.png)

| 造形方法 | データ | 確認方法 |
| --- | --- | --- |
| 一体造形 | [上カバーと底ケース](smooth/README.md) | [3Dモデル](smooth/smooth.html) ・ [GLB](smooth/smooth.glb) |
| A1 miniで分割造形 | [左右のSTL・試験片・接着手順](a1-mini/README.md) | [分解操作](a1-mini/A1-mini.html) ・ [分解図](a1-mini/assembly.png) |

HTMLはダウンロードしてWebGL 2対応ブラウザで開きます。どちらも組み上がりは同じ形です。実物の嵌合と耐久性は未確認です。

## 主基板との関係

[内部接続の検討](bridge/README.md)では、分割型のTRRSジャックと排他で4極コンスルーを配置し、左右両方のコントローラーを残します。接続基板は仮形状です。現行の製造データには追加穴がなく、ケースを造形しただけでは一体型を組み上げられません。

## 再現方法

リポジトリのルートで、[分割型の生成環境](../../README.md)と同じPython環境を使用します。基準コミットは f78cc42。既存のSTLやスクリプトに依存するので、基準以外で再生成した場合は干渉や表示を再確認してください。

```sh
export PYTHONPATH="$PWD/scripts:$PWD/variants/straight/smooth"
cd variants/straight
(cd smooth && python3 verify.py && python3 visual.py && python3 preview.py)
(cd a1-mini && python3 split.py && python3 recheck.py && python3 diagram.py && python3 viewer.py)
(cd bridge && python3 nets.py && python3 routing.py && python3 power.py && python3 drawing.py)
```

画像の再生成にはMitsubaが必要です。bridge/plan.py は環境変数 FONT_REGULAR と FONT_BOLD に日本語フォントのファイルを指定して実行します。check_view.py は Node.js と CHROME に指定したブラウザを使います。a1-mini/check_slice.py では BAMBU_CLI にBambu Studioの実行ファイル、BAMBU_BBL に付属BBLプロファイルのフォルダを指定し、STL名を拡張子なしで渡します。スライス結果は一時フォルダ内だけで扱います。
