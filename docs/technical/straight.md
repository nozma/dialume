# Dialume Straight　再現方法

プロジェクトのルートから、[生成環境](../build.md)で実行します。上カバーと底ケースを再生成する場合は verify.py に `--generate` を加えます。

```sh
export PYTHONPATH="$PWD/scripts:$PWD/variants/straight/smooth"
cd variants/straight
(cd bridge && python3 link.py && python3 nets.py && python3 routing.py && python3 fab.py && python3 power.py && python3 bom.py && python3 drawing.py && python3 plan.py)
(cd smooth && python3 verify.py && python3 visual.py && python3 preview.py)
(cd bridge && python3 fit.py)
(cd a1-mini && python3 split.py && python3 recheck.py && python3 diagram.py && python3 viewer.py)
```
