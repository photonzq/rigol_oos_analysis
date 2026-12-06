"""Pulse-shape methods beyond the trapezoid for the MCA of MCA_implementation_plan.md, one channel at 1.25 GSa/s:
where a template fit runs best. Three ways are counted with the rules of dhr_budget.py (Eqs. 16-19 of the DDC plan;
LUTs and flip-flops x 1.5, rounded up to 50) and set against each other:
- a template filter at every sample (a streaming FIR): one DSP48E1 per tap and output, eight outputs per clock;
- snippets of raw samples to the host, which fits there: bytes per pulse, link rate and multiply-adds per second;
- a triggered dot-product engine: a ring buffer of the raw samples, a queue of pulse times, K weight vectors that the
  host loads, and one cascade of eight DSP48E1 per vector that sums the eight products of a clock; it evaluates the
  vectors only around each pulse, L/8 clocks for L taps, and sends a few numbers per pulse;
plus long weight vectors in block RAM for a noise-weighted energy filter, and one channel's design point, built from
mca_budget.py's shell and blocks with the clip monitor and the clipped-pulse logic of clip_monitor_budget.py.
Checks print value, reference, error and tolerance.

Usage: python mca_shape_engine.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clip_monitor_budget as cm  # noqa: E402
import dhr_budget as dhr  # noqa: E402
import mca_budget as mb  # noqa: E402

F_CLK, LANES, W_SAMPLE, W_WEIGHT, W_ACC = 156.25e6, 8, 12, 18, 48
K = 4            # weight vectors: template, its time derivative, tail gate, total gate
L_SHORT = 512    # taps of a short vector, 409.6 ns at 1.25 GSa/s, in LUT RAM (64 deep per bank)
L_LONG = 4096    # taps of a long vector, 3.28 us, in block RAM (512 deep per bank)
RING = 512       # clocks of raw samples in the ring buffer, 3.28 us


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:72s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def engine_items(k=K, long_vectors=0, chi2=True):
    banks = LANES
    items = [
        ("Ring buffer of the raw samples, 512 clocks x 96 bit", dhr.bram(RING, LANES * W_SAMPLE)),
        ("Its write and read addresses, 9 bit", dhr.times(2, dhr.adder(9))),
        ("Queue of pulse times, 16 x 32 bit in shift registers", dhr.srl(32, 16)),
        ("Lane alignment: the window may start at any of the 8 samples of a clock", dhr.times(LANES,
                                                                                          dhr.mux(LANES, W_SAMPLE))),
        (f"Weight memory, {k - long_vectors} short vectors x 8 banks x 18 bit, 64 deep, LUT RAM",
         dhr.lump((k - long_vectors) * banks * W_WEIGHT, 0)),
        (f"Products, {k} vectors x 8 DSP48E1 in a cascade that sums the clock's 8 products", dhr.dsp(k * LANES)),
        (f"Accumulators over the window, {k} x 48 bit", dhr.times(k, dhr.adder(W_ACC))),
        ("Weight address and window counters, sequencer", dhr.add(dhr.adder(6), dhr.adder(10), dhr.lump(100, 100))),
        ("Results into the list-mode record: two more 64-bit words", dhr.add(dhr.mux(k, 32), dhr.reg(128))),
        ("Host registers for loading the weights: address, data, control", dhr.add(dhr.reg(64), dhr.lump(32, 0))),
    ]
    if long_vectors:
        items.append((f"Weight memory, {long_vectors} long vector(s) x 8 banks x 18 bit, 512 deep, block RAM",
                      dhr.times(long_vectors * banks, dhr.bram(L_LONG // banks, W_WEIGHT))))
    if chi2:
        items.append(("Sum of squares for the fit's residual: 8 DSP48E1 and a 48-bit accumulator",
                      dhr.add(dhr.dsp(LANES), dhr.adder(W_ACC))))
    return items


def max_tracker_items():
    """The largest sample of the window and its position, for the Pixie-500 Express's M and A = M - B: a tree of seven
    comparisons over a clock's eight samples, a running maximum over the window, and the position as clock count and
    lane."""
    return [
        ("Maximum of a clock's 8 samples: 7 comparisons and 7 selections of 12 bit, with the 3-bit lane",
         dhr.times(7, dhr.add(dhr.comparator(W_SAMPLE), dhr.mux(2, W_SAMPLE + 3)))),
        ("Running maximum over the window: comparison, selection, register (12 bit + 9-bit position)",
         dhr.add(dhr.comparator(W_SAMPLE), dhr.mux(2, W_SAMPLE + 9), dhr.reg(W_SAMPLE + 9))),
        ("Into the list-mode record: one more 32-bit field", dhr.reg(32)),
    ]


def gates_in_adders_items(n_gates=3):
    """The same window read as the engine, but n gates of ones summed in adder trees instead of DSP cascades: per gate
    a mask of the eight samples at the gate's first and last clock, a tree of seven adders and a 32-bit accumulator."""
    items = engine_items()[:4]                     # ring, addresses, queue, lane alignment
    per_gate = dhr.add(dhr.lump(LANES * W_SAMPLE, 0),                                  # masks
                       dhr.times(4, dhr.adder(W_SAMPLE + 1)), dhr.times(2, dhr.adder(W_SAMPLE + 2)),
                       dhr.adder(W_SAMPLE + 3),                                         # adder tree
                       dhr.adder(32),                                                   # accumulator
                       dhr.times(2, dhr.comparator(7)), dhr.lump(2 * LANES, 0))         # gate edges, thermometers
    items += [(f"{n_gates} gates: masks, adder trees of 7 adders, 32-bit accumulators, edge logic",
               dhr.times(n_gates, per_gate)),
              ("Sequencer, results into the record, host registers",
               dhr.add(dhr.adder(6), dhr.adder(10), dhr.lump(100, 100), dhr.mux(n_gates, 32), dhr.reg(128),
                       dhr.reg(64), dhr.lump(32, 0)))]
    return items


