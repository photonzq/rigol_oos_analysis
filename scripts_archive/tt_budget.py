"""Resource budget and rate limits of a gap-free time tagger with an edge preview on the DHO's XC7Z015.

For the separate note Time_tagging_implementation_plan.md (Sections 4 and 6): counts every tagger block item by item
with the counting rules of that note's Section 6.1, prints the item tables, the block totals, the design-point totals
with verdicts, the margins and the rate limits, and draws the note's Figure 28.

Counting rules for the 7-series fabric (written as Eqs. 22-25 in the note):
- adder, subtractor, counter or accumulator of n bits: n LUTs on the carry chain, n flip-flops when registered;
- magnitude comparator of n bits: n LUTs, one flip-flop for the registered result;
- multiplexer of m inputs and w bits: w * ceil(m/4) LUTs for m <= 16 (one LUT6 per four inputs; the slice's
  MUXF7/MUXF8 join up to four LUTs without further LUTs), w * (ceil(m/4) + ceil(m/16)) above;
- register: one flip-flop per bit and pipeline stage;
- delay line of depth d <= 32 and width w: w LUTs as shift registers (SRLC32E), no flip-flops;
- multiplier up to 25 x 18 bits, with or without an added term: one DSP48E1;
- memory of depth D and width W: the fewest RAMB36 (shapes 512 x 72 ... 32K x 1) or RAMB18 halves that hold it;
- control the items do not cover (state machines, handshakes, register decoding): a stated lump per block.
The LUT and flip-flop sums of each block are then multiplied by K_ALLOW = 1.5 for logic that an item list misses
(handshakes, fan-out copies, pipeline balancing) and rounded up to 50. DSP slices and block RAM are not multiplied:
they follow from the chosen multipliers and memory sizes.

Fixed figures (main note, Section 5.8, from scripts_archive/fpga_budget_xc7z015.py):
- the scope part of an image holding several modes (PCIe DMA, x16 DDR3 controller, ADC capture with per-core offset
  correction, trigger and read path, registers, generator DDS): 29,382 LUTs, 34,090 FFs, 10 DSP48E1, 45 BRAM36;
- the infrastructure of a dedicated image (PCIe DMA Gen2 x4, ADC capture, registers and clocks): 18,818 LUTs,
  22,953 FFs, 0 DSP, 31 BRAM36.
The PCIe DMA and the DDR3 controller in them are AMD's published figures; ADC capture, trigger and read path,
registers and the generator DDS (10,500 LUTs of the scope part) are estimates of the main note. Nothing here is a
synthesis result.

Design: the ADC delivers 8 samples per 6.4 ns clock in every channel mode (8 cores shared by 1, 2 or 4 channels).
The crossing detector splits each clock's samples into four lanes of two sample intervals; each lane has its own
interpolator, so one crossing per lane and clock is tagged.
"""

from math import ceil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

DEVICE = {"LUT": 46200, "FF": 92400, "DSP": 160, "BRAM36": 95}
LIMIT = 0.85
K_ALLOW = 1.5
F_CLK = 156.25e6

SCOPE_PART = (29382, 34090, 10, 45)
SCOPE_PART_ESTIMATED_LUT = 3000 + 5000 + 1500 + 1000  # ADC capture, trigger and read path, registers, DDS
INFRASTRUCTURE = (18818, 22953, 0, 31)


# ---- counting rules ---------------------------------------------------------------------------------------------
def adder(n):
    return (n, n, 0, 0.0)


def comparator(n):
    return (n, 1, 0, 0.0)


def mux(m, w):
    luts = w * ceil(m / 4) if m <= 16 else w * (ceil(m / 4) + ceil(m / 16))
    return (luts, w, 0, 0.0)


def reg(w):
    return (0, w, 0, 0.0)


def srl(w, d):
    assert d <= 32
    return (w, 0, 0, 0.0)


def dsp(k):
    return (0, 0, k, 0.0)


