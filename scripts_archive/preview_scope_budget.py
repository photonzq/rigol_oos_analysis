"""A very basic preview scope for one-feature-per-image designs: its item count and what each feature's dedicated
image costs with it, against the full scope part (main note Section 5.8).

The preview: an edge trigger on one channel (level, slope, hysteresis; auto, normal, single), a short record of all
channels in block RAM (16 k samples in all: 16 k in the one-channel mode, 4 k per channel in the four-channel mode),
decimation by keeping one sample in N or the minimum and maximum of N, the 48-bit clock count at the trigger, and the
record read by the host through the image's DMA as one more kind of packet. No DDR3, no segmented memory, no math or
measurements in the FPGA; the host draws it.

Counting rules and allowance as in scripts_archive/tt_budget.py and dhr_budget.py (Eqs. 16-19 of
DDC_and_hires_implementation_plan.md); the feature blocks are imported from those two scripts so the figures stay the
same. Nothing here is a synthesis result.
"""

import sys
from math import ceil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as dhr  # noqa: E402
import tt_budget as tt  # noqa: E402

DEVICE = {"LUT": 46200, "FF": 92400, "DSP": 160, "BRAM36": 95}
add, times, adder, comparator, mux, reg, bram, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator, dhr.mux,
                                                       dhr.reg, dhr.bram, dhr.lump)


def preview_items(depth_clocks):
    return [
        ("Trigger: level and re-arm comparisons on 8 samples, 12 bit", times(16, comparator(12))),
        ("Trigger: source lanes and first crossing", lump(30, 20)),
        ("Trigger: level, hysteresis, slope and source registers", reg(48)),
        ("Trigger: auto timeout (32 bit), pre- and post-trigger counters (2 x 16 bit), hold-off (24 bit)",
         add(adder(32), times(2, adder(16)), adder(24))),
        ("Trigger: state machine (auto, normal, single)", lump(60, 60)),
        ("Decimation, one sample in N: counter and lane selection", add(adder(24), lump(36, 16))),
        ("Decimation, minimum and maximum of N: 14 comparisons and selections in a clock, 8 across clocks",
         add(times(22, comparator(12)), times(22, mux(2, 12)))),
        (f"Record: {depth_clocks} clocks x 96 bit in block RAM", bram(depth_clocks, 96)),
        ("Record: write address, trigger address, stop logic", add(adder(11), reg(11), lump(40, 20))),
        ("Read-out into the DMA as a packet type: read address, 96 to 64 bit", add(adder(11), lump(60, 100))),
        ("Clock count at the trigger, 48 bit", reg(48)),
        ("Host registers, 8 x 32 bit, with read-back", add(reg(256), mux(8, 32))),
    ]


def total(parts):
    return add(*parts)


