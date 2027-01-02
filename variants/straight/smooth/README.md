# Dialume Straight　中央を一体化したケース

[3Dプレビュー](smooth.html) ・ [GLB](smooth.glb) ・ [斜め上](render-work/smooth3D-small.png) ・ [上面](render-work/smooth0-small.png) ・ [中央](render-work/smoothClose-small.png) ・ [背面](render-work/smoothRear-small.png)

幅289.8 mm、開き角0°、前下がり4°。左右のキーを横一列に並べ、中央の幅12.95 mmで液晶側に向かって高さをつなぐ。通常33キーはMX、親指5キーはGrey Heron。全38か所で南向きのMX用ソケットを使う。画面、キャップ、基板上の部品は概形。

[上カバー](smooth-cover.stl) と [底ケース](smooth-tray.stl) は各1部品で、共通の組立姿勢とする。造形方向、サポートは未指定。家庭用プリンター向けの [分割造形版](../a1-mini/README.md) は同じ外形を使う。

左右ともJ1は空け、JB1に [中央の接続基板](../bridge/README.md) を取り付ける。背面はUSB開口だけを設けた。USBは左右いずれか1本を接続する。組立時には無給電で基板同士を平行に支え、ブリッジが中央の溝に入ることを確認してから上カバーを取り付ける。

## 検証範囲

- STLを再読込し、各1体の閉じた形状、上下の重なり、左右各6か所の支持点、中央のねじ穴を確認した。
- 底ケースに JB1 の各列用に幅 3.6 × 長さ 12 mm、底位置 Z=−8.15 mm の逃げを設ける。XYZ各軸の変位を−0.35、0、+0.35 mmとする27姿勢で、ケースとの最小隙間は接続基板の概形で0.30 mm、USBプラグで0.75 mm（[USB の挿抜](../../../docs/mcu-fit.md)）。幅14 mm、厚さ6 mm以下の直線形状でつまみ長26 mm以上を推奨。接続基板は左右同時変位での確認。独立した沈み込みによるねじれ、端子の嵌合、反り、打鍵感は未確認。
- プレビューの「接続基板 1枚」と「接続部とマイコン」で基板配置を確認できる。緑の部品は接続基板とコンスルーを一体で表した干渉確認用の形状。

プロジェクトの `scripts` とこのディレクトリを `PYTHONPATH` に設定する。このディレクトリで `python3 verify.py` を実行すると現在のSTLを照合できる。CADからSTLを再生成する場合は `python3 verify.py --generate` を使う。続いて `python3 visual.py`、`python3 preview.py` の順に実行する。HTMLの操作試験はNode.jsと環境変数 `CHROME` に指定したブラウザで `python3 check_view.py` を実行する。
