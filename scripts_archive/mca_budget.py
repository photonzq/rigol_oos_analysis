"""Resource budget of the pulse-height analyzer (MCA) of MCA_implementation_plan.md on the DHO's XC7Z015, and its
budget figure.

Counts every block item by item with the counting rules of Time_tagging_implementation_plan.md, Eqs. (22)-(25), as
implemented in dhr_budget.py: n LUTs and n flip-flops for an n-bit adder, counter or accumulator; n LUTs and one
flip-flop for an n-bit comparator; w * ceil(m/4) LUTs for an m:1 multiplexer of w bits; w LUTs for a delay line up
to 32 deep; one DSP48E1 per product up to 25 x 18; the fewest RAMB36 for a memory; a stated lump for control. LUTs
and flip-flops of each block are multiplied by 1.5 and rounded up to 50; DSP slices and block RAM are not.

Fixed figures from the other plans: the infrastructure of a dedicated image (18,818 LUTs, 31 BRAM36) and the scope
part (29,382 LUTs, 45 BRAM36) from dhr_budget.py; the stream formatter and the DAC output stage from dhr_budget.py;
the time tagger's blocks from tt_budget.py; the preview scope with 1,024 samples per channel from
preview_scope_budget.py. The MCPHA chain is counted with the parameters of Demin's design (red-pitaya-notes 71c3402a,
projects/mcpha/block_design.tcl: CIC of 6 stages, rate 4-8192, 33-tap FIR; 4096 x 32-bit histograms). Nothing here is
a synthesis result.

Usage: python mca_budget.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import dhr_budget as dhr
import preview_scope_budget as pv

add, times, adder, comparator, mux, reg, srl, dsp, bram, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator,
                                                                 dhr.mux, dhr.reg, dhr.srl, dhr.dsp, dhr.bram, dhr.lump)
DEVICE = dhr.DEVICE
LIMIT = dhr.LIMIT

FONT_SIZE = 8.0
COLORS = dhr.COLORS


def items_front():
    """One sample per clock per channel in every mode: the 8, 4 or 2 samples a channel has in a clock are summed."""
    return [
        ("Cascade sum of the clock's 8 samples, 7 adders of 16 bit", times(7, adder(16))),
        ("Mode selection per output (one, two or four channels), 4 x 3:1 of 16 bit", times(4, mux(3, 16))),
        ("Output registers, 4 x 16 bit", reg(64)),
    ]


def items_trapezoid_channel(hist_bins):
    """Design B: one channel of the pole-zero corrected trapezoid, its analysis and its outputs."""
    return [
        ("Pole-zero correction u = x - b x[n-1]: product and subtractor (24 bit)", add(dsp(1), adder(24))),
        ("Running sum C of u, the step (32 bit, modular)", adder(32)),
        ("Second boxcar on the slow path, D = 1 to 16: accumulator (24 bit), counter (4 bit), output "
         "register", add(adder(24), adder(4), reg(24))),
        ("Running sum A of C (32 bit, modular)", adder(32)),
        ("Delay of A by k, up to 1024 samples (6.6 us), 1024 x 32 bit", bram(1024, 32)),
        ("Moving sum S = A - A[n-k] (32 bit)", adder(32)),
        ("Delay of S by k + m, up to 1024 samples, 1024 x 32 bit", bram(1024, 32)),
        ("Trapezoid T = S - S[n-k-m] (32 bit)", adder(32)),
        ("Delay read and write addresses (2 x 10 bit) and their offsets", add(times(2, adder(10)), reg(20))),
        ("Fast filter for the trigger and pile-up: a short trapezoid in delay lines up to 32 deep",
         add(times(2, srl(24, 32)), times(2, adder(24)), comparator(24))),
        ("Flat-top timing: counter (16 bit) and two comparisons", add(adder(16), times(2, comparator(16)))),
        ("Pile-up inspector: counter (16 bit) and two comparisons", add(adder(16), times(2, comparator(16)))),
        ("Baseline restorer: running mean of baseline samples (40 bit) and its subtraction (32 bit)",
         add(adder(40), adder(32))),
        ("Gain trim (one product) and offset (24 bit), bin selection 4:1 of 14 bit",
         add(dsp(1), adder(24), mux(4, 14))),
        ("Histogram engine: address (14 bit), increment (32 bit), saturation test, state", add(
            reg(14), adder(32), comparator(32), lump(30, 40))),
        (f"Histogram memory, {hist_bins} x 32 bit", bram(hist_bins, 32) if hist_bins else (0, 0, 0, 0.0)),
        ("Timers: real, live and dead time (3 x 48 bit) and a preset comparison", add(
            times(3, adder(48)), comparator(48))),
        ("List-mode record: 64-bit word (time, height, flags) and its FIFO, 512 x 64 bit",
         add(reg(64), mux(2, 64), bram(512, 64))),
        ("Control and status registers", lump(150, 200)),
    ]


def items_mcpha_channel(hist_bins=4096):
    """Design A: one channel of Demin's MCPHA chain, with his parameters."""
    w = 16 + 6 * 13  # CIC bit growth for 6 stages and rates up to 8192
    return [
        (f"CIC, 6 integrators of {w} bit at the input rate", times(6, adder(w))),
        (f"CIC, 6 combs of {w} bit and their delay registers", add(times(6, adder(w)), times(6, reg(w)))),
        ("CIC output scaling for the programmable rate, 16:1 of 16 bit", mux(16, 16)),
        ("FIR, 33 symmetric taps time-shared over at least 4 clocks: products, data in delay lines, accumulator",
         add(dsp(5), times(2, srl(16, 32)), adder(40), lump(40, 60))),
        ("Pulse-height analyzer: two samples, minimum, comparisons, hold-off counter", add(
            times(3, reg(16)), times(4, comparator(16)), adder(16), adder(16))),
        ("Histogram engine: address (14 bit), increment (32 bit), saturation test, state", add(
            reg(14), adder(32), comparator(32), lump(30, 40))),
        (f"Histogram memory, {hist_bins} x 32 bit", bram(hist_bins, 32)),
        ("Timer: 64-bit counter and its preset comparison; validator", add(adder(64), comparator(64), lump(5, 0))),
        ("Control and status registers", lump(100, 150)),
    ]


