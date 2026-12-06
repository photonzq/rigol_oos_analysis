"""Can the front end's filtering be merged with the work downstream? Numbers behind the answer of 26 Nov 2026 on the
DDC and spectrum-analyser front ends (DDC_and_hires_implementation_plan.md; RTSA_implementation_plan.md).

Prints:
1. the five-stage CIC's droop at the band edge (what a compensation FIR corrects and a per-bin or downstream
   correction could take over);
2. the alias rejection of a CIC alone, without the final decimate-by-2 filter, against the kept band fraction;
3. a half-band decimate-by-2 filter designed for the same 60 dB and transition band as the 48-tap FIR, and its
   multipliers;
4. the DSP48E1 slices needed if the polyphase CIC adders and the CIC integrators move from LUTs into DSP slices
   (two 24-bit adds per slice in SIMD mode; one 48-bit accumulator per slice, two cascaded above 48 bits);
5. the block figures and design points that follow, with the counting rules of dhr_budget.py (items x 1.5 for LUTs
   and FFs, rounded up to 50).
"""

from math import ceil

import numpy as np
from scipy.signal import firwin, freqz, kaiser_beta

import tt_budget  # the time tagger's block figures for D4

F_ADC = 1.25e9
F_CLK = 156.25e6
DEVICE_LUT, DEVICE_DSP, DEVICE_BRAM = 46200, 160, 95


def boxcar(f, p, fs):
    x = np.pi * f / fs
    return abs(np.sin(p * x) / (p * np.sin(x)))


def r50(v):
    return int(ceil(1.5 * v / 50) * 50)


