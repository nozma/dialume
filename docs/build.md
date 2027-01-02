# 設計データの再生成と検査

[FFC の閉じ方とレンズ位置の確認](technical/closure.md)。環境構築後、`work/env/bin/python scripts/lm18.py` でレンズの座標・包絡・基板開口を検査。機構の全姿勢検査は `DIALUME_CLOSURE=1 DIALUME_THUMB=1 work/env/bin/python scripts/mechanics.py` で実行する。左右それぞれ `closure poses OK 67` と `cover descent OK 51` と表示され、正常終了することを確認する。

KiCad 10.0.9、C++17、Python 3.11 で検証。以下は POSIX シェル用。リポジトリ直下で実行する。生成コマンドは同名の設計ファイルを置換するため、手修正のある場合は作業用コピーを使う。マイコンは各主基板の U1 に割り当て済みの `DEV-18288` を使用する。ライブラリ内の未使用フットプリントに置換しない。KiCad 編集前は左右と子基板のプロジェクトを別々に開き、GND ゾーンを再充填する。

## 基板・機構

```sh
mkdir -p work
python3 -m venv work/env
work/env/bin/python -m pip install manifold3d==4.0.0 numpy==2.4.6 trimesh==5.2.6 scipy==1.17.1 shapely==2.2.0 pillow==13.0.0 mitsuba==3.10.0 mapbox-earcut==2.1.0
. work/env/bin/activate
c++ -std=c++17 -O3 scripts/negotiate.cpp -o work/negotiate
c++ -std=c++17 -O3 -DSENSOR scripts/negotiate.cpp -o work/fine
python3 scripts/fw_config.py
python3 scripts/test_sensor.py
python3 scripts/test_touch.py
python3 scripts/render_layout.py
python3 scripts/electronics.py
python3 scripts/schematic.py
python3 scripts/templates.py
python3 scripts/led_fit_view.py
python3 scripts/j3_fit.py
python3 scripts/sensor_power.py
python3 scripts/lm18.py
DIALUME_CLOSURE=1 DIALUME_THUMB=1 work/env/bin/python scripts/mechanics.py
work/env/bin/python scripts/verify_slots.py
work/env/bin/python scripts/edge_review.py --flex
work/env/bin/python scripts/spacers.py
work/env/bin/python scripts/flat_plates.py
sh scripts/check.sh
python scripts/mx_peg_fit.py
python scripts/split_fit.py
python3 scripts/glp_guide.py
python3 scripts/pcba_fit.py --full
```

