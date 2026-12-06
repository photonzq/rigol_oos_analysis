"""Time efficiency of a CPU-side lock-in on the stock DHO800/DHO900 FPGA.

The scope records a block, stops, and only then transfers it over PCIe. A lock-in
that demodulates the transferred blocks on the RK3399 therefore sees the signal only
for a fraction d of the wall-clock time. Below twice the analog noise bandwidth B the
stock sample-rate divider keeps one sample in N with no filter, so white noise
folds into the kept band and raises the noise density by 2B/R.

    d(R)   = 1 / (1 + 2 n_ch R / Gamma)          duty cycle (2 bytes per sample)
    eta(R) = d(R) * min(1, R / (2 B))            time efficiency vs an ideal
                                                 continuous, alias-free demodulator

Inputs:
    Gamma = 300 MB/s  measured C2H read rate (OOS docs: 4 ch x 10 M points,
                      80 MB in 236-283 ms, i.e. 280-340 MB/s)
    n_ch  = 2         signal and reference channel
    B     = 20 MHz (front-end bandwidth limit) and 250 MHz (rated bandwidth of the
            top model), both conditions, not measured noise bandwidths
The arm/stop overhead (milliseconds) is neglected against records of 0.1 s and longer.

Measured points (OOS 0.2.3 release notes, DHO924S, XY with two channels): the share of the time the records cover,
which is d itself, at 5, 2 and 1 ms/div: 97, 92 and 70 % at 12.1, 23.1 and 44 records a second. The record lengths
d/r = 80, 40 and 16 ms are those of 100 kpts at R = 1.25, 2.5 and 6.25 MSa/s. The efficiency that follows from each,
eta = d * R / (2B), is drawn for B = 20 MHz: the divider keeps one sample in N without averaging, so the share covered
and the efficiency for noise move in opposite directions.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import LogFormatterMathtext

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

# OOS 0.2.3 release notes, DHO924S, XY, two channels: (time base in ms/div, R in Sa/s, records a second, share d)
MEASURED = [(5, 1.25e6, 12.1, 0.97), (2, 2.5e6, 23.1, 0.92), (1, 6.25e6, 44.0, 0.70)]


def configure_plot_style() -> None:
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
            "axes.titlesize": FONT_SIZE,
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


GAMMA = 300e6  # bytes per second over PCIe (measured, see docstring)
N_CH = 2


def efficiency(rate: np.ndarray, bandwidth: float) -> np.ndarray:
    duty = 1.0 / (1.0 + 2.0 * N_CH * rate / GAMMA)
    folding = np.minimum(1.0, rate / (2.0 * bandwidth))
    return duty * folding


def main() -> None:
    configure_plot_style()
    rate = np.logspace(6, np.log10(625e6), 600)  # per-channel sample rate, 2-channel mode tops at 625 MSa/s

    width, height, panel = 4.2, 3.24, 2.3
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    for bandwidth, color, style, label in [
        (20e6, COLORS["primary"], "-", r"$B = 20$ MHz (bandwidth limit on)"),
        (250e6, COLORS["warm_accent"], (0, (5, 2)), r"$B = 250$ MHz (full rated bandwidth)"),
    ]:
        eta = efficiency(rate, bandwidth)
        ax.plot(rate / 1e6, 100 * eta, color=color, linestyle=style, linewidth=1.5, label=label)
    # optimum of the bandwidth-limited case: R = 2B = 40 MSa/s
    e_opt = 100 * efficiency(np.array([40e6]), 20e6)[0]
    ax.plot([40], [e_opt], "o", color=COLORS["primary"], markersize=3.5)
    ax.annotate(
        f"{e_opt:.0f} % at 40 MSa/s",
        xy=(40, e_opt),
        xytext=(6, 3),
        textcoords="offset points",
        color=COLORS["text"],
    )
    # measured share covered (d) and the efficiency that follows from it with the 20 MHz limit on
    r_meas = np.array([m[1] for m in MEASURED])
    d_meas = np.array([m[3] for m in MEASURED])
    eta_meas = d_meas * np.minimum(1.0, r_meas / (2.0 * 20e6))
    for r, d, e in zip(r_meas, d_meas, eta_meas):
        ax.plot([r / 1e6, r / 1e6], [100 * e, 100 * d], color=COLORS["annotation"], linewidth=0.8,
                linestyle=(0, (5, 2)), zorder=1)
    ax.plot(r_meas / 1e6, 100 * d_meas, "o", markersize=4.5, markerfacecolor="white",
            markeredgecolor=COLORS["cool_accent"], markeredgewidth=1.2, linestyle="none", zorder=3,
            label=r"share covered, OOS 0.2.3 ($d$)")
    ax.plot(r_meas / 1e6, 100 * eta_meas, "o", markersize=4.5, color=COLORS["cool_accent"], linestyle="none",
            zorder=3, label=r"$\eta = d\,R/2B$ from it, $B = 20$ MHz")
    # full rated bandwidth: the best legal rate in 2-channel mode is the maximum, 625 MSa/s
    e_full = 100 * efficiency(np.array([625e6]), 250e6)[0]
    ax.plot([625], [e_full], "o", color=COLORS["warm_accent"], markersize=3.5, clip_on=False)
    ax.annotate(
        f"{e_full:.0f} % at 625 MSa/s",
        xy=(625, e_full),
        xytext=(-88, -16),
        textcoords="offset points",
        color=COLORS["text"],
    )
    ax.axhline(100, color=COLORS["neutral"], linewidth=1.5, linestyle=(0, (5, 2)), label="continuous FPGA demodulator")

    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.set_xlim(1, 625)
    ax.set_ylim(0, 108)
    ax.set_xlabel(r"Sample rate per channel, $R$ (MSa/s)")
    ax.set_ylabel(r"Time efficiency, $\eta$ (%)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [r"Lines: Eqs. (9)–(11), $\Gamma$ = 300 MB/s,",
             r"$n_\mathrm{ch}$ = 2",
             "Circles: DHO924S, XY, two channels,",
             "5, 2 and 1 ms/div from left to right"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)

    out = Path(__file__).resolve().parent.parent / "figures" / "cpu_lockin_efficiency"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png"))


if __name__ == "__main__":
    main()
