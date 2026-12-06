"""Signal-chain numbers of the DDC receiver and the high-resolution digitizer, and Figure 6 of
DDC_and_hires_implementation_plan.md (its Sections 2 and 3).

Prints the output rates per CIC rate change, the noise-limited SNR and ENOB against the output bandwidth, the alias
rejection at the band edge of the two kinds of first decimation stage and of the CIC stage, the latency and the loop
crossover.
(a) SNR and ENOB against the output bandwidth, from the measured per-sample noise of -49.2 dBFS (main note Eq. 33),
    for the 1-, 2- and 4-channel modes. Assumes the same per-sample noise in every mode, white over each mode's Nyquist
    band. A DDC's complex band of width B counts as B.
(b) Alias rejection at the band edge (0.4 f_out) against the output rate f_out: the first decimation stage as a boxcar
    of P samples (first order, free in the DSP cascade) and as a five-stage polyphase CIC (fifth order); the CIC stage
    that follows gives 63 dB at the band edge.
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
    "purple_accent": "#6B5B95",
    "teal_accent": "#3F7F82",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
LW = 1.5

F_ADC = 1.25e9
F_CLK = 156.25e6
N_FS = -49.2  # dBFS per sample, main note Eq. (33)
MODES = [(1, COLORS["primary"], "-"), (2, COLORS["warm_accent"], (0, (5, 2))),
         (4, COLORS["cool_accent"], (0, (5, 2, 1, 2)))]


def snr(bandwidth, m):
    f_ch = F_ADC / m
    return -N_FS + 10 * np.log10(f_ch / (2 * bandwidth))


def enob(s):
    return (s - 1.76) / 6.02


def first_stage(f_out, p, order):
    """|H| of a P-sample boxcar at the worst alias of the band edge, raised to the stage order."""
    delta = 0.4 * f_out
    f_ch = p * F_CLK
    h = np.abs(np.sin(np.pi * delta / F_CLK) / (p * np.sin(np.pi * (F_CLK - delta) / f_ch)))
    return 20 * order * np.log10(h)


def cic_stage():
    return 5 * 20 * np.log10(abs(np.sin(0.8 * np.pi) / (0.8 * np.pi)))


def report():
    print("Output rate f_out = f_clk / (2 R_CIC):")
    for r in (1, 2, 16, 64, 256, 1024, 4096):
        f = F_CLK / (2 * r)
        print(f"  R_CIC = {r:5d}: f_out = {f / 1e6:9.4f} MSa/s, DDC band 0.8 f_out = {0.8 * f / 1e6:8.4f} MHz, "
              f"hi-res band 0.4 f_out = {0.4 * f / 1e6:8.4f} MHz, latency 13/f_out + 0.26 us = "
              f"{(13 / f + 0.26e-6) * 1e6:9.2f} us, loop crossover 1/(8 tau) = {1 / (8 * (13 / f + 0.26e-6)) / 1e3:8.2f} kHz")
    print("\nNoise-limited SNR and ENOB (1-channel mode; 2-/4-channel modes 3.0/6.0 dB lower):")
    for b in (62.5e6, 25e6, 1e6, 1e5, 1e4, 7.63e3, 1e3, 100, 1):
        s = snr(b, 1)
        print(f"  B = {b:12.1f} Hz: SNR = {s:6.1f} dB, ENOB = {enob(s):5.2f} bits")
    print(f"  16-bit word: 6.02 x 16 + 1.76 = {6.02 * 16 + 1.76:.1f} dB; 24-bit: {6.02 * 24 + 1.76:.1f} dB")
    print(f"\nCIC stage, N = 5, band edge at 0.8 of its output Nyquist: {cic_stage():.1f} dB")
    print("First stage at the band edge 0.4 f_out (dB):")
    for f in (19.07e3, 76.3e3, 266e3, 305e3, 1.221e6, 4.883e6, 78.125e6):
        row = [f"{first_stage(f, p, 1):7.1f}" for p in (8, 4, 2)]
        row5 = [f"{first_stage(f, p, 5):7.1f}" for p in (8, 4, 2)]
        print(f"  f_out = {f / 1e6:8.4f} MSa/s: first order P = 8/4/2: {' '.join(row)}; fifth order: {' '.join(row5)}")
    # where the first-order stage equals the CIC stage, 1-channel mode
    fs = np.geomspace(1e3, 1e8, 20000)
    cross = fs[np.argmin(np.abs(first_stage(fs, 8, 1) - cic_stage()))]
    print(f"  first order meets the CIC stage's {cic_stage():.1f} dB at f_out = {cross / 1e3:.0f} kSa/s (P = 8)")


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


def draw():
    configure_plot_style()
    fig = plt.figure(figsize=(7.0, 2.8 + 0.75), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[2.8, 0.75])
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    notes_ax = fig.add_subplot(gs[1, :])
    notes_ax.axis("off")

    b = np.geomspace(1, 1e8, 400)
    for m, c, ls in MODES:
        ax1.plot(b, snr(b, m), color=c, linestyle=ls, linewidth=LW,
                 label=f"{m} channel{'s' if m > 1 else ''}, " + ("1.25 GSa/s" if m == 1 else f"{F_ADC / m / 1e6:g} MSa/s"))
    ax1.axhline(6.02 * 16 + 1.76, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax1.text(1.5, 6.02 * 16 + 1.76 + 2, "16-bit words", color=COLORS["annotation"], va="bottom", ha="left")
    ax1.set_xscale("log")
    ax1.xaxis.set_major_formatter(LogFormatterMathtext())
    ax1.set_xlim(1, 1e8)
    ax1.set_ylim(40, 150)
    ax1.set_xlabel("Output bandwidth, $B$ (Hz)")
    ax1.set_ylabel("Noise-limited SNR, full-scale sine (dB)")
    sec = ax1.secondary_yaxis("right", functions=(enob, lambda e: 6.02 * e + 1.76))
    sec.set_ylabel("ENOB (bits)")
    ax1.text(0.97, 0.97, "(a)", transform=ax1.transAxes, ha="right", va="top")

    f = np.geomspace(1e4, 1e8, 400)
    ax2.plot(f, first_stage(f, 8, 1), color=COLORS["purple_accent"], linewidth=LW,
             label="First stage, boxcar of 8 (first order)")
    ax2.plot(f, first_stage(f, 8, 5), color=COLORS["teal_accent"], linestyle=(0, (5, 2)), linewidth=LW,
             label="First stage, polyphase CIC of 8 (fifth order)")
    ax2.axhline(cic_stage(), color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax2.text(1.3e4, cic_stage() + 2, "CIC stage", color=COLORS["annotation"], va="bottom", ha="left")
    ax2.set_xscale("log")
    ax2.xaxis.set_major_formatter(LogFormatterMathtext())
    ax2.set_xlim(1e4, 1e8)
    ax2.set_ylim(-200, 0)
    ax2.set_xlabel(r"Output rate, $f_\mathrm{out}$ (Sa/s)")
    ax2.set_ylabel("Alias rejection at the band edge (dB)")
    ax2.text(0.03, 0.97, "(b)", transform=ax2.transAxes, ha="left", va="top")

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    leg = notes_ax.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                          borderpad=0.0, ncol=2)
    notes = ["(a) white noise of $-49.2$ dBFS per sample", "(b) one-channel mode, band edge at $0.4\\,f_\\mathrm{out}$"]
    notes_ax.annotate("\n".join(notes), xy=(1.0, 1.0), xycoords=leg, xytext=(14, 0), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_signal_chain"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


if __name__ == "__main__":
    report()
    draw()
