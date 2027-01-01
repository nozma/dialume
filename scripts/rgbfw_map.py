"""Generate LED positions from the keyboard layout and the two DIN chains."""
from pathlib import Path
import json

from rgb_board import chains


def generate(fw):
    layout = json.loads((fw / 'keyboard.json').read_text())['layouts']['LAYOUT']['layout']
    keys = []
    for side, start, count in [('left', 0, 20), ('right', 20, 18)]:
        # K1..Kn are normal switches, followed by the two encoder push buttons.
        sequence = chains[side]
        assert sorted(sequence) == list(range(1, count + 1))
        for switch in sequence:
            key = layout[start + switch - 1]
            assert (key['matrix'][0] < 4) == (side == 'left')
            keys.append(key)

    matrix = [['NO_LED'] * 6 for _ in range(8)]
    # QMK animations expect the combined key centres in the range 224 x 64.
    xs, ys = ([k[axis] for k in keys] for axis in ('x', 'y'))
    points = []
    for index, key in enumerate(keys):
        row, col = key['matrix']
        assert matrix[row][col] == 'NO_LED'
        matrix[row][col] = str(index)
        x = round((key['x'] - min(xs)) * 224 / (max(xs) - min(xs)))
        y = round((key['y'] - min(ys)) * 64 / (max(ys) - min(ys)))
        points.append(f'{{{x},{y}}}')

    lines = [
        '// SPDX-License-Identifier: GPL-2.0-or-later',
        '// LED indices follow the two separate DIN chains. Encoders and identification have no LED.',
        'led_config_t g_led_config = {',
        '    {',
    ]
    lines.extend('        {' + ', '.join(row) + '},' for row in matrix)
    lines += ['    },', '    {']
    for i in range(0, len(points), 5):
        lines.append('        ' + ', '.join(points[i:i+5]) + ',')
    lines += ['    },', '    {[0 ... RGB_MATRIX_LED_COUNT-1] = LED_FLAG_KEYLIGHT},', '};', '']
    (fw / 'dial_led_map.h').write_text('\n'.join(lines))


if __name__ == '__main__':
    generate(Path(__file__).resolve().parents[1] / 'firmware/dialume')
