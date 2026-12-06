"""Timing precision of interpolated threshold crossings on the DHO's samples; draws Figure 7 of
Time_tagging_implementation_plan.md and prints the numbers of its Section 3.

Model: a band-limited step (Gaussian step response, 10-90 % rise time 0.339/B), sampled at T_s with an arbitrary
phase, timed by linear interpolation at 50 % of its height. Noise 4.6 LSB rms of a 12-bit range per sample (main
note Section 5.13), independent between samples.
(a) systematic error of linear interpolation against the edge's position between samples, before calibration;
(b) random error from the noise, rms over the position, against the edge's height.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.special import erf

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
LW = 1.5
NOISE_LSB = 4.6
FS_LSB = 4096

CASES = [
    # label, sample spacing, analog bandwidth, colour, line style
    ("1 channel, 1.25 GSa/s, 250 MHz", 0.8e-9, 250e6, COLORS["primary"], "-"),
    ("1 channel, 1.25 GSa/s, 125 MHz model", 0.8e-9, 125e6, COLORS["cool_accent"], "-"),
    ("2 channels, 625 MSa/s, 250 MHz", 1.6e-9, 250e6, COLORS["warm_accent"], (0, (5, 2))),
    ("4 channels, 312.5 MSa/s, 20 MHz limit", 3.2e-9, 20e6, COLORS["purple_accent"], (0, (5, 2))),
]


def scan(ts, bw, amp_frac, n=1000):
    sig = (0.339 / bw) / 2.563
    amp = amp_frac * FS_LSB
    thr = 0.5 * amp
    xs, bias, sigt = [], [], []
    for phi in np.linspace(0, 1, n, endpoint=False):
        t = (np.arange(-60, 61) + phi) * ts
        v = 0.5 * amp * (1 + erf(t / (sig * np.sqrt(2))))
        i = np.where((v[:-1] < thr) & (v[1:] >= thr))[0][0]
        x = (thr - v[i]) / (v[i + 1] - v[i])
        xs.append(-t[i] / ts)  # true position of the crossing after sample i, in samples
        bias.append(t[i] + x * ts)  # true crossing at t = 0
        sigt.append(NOISE_LSB * np.sqrt((1 - x) ** 2 + x ** 2) / ((v[i + 1] - v[i]) / ts))
    xs, bias, sigt = np.array(xs), np.array(bias), np.array(sigt)
    order = np.argsort(xs)
    return xs[order], bias[order], np.sqrt(np.mean(sigt ** 2))


def configure_plot_style():
    plt.rcParams.update(
        {
            "figure.facecolor": COLORS["background"],
            "axes.facecolor": COLORS["background"],
            "axes.edgecolor": COLORS["axes"],
            "axes.labelcolor": COLORS["text"],
            "text.color": COLORS["text"],
            "xtick.color": COLORS["axes"],
            "ytick.color": COLORS["axes"],
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
            "font.size": FONT_SIZE,
            "axes.labelsize": FONT_SIZE,
            "xtick.labelsize": FONT_SIZE,
            "ytick.labelsize": FONT_SIZE,
            "legend.fontsize": FONT_SIZE,
            "axes.linewidth": 0.8,
            "xtick.top": True,
            "ytick.right": True,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": False,
            "axes.grid": False,
            "text.usetex": False,
            "mathtext.fontset": "cm",
            "axes.formatter.use_mathtext": True,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def closed_form():
    """Closed-form checks quoted in Section 3 of the note."""
    from scipy.stats import norm
    print("Closed form: slope at 50 % of a Gaussian edge S = 2.563 A / (sqrt(2 pi) t_r)")
    print(f"  coefficient 2.563 / sqrt(2 pi) = {2.563 / np.sqrt(2 * np.pi):.4f}")
    for bw in (250e6, 125e6):
        tr = 0.339 / bw
        sg = tr / 2.563
        amp = 0.8 * FS_LSB
        s_tan = amp / (np.sqrt(2 * np.pi) * sg)
        chord = (2 * norm.cdf(0.8e-9 / (2 * sg)) - 1) * amp / 0.8e-9
        for rho in (0.0, 1.0):
            k = np.sqrt((2 + rho) / 3)
            print(f"  B = {bw / 1e6:.0f} MHz, t_r = {tr * 1e9:.3f} ns, A = 80 % FS = {amp:.0f} LSB: "
                  f"S = {s_tan * 1e-9:.0f} LSB/ns, rho = {rho:.0f}: sigma_t = {k * NOISE_LSB / s_tan * 1e12:.2f} ps "
                  f"(tangent), {k * NOISE_LSB / chord * 1e12:.2f} ps (chord over 0.8 ns, ratio {chord / s_tan:.3f})")
    for n in (1e6, 1e7):
        print(f"  code density, N = {n:.0e}: sigma_F <= T_s / (2 sqrt N) = {0.8e-9 / (2 * np.sqrt(n)) * 1e12:.2f} ps; "
              f"width of one of 8 intervals: T_clk sqrt(p(1-p)/N) = "
              f"{6.4e-9 * np.sqrt((1 / 8) * (7 / 8) / n) * 1e12:.2f} ps")


def main():
    closed_form()
    print("case | interpolation error max / rms | noise sigma_t at 100 / 80 / 30 / 10 / 3 % of full scale")
    amps = np.geomspace(0.02, 1.0, 40)
    curves = {}
    for label, ts, bw, _c, _ls in CASES:
        xs, bias, _ = scan(ts, bw, 0.8)
        sig = [scan(ts, bw, a, n=300)[2] for a in amps]
        curves[label] = (xs, bias, np.array(sig))
        pts = [scan(ts, bw, a, n=300)[2] * 1e12 for a in (1.0, 0.8, 0.3, 0.1, 0.03)]
        print(f"{label} | {np.max(np.abs(bias)) * 1e12:.1f} / {np.sqrt(np.mean(bias ** 2)) * 1e12:.1f} ps | "
              + " / ".join(f"{p:.1f}" for p in pts) + " ps")

    configure_plot_style()
    fig = plt.figure(figsize=(7.0, 2.6 + 0.6), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[2.6, 0.6])
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    notes_ax = fig.add_subplot(gs[1, :])
    notes_ax.axis("off")
    for label, _ts, _bw, c, ls in CASES[:3]:
        xs, bias, _ = curves[label]
        ax1.plot(xs, bias * 1e12, color=c, linestyle=ls, linewidth=LW, label=label)
    ax1.axhline(0, color=COLORS["annotation"], linewidth=0.8)
    ax1.set_xlim(0, 1)
    ax1.set_xlabel("Position of the crossing between two samples, $x$")
    ax1.set_ylabel("Interpolation error before calibration (ps)")
    ax1.text(0.02, 0.97, "(a)", transform=ax1.transAxes, ha="left", va="top")
    for label, _ts, _bw, c, ls in CASES:
        ax2.plot(amps * 100, curves[label][2] * 1e12, color=c, linestyle=ls, linewidth=LW, label=label)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("Edge height (% of full scale)")
    ax2.set_ylabel("Timing noise from the ADC, rms (ps)")
    ax2.text(0.97, 0.97, "(b)", transform=ax2.transAxes, ha="right", va="top")
    handles, labels = ax2.get_legend_handles_labels()
    leg = notes_ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                          borderpad=0.0, ncol=2)
    notes = ["Edges: Gaussian step response,", "threshold at 50 %; noise 4.6 LSB rms", "(a) for an edge of 80 % of full scale"]
    notes_ax.annotate("\n".join(notes), xy=(1.0, 1.0), xycoords=leg, xytext=(14, 0), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "tt_precision"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
