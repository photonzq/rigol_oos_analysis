"""The measured noise density of the scope at 1 mV/div and 1 V/div, and the effective bits it leaves in a band.

Usage: python noise_density_figure.py <1mV.csv> <1V.csv> <out_stem>
The csv files come from digitize_noise_density.py (the user's plot of 28 Nov 2026, 0.63 kHz to 625 MHz). Draws the
main note's figure after Figure 119 (Section 5.13) as <out_stem>.png (600 dpi) and .pdf:
  (a) the digitized density, as the running median over 11 pixel columns (spectral lines shortened), with the white
      level that -49.2 dBFS per sample implies at 1 V/div and the 1 mV/div model of the MCA plan (3.16 nV/rtHz with a
      1/f corner at 0.57 MHz, from DHO804 forum data);
  (b) the effective bits of a full-scale sine in a band from 0 to B, from the density with its lines removed (running
      median over 41 columns), against the white model of Eq. (33); the boxcars of Section 5.14's table at 1 V/div
      are marked at B = f_s / (2R), and the 100 MSa/s output at B = 50 MHz.
Full scale is 8.74 divisions, so a full-scale sine is 3.090 V_div rms. The numbers are those of
noise_density_estimates.py, which prints them.
"""
import csv
import math
import sys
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
LW = 1.5
FS = 1.25e9
NYQ = FS / 2
SINE = 65536 / 7500 / (2 * math.sqrt(2))


def configure_plot_style():
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"],
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": FONT_SIZE, "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE,
        "xtick.labelsize": FONT_SIZE, "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE,
        "axes.linewidth": 0.8, "axes.spines.top": True, "axes.spines.right": True,
        "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.facecolor": "white", "savefig.bbox": "tight",
    })


def load(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    return {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}


def running_median(v, window):
    h = window // 2
    lv = np.log10(v)
    return 10 ** np.array([np.median(lv[max(0, i - h): i + h + 1]) for i in range(len(lv))])


def fine(f, asd, n=400_000):
    keep = f <= NYQ * 1.0001
    grid = np.logspace(0, math.log10(NYQ), n)
    a = 10 ** np.interp(np.log10(grid), np.log10(f[keep]), np.log10(asd[keep]))
    return grid, a


def enob_of_band(grid, asd, vdiv):
    p = np.cumsum(asd ** 2 * np.gradient(grid))
    snr = 20 * np.log10(SINE * vdiv / np.sqrt(p))
    return (snr - 1.76) / 6.02


def enob_boxcar(grid, asd, r, vdiv):
    x = math.pi * grid / FS
    h2 = (np.sin(r * x) / (r * np.sin(x))) ** 2
    p = np.sum(asd ** 2 * h2 * np.gradient(grid))
    return (20 * math.log10(SINE * vdiv / math.sqrt(p)) - 1.76) / 6.02


def main():
    mv, v1, out = load(sys.argv[1]), load(sys.argv[2]), Path(sys.argv[3])
    configure_plot_style()
    fig = plt.figure(figsize=(6.3, 5.4), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[4.2, 2.1])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[1, 0], sharex=ax_a)
    notes = fig.add_subplot(gs[:, 1])
    notes.axis("off")

    f = v1["f_Hz"]
    sel = f <= NYQ
    ax_a.plot(f[sel], v1["floor_V_rtHz"][sel], color=COLORS["primary"], lw=LW, label="1 V/div, measured")
    ax_a.plot(f[sel], mv["floor_V_rtHz"][sel], color=COLORS["warm_accent"], lw=LW, label="1 mV/div, measured")
    white_1v = SINE * 10 ** (-49.2 / 20) / math.sqrt(NYQ)
    ax_a.plot([f[0], NYQ], [white_1v, white_1v], color=COLORS["primary"], lw=LW, linestyle=(0, (5, 2)),
              label="1 V/div, white model of Eq. (33):\n−49.2 dBFS per sample")
    fm = np.logspace(math.log10(f[0]), math.log10(NYQ), 400)
    ax_a.plot(fm, 3.16e-9 * np.sqrt(1 + 0.57e6 / fm), color=COLORS["warm_accent"], lw=LW, linestyle=(0, (5, 2)),
              label="1 mV/div, model of the MCA plan")
    ax_a.set_xscale("log")
    ax_a.set_yscale("log")
    ax_a.set_ylabel(r"Noise density (V/$\sqrt{\mathrm{Hz}}$)")
    ax_a.yaxis.set_major_formatter(LogFormatterMathtext())
    ax_a.text(0.02, 0.96, "(a)", transform=ax_a.transAxes, va="top", ha="left")
    plt.setp(ax_a.get_xticklabels(), visible=False)

    curves = {}
    for name, c, vdiv, col in (("1 V/div", v1, 1.0, COLORS["primary"]), ("1 mV/div", mv, 1e-3, COLORS["warm_accent"])):
        grid, a = fine(c["f_Hz"], running_median(c["centre_V_rtHz"], 41))
        e = enob_of_band(grid, a, vdiv)
        s = grid >= f[0]
        ax_b.plot(grid[s], e[s], color=col, lw=LW, label="_nolegend_")
        curves[name] = (grid, a, e)
    bw = np.logspace(math.log10(f[0]), math.log10(NYQ), 300)
    ax_b.plot(bw, (49.2 + 10 * np.log10(NYQ / bw) - 1.76) / 6.02, color=COLORS["primary"], lw=LW,
              linestyle=(0, (5, 2)), label="_nolegend_")
    grid, a, _ = curves["1 V/div"]
    rs = (16, 256, 4096, 65536)
    ax_b.plot([FS / (2 * r) for r in rs], [enob_boxcar(grid, a, r, 1.0) for r in rs], "s", ms=4,
              color=COLORS["neutral"], label="1 V/div, boxcars of Section 5.14,\n" + r"$R$ = 16 to 65,536")
    for name, col in (("1 V/div", COLORS["primary"]), ("1 mV/div", COLORS["warm_accent"])):
        g, _, e = curves[name]
        ax_b.plot([50e6], [float(np.interp(math.log10(50e6), np.log10(g), e))], "o", ms=5, mfc="white", mec=col,
                  mew=1.2, label="_nolegend_")
    ax_b.plot([], [], "o", ms=5, mfc="white", mec=COLORS["neutral"], mew=1.2, label="100 MSa/s output, $B$ = 50 MHz")
    ax_b.set_xscale("log")
    ax_b.set_xlim(f[0], 1.2 * NYQ)
    ax_b.set_ylim(4, 16)
    ax_b.set_xlabel(r"Frequency, or band edge $B$ (Hz)")
    ax_b.set_ylabel("Effective bits in the band 0 to $B$")
    ax_b.xaxis.set_major_formatter(LogFormatterMathtext())
    ax_b.text(0.02, 0.96, "(b)", transform=ax_b.transAxes, va="top", ha="left")

    handles, labels = [], []
    for ax in (ax_a, ax_b):
        h, l = ax.get_legend_handles_labels()
        handles += h
        labels += l
    leg = notes.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0, borderpad=0.0)
    notes.annotate("\n".join([
        "Digitized from the plot of 28 Nov 2026,",
        "0.63 kHz to 625 MHz (1.25 GSa/s).",
        "(a) running median over 11 columns,",
        "spectral lines shortened.",
        "(b) lines removed (41 columns);",
        "full-scale sine 3.09 V rms at 1 V/div.",
    ]), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points", ha="left", va="top", linespacing=1.5)

    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("written", out.with_suffix(".png"), out.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