def bram(depth, width):
    shapes36 = [(32768, 1), (16384, 2), (8192, 4), (4096, 9), (2048, 18), (1024, 36), (512, 72)]
    shapes18 = [(16384, 1), (8192, 2), (4096, 4), (2048, 9), (1024, 18), (512, 36)]
    n36 = min(ceil(depth / d) * ceil(width / w) for d, w in shapes36)
    n18 = min(ceil(depth / d) * ceil(width / w) for d, w in shapes18)
    return (0, 0, 0, min(float(n36), n18 / 2))


def lump(luts, ffs):
    return (luts, ffs, 0, 0.0)


def add(*parts):
    return tuple(sum(p[i] for p in parts) for i in range(4))


def times(k, part):
    return tuple(k * v for v in part)


# ---- the blocks, item by item -----------------------------------------------------------------------------------
BLOCKS = {
    "Crossing detector (all channels, 8 samples per clock)": [
        ("Sample pipeline, 8 x 12 bit, two stages and the previous clock", "register", reg(96 * 3)),
        ("Comparisons: 8 samples x 4 levels (two thresholds, two re-arm levels), 12 bit", "comparator",
         times(32, comparator(12))),
        ("Level registers per sample position, 8 x 4 x 12 bit", "register", reg(384)),
        ("Arming chains and crossing flags, 8 samples x 2 polarities", "lump", lump(48, 32)),
        ("Lane selection: first of two pairs and polarity, 4 lanes", "lump", lump(16, 24)),
        ("Pair multiplexer into each lane, 2:1 of 2 x 12 bit, 4 lanes", "multiplexer", times(4, mux(2, 24))),
        ("Control and mode configuration", "lump", lump(50, 50)),
    ],
    "Interpolator (one per lane)": [
        ("Differences v(k+1) - v(k) and V - v(k), 13 bit", "adder", times(2, adder(13))),
        ("Leading-one detection on the difference", "lump", lump(8, 4)),
        ("Normalising shift of both, 0-12 places: two levels of 4:1, 2 x 13 bit", "multiplexer",
         times(4, mux(4, 13))),
        ("Reciprocal table, 1,024 x 18 bit", "memory", bram(1024, 18)),
        ("x = (V - v(k)) / (v(k+1) - v(k)) as a product, 13 x 18 bit; x registered, 12 bit", "multiplier",
         add(dsp(1), reg(12))),
        ("Bias and core table, 2 interval types x 512 bins of x, 18 bit", "memory", bram(1024, 18)),
        ("Correction add, 16 bit", "adder", adder(16)),
        ("Time assembly: 18-bit add, carry into the 43-bit clock count", "adder", add(adder(18), adder(43))),
        ("Event data through the pipeline, 10 bit x 8 stages", "register", reg(80)),
        ("Output FIFO, 512 x 64 bit, and its control", "memory", add(bram(512, 64), lump(10, 10))),
        ("Lost-event counter, 32 bit", "adder", adder(32)),
        ("Control", "lump", lump(30, 30)),
    ],
    "CFD front end (optional; all channels, 8 samples per clock)": [
        # With P = 8, 4 or 2 samples of a channel per clock, the sample D before position p lies at position
        # (p - D) mod P of the same channel, ceil((D - p) / P) clocks back. For a given D each source position is read
        # by exactly one output position at one delay, so a tapped delay line per position of the clock's eight
        # samples and an 8:1 selection per output position serve every channel mode and every D up to 16 samples.
        ("History per sample position: delay line with a tap set by the host, up to 32 clocks, 8 x 12 bit, output "
         "registered", "delay line", add(srl(96, 32), reg(96))),
        ("Tap addresses, 8 x 5 bit, from D and the channel mode", "register", reg(40)),
        ("Delayed sample v(k-D): 8:1 selection per position, the source position set by the host, 8 x 12 bit",
         "multiplexer, register", add(times(8, mux(8, 12)), reg(24))),
        ("v(k) delayed by one clock to match the taps, 8 x 12 bit", "register", reg(96)),
        ("y = f v(k) - v(k-D), one product per sample; y registered, 8 x 14 bit", "multiplier",
         add(dsp(8), reg(112))),
        ("Delay and fraction registers", "register", reg(48)),
        ("Input switch v or y into the detector, 8 x 14 bit", "multiplexer", times(8, mux(2, 14))),
        ("Control", "lump", lump(30, 30)),
    ],
    "Merger and time base": [
        ("Clock count, 43 bit", "adder", adder(43)),
        ("Time-ordered merge of four lane FIFOs: three 28-bit comparisons, 4:1 of 64 bit", "comparator, multiplexer",
         add(times(3, comparator(28)), mux(4, 64))),
        ("Heartbeat period counter, 32 bit", "adder", adder(32)),
        ("Record multiplexer: event, overflow, heartbeat and status words, 4:1 of 64 bit", "multiplexer",
         mux(4, 64)),
        ("Counters of detected (48 bit) and lost (32 bit) events, 4 channels", "adder", times(4, adder(80))),
        ("Overflow records: time of the first lost event and the count", "lump", lump(60, 100)),
        ("Gate, markers and the AUX OUT pulse", "lump", lump(80, 80)),
        # Two events coincide when the clock counts in their tags differ by at most W clocks, W = 0-255 set by the
        # host. 16 bits of each count suffice once a count older than 2^15 clocks is marked invalid (aging by bit 14
        # of the merger's own clock count, a 2-bit age per channel).
        ("Coincidence test for AUX OUT: clock count of each channel's latest event, 4 x 16 bit, with an aging valid "
         "bit; the arriving tag's count against the other three, three 16-bit differences compared with W",
         "register, adder, comparator", add(reg(64), lump(10, 12), times(3, add(adder(16), comparator(16))))),
        ("Elastic FIFO before the DMA, 1,024 x 64 bit", "memory", bram(1024, 64)),
        ("Host registers, 16 x 32 bit, and their read-back (16:1 of 32 bit)", "register, multiplexer",
         add(reg(512), mux(16, 32))),
        ("Width adaptation to the DMA stream", "lump", lump(10, 128)),
    ],
    "Histogram unit (one of three: two start-stop, one cross-correlation)": [
        ("Time difference, 58 bit", "adder", adder(58)),
        ("Bin index: 16:1 shift of 12 bits, range check", "multiplexer", add(mux(16, 12), lump(15, 1))),
        ("Increment, 32 bit, with forwarding of a repeated bin", "adder, comparator, multiplexer",
         add(adder(32), comparator(12), mux(2, 32))),
        ("Memory, 4,096 bins x 32 bit", "memory", bram(4096, 32)),
        ("Control: start and stop selection, clearing, read-out address", "lump", lump(60, 60)),
    ],
    "Histogram common parts": [
        # Start-stop units pair each stop with the most recent start of their start channel; the cross-correlation
        # unit pairs each stop with every earlier start in range, read from the history by the pair walker.
        ("Time of the latest start of each start-stop unit, 2 x 58 bit", "register", reg(116)),
        ("History of the last 64 starts of the cross-correlation unit, 64 x 64 bit", "memory", bram(64, 64)),
        ("Stop FIFO in front of the pair walker, 16 x 64 bit (stop time, newest history entry), in delay lines",
         "delay line, lump", add(srl(64, 16), lump(10, 10))),
        ("Pair walker for the cross-correlation", "lump", lump(80, 100)),
        ("Counters of stops skipped at a full stop FIFO and of walks cut short by the history, 2 x 32 bit",
         "adder", times(2, adder(32))),
        ("Rate counters: 4 channels and the gate time, 32 bit", "adder", times(5, adder(32))),
        ("Read-out multiplexer, 4:1 of 32 bit", "multiplexer", mux(4, 32)),
    ],
    "Snippet preview (P1)": [
        ("Delay line of the sample stream, 96 bit, 16 clocks", "delay line", srl(96, 16)),
        ("Snippet FIFO, 512 clocks x 96 bit (128 snippets of 4 clocks in one-channel mode)", "memory",
         bram(512, 96)),
        ("Tag FIFO of the snippets, 512 x 64 bit", "memory", bram(512, 64)),
        ("Selection: prescaler (16 bit), rate limiter (32 bit), masks", "adder, lump",
         add(adder(16), adder(32), lump(20, 20))),
        ("Counter of snippets dropped at a full snippet FIFO, 32 bit, into the heartbeats", "adder", adder(32)),
        ("Write control", "lump", lump(40, 40)),
        ("Read-out, 96 to 64 bit", "lump", lump(60, 100)),
    ],
    "Preview scope (from scripts_archive/preview_scope_budget.py, 16 k samples)": [
        ("Trigger, record of 16 k samples, decimation, read-out; counted there", "see that script",
         (1144, 1047, 0, 5.5)),
    ],
    "Edge map (P2)": [
        ("Delay line until x is known, 96 bit, 32 clocks", "delay line", srl(96, 32)),
        ("Window of 32 samples (4 clocks)", "register", reg(384)),
        ("Serialiser, 32:1 of 12 bit", "multiplexer", mux(32, 12)),
        ("Time bin from the sample index and x; level bin (v - V_low) x scale", "multiplier, lump",
         add(lump(10, 14), dsp(1))),
        ("Increment, 16 bit, saturation and forwarding", "adder, comparator, multiplexer",
         add(adder(16), lump(16, 0), comparator(14), mux(2, 16))),
        ("Memory, 128 x 128 cells x 16 bit", "memory", bram(16384, 16)),
        ("Event acceptance, clearing, read-out", "lump", lump(80, 80)),
    ],
}


