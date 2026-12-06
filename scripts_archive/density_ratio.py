"""Ratio of the digitized 1 V/div and 1 mV/div noise densities (input-referred) at chosen frequencies.

Usage: python density_ratio.py <folder with the digitized CSVs> <stem, e.g. DHO_noise_density_1mV_1V_per_div_2026-11-28_a>
Each CSV has f_Hz and centre_V_rtHz columns. The ratio is compared with three ways a noise source can scale between the
two scales: the same volts at the input (ratio 1), a fixed number of offset-DAC codes behind the input-gain path (ratio of
the cal_lsb values of IG 2 and IG 0, 1.6996e-3 / 6.095e-5 = 27.9, OOS docs/fork/afe-offset.md, CH3), and a fixed fraction
of full scale (ratio 1000, the ratio of the scales).
"""
import csv
import math
import os
import sys

folder, stem = sys.argv[1], sys.argv[2]


def load(path):
    f, v = [], []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            f.append(float(row["f_Hz"]))
            v.append(float(row["centre_V_rtHz"]))
    return f, v


def at(f, v, x):
    """Log-log interpolation of the density at frequency x."""
    for i in range(len(f) - 1):
        if f[i] <= x <= f[i + 1]:
            t = (math.log(x) - math.log(f[i])) / (math.log(f[i + 1]) - math.log(f[i]))
            return math.exp(math.log(v[i]) + t * (math.log(v[i + 1]) - math.log(v[i])))
    return float("nan")


f1, v1 = load(os.path.join(folder, stem + "_1V.csv"))
fm, vm = load(os.path.join(folder, stem + "_1mV.csv"))
print(f"{'f (Hz)':>10} {'1 V/div (V/rtHz)':>17} {'1 mV/div (V/rtHz)':>18} {'ratio':>8}")
for x in [1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5, 1e6, 1e7, 3e7, 1e8, 3e8]:
    a, b = at(f1, v1, x), at(fm, vm, x)
    print(f"{x:10.3g} {a:17.3e} {b:18.3e} {a / b:8.1f}")
print("reference ratios: same input volts 1; fixed offset-DAC codes 27.9; fixed fraction of full scale 1000")
