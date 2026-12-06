"""Numbers of the Welch-PSD ladder in OOS_lockin_watch.md, Section 5.15 (Eq. 67): records taken with the custom
image's boxcar (Section 5.14) at decimation ratios R = 1, 16, 256 and 4096, each band taken up to 0.1 of its
record's output rate, the lowest band down to 10 Hz.

Prints, per rung: the output rate, the band, the window length L for the band's RBW, the record of K half-overlapping
segments and its duration; the boxcar's droop at 0.1 f_out (Eq. 54 for large R) and the white-density check of Eq. (67).
"""

from math import log10, pi, sin

F_CH = 1.25e9      # one channel at the full rate
ENBW = 1.5         # Hann, in bins
K = 32             # averaged segments, half-overlapping
EDGE = 0.1         # each band up to EDGE * f_out
F_LOW = 10.0       # lowest frequency of the ladder, Hz
STEP = 16


def main():
    ratios = [1, 16, 256, 4096]  # 4096 at the bottom: the 16-bit word adds 0.22 dB there (0.84 at 16,384, 2.67 at 65,536)
    total = 0.0
    for i, r in enumerate(ratios):
        f_out = F_CH / r
        top = EDGE * f_out if r > 1 else None
        lowest = i == len(ratios) - 1
        f_lo = F_LOW if lowest else EDGE * (F_CH / ratios[i + 1])
        rbw = f_lo / 2
        L = ENBW * f_out / rbw
        M = (K + 1) * L / 2
        t = M / f_out
        total += t
        top_s = f"{top:,.0f} Hz" if top else "the analog bandwidth"
        print(f"R = {r:6d}: f_out = {f_out:,.0f} Sa/s, band {f_lo:,.3g} Hz to {top_s}, RBW {rbw:,.3g} Hz, "
              f"L = {L:,.0f}, M = {M:,.0f} samples, {t:.3g} s")
    print(f"total acquisition {total:.1f} s")
    droop = 20 * log10(sin(pi * EDGE) / (pi * EDGE))
    print(f"boxcar droop at {EDGE} f_out (large R): {droop:.3f} dB")
    sigma2, r = 1.0, 4096
    s_in = 2 * sigma2 / F_CH
    s_out = 2 * (sigma2 / r) / (F_CH / r)
    n_fs, sq = 49.2, 6.02 * 16 + 1.76  # ADC noise below a full-scale sine per sample (one channel); 16-bit word
    for r in (4096, 16384, 65536):
        avg = n_fs + 10 * log10(r)
        print(f"R = {r}: averaged noise {avg:.1f} dB below full scale, the word's rounding adds "
              f"{10 * log10(1 + 10 ** ((avg - sq) / 10)):.2f} dB")
    print(f"white density in {s_in:.4e}, after the boxcar {s_out:.4e} (ratio {s_out / s_in:.3f})")

    # the cross-spectrum ladder: two channels at 625 MSa/s each, the same ratios on both
    f2 = F_CH / 2
    print("\nTwo-channel mode, 625 MSa/s per channel, same ratios on both channels:")
    for i, r in enumerate(ratios):
        f_out = f2 / r
        top = EDGE * f_out if r > 1 else None
        f_lo = F_LOW if i == len(ratios) - 1 else EDGE * (f2 / ratios[i + 1])
        top_s = f"{top:,.0f} Hz" if top else "the analog bandwidth (needs B <= 312.5 MHz)"
        print(f"  R = {r:6d}: f_out = {f_out:,.0f} Sa/s, band {f_lo:,.4g} Hz to {top_s}")
    # recording time for M averaged segments at a given RBW: T = (M + 1) L / (2 f_out) = (M + 1) ENBW / (2 RBW)
    for rbw in (F_LOW / 2,):
        for m in (100, 1000, 10000):
            t = (m + 1) * ENBW / (2 * rbw)
            gain = 5 * log10(m)
            L = ENBW * (f2 / ratios[-1]) / rbw
            samples = (m + 1) * L / 2
            print(f"  lowest band, RBW {rbw} Hz, M = {m}: {5 * log10(m):.0f} dB below one channel's floor, "
                  f"T = {t:,.0f} s = {t / 3600:.2f} h, {samples:,.0f} samples per channel (L = {L:,.0f})")
    # next band up for comparison
    f_lo = EDGE * (f2 / ratios[-1])
    for m in (100, 10000):
        print(f"  band from {f_lo:.0f} Hz, RBW {f_lo / 2:.0f} Hz, M = {m}: T = {(m + 1) * ENBW / f_lo:.2f} s")


if __name__ == "__main__":
    main()
