"""How much the pole-zero correction raises the trapezoid's noise on the digitized densities.

Usage: python pz_trapezoid_factor.py <folder with the digitized CSVs> <stem> [tau_d in s, comma-separated]
The trapezoid alone has |H(f)|^2 = sinc^2(pi f tau_r) * 4 sin^2(pi f tau_r (1 + rho)) (rho = flat top / rise = 0.25,
as in noise_density_estimates.py). A pole-zero correction for a tail tau_d multiplies the noise that enters behind it
by |P(f)|^2 = 1 + 1 / (2 pi f tau_d)^2. The density is the per-column floor of the digitized plot, smoothed by a running
median over 11 columns, integrated as a one-sided spectrum from the plot's first column (about 0.63 kHz) to 625 MHz;
below the plot the density is unknown, so the factor with P is a lower bound for long tau_r and short tau_d.
Prints sigma without and with P for both ranges.
"""
import csv
import math
import os
import sys

import numpy as np

folder, stem = sys.argv[1], sys.argv[2]
taus_d = [float(t) for t in sys.argv[3].split(",")] if len(sys.argv) > 3 else [50e-6, 3.34e-6]
RHO = 0.25


def load(path):
    lo, f, hi, fl = [], [], [], []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            lo.append(float(row["f_lo_Hz"]))
            f.append(float(row["f_Hz"]))
            hi.append(float(row["f_hi_Hz"]))
            fl.append(float(row["floor_V_rtHz"]))
    fl = np.array(fl)
    sm = np.array([np.median(fl[max(0, i - 5):i + 6]) for i in range(len(fl))])
    return np.array(lo), np.array(f), np.array(hi), sm


def sigma(lo, f, hi, s, tau_r, tau_d=None):
    x = math.pi * f * tau_r
    h2 = np.where(x > 0, np.sin(x) / x, 1.0) ** 2 * 4 * np.sin(math.pi * f * tau_r * (1 + RHO)) ** 2
    if tau_d is not None:
        h2 = h2 * (1 + 1 / (2 * math.pi * f * tau_d) ** 2)
    return math.sqrt(float(np.sum(s ** 2 * h2 * (hi - lo))))


for rng in ("1V", "1mV"):
    lo, f, hi, s = load(os.path.join(folder, f"{stem}_{rng}.csv"))
    print(f"== {rng}/div (first column {f[0]:.0f} Hz)")
    print(f"{'rise (us)':>10} {'sigma, trapezoid':>17} " + " ".join(f"{'with P, ' + format(t * 1e6, 'g') + ' us':>18} {'ratio':>6}" for t in taus_d))
    for tau_r in (46.8e-9, 0.468e-6, 1e-6, 4.68e-6, 25.6e-6, 46.8e-6):
        s0 = sigma(lo, f, hi, s, tau_r)
        cells = []
        for td in taus_d:
            s1 = sigma(lo, f, hi, s, tau_r, td)
            cells.append(f"{s1:18.4e} {s1 / s0:6.3f}")
        print(f"{tau_r * 1e6:10.4g} {s0:17.4e} " + " ".join(cells))
