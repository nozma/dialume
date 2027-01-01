"""RGB board, LEDs off, DC study. R20 stays unpopulated. Never a hardware approval."""
from itertools import product
from math import sqrt
from typing import NamedTuple

from electronics import components
from sensor_power import copper

# Datasheet reference points and design targets, see docs/power.md.
SWITCH_OHM = .135     # TPS2553DBVR-1
DIODE_OHM = .140      # LM66100DCKR at 3.6 V
PAIR_OHM = SWITCH_OHM + DIODE_OHM
TARGET_V = 4.55       # nRF USB comparison only, not the display input rating
# C17547: initial 1%, 100 ppm/K. Symmetric envelope with cross-term
# for up to 105 K from the reference temperature. No aging allowance.
RILIM_TOL = (1 + .01) * (1 + 105 * 100e-6) - 1
REMOTE_CONTINUOUS_MA = 80   # prototype targets only
REMOTE_PEAK_MA = 100
BASE_MA = 40          # one half, including regulator and all non-display loads
EXTRA_OHM = .25       # assumed contacts and return in display branch


class Source(NamedTuple):
    port_v: float
    cable_v: float
    fuse_v: float
    schottky_v: float

    @property
    def raw(self):
        if min(self) < 0 or sum(self[1:]) >= self.port_v:
            raise ValueError('invalid voltage or source losses')
        return self.port_v - sum(self[1:])


# Separate host cable, PPTC + local path and D2 losses. Synthetic examples
# held constant for each load, not limits for the installed components.
DIRECT = Source(5., .05, .05, .20)
SOURCES = (Source(4.40, .10, .05, .20), Source(4.75, .10, .05, .20),
           DIRECT, Source(5., .10, .05, .23), Source(5., .05, .05, .23))


def estimate(side, source, half_ma, screen_ma, link_ohm, extra_ohm, trace):
    """Return receiving RAW, TP7, remote mA and total mA with R20 fitted.

    source.raw already includes F1/D2 of the powered SparkFun. The far
    SparkFun receives power *after* its diode. No second D2 drop.
    """
    if side not in ('left', 'right') or min(half_ma, screen_ma, link_ohm, extra_ohm, trace) < 0:
        raise ValueError('invalid side, current or resistance')
    remote_ma = half_ma + (screen_ma if side == 'left' else 0)
    remote = source.raw - remote_ma / 1000 * (PAIR_OHM + link_ohm)
    right = remote if side == 'left' else source.raw
    tp7 = right - screen_ma / 1000 * (PAIR_OHM + trace + extra_ohm)
    return remote, tp7, remote_ma, half_ma * 2 + screen_ma


def required_raw(side, half_ma, screen_ma, link_ohm, extra_ohm, trace,
                 tp7_target=TARGET_V):
    """Sending TP2 floor for both RAW rails and display under a static load.

    Includes drops only downstream of TP2. An empirical voltage window is
    not permission to energise the display or an input voltage guarantee.
    """
    if tp7_target < TARGET_V:
        raise ValueError('do not relax the screening floor')
    remote, tp7, _, _ = estimate(side, DIRECT, half_ma, screen_ma, link_ohm,
                                 extra_ohm, trace)
    return DIRECT.raw + max(4.30 - remote, tp7_target - tp7)


def left_limits(source, half_ma, screen_ma, link_ohm, extra_ohm, trace):
    """Max combined source loss, max link ohm and voltage-only max display mA.

    Independent bounds. Negative means infeasible. Link includes both main
    boards, jumpers, plugs, TRRS and return. Keep U2/U3 and U7/U8 in circuit.
    """
    if half_ma + screen_ma <= 0:
        raise ValueError('left link requires a nonzero remote load')
    _, voltage, remote, _ = estimate('left', source, half_ma, screen_ma,
                                      link_ohm, extra_ohm, trace)
    margin = voltage - TARGET_V
    return (sum(source[1:]) + margin,
            link_ohm + margin * 1000 / remote,
            screen_ma + margin * 1000 / (2 * PAIR_OHM + link_ohm + trace + extra_ohm))


def converter_left(source, screen_ma, link_ohm, pre_ohm, post_ohm,
                   vout=5., efficiency=.85, half_ma=BASE_MA):
    """Hypothetical U7 -> buck-boost -> U8. Existing layout has no converter.

    Solve Vin = Vopen - R * Pout / (eta * Vin) at the upper DC root.
    Efficiency includes steady converter losses. No dynamics or startup.
    """
    if not 0 < efficiency <= 1 or min(screen_ma, vout) <= 0 or min(
            link_ohm, pre_ohm, post_ohm, half_ma) < 0:
        raise ValueError('invalid power or efficiency')
    r_link = PAIR_OHM + link_ohm
    r = r_link + SWITCH_OHM + pre_ohm
    open_v = source.raw - r_link * half_ma / 1000
    input_mw = vout * screen_ma / efficiency
    disc = open_v**2 - 4 * r * input_mw / 1000
    if open_v <= 0 or disc < 0:
        raise ValueError('no positive steady operating point')
    vin = (open_v + sqrt(disc)) / 2
    input_ma = input_mw / vin
    tp7 = vout - (DIODE_OHM + post_ohm) * screen_ma / 1000
    return vin, input_ma, input_ma + half_ma, tp7


