"""An FFT in the FPGA beside the scope part (own scope image): what it costs and what it delivers, against OOS's
software spectrum mode (dsp/src/spectrum.rs, dsp/src/math.rs of the OOS snapshot in ../sources/code/). The numbers of
OOS_lockin_watch.md, Section 5.15 (Eqs. 60-65), and its Figure 141.

Two forms, both keeping the whole scope part (29,382 LUTs, 10 DSP, 45 BRAM36; main note Section 5.8):
- A, a record co-processor: an FFT engine reads the captured record from the acquisition memory through the scope's
  read path, windows it, averages the power of all 50 %-overlapping segments (Welch) and hands one power spectrum of
  N/2 bins back through the read path instead of the record; the host keeps detectors, lines, markers and distortion.
- B, a streaming zoom FFT: the wideband front of DDC_and_hires_implementation_plan.md Section 6.6 (one input, half-band,
  78.125 MSa/s complex, 62.5 MHz span anywhere) feeds the engine gap-free; the same averaging and hold in block RAM.
The FFT engine (radix-2 squared, one sample per clock, window and |X|^2 included) is counted with the formula of
RTSA_implementation_plan.md, Section 13: LUT 4,500 + 300 log2(N/1024), FF 6,000 + 400 log2(N/1024),
DSP 3(ceil(log4 N) - 1) + 4, BRAM36 by its Eq. (7). The rest is counted item by item with the rules of dhr_budget.py
(Eqs. 16-19 of the DDC plan). Nothing here is a synthesis result.
"""

import sys
from math import ceil, log2
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as d  # noqa: E402
import dhr_shared_front as sf  # noqa: E402

F_CLK = 156.25e6
DEVICE = sf.DEVICE


def fft_engine(n):
    lut = 4500 + 300 * log2(n / 1024)
    ff = 6000 + 400 * log2(n / 1024)
    dsp = 3 * (ceil(log2(n) / 2) - 1) + 4
    bram = ceil(1.25 * 93 * n / 36864 + 0.5)
    return (round(lut), round(ff), dsp, bram)