def risetime_items():
    """The rise time of the integrated pulse, the quantity of the Ortec 552 and the classic zero-crossing modules, as a
    second pass over the engine's window: the total charge comes from the engine's first pass; the second pass
    re-reads the window, subtracts the baseline, forms the running sum within each clock and across clocks, and finds
    the first samples where it passes two fractions of the total, latching the neighbouring sums for an interpolation
    on the host."""
    return [
        ("Baseline subtraction on the eight samples of a clock, 8 adders of 13 bit", dhr.times(LANES, dhr.adder(13))),
        ("Running sum within the clock, 7 adders of 24 bit, and across clocks, 32 bit",
         dhr.add(dhr.times(7, dhr.adder(24)), dhr.adder(32))),
        ("Two thresholds, fractions of the total charge: 2 DSP48E1 and their registers",
         dhr.add(dhr.dsp(2), dhr.reg(64))),
        ("Comparisons of the eight running sums with each threshold, 2 x 8 of 32 bit",
         dhr.times(2 * LANES, dhr.comparator(32))),
        ("First crossing per threshold: priority encoders and flags", dhr.times(2, dhr.lump(16, 4))),
        ("Latches of the crossing clock, lane and the two neighbouring sums, per threshold",
         dhr.times(2, dhr.reg(32 + 32 + 12))),
        ("Second-pass sequencer and the record's extra word", dhr.add(dhr.lump(60, 60), dhr.mux(2, 64))),
    ]


