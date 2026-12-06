"""Is the DHO's ADC chain limited by noise or by distortion?  Draws Figure 119 and prints the numbers of Section 5.13.

Data (all DHO924S CH1 with the built-in generator, 1.6 Vpp, one channel at 1.25 GSa/s, cores matched), from dekajoule/oos
docs/protocols/adc-mode.md section 6.1 (measured 2026-11-21): noise and harmonics in dBc at 0.25, 0.5 and 1 V/div.
Open-input noise: dekajoule/oos docs/fork/core-offset.md, round 13: about 1.0 mV rms (point-to-point / sqrt 2) at
100 mV/div, 1.25 GSa/s, input open, after core-offset matching.

Full scale is 8.74 divisions (65536 codes / 7500 codes per division in OOS's raw words); a full-scale sine has
2^12 / (2 sqrt 2) = 1448 LSB rms.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "highlight": "#EED671",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
HIGHLIGHT_ALPHA = 0.24
LW = 1.5

FS_DIV = 65536 / 7500
VPP = 1.6
FS_RMS_LSB = 2 ** 12 / (2 * np.sqrt(2))

# V/div: noise dBc at 1, 10, 50 MHz; harmonics dBc (single values at 0.25 V/div, ranges over 1-50 MHz otherwise)
NOISE = {0.25: (-46.5, -49.3, -35.3), 0.5: (-40.0, -42.0, -30.3), 1.0: (-38.3, -38.9, -28.2)}
HARM = {0.25: (-49.1, -49.5, -57.8), 0.5: (-58.0, -49.0), 1.0: (-55.0, -47.0)}
OPEN_INPUT = (0.1, 1.0e-3)  # V/div, rms volts


def signal_dbfs(vdiv):
    return 20 * np.log10(VPP / (FS_DIV * vdiv))


def fs_rms_volts(vdiv):
    return FS_DIV * vdiv / (2 * np.sqrt(2))


def report():
    print("V/div  S(dBFS) | noise dBFS at 1/10/50 MHz | LSB rms | noise share of the error power (worst harmonic)")
    for v in (0.25, 0.5, 1.0):
        s = signal_dbfs(v)
        n = [x + s for x in NOISE[v]]
        lsb = [FS_RMS_LSB * 10 ** (x / 20) for x in n]
        # at 0.25 V/div each frequency has its own harmonic level; elsewhere only a range is given, so take its worst
        hs = HARM[v] if len(HARM[v]) == 3 else [max(HARM[v])] * 3
        shares = [10 ** (nc / 10) / (10 ** (nc / 10) + 10 ** (h / 10)) for nc, h in zip(NOISE[v], hs)]
        print(f"{v:4.2f}  {s:6.2f} | " + " ".join(f"{x:6.1f}" for x in n) + " | "
              + " ".join(f"{x:4.1f}" for x in lsb) + " | " + " ".join(f"{100 * x:3.0f}%" for x in shares))
    v, sigma = OPEN_INPUT
    l_open = 20 * np.log10(sigma / fs_rms_volts(v))
    print(f"open input, {v} V/div: {sigma * 1e3:.2f} mV rms = {l_open:.1f} dBFS = {FS_RMS_LSB * 10 ** (l_open / 20):.1f} LSB rms")
    print(f"12-bit quantisation: {20 * np.log10((1 / np.sqrt(12)) / FS_RMS_LSB):.1f} dBFS")
    for snr in (49.2, 50.0, 52.0, 53.6):
        print(f"noise-only ENOB for SNR {snr} dB: {(snr - 1.76) / 6.02:.2f} bits")
    for n_fft in (32768, 10 ** 6):
        print(f"per-bin level below the integrated noise, Hann, N = {n_fft}: {10 * np.log10(1.5 / (n_fft / 2)):.1f} dB")
    for sfdr in (49.0, 62.0):
        print(f"peak-method ENOB for a largest spur at -{sfdr} dBc: {(sfdr - 1.76) / 6.02:.2f} bits")
    return l_open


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


def draw(l_open):
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.1
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    ax.axhspan(-52.9, -49.9, color=COLORS["highlight"], alpha=HIGHLIGHT_ALPHA, linewidth=0, zorder=0,
               label="Rigol's typical ENOB 8.0–8.5 (MHO900)")
    ax.axhline(-74.0, color=COLORS["neutral"], linewidth=LW, linestyle=(0, (5, 2)), label="12-bit quantisation")
    vs = np.array([0.25, 0.5, 1.0])
    s = signal_dbfs(vs)
    for k, (marker, color, lab) in enumerate((("o", COLORS["primary"], "Noise, 1 MHz"),
                                              ("s", COLORS["cool_accent"], "Noise, 10 MHz"),
                                              ("^", COLORS["purple_accent"], "Noise, 50 MHz"))):
        ax.plot(vs, [NOISE[v][k] + si for v, si in zip(vs, s)], marker=marker, color=color, linewidth=LW,
                markersize=4.5, label=lab)
    ax.plot([OPEN_INPUT[0]], [l_open], marker="*", color=COLORS["primary"], linestyle="none", markersize=8,
            label="Noise, input open")
    hx = [0.25, 0.25, 0.25]
    ax.plot(hx, [h + s[0] for h in HARM[0.25]], marker="D", color=COLORS["warm_accent"], linestyle="none",
            markersize=4, label="Harmonics (range at 0.5, 1 V/div)")
    for v, si in zip(vs[1:], s[1:]):
        lo, hi = min(HARM[v]) + si, max(HARM[v]) + si
        ax.plot([v, v], [lo, hi], color=COLORS["warm_accent"], linewidth=LW)
        ax.plot([v, v], [lo, hi], marker="D", color=COLORS["warm_accent"], linestyle="none", markersize=4)
    ax.plot(vs, s - 49.3, color=COLORS["annotation"], linewidth=0.8, linestyle=":",
            label="A level fixed relative to the signal")
    ax.set_xscale("log")
    ax.set_xticks([0.1, 0.25, 0.5, 1.0])
    ax.set_xticklabels(["0.1", "0.25", "0.5", "1"])
    ax.minorticks_off()
    ax.set_xlim(0.08, 1.25)
    ax.set_ylim(-80, -30)
    ax.set_xlabel("Vertical scale (V/div)")
    ax.set_ylabel("Level relative to full scale (dBFS)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [
        "Same 1.6 Vpp sine at every scale:",
        "−2.7, −8.7, −14.7 dBFS",
        "Data: OOS adc-mode.md 6.1;",
        "open input: core-offset.md",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "adc_noise_vs_range"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    draw(report())
