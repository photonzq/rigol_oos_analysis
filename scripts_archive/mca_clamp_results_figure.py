"""Figure of the MCA plan's Section 12 ("The clamp and the node's capacitance"): the ngspice results of the clamp table,
from the runs of mca_clamp_spice.py with the vendors' models.
(a) Each clamp's height error at 40 keV in eV (1 eV is 25 ppm), alone and on the tails of 10^6 X-rays of 5.9 keV a
    second, at 25 and 55 C, with b and the gain calibrated on a step of 1 mV at each temperature
    (runs/mca_clamp/heights.tsv); the axis is linear within +-0.1 eV and logarithmic beyond.
(b) The node after a FAST SDD's reset of 2.05 V falling in 50 ns at 25 C, as its distance from the level it settles
    to (its value 140 us after the reset), for no clamp and the four clamps with a diode per polarity
    (runs/mca_clamp/reset_*_50ns_25C/out.txt: time, v(n), v(src), v(a)); lines at 18 mV and 1 mV.
Checks print the lowest node and the time back to 18 mV read from the traces against the plan's table, the single
diodes' times against their pairs', and one eV conversion against the table. Plot style from the user's plotting
guide.

Usage: python mca_clamp_results_figure.py [run folder]   (default: the notes folder's runs/mca_clamp)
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
OUT = NOTES / "figures" / "mca_clamp_results"
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D", "cool_accent": "#477A57",
          "purple_accent": "#6B5B95", "teal_accent": "#3F7F82", "brown_accent": "#7D5C46",
          "grey_accent": "#6F6F6F", "highlight": "#EED671", "annotation": "#767676", "text": "#272727",
          "axes": "#000000", "background": "#FFFFFF"}
DASHED = (0, (5, 2))
E_KEV = 40.0
T_RESET = 60e-6                     # the reset's start in the reset decks (mca_clamp_spice.reset_run)

# rows of panel (a), top to bottom, in the order of the plan's table: (run name, label)
ROWS = [
    ("one BAV99 per polarity", "One BAV99, a diode\nper polarity"),
    ("two BAV99 in series per polarity", "Two BAV99, two diodes\nin series per polarity"),
    ("two MMBT3904, base tied to collector", "Two MMBT3904, base tied to\ncollector, one per polarity"),
    ("one BAV199 per polarity", "One BAV199, a diode per\npolarity (chosen)"),
    ("one BAV99 diode, reset polarity only", "One BAV99 diode, for the\nreset's polarity only"),
    ("one BAV199 diode, reset polarity only", "One BAV199 diode, for the\nreset's polarity only"),
]
TEMPS = {25: (COLORS["teal_accent"], +0.13), 55: (COLORS["purple_accent"], -0.13)}   # colour, offset in the row

# traces of panel (b), with the colours of the clamp-curves figure (mca_clamp_figure.py)
TRACES = [
    ("none", "No clamp", COLORS["neutral"], DASHED),
    ("one BAV199 per polarity", "One BAV199, a diode per\npolarity (chosen)", COLORS["primary"], "-"),
    ("one BAV99 per polarity", "One BAV99, a diode per\npolarity", COLORS["warm_accent"], "-"),
    ("two BAV99 in series per polarity", "Two BAV99, two diodes in\nseries per polarity", COLORS["brown_accent"],
     "-"),
    ("two MMBT3904, base tied to collector", "Two MMBT3904, base tied to\ncollector, one per polarity",
     COLORS["cool_accent"], "-"),
]
# the table's reset column (lowest node in V, back to 18 mV in us) and the two single diodes' pairs
TABLE_RESET = {"none": (-1.70, 16.0), "one BAV199 per polarity": (-0.72, 14.8), "one BAV99 per polarity": (-0.61, 12.5),
               "two BAV99 in series per polarity": (-1.15, 14.6),
               "two MMBT3904, base tied to collector": (-0.69, 13.8)}
SINGLES = {"one BAV199 diode, reset polarity only": "one BAV199 per polarity",
           "one BAV99 diode, reset polarity only": "one BAV99 per polarity"}
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:78s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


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


def slug(name):          # as in mca_clamp_spice.py
    return "".join(c if c.isalnum() else "_" for c in name)[:40]


def heights(run):
    rows = (run / "heights.tsv").read_text(encoding="utf-8").strip().split("\n")
    head = rows[0].split("\t")
    out = {}
    for r in rows[1:]:
        f = dict(zip(head, r.split("\t")))
        out[(f["clamp"], int(f["temp_C"]))] = (float(f["ppm_40keV_alone"]), float(f["ppm_40keV_tails"]))
    return out


def reset_trace(run, name):
    d = np.loadtxt(run / f"reset_{slug(name)}_50ns_25C" / "out.txt", skiprows=1)
    t, v = d[:, 0] - T_RESET, d[:, 1]
    k = t >= 0
    t, v = t[k], v[k]
    v_end = np.interp(140e-6, t, v)
    out = np.nonzero(np.abs(v - v_end) > 0.018)[0]
    t18 = t[out[-1] + 1]          # as in mca_clamp_spice.reset_run
    return t, v, v_end, t18


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else NOTES / "runs" / "mca_clamp"
    configure_plot_style()
    fig = plt.figure(figsize=(3.8 + 1.7 + 2.2, 2.9 + 2.5), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[3.8 + 1.7, 2.2], height_ratios=[2.9, 2.5])
    ax_a, notes_a = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    ax_b, notes_b = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    for n in (notes_a, notes_b):
        n.axis("off")

    # (a) height errors at 40 keV
    h = heights(run)
    n_rows = len(ROWS)
    for i, (name, _) in enumerate(ROWS):
        y0 = n_rows - 1 - i
        for temp, (color, dy) in TEMPS.items():
            alone, tails = (x * 1e-6 * E_KEV * 1e3 for x in h[(name, temp)])
            ax_a.plot([alone, tails], [y0 + dy] * 2, color=color, linewidth=0.8, zorder=2)
            ax_a.plot(alone, y0 + dy, "o", markersize=4.5, markerfacecolor="white", markeredgecolor=color,
                      markeredgewidth=1.2, zorder=3)
            ax_a.plot(tails, y0 + dy, "s", markersize=4.5, color=color, zorder=3)
    ax_a.axvline(0.0, color=COLORS["annotation"], linewidth=0.8, zorder=1)
    ax_a.set_xscale("symlog", linthresh=0.1, linscale=0.5)
    ax_a.set_xlim(-1000, 100)
    ticks = [-1000, -100, -10, -1, -0.1, 0, 0.1, 1, 10, 100]
    ax_a.set_xticks(ticks)
    ax_a.set_xticklabels([f"{t:g}".replace("-", "−") for t in ticks])
    ax_a.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax_a.set_yticks(range(n_rows))
    ax_a.set_yticklabels([lab for _, lab in ROWS][::-1])
    ax_a.set_ylim(-0.6, n_rows - 0.4)
    ax_a.tick_params(axis="y", which="both", right=False, left=False)
    ax_a.set_xlabel("Height error at 40 keV (eV)")
    ax_a.set_title("(a)", loc="left")
    handles = [Line2D([], [], color=TEMPS[25][0], marker="s", linestyle="none", markersize=4.5, label="25 °C"),
               Line2D([], [], color=TEMPS[55][0], marker="s", linestyle="none", markersize=4.5, label="55 °C"),
               Line2D([], [], color=COLORS["neutral"], marker="o", markerfacecolor="white", linestyle="none",
                      markersize=4.5, markeredgewidth=1.2, label="Pulse alone"),
               Line2D([], [], color=COLORS["neutral"], marker="s", linestyle="none", markersize=4.5,
                      label="On the tails of $10^{6}$\nX-rays of 5.9 keV a second")]
    leg = notes_a.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                         borderpad=0.0, labelspacing=0.9)
    notes_a.annotate("1 eV at 40 keV is 25 ppm\nLinear within ±0.1 eV,\nlogarithmic beyond", xy=(0.0, 0.0),
                     xycoords=leg, xytext=(0, -12), textcoords="offset points", ha="left", va="top",
                     linespacing=1.5)

    # (b) reset recovery
    t18s = {}
    for name, label, color, style in TRACES:
        t, v, v_end, t18 = reset_trace(run, name)
        t18s[name] = t18
        ax_b.plot(t * 1e6, np.abs(v - v_end), color=color, linestyle=style, linewidth=1.5, label=label)
        check(f"{label.replace(chr(10), ' ')}: lowest node (V), the table's", v.min(), TABLE_RESET[name][0], 0.006)
        check(f"{label.replace(chr(10), ' ')}: back to 18 mV (us), the table's", t18 * 1e6, TABLE_RESET[name][1], 0.06)
    for single, pair in SINGLES.items():
        t18 = reset_trace(run, single)[3]
        check(f"{single}: back to 18 mV (us), against its pair's", t18 * 1e6, t18s[pair] * 1e6, 0.1)
    for level in (0.018, 0.001):
        ax_b.axhline(level, color=COLORS["annotation"], linewidth=0.8, zorder=1)
    ax_b.set_yscale("log")
    ax_b.set_ylim(1e-4, 3.0)
    ax_b.yaxis.set_major_formatter(LogFormatterMathtext())
    ax_b.set_xlim(0, 30)
    ax_b.set_xlabel("Time after the reset (µs)")
    ax_b.set_ylabel("Node's distance from\nits final level (V)")
    ax_b.set_title("(b)", loc="left")
    leg = notes_b.legend(*ax_b.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                         borderaxespad=0.0, borderpad=0.0, labelspacing=0.9)
    notes_b.annotate("25 °C; reset of 2.05 V in 50 ns\nGrey lines: 18 mV and 1 mV", xy=(0.0, 0.0), xycoords=leg,
                     xytext=(0, -12), textcoords="offset points", ha="left", va="top", linespacing=1.5)

    ev = h[("one BAV99 per polarity", 55)][1] * 1e-6 * E_KEV * 1e3
    check("one BAV99 per polarity, on the tails at 55 C (eV), the table's -388 eV", ev, -388.0, 0.5)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT.with_suffix(".png"), dpi=600)
    fig.savefig(OUT.with_suffix(".pdf"))
    plt.close(fig)
    print(f"saved {OUT.with_suffix('.png')} and .pdf; {sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
