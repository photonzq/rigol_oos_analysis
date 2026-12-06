"""Where the rear USB port's 14.4 MB/s over USBTMC goes, and what other ways of using the same USB 2.0 link give.

Numbers and Figure 15 of DDC_and_hires_implementation_plan.md, Section 4 (Eqs. 11 and 12): USBTMC's overhead and the
streaming of SDR dongles (sources in ../sources/usb_streaming/, listed in ../sources/README.md).

Model of one USBTMC read transfer of S bytes: t = S / G_w + t_0 + n_gap * t_w, where G_w is the rate on the wire while
data flow, t_0 the fixed cost of one request-and-reply round trip (host request, scheduling, the device's threads),
and t_w the idle time between two of OOS's 16 KiB Bulk-IN writes, n_gap = ceil(S / 16 KiB) - 1 of them.
t_0 is fitted to the measurement: a RAW record of 3.75 MB at 14.4 MB/s, read by pyvisa-py (macOS) in pyvisa's default
chunks of 20 KiB, each a REQUEST_DEV_DEP_MSG_IN of that size. G_w and t_w are not known; two values of each are tried.
"""

from math import ceil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import LogFormatterMathtext

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
S_MEAS = 20 * 1024
G_MEAS = 14.4e6
PIECE = 16 * 1024
MIB = 2 ** 20


def gaps(s):
    return max(ceil(s / PIECE) - 1, 0)


def main():
    t_meas = S_MEAS / G_MEAS
    print(f"Measured: {S_MEAS} B per transfer at {G_MEAS / 1e6} MB/s -> {t_meas * 1e3:.3f} ms per transfer, "
          f"{3.75e6 / S_MEAS:.0f} transfers for 3.75 MB")
    sizes = [20 * 1024, 64 * 1024, 256 * 1024, 1 * MIB, int(3.75e6)]
    for g_w in (40e6, 30e6):
        for t_w in (0.0, 50e-6):
            t0 = t_meas - S_MEAS / g_w - gaps(S_MEAS) * t_w
            row = []
            for s in sizes:
                t = s / g_w + t0 + gaps(s) * t_w
                row.append(f"{s / 1024:7.0f} KiB: {s / t / 1e6:5.1f}")
            print(f"G_w = {g_w / 1e6:.0f} MB/s, t_w = {t_w * 1e6:3.0f} us -> t_0 = {t0 * 1e3:.3f} ms; MB/s at "
                  + "; ".join(row))
    # with larger device writes (one piece per transfer up to 1 MiB): no gaps inside a transfer
    for g_w in (40e6, 30e6):
        t0 = t_meas - S_MEAS / g_w - gaps(S_MEAS) * 50e-6
        t = MIB / g_w + t0
        print(f"1 MiB per request, one write per transfer, G_w = {g_w / 1e6:.0f} MB/s: {MIB / t / 1e6:.1f} MB/s")

    print("\nReference points on USB 2.0 High Speed (sources/usb_streaming/):")
    refs = [
        ("USB 2.0 bulk ceiling, 13 x 512 B per 125 us (main note Eq. 17)", 13 * 512 * 8000),
        ("HackRF One: 20 Msps quadrature x 8 bit I and Q", 20e6 * 2),
        ("ADALM-PLUTO, IIOD USB backend (FunctionFS on Zynq + Linux), measured", 26.1 * MIB),
        ("ADALM-PLUTO, IIOD over RNDIS network gadget, measured", 20.4 * MIB),
        ("RTL-SDR at its 3.2 MS/s ceiling x 8 bit I and Q", 3.2e6 * 2),
        ("DHO rear port, USBTMC, pyvisa-py, measured", 14.4e6),
        ("DHO Ethernet, 100 Mbit, measured", 11.7e6),
    ]
    for name, r in refs:
        print(f"  {name}: {r / 1e6:.1f} MB/s")

    print("\nDDC output a stream carries, complex samples/s and complex band 0.8 f_out:")
    for g in (14.4e6, 27.4e6, 40e6):
        cells = []
        for label, b in (("16+16 bit", 4), ("12+12 bit packed", 3), ("8+8 bit", 2)):
            f = g / b
            cells.append(f"{label}: {f / 1e6:.1f} MSa/s ({0.8 * f / 1e6:.1f} MHz)")
        print(f"  at {g / 1e6:.1f} MB/s: " + "; ".join(cells))


def rate(s, g_w, t_w):
    t0 = S_MEAS / G_MEAS - S_MEAS / g_w - gaps(S_MEAS) * t_w
    n = np.maximum(np.ceil(s / PIECE) - 1, 0)
    return s / (s / g_w + t0 + n * t_w)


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
    """Figure 15 of DDC_and_hires_implementation_plan.md: rate against the size of one USBTMC request (Eqs. 11-12)."""
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.5
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    s = np.geomspace(4 * 1024, 4 * MIB, 400)
    for g_w, c in ((40e6, COLORS["primary"]), (30e6, COLORS["warm_accent"])):
        ax.plot(s / 1024, rate(s, g_w, 0.0) / 1e6, color=c, linewidth=1.5,
                label=f"$\\Gamma_w$ = {g_w / 1e6:.0f} MB/s, $t_w$ = 0")
        ax.plot(s / 1024, rate(s, g_w, 50e-6) / 1e6, color=c, linewidth=1.5, linestyle=(0, (5, 2)),
                label=f"$\\Gamma_w$ = {g_w / 1e6:.0f} MB/s, $t_w$ = 50 µs")
    ax.plot([S_MEAS / 1024], [G_MEAS / 1e6], marker="o", markersize=5, color=COLORS["text"], linestyle="none",
            label="measured, pyvisa's 20 KiB requests")
    refs = [(13 * 512 * 8000 / 1e6, "USB 2.0 ceiling"), (40.0, "HackRF One"), (26.1 * MIB / 1e6, "Pluto, own bulk protocol"),
            (20.4 * MIB / 1e6, "Pluto, RNDIS"), (11.7, "DHO Ethernet")]
    for y, name in refs:
        ax.axhline(y, color=COLORS["annotation"], linewidth=0.8, linestyle=":")
        if y < 25:  # below the curves' right end: label at the right, clear of the curves' rise on the left
            ax.text(3900, y + 0.6, name, color=COLORS["annotation"], ha="right", va="bottom")
        else:
            ax.text(4.4, y + 0.6, name, color=COLORS["annotation"], ha="left", va="bottom")
    ax.axvline(1024, color=COLORS["neutral"], linewidth=0.8, linestyle=(0, (5, 2)))
    ax.text(1024 * 0.93, 2.0, "OOS's cap,\n1 MiB", color=COLORS["neutral"], ha="right", va="bottom")
    ax.set_xscale("log", base=2)
    ax.set_xlim(4, 4096)
    ax.set_xticks([4, 16, 64, 256, 1024, 4096])
    ax.set_xticklabels(["4 KiB", "16 KiB", "64 KiB", "256 KiB", "1 MiB", "4 MiB"])
    ax.set_ylim(0, 58)
    ax.set_xlabel("Size of one USBTMC request, $S$")
    ax.set_ylabel("Rate delivered, $\\Gamma(S)$ (MB/s)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["Eqs. (11) and (12); $t_0$ fitted", "to the measured point for each", "pair of $\\Gamma_w$ and $t_w$",
             "Dotted: reference rates on", "USB 2.0 High Speed"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_usb_requests"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
    draw()
