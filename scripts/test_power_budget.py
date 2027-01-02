"""Run with python3 scripts/test_power_budget.py. No hardware access."""
import unittest

from display_budget import PAIR_OHM, current_limits, RILIM_TOL, setpoint, screen_voltage
from electronics import components
from rail_paths import report, link_bound


class PowerBudget(unittest.TestCase):
    def test_limits(self):
        for r, expected in ((82,(281,372)),(210,(108,154))):
            lo,mid,hi=current_limits(r,RILIM_TOL)
            self.assertEqual((round(lo),round(hi)),expected)
            self.assertTrue(lo < mid < hi)
        for r in (15,232):
            with self.assertRaises(ValueError):
                current_limits(r)

    def test_path_model(self):
        a,b=report('left'),report('right')
        for src,dst in ((a,b),(b,a)):
            self.assertLess(link_bound(src,dst),.40)
            self.assertLess(src['bulk'],.05)
            self.assertLess(src['raw']+src['led'],.25)
        self.assertTrue(4.76 < setpoint()[0] < setpoint()[2] < 4.91)
        # 50 mOhm link adds 5 mV to the 100 mA drop.
        direct=setpoint()[0]-.100*(PAIR_OHM+.25+b['display'])
        self.assertAlmostEqual(direct-screen_voltage(100),.005)
        self.assertGreater(screen_voltage(100),4.55)

    def test_new_rails(self):
        for side in ('left','right'):
            parts={p.ref:p for p in components(side)}
            for ref,nets in [('R39','LED_QOD LED_SW'),('C39','BUFIN GND'),('R35','LED_SW BUFIN'),
                             ('C35','GND BUFIN'),('R36','BOOST_FB VLED'),('R37','GND BOOST_FB'),
                             ('R38','BUFIN BOOST_EN'),('C38','BOOST_EN GND'),('FB1','LX1 LX2'),
                             ('U15','VLED LX2 LX1 BUFIN BOOST_EN GND GND BOOST_FB')]:
                self.assertEqual([i[1] for i in parts[ref].pins],nets.split())
            for ref,val in [('C32','10nF'),('C39','6TPE330MAP'),('R35','1R'),('R36','130k'),
                            ('R37','15k'),('R38','220k'),('R39','330R')]:
                self.assertEqual(parts[ref].value.split('-')[0],val)

    def test_power_isolation_defaults(self):
        def nets(part):
            return {int(p[0]): p[1] for p in part.pins if p[0]}

        for side in ('left', 'right'):
            parts = {p.ref: p for p in components(side)}
            self.assertEqual(parts['U1'].value, 'DEV-18288')
            self.assertEqual(nets(parts['U1'])[15], 'RAW')
            self.assertTrue({'JP1','JP2'}.isdisjoint(parts))
            self.assertEqual([nets(parts['U2'])[i] for i in (1,3)], ['RAW','RAW'])
            self.assertEqual(nets(parts['U3'])[6], 'RAW')
            for ref, pin in [('U1',25),('R5',2),('Q1',2)]:
                self.assertEqual(nets(parts[ref])[pin], 'LINK')
            self.assertNotIn('J4',parts)
            self.assertEqual([nets(parts['U1'])[p] for p in (8,9)],['RA','RB'])
            self.assertEqual(nets(parts['U12']),dict(enumerate('RA RB RC GND GND 3V3 R7 GND R6 R5 R4 R3 R2 R1 R0 3V3'.split(),1)))
            self.assertEqual(nets(parts['C30']),{1:'3V3',2:'GND'})
            self.assertEqual(nets(parts['R30']),{1:'RA',2:'GND'})
            self.assertEqual(nets(parts['R31']),{1:'RB',2:'GND'})
            self.assertEqual(nets(parts['R32']),{1:'RC',2:'GND'})
            self.assertEqual(nets(parts['R33']),{1:'LED_EN',2:'GND'})
            self.assertEqual(nets(parts['U13']),dict(enumerate('LED_IN GND LED_EN LED_CT LED_QOD LED_SW'.split(),1)))
            self.assertEqual(nets(parts['U14']),dict(enumerate('3V3 GND LED_DATA LED_BUF 3V3 VLED'.split(),1)))
            self.assertEqual(parts['R4'].value, '82k-0805')
            self.assertEqual(parts['U2'].value, 'TPS2553DBVR-1')
            self.assertEqual(parts['U3'].value, 'LM66100DCKR')
        self.assertEqual(parts['R20'].value, '0R-0805')
        self.assertEqual(nets(parts['R20']), {1: 'VLED', 2: 'XF'})
        self.assertEqual(parts['R22'].value, '210k-0805')
        for local, link in (('U7', 'U2'), ('U8', 'U3')):
            self.assertEqual(parts[local].value, parts[link].value)
        self.assertEqual([p[1] for p in parts['J3'].pins],
                         ['X5', 'GND', 'X3', 'GND', 'XRX', 'XTX'])


if __name__ == '__main__':
    unittest.main()
