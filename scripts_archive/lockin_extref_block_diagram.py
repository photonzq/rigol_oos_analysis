"""Block diagram of the external-reference lock-in (Figure 1 of Lockin_extref_implementation_plan.md), with front A,
the default: two narrowband chains sharing one NCO for n = 1 (for n >= 2 the signal's mixer takes a second
accumulator at n f0).

Top row: the signal path (CH1, mixer at n f0, decimator, rotation by -n theta_r, time-constant filter). Bottom row:
the reference path (CH2, mixer at f0, the identical decimator, angle and size of R). Middle row: the preview scope,
the shared NCO and the frequency tracking that steers it. Right: the stream formatter towards the RK3399, and the
analog outputs. Front B (the DDC plan's real front at 0 Hz with back ends) replaces the mixers and decimators by a
shared real front and one back end per channel; Section 3 of the plan says when.

Usage: python lockin_extref_block_diagram.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "text": "#272727",
}


def box(ax, x, y, w, h, text, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", linewidth=1.2,
                                edgecolor=color, facecolor="white"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=FONT_SIZE, color=COLORS["text"],
            linespacing=1.3)
    return (x, y, w, h)


def arrow(ax, p, q, color):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, linewidth=1.0, color=color, shrinkA=0,
                                 shrinkB=0))


def line(ax, xs, ys, color):
    ax.add_line(Line2D(xs, ys, color=color, linewidth=1.0))


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
                         "font.size": FONT_SIZE, "mathtext.fontset": "cm", "pdf.fonttype": 42, "ps.fonttype": 42,
                         "savefig.facecolor": "white", "savefig.bbox": "tight"})
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 63)
    ax.axis("off")
    c_s, c_r, c_n, c_o, c_h = (COLORS["primary"], COLORS["cool_accent"], COLORS["purple_accent"],
                               COLORS["warm_accent"], COLORS["neutral"])
    w, gap, h = 14.5, 2.2, 13.0
    xs = [0.5 + i * (w + gap) for i in range(6)]
    ya, yb, yc = 46.0, 25.0, 4.0

    ch1 = box(ax, xs[0], ya, w, h, "CH1, signal:\n625 MSa/s,\n4 samples\nper clock", c_s)
    ch2 = box(ax, xs[0], yc, w, h, "CH2,\nreference:\n625 MSa/s,\nsampled\n0.8 ns later", c_r)
    prev = box(ax, xs[0], yb, w, h, "Preview scope:\nedge trigger,\n16 k samples", c_h)
    mixa = box(ax, xs[1], ya, w, h, "Mixer at $n f_0$,\n8 DSP slices,\ncascade sum", c_s)
    nco = box(ax, xs[1], yb, w, h, "NCOs, 48 bit:\n$f_0$ and $n f_0$,\nstarted\ntogether", c_n)
    mixc = box(ax, xs[1], yc, w, h, "Mixer at $f_0$,\n8 DSP slices,\ncascade sum", c_r)
    deca = box(ax, xs[2], ya, w, h, "Decimator:\nCIC, half-band;\n$S$ at $f_\\mathrm{out}$", c_s)
    track = box(ax, xs[2], yb, w, h, "Frequency\ntracking:\ncrossings,\nFLL or PLL", c_n)
    decc = box(ax, xs[2], yc, w, h, "Identical\ndecimator;\n$R$ at $f_\\mathrm{out}$", c_r)
    rot = box(ax, xs[3], ya, w, h, "Rotate $S$ by\n$-n\\hat{\\theta}_r$\n(CORDIC)", c_s)
    ang = box(ax, xs[3], yc, w, h, "Angle $\\hat{\\theta}_r$\nand size of $R$\n(CORDIC);\nstagger\nremoved", c_r)
    tc = box(ax, xs[4], ya, w, h, "Time constant:\n1 to 8 stages\non $X$ and $Y$", c_s)
    x5, w5 = xs[5] + 1.6, w - 0.6
    fmt = box(ax, x5, yb, w5, ya + h - yb, "Stream\nformatter,\nPCIe DMA:\nRK3399 RAM,\nUSB, LAN;\nor DDR3", c_h)
    dac = box(ax, x5, yc, w5, h, "$X$ on the DAC\n(S models);\n$Y$ on\nAUX OUT", c_o)

    def right(b, f=0.5):
        return (b[0] + b[2] + 0.2, b[1] + b[3] * f)

    def left(b, f=0.5):
        return (b[0] - 0.2, b[1] + b[3] * f)

    def top(b, f=0.5):
        return (b[0] + b[2] * f, b[1] + b[3] + 0.2)

    def bottom(b, f=0.5):
        return (b[0] + b[2] * f, b[1] - 0.2)

    arrow(ax, right(ch1), left(mixa), c_s)
    arrow(ax, right(ch2), left(mixc), c_r)
    arrow(ax, bottom(ch1), top(prev), c_h)
    arrow(ax, top(ch2), bottom(prev), c_h)
    arrow(ax, top(nco), bottom(mixa), c_n)
    arrow(ax, bottom(nco), top(mixc), c_n)
    arrow(ax, right(mixa), left(deca), c_s)
    arrow(ax, right(mixc), left(decc), c_r)
    arrow(ax, right(deca), left(rot), c_s)
    arrow(ax, right(decc), left(ang), c_r)
    arrow(ax, top(ang, 0.62), bottom(rot, 0.62), c_r)
    arrow(ax, right(rot), left(tc), c_s)
    # the tracking loop: from the angle box up into the tracking box, and on to the NCO
    x0 = ang[0] + ang[2] * 0.22
    line(ax, [x0, x0], [ang[1] + ang[3] + 0.2, yb + h / 2], c_n)
    arrow(ax, (x0, yb + h / 2), right(track), c_n)
    arrow(ax, left(track), right(nco), c_n)
    # outputs: the filter feeds the formatter and, by a bus, the analog outputs
    xb = (tc[0] + tc[2] + x5) / 2
    line(ax, [tc[0] + tc[2] + 0.2, xb], [ya + h / 2, ya + h / 2], c_o)
    arrow(ax, (xb, ya + h / 2), left(fmt, (ya + h / 2 - fmt[1]) / fmt[3]), c_h)
    line(ax, [xb, xb], [ya + h / 2, yc + h / 2], c_o)
    arrow(ax, (xb, yc + h / 2), left(dac), c_o)
    ax.plot([xb], [ya + h / 2], marker="o", markersize=2.5, color=c_o)

    out = Path(__file__).resolve().parent.parent / "figures" / "lockin_block_diagram"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
