"""Figure of the MCA plan's Section 12 ("The clamp and the node's capacitance"): what the candidate clamps of the passive
prefilter do at the voltages that normal pulses reach. Top: the clamp's current against R2's current at the same
node voltage, R2' = R2 || 1 Mohm; bottom: the change of the clamp's capacitance from its value at 0 V. Both at 25 C,
from the ngspice runs of mca_clamp_spice.py with the vendors' models (runs/mca_clamp/alone_*_25C: iv.txt and
ivneg.txt from the DC sweeps, cv.tsv from the AC analyses at 1 MHz). Shaded: the node's range for the FAST SDD's
pulses up to 40 keV on the tails of 10^6 X-rays of 5.9 keV a second, 0 to 0.18 V; dashed: the tails' mean, 0.063 V.
Plot style from the user's plotting guide.

Usage: python mca_clamp_figure.py [run folder]   (default: the notes folder's runs/mca_clamp)
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import LogFormatterMathtext  # noqa: E402

NOTES = Path(__file__).resolve().parent.parent
OUT = NOTES / "figures" / "mca_clamp_curves"
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D", "cool_accent": "#477A57",
          "purple_accent": "#6B5B95", "teal_accent": "#3F7F82", "brown_accent": "#7D5C46",
          "grey_accent": "#6F6F6F", "highlight": "#EED671", "annotation": "#767676", "text": "#272727",
          "axes": "#000000", "background": "#FFFFFF"}
HIGHLIGHT_ALPHA = 0.24
DASHED = (0, (5, 2))
R2P = 9.09e3 * 1e6 / (9.09e3 + 1e6)          # R2 || the scope's 1 Mohm
V_TOP, V_TAILS = 0.18, 0.063                 # top of a 40 keV pulse on the tails of 10^6/s; the tails' mean

# (run name in mca_clamp_spice.py, legend label as in the plan's table, colour, line style)
CLAMPS = [
    ("one BAV199 per polarity", "One BAV199, a diode per\npolarity (chosen)", COLORS["primary"], "-"),
    ("one BAV199 diode, reset polarity only", "One BAV199 diode, for the\nreset's polarity only",
     COLORS["primary"], DASHED),
    ("one BAV99 per polarity", "One BAV99, a diode per\npolarity", COLORS["warm_accent"], "-"),
    ("one BAV99 diode, reset polarity only", "One BAV99 diode, for the\nreset's polarity only",
     COLORS["warm_accent"], DASHED),
    ("two BAV99 in series per polarity", "Two BAV99, two diodes in\nseries per polarity", COLORS["brown_accent"],
     "-"),
    ("two MMBT3904, base tied to collector", "Two MMBT3904, base tied to\ncollector, one per polarity",
     COLORS["cool_accent"], "-"),
]


def configure_plot_style():
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"], "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"], "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE, "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE, "axes.linewidth": 0.8,
        "axes.spines.top": True, "axes.spines.right": True, "xtick.top": True, "ytick.right": True,
        "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False, "axes.grid": False,
        "text.usetex": False, "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True, "pdf.fonttype": 42,
        "ps.fonttype": 42, "savefig.facecolor": "white", "savefig.bbox": "tight"})


def slug(name):          # as in mca_clamp_spice.py
    return "".join(c if c.isalnum() else "_" for c in name)[:40]


def load(run, name):
    folder = run / f"alone_{slug(name)}_25C"
    pos = np.loadtxt(folder / "iv.txt", skiprows=1)
    neg = np.loadtxt(folder / "ivneg.txt", skiprows=1)[::-1]
    iv = np.vstack([neg[:-1], pos])
    v, i = iv[:, 1], -iv[:, 2]          # as in mca_clamp_spice.clamp_alone
    cv = np.loadtxt(folder / "cv.tsv", skiprows=1)
    return v, i, cv[:, 0], cv[:, 1]


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else NOTES / "runs" / "mca_clamp"
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 + 2.2, 2.3 + 2.3), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[4.2, 2.2])
    ax_i = fig.add_subplot(gs[0, 0])
    ax_c = fig.add_subplot(gs[1, 0], sharex=ax_i)
    notes = fig.add_subplot(gs[:, 1])
    notes.axis("off")
    for ax in (ax_i, ax_c):
        ax.axvspan(0.0, V_TOP, color=COLORS["highlight"], alpha=HIGHLIGHT_ALPHA, linewidth=0, label="_nolegend_",
                   zorder=0)
        ax.axvline(V_TAILS, color=COLORS["annotation"], linestyle=DASHED, linewidth=0.8, zorder=1)
    for name, label, color, style in CLAMPS:
        v, i, vc, c = load(run, name)
        k = (np.abs(v) >= 0.005) & (np.abs(v) <= 0.35)
        ratio = i[k] / (v[k] / R2P)
        ax_i.plot(v[k][v[k] < 0], ratio[v[k] < 0], color=color, linestyle=style, linewidth=1.5, label=label)
        ax_i.plot(v[k][v[k] > 0], ratio[v[k] > 0], color=color, linestyle=style, linewidth=1.5,
                  label="_nolegend_")
        c0 = np.interp(0.0, vc, c)
        ax_c.plot(vc, c - c0, color=color, linestyle=style, linewidth=1.5, label="_nolegend_")
    ax_i.set_yscale("log")
    ax_i.set_ylim(1e-9, 1.0)
    ax_i.yaxis.set_major_formatter(LogFormatterMathtext())
    ax_i.set_ylabel("Clamp current over the\n" + r"current in $R_2'$")
    ax_c.set_xlim(-0.35, 0.35)
    ax_c.set_xlabel("Node voltage (V)")
    ax_c.set_ylabel(r"Capacitance change from 0 V, $\Delta C$ (pF)")
    plt.setp(ax_i.get_xticklabels(), visible=False)
    leg = notes.legend(*ax_i.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                       borderaxespad=0.0, borderpad=0.0, labelspacing=0.9)
    lines = ["25 °C, vendor models in ngspice", "Shaded: the node's range for pulses",
             "up to 40 keV on the tails of $10^{6}$", "X-rays of 5.9 keV a second",
             "Grey dashed: the tails' mean"]
    notes.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -12), textcoords="offset points",
                   ha="left", va="top", linespacing=1.5)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT.with_suffix(".png"), dpi=600)
    fig.savefig(OUT.with_suffix(".pdf"))
    plt.close(fig)
    print(f"saved {OUT.with_suffix('.png')} and .pdf")


if __name__ == "__main__":
    main()