def branch():
    # KiCad tracks summed across branches, 35 um copper at 20 deg C.
    upstream, switched, output = (copper('right', n)[1] for n in ('XF', 'XD', 'X5'))
    return upstream + switched, output


def current_limits(kohm, tolerance=.01):
    """TPS2553-1 current-limit fit, TI SLVS841G section 8, R in kOhm."""
    if not (0 <= tolerance < 1 and 15 <= kohm * (1-tolerance)
            and kohm * (1+tolerance) <= 232):
        raise ValueError('ILIM resistance outside the model range')
    return (25230 / (kohm * (1+tolerance))**1.016, 23950 / kohm**.977,
            22980 / (kohm * (1-tolerance))**.94)


LIMIT_MA = current_limits(210, RILIM_TOL)[0]  # estimated threshold, not a load target


def main():
    for side in ('left', 'right'):
        p = {part.ref: part.value for part in components(side)}
        assert p['U1'] == 'DEV-18288' and p['JP1'] == 'OPEN-power'
        assert (p['U2'], p['U3']) == ('TPS2553DBVR-1', 'LM66100DCKR')
        assert p['R4'] == '210k-0805'
        if side == 'right':
            assert p['R20'].startswith('DNP') and p['U7'] == p['U2'] and p['U8'] == p['U3']
            assert p['R22'] == p['R4']
        # Includes unloaded stubs. Do not add it again to the link.
        for direction in ('TX5', 'RX5'):
            r = sum(copper(side, n)[1] for n in ('RAW', 'VIN', direction))
            print(side, direction, 'positive tracks incl. branches, ohm', round(r, 4))
    pre, post = branch()
    trace = pre + post
    # R29 and the two local capacitors only. No attached module or leakage.
    from math import log
    print('X3 ideal discharge ms to 0.10 V', round(4700*.2e-6*log(3.3/.1)*1000, 2))
    print('X5 branch total copper mm', round(sum(copper('right', net)[0]
                                                for net in ('XF','XD','X5')), 2))
    for ma in (40, 60):
        print('minimum sending TP2 V, display mA', ma, 'left/right',
              *(round(required_raw(side, BASE_MA, ma, 1., EXTRA_OHM, trace), 4)
                for side in ('left', 'right')))
    print('R4 / R22 candidates, kOhm and estimated min/nom/max mA at 1% tolerance')
    for r in (210, 180, 150):
        print(r, *(round(i, 2) for i in current_limits(r)))
    print('210 kOhm including TCR model mA', *[round(x, 2) for x in current_limits(210, RILIM_TOL)])
    print('XF + XD, X5 ohm', round(pre, 5), round(post, 5))
    print('40 mA each half and display, 1 ohm link. Port, cable, F1 + local, D2, RAW,'
          ' receiving RAW, TP7 left USB, TP7 right USB (V)')
    for source in SOURCES:
        l, r = [estimate(s, source, BASE_MA, 40, 1., EXTRA_OHM, trace)
                for s in ('left', 'right')]
        print(*source, round(source.raw, 4), *(round(v, 4) for v in (l[0], l[1], r[1])))
    print('5 V direct. Left input. TP7 bounds independent. N/A = impossible.')
    print('link ohm, display mA, TP7 V, max combined loss V, max link ohm,'
          ' voltage-only max display mA, remote mA, total mA, U2 headroom vs estimated threshold incl. TCR')
    # 83.32 is a stress comparison only, NOT measured at TP7.
    for link, display in product((1., 1.25), (20, 40, 60, 83.32)):
        args = (DIRECT, BASE_MA, display, link, EXTRA_OHM, trace)
        _, v, remote, total = estimate('left', *args)
        print(link, display, round(v, 4),
              *(round(n, 4) if n >= 0 else 'N/A' for n in left_limits(*args)),
              remote, total, round(LIMIT_MA - remote, 2))
    print('Hypothetical converter, 85%, left USB, 1 ohm link.'
          ' Vout V, display mA, Vin V, U7 mA, U2 mA, TP7 V')
    for vout, display in product((4.8, 5., 5.3), (20, 40, 60, 83.32)):
        result = converter_left(DIRECT, display, 1., pre, post + EXTRA_OHM, vout)
        print(vout, display, *(round(n, 4) for n in result))
    count = 0
    for base, display, link, extra in product((20, 40, 60), (0, 20, 40, 60),
                                                (.25, 1., 2.), (.1, .25, .5)):
        a, b = [estimate(s, DIRECT, base, display, link, extra, trace) for s in ('left', 'right')]
        assert a[3] == b[3] == 2 * base + display and a[2] - b[2] == display
        assert abs(b[1] - a[1] - (base + display) * (PAIR_OHM + link) / 1000) < 1e-8
        count += 1
    print(count, 'source pairs compared. Ratings, startup and protection remain unverified.')


if __name__ == '__main__':
    main()