def main():
    print("1. Droop of the five-stage CIC at the band edge")
    d16 = 20 * 5 * np.log10(boxcar(31.25e6, 8, F_ADC))
    d8 = 20 * 5 * np.log10(boxcar(62.5e6, 4, F_ADC))
    dn = 20 * 5 * np.log10(abs(np.sin(0.2 * np.pi) / (0.2 * np.pi)))
    print(f"   RTSA R_tot = 16 (CIC of 8, edge 31.25 MHz): {d16:.2f} dB")
    print(f"   RTSA R_tot = 8 (CIC of 4, edge 62.5 MHz): {d8:.2f} dB")
    print(f"   narrowband DDC (CIC at f_clk, edge at 0.2 of its output rate): {dn:.2f} dB")

    print("\n2. CIC alone (no decimate-by-2 filter), output rate f_o, band kept up to beta f_o")
    for beta in (0.4, 0.3, 0.25, 0.2):
        a = 20 * 5 * np.log10(abs(np.sin((1 - beta) * np.pi) / ((1 - beta) * np.pi)))
        print(f"   beta = {beta:.2f}: alias rejection at the band edge {a:6.1f} dB")

    print("\n3. Half-band decimate-by-2, pass 0.2 f_in, stop 0.3 f_in, 60 dB (Kaiser window design)")
    beta_k = kaiser_beta(60.0)
    chosen = None
    for n in (39, 43, 47, 51):
        h = firwin(n, 0.5, window=("kaiser", beta_k))
        w, hr = freqz(h, worN=8192, fs=1.0)
        mag = 20 * np.log10(np.maximum(abs(hr), 1e-12))
        stop = -mag[w >= 0.3].max()
        ripple = mag[w <= 0.2].max() - mag[w <= 0.2].min()
        nz = int(np.sum(np.abs(h) > 1e-9 * np.abs(h).max()))
        unique = (nz - 1) // 2
        print(f"   {n} taps: stopband {stop:5.1f} dB, passband ripple {ripple:.4f} dB, non-zero taps {nz}, "
              f"multiplies per output with symmetry {unique} (+ centre tap as a shift)")
        if chosen is None and stop >= 60.0:
            chosen = (n, unique)
    n_hb, m_hb = chosen
    print(f"   first design with >= 60 dB: {n_hb} taps, {m_hb} multiplies per output")
    print(f"   DSP at R_tot = 16 (0.5 outputs per clock, I and Q): {m_hb} x 2 x 0.5 = {m_hb} (48-tap FIR: 24)")
    print(f"   DSP at R_tot = 8 (1 output per clock, I and Q): {m_hb} x 2 x 1 = {2 * m_hb} (48-tap FIR: 48)")

    print("\n4. Adders and integrators moved into DSP slices")
    print(f"   polyphase CIC of 8, 98 adds <= 24 bit (I and Q): {ceil(98 / 2)} DSP, frees 2,352 LUT and FF (raw)")
    print(f"   polyphase CIC of 4, 84 adds: {84 // 2} DSP, frees 2,016 LUT and FF (raw)")
    widths_nb = [84, 76, 68, 60, 52]
    dsp_nb = 2 * sum(1 if w <= 48 else 2 for w in widths_nb)
    print(f"   narrowband CIC integrators {widths_nb} bit, I and Q: {dsp_nb} DSP, frees 680 LUT and FF (raw)")
    widths_hr = [80, 72, 64, 56, 48]
    dsp_hr_int = 4 * sum(1 if w <= 48 else 2 for w in widths_hr)
    print(f"   hi-res polyphase CIC, 49 adds of 17 bit: {ceil(49 / 2)} DSP, frees 833 LUT and FF (raw)")
    print(f"   hi-res CIC integrators {widths_hr} bit, 4 channels: {dsp_hr_int} DSP, frees 1,280 LUT and FF (raw)")

    print("\n5. Block figures (LUT, FF, DSP, BRAM36), raw items from dhr_budget.py")
    nco = (574, 910, 0, 4)
    # wideband front end for the RTSA: NCO, 16 products, polyphase CIC, half-band; no FIFO, counter or rounding
    # half-band: delay lines (48 bit, more than 32 taps -> 2 shift registers per bit) and control in LUTs;
    # coefficients (m_hb x 18 bit) and control in FFs
    hb_items = (96 + 100, 18 * m_hb + 100)
    fe16_luts = (574 + 2352 + 50 + 96 + 100, 910 + 2352 + 432 + 100, 16 + 24, 4)
    fe16_hb_lut = (574 + 2352 + 50 + hb_items[0], 910 + 2352 + hb_items[1], 16 + m_hb, 4)
    fe16_hb_dsp = (574 + 50 + hb_items[0], 910 + hb_items[1], 16 + 49 + m_hb, 4)
    fe8_hb_dsp = (574 + 50 + hb_items[0], 910 + hb_items[1], 16 + 42 + 2 * m_hb, 4)
    for name, raw in (("RTSA front end, R_tot = 16, as counted (48-tap FIR)", fe16_luts),
                      ("  ... with a half-band and the droop per bin", fe16_hb_lut),
                      ("  ... and the polyphase CIC in DSP slices", fe16_hb_dsp),
                      ("RTSA front end, R_tot = 8, half-band, CIC in DSP slices", fe8_hb_dsp)):
        print(f"   {name}: {r50(raw[0]):,} LUT, {r50(raw[1]):,} FF, {raw[2]} DSP, {raw[3]} BRAM36 "
              f"(raw {raw[0]:,} / {raw[1]:,})")
    print("   round figures of the RTSA plan: R_tot = 16 3,000 LUT, 40 DSP, 6 BRAM36; R_tot = 8 4,300 LUT, 64 DSP, "
          "8 BRAM36")
    nb = (2134, 1994, 18, 5.5)
    nb_simd = (2134 - 680, 1994 - 680, 18 + dsp_nb, 5.5)
    nb_lockin = (2134 - 680 - 120, 1994 - 680 - 120, 18 - 2 + dsp_nb, 5.0)
    hr = (3131, 2847, 3, 2)
    hr_simd = (3131 - 833 - 1280, 2847 - 833 - 1280, 3 + ceil(49 / 2) + dsp_hr_int, 2)
    blocks = {"narrowband DDC": nb, "narrowband DDC, integrators in DSP": nb_simd,
              "narrowband DDC for a lock-in, no compensation FIR, integrators in DSP": nb_lockin,
              "hi-res, four channels": hr, "hi-res, adders and integrators in DSP": hr_simd}
    fig = {}
    for k, v in blocks.items():
        fig[k] = (r50(v[0]), r50(v[1]), v[2], v[3])
        print(f"   {k}: {fig[k][0]:,} LUT, {fig[k][1]:,} FF, {v[2]} DSP, {v[3]} BRAM36")

    print("\n   Design points (LUT, DSP, BRAM36), other blocks as in dhr_budget.py:")
    scope = (29382, 10, 45)
    infra = (18818 + 1000 + 4564, 0 + 2 + 0, 31 + 6 + 2)  # infrastructure + DDS + x16 DDR3 controller
    dac, aux, fmt, mux, cap = (850, 3, 1), (100, 0, 0), (1000, 0, 2), (200, 0, 0), (450, 0, 4)
    # D4: the dedicated image's infrastructure with the time tagger's blocks of tt_budget.py (detector, interpolators,
    # merger, histograms, snippets), as in dhr_budget.py
    tagger = tt_budget.add(*[tt_budget.B[n] for n in tt_budget.TAGGER])
    tagged = (18818 + tagger[0], 0 + tagger[2], 31 + tagger[3])
    pts = {
        "S1 as counted: scope + 2 DDC + DAC": [scope, ("narrowband DDC", 2), dac, fmt, mux],
        "S1 with DDC integrators in DSP": [scope, ("narrowband DDC, integrators in DSP", 2), dac, fmt, mux],
        "S3 as counted: scope + 1 DDC + hi-res + DAC": [scope, ("narrowband DDC", 1), ("hi-res, four channels", 1),
                                                        dac, fmt, mux],
        "S3 with hi-res in DSP": [scope, ("narrowband DDC", 1), ("hi-res, adders and integrators in DSP", 1), dac,
                                  fmt, mux],
        "S4: scope + 2 DDC + hi-res + DAC, hi-res in DSP": [scope, ("narrowband DDC", 2),
                                                            ("hi-res, adders and integrators in DSP", 1), dac, fmt,
                                                            mux],
        "D1 as counted: 2 DDC + hi-res + DAC + DDR3": [infra, ("narrowband DDC", 2), ("hi-res, four channels", 1),
                                                       dac, aux, fmt, cap],
        "D1 with hi-res in DSP": [infra, ("narrowband DDC", 2), ("hi-res, adders and integrators in DSP", 1), dac,
                                  aux, fmt, cap],
        "D1 with hi-res and DDC integrators in DSP": [infra, ("narrowband DDC, integrators in DSP", 2),
                                                      ("hi-res, adders and integrators in DSP", 1), dac, aux, fmt,
                                                      cap],
        "D4 as counted: tagger + 2 DDC + hi-res": [tagged, ("narrowband DDC", 2), ("hi-res, four channels", 1), fmt],
        "D4 with hi-res in DSP": [tagged, ("narrowband DDC", 2), ("hi-res, adders and integrators in DSP", 1), fmt],
    }
    res = {}
    for name, items in pts.items():
        lut = dsp = bram = 0
        for it in items:
            if isinstance(it[0], str):
                b = fig[it[0]]
                lut += it[1] * b[0]
                dsp += it[1] * b[2]
                bram += it[1] * b[3]
            else:
                lut += it[0]
                dsp += it[1]
                bram += it[2]
        p = (100 * lut / DEVICE_LUT, 100 * dsp / DEVICE_DSP, 100 * ceil(bram) / DEVICE_BRAM)
        worst = max(p)
        v = "fits" if worst < 80 else ("tight" if worst <= 85 else "over the limit")
        print(f"   {name}: {lut:,} LUT ({p[0]:.1f} %), {dsp} DSP ({p[1]:.0f} %), {ceil(bram)} BRAM36 ({p[2]:.0f} %)"
              f" -> {v}")
        res[name] = p
    return res


