# Dialume Straight　中央を一体化したケース

[操作できるプレビュー](smooth.html)　[斜め上](render-work/smooth3D-small.png)　[上面](render-work/smooth0-small.png)　[中央](render-work/smoothClose-small.png)　[背面](render-work/smoothRear-small.png)

一体型の外観検討用。幅289.8 mm、開き角0°。上カバーと底ケースはそれぞれ一部品。中央の幅12.95 mmで表面をつなぎ、液晶側の高さに合わせた。背面のTRRS開口をなくし、USB開口、プレート、ボール、画面とキーの配置は維持した。

組立姿勢の [上カバー](smooth-cover.stl) と [底ケース](smooth-tray.stl) は位置照合用。造形の向きやサポートは未設定。CADではSTL再読込後の閉じたメッシュ、両者の重なり、左右各6支持点、中央のねじ穴、左右各27姿勢での内側プレートの逃げを確認。中央の接続部は仮の占有領域で、部品の嵌合、両側の組み込み手順、反り、接続基板による打鍵感への影響は未検証。

基準はf78cc42。表示用の基板・キャップ等には簡略形状を含む。CAD用Python環境でプロジェクトのscriptsディレクトリをPYTHONPATHに設定し、このフォルダでverify.py、visual.py、preview.pyの順に実行。HTMLの動作試験にはNode.jsとCHROMEに指定したブラウザを使用する。
