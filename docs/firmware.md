# ファームウェアの書き込み

左右とも同じ **標準版** を使います。液晶の給電は停止、RGB は初期状態で消灯です。

## 標準版を作る

[Vial-QMK](https://github.com/vial-kb/vial-qmk) とサブモジュールを作業用の work/qmk に用意します。QMK CLI、GNU Make、Arm GNU Toolchain が必要です。[ビルド環境と確認方法](build.md#vial-qmk) を参照し、Dialume のルートで実行します。

```sh
export VIAL_QMK_HOME="$PWD/work/qmk"
python3 scripts/rgbfw_build.py
```

使うファイルは `work/rgbfw_normal.uf2` です。表示評価用のファイルは [液晶を試すとき](display.md) だけ使います。

## 初回と復旧

マイコン単体で BOOT を押しながら USB データケーブルを挿します。すでにつないでいる場合は BOOT を押しながら RESET を押して離します。RPI-RP2 ドライブに UF2 をコピーし、自動再起動を待ちます。もう 1 枚にも同じファイルを書き込みます。

## USB を挿した後に更新モードへ入る

1. [Vial の設定](usage.md) を左右別々に保存します。左右の接続はそのままにして、書き込む側だけ USB で PC につなぎます。
2. 認識後いったん全キーを離します。**10 秒以内の最初の打鍵** で、下の 2 キーをほぼ同時に押し、ほかのキーに触れず 2 秒保持します。

| USB の位置 | 初期配列での位置 |
|---|---|
| 左 | Q ＋ Esc |
| 右 | Y ＋ P |

3. RPI-RP2 が現れたらキーを離し、UF2 をコピーします。再起動後、USB を抜いて両側の電源が落ちてから反対側も更新します。

配列を変えても位置は同じです。押す間隔が 120 ms 以上だと通常入力になります。失敗したら USB を抜いてやり直してください。

[普段の操作](usage.md) ・ [表示評価版と開発用の試験](technical/firmware.md)