def main():
    blocks = {}
    for depth, label in ((2048, "16 k samples"), (1024, "8 k samples")):
        items = preview_items(depth)
        raw = total([p for _, p in items])
        if depth == 2048:
            print("Preview scope, item by item (raw LUT, FF, DSP, BRAM36):")
            for d, p in items:
                print(f"  {d}: {p[0]}, {p[1]}, {p[2]}, {p[3]}")
            print(f"  sum: {raw[0]}, {raw[1]}, {raw[2]}, {raw[3]}")
        blocks[label] = dhr.allowed(raw)
        print(f"Preview scope, {label}: {blocks[label][0]:,} LUT, {blocks[label][1]:,} FF, {blocks[label][2]} DSP, "
              f"{blocks[label][3]} BRAM36 (raw {raw[0]:,} LUT)")
    pv = blocks["16 k samples"]
    scope_extra = tuple(a - b for a, b in zip(dhr.SCOPE_PART, dhr.INFRASTRUCTURE))
    print(f"\nScope part minus the dedicated infrastructure (DDR3 x16, trigger and read path, generator DDS): "
          f"{scope_extra[0]:,} LUT, {scope_extra[1]:,} FF, {scope_extra[2]} DSP, {scope_extra[3]} BRAM36")
    print(f"Preview instead saves {scope_extra[0] - pv[0]:,} LUT ({100 * (scope_extra[0] - pv[0]) / DEVICE['LUT']:.1f} % "
          f"of the device) and {scope_extra[3] - pv[3]} BRAM36")

    B = dhr.B
    T = tt.B
    infra = dhr.INFRASTRUCTURE
    tagger_blocks = ["crossing detector", "four interpolators", "merger and time base", "histograms",
                     "snippet preview", "CFD front end", "edge map"]
    tagger = add(*[T[k] for k in tagger_blocks])
    ddc_nb_dsp = (2200, 2000, 38, 5.5)   # narrowband DDC, integrators in DSP (dhr_merge_options.py)
    hires_dsp = (1550, 1150, 64, 2)      # hi-res, adders and integrators in DSP (dhr_merge_options.py)
    images = {
        "Time tagger (CFD, histograms, snippets, edge map)": add(infra, tagger),
        "Lock-in: 4 narrowband DDCs, DAC output, DDS": add(infra, dhr.DDS, times(4, B["narrowband DDC"]),
                                                        B["DAC output stage"], B["AUX OUT sigma-delta"],
                                                        B["stream formatter"]),
        "High-resolution digitizer, 4 channels, DDR3 capture": add(infra, B["hi-res, four channels"],
                                                                 B["stream formatter"], dhr.DDR3_X16,
                                                                 B["DDR3 capture logic"]),
        "DDC receiver, saving to DDR3 or streaming": add(infra, dhr.DDR3_X16, B["wideband DDC"], B["stream formatter"],
                                                   B["DDR3 capture logic"]),
        "DDC + digitizer together: 2 DDCs, digitizer, DAC, DDR3": add(infra, dhr.DDS, dhr.DDR3_X16,
                                                                     times(2, B["narrowband DDC"]),
                                                                     B["hi-res, four channels"], B["DAC output stage"],
                                                                     B["AUX OUT sigma-delta"], B["stream formatter"],
                                                                     B["DDR3 capture logic"]),
        "  the same, digitizer adders in DSP slices": add(infra, dhr.DDS, dhr.DDR3_X16,
                                                          times(2, B["narrowband DDC"]), hires_dsp,
                                                          B["DAC output stage"], B["AUX OUT sigma-delta"],
                                                          B["stream formatter"], B["DDR3 capture logic"]),
    }
    print("\n| Dedicated image | without the preview | with the preview (16 k samples) | verdict with it |")
    print("|---|---|---|---|")
    keys = list(DEVICE)
    for name, t in images.items():
        w = add(t, pv)
        def pct(x):
            return [100 * x[i] / DEVICE[k] if k != "BRAM36" else 100 * ceil(x[i]) / DEVICE[k]
                    for i, k in enumerate(keys)]
        p0, p1 = pct(t), pct(w)
        worst = max(p1)
        v = "fits" if worst < 80 else ("tight" if worst <= 85 else "over the limit")
        print(f"| {name} | {t[0]:,.0f} LUT ({p0[0]:.0f} %), {t[2]:.0f} DSP, {ceil(t[3])} BRAM36 ({p0[3]:.0f} %) | "
              f"{w[0]:,.0f} LUT ({p1[0]:.0f} %), {w[2]:.0f} DSP ({p1[2]:.0f} %), {ceil(w[3])} BRAM36 ({p1[3]:.0f} %) "
              f"| {v} |")
    print(f"\nnarrowband DDC with integrators in DSP for reference: {ddc_nb_dsp}")
    draw(images, pv)
    # what the record shows
    for m, ts in ((1, 0.8e-9), (4, 3.2e-9)):
        n = 16384 // m
        print(f"{m} channel(s): {n} samples per channel, {n * ts * 1e6:.1f} us at full rate; "
              f"x1000 decimation: {n * ts * 1e3 * 1e3:.1f} ms")
    for fps in (30, 60):
        print(f"read-out at {fps} records/s: {fps * 16384 * 2 / 1e6:.2f} MB/s")


def draw(images, pv):
    """Figure 42 of DDC_and_hires_implementation_plan.md: each feature's dedicated image with the preview scope."""
    import matplotlib.pyplot as plt
    import numpy as np

    colors = {"primary": "#385C9E", "light": "#C4CEDD", "warm": "#9E403D", "warm_light": "#E2C2BC",
              "annotation": "#767676", "text": "#272727"}
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "axes.edgecolor": "#000000",
        "axes.labelcolor": colors["text"], "text.color": colors["text"], "xtick.color": "#000000",
        "ytick.color": "#000000", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": 8.0, "axes.labelsize": 8.0, "xtick.labelsize": 8.0, "ytick.labelsize": 8.0, "legend.fontsize": 8.0,
        "axes.linewidth": 0.8, "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white",
        "savefig.bbox": "tight"})
    names = [n.strip() for n in images]
    names = [("DDC + digitizer, digitizer adders in DSP" if n.startswith("the same") else n) for n in names]
    lut = np.array([100 * t[0] / DEVICE["LUT"] for t in images.values()])
    bram = np.array([100 * ceil(t[3]) / DEVICE["BRAM36"] for t in images.values()])
    pv_lut = 100 * pv[0] / DEVICE["LUT"]
    pv_bram = 100 * pv[3] / DEVICE["BRAM36"]
    width, height, panel = 4.6, 3.24, 2.2
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    y = np.arange(len(names))[::-1]
    h = 0.36
    ax.barh(y + h / 2, lut, height=h, color=colors["primary"], label="LUTs, feature and infrastructure")
    ax.barh(y + h / 2, [pv_lut] * len(y), left=lut, height=h, color=colors["light"], label="LUTs, preview scope")
    ax.barh(y - h / 2, bram, height=h, color=colors["warm"], label="BRAM36, feature and infrastructure")
    ax.barh(y - h / 2, [pv_bram] * len(y), left=bram, height=h, color=colors["warm_light"],
            label="BRAM36, preview scope")
    for v, ls in ((80, ":"), (85, (0, (5, 2))), (100, "-")):
        ax.axvline(v, color=colors["annotation"] if v < 100 else colors["text"], linewidth=0.8, linestyle=ls)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Share of the XC7Z015 (%)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["Preview scope with 16 k samples:", f"{pv[0]:,} LUTs, {pv[3]} BRAM36, no DSP", "Dotted: 80 %; dashed: 85 %,",
             "the practical limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "feature_images_preview"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