def items_pulser():
    """A test-pulse generator on the S models' DAC, after MCPHA's: Poisson intervals, a drawn amplitude, two IIRs."""
    return [
        ("Interval generator: LFSR and exponential draw by table (4096 x 18 bit)", add(lump(64, 64),
                                                                                    bram(4096, 18))),
        ("Amplitude draw by table, 4096 x 16 bit (any spectrum shape)", bram(4096, 16)),
        ("Interval counter (32 bit) and its comparison", add(adder(32), comparator(32))),
        ("Two first-order IIR filters (rise, decay): products and adders (32 bit)", add(dsp(2), times(2, adder(32)))),
        ("Control registers", lump(60, 100)),
    ]


def items_snapshot():
    """P3 of the MCA plan's Section 6: a pulse snapshot instead of the basic preview scope. A ring of 512 clocks x
    64 bits (one 16-bit word per channel and clock) in one BRAM36 shaped 512 x 72, fed from the front, the slow path or
    the trapezoid's 16 most significant bits, stopped a set number of clocks after the MCA's own trigger on a chosen
    channel or after a timeout, and read by the host through the DMA as one more packet type."""
    return [
        ("Record, 512 clocks x 64 bits, one BRAM36 as 512 x 72", bram(512, 64)),
        ("Source per channel: the front, the slow path or the trapezoid, 3:1 of 64 bits", mux(3, 64)),
        ("Write address (9 bit), post-trigger counter (9 bit) and its comparison, arm and done",
         add(adder(9), adder(9), comparator(9), lump(4, 4))),
        ("Trigger: the MCA's own trigger bit of one of four channels, 4:1 of 1 bit", mux(4, 1)),
        ("Auto timeout, so that a record comes without a pulse: counter (24 bit) and its comparison",
         add(adder(24), comparator(24))),
        ("Read-out into the DMA: read address (9 bit) and 64-bit output register", add(adder(9), reg(64))),
        ("Host registers, 2 x 32 bits with read-back", lump(32, 96)),
    ]


