"""A digital delay generator in the time tagger's image (Time_tagging_implementation_plan.md): resources, timing grid,
quantization jitter, delay range and the fit into the tagger's design points.

The trigger is a tag taken from the selected channel's interpolators before the lane FIFOs, so its latency is fixed:
the first event of a clock (lane index k, 3 bits, and fraction x, 12 bits, i.e. a 15-bit fine time on top of the
43-bit clock count). The delay is added to the 58-bit time; the result waits in a queue of pending output times and
fires when the free-running clock count reaches it. Outputs: AUX OUT on the clock grid (G1), AUX OUT through an
output serializer on a 1.6 or 0.8 ns grid (G2), the S models' AFG DAC with a fractional-delay edge table (G3), or
both outputs (G4). Counting rules and allowance as in tt_budget.py (Eqs. 22-25 of the tagging plan). Nothing here is a
synthesis result.
"""

import sys
from math import sqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tt_budget as tb  # noqa: E402

adder, comparator, mux, reg, bram, lump, add, times = (tb.adder, tb.comparator, tb.mux, tb.reg, tb.bram, tb.lump,
                                                       tb.add, tb.times)
F_CLK = 156.25e6
T_CLK = 1 / F_CLK
COARSE, FINE = 43, 15
PHASES, TAPS = 256, 8  # DAC edge table: 256 sub-clock phases, an edge 8 samples (51 ns) long


def core_items():
    return [
        ("Trigger: first event of a clock among the four lanes (15-bit fine time), valid and lane priority",
         add(mux(4, FINE), lump(8, 4))),
        ("Trigger sources: channel tags, coincidence from the merger, internal rate generator", mux(3, 1)),
        ("Prescaler: every N-th trigger, 16 bit", add(adder(16), comparator(16))),
        ("Delay added to the 58-bit time", adder(COARSE + FINE)),
        ("Queue of pending output times, 512 x 64 bit", bram(512, 64)),
        ("Queue pointers, full and empty, count of skipped triggers", add(times(2, adder(9)), lump(16, 4), adder(32))),
        ("Fire: head time against the free-running clock count, 43-bit equality", add(comparator(COARSE),
                                                                                       reg(COARSE + FINE))),
        ("Width counter, 24 bit, and its end", add(adder(24), comparator(24))),
        ("Burst: N pulses at period P (16 and 32 bit)", add(adder(16), adder(32), comparator(32), comparator(16))),
        ("Internal rate generator: next time = now + period, 43 bit", add(adder(COARSE), comparator(COARSE))),
        ("Registers: delay, width, prescale, burst, period, mode, amplitude; 8 x 32 bit with read-back",
         add(reg(256), mux(8, 32))),
    ]


def aux_clock_items():
    return [("AUX OUT on the clock grid: polarity and output register", lump(4, 2))]


def aux_serializer_items():
    return [("AUX OUT through an 8:1 output serializer: thermometer patterns for the rising and falling edge",
             lump(16, 8))]


def dac_items():
    return [
        ("Edge table: 256 phases x 8 taps x 14 bit", bram(PHASES * TAPS, 14)),
        ("Table address and tap counter, hold between the edges", add(lump(30, 20), adder(3))),
        ("Linear interpolation between neighbouring phases, and amplitude", tb.dsp(2)),
        ("Sum into the DAC stage with saturation", add(adder(14), lump(14, 0))),
    ]


def pair_trigger_items():
    """Option: a trigger from two channels with fixed latency, e.g. 'B within W after A, then delay': the two chosen
    channels' first events of a clock, each corrected by its stored insertion delay, the later one held, their
    difference tested against a window."""
    return [
        ("Two channel selections (15-bit fine time each)", times(2, mux(4, FINE))),
        ("Per-channel insertion corrections, 4 x 32 bit from the host", reg(4 * 32)),
        ("Corrections added to both times, 58 bit", times(2, adder(COARSE + FINE))),
        ("Latest corrected time of each channel", reg(2 * (COARSE + FINE))),
        ("Difference of the two and its window test (32 bit)", add(adder(COARSE + FINE), comparator(32))),
        ("Order and arming logic", lump(20, 10)),
    ]


