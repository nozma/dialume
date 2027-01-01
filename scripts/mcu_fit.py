"""DEV-18288 placement shared by CAD checks and assembly views.

Dimensions in mm, x right, y toward the user, PCB face z=0. Electrical
coordinates from SparkFun EAGLE; heights and overmoulds are fit assumptions.
"""
from electronics import cfg


def location(side):
    # Two rows of twelve. Row 2 lies 3.81 mm from the USB end, row 13 at 31.75.
    return cfg['mcu_center_x'][side], .07 + cfg['mcu_y_shift'][side]


def boxes(side):
    """group, colour, center x/y, base z, width/depth/height."""
    x, y = location(side)
    yield 'MCU', 'spark', x, y+16.51, -5.70, 17.78, 33.02, 1.6
    for sign in (-1, 1):
        yield 'Header', 'board', x+sign*7.62, y+17.78, -4.10, 2.54, 30.48, 2.50
    for i in range(4):
        yield 'JP14', 'gold', x+1.778*(i-1.5), y+1.651, -4.10, .9, 3, .005
    yield 'Film', 'film', x, y+2.5, -4.095, 10, 5, .055
    yield 'MCU', 'black', x, y+21.59, -6.85, 7, 7, 1.15
    for dx, colour in [(-5.08,'black'), (5.08,'blue')]:
        yield 'MCU', 'metal', x+dx, y+30.48, -7.1, 2.8, 4.6, 1.4
        yield 'MCU', colour, x+dx, y+30.48, -7.6, 1.8, 2, .5
    yield 'USB', 'metal', x, y+2.33, -9.10, 8.64, 7.35, 3.4
    yield 'MCU', 'black', x, y-1.35, -8.73, 8, .1, 2.65
    yield 'MCU', 'metal', x, y-1.42, -7.61, 6, .1, .42
    yield 'MCU', 'black', x, y+30.415, -8.60, 6.0, 4.25, 2.90
