"""Figure and numbers for the ripple of the DHO914S noise density (main note Section 5.13).

(a) The density per full scale on a linear frequency axis, 0 to 140 MHz, on 20 mV/div and 1 V/div: a Welch density
    (Hann, 2^16-sample segments, 50 % overlap, the whole record) with lines removed (bins above three times a running
    median replaced by it) and smoothed by a running median over 1 MHz for display.
(b) The correlation coefficient of the noise with itself L samples earlier, for the noisiest core and for the mean
    of the other seven, on 1 V/div: the record minus its per-core means, high-passed above about 3 MHz (a 417-sample
    moving average subtracted), and r_j(L) = sum y_j[n] x[n-L] / sqrt(sum y_j^2 sum x[n-L]^2) over the samples n of
    core phase j, by block FFTs (16,384-sample blocks zero-padded to 32,768).
Also prints, for 20 mV/div, 1 V/div and 10 V/div, the noisiest core's r at 112, 224 and 336 samples (14, 28 and
42 conversions of one core), its standard deviation relative to the median core, and the AR(1)-in-14-conversions
values (-a, a^2, -a^3) that its r(112) implies.

Usage: python noise914_ripple_figure.py <data_dir> <noise_psd_dir> <figure_dir> <out_dir>
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import welch

FS = 1.25e9
DIV_FS = 8.74


def load(npsd, path):
    rec = npsd.load_record(path)
    (ch,) = list(rec.counts)
    return rec.counts[ch].astype(np.float64) * rec.volts_per_count(ch)


def density(v, vdiv):
    f, S = welch(v, fs=FS, window="hann", nperseg=1 << 16, noverlap=1 << 15, scaling="density")
    f, S = f[1:], S[1:]
    med = median_filter(S, size=101, mode="nearest")
    S = np.where(S > 3 * med, med, S)
    df = f[1] - f[0]
    S = median_filter(S, size=int(1e6 / df) | 1, mode="nearest")
    ref = DIV_FS * vdiv / (2 * np.sqrt(2))
    return f, 10 * np.log10(S) - 20 * np.log10(ref)


def prepare(v):
    x = v - v.mean()
    n = x.size - x.size % 8
    x = x[:n].reshape(-1, 8)
    x = (x - x.mean(axis=0)).ravel()
    k = 417
    c = np.concatenate(([0.0], np.cumsum(x)))
    ma = (c[k:] - c[:-k]) / k
    start = k // 2 + (-(k // 2)) % 8  # keep core phase 0 at index 0
    off = start - k // 2
    m = min(x.size - start, ma.size - off)
    return x[start:start + m] - ma[off:off + m]


def per_core_corr(x, maxlag=400, block=1 << 14):
    """r[j, L] for core phase j of the later sample, L = 0..maxlag."""
    n = (x.size // block) * block
    x = x[:n]
    num = np.zeros((8, maxlag + 1))
    for b in range(n // block):
        seg = x[b * block:(b + 1) * block]
        X = np.fft.rfft(seg, 2 * block)
        for j in range(8):
            y = np.zeros(block)
            y[j::8] = seg[j::8]
            Y = np.fft.rfft(y, 2 * block)
            num[j] += np.fft.irfft(Y * np.conj(X))[:maxlag + 1]
    var = np.array([np.mean(x[j::8] ** 2) for j in range(8)])
    r = np.zeros_like(num)
    for j in range(8):
        cnt = np.array([block // 8 - (L + (8 - j) % 8) // 8 for L in range(maxlag + 1)], dtype=float) * (n // block)
        cnt = np.maximum(cnt, 1)
        for L in range(maxlag + 1):
            r[j, L] = num[j, L] / cnt[L] / np.sqrt(var[j] * var[(j - L) % 8])
    return r, np.sqrt(var)


def main():
    data_dir, npsd_dir, fig_dir, out_dir = (Path(a) for a in sys.argv[1:5])
    sys.path.insert(0, str(npsd_dir))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import noise_psd as npsd  # noqa: E402
    import matplotlib.pyplot as plt  # noqa: E402
    from plot_style import COLORS, LINEWIDTH, configure_plot_style  # noqa: E402

    results = {}
    dens = {}
    corr = None
    for name, vdiv in (("RigolDS20mV0", 0.02), ("RigolDS1V0", 1.0), ("RigolDS10V0", 10.0)):
        v = load(npsd, data_dir / f"{name}.bin")
        if name != "RigolDS10V0":
            dens[name] = density(v, vdiv)
        x = prepare(v)
        r, sd = per_core_corr(x)
        a = int(np.argmax(sd))
        others = [j for j in range(8) if j != a]
        res = dict(noisy_core=a, sd_rel=float(sd[a] / np.median(sd)),
                   r112=float(r[a, 112]), r224=float(r[a, 224]), r336=float(r[a, 336]),
                   ar_pred=[float(r[a, 112]), float(r[a, 112] ** 2), float(r[a, 112] ** 3)],
                   others_r112_mean=float(np.mean(r[others, 112])))
        results[name] = res
        print(f"{name}: noisiest core phase {a}, sd {res['sd_rel']:.3f} x median; r(112) {res['r112']:+.3f}, "
              f"r(224) {res['r224']:+.3f}, r(336) {res['r336']:+.3f}; AR prediction from r(112): "
              f"{res['ar_pred'][1]:+.3f} at 224, {res['ar_pred'][2]:+.3f} at 336; other cores' mean r(112) "
              f"{res['others_r112_mean']:+.3f}")
        if name == "RigolDS1V0":
            corr = (r, a, others)
        del v, x

    configure_plot_style()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.0, 5.0), constrained_layout=True)
    for (name, (f, Ld)), c, lab in zip(dens.items(), (COLORS["warm_accent"], COLORS["purple_accent"]),
                                       ("20 mV/div", "1 V/div")):
        sel = f <= 140e6
        ax1.plot(f[sel] / 1e6, Ld[sel], color=c, linewidth=LINEWIDTH["primary"], label=lab)
    ax1.set_xlim(0, 140)
    ax1.set_ylim(-142, -132)
    ax1.set_xlabel(r"Frequency, $f$ (MHz)")
    ax1.set_ylabel(r"$L_d$ (dBFS/Hz)")
    ax1.legend(loc="upper right", ncol=2)
    ax1.text(0.01, 0.04, "(a)", transform=ax1.transAxes, ha="left", va="bottom")
    r, a, others = corr
    L = np.arange(r.shape[1])
    ax2.plot(L, r[a], color=COLORS["primary"], linewidth=LINEWIDTH["primary"], label="noisiest core")
    ax2.plot(L, np.mean(r[others], axis=0), color=COLORS["grey_accent"], linewidth=LINEWIDTH["primary"],
             label="mean of the other seven")
    ax2.axhline(0, color=COLORS["neutral"], linewidth=0.6)
    ax2.vlines([112, 224, 336], -0.42, 0.4, color=COLORS["annotation"], linestyle=":", linewidth=0.8)
    ax2.set_xlim(2, 400)
    ax2.set_ylim(-0.6, 0.4)
    ax2.set_xlabel(r"Lag, $L$ (samples at 1.25 GSa/s)")
    ax2.set_ylabel(r"Correlation, $r(L)$")
    ax2.legend(loc="lower right", ncol=2)
    ax2.text(0.01, 0.04, "(b)", transform=ax2.transAxes, ha="left", va="bottom")
    fig_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_ripple.{ext}", dpi=600)
    plt.close(fig)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "noise914_ripple_figure.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
