"""Noise that a prefilter's high-pass and the firmware's pole-zero correction leave in a trapezoid, for Section 12 of
MCA_implementation_plan.md: the reset ramp, faster pulses, the scope's 1/f noise and long peaking times.

Model (one-sided densities, as Eqs. 5 and 6 of the plan):
- the trapezoid of rise time tau_r and flat top rho * tau_r, scaled to a flat top of one,
  |W(f)|^2 = sinc^2(f tau_r) * 4 sin^2(pi f tau_r (1 + rho));
- noise added after a high-pass of time constant tau_d reaches the step domain through the inverse that the
  pole-zero correction applies, |P(f)|^2 = 1 + 1/(2 pi f tau_d)^2;
- a baseline restorer modelled as a first-order high-pass of corner f_B on the trapezoid's output;
- the scope's noise: the converter's white floor of Eq. (1), sigma_v = 9.77e-3 V_div per sample at 1.25 GSa/s,
  S = 2 sigma_v^2 / f_s, plus the input stage measured on 1 mV/div, 3.16 nV/rtHz with a 1/f corner of 0.57 MHz
  (plan, Section 3); the floor's own corner is not known and enters only as a stated condition.
Checks print value, reference, error and tolerance; other lines print derived numbers.

Usage: python mca_prefilter_noise.py
"""
import math
import sys

import numpy as np

