"""EA regulator tolerance model and display branch screening. No hardware access."""
from rail_paths import report

# Datasheet reference points and design targets, see docs/power.md.
SWITCH_OHM = .135     # TPS2553DBVR-1
DIODE_OHM = .140      # LM66100DCKR at 3.6 V
R20_OHM = .050  # Maximum jumper resistance, in addition to copper and contacts.
PAIR_OHM = SWITCH_OHM + DIODE_OHM
TARGET_V = 4.55       # nRF USB comparison only, not the display input rating
# C17840 / C17547: initial 1%, 100 ppm/K. Symmetric envelope with cross-term
# for up to 105 K from the reference temperature. No aging allowance.
RILIM_TOL = (1 + .01) * (1 + 105 * 100e-6) - 1
def current_limits(kohm, tolerance=.01):
    """TPS2553-1 current-limit fit, TI SLVS841G section 8, R in kOhm."""
    if not (0 <= tolerance < 1 and 15 <= kohm * (1-tolerance)
            and kohm * (1+tolerance) <= 232):
        raise ValueError('ILIM resistance outside the model range')
    return (25230 / (kohm * (1+tolerance))**1.016, 23950 / kohm**.977,
            22980 / (kohm * (1-tolerance))**.94)



def setpoint():
    # Two independent 0.1% / 25 ppm per K resistors. +/-65 K from reference.
    t = 1.001*(1+65*25e-6)-1
    return tuple(.5*(1+d*.01)*(1+130*(1+d*t)/(15*(1-d*t))) for d in (-1,0,1))


def screen_voltage(load_ma):
    return setpoint()[0] - load_ma/1000*(PAIR_OHM + R20_OHM + .25 + report('right')['display'])


if __name__ == '__main__':
    for r in (82,210):
        print('ILIM fit mA',r, current_limits(r,RILIM_TOL))
    print('FB tolerance V',setpoint())
    for load in (40,60,100):
        print('steady TP7 V, no ripple, mA',screen_voltage(load),load)
