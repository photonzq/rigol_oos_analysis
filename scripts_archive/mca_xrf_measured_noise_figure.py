"""Figure of the MCA plan's Section 12, "What the measured density does behind the prefilter": the scope's share of an
XRF line (eV FWHM, in the step domain, behind the passive prefilter and design B's pole-zero correction) against the
trapezoid's rise time (flat top a quarter of the rise), with the plan's model (dashed: the white floor of Eq. 1 after
the range gain plus the input stage with its 1/f corner) and with the densities measured on the user's unit on the
condition that the 1 V/div density is made after the range gain (solid; main note Section 5.13, Figure 120).
(a) FAST SDD, 3.6 mV/keV, behind the 3.3 us network on 50 and 20 mV/div;
(b) Si-PIN, 1 mV/keV, behind the 20 us and the 3.7 us networks on 10 mV/div.
Grey dotted lines: the shares that widen the detector's line (126 eV, 139 eV) by 1 % and by 10 % in quadrature.
Numbers from mca_xrf_measured_noise.py, which this script imports. Checks print value, reference, error and tolerance.
Plot style from the user's plotting guide.

Usage: python mca_xrf_measured_noise_figure.py
"""
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import LogFormatterMathtext  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mca_passive_prefilter as pp  # noqa: E402
import mca_xrf_measured_noise as mn  # noqa: E402

NOTES = Path(__file__).resolve().parent.parent
OUT = NOTES / "figures" / "mca_xrf_measured_noise"
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D", "cool_accent": "#477A57",
          "purple_accent": "#6B5B95", "teal_accent": "#3F7F82", "brown_accent": "#7D5C46",
          "grey_accent": "#6F6F6F", "highlight": "#EED671", "annotation": "#767676", "text": "#272727",
          "axes": "#000000", "background": "#FFFFFF"}
DASHED = (0, (5, 2))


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


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    print(f"{'ok  ' if ok else 'FAIL'} {name}: value {value:.5g}, reference {reference:.5g}, error {err:+.3g}, "
          f"tolerance {tol:g}")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    dens = mn.densities(mn.RUNS, "b")
    default = pp.network(1.0e3, 9.09e3, 330e-12)
    sipin_short = pp.network(2.2e3, 9.09e3, 330e-12)
    sipin_long = pp.network(2.2e3, 9.09e3, 1.8e-9)
    ok = True
    ok &= check("FAST SDD 3.3 us network, 1 us, 50 mV/div, measured share (eV; mca_xrf_measured_noise.py: 58.8)",
                mn.share_ev(default, 1e-6, 0.05, 3.6, dens=dens)[0], 58.8, 0.1)
    ok &= check("same, model share (eV; 15.3)", mn.share_ev(default, 1e-6, 0.05, 3.6)[0], 15.3, 0.1)
    ok &= check("Si-PIN 20 us network, 25.6 us, 10 mV/div, measured share (eV; 114.0)",
                mn.share_ev(sipin_long, 25.6e-6, 0.01, 1.0, dens=dens)[0], 114.0, 0.2)

    taus = np.logspace(math.log10(0.2e-6), math.log10(50e-6), 31)
    panels = [
        ("(a)  FAST SDD, 3.3 µs network", 126.0, [
            ("50 mV/div", default, 0.05, 3.6, COLORS["primary"]),
            ("20 mV/div", default, 0.02, 3.6, COLORS["cool_accent"])]),
        ("(b)  Si-PIN, 10 mV/div", 139.0, [
            ("20 µs network", sipin_long, 0.01, 1.0, COLORS["purple_accent"]),
            ("3.7 µs network", sipin_short, 0.01, 1.0, COLORS["warm_accent"])]),
    ]
    configure_plot_style()
    fig = plt.figure(figsize=(7.0, 3.5), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[2.6, 0.55])
    axes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    notes = fig.add_subplot(gs[1, :])
    notes.axis("off")
    handles = []
    for ax, (title, line, curves) in zip(axes, panels):
        for frac in (0.01, 0.10):
            share = line * math.sqrt((1 + frac) ** 2 - 1)
            ax.axhline(share, color=COLORS["grey_accent"], linewidth=1.0, linestyle=":", zorder=0)
        for label, n, v_div, s, colour in curves:
            model = [mn.share_ev(n, t, v_div, s)[0] for t in taus]
            meas = [mn.share_ev(n, t, v_div, s, dens=dens)[0] for t in taus]
            ax.plot(taus * 1e6, model, color=colour, linewidth=1.5, linestyle=DASHED)
            ax.plot(taus * 1e6, meas, color=colour, linewidth=1.5)
            handles.append(Line2D([], [], color=colour, linewidth=1.5, label=f"{title[5:].split(',')[0]}, {label}"))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(0.2, 50)
        ax.set_ylim(1, 3000)
        ax.yaxis.set_major_formatter(LogFormatterMathtext())
        ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, 20, 50])
        ax.set_xticklabels(["0.2", "0.5", "1", "2", "5", "10", "20", "50"])
        ax.set_xlabel(r"Rise time of the trapezoid, $\tau_r$ (µs)")
        ax.set_ylabel("Scope's share of the line (eV FWHM)")
        ax.set_title(title, loc="left")
    handles.append(Line2D([], [], color=COLORS["neutral"], linewidth=1.5, linestyle=DASHED,
                          label="Plan's model: white floor after the range gain, input stage with its corner"))
    handles.append(Line2D([], [], color=COLORS["neutral"], linewidth=1.5,
                          label="Measured densities, if the 1 V/div density is made after the range gain"))
    handles.append(Line2D([], [], color=COLORS["grey_accent"], linewidth=1.0, linestyle=":",
                          label="Shares that widen the detector's line (126 eV, 139 eV) by 1 % and by 10 %"))
    notes.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0, borderpad=0.0,
                 ncol=2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT.with_suffix(".png"), dpi=600)
    fig.savefig(OUT.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", OUT.with_suffix(".png").name, "and", OUT.with_suffix(".pdf").name)
    if not ok:
        raise SystemExit("a check failed")


if __name__ == "__main__":
    main()