- 入力は layout/dialume.json と hardware/design.json。外形、配線グリッド、配線順、印刷クリアランスには Rev.1 専用の定数もある。変更時は自動配線の成否と周囲の形状を再確認する。座標は公称 124 mm 幅の左奥基準（右の J3 部は X=−3.15 mm まで張り出す）。KiCad 上では XY とも 25 mm 加算。templates.py は各基板の原寸図、表示回路の実装図と J3 の原寸図と断面図を生成する。
- parts.csv の Mount_side は部品を載せる面（F＝表、B＝裏、−＝部品なし）。X/Y は上面基準。スルーホールでも本体の取り付け面と穴を分けて扱う。check_fab.py で基板の実装面・位置と照合する。
- [端距離検査](../scripts/pcba_edges.py) は CPL の部品番号を使い、設計座標で本体外形から基板端までの距離を検査する。CPL の座標・面は [実装位置検査](../scripts/inspect_cpl.py) で別に照合する。主基板の 2.5 mm 未満はエラー。子基板は既知の受動部品に限って警告を残す。[検査範囲](technical/pcba.md#個片の端距離) を参照。
- sh scripts/check.sh は ERC・DRC・回路図・全端子・左右給電・表示保護・LED 窓と各層を検証し、[Gerber 9 層とドリル 2 種](../manufacturing/gerber/)・[片面実装用 BOM/CPL と手実装一覧](../manufacturing/pcba/) を更新。work/fab-check は KiCad の生出力。主基板の routing.txt は配線入力のハッシュと配線結果。主基板は配線入力が一致する場合に検査済みの配線を再利用する。work/negotiate 33 で新規探索すると別の経路を得る場合がある。子基板は 0.10 mm グリッドで work/fine 33 を使用する。配線を変更した場合は ERC・DRC、端子対応、電源経路の再検査が必要。
- センサーの向きは主基板基準の回転にケースの前下がり角を加え、机基準の [レイアウト](../layout/dialume.json) と両側の回転行列が一致することを確認する。
- `scripts/glp_guide.py` の `desk mm` 行に、最前列の MX、親指ガイド、前縁カバー外端の設計交点、カバー最高点の順で机面からの高さを出力する。
- `scripts/pcba_fit.py --full` で裏面部品、ソケット、組み立て時の接近、FFC と上カバーの移動を検査する。こて先の仮定と限界は [試作前レビュー](technical/review.md) を参照。
- STL は mm 単位。[本体と試験片](technical/case.md) はスライサーで各部品を個別に配置する。
- scripts/flat_plates.py は左右のプレート、試験片 3 種を STL から DXF に変換する。左奥の MX と Tadpole の試験片も生成する。厚み方向の全形状を中央断面の押し出しと比較し、DXF を再読込して単位、閉じた輪郭の数、穴径の内訳と STL からの輪郭差（0.01 mm 未満）を確認する。左右のすべての MX 開口が独立した 14.10 mm 角で、左 SW13 の手前の縁が最小 1.45 mm 確保されていることも STL と DXF で確認する。加工公差とは別の検査。
- scripts/spacers.py は右プレートから低頭ねじ用の試験片を切り出し、基板両面のパッド・配線・ビア、部品とシルクの概形を検査する。[部材と試験手順](technical/spacers.md) を参照。

### J3 の加工治具と絶縁板

`python3 scripts/j3_fit.py` は 6 穴の絶縁板 DXF と脚を短くする治具の STL・DXF を作り、輪郭と穴を読み戻す。絶縁板は厚さ未定なので DXF のみ。[実測方法](technical/display.md#はんだ付けと挿抜試験) に従い、`python3 scripts/j3_fit.py --fit 8.80 8.25 3.23 1.60` の数値を順に実測板間、自然嵌合高さ、ソケット脚長、主基板厚（mm）に置き換える。表示例は公称値による計算。板厚と脚の突出だけを検査し、接続の良否は判定しない。

## Vial-QMK

[Vial-QMK](https://github.com/vial-kb/vial-qmk) のリビジョン `3e23f3339aaff5ccdd6d392b9b2aae29d3cbc9e8` 相当のソース、対応サブモジュール、QMK CLI、GNU Make、Arm GNU Toolchain が別途必要。既存のキーボードを含まない作業用ツリーを work/qmk に準備して実行する。

```sh
export VIAL_QMK_HOME="$PWD/work/qmk"
python3 scripts/rgbfw_build.py
python3 scripts/rgbfw_verify.py --board
python3 scripts/rgbfw_test.py
```

標準版は同じ UF2 を両側に使う。右単体評価版は右のみ。USB 列挙でマスターを判定し、左右は U12 の Y6 と GP28 の交点で判別し、センサー・画面の初期化前に GP3 の外付け抵抗で照合する。右だけ D92 を付け、行列マスクでキー入力から除外する。GP19 を左右判定や電源制御に使わない。フラッシュ容量 16 MB 設定と実装チップ・ブートローダの適合は実機で確認する。試作用 VID/PID と Vial UID は配布前に重複と利用条件の確認が必要。

[各ビルドの用途とキー操作](technical/firmware.md) を参照。診断は `DIALUME_LINK_PROBE=yes`、右単体評価は `DIALUME_RIGHT_BENCH=yes`、左右評価は `DIALUME_SPLIT_BENCH=yes` のうち一つのみを make に追加する。設定ごとに独立した作業ツリーを使い、同名の UF2 を取り違えない。実機用の標準ビルドではどれも指定しない。

既定配列は QWERTY、左親指の MO(1) で数字・矢印・マウスボタン。両球ともポインター、Vial の解除は Q と P。PMW3610 は専用の pmw3610.c を使用。センサー、UART、感度、通信断、右単体の給電条件は test_sensor.py で模擬検査する。D92 と GP3 が一致しない場合、GP3 の外付け抵抗が開放の場合、サスペンド・復帰も検査する。[試験範囲](technical/review.md) を参照。 test_touch.py は touch.ino の setup・loop と hand.c を模擬 UART で接続する。標準版と通信診断版に表示給電の許可はない。

## XIAO 用ファームウェア

[Seeed nRF52 Boards](https://wiki.seeedstudio.com/getting_started_1.47_inch_touch_display_nrf52840/) 1.1.13、CMSIS 5.7.0、[Seeed_GFX2](https://github.com/Seeed-Studio/Seeed_GFX2) 1.0.0 と Arduino CLI を別途用意する。対象は XIAO nRF52840 **Plus**。ARM GCC 8.5.0 と nrfutil を使用し ELF・HEX・DFU ZIP の生成と ZIP の整合性を確認。XIAO 用 UF2 の生成、実機への転送・起動は未検証。

```sh
arduino-cli compile --fqbn Seeeduino:nrf52:xiaonRF52840Plus firmware/touch
```

標準版では U7 の許可信号を出さず、液晶は消灯する。書き込み・給電の前提は [表示部の試験計画](technical/display.md#給電と試作前の判定) を参照。バイナリは同梱しない。

## CAD 画像とビューア

機構の生成後、上で用意した環境で実行する。レンダリングには Mitsuba の LLVM バックエンドが必要。

```sh
python scripts/optical_view.py
python scripts/appearance.py ramp mount wiring touch angle top jack ports battery mcu
python scripts/makehtml.py
python scripts/test_view_rgb.py
```

- 光学系の 4 視点は `work/optics/`（左右の `*-False.png` が [FFC 図](technical/closure.md) に対応）、組み立て図は `work/views/` に出力する。レンズ、IC、コネクタ、配線は仮モデル。FFC の経路は `hardware/design.json` の bend_profiles を使う。
- work/Dialume.glb と work/views/angle-small.png から HTML を生成し、[プレビュー](views.md) の HTML と GLB にも反映。32 視点の回帰検査には Node.js が必要。

## 発注前の追加検査

上記の環境で、主基板・子基板の parts.csv と本体 STL 生成後に実行する。部品表は上書きされる。価格入力は hardware/prototype-cost.csv に保持する。剛性比較は 0.25 mm 刻みで再計算するためメモリーと時間を要する。

```sh
python scripts/rail_paths.py
python scripts/rgb_budget.py
python scripts/display_budget.py
python scripts/test_power_budget.py
python scripts/test_link_probe.py
python scripts/test_boot_chord.py
python scripts/ball_trial.py
python scripts/trial_view.py
python scripts/compare_stock.py
python scripts/prototype_bom.py
python scripts/check_fab.py
python scripts/check_docs.py
```

[通信診断](technical/display.md#左-usb-状態の診断) は左右に同じ診断版を使う。実際の電源許可は [電源評価](technical/power.md) に従う。

## USB 通路の確認

分割型と一体型のケース生成後に `python3 scripts/usb_access.py` を実行する。短いプラグ用の任意部品と[左右の試験片](technical/mcu-fit.md#開口部の試験片)を出力し、直線プラグ、円筒、グリップの挿抜、指先の空間、隔壁の断面と部品の露出を検査する。日本語フォントファイルを環境変数 `JP_FONT` に指定して `python3 scripts/usb_section.py` を実行すると[断面図](../images/usb-access.png)を生成する。
