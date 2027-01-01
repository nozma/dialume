"""Run with python3 scripts/test_power_budget.py. No hardware access."""
import unittest

from display_budget import (
    BASE_MA, DIRECT, EXTRA_OHM, LIMIT_MA, PAIR_OHM, SOURCES, TARGET_V,
    Source, branch, components, converter_left, current_limits, estimate, left_limits, required_raw,
)


class PowerBudget(unittest.TestCase):
    def setUp(self):
        self.pre, self.post = branch()
        self.trace = self.pre + self.post

    def test_thermal_threshold_envelope(self):
        from display_budget import REMOTE_PEAK_MA, RILIM_TOL
        lo, _, hi = current_limits(210, RILIM_TOL)
        self.assertAlmostEqual(lo, 108.03, places=2)
        self.assertAlmostEqual(hi, 153.80, places=2)
        self.assertLess(REMOTE_PEAK_MA, LIMIT_MA)
        self.assertEqual(lo, LIMIT_MA)

    def test_display_direction_and_insufficient_margin(self):
        from rgb_budget import split_bench, calc
        from display_budget import REMOTE_CONTINUOUS_MA
        from rail_paths import evaluate
        self.assertEqual(split_bench('left')[0], REMOTE_CONTINUOUS_MA)
        self.assertAlmostEqual(split_bench('right')[0], 50.94, places=2)
        self.assertGreater(calc('left', 40, 1)[0], REMOTE_CONTINUOUS_MA)
        self.assertGreater(split_bench('left', base=41)[0], REMOTE_CONTINUOUS_MA)
        self.assertLess(split_bench('left', 60)[3], TARGET_V)
        self.assertLess(split_bench('left', raw=4.67)[3], TARGET_V)
        for raw, expected in [(4.70, 4.599), (4.67, 4.569), (4.62, 4.519)]:
            self.assertAlmostEqual(evaluate(raw=raw, budget=0)[0], expected, places=3)
        self.assertAlmostEqual(evaluate()[1], 4.665, places=3)

    def test_raw_after_one_onboard_diode(self):
        self.assertAlmostEqual(DIRECT.raw, 4.70)
        left = estimate('left', DIRECT, 40, 40, 1., EXTRA_OHM, self.trace)
        right = estimate('right', DIRECT, 40, 40, 1., EXTRA_OHM, self.trace)
        self.assertAlmostEqual(left[0], 4.598)
        self.assertAlmostEqual(left[1], 4.5732, places=3)
        self.assertAlmostEqual(right[1], 4.6752, places=3)
        self.assertEqual(left[2:], (80, 120))
        self.assertEqual(right[2:], (40, 120))
        low = estimate('left', Source(5, .05, .05, .23), 40, 40, 1., EXTRA_OHM, self.trace)
        self.assertAlmostEqual(left[1] - low[1], .03)
        self.assertLess(low[1], TARGET_V)

    def test_sending_voltage_for_both_directions(self):
        for side, targets in [('left', (4.6768, 4.7146)), ('right', (4.5748, 4.5871))]:
            for display, expected in zip((40, 60), targets):
                args = (40, display, 1., EXTRA_OHM, self.trace)
                bound = required_raw(side, *args)
                self.assertAlmostEqual(bound, expected, places=4)
                self.assertAlmostEqual(estimate(side, Source(bound, 0, 0, 0), *args)[1], TARGET_V)
        with self.assertRaises(ValueError):
            required_raw('right', *args, tp7_target=4.3)
        high = Source(5.25, .01, .01, .13)
        self.assertGreater(estimate('right', high, 40, 0, 1., EXTRA_OHM, self.trace)[0], 5.)

    def test_independent_voltage_bounds(self):
        args = [DIRECT, 40, 40, 1., EXTRA_OHM, self.trace]
        drop, link, display = left_limits(*args)
        self.assertAlmostEqual(drop, .3232, places=3)
        self.assertAlmostEqual(link, 1.2905, places=2)
        self.assertAlmostEqual(display, 52.27, places=1)
        for idx, boundary in ((0, drop), (3, link), (2, display)):
            trial = args.copy()
            for delta in (0., .01):
                value = boundary + delta
                trial[idx] = Source(5., value-.25, .05, .20) if idx == 0 else value
                v = estimate('left', *trial)[1]
                if delta:
                    self.assertLess(v, TARGET_V)
                else:
                    self.assertAlmostEqual(v, TARGET_V)

    def test_infeasible_corner_and_hypothetical_peak(self):
        self.assertTrue(all(n < 0 for n in left_limits(SOURCES[0], 40, 40, 1., .25, self.trace)))
        with self.assertRaises(ValueError):
            left_limits(DIRECT, 0, 0, 1., .25, self.trace)
        _, v, remote, total = estimate('left', DIRECT, 40, 60, 1., .25, self.trace)
        self.assertEqual((remote, total), (100, 140))
        self.assertLess(v, TARGET_V)
        _, _, remote, _ = estimate('left', DIRECT, 40, 83.32, 1., .25, self.trace)
        self.assertGreater(remote, LIMIT_MA)

    def test_regulation_does_not_fix_input_current(self):
        for load in (40, 60):
            vin, i7, i2, tp7 = converter_left(DIRECT, load, 1., self.pre, self.post + EXTRA_OHM)
            self.assertAlmostEqual(i2 - i7, BASE_MA)
            self.assertAlmostEqual(i7 * vin * .85, 5 * load)
            self.assertAlmostEqual(vin, DIRECT.raw - (PAIR_OHM + 1.) * i2 / 1000
                                   - (.135 + self.pre) * i7 / 1000)
            self.assertGreater(tp7, TARGET_V)
            self.assertGreater(i2, 80)
            self.assertEqual(i2 > LIMIT_MA, load == 60)
        for eta in (0, 1.1, .0001):
            with self.assertRaises(ValueError):
                converter_left(DIRECT, 40, 1., self.pre, self.post, efficiency=eta)

    def test_illustrative_current_limits(self):
        for r, expected in ((210, (109, 129, 152)), (180, (128, 150, 176)), (150, (154, 179, 209))):
            self.assertEqual(tuple(round(i) for i in current_limits(r)), expected)
        for r in (15, 232):
            with self.assertRaises(ValueError):
                current_limits(r, .01)

    def test_power_isolation_defaults(self):
        def nets(part):
            return {int(p[0]): p[1] for p in part.pins if p[0]}

        for side in ('left', 'right'):
            parts = {p.ref: p for p in components(side)}
            self.assertEqual(parts['U1'].value, 'DEV-18288')
            self.assertEqual(nets(parts['U1'])[15], 'RAW')
            self.assertEqual(nets(parts['JP1']), {1: 'RAW', 2: 'VIN'})
            self.assertNotIn('J4',parts)
            self.assertEqual([nets(parts['U1'])[p] for p in (8,9)],['RA','RB'])
            self.assertEqual(nets(parts['U12']),dict(enumerate('RA RB RC GND GND 3V3 R7 GND R6 R5 R4 R3 R2 R1 R0 3V3'.split(),1)))
            self.assertEqual(nets(parts['C30']),{1:'3V3',2:'GND'})
            self.assertEqual(nets(parts['R30']),{1:'RA',2:'GND'})
            self.assertEqual(nets(parts['R31']),{1:'RB',2:'GND'})
            self.assertEqual(nets(parts['R32']),{1:'RC',2:'GND'})
            self.assertEqual(nets(parts['R33']),{1:'LED_EN',2:'GND'})
            self.assertEqual(nets(parts['U13']),dict(enumerate('RAW GND LED_EN LED_CT VLED VLED'.split(),1)))
            self.assertEqual(nets(parts['U14']),dict(enumerate('3V3 GND LED_DATA LED_BUF 3V3 VLED'.split(),1)))
            self.assertEqual(parts['JP1'].value, 'OPEN-power')
            self.assertEqual(parts['JP2'].value, 'OPEN-signal')
            self.assertEqual(parts['R4'].value, '210k-0805')
            self.assertEqual(parts['U2'].value, 'TPS2553DBVR-1')
            self.assertEqual(parts['U3'].value, 'LM66100DCKR')
        self.assertEqual(parts['R20'].value, 'DNP-0R-0805')
        self.assertEqual(nets(parts['R20']), {1: 'RAW', 2: 'XF'})
        for local, link in (('U7', 'U2'), ('U8', 'U3'), ('R22', 'R4')):
            self.assertEqual(parts[local].value, parts[link].value)
        self.assertEqual([p[1] for p in parts['J3'].pins],
                         ['X5', 'GND', 'X3', 'GND', 'XRX', 'XTX'])


if __name__ == '__main__':
    unittest.main()
