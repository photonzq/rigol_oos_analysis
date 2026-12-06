"""Figures for the DHO914S noise before and after the stock self-calibration (main note Section 5.13), drawn from
the whole-record results that noise914_cal_stats.py saves (noise914_cal_cache.npz) and from the statistics of
noise914_cal_stats.py and noise914_cal_warmup.py. It reads no record.

noise914_calibration: (a), (b) the density per full scale on a linear frequency axis, 0 to 140 MHz, on 50 mV/div
    and 1 V/div, for the adapter records (before) and the records after the self-calibration (Welch, Hann, 2^16-sample
    segments, lines removed, smoothed by a running median over 1 MHz; noise914_ripple_figure.density). (c), (d) The
    correlation r_j(L) of core j's noise with the noise L samples earlier, for L = 104 to 124 (13 to 15.5 conversions
    of one core), on 50 mV/div before (adapter record) and after the self-calibration, with the cores in the slot
    order of the range's first record (frame = (core - shift) mod 8, shift from noise914_cal_compare.py); the sample
    L earlier belongs to the core in slot j - L mod 8, so the columns L = 104, 112 and 120 are each core's own
    conversions 13, 14 and 15 earlier.
noise914_calibration_stats: against the clock reading minus 08:50, the time since the last power-up if the clock
    starts at 08:50 (the scope keeps no time across a power-off), for every record: (a) the noisiest core's r(112);
    (b) the ripple's rms from 3 to 600 MHz; (c) the band power from 3 to 600 MHz without lines; (d) the noisiest
    core's rms noise relative to the median core's; each with the 95 % interval of the batch means (mostly smaller than
    the markers) and, at the records after the self-calibration, the prediction of the warm-up model most favourable
    to them with its 95 % prediction interval (noise914_cal_warmup.py).

Usage: python noise914_cal_figure.py <figure_dir> <out_dir>
Reads <out_dir>/noise914_cal_cache.npz, noise914_cal_compare.json, noise914_cal_stats.json and
noise914_cal_warmup.json; writes <figure_dir>/noise914_calibration.png/.pdf and noise914_calibration_stats.png/.pdf.
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

D0 = 530.0  # 08:50 in minutes after midnight
PAIRS = {"50 mV/div": ("RigolDS50mV0", "RigolDS50mVaftcal0"), "1 V/div": ("RigolDS1V0", "RigolDS1Vaftcal0")}
LAGS = np.arange(104, 125)


def main():
    fig_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    import matplotlib.pyplot as plt  # noqa: E402
    from matplotlib.colors import TwoSlopeNorm  # noqa: E402
    from matplotlib.lines import Line2D  # noqa: E402
    from plot_style import COLORS, LINEWIDTH, configure_plot_style, muted_classic_cmap  # noqa: E402

    cache = np.load(out_dir / "noise914_cal_cache.npz")
    comp = json.loads((out_dir / "noise914_cal_compare.json").read_text())
    st = json.loads((out_dir / "noise914_cal_stats.json").read_text())
    wu = json.loads((out_dir / "noise914_cal_warmup.json").read_text())
    configure_plot_style()
    c_pre, c_post = COLORS["primary"], COLORS["warm_accent"]

    # ---- structure
    fig, axes = plt.subplots(2, 2, figsize=(6.5, 5.3), constrained_layout=True)
    for ax, (group, (a, b)), lab in zip(axes[0], PAIRS.items(), ("(a)", "(b)")):
        for n, c, txt in ((a, c_pre, "before"), (b, c_post, "after self-calibration")):
            f, Ld = cache[f"{n}_f"], cache[f"{n}_Ld"]
            sel = f <= 140e6
            ax.plot(f[sel] / 1e6, Ld[sel], color=c, linewidth=LINEWIDTH["primary"], label=txt)
        ax.set_xlim(0, 140)
        ax.set_ylim(-146, -135)
        ax.set_xlabel(r"Frequency, $f$ (MHz)")
        ax.set_ylabel(r"$L_d$ (dBFS/Hz)")
        ax.legend(loc="lower right")
        ax.set_title(f"{lab} {group}", loc="left")
    norm = TwoSlopeNorm(vmin=-0.5, vcenter=0.0, vmax=0.5)
    cmap = muted_classic_cmap()
    for ax, n, lab in zip(axes[1], PAIRS["50 mV/div"], ("(c) before", "(d) after")):
        r = cache[f"{n}_r"]
        s = comp[n]["shift_to_first"]
        M = np.array([r[(fr + s) % 8, LAGS] for fr in range(8)])
        im = ax.imshow(M, origin="lower", aspect="auto", cmap=cmap, norm=norm,
                       extent=(LAGS[0] - 0.5, LAGS[-1] + 0.5, -0.5, 7.5))
        noisy = (comp[n]["noisy_core"] - s) % 8
        ax.annotate("noisiest", xy=(LAGS[-1] + 0.5, noisy), xytext=(4, 0), textcoords="offset points",
                    ha="left", va="center", annotation_clip=False)
        ax.set_xticks([104, 108, 112, 116, 120, 124])
        ax.set_yticks(range(8))
        ax.set_xlabel(r"Lag, $L$ (samples)")
        ax.set_ylabel("Core, slot $j$")
        ax.set_title(f"{lab}, 50 mV/div", loc="left")
    cb = fig.colorbar(im, ax=axes[1, :], location="right", shrink=0.95, pad=0.08)
    cb.set_label(r"Correlation, $r_j(L)$")
    fig_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_calibration.{ext}", dpi=600)
    plt.close(fig)

    # ---- statistics against the time since power-up
    markers = {"50 mV/div": "o", "100 mV/div": "s", "1 V/div": "^"}
    panels = [("r14", r"Noisiest core, $r(112)$", (-0.9, 0.1)),
              ("ripple_rms_db", "Ripple, rms (dB)", None),
              ("band_dbfs", "Band 3–600 MHz (dBFS)", None),
              ("sd_rel", "Noisiest core / median core", None)]
    fig, axes = plt.subplots(2, 2, figsize=(6.5, 5.0), constrained_layout=True, sharex=True)
    for ax, (m, ylabel, ylim), lab in zip(axes.ravel(), panels, ("(a)", "(b)", "(c)", "(d)")):
        for name, rec in st["records"].items():
            s = rec["summary"][m]
            t = rec["minutes"] - D0
            c = c_post if rec["post"] else c_pre
            ax.errorbar(t, s["mean"], yerr=[[s["mean"] - s["lo"]], [s["hi"] - s["mean"]]], fmt=markers[rec["group"]],
                        color=c, markersize=4.5, linewidth=1.0, capsize=0)
            if rec["post"] and m in wu["warmup"]:
                best = wu["warmup"][m][name]["most_favourable"]
                ax.errorbar(t, best["pred"], yerr=[[best["pred"] - best["lo"]], [best["hi"] - best["pred"]]],
                            fmt=markers[rec["group"]], mfc="white", color=COLORS["grey_accent"], markersize=4.5,
                            linewidth=1.0, capsize=2)
        if ylim:
            ax.set_ylim(*ylim)
        ax.set_xlim(0, 44)
        ax.set_ylabel(ylabel)
        ax.text(0.02, 0.04, lab, transform=ax.transAxes, ha="left", va="bottom")
    for ax in axes[1]:
        ax.set_xlabel("Clock reading minus 08:50 (min)")
    handles = [Line2D([], [], color=COLORS["neutral"], marker=mk, linestyle="none", markersize=4.5, label=g)
               for g, mk in markers.items()]
    handles += [Line2D([], [], color=c_pre, marker="o", linestyle="none", markersize=4.5, label="before"),
                Line2D([], [], color=c_post, marker="o", linestyle="none", markersize=4.5,
                       label="after self-calibration"),
                Line2D([], [], color=COLORS["grey_accent"], marker="o", mfc="white", linestyle="none", markersize=4.5,
                       label="warm-up model, 95 % prediction")]
    fig.legend(handles=handles, loc="outside lower center", ncol=3)
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_calibration_stats.{ext}", dpi=600)
    plt.close(fig)


if __name__ == "__main__":
    main()
