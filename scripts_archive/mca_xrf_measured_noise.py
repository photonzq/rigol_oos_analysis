"""Section 12 of MCA_implementation_plan.md with the scope noise density measured on the user's unit (main note
Section 5.13, Figure 120; digitized in runs/noise_density_digitized/ by digitize_noise_density.py): the passive
prefilter's line widths of the plan's PF1 table, with the scope's noise taken
(a) as the plan's model, the white floor of its Eq. (1) after the range gain plus the input stage of 3.16 nV/rtHz with
    its 1/f corner of 0.57 MHz (mca_passive_prefilter.py, mca_prefilter_noise.py), and
(b) as the measured densities, on the condition that the density measured on 1 V/div is made after the range gain and
    so scales with V/div, while the density measured on 1 mV/div is the input stage's, fixed in volts:
    S(f) = (V_div / 1 V)^2 S_1V(f) + S_1mV(f), the scaling of the main note's Section 5.14.
Both pass through the trapezoid (flat top a quarter of the rise), the pole-zero correction's
|P|^2 = 1 + 1/(2 pi f tau_d)^2 of the plan's Eq. (31), and the baseline restorer's high-pass at 100 Hz, and are divided
by the network's attenuation a, as in mca_passive_prefilter.py; the network's own noise and the detector's line are
added as there. The densities are the plots' floors (running median over 11 columns), interpolated log-log on the grid
of noise_density_estimates.py, held at the lowest plotted value (about 630 Hz) down to 1 Hz and cut at 625 MHz. As in
the main note's estimates, plot b is the main one and the repeat plot a is given beside it.
Checks print value, reference, error and tolerance; the other lines print derived numbers. The function share_ev is
imported by mca_xrf_measured_noise_figure.py.

Usage: python mca_xrf_measured_noise.py [<digitized folder>]   (default: the notes folder's runs/noise_density_digitized)
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mca_passive_prefilter as pp  # noqa: E402
import noise_density_estimates as nde  # noqa: E402

RUNS = Path(__file__).resolve().parent.parent / "runs" / "noise_density_digitized"
STEM = "DHO_noise_density_1mV_1V_per_div_2026-11-28_{}_{}.csv"
RHO = 0.25
F_B = 100.0
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {name}: value {value:.6g}, reference {reference:.6g}, error {err:+.3g}, "
          f"tolerance {tol:g}")


def densities(folder, plot="a"):
    """The measured one-sided densities on 1 V/div and 1 mV/div (V/rtHz) on one common grid."""
    out = {}
    for rng in ("1V", "1mV"):
        col = nde.load(folder / STEM.format(plot, rng))
        out[rng] = nde.Density(col["f_Hz"], col["floor_V_rtHz"])
    assert np.array_equal(out["1V"].f, out["1mV"].f)
    return out


def measured_v2(dens, v_div, tau_r, tau_d=None, f_b=F_B, rho=RHO, parts=False):
    """Variance at the trapezoid's output (V^2) of the measured densities on the condition stated above, through the
    pole-zero correction (tau_d) and the restorer's high-pass (f_b), as mca_prefilter_noise.variance does."""
    f, df = dens["1V"].f, dens["1V"].df
    w = nde.trapezoid_weight(tau_r, rho)(f)
    p2 = 1.0 if tau_d is None else 1 + 1 / (2 * np.pi * f * tau_d) ** 2
    hp2 = 1.0 if f_b is None else 1 / (1 + (f_b / f) ** 2)
    g = w * p2 * hp2 * df
    after = float(np.sum(v_div ** 2 * dens["1V"].asd ** 2 * g))
    front = float(np.sum(dens["1mV"].asd ** 2 * g))
    return (after, front) if parts else after + front


