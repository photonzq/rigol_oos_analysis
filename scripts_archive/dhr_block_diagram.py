"""Block diagram of the DDC receiver and the high-resolution digitizer with their output paths (Figure 4 of
DDC_and_hires_implementation_plan.md).

Top row: the DDC path (NCO and mixer, then a narrowband or a wideband decimator). Middle row: the high-resolution
digitizer. Both feed the stream formatter, which sends packets to the PCIe DMA and the host, and can capture into, or
buffer through, the FPGA-side DDR3. Bottom row: the DAC output stage and the AUX OUT modulator, fed directly from the
decimators.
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


def arrow(ax, p, q, color, both=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="<|-|>" if both else "-|>", mutation_scale=8, linewidth=1.0,
                                 color=color, shrinkA=0, shrinkB=0))


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
                         "font.size": FONT_SIZE, "mathtext.fontset": "cm", "pdf.fonttype": 42, "ps.fonttype": 42,
                         "savefig.facecolor": "white", "savefig.bbox": "tight"})
    fig, ax = plt.subplots(figsize=(7.0, 4.1))
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 57.5)
    ax.axis("off")
    c_ddc, c_hr, c_out, c_host = COLORS["primary"], COLORS["cool_accent"], COLORS["warm_accent"], COLORS["neutral"]
    w, gap = 14.5, 2.2
    xs = [0.5 + i * (w + gap) for i in range(6)]
    y_top, y_mid, y_bot, h = 44.0, 24.0, 2.0, 12.0

    adc = box(ax, xs[0], y_mid, w, y_top + h - y_mid, "ADC capture,\ncore offsets,\n8 samples per\n6.4 ns clock",
              c_host)
    nco = box(ax, xs[1], y_top, w, h, "NCO and\nmixer, 16 DSP\nper DDC", c_ddc)
    dec = box(ax, xs[2], y_top, w, h, "Narrowband or\nwideband\ndecimator,\nI and Q", c_ddc)
    poly = box(ax, xs[1], y_mid, w, h, "Polyphase CIC\nby 8, 4 or 2,\nall channels", c_hr)
    cic = box(ax, xs[2], y_mid, w, h, "CIC and FIR\nper channel,\n16 or 24 bit", c_hr)
    fmt = box(ax, xs[3], y_mid, w, y_top + h - y_mid, "Stream\nformatter:\npackets with\nsample\n"
              "counters and\noverflow\ncounts", c_host)
    dma = box(ax, xs[4], y_mid + 10, w, h, "PCIe DMA\nto the RK3399", c_host)
    host = box(ax, xs[5], y_mid + 4, w + 0.5, h + 12, "RK3399: RAM\nring buffer,\nfiles; LAN,\nUSB device\n"
               "port, USB\nstick", c_host)
    ddr = box(ax, xs[3], y_bot, w, h + 2, "FPGA-side\nDDR3: capture\nor elastic\nbuffer", c_host)
    dac_stage = box(ax, xs[1], y_bot, 2 * w + gap, h + 2, "DAC output stage:\nselect, interpolate,\n"
                    "scale; IF modulator;\nsigma-delta", c_out)
    dac = box(ax, xs[0], y_bot, w, h + 2, "AD9744 DAC\n(S models);\nAUX OUT", c_out)

    def right(b, f=0.5):
        return (b[0] + b[2] + 0.2, b[1] + b[3] * f)

    def left(b, f=0.5):
        return (b[0] - 0.2, b[1] + b[3] * f)

    arrow(ax, right(adc, (y_top + h / 2 - adc[1]) / adc[3]), left(nco), c_ddc)
    arrow(ax, right(adc, (y_mid + h / 2 - adc[1]) / adc[3]), left(poly), c_hr)
    arrow(ax, right(nco), left(dec), c_ddc)
    arrow(ax, right(poly), left(cic), c_hr)
    arrow(ax, right(dec), left(fmt, (y_top + h / 2 - fmt[1]) / fmt[3]), c_ddc)
    arrow(ax, right(cic), left(fmt, (y_mid + h / 2 - fmt[1]) / fmt[3]), c_hr)
    arrow(ax, right(fmt, (dma[1] + h / 2 - fmt[1]) / fmt[3]), left(dma), c_host)
    arrow(ax, right(dma), left(host, (dma[1] + h / 2 - host[1]) / host[3]), c_host)
    arrow(ax, (fmt[0] + fmt[2] / 2, fmt[1] - 0.2), (ddr[0] + ddr[2] / 2, ddr[1] + ddr[3] + 0.2), c_host, both=True)
    # bus from both decimators' outputs down to the DAC output stage; the junction sits just after the decimators'
    # right edges, clear of the arrowheads at the formatter
    xb = xs[2] + w + 0.55
    y_dec, y_cic = y_top + h / 2, y_mid + h / 2
    y_turn = dac_stage[1] + dac_stage[3] + 2.5
    x_in = xs[2] + w / 2
    for yy in (y_dec, y_cic):
        ax.plot([xb], [yy], marker="o", markersize=3.0, color=c_out, zorder=5)
    ax.add_line(Line2D([xb, xb], [y_dec, y_turn], color=c_out, linewidth=1.0))
    ax.add_line(Line2D([xb, x_in], [y_turn, y_turn], color=c_out, linewidth=1.0))
    arrow(ax, (x_in, y_turn), (x_in, dac_stage[1] + dac_stage[3] + 0.2), c_out)
    arrow(ax, left(dac_stage), right(dac), c_out)

    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_block_diagram"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
