"""Run with python3 scripts/test_power_budget.py. No hardware access."""
import unittest
from display_budget import TARGET_V, components, copper, estimate, left_limits


class PowerBudget(unittest.TestCase):
    def setUp(self):
        self.trace = sum(copper('right', net)[1] for net in ('XF', 'XD', 'X5'))

    def test_independent_voltage_bounds(self):
        args = [4.75, .10, 40, 40, 1., .25, self.trace]
        drop, link, display = left_limits(*args)
        self.assertAlmostEqual(drop, .07022, places=4)
        self.assertAlmostEqual(link, .62775, places=4)
        self.assertAlmostEqual(display, 24.88, places=2)
        for idx, boundary in ((1, drop), (4, link), (3, display)):
            trial = args.copy()
            trial[idx] = boundary
            self.assertAlmostEqual(estimate('left', *trial)[1], TARGET_V)
            trial[idx] += .01
            self.assertLess(estimate('left', *trial)[1], TARGET_V)

    def test_screen_load_counted_once(self):
        for side, remote in (('left', 100), ('right', 40)):
            _, v, ma, total = estimate(side, 5., .15, 40, 60, 1.25, .25, self.trace)
            self.assertEqual((ma, total), (remote, 140))
            self.assertGreater(v, TARGET_V)
        # Voltage alone cannot qualify loads over the remote current target.
        self.assertGreater(left_limits(5., .15, 40, 40, 1.25, .25, self.trace)[2], 60)

    def test_insufficient_input(self):
        limits = left_limits(4.40, .35, 40, 40, 1., .25, self.trace)
        self.assertTrue(all(n < 0 for n in limits))
        with self.assertRaises(ValueError):
            left_limits(5., .1, 0, 0, 1., .25, self.trace)

    def test_power_isolation_defaults(self):
        for side in ('left', 'right'):
            parts = {p.ref: p for p in components(side)}
            self.assertEqual(parts['JP1'].value, 'OPEN-power')
            self.assertEqual(parts['JP2'].value, 'OPEN-signal')
            self.assertEqual(parts['R4'].value, '210k-0805')
            self.assertEqual(parts['U2'].value, 'TPS2553DBVR-1')
            self.assertEqual(parts['U3'].value, 'LM66100DCKR')
        self.assertEqual(parts['R20'].value, 'DNP-0R-0805')
        for local, link in (('U7', 'U2'), ('U8', 'U3'), ('R22', 'R4')):
            self.assertEqual(parts[local].value, parts[link].value)
        self.assertEqual([p[1] for p in parts['J3'].pins],
                         ['X5', 'GND', 'X3', 'GND', 'XRX', 'XTX'])


if __name__ == '__main__':
    unittest.main()
