"""Resources of three additions to the MCA of MCA_implementation_plan.md, counted with the rules of dhr_budget.py (an
n-bit adder n LUTs and n flip-flops, an n-bit comparison n LUTs, a delay line up to 32 deep w LUTs, one DSP slice per
product, the fewest RAMB36 per memory, LUTs and flip-flops times 1.5 and rounded up to 50):
- T1, a single-channel-analyser mode for teaching labs and XRF: eight SCA windows on the analysed heights, two
  physical outputs at a fixed latency after each pulse's trigger, counters with presets, multichannel scaling (MCS)
  into the histogram memory, one coincidence pair with an accidental (delayed) path, and gate and external inputs;
- the XRF additions to one design-B channel: the fast filter on the raw samples for pile-up (Section 3 of the plan),
  rise-time discrimination by the ratio of the height to the fast peak, with the peak in a second list-mode word
  for rise histograms on the host (Section 12), a reset lockout for reset-type preamplifiers, and 8192 histogram
  channels;
- a histogram of that ratio in the gateware, which Section 12 rejects because OOS builds it from list mode;
and the design points that carry them, from mca_budget.py's shell and blocks with the clip monitor and the clipped-pulse
logic of clip_monitor_budget.py.
Checks print value, reference, error and tolerance.

Usage: python mca_sca_xrf.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clip_monitor_budget as cm  # noqa: E402
import dhr_budget as dhr  # noqa: E402
import mca_budget as mb  # noqa: E402

BIN_BITS = 14   # bin numbers up to 16,384


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:72s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def sca_items(n_sca=8, n_out=2):
    per_sca = dhr.add(dhr.reg(2 * BIN_BITS + 3), dhr.times(2, dhr.comparator(BIN_BITS)), dhr.lump(4, 0),
                      dhr.adder(32))
    return [
        (f"{n_sca} SCA windows: LLD, ULD, channel and mode registers, two comparisons on the bin, a 32-bit counter",
         dhr.times(n_sca, per_sca)),
        ("Event queue for outputs at a fixed latency: 16 x (32-bit time + 8-bit hit mask) in shift registers, "
         "pointers", dhr.add(dhr.srl(40, 16), dhr.times(2, dhr.adder(4)))),
        ("Latency: trigger time plus delay against the clock count (32 bit)",
         dhr.add(dhr.adder(32), dhr.comparator(32))),
        (f"{n_out} physical outputs: source selection of 16, width counter (16 bit) and its comparison",
         dhr.times(n_out, dhr.add(dhr.mux(16, 1), dhr.adder(16), dhr.comparator(16)))),
        ("Counters: incoming pulses (fast triggers) and the external input (32 bit each), a preset on counts",
         dhr.add(dhr.times(2, dhr.adder(32)), dhr.comparator(32))),
        ("MCS: dwell timer (40 bit) and its comparison, bin address (14 bit), source selection of 16, histogram "
         "address selection, control", dhr.add(dhr.adder(40), dhr.comparator(40), dhr.adder(BIN_BITS),
                                               dhr.mux(16, 1), dhr.mux(2, BIN_BITS), dhr.lump(20, 20))),
        ("Coincidence of two channels: last-event times (2 x 32 bit), two differences (32 bit), window comparisons "
         "(2 x 16 bit), counter (32 bit)", dhr.add(dhr.reg(64), dhr.times(2, dhr.adder(32)),
                                                  dhr.times(2, dhr.comparator(16)), dhr.adder(32))),
        ("Accidentals: the same with one channel's times delayed by an offset (32 bit), comparison, counter",
         dhr.add(dhr.adder(32), dhr.comparator(16), dhr.adder(32))),
        ("Coincidence flag into the list-mode record and the histogram gate", dhr.lump(6, 2)),
        ("Gate and external-count inputs: synchronisers, edge detection, gate logic", dhr.lump(10, 10)),
        ("Read-back of 12 counters, 12:1 of 32 bit", dhr.mux(12, 32)),
        ("Host registers", dhr.lump(32, 0)),
    ]


def xrf_items():
    return [
        ("Fast filter on the raw samples, eight outputs a clock (plan Section 3: 8 x (3 x 16 + 16) raw)",
         dhr.lump(8 * (3 * 16 + 16), 8 * 3 * 16)),
        ("Rise-time discrimination by the ratio of the height to the fast peak (plan Section 12): the maximum "
         "register's comparison (16), the window counter and its comparison (16), the product's 24-bit comparison "
         "(24), the threshold's comparison (16), a counter of the rejected pulses (32) and the registers' interface "
         "(20), 90 flip-flops, one DSP48E1 for k times the peak",
         dhr.add(dhr.lump(124, 90), dhr.dsp(1))),
        ("The fast peak in a second 64-bit list-mode word, for rise histograms on the host: its register and its "
         "2:1 selection into the FIFO", dhr.add(dhr.reg(64), dhr.mux(2, 64))),
        ("Reset lockout: comparison on the front's output for the reset excursion (16 bit), lockout timer "
         "(16 bit), its length register, live-time stop", dhr.add(dhr.comparator(16), dhr.adder(16), dhr.reg(32),
                                                                 dhr.lump(6, 2))),
    ]


def rise_fpga_items():
    """Rejected in Section 12: a histogram of h_s/h_f in the gateware, beside the height histogram."""
    return [
        ("Sequential divider: one 24-bit add/subtract iterated, the divisor (24 bit), the quotient (10 bit), "
         "the iteration counter (4 bit) and its comparison",
         dhr.add(dhr.adder(24), dhr.reg(24), dhr.reg(10), dhr.adder(4), dhr.comparator(4))),
        ("Bin window: the offset's subtraction (10 bit) and the range's comparison (10 bit)",
         dhr.add(dhr.adder(10), dhr.comparator(10))),
        ("Second histogram engine, as design B's: address (14 bit), increment (32 bit), saturation test, state",
         dhr.add(dhr.reg(14), dhr.adder(32), dhr.comparator(32), dhr.lump(30, 40))),
        ("Second histogram memory, 1024 x 32 bit (Eq. 21)", dhr.bram(1024, 32)),
        ("Read-back: 2:1 of 32 bit between the two memories", dhr.mux(2, 32)),
        ("Registers' interface: the window's offset and scale", dhr.lump(20, 20)),
    ]


def block(items):
    raw = dhr.add(*[p for _, p in items])
    return raw, dhr.allowed(raw)


def show(title, items):
    print(title)
    for name, p in items:
        print(f"  {p[0]:6.0f} {p[1]:6.0f} {p[2]:4.0f} {p[3]:5.1f}  {name}")
    raw, allowed = block(items)
    print(f"  sum raw {raw[0]:.0f} LUT, {raw[1]:.0f} FF -> {allowed[0]} LUT, {allowed[1]} FF, {allowed[2]} DSP, "
          f"{allowed[3]} BRAM36")
    return allowed


def point(name, p):
    s = mb.shares(p)
    print(f"  {name}: {p[0]:,.0f} LUT ({s[0]:.1f} %), {p[1]:,.0f} FF ({s[1]:.1f} %), {p[2]:.0f} DSP ({s[2]:.1f} %), "
          f"{p[3]:.1f} BRAM36 ({s[3]:.1f} %); {mb.verdict(s)}")
    return s


def monitor_and_clip(channels):
    monitor = cm.block(cm.flags_and_counters() + cm.peaks() +
                       cm.readback(1 + cm.CHANNELS + 4 + 1 + (2 * cm.LANES * cm.PEAK_BITS + 31) // 32))[1]
    clip = dhr.allowed(dhr.add(*[p for _, p in cm.mca_clip_items(channels)]))
    return dhr.add(monitor, clip)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t1 = show("T1, the SCA mode (raw LUT, FF, DSP, BRAM36):", sca_items())
    x = show("\nXRF additions to one design-B channel (raw LUT, FF, DSP, BRAM36):", xrf_items())
    check("fast filter on raw samples, LUTs with the allowance (plan Section 3: about 800)",
          dhr.allowed(xrf_items()[0][1])[0], 800, 50)
    check("rise-time discrimination alone, LUTs with the allowance (plan Section 12: about 200)",
          dhr.allowed(xrf_items()[1][1])[0], 200, 0)
    check("the second list-mode word alone, LUTs with the allowance (plan Section 12: about 100)",
          dhr.allowed(xrf_items()[2][1])[0], 100, 0)
    rh = show("\nA rise histogram in the gateware, rejected in Section 12 (raw LUT, FF, DSP, BRAM36):",
              rise_fpga_items())
    check("rise histogram in the gateware, LUTs with the allowance (plan Section 12: 300)", rh[0], 300, 0)
    check("rise histogram in the gateware, flip-flops with the allowance (plan Section 12: 350)", rh[1], 350,
          0)
    check("rise histogram in the gateware, BRAM36 (plan Section 12: 1)", rh[3], 1, 0)

    print("\nDesign points:")
    m1 = mb.total(mb.SHELL, mb.POINTS["M1: 4 channels, trapezoid, 4k bins, list mode, pulser"][1])
    m1 = dhr.add(m1, monitor_and_clip(4), mb.B["snapshot streaming (V2)"])
    s0 = point("M1 with the clip monitor, the clipped-pulse logic and the streaming snapshot (V2)", m1)
    s1 = point("the same with T1", dhr.add(m1, t1))
    check("T1's share of the device's LUTs, per cent", s1[0] - s0[0], 4.0, 0.5)

    hist8k = dhr.allowed(dhr.add(*[p for _, p in mb.items_trapezoid_channel(8192)]))
    one_x = dhr.add(mb.SHELL, mb.B["pulse snapshot"], mb.B["front, all channels"], hist8k, mb.B["stream formatter"],
                    mb.B["pulser"], mb.B["DAC output stage"], monitor_and_clip(1), mb.B["snapshot streaming (V2)"], x)
    point("X1: one channel for XRF, 8192 bins, raw fast filter, rise-time discrimination, reset lockout, pulser, V2",
          one_x)
    point("X1 with T1", dhr.add(one_x, t1))
    check("BRAM36 of an 8192-channel histogram (Eq. 21)", dhr.bram(8192, 32)[3], 8, 0)


if __name__ == "__main__":
    main()
