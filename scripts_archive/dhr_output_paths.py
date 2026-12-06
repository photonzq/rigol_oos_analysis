"""Output paths of the DDC receiver and the high-resolution digitizer: sustained rates, what they carry, record
lengths; Figure 8 of DDC_and_hires_implementation_plan.md (its Section 4).

Rates are the main note's (Sections 2.3, 5.5, 5.7, 5.8, 6.3): measured where it says so, otherwise a bound or a
typical value for the controller. The rear port's streaming interface is the plan's estimate (its Eqs. 11-12, from
scripts_archive/usb_throughput_model.py): the ADALM-PLUTO's measured 26.1 MiB/s to the HackRF One's 40 MB/s.
Output sets are examples from the plan's Section 2.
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
    "brown_accent": "#7D5C46",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
MIB = 2 ** 20
F_CLK = 156.25e6

# name, low, high (MB/s), kind
PATHS = [
    ("FPGA-side DDR3, write", 2500e6, 2500e6, "measured (at least)"),
    ("PCIe Gen2 x4 into RAM, own image", 752 * MIB, 752 * MIB, "measured"),
    ("PCIe Gen2 x2 into RAM, own image", 575 * MIB, 575 * MIB, "measured"),
    ("PCIe x2, stock driver's record reads", 280e6, 340e6, "measured"),
    ("USB 2.0 ceiling, 13 packets per microframe", 53.2e6, 53.2e6, "bound"),
    ("Front USB-A to a USB stick (USB 2)", 35e6, 40e6, "typical"),
    ("USB 2 gigabit Ethernet adapter, front port", 28.5e6, 35.2e6, "measured on an MHO900"),
    ("Rear USB device port, USBTMC", 14.4e6, 14.4e6, "measured"),
    ("Rear USB port, streaming bulk interface", 26.1 * MIB, 40e6, "estimate"),
    ("Ethernet, 100 Mbit", 11.7e6, 11.7e6, "measured"),
    ("Wi-Fi 6 stick on the front port", 80 * MIB / 8, 80 * MIB / 8, "measured"),  # OOS ADR 0027: 80 MiB in 8 s
]

# name, rate in B/s
SETS = [
    ("one wideband DDC, 78.1 MSa/s complex, 16+16 bit", 78.125e6 * 4),
    ("two DDCs at 4.88 MSa/s complex, 16+16 bit", 2 * F_CLK / 32 * 4),
    ("four hi-res channels at 1.22 MSa/s, 16 bit", 4 * F_CLK / 128 * 2),
    ("four lock-in outputs at 19.1 kSa/s complex, 32+32 bit", 4 * F_CLK / 8192 * 8),
]


def report():
    print("| Path | Sustained rate | Kind | Real 16-bit samples/s | Complex 16+16 bit | Complex 32+32 bit |")
    print("|---|---|---|---|---|---|")
    for name, lo, hi, kind in PATHS:
        rate = f"{lo / 1e6:,.1f} MB/s" if lo == hi else f"{lo / 1e6:,.1f}–{hi / 1e6:,.1f} MB/s"

        def cell(b):
            return (f"{lo / b / 1e6:,.1f} M" if lo == hi else f"{lo / b / 1e6:,.1f}–{hi / b / 1e6:,.1f} M")

        print(f"| {name} | {rate} | {kind} | {cell(2)} | {cell(4)} | {cell(8)} |")
    print("\nExample output sets:")
    for name, r in SETS:
        fits = [p[0] for p in PATHS if p[1] >= r]
        print(f"  {name}: {r / 1e6:.2f} MB/s; carried by: {', '.join(fits)}")
    print("\nRecord lengths T = M / rate:")
    for mem, size in (("FPGA-side DDR3, 512 MiB", 512 * MIB), ("host RAM ring buffer, 1 GiB", 1024 * MIB),
                      ("host RAM ring buffer, 2 GiB", 2048 * MIB), ("all 95 block RAMs, 427.5 kB", 95 * 36 * 1000 / 8)):
        cells = []
        for name, r in SETS:
            t = size / r
            cells.append(f"{t:.3g} s" if t < 600 else f"{t / 60:.3g} min")
        print(f"  {mem}: " + "; ".join(cells))
    print("\nDAC (S models): 156.25 MSa/s x 14 bit; analog flat to 25 MHz, usable to 60 MHz (main note Section 5.5)")
    print("  latency of the output filter: 9 ns to 25 MHz, 14 ns at 60 MHz (main note Section 5.11)")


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
    width, height, panel = 4.6, 3.24, 2.4
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    y = np.arange(len(PATHS))[::-1]
    kind_color = {"measured": COLORS["primary"], "measured (at least)": COLORS["primary"],
                  "measured on an MHO900": COLORS["primary"], "bound": COLORS["annotation"],
                  "typical": COLORS["purple_accent"], "estimate": COLORS["teal_accent"]}
    for yi, (name, lo, hi, kind) in zip(y, PATHS):
        ax.barh(yi, hi / 1e6, height=0.6, color=kind_color[kind], alpha=0.35 if lo != hi else 1.0, linewidth=0)
        if lo != hi:
            ax.barh(yi, lo / 1e6, height=0.6, color=kind_color[kind], linewidth=0)
    ax.set_yticks(y)
    ax.set_yticklabels([p[0] for p in PATHS])
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.set_xlim(0.1, 1e4)
    ax.set_xlabel("Sustained rate (MB/s)")
    line_colors = [COLORS["warm_accent"], COLORS["cool_accent"], COLORS["teal_accent"], COLORS["brown_accent"]]
    for (name, r), c in zip(SETS, line_colors):
        ax.axvline(r / 1e6, color=c, linewidth=1.5, linestyle=(0, (5, 2)), label=name)
    from matplotlib.patches import Patch
    handles = [Patch(color=COLORS["primary"], label="measured"),
               Patch(color=COLORS["purple_accent"], label="typical value, not measured here"),
               Patch(color=COLORS["annotation"], label="bound"),
               Patch(color=COLORS["teal_accent"], label="estimate (Section 4, the request model)"),
               Patch(color=COLORS["primary"], alpha=0.35, label="upper end of a range")]
    h, labels = ax.get_legend_handles_labels()
    leg = notes_ax.legend(handles + h, [x.get_label() for x in handles] + labels, loc="upper left",
                          bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0, borderpad=0.0)
    notes = ["Dashed lines: data rates of example", "output sets (Section 4)"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_output_paths"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


if __name__ == "__main__":
    report()
    draw()
