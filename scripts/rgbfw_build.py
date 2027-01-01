"""Build each Dialume variant from a clean, disposable copy of Vial-QMK."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'work'
MODES = ('normal', 'LINK_PROBE', 'RIGHT_BENCH', 'SPLIT_BENCH')


def qmk_source():
    source = Path(os.environ.get('VIAL_QMK_HOME', WORK / 'qmk')).expanduser().resolve()
    if not (source / 'quantum/vial.c').is_file():
        raise SystemExit('Set VIAL_QMK_HOME to a Vial-QMK checkout with its submodules.')
    return source


def build():
    source = qmk_source()
    if source in (WORK, *WORK.parents):
        raise SystemExit('Use a dedicated Vial-QMK tree outside the build output directory.')
    WORK.mkdir(exist_ok=True)

    def ignore(directory, names):
        skip = {'.git', '.build', '.cache', '.venv', '__pycache__'}
        if Path(directory) == source / 'keyboards':
            skip.add('dialume')
        return skip | {name for name in names if name.endswith(('.uf2', '.elf'))}

    for mode in MODES:
        with TemporaryDirectory(dir=WORK, prefix='rgbfw_') as temp:
            qmk = Path(temp) / 'qmk'
            shutil.copytree(source, qmk, ignore=ignore)
            shutil.copytree(ROOT / 'firmware/dialume', qmk / 'keyboards/dialume')
            env = dict(os.environ, QMK_HOME=str(qmk), GIT_CEILING_DIRECTORIES=temp)
            options = [f'DIALUME_{name}={"yes" if mode == name else "no"}' for name in MODES[1:]]
            print(f'Building {mode}', flush=True)
            subprocess.run(['make', '-j4', 'SKIP_GIT=yes', 'SKIP_VERSION=yes', 'dialume:vial', *options],
                           env=env, cwd=qmk, check=True)
            target = qmk / '.build/dialume_vial'
            symbols = subprocess.check_output(['arm-none-eabi-nm', target.with_suffix('.elf')], text=True)
            present = {line.split()[-1] for line in symbols.splitlines() if line.strip()}
            assert {'dial_rgb_start', 'ws2812_flush', 'vialrgb_set_value'} <= present
            assert ('dial_probe_task' in present) == (mode in ('LINK_PROBE', 'SPLIT_BENCH'))
            assert ('uart_init' in present) == (mode in ('RIGHT_BENCH', 'SPLIT_BENCH'))
            shutil.copyfile(target.with_suffix('.uf2'), WORK / f'rgbfw_{mode}.uf2')
            print(f'{mode} OK', flush=True)


if __name__ == '__main__':
    build()