def draw(res):
    """Figure 39 of DDC_and_hires_implementation_plan.md: LUT and DSP shares of the design points, as counted and with
    adders and integrators moved into DSP slices (its Section 6.3)."""
    from pathlib import Path

    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch

    colors = {"primary": "#385C9E", "warm": "#9E403D", "green": "#477A57", "purple": "#6B5B95", "teal": "#3F7F82",
              "annotation": "#767676", "text": "#272727", "highlight": "#EED671"}
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "axes.edgecolor": "#000000",
        "axes.labelcolor": colors["text"], "text.color": colors["text"], "xtick.color": "#000000",
        "ytick.color": "#000000", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": 8.0, "axes.labelsize": 8.0, "xtick.labelsize": 8.0, "ytick.labelsize": 8.0, "legend.fontsize": 8.0,
        "axes.linewidth": 0.8, "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white",
        "savefig.bbox": "tight"})
    width, height, panel = 4.2, 3.24, 2.4
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    ax.axvspan(0, 80, ymin=0, ymax=(80 - 60) / (95 - 60), color=colors["highlight"], alpha=0.24, linewidth=0,
               zorder=0)
    for v in (80, 85):
        ax.axhline(v, color=colors["annotation"], linewidth=0.8, linestyle=(0, (5, 2)) if v == 85 else ":")
        ax.axvline(v, color=colors["annotation"], linewidth=0.8, linestyle=(0, (5, 2)) if v == 85 else ":")
    pairs = [
        ("S1", "S1 as counted: scope + 2 DDC + DAC", "S1 with DDC integrators in DSP", colors["primary"]),
        ("S3", "S3 as counted: scope + 1 DDC + hi-res + DAC", "S3 with hi-res in DSP", colors["warm"]),
        ("D1", "D1 as counted: 2 DDC + hi-res + DAC + DDR3", "D1 with hi-res in DSP", colors["green"]),
        ("D4", "D4 as counted: tagger + 2 DDC + hi-res", "D4 with hi-res in DSP", colors["teal"]),
    ]
    for label, a, b, c in pairs:
        (la, da), (lb, db) = res[a][:2], res[b][:2]
        ax.plot([da], [la], marker="o", markersize=5, markerfacecolor="white", markeredgecolor=c, linestyle="none",
                label=f"{label} as counted")
        ax.plot([db], [lb], marker="o", markersize=5, color=c, linestyle="none", label=f"{label}, adders in DSP slices")
        ax.add_patch(FancyArrowPatch((da, la), (db, lb), arrowstyle="-|>", mutation_scale=8, color=c, linewidth=1.0,
                                     shrinkA=4, shrinkB=4))
    l2, d2 = res["D1 with hi-res and DDC integrators in DSP"][:2]
    ld, dd = res["D1 with hi-res in DSP"][:2]
    ax.plot([d2], [l2], marker="s", markersize=5, color=colors["purple"], linestyle="none",
            label="D1, DDC integrators also in DSP")
    ax.add_patch(FancyArrowPatch((dd, ld), (d2, l2), arrowstyle="-|>", mutation_scale=8, color=colors["purple"],
                                 linewidth=1.0, linestyle=(0, (5, 2)), shrinkA=4, shrinkB=4))
    l4, d4 = res["S4: scope + 2 DDC + hi-res + DAC, hi-res in DSP"][:2]
    ax.plot([d4], [l4], marker="D", markersize=5, color=colors["text"], linestyle="none",
            label="S4: scope + 2 DDC + hi-res + DAC, hi-res in DSP")
    ax.set_xlim(0, 100)
    ax.set_ylim(60, 95)
    ax.set_xlabel("DSP48E1 slices used (% of 160)")
    ax.set_ylabel("LUTs used (% of 46,200)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["Shaded: below 80 % of both, \"fits\"", "Dotted: 80 %; dashed: 85 %,", "the practical limit",
             "Block RAM stays at 59–64 %,", "76 % in D4"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_dsp_trade"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


if __name__ == "__main__":
    draw(main())