def items_snapshot_stream():
    """V2 of the MCA plan's Section 6 ("Persistence in the preview"), added to P3: the record re-arms itself and
    streams every snapshot, with a second buffer so that one is written while the other is read."""
    return [
        ("Second buffer, 512 x 64 bits, one BRAM36 as 512 x 72", bram(512, 64)),
        ("Buffer select, swap and automatic re-arm", lump(6, 4)),
        ("Packing of one channel, four 16-bit samples to a 64-bit word, 4:1 of 16 bits", mux(4, 16)),
        ("Least interval between snapshots, set by the host: counter (24 bit) and its comparison",
         add(adder(24), comparator(24))),
        ("Snapshot sequence number (16 bit), for loss counting on the host", adder(16)),
    ]


def items_hitmap():
    """V3 of the MCA plan's Section 6: a hit map in block RAM, 512 columns x 128 rows of 9-bit cells (the 4K x 9 shape
    of the RTSA plan's maps), one deposit per clock through a three-stage read-modify-write pipeline, read and cleared
    by a sweep that the host starts once per display frame."""
    return [
        ("Map, 512 x 128 cells of 9 bits, in the 4K x 9 shape", bram(65536, 9)),
        ("Row from the sample: offset and scale (one product, 16 bit)", add(dsp(1), adder(16))),
        ("Column counter (9 bit)", adder(9)),
        ("Read-modify-write: saturating increment (9 bit) and three stages of address and data registers",
         add(adder(9), comparator(9), reg(3 * (16 + 9)))),
        ("Hazards across the three stages: two address comparisons (16 bit) and forwarding, 3:1 of 9 bit",
         add(times(2, comparator(16)), mux(3, 9))),
        ("Bank select on read, 16:1 of 9 bit", mux(16, 9)),
        ("Read-and-clear sweep: address counter (16 bit) and 2:1 address selection", add(adder(16), mux(2, 16))),
        ("Read-out into the DMA, seven 9-bit cells to a 64-bit word", lump(50, 64)),
        ("Host registers", lump(60, 100)),
    ]


def raw(items):
    return add(*[p for _, p in items])


B = {
    "front, all channels": dhr.allowed(raw(items_front())),
    "trapezoid channel, 4k bins": dhr.allowed(raw(items_trapezoid_channel(4096))),
    "trapezoid channel, 16k bins": dhr.allowed(raw(items_trapezoid_channel(16384))),
    "trapezoid channel, list mode only": dhr.allowed(raw(items_trapezoid_channel(0))),
    "MCPHA channel, 4k bins": dhr.allowed(raw(items_mcpha_channel(4096))),
    "pulser": dhr.allowed(raw(items_pulser())),
    "DAC output stage": dhr.B["DAC output stage"],
    "stream formatter": dhr.B["stream formatter"],
    "preview scope, 1k per channel": dhr.allowed(raw(pv.preview_items(512))),
    "pulse snapshot": dhr.allowed(raw(items_snapshot())),
    "snapshot streaming (V2)": dhr.allowed(raw(items_snapshot_stream())),
    "hit map (V3)": dhr.allowed(raw(items_hitmap())),
}

SHELL = dhr.INFRASTRUCTURE
POINTS = {
    "M1: 4 channels, trapezoid, 4k bins, list mode, pulser": (
        SHELL, [("pulse snapshot", 1), ("front, all channels", 1), ("trapezoid channel, 4k bins", 4),
                ("stream formatter", 1), ("pulser", 1), ("DAC output stage", 1)]),
    "M2: 4 channels, 16k bins": (
        SHELL, [("pulse snapshot", 1), ("front, all channels", 1), ("trapezoid channel, 16k bins", 4),
                ("stream formatter", 1), ("pulser", 1), ("DAC output stage", 1)]),
    "M3: 2 channels, 16k bins": (
        SHELL, [("pulse snapshot", 1), ("front, all channels", 1), ("trapezoid channel, 16k bins", 2),
                ("stream formatter", 1), ("pulser", 1), ("DAC output stage", 1)]),
    "M4: beside the scope, 2 channels, 4k bins": (
        dhr.SCOPE_PART, [("front, all channels", 1), ("trapezoid channel, 4k bins", 2), ("stream formatter", 1)]),
    "M5: with the time tagger, 4 channels, list mode": (
        dhr.add(SHELL, dhr.TAGGER), [("pulse snapshot", 1), ("front, all channels", 1),
                                     ("trapezoid channel, list mode only", 4), ("stream formatter", 1)]),
    "A1: MCPHA's chain, 4 channels, 4k bins": (
        SHELL, [("pulse snapshot", 1), ("front, all channels", 1), ("MCPHA channel, 4k bins", 4),
                ("stream formatter", 1)]),
}


