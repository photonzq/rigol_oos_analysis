"""Timing precision of an interpolating time tagger built on the DHO's samples.

An event time is the threshold crossing found by linear interpolation between the two samples that straddle the
threshold. This script gives, for a band-limited edge (Gaussian step response) sampled at the DHO's rates:
- the systematic interpolation error versus the edge's position between samples (before any calibration);
- the random error from the ADC's noise, sigma_t = sigma_v * sqrt((1-x)^2 + x^2) / slope, averaged over x.

Inputs: 250 MHz analog bandwidth (10-90 % rise time 0.339/B for a Gaussian response), noise 4.6 LSB rms of a 12-bit
range (about -50 dBFS per sample, Section 5.13 of the note), threshold at 50 % of the edge.
"""

import numpy as np
from scipy.special import erf

LSB_NOISE = 4.6
FS_LSB = 4096


def edge(t, amp, sig):
    return 0.5 * amp * (1 + erf(t / (sig * np.sqrt(2))))


def analyse(ts, bw, amp_frac):
    tr = 0.339 / bw
    sig = tr / 2.563  # 10-90 % of a Gaussian CDF spans 2.563 sigma
    amp = amp_frac * FS_LSB
    thr = 0.5 * amp
    phis = np.linspace(0, 1, 2001)[:-1]
    bias, sigt = [], []
    for phi in phis:
        k = np.arange(-40, 41)
        t = (k + phi) * ts
        v = edge(t, amp, sig)
        i = np.where((v[:-1] < thr) & (v[1:] >= thr))[0][0]
        x = (thr - v[i]) / (v[i + 1] - v[i])
        t_est = t[i] + x * ts
        bias.append(t_est)  # the true crossing is at t = 0
        slope = (v[i + 1] - v[i]) / ts
        sigt.append(LSB_NOISE * np.sqrt((1 - x) ** 2 + x ** 2) / slope)
    bias = np.array(bias)
    sigt = np.array(sigt)
    return tr, np.max(np.abs(bias)), np.sqrt(np.mean(bias ** 2)), np.sqrt(np.mean(sigt ** 2))


def main():
    print("rate    T_s    BW     rise   edge   | interp. error max / rms | noise sigma_t (rms over x)")
    for rate, bw in ((1.25e9, 250e6), (625e6, 250e6), (312.5e6, 250e6), (1.25e9, 20e6)):
        for af in (0.8, 0.1):
            tr, bmax, brms, st = analyse(1 / rate, bw, af)
            print(f"{rate / 1e6:6.1f} {1e9 / rate:5.2f} ns {bw / 1e6:5.0f} MHz {tr * 1e9:5.2f} ns {af * 100:4.0f} % FS"
                  f" | {bmax * 1e12:7.1f} / {brms * 1e12:6.1f} ps | {st * 1e12:7.1f} ps")
    # slope-limited estimate in closed form for comparison: sigma_t ~ 0.82 sigma_v / S with S = 0.8 A / t_r
    for af in (0.8, 0.1):
        tr = 0.339 / 250e6
        s = 0.8 * af * FS_LSB / tr
        print(f"closed form, {af * 100:.0f} % FS, 250 MHz: {0.82 * LSB_NOISE / s * 1e12:.1f} ps")
    print("data rates: 8 B per tag -> PCIe 575 MiB/s: "
          f"{575 * 2 ** 20 / 8 / 1e6:.0f} M tags/s; USB 14.4 MB/s: {14.4e6 / 8 / 1e6:.2f} M tags/s; "
          f"512 MiB buffer: {512 * 2 ** 20 / 8 / 1e6:.0f} M tags")


if __name__ == "__main__":
    main()
