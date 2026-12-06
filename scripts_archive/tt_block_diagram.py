"""Block diagram of the gap-free time tagger with its edge previews (Figure 6 of Time_tagging_implementation_plan.md).

Middle row: the tagging path, which sees every sample; the merger also drives the AUX OUT pulse. Top: the scope's own
blocks kept in the same image (preview P3). Bottom row: the delay lines of the raw samples, tapped before the optional
CFD, one for the snippet capture (P1) and one for the equivalent-time edge map (P2); the histogram units; and the
host. P1 takes a copy of each selected event's tag from the interpolators and sets the snippet bit in it. Solid arrows
carry samples or tags; the dashed line is read by the host through the DMA.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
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


def arrow(ax, p, q, color, dashed=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, linewidth=1.0, color=color,
                                 linestyle=(0, (4, 2)) if dashed else "-", shrinkA=0, shrinkB=0))


def right(b):
    return (b[0] + b[2] + 0.2, b[1] + b[3] / 2)


def left(b):
    return (b[0] - 0.2, b[1] + b[3] / 2)


def top(b):
    return (b[0] + b[2] / 2, b[1] + b[3] + 0.2)


def bottom(b):
    return (b[0] + b[2] / 2, b[1] - 0.2)


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
                         "font.size": FONT_SIZE, "mathtext.fontset": "cm", "pdf.fonttype": 42, "ps.fonttype": 42,
                         "savefig.facecolor": "white", "savefig.bbox": "tight"})
    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(-4, 54)
    ax.axis("off")
    c_main, c_prev, c_hist, c_host = COLORS["primary"], COLORS["cool_accent"], COLORS["purple_accent"], COLORS["neutral"]
    w, h, gap = 14.5, 11.0, 2.2
    xs = [0.5 + i * (w + gap) for i in range(6)]
    y = 23.0
    adc = box(ax, xs[0], y, w, h, "ADC capture,\ncore offsets,\n8 samples per\n6.4 ns clock", c_main)
    cond = box(ax, xs[1], y, w, h, "Optional CFD\non all eight\nsamples", c_main)
    det = box(ax, xs[2], y, w, h, "Crossing\ndetection,\nfour lanes", c_main)
    itp = box(ax, xs[3], y, w, h, "Four\ninterpolators,\nbias tables,\ntags, FIFOs", c_main)
    tag = box(ax, xs[4], y, w, h, "Merger, elastic\nFIFO, overflow\nmarks, pulse\non AUX OUT", c_main)
    dma = box(ax, xs[5], y, 15.0, h, "PCIe DMA\nto the RK3399", c_main)
    for a, b in ((adc, cond), (cond, det), (det, itp), (itp, tag), (tag, dma)):
        arrow(ax, right(a), left(b), c_main)

    scope = box(ax, xs[0], 42.0, 79.0, 9.0,
                "Scope's own blocks in this image (preview P3): trigger, DDR3 record, read path;\n"
                "the normal display, triggered on the same edges, with the scope's usual dead time", c_prev)
    arrow(ax, top(adc), (top(adc)[0], 41.8), c_prev)
    arrow(ax, right(scope), top(dma), c_prev)

    yb, hb = 2.0, 11.0
    dl = box(ax, xs[1], yb, w, hb, "Delay lines\nof the raw\nsamples, one\nper preview", c_prev)
    snip = box(ax, xs[2], yb, w, hb, "Snippets of\nselected events\n(preview P1)", c_prev)
    emap = box(ax, xs[3], yb, w, hb, "Edge map in\nequivalent time\n(preview P2)", c_prev)
    hist = box(ax, xs[4], yb, w, hb, "Histograms:\nstart–stop, $g^{(2)}$;\nrate counters", c_hist)
    host = box(ax, xs[5], yb, 15.0, hb, "RK3399: RAM\nring buffer,\nfiles, network", c_host)
    # raw samples, tapped at the ADC capture before the optional CFD, into both delay lines
    xa = bottom(adc)[0]
    ax.add_line(Line2D([xa, xa], [bottom(adc)[1], left(dl)[1]], color=c_prev, linewidth=1.0))
    arrow(ax, (xa, left(dl)[1]), left(dl), c_prev)
    arrow(ax, right(dl), left(snip), c_prev)  # the snippets' delay line
    y2, xe = 0.3, emap[0] + 3.0  # the edge map's delay line, routed under the snippets
    ax.add_line(Line2D([bottom(dl)[0], bottom(dl)[0], xe], [bottom(dl)[1], y2, y2], color=c_prev, linewidth=1.0))
    arrow(ax, (xe, y2), (xe, bottom(emap)[1]), c_prev)
    arrow(ax, bottom(det), top(snip), c_prev)  # selected events
    # P1 takes a copy of the event's tag from the interpolators and sets the snippet bit in it
    xp, xi, yt = snip[0] + 0.85 * snip[2], itp[0] + 0.2 * itp[2], 18.0
    ax.add_line(Line2D([xp, xi], [yt, yt], color=c_prev, linewidth=1.0))
    arrow(ax, (xp, yt), (xp, top(snip)[1]), c_prev)
    arrow(ax, (xi, yt), (xi, bottom(itp)[1]), c_prev)
    arrow(ax, bottom(itp), top(emap), c_prev)
    arrow(ax, bottom(tag), top(hist), c_hist)
    arrow(ax, bottom(dma), top(host), c_host)

    ybus = -1.4
    for b in (snip, emap, hist):
        x0 = b[0] + b[2] / 2
        ax.add_line(Line2D([x0, x0], [b[1] - 0.2, ybus], color=c_host, linewidth=1.0, linestyle=(0, (4, 2))))
    xh = host[0] + host[2] / 2
    ax.add_line(Line2D([snip[0] + snip[2] / 2, xh], [ybus, ybus], color=c_host, linewidth=1.0,
                       linestyle=(0, (4, 2))))
    arrow(ax, (xh, ybus), (xh, host[1] - 0.2), c_host, dashed=True)
    ax.text((emap[0] + hist[0] + hist[2]) / 2, ybus - 0.8, "read by the host through the DMA", ha="center",
            va="top", fontsize=FONT_SIZE, color=COLORS["text"])

    out = Path(__file__).resolve().parent.parent / "figures" / "tt_block_diagram"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