def raw(name):
    return add(*[item[2] for item in BLOCKS[name]])


def round_up(v, step=50):
    return int(ceil(v / step) * step)


def allowed(part, count=1):
    """Block figure: LUTs and FFs times K_ALLOW, rounded up to 50; DSP and BRAM as counted."""
    lut, ff, d, b = times(count, part)
    return (round_up(K_ALLOW * lut), round_up(K_ALLOW * ff), d, b)


def histograms_raw():
    return add(times(3, raw("Histogram unit (one of three: two start-stop, one cross-correlation)")),
               raw("Histogram common parts"))


B = {
    "crossing detector": allowed(raw("Crossing detector (all channels, 8 samples per clock)")),
    "four interpolators": allowed(raw("Interpolator (one per lane)"), 4),
    "CFD front end": allowed(raw("CFD front end (optional; all channels, 8 samples per clock)")),
    "merger and time base": allowed(raw("Merger and time base")),
    "histograms": allowed(histograms_raw()),
    "snippet preview": allowed(raw("Snippet preview (P1)")),
    "edge map": allowed(raw("Edge map (P2)")),
    "preview scope": allowed(raw("Preview scope (from scripts_archive/preview_scope_budget.py, 16 k samples)")),
}

TAGGER = ["crossing detector", "four interpolators", "merger and time base", "histograms", "snippet preview"]
POINTS = {
    "T1: scope + 4-channel tagger + histograms + snippets": (SCOPE_PART, TAGGER),
    "T2: T1 + constant-fraction discriminators": (SCOPE_PART, TAGGER + ["CFD front end"]),
    "T3: T1 + edge map": (SCOPE_PART, TAGGER + ["edge map"]),
    "D1: dedicated tagger with CFD, histograms, snippets, edge map": (INFRASTRUCTURE,
                                                                       TAGGER + ["CFD front end", "edge map"]),
    "D2: D1 + a basic preview scope": (INFRASTRUCTURE, TAGGER + ["CFD front end", "edge map", "preview scope"]),
}


