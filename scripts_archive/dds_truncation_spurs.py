"""Largest spur of a sine table addressed by the top P bits of a phase accumulator (phase truncation), against the
worst-case formula 6.02 P - 3.92 dB of the main note's Eq. (21) and Eq. (29).

The table is ideal (no amplitude quantisation), so only the truncation of the phase to P address bits makes spurs.
For each phase increment the sequence is simulated over its full period, the spectrum is taken over exactly that
period (no window, no leakage), and the largest component other than the carrier is reported relative to it. The
worst case is an increment whose fraction below the address step is one half: the truncated phase then lags by 0 and
by half a step in alternate samples, which leaves one spur of relative amplitude pi / 2^(P+1).

Usage: python dds_truncation_spurs.py
Prints, for each check, the value, the reference, the error and the tolerance.
"""

import math

import numpy as np

B = 32  # accumulator bits (enough for exact periods; the result depends only on P and the fraction)


def largest_spur_dbc(P, K):
    period = (1 << B) // math.gcd(K, 1 << B)
    n = np.arange(period, dtype=np.int64)
    phase = (n * K) % (1 << B)
    address = phase >> (B - P)
    y = np.sin(2 * np.pi * address / (1 << P))
    spec = np.abs(np.fft.rfft(y))
    k0 = int(round(period * K / (1 << B)))
    carrier = spec[k0]
    spec[k0] = 0.0
    return 20 * math.log10(spec.max() / carrier), period


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:58s} value {value:9.3f}  reference {reference:9.3f}  error {err:+7.3f}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def main():
    step = lambda P: 1 << (B - P)  # one table address in accumulator units
    tones = lambda P: (int(0.0631 * (1 << P)) | 1, int(0.2443 * (1 << P)) | 1)  # odd m, below the Nyquist frequency
    for P in (10, 12, 13, 14):
        worst = 3.92 - 6.0206 * P
        for m in tones(P):
            spur, period = largest_spur_dbc(P, m * step(P) + step(P) // 2)
            check(f"P = {P}, m = {m}, half-step fraction (dBc)", spur, worst, 0.05)
    for P in (13,):
        for m in tones(P):
            spur, period = largest_spur_dbc(P, m * step(P) + step(P) // 4)
            check(f"P = {P}, m = {m}, quarter-step fraction (dBc, 3 dB below)", spur, 3.92 - 6.0206 * P - 3.0, 0.1)


if __name__ == "__main__":
    main()
