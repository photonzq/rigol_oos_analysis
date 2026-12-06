"""Figure 2 of RTSA_implementation_plan.md: the spectrum-analyser image and the three ways of building the density map.

Option F keeps the difference map in FPGA block RAM, sweeps it out by DMA and clears it, and the RK3399 forms the
running sums (Section 5); option P keeps the displayed brightness in block RAM (rise, decay, scan as readout, after
fosphor), and the RK3399 only colours and draws it; option H streams two row indices per column and the RK3399 builds
the map. All share the FPGA front end, whose FFT engine includes the window and |X|^2 (Section 3); F and H share the
host's persistence, density and colour stage of Eq. (12).
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "highlight": "#EED671",
    "annotation": "#767676",
    "text": "#272727",
    "background": "#FFFFFF",
}


def configure_plot_style():
    plt.rcParams.update(
        {
            "figure.facecolor": COLORS["background"],
            "axes.facecolor": COLORS["background"],
            "text.color": COLORS["text"],
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
            "font.size": FONT_SIZE,
            "text.usetex": False,
            "mathtext.fontset": "cm",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def box(ax, x0, y0, w, h, text, edge, fill_alpha=0.10):
    ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", linewidth=1.0,
                                edgecolor=edge, facecolor=edge, alpha=fill_alpha))
    ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", linewidth=1.0,
                                edgecolor=edge, facecolor="none"))
    ax.text(x0 + w / 2, y0 + h / 2, text, ha="center", va="center", linespacing=1.3)
    return (x0, y0, w, h)


def arrow(ax, p, q, color, label=None, label_xy=None, shrink=8):
    # shrinkA/shrinkB (points) keep both ends clear of the boxes' rounded, padded outlines; shallow diagonals
    # get explicit end points below and above the boxes instead (shrink=0), since shrinking along a shallow line
    # moves its ends sideways rather than away from a horizontal border
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", color=color, linewidth=1.0,
                                                    shrinkA=shrink, shrinkB=shrink, mutation_scale=8))
    if label:
        ax.text(*label_xy, label, ha="center", va="center", color=color)


def main():
    configure_plot_style()
    fig, ax = plt.subplots(figsize=(8.9, 4.3), constrained_layout=True)
    ax.set_xlim(-0.2, 12.8)
    ax.set_ylim(-0.95, 4.05)
    ax.axis("off")
    k, f_col, h_col, a_col = COLORS["neutral"], COLORS["primary"], COLORS["warm_accent"], COLORS["annotation"]
    p_col = COLORS["cool_accent"]

    # regions
    ax.add_patch(Rectangle((-0.15, 1.75), 12.9, 2.25, facecolor=COLORS["highlight"], alpha=0.18, linewidth=0))
    ax.add_patch(Rectangle((-0.15, -0.9), 12.9, 2.25, facecolor="#C4CEDD", alpha=0.25, linewidth=0))
    ax.text(0.0, 3.85, "FPGA (XC7Z015 fabric)", ha="left", va="center")
    ax.text(0.0, 1.15, "RK3399 under OOS", ha="left", va="center")
    ax.plot([-0.15, 12.75], [1.55, 1.55], color=a_col, linewidth=1.0, linestyle=(0, (5, 2)))
    ax.text(0.0, 1.58, "PCIe DMA into RK3399 memory", ha="left", va="bottom", color=a_col)

    # common FPGA chain
    y1, hb = 2.95, 0.7
    b1 = box(ax, 0.0, y1, 1.35, hb, "ADC capture\n28 lanes,\n8 samples/clock", k)
    b2 = box(ax, 1.65, y1, 1.35, hb, "DDC\nNCO and\ncomplex mixer", k)
    b3 = box(ax, 3.3, y1, 1.35, hb, "Decimation\nCIC and FIR\n$R_\\mathrm{tot}$ = 16 or 8", k)
    b4 = box(ax, 4.95, y1, 1.6, hb, "Hop buffer,\nHann window, FFT\nof length $N$, $|X|^2$", k)
    b5 = box(ax, 6.85, y1, 1.9, hb, "$\\log_2$ to dB,\ncolumn min and max,\nrows $r_\\mathrm{lo}$ to $r_\\mathrm{hi}$", k)
    for a, b in ((b1, b2), (b2, b3), (b3, b4), (b4, b5)):
        arrow(ax, (a[0] + a[2], y1 + hb / 2), (b[0], y1 + hb / 2), k)

    # FPGA side blocks and the two options
    y2, h2 = 1.85, 0.72
    iq = box(ax, 1.45, y2, 1.6, h2, "I/Q ring buffer\nin DDR3 (optional)", k)
    tm = box(ax, 3.75, y2, 1.8, h2, "Traces (max, average),\nfrequency-mask trigger", k)
    fo = box(ax, 5.8, y2, 2.0, h2, "Option F: difference map\nin BRAM, read and cleared\nat $\\geq S/255$ per second",
             f_col, 0.16)
    ho = box(ax, 8.05, y2, 2.15, h2, "Option H: stream\n($r_\\mathrm{lo}$, $r_\\mathrm{hi}$) per column", h_col, 0.16)
    po = box(ax, 10.45, y2, 2.2, h2, "Option P: brightness in\nBRAM, rise and decay", p_col, 0.16)
    lo, hi = y1 - 0.1, y2 + h2 + 0.1  # diagonal ends: clear of the source's bottom and the target's top
    arrow(ax, (b3[0] + 0.3, lo), (iq[0] + 0.5, hi), k, shrink=0)
    arrow(ax, (b5[0] + 0.15, lo), (tm[0] + 1.5, hi), k, shrink=0)
    arrow(ax, (tm[0], y2 + 0.26), (iq[0] + iq[2], y2 + 0.26), k, "trigger", (3.4, y2 + 0.46))
    arrow(ax, (b5[0] + 0.65, lo), (fo[0] + 1.0, hi), f_col, shrink=0)
    arrow(ax, (b5[0] + 1.25, lo), (ho[0] + 1.0, hi), h_col, shrink=0)
    arrow(ax, (b5[0] + 1.8, lo), (po[0] + 1.1, hi), p_col, shrink=0)

    # host side: the F and H boxes sit above the shared persistence stage, so every arrow runs straight down;
    # option P's map arrives ready to draw
    y3 = 0.5
    hf = box(ax, 5.8, y3, 2.0, 0.72, "Maps arrive by DMA,\nrunning sums down\neach column", f_col, 0.16)
    hh = box(ax, 8.05, y3, 2.15, 0.72, "Map in RAM: two\nincrements per column,\nrunning sums per frame", h_col, 0.16)
    hp = box(ax, 10.45, y3, 2.2, 0.72, "8-bit map from the\ndecay scan, a few MB/s:\ncolour and draw only", p_col, 0.16)
    arrow(ax, (fo[0] + 1.0, y2), (hf[0] + 1.0, y3 + 0.72), f_col)
    arrow(ax, (ho[0] + 1.0, y2), (hh[0] + 1.0, y3 + 0.72), h_col)
    arrow(ax, (po[0] + 1.1, y2), (hp[0] + 1.1, y3 + 0.72), p_col)
    ty, th = -0.62, 0.62
    tail = box(ax, 5.8, ty, 4.4, th, "Persistence $P_k = \\alpha P_{k-1} + h_k$, density $d = P_k/N_k$,\n"
               "log colour in 256 levels, map scaled to the plot area", k)
    arrow(ax, (hf[0] + 1.0, y3), (hf[0] + 1.0, ty + th), f_col)
    arrow(ax, (hh[0] + 1.075, y3), (hh[0] + 1.075, ty + th), h_col)

    out = Path(__file__).resolve().parent.parent / "figures" / "rtsa_block_diagram"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
