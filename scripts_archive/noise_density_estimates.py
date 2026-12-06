"""Estimates from a measured noise density of the scope, digitized with digitize_noise_density.py.

Usage: python noise_density_estimates.py <1mV.csv> <1V.csv> [<1mV repeat.csv> <1V repeat.csv>]

The csv files hold one row per pixel column of the plot: the column's frequency edges and centre, and the density
(V/rtHz) as the plotted band's centre, a running-median floor over 11 columns, and the band's top and bottom. The
estimates use the floor, interpolated log-log onto a fine logarithmic grid, extended at the lowest plotted value down
to 1 Hz, and cut at the Nyquist frequency of the one-channel mode, 625 MHz. A second floor, a running median over 41
columns, which removes more of the spurs' skirts, and the raw band centre, which keeps the spurs, bracket the result.
The density is taken as one-sided, so the noise in a band is the integral of its square.

Printed, in order:
  plain checks of the integrators against closed forms (value, reference, error, tolerance);
  the noise per sample and in the output bands of a 100 MSa/s channel, in volts, dBFS and effective bits;
  the boxcar rows of the main note's high-resolution table (Section 5.14) with the measured density;
  the trapezoid shaper of the MCA plan (Section 2) at its rise times, with the measured density and with that plan's
  white-plus-1/f model;
  the same main figures from the repeat plot, if given.
Full scale is 65536/7500 = 8.74 divisions, so a full-scale sine has 8.74 V_div / (2 sqrt 2) = 3.090 V_div rms.
"""
import csv
import math
import os
import sys

import numpy as np

FS = 1.25e9                 # Sa/s, one channel
NYQ = FS / 2
SINE = 65536 / 7500 / (2 * math.sqrt(2))   # full-scale sine rms per V/div


