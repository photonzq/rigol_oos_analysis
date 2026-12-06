"""A passive CR network on the scope's input as the XRF prefilter, for Section 12 of MCA_implementation_plan.md: its
values, the high-pass time constant and attenuation, the low-pass that the node's resistance forms with the scope's
input capacitance, the noise of its resistors referred to the preamplifier's step, the line width with the scope's
own noise, the current at a reset, the recovery after a clamped reset, and the drift of the time constant.

Circuit: preamplifier output (100 ohm, the XR100's, DP5 User Manual p. 16) -> R1 in series -> C1 in series -> node;
R2 from the node to ground; a clamp of two fast diodes from the node to ground; the scope's input, 1 Mohm +- 1 % in
parallel with 15 pF +- 3 pF (DHO900 data sheet, p. 7). The FAST SDD's output must see at least 1 kohm ("1 kOhm max.
load", FAST SDD specifications, p. 2).

Noise, referred to the preamplifier's step, the domain in which the trapezoid reads heights:
- R_s = R_out + R1 in series before the high-pass: white, 4kT R_s, through the trapezoid sigma^2 = 4kT R_s / tau_r;
- R2's current noise i^2 = 4kT/R2 at the node reaches the step domain as i/(j w C1) + i R_s; the first part is a
  random walk, sigma^2 = (i^2/C1^2)(tau_r/3 + tau_f/2), from the trapezoid's step response g with
  int g^2 dt = 2 tau_r/3 + tau_f;
- the scope's noise, added at the node, divided by the attenuation and multiplied by the pole-zero factor of the
  plan's Eq. (31), from mca_prefilter_noise.py (the converter's floor of Eq. 1, white, and the input stage measured
  on 1 mV/div with its 1/f corner of 0.57 MHz, a condition on the other ranges), baseline restorer corner 100 Hz;
- the detector's own electronic part, from the FAST SDD's 126 eV at 1 us and the Si-PIN's 139 eV at 32 us (best of
  139-225 eV) against the Fano limits of the plan's Eq. (28).
Checks print value, reference, error and tolerance.

Usage: python mca_passive_prefilter.py
"""
import math
import sys

import numpy as np

from mca_model import trapezoid
from mca_prefilter_noise import FC_IN, S_IN, floor_density, variance

KT4 = 4 * 1.380649e-23 * 295.0          # 4kT at 295 K, V^2/(Hz ohm)
R_OUT = 100.0
R_IN, C_IN = 1e6, 15e-12
C_CLAMP, C_STRAY = 3.8e-12, 2e-12       # a BAV199's two diodes at 0 V (vendor model, mca_clamp_spice.py); the adapter's
V_CLAMP = 0.72                          # the node's lowest voltage at a reset with the BAV199 (mca_clamp_spice.py)
F_S = 156.25e6
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:78s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def network(r1, r2, c1, c_clamp=C_CLAMP):
    r2p = r2 * R_IN / (r2 + R_IN)
    rs = R_OUT + r1
    a = r2p / (rs + r2p)
    tau_d = (rs + r2p) * c1
    r_th = rs * r2p / (rs + r2p)
    cn = C_IN + c_clamp + C_STRAY
    tau_i = r_th * cn
    # the two poles with the node's capacitance: R_s C1 tau2 s^2 + (tau_d + tau2) s + 1 = 0, tau2 = R2' C_n
    tau2 = r2p * cn
    p, q = rs * c1 * tau2, tau_d + tau2
    tau_slow = -2 * p / (-q + math.sqrt(q * q - 4 * p))
    tau_fast = -2 * p / (-q - math.sqrt(q * q - 4 * p))
    return dict(a=a, tau_d=tau_d, rs=rs, r2=r2, c1=c1, tau_i=tau_i, tau_slow=tau_slow, tau_fast=tau_fast,
                gain=r2p * c1 / tau_slow)


def network_noise_v2(n, tau_r, tau_f):
    """Variance in the step domain (V^2) from R_s and R2."""
    v_rs = KT4 * n["rs"] / tau_r
    i2 = KT4 / n["r2"]
    v_r2 = i2 / n["c1"] ** 2 * (tau_r / 3 + tau_f / 2) + i2 * n["rs"] ** 2 / tau_r
    return v_rs, v_r2


