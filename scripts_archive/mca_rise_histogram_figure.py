"""Figure of the MCA plan's Section 12 ("Rise-time histograms"): what the ratio of design B's height h_s to the fast
filter's peak h_f says about the rise, for fast filters without a flat top (tau_f' = 0).
(a) The ratio h_s/h_f against the time T over which the charge arrives at a steady rate (Eq. 33 with tau_f' = 0), for
    fast filters of 35 ns (the FAST SDD's rise) and 100 ns (Amptek's fast channel), with the text's four examples.
(b) The rms spread of the rise read back from the ratio (Eq. 34) for a pulse whose sharp step would peak 30 times above
    the fast filter's noise (h_s = 30 sigma_f), for the same two filters and for the best filter at each rise,
    tau_r' = T/2, at the same noise; with the text's four examples.
Checks print value, reference, error and tolerance: the text's examples, the inversion's round trip, the two regions'
continuity at T = 2 tau_r', and the least spread at tau_r' = T/2. Plot style from the user's plotting guide.

Usage: python mca_rise_histogram_figure.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import LogFormatterMathtext  # noqa: E402

NOTES = Path(__file__).resolve().parent.parent
OUT = NOTES / "figures" / "mca_rise_ratio"
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D", "cool_accent": "#477A57",
          "purple_accent": "#6B5B95", "teal_accent": "#3F7F82", "brown_accent": "#7D5C46",
          "grey_accent": "#6F6F6F", "highlight": "#EED671", "annotation": "#767676", "text": "#272727",
          "axes": "#000000", "background": "#FFFFFF"}
DASHED = (0, (5, 2))
SNR = 30.0                      # h_s / sigma_f, the condition of panel (b)
FILTERS = [(35.0, "Fast filter of 35 ns, the FAST SDD's rise", COLORS["primary"]),
           (100.0, "Fast filter of 100 ns, Amptek's fast channel", COLORS["warm_accent"])]
# the text's examples: (rise of the fast filter, T in ns, ratio quoted, spread quoted in ns)
EXAMPLES = [(35.0, 30.0, 1.27, 4.7), (35.0, 300.0, 8.6, 86.0), (100.0, 100.0, 1.33, 13.0), (100.0, 300.0, 3.0, 30.0)]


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


def ratio(t, tr):
    """Eq. 33 with tau_f' = 0: h_s/h_f for a charge arriving at a steady rate over t, fast filter of rise tr."""
    t = np.asarray(t, dtype=float)
    with np.errstate(divide="ignore"):          # np.where evaluates the unused branch too, which reaches 1/0
        return np.where(t <= 2.0 * tr, 1.0 / (1.0 - t / (4.0 * tr)), t / tr)


def rise(r, tr):
    """Eq. 34: the rise read back from the ratio r = h_s/h_f."""
    r = np.asarray(r, dtype=float)
    return np.where(r <= 2.0, 4.0 * tr * (1.0 - 1.0 / r), tr * r)


def spread(t, tr, snr):
    """Eq. 34: the rise's rms spread from the fast peak's noise sigma_f, for h_s = snr sigma_f."""
    t = np.asarray(t, dtype=float)
    return np.where(t <= 2.0 * tr, 4.0 * tr / snr, t ** 2 / (tr * snr))


def check(name, value, ref, tol):
    err = value - ref
    ok = abs(err) <= tol
    print(f"{'ok  ' if ok else 'FAIL'} {name}: value {value:.6g}, reference {ref:.6g}, error {err:+.3g}, "
          f"tolerance {tol:g}")
    return ok