RHO = 0.25
C_RHO = 3.32                      # c(0.25), plan Eq. (6)
S_IN = (3.16e-9) ** 2             # input stage, V^2/Hz
FC_IN = 0.57e6                    # its 1/f corner, Hz
FS_ADC = 1.25e9                   # one-channel mode
FS_FRONT = 156.25e6               # the front's rate behind the boxcar


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:86s} value {value:11.5g}  reference {reference:11.5g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def floor_density(v_div):
    sigma_v = 9.77e-3 * v_div
    return 2 * sigma_v ** 2 / FS_ADC


# a grid in x = f tau_r: logarithmic below 1, linear and fine above, to x = 400 (the white tail beyond is 5e-4)
X = np.concatenate([np.logspace(-10, 0, 400001)[:-1], np.linspace(1.0, 400.0, 399001)])


def variance(tau_r, s_white, f_c=0.0, tau_d=None, f_b=None, rho=RHO):
    """Variance at the trapezoid's output (V^2) for a density s_white (1 + f_c/f) added after the high-pass."""
    f = X / tau_r
    w2 = np.sinc(X) ** 2 * 4 * np.sin(np.pi * X * (1 + rho)) ** 2
    s = s_white * (1 + f_c / f)
    p2 = 1.0 if tau_d is None else 1 + 1 / (2 * np.pi * f * tau_d) ** 2
    hp2 = 1.0 if f_b is None else 1 / (1 + (f_b / f) ** 2)
    return np.trapezoid(s * w2 * p2 * hp2, f)


def pz_discrete(tau_r, tau_f, tau_d, fs=FS_FRONT):
    """Variance factor of white noise through the pole-zero-corrected trapezoid, from the discrete weights."""
    n_r, n_f = round(tau_r * fs), round(tau_f * fs)
    w = np.concatenate([-np.ones(n_r) / n_r, np.zeros(n_f), np.ones(n_r) / n_r])
    b = math.exp(-1 / (tau_d * fs))
    g = np.concatenate([np.cumsum(w[::-1])[::-1][1:], [0.0]])     # sum of the weights after each sample
    w_eff = w + (1 - b) * g
    return float(np.sum(w_eff ** 2) / np.sum(w ** 2))


def pz_formula(tau_r, tau_f, tau_d):
    return 1 + tau_r * (tau_r / 3 + tau_f / 2) / tau_d ** 2


def fwhm_ev(var_v2, mv_per_kev):
    return 2.355 * math.sqrt(var_v2) / (mv_per_kev * 1e-3) * 1e3   # V over V/keV gives keV, times 1000 gives eV


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("1. The model against Eqs. (5) and (6)")
    for tau in (1e-6, 25.6e-6):
        check(f"white density through the trapezoid, tau_r = {tau * 1e6:g} us: variance x tau_r / S_w",
              variance(tau, 1.0) * tau, 1.0, 2e-3)
    for tau in (0.25e-6, 1e-6, 25.6e-6):
        check(f"1/f term alone, tau_r = {tau * 1e6:g} us: variance / (S_w f_c), Eq. (6)'s c(0.25)",
              (variance(tau, 1.0, 1e6) - variance(tau, 1.0)) / 1e6, C_RHO, 0.01)

    print("\n2. Faster shaping and the input stage measured on 1 mV/div (3.16 nV/rtHz, corner 0.57 MHz)")
    s1f = math.sqrt(C_RHO * FC_IN * S_IN)
    check("its 1/f term sqrt(c f_c S_w) (uV), the same for every rise time", s1f * 1e6, 4.35, 0.01)
    for tau in (0.25e-6, 1e-6, 4e-6, 25.6e-6):
        sw = math.sqrt(S_IN / tau)
        tot = math.hypot(sw, s1f)
        print(f"  tau_r = {tau * 1e6:5.2f} us: white {sw * 1e6:5.2f} uV, 1/f {s1f * 1e6:4.2f} uV, total "
              f"{tot * 1e6:5.2f} uV rms, 1/f share of the variance {100 * s1f ** 2 / tot ** 2:4.1f} %")

    print("\n3. A reset preamplifier's sawtooth through a high-pass (exact periodic solution)")
    s = 1e5 * 5.9 * 3.6e-3            # V/s, FAST SDD at 1e5/s of 5.9 keV
    period = 2.05 / s
    for label, tau in (("an AC coupling of 10 Hz", 1 / (2 * math.pi * 10)), ("the DP5's 3.2 us", 3.196e-6)):
        y0 = s * tau - s * period / (1 - math.exp(-period / tau))
        y_end = s * tau + (y0 - s * tau) * math.exp(-period / tau)
        print(f"  {label}: ramp {period * 1e3:.3f} ms between resets, time constant {tau * 1e6:9.1f} us; "
              f"the output runs from {y0:+.3f} V after a reset to {y_end:+.4f} V before the next")
    tau_ac = 1 / (2 * math.pi * 10)
    y0 = s * tau_ac - s * period / (1 - math.exp(-period / tau_ac))
    check("10 Hz coupling: swing of the coupled sawtooth (V), the whole 2.05 V", s * period, 2.05, 1e-9)
    check("10 Hz coupling: its lowest point (V), about minus half the swing", y0, -1.035, 0.002)

    print("\n4. The pole-zero correction's factor on white noise added after the high-pass")
    for tr, tf, td in ((1e-6, 0.25e-6, 3.2e-6), (1e-6, 0.25e-6, 1.6e-6), (4e-6, 1e-6, 3.2e-6),
                       (25.6e-6, 6.4e-6, 3.2e-6), (25.6e-6, 6.4e-6, 20e-6)):
        ref = pz_formula(tr, tf, td)
        check(f"tau_r {tr * 1e6:g} us, flat top {tf * 1e6:g} us, tau_d {td * 1e6:g} us: discrete weights against "
              "1 + tau_r(tau_r/3 + tau_f/2)/tau_d^2", pz_discrete(tr, tf, td), ref, 0.01 * ref)
        check("   the same factor from the frequency-domain model", variance(tr, 1.0, tau_d=td) * tr, ref, 0.005 * ref)

    print("\n5. What the high-pass's time constant does at high rates (FAST SDD, 5.9 keV, gain 1)")
    h = 5.9 * 3.6e-3
    for td in (0.8e-6, 1.6e-6, 3.2e-6):
        for rate in (1e5, 1e6):
            mean, rms = rate * h * td, h * math.sqrt(rate * td / 2)
            lock = td * math.log(2.0 / 0.0184)
            interval = 2.05 / (rate * h)
            print(f"  tau_d {td * 1e6:3.1f} us, {rate:6.0e}/s: tails' mean {mean * 1e3:5.1f} mV, rms {rms * 1e3:5.1f} mV; "
                  f"a 2 V reset falls to 18 mV in {lock * 1e6:4.1f} us, {100 * lock / interval:4.1f} % of the time")
    check("tau_d 3.2 us: a 2 V reset falls to 18.4 mV in (us), Amptek's 15 us lockout", 3.196 * math.log(2 / 0.0184),
          15.0, 0.05)

    print("\n6. The FAST SDD behind the prefilter at 1 us: the converter's floor plus the input stage's 1/f")
    for v_div in (0.05, 0.02):
        floor = floor_density(v_div)
        base = fwhm_ev(variance(1e-6, floor), 3.6)
        with_in = fwhm_ev(variance(1e-6, floor) + variance(1e-6, S_IN, FC_IN), 3.6)
        print(f"  {v_div * 1e3:3.0f} mV/div: floor {math.sqrt(floor) * 1e9:4.1f} nV/rtHz, {floor / S_IN:5.1f} times the "
              f"input stage in power; share {base:5.2f} eV FWHM, with the input stage's 1/f {with_in:5.2f} eV")
    check("50 mV/div: share with the input stage's 1/f (eV)",
          fwhm_ev(variance(1e-6, floor_density(0.05)) + variance(1e-6, S_IN, FC_IN), 3.6), 13.2, 0.1)
    print("  direct, DC coupled, on a range of 270 mV/div if the front end's gain could be set there: "
          f"{fwhm_ev(variance(1e-6, floor_density(0.27)), 3.6):5.1f} eV at 1 us, "
          f"{fwhm_ev(variance(4e-6, floor_density(0.27)), 3.6):5.1f} eV at 4 us")

    print("\n7. Long peaking times: a Si-PIN (1 mV/keV) at a rise time of 25.6 us, flat top 6.4 us")
    tr = 25.6e-6
    cases = (("passive high-pass, tau_d 3.34 us, gain 0.89, 10 mV/div", 3.34e-6, 0.89, 0.01),
             ("passive high-pass, tau_d 20 us, gain 0.89, 10 mV/div", 20e-6, 0.89, 0.01),
             ("high-pass 3.2 us and gain 4.7, 50 mV/div", 3.2e-6, 4.7, 0.05),
             ("high-pass 20 us and gain 4.7, 50 mV/div", 20e-6, 4.7, 0.05))
    for f_b in (100.0, 1000.0):
        print(f"  baseline restorer's corner {f_b:g} Hz:")
        for label, td, gain, v_div in cases:
            floor = floor_density(v_div)
            v_floor = variance(tr, floor, tau_d=td, f_b=f_b)
            v_in = variance(tr, S_IN, FC_IN, tau_d=td, f_b=f_b)
            v_floor_corner = variance(tr, floor, FC_IN, tau_d=td, f_b=f_b)
            sens = gain * 1.0
            print(f"    {label:56s}: floor {fwhm_ev(v_floor, sens):5.1f}, input stage {fwhm_ev(v_in, sens):6.1f}, "
                  f"both {fwhm_ev(v_floor + v_in, sens):6.1f} eV FWHM; if the floor had the same corner, "
                  f"{fwhm_ev(v_floor_corner + v_in, sens):6.1f} eV")
    print("  for comparison, no high-pass (the noise straight into the trapezoid), 10 mV/div, gain 1: floor "
          f"{fwhm_ev(variance(tr, floor_density(0.01)), 1.0):4.1f}, input stage "
          f"{fwhm_ev(variance(tr, S_IN, FC_IN), 1.0):4.1f} eV FWHM")
    check("input stage's 1/f floor in eV FWHM at 1 mV/keV, any rise time, no high-pass", 2.355 * s1f * 1e6, 10.25, 0.05)


if __name__ == "__main__":
    main()