def total(base, items):
    return add(base, *[times(n, B[k]) for k, n in items])


def shares(p):
    return [100 * p[0] / DEVICE["LUT"], 100 * p[1] / DEVICE["FF"], 100 * p[2] / DEVICE["DSP"],
            100 * p[3] / DEVICE["BRAM36"]]


def verdict(s):
    m = max(s)
    return "fits" if m < 80 else ("tight" if m <= 100 * LIMIT else "over the limit")


def print_items(title, items):
    r = raw(items)
    a = dhr.allowed(r)
    print(f"\n{title} (raw LUT, FF, DSP, BRAM36):")
    for d, p in items:
        print(f"  {d}: {p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f}, {p[3]:g}")
    print(f"  sum: {r[0]:.0f}, {r[1]:.0f}, {r[2]:.0f}, {r[3]:g}; with the allowance: {a[0]}, {a[1]}, {a[2]}, {a[3]:g}")


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    print(f"CHECK {name}: value {value:.6g}, reference {reference:.6g}, error {err:+.3g}, tolerance {tol:.3g} -> "
          f"{'pass' if ok else 'FAIL'}")
    return ok


def main():
    print_items("Front, all channels", items_front())
    print_items("Trapezoid channel with 4096 bins", items_trapezoid_channel(4096))
    print_items("MCPHA channel with 4096 bins", items_mcpha_channel(4096))
    print_items("Pulser", items_pulser())
    print_items("Preview scope, 1k samples per channel", pv.preview_items(512))
    print_items("Pulse snapshot (P3)", items_snapshot())
    print_items("Snapshot streaming (V2), added to P3", items_snapshot_stream())
    print_items("Hit map (V3)", items_hitmap())
    print("\nBlocks with the allowance (LUT, FF, DSP, BRAM36):")
    for k, v in B.items():
        print(f"  {k}: {v[0]:,}, {v[1]:,}, {v[2]}, {v[3]:g}")
    print("\n| Design point | LUTs | FFs | DSP48E1 | BRAM36 | Largest share | Verdict |")
    print("|---|---|---|---|---|---|---|")
    pct = {}
    for name, (base, items) in POINTS.items():
        p = total(base, items)
        s = shares(p)
        pct[name] = s
        print(f"| {name} | {p[0]:,.0f} ({s[0]:.0f} %) | {p[1]:,.0f} ({s[1]:.0f} %) | {p[2]:.0f} ({s[2]:.0f} %) | "
              f"{p[3]:g} ({s[3]:.0f} %) | {max(s):.0f} % | {verdict(s)} |")
    ok = [check("M1 LUTs against a hand sum of its blocks", total(*POINTS["M1: 4 channels, trapezoid, 4k bins, list "
                                                                         "mode, pulser"])[0],
                SHELL[0] + B["pulse snapshot"][0] + B["front, all channels"][0]
                + 4 * B["trapezoid channel, 4k bins"][0] + B["stream formatter"][0] + B["pulser"][0]
                + B["DAC output stage"][0], 0.5),
          check("16k x 32-bit histogram in BRAM36 primitives", bram(16384, 32)[3], 16.0, 0.0),
          check("pulse snapshot, raw LUTs against the hand sum of Section 6 (64 + 31 + 1 + 48 + 9 + 32)",
                raw(items_snapshot())[0], 185.0, 0.0),
          check("LUTs the pulse snapshot saves against the basic preview of 512 clocks",
                B["preview scope, 1k per channel"][0] - B["pulse snapshot"][0], 1450.0, 0.0)]
    print("\nOptions of 'Persistence in the preview', beside the design points (which count P3 alone):")
    for name, (base, items) in POINTS.items():
        if not name.startswith(("M1", "M5")):
            continue
        p = total(base, items)
        p2 = add(p, B["snapshot streaming (V2)"])
        s2 = shares(p2)
        print(f"  {name.split(':')[0]} with V2: {p2[0]:,.0f} LUT ({s2[0]:.1f} %), {p2[3]:g} BRAM36 ({s2[3]:.1f} %), "
              f"{verdict(s2)}")
    m1_list = total(SHELL, [("pulse snapshot", 1), ("snapshot streaming (V2)", 1), ("hit map (V3)", 1),
                            ("front, all channels", 1), ("trapezoid channel, list mode only", 4),
                            ("stream formatter", 1), ("pulser", 1), ("DAC output stage", 1)])
    s3 = shares(m1_list)
    print(f"  M1 in list mode with V2 and V3: {m1_list[0]:,.0f} LUT ({s3[0]:.1f} %), {m1_list[2]:.0f} DSP, "
          f"{m1_list[3]:g} BRAM36 ({s3[3]:.1f} %), {verdict(s3)}")
    m1 = total(*POINTS["M1: 4 channels, trapezoid, 4k bins, list mode, pulser"])
    m1_map = add(m1, B["snapshot streaming (V2)"], B["hit map (V3)"])
    s4 = shares(m1_map)
    print(f"  M1 with its 4k histograms and V2 and V3: {m1_map[3]:g} BRAM36 ({s4[3]:.1f} %), {verdict(s4)}")
    ok.append(check("hit map in BRAM36 primitives, 512 x 128 x 9 bit in the 4K x 9 shape", B["hit map (V3)"][3],
                    16.0, 0.0))
    print(f"\n{sum(ok)} of {len(ok)} checks pass")
    draw(pct)