def run_checks():
    ok = True
    for tr, t, r_text, s_text in EXAMPLES:
        ok &= check(f"ratio at T = {t:.0f} ns, filter {tr:.0f} ns (text {r_text})", float(ratio(t, tr)), r_text,
                    0.006 if r_text < 2 else 0.05)
        ok &= check(f"spread at T = {t:.0f} ns, filter {tr:.0f} ns (text {s_text} ns)", float(spread(t, tr, SNR)),
                    s_text, 0.5)
    t = np.linspace(0.0, 400.0, 4001)
    for tr, _, _ in FILTERS:
        ok &= check(f"round trip T -> ratio -> T, filter {tr:.0f} ns, largest error in ns",
                    float(np.max(np.abs(rise(ratio(t, tr), tr) - t))), 0.0, 1e-9)
        left, right = 2.0 * tr * (1 - 1e-12), 2.0 * tr * (1 + 1e-12)
        ok &= check(f"ratio continuous at T = 2 tau_r' = {2 * tr:.0f} ns", float(ratio(right, tr) - ratio(left, tr)),
                    0.0, 1e-9)
        ok &= check(f"spread continuous at T = 2 tau_r' = {2 * tr:.0f} ns (ns)",
                    float(spread(right, tr, SNR) - spread(left, tr, SNR)), 0.0, 1e-6)
    grid = np.linspace(5.0, 600.0, 11901)
    for t_rise in (70.0, 300.0):
        s = np.array([float(spread(t_rise, tr, SNR)) for tr in grid])
        k = int(np.argmin(s))
        ok &= check(f"best fast filter's rise for T = {t_rise:.0f} ns (ns), against T/2", grid[k], t_rise / 2, 0.06)
        ok &= check(f"least spread for T = {t_rise:.0f} ns (ns), against 2T/(h_s/sigma_f)", s[k], 2 * t_rise / SNR,
                    0.01)
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ok = run_checks()
    configure_plot_style()
    fig = plt.figure(figsize=(7.0, 3.25), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[2.55, 0.40])
    ax_a, ax_b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    notes = fig.add_subplot(gs[1, :])
    notes.axis("off")
    t = np.linspace(0.0, 400.0, 801)
    t_b = np.linspace(10.0, 400.0, 781)
    for tr, label, colour in FILTERS:
        ax_a.plot(t, ratio(t, tr), color=colour, linewidth=1.5, label=label)
        ax_b.plot(t_b, spread(t_b, tr, SNR), color=colour, linewidth=1.5)
    ax_b.plot(t_b, 2.0 * t_b / SNR, color=COLORS["neutral"], linewidth=1.5, linestyle=DASHED,
              label=r"Best fast filter at each rise, $\tau_r' = T/2$")
    for tr, t_ex, _, _ in EXAMPLES:
        colour = COLORS["primary"] if tr == 35.0 else COLORS["warm_accent"]
        ax_a.plot([t_ex], [float(ratio(t_ex, tr))], "o", markersize=4.5, markerfacecolor="white",
                  markeredgecolor=colour, markeredgewidth=1.2)
        ax_b.plot([t_ex], [float(spread(t_ex, tr, SNR))], "o", markersize=4.5, markerfacecolor="white",
                  markeredgecolor=colour, markeredgewidth=1.2)
    ax_a.set_xlim(0, 400)
    ax_a.set_ylim(1, 12)
    ax_a.set_xlabel(r"Time over which the charge arrives, $T$ (ns)")
    ax_a.set_ylabel(r"Height over fast peak, $h_s/h_f$")
    ax_a.set_title("(a)", loc="left")
    ax_b.set_xlim(0, 400)
    ax_b.set_yscale("log")
    ax_b.set_ylim(1, 300)
    ax_b.yaxis.set_major_formatter(LogFormatterMathtext())
    ax_b.set_xlabel(r"Time over which the charge arrives, $T$ (ns)")
    ax_b.set_ylabel(r"Spread of the rise read back, $\sigma_T$ (ns)")
    ax_b.set_title(r"(b)  for $h_s = 30\,\sigma_f$", loc="left")
    handles = [Line2D([], [], color=c, linewidth=1.5, label=lab) for _, lab, c in FILTERS]
    handles.append(Line2D([], [], color=COLORS["neutral"], linewidth=1.5, linestyle=DASHED,
                          label=r"Best fast filter at each rise, $\tau_r' = T/2$, same noise"))
    handles.append(Line2D([], [], linestyle="none", marker="o", markersize=4.5, markerfacecolor="white",
                          markeredgecolor=COLORS["neutral"], markeredgewidth=1.2, label="Examples in the text"))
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
