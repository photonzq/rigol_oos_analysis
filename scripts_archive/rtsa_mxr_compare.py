"""The 100 % POI duration against the resolution bandwidth: the plan's design points and Keysight's Infiniium MXR.

For an FFT of length N with a hop of H samples at the complex rate f_sc, RBW = ENBW * f_sc / N and the shortest event
that one frame captures whole lasts T_100 = (N + H - 1) / f_sc (RTSA_implementation_plan.md, Eqs. 2 and 4). Their
product does not depend on the span or on N:

    T_100 * RBW = ENBW * (N + H - 1) / N  ~  ENBW * (1 + H/N)

which is 1.5 * 1.5 = 2.25 for a Hann window with 50 % overlap (the plan's Eq. 28).

Data:
- the plan's table of Section 2 (R_tot = 16: 62.5 MHz span, N = 1024 to 16384; R_tot = 8: 125 MHz span, N = 2048 to
  8192), recomputed here from Eqs. (1)-(4);
- the MXR B-Series data sheet (Keysight 3123-1557, page 30, "Real Time Spectrum Analysis and Digital Down Conversion"):
  spans of 40, 80, 160 and 320 MHz at 50, 100, 200 and 400 MSa/s, RBW with the Hanning window 18.3, 36.6, 73.2 and
  146 kHz, and "100 % POI" 122, 62, 30 and 15 us at 25,000 to 200,000 FFTs a second. The RBWs imply N = 4096
  (f_sc / RBW_rect, with 12.2 kHz rectangular at 50 MSa/s) and the rates a hop of 2000 samples.
Draws the plan's Figure 45 and prints the products.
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
ENBW_HANN = 1.5
F_ADC = 1.25e9


def configure_plot_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"], "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"], "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE, "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE, "axes.linewidth": 0.8, "xtick.top": True,
        "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False,
        "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "savefig.bbox": "tight"})


def plan_points(r_tot, n_values):
    f_sc = F_ADC / r_tot
    rows = []
    for n in n_values:
        h = n // 2
        rbw = ENBW_HANN * f_sc / n
        t100 = (n + h - 1) / f_sc
        rows.append((n, rbw, t100))
    return f_sc, rows


# MXR B-Series data sheet, page 30: span (Hz), f_sc (Sa/s), Hanning RBW (Hz), 100 % POI (s), FFTs a second
MXR = [(40e6, 50e6, 18.3e3, 122e-6, 25_000), (80e6, 100e6, 36.6e3, 62e-6, 50_000),
       (160e6, 200e6, 73.2e3, 30e-6, 100_000), (320e6, 400e6, 146e3, 15e-6, 200_000)]


def main() -> None:
    configure_plot_style()
    f16, p16 = plan_points(16, [1024, 2048, 4096, 8192, 16384])
    f8, p8 = plan_points(8, [2048, 4096, 8192])
    print("plan, R_tot = 16 (62.5 MHz span):")
    for n, rbw, t in p16:
        print(f"  N = {n:5d}: RBW {rbw / 1e3:6.1f} kHz, T_100 {t * 1e6:6.1f} us, product {rbw * t:.3f}")
    print("plan, R_tot = 8 (125 MHz span):")
    for n, rbw, t in p8:
        print(f"  N = {n:5d}: RBW {rbw / 1e3:6.1f} kHz, T_100 {t * 1e6:6.1f} us, product {rbw * t:.3f}")
    print("MXR (data sheet):")
    for span, fsc, rbw, t, rate in MXR:
        hop = fsc / rate
        t_rule = (4096 + hop - 1) / fsc
        print(f"  span {span / 1e6:4.0f} MHz: hop {hop:6.0f}, RBW {rbw / 1e3:5.1f} kHz, POI {t * 1e6:5.1f} us "
              f"(rule {t_rule * 1e6:5.1f} us), product {rbw * t:.3f}, N from RBW {1.5 * fsc / rbw:6.0f}")

    width, height, panel = 4.2, 3.24, 2.3
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    rbw_line = np.logspace(np.log10(4e3), np.log10(2.5e5), 200)
    ax.plot(rbw_line / 1e3, 2.25 / rbw_line * 1e6, color=COLORS["neutral"], linewidth=1.5, linestyle=(0, (5, 2)),
            label=r"$T_{100\,\%}\cdot\mathrm{RBW} = 2.25$ (Hann, 50 % overlap)")
    # the 125 MHz points coincide with three of the 62.5 MHz points: hollow squares behind, filled circles in front
    ax.plot([r / 1e3 for _, r, _ in p8], [t * 1e6 for _, _, t in p8], "s", markersize=7.0, markerfacecolor="white",
            markeredgecolor=COLORS["cool_accent"], markeredgewidth=1.2, linestyle="none", zorder=2,
            label="plan, 125 MHz span")
    ax.plot([r / 1e3 for _, r, _ in p16], [t * 1e6 for _, _, t in p16], "o", markersize=4.0,
            color=COLORS["primary"], linestyle="none", zorder=3, label="plan, 62.5 MHz span")
    ax.plot([m[2] / 1e3 for m in MXR], [m[3] * 1e6 for m in MXR], "D", markersize=4.5,
            color=COLORS["warm_accent"], linestyle="none", label="Keysight MXR, 40–320 MHz")
    for span, _, rbw, t, _ in MXR:
        ax.annotate(f"{span / 1e6:.0f} MHz", xy=(rbw / 1e3, t * 1e6), xytext=(5, 3), textcoords="offset points",
                    color=COLORS["warm_accent"])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.yaxis.set_major_formatter(LogFormatterMathtext())
    ax.set_xlabel("Resolution bandwidth, Hann window (kHz)")
    ax.set_ylabel(r"Shortest event seen whole, $T_{100\,\%}$ (µs)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["Plan: Eqs. (2) and (4), $N$ = 1024–16384", "MXR: data sheet 3123-1557, p. 30;",
             "$N$ = 4096, hop of 2000 samples", "The span sets the rate, not the trade-off"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "rtsa_mxr_compare"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