def accumulator_items(n):
    return [
        ("Power sum per bin, 40-bit adder", d.adder(40)),
        ("Max hold: 32-bit comparison and selection", d.add(d.comparator(32), d.mux(2, 32))),
        (f"Sum and max of {n // 2} bins, 72 bit wide", d.bram(n // 2, 72)),
        ("Segment counter and control", d.add(d.adder(24), d.lump(100, 100))),
    ]


def record_reader_items():
    return [
        ("Record addresses and segment hop, 2 x 32 bit", d.times(2, d.adder(32))),
        ("Selector into the engine and back to the read path, 2 x 2:1 of 64 bit", d.times(2, d.mux(2, 64))),
        ("Control and host registers", d.lump(120, 300)),
    ]


def pct_str(t):
    p = sf.pct(t)
    return p, f"{t[0]:,.0f} LUT ({p[0]:.0f} %), {t[2]:.0f} DSP ({p[2]:.0f} %), {ceil(t[3])} BRAM36 ({p[3]:.0f} %)"


def main():
    scope = d.SCOPE_PART
    acc_raw = {n: d.add(*[p for _, p in accumulator_items(n)]) for n in (1024, 2048, 4096, 8192)}
    reader = d.allowed(d.add(*[p for _, p in record_reader_items()]))
    print("FFT engine (RTSA formula), accumulator (counted), record reader (counted):")
    for n in (1024, 2048, 4096, 8192):
        print(f"  N = {n}: engine {fft_engine(n)}; accumulator {d.allowed(acc_raw[n])}")
    print(f"  record reader: {reader}")

    print("\nA. Record co-processor beside the scope part:")
    for n in (1024, 2048, 4096, 8192):
        t = d.add(scope, fft_engine(n), d.allowed(acc_raw[n]), reader)
        p, s = pct_str(t)
        rbw = 1.5 * 1.25e9 / n
        print(f"  N = {n}: {s} -> {sf.verdict(p)}; Hann RBW at 1.25 GSa/s {rbw / 1e3:,.0f} kHz")
    for n in (4096,):
        pts = 1e6
        work = 2 * pts  # every sample in two segments
        print(f"  a 1 Mpts record, all segments of N = {n} with 50 % overlap: {work:.0f} samples through the engine "
              f"in {work / F_CLK * 1e3:.1f} ms")

    print("\nB. Streaming zoom FFT beside the scope part (front with half-band, 62.5 MHz span):")
    bl = sf.blocks()
    for front_name in ("front, one input", "front, one input, adds in DSP"):
        for n in (1024, 4096, 8192):
            t = d.add(scope, bl[front_name], fft_engine(n), d.allowed(acc_raw[n]), reader)
            p, s = pct_str(t)
            print(f"  {front_name}, N = {n}: {s} -> {sf.verdict(p)}; Hann RBW {1.5 * 78.125e6 / n / 1e3:.1f} kHz, "
                  f"{2 * 78.125e6 / n:,.0f} spectra/s gap-free")

    print("\nOOS's software FFT for comparison (operation counts, not timings):")
    for n in (4096, 1 << 17):
        flops = 5 * n * log2(n)
        print(f"  complex radix-2 FFT of N = {n}: about {flops / 1e6:.2f} Mflop; a real-input FFT of the same N about "
              f"half; per update OOS caps the FFT points at 2^19 (MAX_WORK)")
    n = 1 << 17
    print(f"  one update at the cap with N = 2^17: {(1 << 19) // n} FFTs, {5 * (1 << 19) * log2(n) / 1e6:.1f} Mflop")
    for m in (1e6, 1 << 23):
        for g in (280e6, 340e6):
            print(f"  reading {m:,.0f} samples of 2 B at {g / 1e6:.0f} MB/s: {2 * m / g * 1e3:.1f} ms")
    eps = 2.0 ** -24
    print(f"  single-precision FFT rounding, N = 2^17: about {20 * __import__('math').log10(eps * 17 ** 0.5):.0f} dB")
    # data moved by a GPU (or CPU) FFT whose kernels each do k radix-2 stages: 16 N bytes per kernel (read and write
    # of N complex single-precision points), ceil(log2 N / k) kernels (Eq. 63 of the main note)
    for k in (1, 2, 3):
        b = 16 * n * ceil(log2(n) / k)
        print(f"  N = 2^17, {k} radix-2 stage(s) per kernel: {ceil(log2(n) / k)} passes, {b / 2 ** 20:.1f} MiB moved")

    rows = []
    for n in (1024, 2048, 4096, 8192):
        rows.append((f"A, record co-processor, N = {n:,}", d.add(scope, fft_engine(n), d.allowed(acc_raw[n]), reader)))
    for n in (1024, 4096, 8192):
        rows.append((f"B, live zoom FFT, N = {n:,}", d.add(scope, bl["front, one input, adds in DSP"], fft_engine(n),
                                                          d.allowed(acc_raw[n]), reader)))
    rows.append(("B, front adders in LUTs, N = 1,024", d.add(scope, bl["front, one input"], fft_engine(1024),
                                                             d.allowed(acc_raw[1024]), reader)))
    draw(rows, scope)


def draw(rows, scope):
    """Figure 141 of OOS_lockin_watch.md (Section 5.15): LUT and BRAM shares of the FFT designs beside the scope part."""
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
    names = [r[0] for r in rows]
    lut_scope = 100 * scope[0] / DEVICE["LUT"]
    bram_scope = 100 * scope[3] / DEVICE["BRAM36"]
    lut_add = np.array([100 * r[1][0] / DEVICE["LUT"] - lut_scope for r in rows])
    bram_add = np.array([100 * ceil(r[1][3]) / DEVICE["BRAM36"] - bram_scope for r in rows])
    width, height, panel = 4.2, 3.24, 2.3
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    y = np.arange(len(names))[::-1]
    h = 0.36
    ax.barh(y + h / 2, [lut_scope] * len(y), height=h, color=colors["primary"], label="LUTs, scope part")
    ax.barh(y + h / 2, lut_add, left=lut_scope, height=h, color=colors["light"], label="LUTs, FFT design")
    ax.barh(y - h / 2, [bram_scope] * len(y), height=h, color=colors["warm"], label="BRAM36, scope part")
    ax.barh(y - h / 2, bram_add, left=bram_scope, height=h, color=colors["warm_light"], label="BRAM36, FFT design")
    for v, ls in ((80, ":"), (85, (0, (5, 2))), (100, "-")):
        ax.axvline(v, color=colors["annotation"] if v < 100 else colors["text"], linewidth=0.8, linestyle=ls)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Share of the XC7Z015 (%)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["B with its front's adders in", "DSP slices unless marked", "Dotted: 80 %; dashed: 85 %,",
             "the practical limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "scope_fft_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
