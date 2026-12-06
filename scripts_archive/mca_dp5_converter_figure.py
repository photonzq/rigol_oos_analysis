"""Figure of the MCA plan's Section 12, "The DP5's converter against the scope's": the noise density per full scale of
the DHO in its three channel modes, the Red Pitaya as measured and its converter alone, and the converters of
Amptek's DP4 and DP5, by the plan's Eq. (9), with the line that each gives relative to the DHO's one-channel mode at
equal use of the range (top axis, 10**(dL/20)). The DHO and the Red Pitaya are measured (plan Section 3); the
converters are the data sheets' typical SNR referred to full scale, with a bar to the guaranteed minimum over
temperature (AD9236 Rev. C, Table 2, p. 4; AD9235 Rev. D, Table 4, p. 5; LTC2145-14 Rev. A, p. 5, whose minimum is
given at 70 MHz). Numbers from mca_dp5_converter_noise.py, which this script imports.
Checks print value, reference, error and tolerance. Plot style from the user's plotting guide.

Usage: python mca_dp5_converter_figure.py
"""
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mca_dp5_converter_noise as cn  # noqa: E402

NOTES = Path(__file__).resolve().parent.parent
OUT = NOTES / "figures" / "mca_dp5_converter"
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D", "cool_accent": "#477A57",
          "purple_accent": "#6B5B95", "teal_accent": "#3F7F82", "brown_accent": "#7D5C46",
          "grey_accent": "#6F6F6F", "highlight": "#EED671", "annotation": "#767676", "text": "#272727",
          "axes": "#000000", "background": "#FFFFFF"}


def configure_plot_style():
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"], "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"], "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE, "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE, "axes.linewidth": 0.8,
        "axes.spines.top": True, "axes.spines.right": True, "xtick.top": False, "ytick.right": True,
        "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False, "axes.grid": False,
        "text.usetex": False, "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True, "pdf.fonttype": 42,
        "ps.fonttype": 42, "savefig.facecolor": "white", "savefig.bbox": "tight"})


def rows():
    """(label, density typ, density at the minimum SNR or None, colour), top to bottom."""
    d = cn.density
    out = [
        ("DHO, four channels, 312.5 MSa/s", d(cn.L_DHO, 312.5e6), None, COLORS["primary"]),
        ("DHO, two channels, 625 MSa/s", d(cn.L_DHO, 625e6), None, COLORS["primary"]),
        ("DHO, one channel, 1.25 GSa/s", d(cn.L_DHO, 1250e6), None, COLORS["primary"]),
        ("Red Pitaya, measured, 125 MSa/s", d(cn.L_RP, cn.F_RP), None, COLORS["teal_accent"]),
        ("DP4: AD9235-20 at 20 MSa/s", d(-(70.8 + 0.5), 20e6), d(-(70.0 + 0.5), 20e6), COLORS["brown_accent"]),
        ("DP5: AD9236-80 at 20 MSa/s", d(-(70.9 + 0.5), 20e6), d(-(68.6 + 0.5), 20e6), COLORS["warm_accent"]),
        ("DP5: AD9236-80 at 80 MSa/s", d(-(70.9 + 0.5), 80e6), d(-(68.6 + 0.5), 80e6), COLORS["warm_accent"]),
        ("Red Pitaya's LTC2145-14 at 125 MSa/s", d(-cn.LTC_SNR_FS, cn.F_RP), d(-cn.LTC_SNR_FS_MIN, cn.F_RP),
         COLORS["teal_accent"]),
    ]
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    data = rows()
    ok = True
    for label, ref in (("DHO, one channel, 1.25 GSa/s", -138.0), ("Red Pitaya, measured, 125 MSa/s", -141.9),
                       ("DP5: AD9236-80 at 80 MSa/s", -147.4), ("DP5: AD9236-80 at 20 MSa/s", -141.4),
                       ("DP4: AD9235-20 at 20 MSa/s", -141.3), ("Red Pitaya's LTC2145-14 at 125 MSa/s", -151.1)):
        value = next(r[1] for r in data if r[0] == label)
        err = value - ref
        ok &= abs(err) <= 0.05
        print(f"{'ok  ' if abs(err) <= 0.05 else 'FAIL'} {label}: value {value:.2f}, reference {ref}, "
              f"error {err:+.2f}, tolerance 0.05 dBFS/Hz")
    configure_plot_style()
    fig = plt.figure(figsize=(6.2, 3.1), constrained_layout=True)
    gs = fig.add_gridspec(2, 1, height_ratios=[2.45, 0.32])
    ax = fig.add_subplot(gs[0])
    notes = fig.add_subplot(gs[1])
    notes.axis("off")
    n = len(data)
    for i, (label, typ, worst, colour) in enumerate(data):
        y = n - 1 - i
        if worst is not None:
            ax.plot([typ, worst], [y, y], color=colour, linewidth=1.5, solid_capstyle="butt")
            ax.plot([worst], [y], marker="|", markersize=7, color=colour, markeredgewidth=1.5)
        ax.plot([typ], [y], "o", markersize=5.5, color=colour)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in data][::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(-152.5, -130.5)
    ax.set_xlabel("Noise density per full scale, $L_d$ (dBFS/Hz)")
    ld_ref = cn.density(cn.L_DHO, 1250e6)
    def to_dl(r):
        with np.errstate(divide="ignore"):        # matplotlib probes the inverse at 0 while laying out the axis
            return 20 * np.log10(r) + ld_ref

    top = ax.secondary_xaxis("top", functions=(lambda x: 10 ** ((x - ld_ref) / 20), to_dl))
    top.set_xticks([0.2, 0.3, 0.4, 0.5, 0.7, 1.0, 1.5])
    top.set_xticklabels(["0.2", "0.3", "0.4", "0.5", "0.7", "1", "1.5"])
    top.set_xlabel("Line at equal use of the range, relative to the DHO's one-channel mode")
    top.tick_params(direction="in")
    handles = [Line2D([], [], linestyle="none", marker="o", markersize=5.5, color=COLORS["neutral"],
                      label="Measured (DHO, Red Pitaya) or the data sheet's typical value"),
               Line2D([], [], color=COLORS["neutral"], linewidth=1.5, marker="|", markersize=7,
                      markeredgewidth=1.5, label="Bar to the data sheet's minimum SNR over temperature")]
    notes.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0, borderpad=0.0,
                 ncol=1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT.with_suffix(".png"), dpi=600)
    fig.savefig(OUT.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", OUT.with_suffix(".png").name, "and", OUT.with_suffix(".pdf").name)
    if not ok:
        raise SystemExit("a check failed")


if __name__ == "__main__":
    main()
