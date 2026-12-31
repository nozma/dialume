# 設計データの再生成と検査

[FFC の閉じ方とレンズ位置の確認](closure.md)。環境構築後、`work/env/bin/python scripts/lm18.py` でレンズの座標・包絡・基板開口を検査。機構の全姿勢検査は `DIALUME_CLOSURE=1 DIALUME_THUMB=1 work/env/bin/python scripts/mechanics.py` で実行する。左右それぞれ `closure poses OK 67` と `cover descent OK 51` と表示され、正常終了することを確認する。

KiCad 10.0.9、C++17、Python 3.11 で検証。以下は POSIX シェル用。リポジトリ直下で実行する。生成コマンドは同名の設計ファイルを置換するため、手修正のある場合は作業用コピーを使う。KiCad 編集前は左右と子基板のプロジェクトを別々に開き、GND ゾーンを再充填する。

## 基板・機構

```sh
mkdir -p work
python3 -m venv work/env
work/env/bin/python -m pip install manifold3d==4.0.0 numpy==2.4.6 trimesh==5.2.6 scipy==1.17.1 shapely==2.2.0 pillow==13.0.0 mitsuba==3.10.0 mapbox-earcut==2.1.0
. work/env/bin/activate
c++ -std=c++17 -O3 scripts/route.cpp -o work/route
c++ -std=c++17 -O3 -DSENSOR scripts/route.cpp -o work/fine
python3 scripts/test_sensor.py
python3 scripts/render_layout.py
python3 scripts/fw_config.py
python3 scripts/electronics.py
python3 scripts/schematic.py
python3 scripts/templates.py
python3 scripts/sensor_power.py
python3 scripts/lm18.py
DIALUME_CLOSURE=1 DIALUME_THUMB=1 work/env/bin/python scripts/mechanics.py
work/env/bin/python scripts/verify_slots.py
sh scripts/check.sh
python3 scripts/review.py
```

- 入力は layout/dialume.json と hardware/design.json。外形、配線グリッド、配線順、印刷クリアランスには Rev.1 専用の定数もある。変更時は自動配線の成否と周囲の形状を再確認する。座標は PCB の外形左奥基準。KiCad 上では XY とも 25 mm 加算。
- check.sh は ERC・DRC・回路図照合のほか、左右給電の接続モデルと右 J1・J3・表示回路を検査する。違反時は停止し、正常時は images/j3.svg も更新する。work/fab-check 内は KiCad の生出力。review.py は3基板の部品穴とビアの位置・径・個数、外形、左右のマトリクスの整合性を検査し、日時やプロジェクト識別子を除いた 7 層分の作画ファイルとドリル 2 種を work/review-only のleft、right、sensor の各フォルダに作る。銅箔は 2 層。発注承認済みのファイルではない。試作時は上書き後の古いファイルを混ぜない。
- STL は mm 単位。スライサーで各部品を個別にベッド面に置く。cover は支持レール一体型。右カバー Rev.1E.2 には right-retainer が必要。seat-test は試験用。ケースと保持部は全て左右別。fit-test と glp3-*-test は左右共通の試験片。

## Vial-QMK

[Vial-QMK](https://github.com/vial-kb/vial-qmk) のリビジョン `3e23f3339aaff5ccdd6d392b9b2aae29d3cbc9e8` 相当のソース、対応サブモジュール、QMK CLI、GNU Make、Arm GNU Toolchain が別途必要。既存のキーボードを含まない作業用ツリーを work/qmk に準備して実行する。

```sh
mkdir -p work/qmk/keyboards
cp -R firmware/dialume work/qmk/keyboards/
(cd work/qmk && QMK_HOME="$PWD" make SKIP_VERSION=yes SKIP_GIT=yes dialume:vial)
python3 scripts/review.py work/qmk/.build/dialume_vial.uf2
```

同一 UF2 を両側に使う。USB 列挙でマスターを判定し、左右は GP5/GP28 の空き交点で判別。右だけ D92 を付け、行列マスクでキー入力から除外する。GP19 を左右判定や電源制御に使わない。フラッシュ容量 16 MB 設定と実装チップ・ブートローダの適合は実機で確認する。試作用 VID/PID と Vial UID は配布前に重複と利用条件の確認が必要。

既定配列は QWERTY、左親指の MO(1) で数字・矢印・マウスボタン。両球ともポインター、Vial の解除は Q と P。PMW3610 は専用の pmw3610.c を使用。センサー、UART、感度、通信断、通常の給電許可は test_sensor.py で模擬検査する。左右誤判定時の動作は [要対策](review.md)。

## XIAO 用ファームウェア

[Seeed nRF52 Boards](https://wiki.seeedstudio.com/getting_started_1.47_inch_touch_display_nrf52840/) 1.1.13、CMSIS 5.7.0、Seeed_GFX2 1.0.0 と Arduino CLI を別途用意する。対象は XIAO nRF52840 **Plus**。検査済みの範囲はコンパイルと ELF リンクまで。DFU ZIP・UF2 作成には追加のツールが必要な場合がある。

```sh
arduino-cli compile --fqbn Seeeduino:nrf52:xiaonRF52840Plus firmware/touch
```

標準版では R20 未実装で液晶は消灯する。書き込み・給電の前提は [表示部の試験計画](display.md#給電と試作前の判定) を参照。バイナリは同梱しない。

## CAD 画像とビューア

機構の生成後、上で用意した環境で実行する。レンダリングには Mitsuba の LLVM バックエンドが必要。

```sh
python scripts/optical_view.py
python scripts/appearance.py ramp mount wiring touch angle top jack
python scripts/makehtml.py
```

- 光学系の 4 視点は `work/optics/`、組み立て図は `work/views/` に出力する。レンズ、IC、コネクタ、配線は仮モデル。FFC の経路は `hardware/design.json` の bend_profiles を使う。
- `work/Dialume.glb` と `work/views/angle-small.png` が HTML 生成の入力。出力は `work/Dialume.html` と、液晶周辺を透過表示して開く `work/Dialume-thickness.html`。[収録したプレビュー](views.md) は後者。確認後に必要なファイルだけを images と preview へ反映する。
