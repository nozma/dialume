# Rev.1C の再生成と検査

[FFC の閉じ方とレンズ位置の確認](closure.md)。環境構築後、`work/env/bin/python scripts/lm18.py` でレンズの座標・包絡・基板開口を検査。機構の全姿勢検査は `DIALUME_CLOSURE=1 DIALUME_THUMB=1 work/env/bin/python scripts/mechanics.py` で実行する。左右それぞれ `closure poses OK 67` と `cover descent OK 51` と表示され、正常終了することを確認する。

KiCad 10.0.9、C++17、Python 3.11 で検証。以下は POSIX シェル用。リポジトリ直下で実行する。生成コマンドは同名の設計ファイルを置換するため、手修正のある場合は作業用コピーを使う。KiCad 編集前は左右と子基板のプロジェクトを別々に開き、GND ゾーンを再充填する。

## 基板・機構

```sh
mkdir -p work
python3 -m venv work/env
work/env/bin/python -m pip install manifold3d==4.0.0 numpy==2.4.6 trimesh==5.2.6 scipy==1.17.1
c++ -std=c++17 -O3 scripts/route.cpp -o work/route
c++ -std=c++17 -O3 -DSENSOR scripts/route.cpp -o work/fine
python3 scripts/test_sensor.py
python3 scripts/render_layout.py
python3 scripts/fw_config.py
python3 scripts/electronics.py
python3 scripts/schematic.py
python3 scripts/templates.py
python3 scripts/sensor_power.py
DIALUME_CLOSURE=1 DIALUME_THUMB=1 work/env/bin/python scripts/mechanics.py
work/env/bin/python scripts/verify_slots.py
sh scripts/check.sh
python3 scripts/review.py
```

- 入力は layout/dialume.json と hardware/design.json。外形、配線グリッド、配線順、印刷クリアランスには Rev.1 専用の定数もある。変更時は自動配線の成否と周囲の形状を再確認する。座標は PCB の外形左奥基準。KiCad 上では XY とも 25 mm 加算。
- check.sh は ERC・DRC・回路図照合を実行し、違反時は停止。work/fab-check 内は KiCad の生出力。review.py は3基板の部品穴とビアの位置・径・個数、外形、左右のマトリクスの整合性を検査し、日時やプロジェクト識別子を除いた 7 層分の作画ファイルとドリル 2 種を work/review-only のleft、right、sensor の各フォルダに作る。銅箔は 2 層。発注承認済みのファイルではない。試作時は上書き後の古いファイルを混ぜない。
- STL は mm 単位。スライサーで各部品を個別にベッド面に置く。cover は支持レール一体型。旧 west / east は使用しない。seat-test は試験用。ケースと保持部は全て左右別。fit-test と glp3-*-test は左右共通の試験片。

## Vial-QMK

[Vial-QMK](https://github.com/vial-kb/vial-qmk) のリビジョン `3e23f3339aaff5ccdd6d392b9b2aae29d3cbc9e8` 相当のソース、対応サブモジュール、QMK CLI、GNU Make、Arm GNU Toolchain が別途必要。検証時はローカルのソースを作業用に展開したため Git 管理外の警告あり。既存のキーボードを含まない作業用ツリーを work/qmk に準備して実行する。

```sh
mkdir -p work/qmk/keyboards
cp -R firmware/dialume work/qmk/keyboards/
(cd work/qmk && QMK_HOME="$PWD" make SKIP_VERSION=yes SKIP_GIT=yes dialume:vial)
python3 scripts/review.py work/qmk/.build/dialume_vial.uf2
```

同一 UF2 を両側に使う。USB 列挙でマスターを判定し、左右は GP5/GP28 の空き交点で判別。右だけ D92 を付け、行列マスクでキー入力から除外する。GP19 を左右判定や電源制御に使わない。フラッシュ容量 16 MB 設定と実装チップ・ブートローダの適合は実機で確認する。試作用 VID/PID と Vial UID は配布前に重複と利用条件の確認が必要。

既定配列は QWERTY、左親指の MO(1) で数字・矢印・マウスボタン。両球ともポインター、Vial の解除は Q と P。PMW3610 は専用の pmw3610.c を使用。旧 PAW3222 ファイルは著作権表示とともに保存し、ビルド対象から除外。子基板も check.sh の対象。review-only の製造プレビューは左右主基板のみ。

## センサーの CAD 表示

機構の生成後に Pillow、Mitsuba 3、Shapely、mapbox-earcut を追加し、同じ Python 環境で `python scripts/optical_view.py` を実行すると work/optics に 4 視点の PNG を出力する。図中のレンズ・IC・コネクタ・FFC は仮モデル。画像合成と日本語の見出しは別工程。scripts/ffc.py は hardware/design.json の bend_profiles から曲げ経路を復元する。


## 球受け一体型の確認

旧 carrier と旧 east / west は不要。左・右の tray、plate、cover、trim が本体。seat-test と mount-28／62 は試験片。service-block は組み立て治具。過去のスロット試験片と旧チェックシートPNGは使用しない。現行版は [チェックシートHTML](checklist.html)。

表示環境を準備し、リポジトリ直下で以下を実行すると、橙のFFCを含む work/Dialume.glb と単体表示用 work/Dialume.html を生成する。

```sh
work/env/bin/python scripts/appearance.py angle
work/env/bin/python scripts/makehtml.py
```

単体表示の「左FFC」「右FFC」で配線とスイッチ脚を下から確認できる。主基板・底ケースは初期非表示。レイヤーを切り替えて周辺形状を確認する。配線図の形状は静止時の一例。フィット確認用の原寸図は `scripts/templates.py` で左右主基板と共通子基板の各フォルダに生成する。


Rev.1Cでは主基板の裏面にU4〜U6を実装する。ビューアの「1.8 V電源・信号変換」で位置を確認できる。両端J2は1.8 V専用。旧UF2、旧主基板、旧子基板との混用は禁止。子基板に旧U2を実装しない。部品選定は現行の各parts.csvを基準にする。
