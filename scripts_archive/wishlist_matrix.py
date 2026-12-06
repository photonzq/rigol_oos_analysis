"""Feasibility matrix of the Red Pitaya / Moku wishlist (Section 5.12 of the note): draws Figure 88.

Classes (judgements of the note, not measurements):
  N  now, in software under OOS on transferred records
  I  needs an own FPGA image that fits the XC7Z015 with room to spare
  T  needs an own image that fits only as a separate image, or depends on an unknown
     (DAC clock source, pin map, the MHO900's FMK230T toolchain)
  B  blocked by the hardware
A trailing '*' marks a reduced version that works now in software (gapped records, or an external generator).
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "cool_accent": "#477A57",
    "warm_accent": "#9E403D",
    "highlight": "#EED671",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

CLASS_STYLE = {
    "N": (COLORS["cool_accent"], "white", "Now, in software"),
    "I": (COLORS["primary"], "white", "Own image, fits"),
    "T": (COLORS["highlight"], COLORS["text"], "Own image, tight or conditional"),
    "B": (COLORS["warm_accent"], "white", "Blocked by the hardware"),
}

COLUMNS = ["DHO, no\ngenerator", "DHO S\nmodels", "MHO900"]

# (function, DHO without generator, DHO S model, MHO900); group boundaries after rows 10 and 17
ROWS = [
    ("Lock-in, gap-free, several demodulators", "I*", "I*", "T*"),
    ("Harmonic demodulation (2f, 3f, …)", "I*", "I*", "T*"),
    ("AM/FM and sideband demodulation", "I", "I", "T"),
    ("Phasemeter (digital PLL)", "I", "I", "T"),
    ("Spectrum analyser (FFT, zoom)", "N", "N", "N"),
    ("Real-time spectrum analyser", "T", "T", "T"),
    ("SDR, multi-channel DDC receiver", "I", "I", "T"),
    ("Time tagging, interval statistics", "I*", "I*", "T*"),
    ("Pulse-height and counting histograms", "I*", "I*", "T*"),
    ("Boxcar, periodic waveform averaging", "I*", "I*", "T*"),
    ("Phase noise, Allan deviation", "I*", "I*", "T*"),
    ("Arithmetic on results (ratios)", "I*", "I*", "T*"),
    ("Data logging, streaming", "N", "N", "N"),
    ("Function and arbitrary generator", "B", "N", "N"),
    ("Frequency response, impedance", "N*", "N", "N"),
    ("PID or IIR filter, input to output", "B", "I", "T"),
    ("Optical PLL, offset lock", "B", "I", "T"),
    ("Laser lock box (PDH)", "B", "T", "T"),
    ("Dither locks of several actuators", "B", "T", "T"),
    ("Pulsed transmit and receive", "B", "T", "T"),
    ("Several instruments at once", "T", "T", "T"),
    ("User-programmable FPGA slot", "T", "T", "T"),
    ("Threshold logic to a digital output", "I", "I", "T"),
    ("External reference, multi-unit sync", "B", "B", "B"),
    ("Current or differential input", "B", "B", "B"),
    ("Fast digital outputs, patterns", "B", "B", "B"),
    ("10–100 GbE streaming", "B", "B", "B"),
]
GROUP_BREAKS = (13, 20)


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
            "legend.frameon": False,
            "axes.grid": False,
            "text.usetex": False,
            "mathtext.fontset": "cm",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def main():
    configure_plot_style()
    n = len(ROWS)
    width, height, panel = 4.6, 0.2 * n + 0.7, 2.0
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    for i, row in enumerate(ROWS):
        y = n - 1 - i
        for j, cell in enumerate(row[1:]):
            face, ink, _ = CLASS_STYLE[cell[0]]
            ax.add_patch(Rectangle((j, y), 1, 1, facecolor=face, edgecolor="white", linewidth=1.2))
            ax.text(j + 0.5, y + 0.5, cell, ha="center", va="center", color=ink)
    for b in GROUP_BREAKS:
        ax.axhline(n - b, color=COLORS["axes"], linewidth=1.2)
    ax.set_xlim(0, 3)
    ax.set_ylim(0, n)
    ax.set_xticks([0.5, 1.5, 2.5])
    ax.set_xticklabels(COLUMNS)
    ax.xaxis.tick_top()
    ax.set_yticks([n - 0.5 - i for i in range(n)])
    ax.set_yticklabels([r[0] for r in ROWS])
    ax.tick_params(length=0)
    handles = [Patch(facecolor=CLASS_STYLE[k][0], edgecolor="none", label=f"{k}: {CLASS_STYLE[k][2]}") for k in "NITB"]
    leg = notes_ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                          borderpad=0.0)
    notes = [
        "*: a reduced version works now",
        "(gapped records or an",
        "external generator)",
        "Groups, top to bottom:",
        "measurement only; with an",
        "analog output; platform",
        "MHO900 T entries become I",
        "on XC7K160T boards",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "wishlist_matrix"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)
    for r in ROWS:
        print(" | ".join(r))


if __name__ == "__main__":
    main()