def total(base, names):
    return add(base, *[B[n] for n in names])


def verdict(p):
    m = max(p)
    return "fits" if m < 80 else ("tight" if m <= 100 * LIMIT else "over the limit")


def fmt(v):
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"


def print_items():
    for name, items in BLOCKS.items():
        print(f"\n{name}")
        print("| Item | Rule | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
        print("|---|---|---|---|---|---|")
        for desc, rule, part in items:
            print(f"| {desc} | {rule} | " + " | ".join(fmt(v) for v in part) + " |")
        s = raw(name)
        print(f"| Sum of the items | | " + " | ".join(fmt(v) for v in s) + " |")


def print_blocks():
    print("\nBlock figures (items x K_ALLOW for LUTs and FFs, rounded up to 50):")
    print("| Block | Sum of the items (LUT, FF) | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
    print("|---|---|---|---|---|---|")
    raws = {
        "crossing detector": raw("Crossing detector (all channels, 8 samples per clock)"),
        "four interpolators": times(4, raw("Interpolator (one per lane)")),
        "CFD front end": raw("CFD front end (optional; all channels, 8 samples per clock)"),
        "merger and time base": raw("Merger and time base"),
        "histograms": histograms_raw(),
        "snippet preview": raw("Snippet preview (P1)"),
        "edge map": raw("Edge map (P2)"),
        "preview scope": raw("Preview scope (from scripts_archive/preview_scope_budget.py, 16 k samples)"),
    }
    for k, v in B.items():
        r = raws[k]
        print(f"| {k} | {fmt(r[0])}, {fmt(r[1])} | " + " | ".join(fmt(x) for x in v) + " |")


def print_points():
    keys = list(DEVICE)
    print("\n| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |")
    print("|---|---|---|---|---|---|")
    pct = {}
    for name, (base, names) in POINTS.items():
        t = np.array(total(base, names), dtype=float)
        t[3] = ceil(t[3])
        p = 100 * t / np.array([DEVICE[k] for k in keys])
        pct[name] = p
        cells = [f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4)]
        print(f"| {name} | " + " | ".join(cells) + f" | {verdict(p)} |")
    return pct


def print_margins():
    t1 = total(SCOPE_PART, TAGGER)
    tagger_lut = sum(B[n][0] for n in TAGGER)
    print("\nMargins of T1 in LUTs:")
    print(f"  tagger blocks {tagger_lut:,} LUTs; T1 {t1[0]:,} LUTs = {100 * t1[0] / DEVICE['LUT']:.1f} %")
    for frac in (0.80, LIMIT):
        room = frac * DEVICE["LUT"] - t1[0]
        print(f"  room to {frac * 100:.0f} %: {room:,.0f} LUTs = {100 * room / tagger_lut:.0f} % of the tagger blocks")
    worst = t1[0] + 0.3 * tagger_lut + 0.3 * SCOPE_PART_ESTIMATED_LUT
    print(f"  tagger +30 % and the scope part's estimated {SCOPE_PART_ESTIMATED_LUT:,} LUTs +30 %: "
          f"{worst:,.0f} LUTs = {100 * worst / DEVICE['LUT']:.1f} %")
    for name, extra in (("tagger +30 % only", 0.3 * tagger_lut),
                        ("scope estimates +30 % only", 0.3 * SCOPE_PART_ESTIMATED_LUT)):
        print(f"  {name}: {t1[0] + extra:,.0f} LUTs = {100 * (t1[0] + extra) / DEVICE['LUT']:.1f} %")
    t3 = total(SCOPE_PART, TAGGER + ["edge map"])
    print(f"  T3 block RAM {ceil(t3[3])} of 95; with 2,048-bin histograms "
          f"{ceil(t3[3]) - 6} ({100 * (ceil(t3[3]) - 6) / 95:.0f} %); with a 128 x 64 map {ceil(t3[3]) - 4}")


def rates():
    print("\nDetection capacity, one crossing per lane and clock (lane = two sample intervals):")
    for m, ts in ((1, 0.8e-9), (2, 1.6e-9), (4, 3.2e-9)):
        lanes = 4 // m
        print(f"  {m} channel(s): T_s = {ts * 1e9:.1f} ns, {lanes} lane(s) per channel, "
              f"{lanes * F_CLK / 1e6:.2f} M events/s per channel, resolving time 2 T_s = {2 * ts * 1e9:.1f} ns")
    print("\nPoisson events at rate R on one channel, fraction lost inside a lane, 1 - (1 - e^-l)/l with l = 2 R T_s:")
    for m, ts in ((1, 0.8e-9), (4, 3.2e-9)):
        for r in (1e5, 1e6, 1e7, 5e7):
            lam = 2 * r * ts
            lost = 1 - (1 - np.exp(-lam)) / lam
            print(f"  {m} ch, R = {r:.0e}/s: lambda = {lam:.4f}, lost {100 * lost:.3f} % (approx. R T_s = "
                  f"{100 * r * ts:.3f} %)")
    print("\nOutput chain, 8 B per tag:")
    print(f"  merger: one tag per clock, {F_CLK / 1e6:.2f} M tags/s")
    for name, bps in (("PCIe Gen2 x2, 575 MiB/s measured", 575 * 2 ** 20),
                      ("PCIe Gen2 x4, 752 MiB/s measured", 752 * 2 ** 20),
                      ("front USB-A to a stick, 35 MB/s if USB 2", 35e6),
                      ("rear USB device port, 14.4 MB/s measured", 14.4e6),
                      ("Ethernet, 11.7 MB/s measured", 11.7e6)):
        print(f"  {name}: {bps / 8 / 1e6:.2f} M tags/s")
    for gib in (1, 2):
        n = gib * 2 ** 30 / 8
        print(f"  host RAM ring buffer of {gib} GiB: {n / 1e6:.0f} M tags = {n / (575 * 2 ** 20 / 8):.2f} s at the x2 "
              f"rate, {n / 1e6:.0f} s at 1 M tags/s")
    fifo, elastic = 4 * 512 + 1024, 1024
    drain = 575 * 2 ** 20 / 8
    print(f"  FPGA FIFOs: {fifo} tags in all; the merger never stalls, so the elastic FIFO's {elastic} take up a burst "
          f"above the link rate: drained at {drain / 1e6:.1f} M tags/s by the x2 DMA, filled in "
          f"{elastic / (F_CLK - drain) * 1e6:.1f} us at the merger's rate")
    for blocks, ch in ((4, 1), (8, 2), (16, 4)):
        size = blocks * 8 * 2 + 8
        print(f"  snippet in {ch}-channel mode: {blocks} clocks x 8 samples x 2 B + 8 B tag = {size} B; "
              f"at 1e4/s {size * 1e4 / 1e6:.2f} MB/s")
    t_lsb = 6.4e-9 / 32768
    print(f"  time unit T_clk/32768 = {t_lsb * 1e12:.4f} ps; a 58-bit field rolls over after "
          f"{2 ** 58 * t_lsb / 3600:.1f} h")
    for w in (32, 8):
        print(f"  edge map, {w} updates per event, one port: {F_CLK / w / 1e6:.2f} M events/s")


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


def draw(pct):
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.3
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    x = np.arange(4)
    n = len(pct)
    w = 0.8 / n
    colors = [COLORS["primary"], COLORS["purple_accent"], COLORS["cool_accent"], COLORS["warm_accent"],
              "#3F7F82"]
    for j, (name, p) in enumerate(pct.items()):
        ax.bar(x + (j - (n - 1) / 2) * w, p, width=w, color=colors[j], label=name.split(":")[0])
    ax.axhline(100 * LIMIT, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax.axhline(100, color=COLORS["text"], linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(["LUTs", "Flip-flops", "DSP48E1", "BRAM36"])
    ax.set_ylabel("Share of the XC7Z015 (%)")
    ax.set_ylim(0, 110)
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [
        "T1: scope, tagger, histograms,",
        "snippet preview",
        "T2: T1 with CFD",
        "T3: T1 with edge map",
        "D1: dedicated image, all blocks",
        "D2: D1 with a basic preview scope",
        "Dashed: 85 % practical limit",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "tt_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


def main():
    print_items()
    print_blocks()
    pct = print_points()
    print_margins()
    rates()
    draw(pct)


if __name__ == "__main__":
    main()
