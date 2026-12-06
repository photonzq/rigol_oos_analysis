"""Numbers for main note Section 5.13, point on the lines: what a spread of the eight ADC cores' gains of about
+-0.06 % costs, and why it is harder to learn from the samples than the cores' offsets.

1. Images. With core k's gain 1 + g_k, the output is s[n] (1 + g[n mod 8]); the period-8 pattern g has the
   coefficients P_m = (1/8) sum_k g_k exp(-2 pi i m k / 8), and s[n] P_m exp(2 pi i m n / 8) is a copy of the signal
   shifted by m f_s/8. By Parseval over one period, the images together carry sum_{m=1..7} |P_m|^2 = (1/8) sum_k
   (g_k - mean g)^2 = sigma_g^2 of the signal's power. Printed for patterns within +-0.06 %: evenly spread, two
   outliers, four against four, and the largest single image line of a real sine over random patterns.
2. Skew of the same size: a timing error dt of one core changes its samples of a sine at f by 2 pi f dt of the
   amplitude, so 0.06 % equals the skew dt = 6e-4 / (2 pi f) at f.
3. Learning per frame of 65,536 samples (8,192 per core), white noise sigma_n = 74 codes of the 16-bit words
   (-50 dBFS per sample, 7,500 codes per division, full scale 65,536): the offset of a core from its mean has a
   standard error sigma_n / sqrt(8,192 x 0.375) (a Hann window keeps 3/8 of the samples' weight); its gain from a
   sine of rms S has the standard error sigma_n / (S sqrt(8,192)) as a fraction, for a full-scale sine and for one at
   -40 dBFS, and none without a signal.

Usage: python gain_mismatch_numbers.py
"""

import numpy as np

G = 6e-4  # +-0.06 %
FS_CODES = 65536
SIGMA_N = 74.0
N_CORE = 65536 // 8


def images(g):
    g = np.asarray(g, float)
    P = np.fft.fft(g) / 8
    total = np.sum(np.abs(P[1:]) ** 2)
    # a real sine: its image lines at |m f_s/8 +- f| pair P_m with P_(8-m); each line carries |P_m|^2
    return float(total), float(np.max(np.abs(P[1:]) ** 2))


def db(x):
    return 10 * np.log10(x)


def main():
    print("1. Images of a gain spread within +-0.06 %, as a share of the signal's power")
    pats = {"evenly spread": np.linspace(-G, G, 8), "two outliers": [G, -G, 0, 0, 0, 0, 0, 0],
            "four against four": [G, -G] * 4, "four against four, grouped": [G] * 4 + [-G] * 4}
    for name, g in pats.items():
        tot, mx = images(g)
        sg = np.sqrt(np.mean((np.asarray(g) - np.mean(g)) ** 2))
        print(f"   {name:28s} sigma_g {sg*100:.4f} %: all images {db(tot):6.1f} dBc, largest line {db(mx):6.1f} dBc")
    rng = np.random.default_rng(1)
    tots, mxs = [], []
    for _ in range(20000):
        g = rng.uniform(-G, G, 8)
        t, m = images(g)
        tots.append(t)
        mxs.append(m)
    print(f"   random, uniform in +-0.06 %: all images median {db(np.median(tots)):.1f} dBc "
          f"(5-95 % {db(np.percentile(tots, 5)):.1f} to {db(np.percentile(tots, 95)):.1f}), largest line median "
          f"{db(np.median(mxs)):.1f} dBc (95 % {db(np.percentile(mxs, 95)):.1f})")
    print("2. Skew whose images match a 0.06 % gain error: dt = 6e-4 / (2 pi f)")
    for f in (10e6, 50e6, 100e6, 125e6):
        print(f"   f = {f/1e6:5.0f} MHz: dt = {6e-4/(2*np.pi*f)*1e12:6.2f} ps")
    print("3. Learning from one frame of 65,536 samples (8,192 per core), noise 74 codes rms")
    se_off = SIGMA_N / np.sqrt(N_CORE * 0.375)
    print(f"   offset: standard error {se_off:.2f} codes against offsets of up to +-90 codes")
    for name, lvl in (("full-scale sine", 0.0), ("sine at -40 dBFS", -40.0)):
        S = FS_CODES / (2 * np.sqrt(2)) * 10 ** (lvl / 20)
        se_g = SIGMA_N / (S * np.sqrt(N_CORE))
        frames = (se_g / (G / 10)) ** 2
        print(f"   gain, {name:16s}: S = {S:8.0f} codes rms, standard error {se_g*100:.4f} % per frame; "
              f"{max(frames, 1):.0f} frames for 0.006 % (a tenth of the spread)")
    print("   gain, no signal: no estimate (a gain multiplies the signal)")
    print(f"4. Against the data sheet's DC gain accuracy of +-1 % (> 5 mV/div): {1e-2/G:.0f} times larger")


if __name__ == "__main__":
    main()