def scope_v2(n, tau_r, v_div, f_b=100.0):
    """The scope's noise in the step domain (V^2): floor of Eq. (1) and the input stage with its corner."""
    fl = variance(tau_r, floor_density(v_div), tau_d=n["tau_d"], f_b=f_b)
    ins = variance(tau_r, S_IN, FC_IN, tau_d=n["tau_d"], f_b=f_b)
    return fl / n["a"] ** 2, ins / n["a"] ** 2


def ev_fwhm(v2, mv_per_kev):
    return 2.355 * math.sqrt(v2) / (mv_per_kev * 1e-3) * 1e3


def pz_mismatch_ev(tau_d, delta, tau_r, tau_f, e_kev=5.9, mv_per_kev=3.6):
    """Height error when the true time constant is tau_d (1 + delta) and the correction assumes tau_d."""
    n = np.arange(int(round((3 * tau_r + 2 * tau_f) * F_S)) + 400)
    h = 1.0
    y = np.where(n >= 200, h * np.exp(-(n - 200) / (tau_d * (1 + delta) * F_S)), 0.0)
    k, m = int(round(tau_r * F_S)), int(round(tau_f * F_S))
    tr = trapezoid(y, k, m, b=math.exp(-1 / (tau_d * F_S)))
    top = tr[200 + k + m // 2]
    return (top - h) * e_kev * 1e3, top - h


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fast = {"1.5 us (high rates)": network(1.0e3, 9.09e3, 150e-12),
            "3.3 us (default)": network(1.0e3, 9.09e3, 330e-12)}
    sipin = {"3.7 us": network(2.2e3, 9.09e3, 330e-12),
             "20 us (long peaking)": network(2.2e3, 9.09e3, 1.8e-9)}
    print("The networks (R_out 100 ohm; R2 9.09 kohm; scope 1 Mohm || 15 pF; a BAV199 clamp, 3.8 pF; stray 2 pF):")
    for label, group, r1 in (("FAST SDD, R1 1.0 kohm", fast, 1.0e3), ("Si-PIN and CdTe, R1 2.2 kohm", sipin, 2.2e3)):
        for name, n in group.items():
            print(f"  {label}, C1 {n['c1'] * 1e12:6.0f} pF, tau_d {name:22s}: a {n['a']:.3f}, tau_d "
                  f"{n['tau_d'] * 1e6:6.2f} us, slow pole with the node's capacitance {n['tau_slow'] * 1e6:6.2f} us, "
                  f"gain {n['gain']:.3f}; fast pole {n['tau_fast'] * 1e9:4.1f} ns (10-90 % rise "
                  f"{2.197 * n['tau_fast'] * 1e9:4.0f} ns); (R_s || R2') C_n {n['tau_i'] * 1e9:4.1f} ns")
    n0 = fast["3.3 us (default)"]
    check("FAST SDD default: tau_d (us), (R_out + R1 + R2 || R_in) C1", n0["tau_d"] * 1e6, 3.336, 0.002)
    check("FAST SDD default: attenuation a", n0["a"], 0.891, 0.001)
    check("FAST SDD default: slow pole (us), tau_d + a R2' C_n to first order",
          n0["tau_slow"] * 1e6, (n0["tau_d"] + n0["a"] * 9.008e3 * (C_IN + C_CLAMP + C_STRAY)) * 1e6, 0.01)

    print("\nNetwork noise in the step domain and its share, eV FWHM (FAST SDD 3.6 mV/keV, Si-PIN 1 mV/keV):")
    cases = [("FAST SDD at 1 us, flat top 0.25 us", fast, 1e-6, 0.25e-6, 3.6),
             ("FAST SDD at 4 us, flat top 1 us", fast, 4e-6, 1e-6, 3.6),
             ("Si-PIN at 25.6 us, flat top 6.4 us", sipin, 25.6e-6, 6.4e-6, 1.0)]
    for label, group, tr, tf, s in cases:
        for name, n in group.items():
            v_rs, v_r2 = network_noise_v2(n, tr, tf)
            print(f"  {label:36s} tau_d {name:22s}: R_s {math.sqrt(v_rs) * 1e6:5.2f} uV, R2 "
                  f"{math.sqrt(v_r2) * 1e6:5.2f} uV rms; together {ev_fwhm(v_rs + v_r2, s):5.1f} eV FWHM")
    v_rs, v_r2 = network_noise_v2(n0, 1e-6, 0.25e-6)
    check("FAST SDD default at 1 us: R_s term (uV rms), sqrt(4kT x 1.1 kohm / 1 us) at 295 K", math.sqrt(v_rs) * 1e6,
          4.233, 0.002)
    check("FAST SDD default at 1 us: R2 term (uV rms)", math.sqrt(v_r2) * 1e6, 3.11, 0.02)

    print("\nLine widths with the detector, the network and the scope (restorer corner 100 Hz; input stage's corner "
          "a condition):")
    fano = (120.8, 123.6)
    lines = [("FAST SDD 126 eV at 1 us", fast, 1e-6, 0.25e-6, 3.6, 126.0, (0.05, 0.02)),
             ("Si-PIN 139 eV at 25.6 us", sipin, 25.6e-6, 6.4e-6, 1.0, 139.0, (0.01,))]
    for label, group, tr, tf, s, line, ranges in lines:
        for name, n in group.items():
            for v_div in ranges:
                v_rs, v_r2 = network_noise_v2(n, tr, tf)
                fl, ins = scope_v2(n, tr, v_div)
                add = ev_fwhm(v_rs + v_r2 + fl + ins, s)
                print(f"  {label:26s} tau_d {name:22s} on {v_div * 1e3:3.0f} mV/div: network "
                      f"{ev_fwhm(v_rs + v_r2, s):5.1f}, floor {ev_fwhm(fl, s):5.1f}, input stage {ev_fwhm(ins, s):5.1f}; "
                      f"all {add:5.1f} eV, line {math.hypot(line, add):6.1f} eV ({100 * (math.hypot(line, add) / line - 1):4.1f} %)")
        _ = fano

    print("\nResets: current through R_s into the clamp, and the recovery from the clamp's 0.72 V to 18 mV (stored charge not included):")
    for label, n, v_reset, step, rates in (("FAST SDD 3.3 us", n0, 2.05, 5.9 * 3.6e-3, (1e5, 1e6)),
                                            ("FAST SDD 1.5 us", fast["1.5 us (high rates)"], 2.05, 5.9 * 3.6e-3,
                                             (1e5, 1e6)),
                                            ("Si-PIN 20 us", sipin["20 us (long peaking)"], 10.0, 5.9e-3, (1e4,))):
        i_pk = (v_reset - V_CLAMP) / n["rs"]
        t_rec = n["tau_slow"] * math.log(V_CLAMP / 0.018)
        dead = ", ".join(f"{100 * t_rec * r * step / v_reset:5.2f} % at {r:.0e}/s" for r in rates)
        print(f"  {label:16s}: reset of {v_reset:5.2f} V, {i_pk * 1e3:4.2f} mA peak, charging C1 in "
              f"{n['rs'] * n['c1'] * 1e6:5.2f} us; back to 18 mV {t_rec * 1e6:5.1f} us after release; lockout share {dead}")
    check("FAST SDD default: peak reset current (mA), (2.05 - 0.72) V / 1.1 kohm", (2.05 - V_CLAMP) / n0["rs"] * 1e3,
          1.209, 0.002)

    print("\nDrift: C0G within 30 ppm/K and thin-film resistors within 25 ppm/K move tau_d by up to 55 ppm/K;")
    for dt in (10.0,):
        for label, n, tr, tf, s in (("FAST SDD 3.3 us at 1 us", n0, 1e-6, 0.25e-6, 3.6),
                                     ("Si-PIN 20 us at 25.6 us", sipin["20 us (long peaking)"], 25.6e-6, 6.4e-6, 1.0)):
            err_ev, rel = pz_mismatch_ev(n["tau_d"], 55e-6 * dt, tr, tf)
            print(f"  {dt:4.0f} K, {label:26s}: the corrected height moves by {rel * 1e6:6.1f} ppm, {err_ev:5.2f} eV at "
                  "5.9 keV, until the correction is recalibrated")
    err_ev, rel = pz_mismatch_ev(n0["tau_d"], 5.5e-4, 1e-6, 0.25e-6)
    td, tr, tf = n0["tau_d"], 1e-6, 0.25e-6
    exact = 5.5e-4 * (1 - td / tr * (math.exp(-tf / (2 * td)) - math.exp(-(tr + tf / 2) / td)))
    check("PZ mismatch 5.5e-4 at 1 us: relative height error against delta [1 - (tau_d/tau_r)(e^-a - e^-b)]", rel,
          exact, 0.05 * exact)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