def share_ev(n, tau_r, v_div, mv_per_kev, dens=None, tau_f=None):
    """The scope's share (eV FWHM, step domain) with the plan's model, or with the measured densities if dens is given;
    and the network's own noise, for a network n of mca_passive_prefilter.network."""
    tf = RHO * tau_r if tau_f is None else tau_f
    v_rs, v_r2 = pp.network_noise_v2(n, tau_r, tf)
    if dens is None:
        fl, ins = pp.scope_v2(n, tau_r, v_div)
        scope = fl + ins
    else:
        scope = measured_v2(dens, v_div, tau_r, tau_d=n["tau_d"]) / n["a"] ** 2
    return pp.ev_fwhm(scope, mv_per_kev), pp.ev_fwhm(v_rs + v_r2, mv_per_kev), pp.ev_fwhm(scope + v_rs + v_r2,
                                                                                         mv_per_kev)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else RUNS
    dens = {p: densities(folder, p) for p in ("a", "b")}
    d = dens["b"]

    print("Checks against the main note's estimates (noise_density_estimates.py, trapezoid alone, flat top 0.25):")
    check("1 V/div at 1 us, sigma (mV), trapezoid alone, no restorer (main note: 1.276 mV)",
          math.sqrt(measured_v2(d, 1.0, 1e-6, f_b=None)) * 1e3, 1.276, 0.02)
    check("1 V/div at 4.68 us, sigma (mV) (main note: 1.785 mV)",
          math.sqrt(measured_v2(d, 1.0, 4.68e-6, f_b=None)) * 1e3, 1.785, 0.03)
    after, front = measured_v2(d, 1e-3, 1e-6, f_b=None, parts=True)
    check("1 mV/div at 1 us, sigma (uV), the input stage's part alone (main note: 5.189 uV)",
          math.sqrt(front) * 1e6, 5.189, 0.08)

    fast = {"1.5 us (high rates)": pp.network(1.0e3, 9.09e3, 150e-12),
            "3.3 us (default)": pp.network(1.0e3, 9.09e3, 330e-12)}
    sipin = {"3.7 us": pp.network(2.2e3, 9.09e3, 330e-12),
             "20 us (long peaking)": pp.network(2.2e3, 9.09e3, 1.8e-9)}

    print("\nThe plan's model reproduced (PF1 table, Line with the scope):")
    for label, n, tr, v_div, s, line, ref in (
            ("FAST SDD 3.3 us at 1 us on 50 mV/div", fast["3.3 us (default)"], 1e-6, 0.05, 3.6, 126.0, 127.0),
            ("FAST SDD 3.3 us at 1 us on 20 mV/div", fast["3.3 us (default)"], 1e-6, 0.02, 3.6, 126.0, 126.3),
            ("FAST SDD 1.5 us at 1 us on 50 mV/div", fast["1.5 us (high rates)"], 1e-6, 0.05, 3.6, 126.0, 127.2),
            ("Si-PIN 3.7 us at 25.6 us on 10 mV/div", sipin["3.7 us"], 25.6e-6, 0.01, 1.0, 139.0, 193.7),
            ("Si-PIN 20 us at 25.6 us on 10 mV/div", sipin["20 us (long peaking)"], 25.6e-6, 0.01, 1.0, 139.0, 141.8)):
        _, _, tot = share_ev(n, tr, v_div, s)
        check(f"{label}: line (eV)", math.hypot(line, tot), ref, 0.15)

    print("\nWith the measured densities, if the 1 V/div density is made after the range gain (plot b; plot a in "
          "brackets):")
    rows = [("FAST SDD 126 eV at 1 us", fast, 1e-6, 3.6, 126.0, (0.05, 0.02)),
            ("FAST SDD 126 eV at 4 us", fast, 4e-6, 3.6, 126.0, (0.05, 0.02)),
            ("Si-PIN 139 eV at 25.6 us", sipin, 25.6e-6, 1.0, 139.0, (0.01,)),
            ("Si-PIN 139 eV at 4 us", sipin, 4e-6, 1.0, 139.0, (0.01,))]
    for label, group, tr, s, line, ranges in rows:
        for name, n in group.items():
            for v_div in ranges:
                sc_m, net, tot_m = share_ev(n, tr, v_div, s)
                sc_a, _, tot_a = share_ev(n, tr, v_div, s, dens=dens["b"])
                sc_b, _, tot_b = share_ev(n, tr, v_div, s, dens=dens["a"])
                lm, la, lb = (math.hypot(line, t) for t in (tot_m, tot_a, tot_b))
                print(f"  {label:24s} tau_d {name:20s} on {v_div * 1e3:3.0f} mV/div: scope model {sc_m:6.1f}, "
                      f"measured {sc_a:6.1f} ({sc_b:6.1f}) eV; network {net:5.1f} eV; line {lm:6.1f} -> {la:6.1f} "
                      f"({lb:6.1f}) eV, {100 * (la / line - 1):5.1f} % ({100 * (lb / line - 1):5.1f} %)")

    print("\nCdTe behind the Si-PIN networks (0.8 mV/keV, line 1.2 keV at 122 keV), scope's share in eV, model -> "
          "measured if after the gain:")
    for name, n in sipin.items():
        for tr in (4e-6, 25.6e-6):
            for v_div in (0.01, 0.02, 0.05):
                sc_m, _, _ = share_ev(n, tr, v_div, 0.8)
                sc_a, _, tot_a = share_ev(n, tr, v_div, 0.8, dens=d)
                print(f"  tau_d {name:20s} at {tr * 1e6:5.1f} us on {v_div * 1e3:3.0f} mV/div: {sc_m:6.1f} -> "
                      f"{sc_a:6.1f} eV; line 1200 -> {math.hypot(1200.0, tot_a):6.0f} eV")

    print("\nThe FAST SDD behind the long network (R1 1.0 kohm, C1 1.8 nF), which the pole-zero correction boosts less "
          "at low frequencies; its tails need range at high rates:")
    n_long = pp.network(1.0e3, 9.09e3, 1.8e-9)
    for tr in (1e-6, 4e-6):
        for v_div in (0.05, 0.02):
            sc_m, net, tot_m = share_ev(n_long, tr, v_div, 3.6)
            sc_a, _, tot_a = share_ev(n_long, tr, v_div, 3.6, dens=d)
            print(f"  tau_d {n_long['tau_d'] * 1e6:5.1f} us at {tr * 1e6:3.0f} us on {v_div * 1e3:3.0f} mV/div: scope "
                  f"model {sc_m:5.1f}, measured {sc_a:6.1f} eV; line 126 -> {math.hypot(126.0, tot_a):6.1f} eV "
                  f"({100 * (math.hypot(126.0, tot_a) / 126.0 - 1):4.1f} %)")

    print("\nThe plan's table of a Si-PIN at 25.6 us (flat top 6.4 us) behind high-passes with and without gain, "
          "scope's share in eV FWHM for the restorer at 100 Hz / 1 kHz: model (both parts) -> measured if after the gain:")
    from mca_prefilter_noise import FC_IN, S_IN, floor_density, variance
    refs = {"high-pass 3.3 us, gain 0.89, 10 mV/div": (131, 93), "high-pass 20 us, gain 0.89, 10 mV/div": (25, 19),
            "high-pass 3.2 us, gain 4.7, 50 mV/div": (28, 21), "high-pass 20 us, gain 4.7, 50 mV/div": (5.3, 4.4)}
    for label, td, gain, v_div in (("high-pass 3.3 us, gain 0.89, 10 mV/div", 3.34e-6, 0.89, 0.01),
                                   ("high-pass 20 us, gain 0.89, 10 mV/div", 20e-6, 0.89, 0.01),
                                   ("high-pass 3.2 us, gain 4.7, 50 mV/div", 3.2e-6, 4.7, 0.05),
                                   ("high-pass 20 us, gain 4.7, 50 mV/div", 20e-6, 4.7, 0.05)):
        out = []
        for k, f_b in enumerate((100.0, 1000.0)):
            model = variance(25.6e-6, floor_density(v_div), tau_d=td, f_b=f_b) + variance(
                25.6e-6, S_IN, FC_IN, tau_d=td, f_b=f_b)
            meas = measured_v2(d, v_div, 25.6e-6, tau_d=td, f_b=f_b)
            m_ev, x_ev = pp.ev_fwhm(model, gain * 1.0), pp.ev_fwhm(meas, gain * 1.0)
            check(f"{label}, restorer {f_b:g} Hz: model (eV; plan's table {refs[label][k]})", m_ev, refs[label][k],
                  0.6 if refs[label][k] > 10 else 0.06)
            out.append(f"{m_ev:5.1f} -> {x_ev:6.1f}")
        print(f"  {label:40s}: {' / '.join(out)} eV")
    meas0 = measured_v2(d, 0.01, 25.6e-6, tau_d=None, f_b=None)
    print(f"  no high-pass, 10 mV/div, gain 1 (no restorer): measured {pp.ev_fwhm(meas0, 1.0):6.1f} eV "
          f"(model 10.5 eV)")

    print("\nWhere the measured share is least, FAST SDD 3.3 us network on 50 mV/div and Si-PIN 20 us network on "
          "10 mV/div:")
    for label, n, v_div, s in (("FAST SDD", fast["3.3 us (default)"], 0.05, 3.6),
                               ("Si-PIN", sipin["20 us (long peaking)"], 0.01, 1.0)):
        grid = np.logspace(math.log10(0.2e-6), math.log10(50e-6), 61)
        vals = [share_ev(n, t, v_div, s, dens=d)[0] for t in grid]
        k = int(np.argmin(vals))
        print(f"  {label}: least measured share {vals[k]:5.1f} eV at a rise of {grid[k] * 1e6:5.2f} us")
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