def configure_plot_style():
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "axes.edgecolor": "#000000",
        "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"], "xtick.color": "#000000",
        "ytick.color": "#000000", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
        "font.size": FONT_SIZE, "axes.labelsize": FONT_SIZE, "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE, "axes.linewidth": 0.8, "xtick.top": True,
        "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False,
        "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm", "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.facecolor": "white", "savefig.bbox": "tight",
    })


def draw(pct):
    configure_plot_style()
    fig = plt.figure(figsize=(4.6 + 2.0, 3.0), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[4.6, 2.0])
    notes_ax.axis("off")
    names = list(pct)
    y = np.arange(len(names))[::-1]
    h = 0.2
    kinds = [("LUTs", 0, COLORS["primary"]), ("Flip-flops", 1, COLORS["cool_accent"]),
             ("DSP48E1", 2, COLORS["purple_accent"]), ("BRAM36", 3, COLORS["warm_accent"])]
    for j, (lbl, i, c) in enumerate(kinds):
        ax.barh(y + (1.5 - j) * h, [pct[n][i] for n in names], height=h, color=c, label=lbl)
    ax.axvline(80, color=COLORS["neutral"], lw=1.0, ls=(0, (5, 2)))
    ax.axvline(85, color=COLORS["warm_accent"], lw=1.0, ls=(0, (5, 2)))
    ax.set_yticks(y)
    ax.set_yticklabels([n.split(":")[0] for n in names])
    ax.set_xlim(0, 130)
    ax.set_xlabel("Share of the XC7Z015 (%)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    lines = ["Dashed lines: 80 % (tight)", "and 85 % (over the limit)"] + \
        [f"{n.split(':')[0]}: {n.split(':', 1)[1].strip()}" for n in names]
    wrapped = []
    for ln in lines:
        while len(ln) > 34:
            cut = ln.rfind(" ", 0, 34)
            wrapped.append(ln[:cut])
            ln = "   " + ln[cut + 1:]
        wrapped.append(ln)
    notes_ax.annotate("\n".join(wrapped), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "mca_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