def load(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    col = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    return col


def running_median(v, window):
    h = window // 2
    lv = np.log10(v)
    return 10 ** np.array([np.median(lv[max(0, i - h): i + h + 1]) for i in range(len(lv))])


class Density:
    """A one-sided noise density on a fine log grid from 1 Hz to 625 MHz."""

    def __init__(self, f, asd, n=2_000_000):
        keep = f <= NYQ * 1.0001
        lf, la = np.log10(f[keep]), np.log10(asd[keep])
        self.f = np.logspace(0, math.log10(NYQ), n)
        self.asd = 10 ** np.interp(np.log10(self.f), lf, la, left=la[0], right=la[-1])
        self.df = np.gradient(self.f)

    def power(self, f_max=NYQ, weight=None):
        w = 1.0 if weight is None else weight(self.f)
        sel = self.f <= f_max
        return float(np.sum((self.asd ** 2 * w * self.df)[sel]))


def boxcar_weight(r):
    def w(f):
        x = math.pi * f / FS
        with np.errstate(divide="ignore", invalid="ignore"):
            h = np.where(x > 0, np.sin(r * x) / (r * np.sin(x)), 1.0)
        return h ** 2
    return w


def trapezoid_weight(tau_r, rho):
    """|H(f)|^2 of the trapezoid read as the difference of two moving averages of length tau_r, tau_r + tau_f apart."""
    t = tau_r * (1 + rho)
    def w(f):
        x = math.pi * f * tau_r
        with np.errstate(divide="ignore", invalid="ignore"):
            s = np.where(x > 0, np.sin(x) / x, 1.0)
        return s ** 2 * 4 * np.sin(math.pi * f * t) ** 2
    return w


def pz_trapezoid_weight(tau_r, rho, tau_d):
    """|H(f)|^2 of the same trapezoid behind a pole-zero correction for a tail tau_d (MCA plan, Section 4): the
    correction turns each exponential pulse into a step and multiplies the noise that enters behind it, the scope's, by
    |P(f)|^2 = 1 + 1/(2 pi f tau_d)^2. Below 1/(2 pi tau_d) the product no longer falls as f^2 but flattens at
    ((1 + rho) tau_r / tau_d)^2."""
    trap = trapezoid_weight(tau_r, rho)
    def w(f):
        with np.errstate(divide="ignore"):
            return trap(f) * (1 + 1 / (2 * math.pi * f * tau_d) ** 2)
    return w


def db_fs(v_rms, vdiv):
    return 20 * math.log10(v_rms / (SINE * vdiv))


def enob(snr_db):
    return (snr_db - 1.76) / 6.02


def check(label, value, ref, tol):
    err = (value - ref) / ref
    print(f"  check {label}: value {value:.6g}, reference {ref:.6g}, error {err:+.2%}, tolerance {tol:.0%} -> "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def main():
    paths = sys.argv[1:]
    cur = {"1 mV/div": load(paths[0]), "1 V/div": load(paths[1])}
    vdivs = {"1 mV/div": 1e-3, "1 V/div": 1.0}

    print("Checks of the integrators with a flat density of 1 nV/rtHz:")
    flat = Density(np.array([1.0, NYQ]), np.array([1e-9, 1e-9]))
    check("band power 0-50 MHz", flat.power(50e6), 1e-18 * (50e6 - 1), 0.002)
    check("boxcar R = 16 power", flat.power(weight=boxcar_weight(16)), 1e-18 * NYQ / 16, 0.01)
    check("trapezoid 1 us, rho 0.25", flat.power(weight=trapezoid_weight(1e-6, 0.25)), 1e-18 / 1e-6, 0.01)
    # white noise behind the pole-zero correction: 1/tau_r + tau_r (2/3 + rho) / (2 tau_d^2), the second term from
    # Parseval on the trapezoid's step response (rise tau_r, flat rho tau_r, fall tau_r)
    check("pole-zero corrected trapezoid 1 us, rho 0.25, tail 3.34 us",
          flat.power(weight=pz_trapezoid_weight(1e-6, 0.25, 3.34e-6)),
          1e-18 * (1 / 1e-6 + 1e-6 * (2 / 3 + 0.25) / (2 * 3.34e-6 ** 2)), 0.01)

    dens = {}
    for name, c in cur.items():
        variants = {"floor 11": c["floor_V_rtHz"], "floor 41": running_median(c["centre_V_rtHz"], 41),
                    "centre": c["centre_V_rtHz"]}
        dens[name] = {k: Density(c["f_Hz"], v) for k, v in variants.items()}

    print("\nNoise per sample and in the bands of a 100 MSa/s output (floor 11; brackets: floor 41 .. centre):")
    for name, dv in dens.items():
        vd = vdivs[name]
        for label, fmax in (("per sample, 0-625 MHz", NYQ), ("0-50 MHz, 100 MSa/s", 50e6), ("0-40 MHz, passband 0.4 f_out", 40e6),
                            ("0-10 MHz", 10e6), ("0-1 MHz", 1e6)):
            vals = {k: math.sqrt(d.power(fmax)) for k, d in dv.items()}
            v = vals["floor 11"]
            snr = -db_fs(v, vd)
            print(f"  {name:8s} {label:30s}: {v * 1e6:10.2f} uV rms ({vals['floor 41'] * 1e6:.2f} .. {vals['centre'] * 1e6:.2f}), "
                  f"{-snr:6.1f} dBFS, ENOB {enob(snr):5.2f} ({enob(-db_fs(vals['centre'], vd)):.2f} .. "
                  f"{enob(-db_fs(vals['floor 41'], vd)):.2f})")
    print("  white model of Eq. (33): 49.2 dB per sample + 10 log10(625 MHz / B): "
          f"per sample {enob(49.2):.2f} bits, 50 MHz {enob(49.2 + 10 * math.log10(625 / 50)):.2f}, "
          f"40 MHz {enob(49.2 + 10 * math.log10(625 / 40)):.2f}")

    print("\nNoise without spectral lines (floor 41) per sample, and in narrow bands at 1 V/div:")
    for name, dv in dens.items():
        v = math.sqrt(dv["floor 41"].power(NYQ))
        print(f"  {name}: per sample {v * 1e6:.2f} uV rms, {db_fs(v, vdivs[name]):.1f} dBFS, ENOB {enob(-db_fs(v, vdivs[name])):.2f}")
    for b in (1e6, 100e3, 10e3):
        v = math.sqrt(dens["1 V/div"]["floor 41"].power(b))
        print(f"  1 V/div band 0-{b / 1e3:g} kHz: {v * 1e3:.3f} mV rms, ENOB {enob(-db_fs(v, 1.0)):.2f}; "
              f"white model {enob(49.2 + 10 * math.log10(NYQ / b)):.2f}")
    print("\nSNR of a full-scale sine in 1 Hz at a lock-in's reference frequency (density read at that frequency):")
    for name, dv in dens.items():
        d = dv["floor 41"]
        vals = []
        for f0 in (10e3, 100e3, 1e6, 10e6, 100e6):
            a = float(np.interp(math.log10(f0), np.log10(d.f), d.asd))
            vals.append(f"{f0 / 1e6:g} MHz {20 * math.log10(SINE * vdivs[name] / a):.1f} dB ({a:.3g} V/rtHz)")
        print(f"  {name}: " + "; ".join(vals))
    print("  white model, 1 V/div: 49.2 + 10 log10(625 MHz / 1 Hz) = " f"{49.2 + 10 * math.log10(NYQ):.1f} dB at every frequency")

    print("\nBoxcar rows of the high-resolution table at 1 V/div (measured density through |H|^2 of the boxcar):")
    d1v = dens["1 V/div"]["floor 11"]
    for r in (16, 256, 4096, 65536):
        v = math.sqrt(d1v.power(weight=boxcar_weight(r)))
        snr = -db_fs(v, 1.0)
        print(f"  R = {r:6d} ({FS / r / 1e6:9.4f} MSa/s): {v * 1e3:7.3f} mV rms, SNR {snr:5.1f} dB, ENOB {enob(snr):5.2f}; "
              f"white model {enob(49.2 + 10 * math.log10(r)):5.2f}")

    print("\nMCA trapezoid (flat top 0.25 of the rise) with the measured density, against the plan's model:")
    model = {"1 mV/div": (3.16e-9 ** 2, 0.57e6), "1 V/div": ((9.77e-3 * 1.0) ** 2 * 2 / FS, 0.0)}
    for name, dv in dens.items():
        vd = vdivs[name]
        sw, fc = model[name]
        for tau in (46.8e-9, 0.468e-6, 1e-6, 4.68e-6, 46.8e-6):
            s_meas = math.sqrt(dv["floor 11"].power(weight=trapezoid_weight(tau, 0.25)))
            s_mod = math.sqrt(sw / tau * (1 + 3.32 * fc * tau))
            print(f"  {name:8s} rise {tau * 1e6:7.4f} us: measured {s_meas * 1e6:9.3f} uV rms ({2.355 * s_meas * 1e6:9.3f} uV FWHM, "
                  f"{db_fs(s_meas, vd):6.1f} dBFS), model {s_mod * 1e6:9.3f} uV rms, ratio {s_meas / s_mod:5.2f}")

    out = os.path.join(os.path.dirname(os.path.abspath(paths[0])), "trapezoid_measured.csv")
    taus = np.logspace(math.log10(30e-9), math.log10(60e-6), 120)
    with open(out, "w", newline="") as fh:
        wr = csv.writer(fh)
        # the first three columns as before; the last two behind the pole-zero correction for 50 us tails
        wr.writerow(["tau_r_s", "sigma_1V_per_div_V", "sigma_1mV_per_div_V",
                     "sigma_1V_per_div_pz50us_V", "sigma_1mV_per_div_pz50us_V"])
        for t in taus:
            wr.writerow([f"{t:.6g}"]
                        + [f"{math.sqrt(dens[n]['floor 11'].power(weight=trapezoid_weight(t, 0.25))):.6g}"
                           for n in ("1 V/div", "1 mV/div")]
                        + [f"{math.sqrt(dens[n]['floor 11'].power(weight=pz_trapezoid_weight(t, 0.25, 50e-6))):.6g}"
                           for n in ("1 V/div", "1 mV/div")])
    print(f"\nTrapezoid noise against the rise (flat top 0.25), plain and behind the pole-zero correction for 50 us "
          f"tails, written to {out}")

    print("\nBest rise of the trapezoid with the measured density (flat top 0.25 of the rise):")
    for name, dv in dens.items():
        taus = np.logspace(math.log10(30e-9), math.log10(60e-6), 49)
        sig = [math.sqrt(dv["floor 11"].power(weight=trapezoid_weight(t, 0.25))) for t in taus]
        i = int(np.argmin(sig))
        print(f"  {name}: minimum {sig[i] * 1e6:.3f} uV rms ({db_fs(sig[i], vdivs[name]):.1f} dBFS) at a rise of "
              f"{taus[i] * 1e6:.3g} us; within 10 % of it from {taus[np.where(np.array(sig) <= 1.1 * sig[i])[0][0]] * 1e6:.3g} "
              f"to {taus[np.where(np.array(sig) <= 1.1 * sig[i])[0][-1]] * 1e6:.3g} us")

    tau_d = 50e-6
    print(f"\nThe same trapezoid behind the pole-zero correction for the {tau_d * 1e6:g} us tails of the MCA plan's Section 4"
          " (|P|^2 = 1 + 1/(2 pi f tau_d)^2 on the scope's noise); below the plot's first column the density is held at its"
          " lowest plotted value, so the long rises are lower bounds:")
    for name, dv in dens.items():
        vd = vdivs[name]
        for tau in (0.468e-6, 1e-6, 4.68e-6, 20e-6, 25.6e-6, 46.8e-6):
            s0 = math.sqrt(dv["floor 11"].power(weight=trapezoid_weight(tau, 0.25)))
            s1 = math.sqrt(dv["floor 11"].power(weight=pz_trapezoid_weight(tau, 0.25, tau_d)))
            print(f"  {name:8s} rise {tau * 1e6:7.4f} us: {s1 * 1e6:10.3f} uV rms, {s1 / s0:.4f} times the plain trapezoid "
                  f"({s0 * 1e6:.3f} uV), FWHM {2.355 * s1 / (0.9 * 8.74 * vd) * 3000:.3f} keV for 3 MeV over 90 % of the "
                  f"range (plain {2.355 * s0 / (0.9 * 8.74 * vd) * 3000:.3f})")
        taus = np.logspace(math.log10(30e-9), math.log10(60e-6), 49)
        sig = np.array([math.sqrt(dv["floor 11"].power(weight=pz_trapezoid_weight(t, 0.25, tau_d))) for t in taus])
        i = int(np.argmin(sig))
        ok = np.where(sig <= 1.1 * sig[i])[0]
        print(f"  {name}: minimum {sig[i] * 1e6:.3f} uV rms at a rise of {taus[i] * 1e6:.3g} us; within 10 % of it from "
              f"{taus[ok[0]] * 1e6:.3g} to {taus[ok[-1]] * 1e6:.3g} us")

    print("\nIntermediate ranges at 100 MSa/s (0-50 MHz), if the 1 mV/div density is the front end's (fixed in volts)")
    print("and the 1 V/div density is noise after the range gain (in proportion to V/div):")
    fe = math.sqrt(dens["1 mV/div"]["floor 11"].power(50e6))
    post = math.sqrt(dens["1 V/div"]["floor 11"].power(50e6))
    for vd in (2e-3, 5e-3, 10e-3, 20e-3, 50e-3, 0.1):
        tot = math.hypot(fe, post * vd)
        print(f"  {vd * 1e3:5.0f} mV/div: {tot * 1e6:7.2f} uV rms, ENOB {enob(-db_fs(tot, vd)):.2f}")
    print(f"  equal at {fe / post * 1e3:.1f} mV/div; within 0.1 bit of the 1 V/div figure from "
          f"{fe / (post * math.sqrt(10 ** (0.602 / 10) - 1)) * 1e3:.1f} mV/div up")

    if len(paths) >= 4:
        print("\nRepeat plot:")
        rep = {"1 mV/div": load(paths[2]), "1 V/div": load(paths[3])}
        for name, c in rep.items():
            d = Density(c["f_Hz"], c["floor_V_rtHz"])
            vd = vdivs[name]
            out = []
            for fmax in (NYQ, 50e6):
                v = math.sqrt(d.power(fmax))
                out.append(f"{v * 1e6:.2f} uV ({enob(-db_fs(v, vd)):.2f} bits)")
            print(f"  {name}: per sample {out[0]}, 0-50 MHz {out[1]}")


if __name__ == "__main__":
    main()