DESIGNS = {
    "G1: AUX OUT, clock grid": core_items() + aux_clock_items(),
    "G2: AUX OUT, serializer grid": core_items() + aux_serializer_items(),
    "G3: AFG DAC, fractional-delay edge": core_items() + dac_items(),
    "G4: G2 and G3 together": core_items() + aux_serializer_items() + dac_items(),
}


def block(items):
    raw = add(*[p for _, p in items])
    return raw, tb.allowed(raw)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for name, items in DESIGNS.items():
        print(f"\n{name}, item by item (raw LUT, FF, DSP, BRAM36):")
        for d, p in items:
            print(f"  {p[0]:>4}, {p[1]:>4}, {p[2]}, {p[3]}  {d}")
        raw, alw = block(items)
        print(f"  raw {raw[0]} LUT, {raw[1]} FF -> {alw[0]:,} LUT, {alw[1]:,} FF, {alw[2]} DSP, {alw[3]} BRAM36")

    raw, alw = block(pair_trigger_items())
    print(f"\nOption, two-channel trigger with fixed latency: raw {raw[0]} LUT, {raw[1]} FF -> {alw[0]} LUT, "
          f"{alw[1]} FF")
    print(f"  insertion delay of about 200 ns in units of tau_0: {200e-9 / (T_CLK / 2 ** 15):.2e}, i.e. 20 bits")
    print("\nOutput grid and the jitter of quantizing a random input phase onto it (sigma = grid / sqrt 12):")
    for name, grid in (("clock", T_CLK), ("4:1 serializer", T_CLK / 4), ("8:1 serializer", T_CLK / 8),
                       ("DAC table, 256 phases", T_CLK / PHASES)):
        print(f"  {name}: grid {grid * 1e12:.1f} ps, sigma {grid / sqrt(12) * 1e12:.1f} ps")
    print(f"  tag resolution tau_0 = T_clk / 2^15 = {T_CLK / 2 ** 15 * 1e12:.3f} ps")
    print(f"\nDelay range: the 43-bit clock count wraps after {2 ** COARSE / F_CLK:.0f} s "
          f"= {2 ** COARSE / F_CLK / 3600:.1f} h")
    print(f"Queue of 512: in flight rate x delay <= 512, e.g. 1 ms delay at {512 / 1e-3 / 1e3:.0f} k/s, "
          f"1 us at {512 / 1e-6 / 1e6:.0f} M/s")
    print(f"DAC edge of 8 taps spans {TAPS * T_CLK * 1e9:.1f} ns")
    sig_a_max = 10e-12 * 1.02 * 1.0 / 10e-9  # slope 1.02 A / t_r, Eq. (7) of the tagging plan
    print(f"DAC timing noise sigma_out = sigma_a t_r / (1.02 A): below 10 ps for A = 1 V and t_r = 10 ns "
          f"if sigma_a < {sig_a_max * 1e3:.2f} mV")
    pipeline = 2 + 8 + 7  # detector sample stages, interpolator event stages (tt_budget items), delay unit
    print(f"Pipeline of the tagger and the delay unit, about {pipeline} clocks = {pipeline * T_CLK * 1e9:.0f} ns, "
          f"plus the ADC's latency, the capture and the output stage (not known)")

    print("\nTagger design points with the delay generator (LUT %, BRAM36 %; verdict):")
    for pname, (base, names) in tb.POINTS.items():
        t = tb.total(base, names)
        for gname in ("G2: AUX OUT, serializer grid", "G4: G2 and G3 together"):
            t2 = add(t, block(DESIGNS[gname])[1])
            p = [100 * t2[i] / v for i, v in enumerate(tb.DEVICE.values())]
            print(f"  {pname.split(':')[0]} + {gname.split(':')[0]}: {p[0]:.1f} % LUT, {p[2]:.1f} % DSP, "
                  f"{t2[3]:.1f} BRAM36 ({p[3]:.1f} %); {tb.verdict(p)}")
        t3 = add(t, block(DESIGNS["G4: G2 and G3 together"])[1], block(pair_trigger_items())[1])
        p = [100 * t3[i] / v for i, v in enumerate(tb.DEVICE.values())]
        print(f"  {pname.split(':')[0]} + G4 + two-channel trigger: {p[0]:.1f} % LUT, {t3[3]:.1f} BRAM36 "
              f"({p[3]:.1f} %); {tb.verdict(p)}")


if __name__ == "__main__":
    main()
