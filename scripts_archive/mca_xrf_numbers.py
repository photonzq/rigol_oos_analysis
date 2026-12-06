"""Numbers behind Section 12 of MCA_implementation_plan.md, the XRF processor with Amptek's PX5 and DP5 as the target.
Inputs are sourced values:
- detectors (Amptek user manuals, p. 6 each): FAST SDD 25 mm2 3.6 mV/keV, reset range -0.05 to 2 V, 126 eV at 1 us
  and 122-129 eV at 4 us; Si-PIN 1 mV/keV, reset range -5 to +5 V; CdTe 0.8 mV/keV, reset range -5 to +5 V;
- silicon: F = 0.119, eps = 3.749 eV (Rodrigues et al., arXiv:2004.11499v3, Table III, 123 K) and F = 0.128,
  eps = 3.650 eV (Kotov, Neal and O'Connor, BNL accepted manuscript 2018, abstract, 185 K);
- the DP5's prefilter: C69 = 6.8 nF, R23 + R26 = 360 + 110 ohm (DP5 User Manual, Section 5.1, p. 10);
- the scope: FWHM per full scale 1.05e-4 at a rise time of 1 us in the one-channel mode (the plan's Eq. 3), from
  -50 dBFS per sample, white; 8.74 divisions of full scale; ranges in steps of 1, 2 and 5; offset +/-1 V up to
  65 mV/div and +/-8 V up to 270 mV/div (DHO900 data sheet DSA37101-1110, p. 7); the front's 156.25 MSa/s;
- the DP5's dead time, T_dead = N (1 + F) (T_P + T_flat) (Redus, Huber and Sperry 2008, Eq. 1).
Checks print value, reference, error and tolerance; the other lines print derived numbers.

Usage: python mca_xrf_numbers.py
"""
import math
import sys

