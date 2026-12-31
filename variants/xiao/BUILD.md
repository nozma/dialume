# カバー Rev.1E.2・主基板 Rev.1E の再生成と検査

このディレクトリを起点とする。設計ファイルを再生成する場合は手修正を含まない作業用コピーを使う。左側の表示用にはリポジトリ上位の左 STL が必要。

## 基板・機構

Python 3.11、C++17、KiCad 10 を使用。3D 表示用の生成には Mitsuba の LLVM バックエンドが必要。

```sh
mkdir -p work
python3 -m venv work/env
. work/env/bin/activate
python -m pip install manifold3d==4.0.0 numpy==2.4.6 scipy==1.17.1 trimesh==5.2.6 shapely==2.2.0 pillow==13.0.0 mitsuba==3.10.0 mapbox-earcut==2.1.0
c++ -std=c++17 -O3 scripts/route.cpp -o work/route
python scripts/electronics.py
python scripts/schematic.py
sh scripts/check.sh
python scripts/check_display.py
python scripts/test_sensor.py
DIALUME_CLOSURE=1 DIALUME_THUMB=1 python scripts/mechanics.py
for part in tray cover plate trim; do cp "../../mechanical/left-$part.stl" mechanical/; done
python scripts/appearance.py ramp mount wiring touch angle top jack
python scripts/makehtml.py
```

出力モデルは work/Dialume.html と work/Dialume.glb。work/Dialume-thickness.html は同じモデルを「一体型カバー」の視点・透明度 70% で開く。HTML は WebGL 2 対応ブラウザで開く。「一体型カバー」で上面、「液晶の固定」で裏面、「液晶の配線」で主基板の端を回る経路を確認できる。

「ケース透過」を押すと、上カバーと底ケース（球受けを含む）の透明度が初回は 70% になる。スライダーで 0%（不透明）から 100%（非表示）まで調整できる。ボタンで不透明と直前の透過設定を切り替えられる。視点を変えても透明度は維持され、チェックを外した部品は表示されない。「底面」で FFC や基板の配置を確認しやすい。

透過中は「厚みを強調」が標準で有効。手前の樹脂の表面から視線が最初に抜ける面までの距離に応じて色と透け方を変え、内壁と段差の輪郭を明るく描く。斜めから見ると距離が伸びるため、色の濃さは実際の肉厚を示す目盛りではない。奥に離れている壁の厚みは加算しない。「厚みを強調」を外すと手前の面だけを均一に透過する。

## ファームウェア

- [上位の Vial-QMK 環境](../../docs/build.md) と同じソースとサブモジュールを別途用意する。新規の作業用 Vial-QMK ツリーを環境変数 QMK_HOME で指定し、既存の同名フォルダーがない状態で実行する。
- [Seeed nRF52 Boards](https://wiki.seeedstudio.com/getting_started_1.47_inch_touch_display_nrf52840/) 1.1.13、CMSIS 5.7.0、Seeed_GFX2 1.0.0 を使用。XIAO nRF52840 **Plus** を選び、D11/D12 と LCD の配列が一致することを確認する。通常の Arduino CLI ではパッケージ作成に追加ツールが必要な場合がある。

```sh
cp -R firmware/dialume "${QMK_HOME:?}/keyboards/dialume_xiao"
(cd "$QMK_HOME" && make SKIP_VERSION=yes SKIP_GIT=yes dialume_xiao:vial)
arduino-cli compile --fqbn Seeeduino:nrf52:xiaonRF52840Plus firmware/touch
```

## 今回の検査範囲

- 右主基板は 94 部品、63 ネット。KiCad で ERC、ゾーン再充填付き DRC、未配線、回路図との照合は各 0 件。KiCad の通常の無効項目は対象外。部品実寸とピン番号を検査するには実物との照合が必要。
- 右上カバー、液晶押さえ枠、確認用試験片を再生成し、[README](README.md) の干渉検査、既存の球の取り外し、軸サービス、親指周辺の検査が完了。左の機構は既存 STL を使用。表示ハーネスは理想経路を検査。現物の反力・組み付けは未評価。
- check_display.py は右 J1 の裏面実装・端子配置・位置決め穴と J3、電源、UART とファームの接続定義を照合し、配線図を生成。test_sensor.py は実装を模擬 GPIO と UART に接続し、センサー初期化、異常応答、左右の処理分離、操作、感度、破損フレーム、タイムアウト、給電許可の条件を検査。両方とも合格。
- Vial-QMK は標準版と右単体評価用の条件付き版を UF2 までビルド。XIAO は Arduino CLI でコンパイルと ELF リンクまで確認。検証時は DFU ZIP と UF2 の後処理を対象外とした。配布物にバイナリは含めない。書き込み、実際のタッチ方向・通信・給電、印刷、発注は未実施。