def block(items):
    raw = dhr.add(*[p for _, p in items])
    return raw, dhr.allowed(raw)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("Triggered dot-product engine, one channel (raw LUT, FF, DSP, BRAM36):")
    for name, p in engine_items():
        print(f"  {p[0]:6.0f} {p[1]:6.0f} {p[2]:4.0f} {p[3]:5.1f}  {name}")
    raw, eng = block(engine_items())
    print(f"  sum raw {raw[0]:.0f} LUT, {raw[1]:.0f} FF -> {eng[0]} LUT, {eng[1]} FF, {eng[2]} DSP, {eng[3]} BRAM36")
    raw_l, eng_l = block(engine_items(long_vectors=1))
    print(f"  with one long vector (noise-weighted energy filter): {eng_l[0]} LUT, {eng_l[1]} FF, {eng_l[2]} DSP, "
          f"{eng_l[3]} BRAM36")

    # throughput: L/8 clocks per vector pass (all K vectors in parallel) plus a few clocks of overhead
    for taps in (256, L_SHORT, L_LONG):
        clocks = taps / LANES + 4
        print(f"  {taps} taps: {clocks:.0f} clocks per pulse -> at most {F_CLK / clocks / 1e6:.2f} M pulses/s")
    check("ring buffer, BRAM36 for 512 clocks x 96 bit (72 + 24 bit wide)", dhr.bram(RING, 96)[3], 1.5, 0)

    print("\nCharge comparison as on the Pixie-500 Express, with the engine:")
    raw_m, mt = block(max_tracker_items())
    print(f"  max tracker for M (and A = M - B): raw {raw_m[0]:.0f} LUT, {raw_m[1]:.0f} FF -> {mt[0]} LUT, {mt[1]} FF")
    eng_m = dhr.add(eng, mt)
    print(f"  engine with the max tracker: {eng_m[0]} LUT, {eng_m[1]} FF, {eng_m[2]} DSP, {eng_m[3]} BRAM36")
    raw_g, gates = block(gates_in_adders_items(3))
    print(f"  three gates of ones in adder trees instead (no DSP, no template fits): raw {raw_g[0]:.0f} LUT -> "
          f"{gates[0]} LUT, {gates[1]} FF, {gates[2]} DSP, {gates[3]} BRAM36; with the max tracker "
          f"{gates[0] + mt[0]} LUT")
    check("LUTs that adder-tree gates save against the engine, as a fraction of the engine", (eng[0] - gates[0]) / eng[0],
          0.05, 0.03)

    raw_r, rt = block(risetime_items())
    print(f"\nRise time of the integrated pulse, a second pass over the window: raw {raw_r[0]:.0f} LUT, "
          f"{raw_r[1]:.0f} FF -> {rt[0]} LUT, {rt[1]} FF, {rt[2]} DSP, {rt[3]} BRAM36")
    for taps in (256, L_SHORT):
        clocks = 2 * (taps / LANES + 4)
        print(f"  {taps} taps, two passes: {clocks:.0f} clocks per pulse -> at most {F_CLK / clocks / 1e6:.2f} M pulses/s")

    print("\nA template filter at every sample, the same K vectors:")
    for taps, step in ((L_SHORT, 0.8), (16, 0.8)):
        print(f"  {taps} taps at {step} ns: {K * LANES * taps} DSP48E1 (the device has 160)")
    print(f"  the engine: {K * LANES} DSP48E1 (+{LANES} for the residual), whatever the template length")

    print("\nSnippets to the host, 16-bit samples and an 8-byte tag:")
    for taps in (256, L_SHORT):
        b = 2 * taps + 8
        print(f"  {taps} samples: {b} B per pulse; " +
              ", ".join(f"{b * r / 1e6:.1f} MB/s and {K * taps * r / 1e9:.2f} GMAC/s at {r:.0e}/s"
                        for r in (1e4, 1e5, 1e6)))
    out = 2 * 8
    print(f"  the engine sends {out} B more per pulse in list mode: {out * 1e5 / 1e6:.1f} MB/s at 1e5/s, "
          f"{out * 1e6 / 1e6:.0f} MB/s at 1e6/s")
    check("data reduction, 256-sample snippet against the engine's two words", (2 * 256 + 8) / out, 32.5, 0)

    # one channel: mca_budget's M1 blocks with one trapezoid channel, the clip monitor and one channel's clip logic
    base_items = [("pulse snapshot", 1), ("front, all channels", 1), ("trapezoid channel, 4k bins", 1),
                  ("stream formatter", 1), ("pulser", 1), ("DAC output stage", 1)]
    one = mb.total(mb.SHELL, base_items)
    monitor = cm.block(cm.flags_and_counters() + cm.peaks() +
                       cm.readback(1 + cm.CHANNELS + 4 + 1 + (2 * cm.LANES * cm.PEAK_BITS + 31) // 32))[1]
    clip1 = dhr.allowed(dhr.add(*[p for _, p in cm.mca_clip_items(1)]))
    one = dhr.add(one, monitor, clip1)
    with_engine = dhr.add(one, eng)
    for name, p in (("one channel, design B, list mode, snapshot, pulser, monitor", one),
                    ("the same with the engine", with_engine)):
        s = mb.shares(p)
        print(f"  {name}: {p[0]:,.0f} LUT ({s[0]:.1f} %), {p[1]:,.0f} FF ({s[1]:.1f} %), {p[2]:.0f} DSP "
              f"({s[2]:.1f} %), {p[3]:.1f} BRAM36 ({s[3]:.1f} %); {mb.verdict(s)}")
    s = mb.shares(dhr.add(with_engine, mt))
    p = dhr.add(with_engine, mt)
    print(f"  the same with the engine and the max tracker: {p[0]:,.0f} LUT ({s[0]:.1f} %), {p[2]:.0f} DSP "
          f"({s[2]:.1f} %), {p[3]:.1f} BRAM36 ({s[3]:.1f} %); {mb.verdict(s)}")
    p = dhr.add(with_engine, mt, rt)
    s = mb.shares(p)
    print(f"  the same with the rise time of the integrated pulse as well: {p[0]:,.0f} LUT ({s[0]:.1f} %), "
          f"{p[2]:.0f} DSP ({s[2]:.1f} %), {p[3]:.1f} BRAM36 ({s[3]:.1f} %); {mb.verdict(s)}")
    long_one = dhr.add(one, eng_l)
    s = mb.shares(long_one)
    print(f"  with the engine and one long vector: {long_one[0]:,.0f} LUT ({s[0]:.1f} %), {long_one[2]:.0f} DSP "
          f"({s[2]:.1f} %), {long_one[3]:.1f} BRAM36 ({s[3]:.1f} %); {mb.verdict(s)}")


if __name__ == "__main__":
    main()