FWHM_PER_FS_1US = 1.05e-4
DIVS = 8.74
RANGES_MV = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000]   # mV/div, steps of 1, 2 and 5


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:74s} value {value:10.5g}  reference {reference:10.5g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def fano_fwhm(F, eps, E):
    return 2.355 * math.sqrt(F * eps * E)


def smallest_range(span_v):
    for r in RANGES_MV:
        if DIVS * r / 1000 >= span_v:
            return r
    return None


def scope_share_ev(range_mv_div, mv_per_kev, tau_us=1.0):
    e_fs_kev = DIVS * range_mv_div / mv_per_kev
    return FWHM_PER_FS_1US / math.sqrt(tau_us) * e_fs_kev * 1000


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    E = 5895.0
    f1, f2 = fano_fwhm(0.119, 3.749, E), fano_fwhm(0.128, 3.650, E)
    check("Fano-limited FWHM at Mn K-alpha, Rodrigues et al. (eV)", f1, 120.8, 0.1)
    check("Fano-limited FWHM at Mn K-alpha, Kotov et al. (eV)", f2, 123.6, 0.1)
    for fwhm in (f1, f2):
        print(f"  electronic share of a 126 eV line at 1 us with a {fwhm:.1f} eV Fano limit: "
              f"{math.sqrt(126 ** 2 - fwhm ** 2):.1f} eV")

    tau_d = 6.8e-9 * (360 + 110)
    check("DP5 prefilter time constant C69 (R23 + R26) (us)", tau_d * 1e6, 3.196, 0.001)
    b = math.exp(-1 / (tau_d * 156.25e6))
    print(f"  pole-zero coefficient for it at 156.25 MSa/s, b = exp(-1/(tau_d f)) = {b:.5f}")
    check("a 2 V reset through it, left after 15 us (mV)", 2000 * math.exp(-15e-6 / tau_d), 18.4, 0.2)

    print("\nThe range each way in needs, and the scope's share of the line (Eq. 4 scaling, white, -50 dBFS):")
    det = {"FAST SDD": (3.6, 2.05, 126.0, 40.0), "Si-PIN": (1.0, 10.0, 150.0, 40.0), "CdTe": (0.8, 10.0, 1200.0, 150.0)}
    for name, (mv_kev, reset_span_v, line_ev, e_max_kev) in det.items():
        # direct: the reset ramp plus the largest pulse must fit
        r_direct = smallest_range(reset_span_v + e_max_kev * mv_kev / 1000)
        # behind a CR prefilter without gain: the largest pulse at half the range
        r_pf = smallest_range(2 * e_max_kev * mv_kev / 1000)
        for label, r in (("direct, DC coupled", r_direct), ("behind a CR prefilter, gain 1", r_pf)):
            if r is None:
                print(f"  {name:8s} {label:30s}: no range is large enough")
                continue
            s1, s4 = scope_share_ev(r, mv_kev, 1.0), scope_share_ev(r, mv_kev, 4.0)
            tot1 = math.sqrt(line_ev ** 2 + s1 ** 2)
            print(f"  {name:8s} {label:30s}: {r:5d} mV/div, full scale {DIVS * r / mv_kev:8.0f} keV; scope adds "
                  f"{s1:7.1f} eV at 1 us ({100 * (tot1 / line_ev - 1):5.1f} % on {line_ev:.0f} eV), {s4:6.1f} eV at 4 us")
    check("FAST SDD behind the prefilter: range (mV/div)", smallest_range(2 * 40 * 3.6 / 1000), 50, 0)
    check("FAST SDD behind the prefilter: scope's share at 1 us (eV)", scope_share_ev(50, 3.6), 12.7, 0.1)
    s1f = scope_share_ev(50, 3.6) * math.sqrt(1 + 3.32 * 0.57e6 * 1e-6)
    check("the same with the 1/f corner of 0.57 MHz measured at 1 mV/div (Eq. 6, c = 3.32) (eV)", s1f, 21.7, 0.1)
    check("  its widening of a 126 eV line (per cent)", 100 * (math.sqrt(126 ** 2 + s1f ** 2) / 126 - 1), 1.47, 0.02)
    sig50 = DIVS * 0.050 / (2 * math.sqrt(2)) * 10 ** (-50 / 20)
    print(f"  noise after the range gain at 50 mV/div: {sig50 * 1e6:.0f} uV rms, against 52 uV of the input stage "
          "(3.16 nV/rtHz over 268 MHz, the forum's 1 mV/div spectrum)")
    check("FAST SDD straight in: range (mV/div)", smallest_range(2.05 + 0.144), 500, 0)
    check("FAST SDD straight in: scope's share at 1 us (eV)", scope_share_ev(500, 3.6), 127.5, 0.2)

    print("\nResets of a FAST SDD and the lockout's share of the time (leakage current neglected):")
    step = 5.9 * 3.6e-3
    n_per_reset = 2.05 / step
    print(f"  a 5.9 keV photon steps the output by {step * 1e3:.1f} mV, so {n_per_reset:.0f} photons fill the reset range")
    for rate in (1e4, 1e5, 1e6):
        interval = n_per_reset / rate
        print(f"  {rate:8.0e}/s: a reset every {interval * 1e3:7.3f} ms, a 15 us lockout takes "
              f"{100 * 15e-6 / interval:5.2f} % of the time")
    slope = 1e5 * step
    check("ramp slope at 1e5/s of 5.9 keV (V/s)", slope, 2124, 1)
    check("offset of that ramp behind the prefilter, s tau_d (mV)", slope * tau_d * 1e3, 6.79, 0.01)
    for f_ac in (1.0, 10.0):
        print(f"  through an AC coupling of {f_ac:g} Hz the same ramp sits {slope / (2 * math.pi * f_ac):7.1f} V "
              "from the baseline")

    print("\nThe DP5's dead time (Redus et al. 2008, Eq. 1) and the PX5's chart:")
    for tp in (0.8e-6, 25.6e-6, 9.6e-6):
        t_dead = 2 * 1.05 * tp
        print(f"  T_P = {tp * 1e6:5.1f} us: T_dead = {t_dead * 1e6:6.2f} us, peak output {1 / (math.e * t_dead) / 1e3:6.1f} kcps; "
              f"at 50 % dead time the input is {math.log(2) / t_dead / 1e3:6.1f} kcps and the output "
              f"{math.log(2) / t_dead / 2e3:6.1f} kcps")
    check("FAST SDD data sheet: output at 50 % dead time, T_P = 9.6 us (kcps)", math.log(2) / (2.1 * 9.6e-6) / 2e3, 17.2, 0.1)
    for t_f in (110e-9, 50e-9, 35e-9):
        print(f"  a fast channel of dead time {t_f * 1e9:5.0f} ns loses 1 % of the pulses at {0.01 / t_f / 1e3:6.0f} kcps")


if __name__ == "__main__":
    main()
