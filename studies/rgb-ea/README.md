# SK6812MINI-EA の電源・輝度検討

[光度目標・電力試算・制御モデル](target125/README.md) ／ [左の配置](left-dual.svg) ／ [右の配置](right-dual.svg) ／ [座標](positions.csv)

[現行設計](../../docs/rgb.md)とは独立した比較モデル。回路、配線、実装指示、ファームの量産適用は未検証。[OPSCO C5378731](https://jlcpcb.com/partdetail/OPSCOOptoelectronics-SK6812MINIEA/C5378731)の[メーカー資料](https://atta.szlcsc.com/upload/public/pdf/source/20260416/06649CDD3352A94368C5FAB79FAACA32.pdf)を基に、裏面反転実装で左20個、右18個。表示は右の昇降圧と共用する。未検証の表示電源は開放。製造データから独立した検討用で、発注には使わない。

## 回路候補

```text
DEV-18288 の F1 と D2 → RAW → JP1 / U2 → TRRS → U3 / JP1 → 他方の RAW
各 RAW → Di → U13 → Rs 1 Ω → BUFIN → TPS631000 → 4.83 V → LEDとU14のB側
                               │                     └ 右のみ R20(DNP) → U7 → U8 → XIAO
                               └ 330 µF と 22 µF → GND
```

- [DEV-18288](https://cdn.sparkfun.com/assets/4/a/6/d/6/SparkFun_Pro_Micro_RP2040_Schematic.pdf)のF1 0.5 A、D2、GP29のU13制御、U14のレベル変換、センサーの1.8 V系は維持。U2とU3は両方向に既存の別リングを使う。通電中TRRS着脱、両USB同時給電、表示側USBの併用は対象外。FW更新はTRRS接続のままUSBを片側ずつ切り替える。
- 両側U2のR4を[82 kΩ](https://jlcpcb.com/partdetail/18528-0805W8F8202T5E/C17840)へ。R22は210 kΩを維持。[TPS2553-1](https://www.ti.com/lit/ds/symlink/tps2553-1.pdf)の式に初期1%と温度分100 ppm/K×105 Kを見込み、U2は約281～372 mA、U7は約108～154 mA。U2は相手側の保護で、USB全体の制限は別に必要。
- Diは[LM66100](https://www.ti.com/lit/ds/symlink/lm66100.pdf)のCEを自分の出力に接続。U13の入力側に置き、入力消失時に蓄積した電荷がRAWに戻るのを抑える。瞬時逆流と再起動時の残留電圧は別途確認。Rsは1 Ω、0805で0.125 W以上のパルス許容が確認できる品を選ぶ。試算の損失は位相平均であり起動・故障時の定格は別。
- Cbuf1は各側[6TPE330MAP](https://industrial.panasonic.com/ww/products/pt/poscap/models/6TPE330MAP)を1個。公称6.3 V 330 µF、初期−20%で264 µF。温度、経年、ESR、配線インダクタンスの全条件は含まない。蓄電を変換器の入力側に置くことでRsの直流電圧降下をLED側で補える。出力に大容量を直付けする際の変換器の容量上限も避ける。USB直結は禁止。
- ICは[TPS631000DRLR](https://www.ti.com/lit/ds/symlink/tps631000.pdf)。MODE Low、LX1–LX2に1 µH DFE252012P-1R0M=P2。P2・P3はFB上86.6 kΩ・下10 kΩ、0.1%・25 ppm/K。温度差65 KとFB誤差から4.759～4.901 V。負荷変動やリップルは別。近接のCiに22 µF、Co1・2に各22 µF。[CL21A226MAQNNNE特性図](https://media.soselectronic.com/KatList/Samsung/CL21A226MAQNNNE-ds.pdf)から5 V時40%残存、初期0.8、温度0.85を仮定すると5.98/11.97 µF。必要実効値4.2/7.95 µFとの比較に限る。
- 既存U13から各LEDまでの正側配線の最大経路は銅厚35 µm、20℃の計算で左0.195、右0.173 Ω。新規配線では帰路も含めて電圧降下を再計算する。例として20灯×3色×14.5 mAに静止20 mAが重なると0.89 A。合成0.20 Ωなら最遠端は4.759−0.178＝4.581 Vで、4.50 Vまで約81 mVしかない。白の同時ONは短時間でも出力応答の確認が必要。昇降圧ICのスイッチ電流上限は出力電圧を保証しない。

## 再現

配置比較は Git の 06b6a6a の設計環境でリポジトリのルートから `PYTHONPATH=scripts python3 studies/rgb-ea/board.py` を実行する。座標と図は電源部品の占有範囲。部品間隔や組み立ての検査は指定の基準設計に依存する。電気モデル単独の再現方法は[光度目標](target125/README.md)を参照。
