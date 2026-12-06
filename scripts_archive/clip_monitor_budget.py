"""An ADC clipping warning for every own image: the clip monitor in the shared shell, counted item by item.

The monitor sits on the sample stream right after the mainline ADC capture, upstream of every feature core, and sees
all eight samples of every 156.25 MHz clock in every channel mode (eight 12-bit codes; 8/m consecutive samples of
each of m channels). Per lane it compares the code with a programmable lower and upper threshold and keeps a running
maximum and minimum; per channel it ORs its lanes (the grouping follows the channel mode), sets a sticky flag, counts
the clocks with a clipped sample, and sets a bit in the next packet header. The host reads and clears it.

Counting rules and the allowance as in dhr_budget.py (Eqs. 16-19 of DDC_and_hires_implementation_plan.md): LUTs and
flip-flops x 1.5, rounded up to 50. Nothing here is a synthesis result. Also prints the expected clip fraction of an
overdriven sine, the test of Eq. (3) of Own_images_organisation_plan.md.
"""

import sys
from math import acos, ceil, pi
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as dhr  # noqa: E402

add, times, adder, comparator, mux, reg, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator, dhr.mux, dhr.reg,
                                                 dhr.lump)
DEVICE_LUT = 46200
LANES, CHANNELS, BITS = 8, 4, 12
F_CLK = 156.25e6


def flags_and_counters():
    return [
        ("Thresholds: each lane against a lower and an upper code, 12 bit", times(2 * LANES, comparator(BITS))),
        ("Lanes to channels by channel mode (1, 2 or 4), OR per channel", lump(16, 8)),
        ("Sticky flag per channel, cleared on read", lump(8, CHANNELS)),
        ("Clip counter per channel, 32 bit (clocks with a clipped sample)", times(CHANNELS, adder(32))),
        ("Header bits: clipped since the previous packet, per channel", lump(8, CHANNELS)),
        ("Clip bits per lane and clock to the feature core, registered", lump(LANES, LANES)),
        ("Writable registers: thresholds (2 x 4 x 12 bit) and control", reg(4 * 24 + 32)),
    ]


PEAK_BITS = 8  # the 8 most significant bits: steps of 16 codes, 0.07 dB just below full scale


def peaks():
    return [
        (f"Running maximum and minimum per lane, {PEAK_BITS} most significant bits (load enable, no multiplexer)",
         add(times(2 * LANES, comparator(PEAK_BITS)), reg(2 * LANES * PEAK_BITS))),
    ]


def readback(words):
    return [(f"Read-back multiplexer, {words} words of 32 bit", mux(words, 32))]


def block(items):
    raw = add(*[p for _, p in items])
    return raw, dhr.allowed(raw)


# LUTs that the RTSA plan's Section 14 adds per design point (run-time length, criteria, level trigger, settings
# counter), as printed by rtsa_interface_costs.py
RTSA_SECTION14_ADDITIONS = {"F1": 400, "F2": 400, "F3": 550, "P1": 400, "H1": 500, "H2": 600}


def rtsa_points_with_monitor(monitor_luts):
    """The RTSA plan's design points with the half-band front end (its Section 3), the Section 14 additions and the
    clip monitor, as LUT shares of the XC7Z015 (85 % is the plan's practical limit)."""
    import rtsa_budget as rb
    import rtsa_frontend_merge as fm
    saved = dict(rb.FRONT_END)
    rb.FRONT_END.update(fm.VARIANTS["V1 half-band, droop per column"])
    print("\nRTSA design points, half-band front end, LUT %: alone | + Section 14 additions | + clip monitor "
          + " | ".join(monitor_luts))
    for name, r, n, opt, c, rows, iq in fm.points()[:6]:
        lut = rb.design(name, r, n, opt, c, rows, iq=iq)["tot"][0]
        add14 = lut + RTSA_SECTION14_ADDITIONS[name]
        cells = [f"{100 * lut / DEVICE_LUT:.1f}", f"{100 * add14 / DEVICE_LUT:.1f}"]
        cells += [f"{100 * (add14 + m) / DEVICE_LUT:.1f}" for m in monitor_luts.values()]
        print(f"  {name}: " + " | ".join(cells))
    rb.FRONT_END.clear()
    rb.FRONT_END.update(saved)


def mca_clip_items(channels):
    """Per-pulse clip detection in the MCA's design-B channels (MCA_implementation_plan.md, Section 6): per channel a
    retriggerable window timer loaded with the shaping span on every clipped clock (the monitor's per-clock bit), so
    that the pulse sampled at the flat top is marked if any raw sample of its span clipped; the mark keeps the pulse
    out of the histogram, sets a list-mode flag and counts it."""
    per_channel = [
        ("Window timer, 16 bit, reloaded with the span on each clipped clock", adder(16)),
        ("Reload multiplexer and 'timer not zero'", lump(16 + 4, 0)),
        ("Span register from the host, 16 bit", reg(16)),
        ("Histogram gate and list-mode flag", lump(8, 2)),
        ("Clipped-pulse counter, 32 bit", adder(32)),
    ]
    items = [("Lanes to channels: OR of the monitor's per-lane clip bits by channel mode", lump(16, 8))]
    items += [(f"{d} (x {channels})", times(channels, p)) for d, p in per_channel]
    items.append((f"Read-back of {channels} counters", mux(channels, 32)))
    return items


def mca_points_with_clipping(shell_monitor):
    """The MCA plan's design points (mca_budget.py) with the shell's clip monitor and the per-pulse clip detection."""
    import mca_budget as mb
    chans = {"M1": 4, "M2": 4, "M3": 2, "M4": 2, "M5": 4, "A1": 4}
    print("\nMCA design points: LUT % now -> with the clip monitor and per-pulse clip detection; verdict")
    for name, (base, items) in mb.POINTS.items():
        t = mb.total(base, items)
        key = name.split(":")[0]
        extra = dhr.allowed(add(*[p for _, p in mca_clip_items(chans[key])]))
        t2 = add(t, (shell_monitor[0], shell_monitor[1], 0, 0.0), extra)
        s, s2 = mb.shares(t), mb.shares(t2)
        print(f"  {key}: {s[0]:.1f} % -> {s2[0]:.1f} % LUT (+{extra[0]} LUT for {chans[key]} channels); "
              f"{mb.verdict(s)} -> {mb.verdict(s2)}")


def mca_headroom():
    """Tail stack under preamplifier pulses (MCA plan Section 6, 'Clipped pulses'): Campbell's theorem for a Poisson
    rate n and exponential tails tau_d gives the mean n tau_d <h> and the variance n tau_d <h^2>/2 of the stacked
    level; the span a pulse needs is h + mean + 3 sigma (a guide only, the stack is skewed for n tau_d < 1)."""
    from math import sqrt
    tau_d = 50e-6
    print("\nMCA tail stack, equal heights h (in units of h): mean, sigma, span h + mean + 3 sigma")
    for n in (1e3, 1e4, 3e4):
        nt = n * tau_d
        mean, sig = nt, sqrt(nt / 2)
        print(f"  n = {n:.0e}/s, n tau_d = {nt:.2f}: mean {mean:.3f}, sigma {sig:.3f}, span {1 + mean + 3 * sig:.2f} h")
    h = 0.3
    print(f"  model of Section 4 (h = 0.3 V_FS, 10 k/s): mean {0.5 * h:.2f}, sigma {h * sqrt(0.25):.2f}, "
          f"top {h * (1 + 0.5 + 3 * 0.5):.2f} V_FS")
    span = (2 * 1e-6 + 0.25e-6) * F_CLK
    print(f"  span of tau_r = 1 us, tau_f = 0.25 us: {span:.1f} clocks; 16-bit timer reaches "
          f"{2 ** 16 / F_CLK * 1e6:.1f} us")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mca_headroom()
    for ch in (2, 4):
        raw, alw = block(mca_clip_items(ch))
        print(f"MCA per-pulse clip detection, {ch} channels: raw {raw[0]} LUT, {raw[1]} FF -> {alw[0]} LUT, "
              f"{alw[1]} FF")
    shell = block(flags_and_counters() + peaks() +
                  readback(1 + CHANNELS + 4 + 1 + (2 * LANES * PEAK_BITS + 31) // 32))[1]
    mca_points_with_clipping(shell)
    variants = {
        "flags and counters (lean)": flags_and_counters() + readback(1 + CHANNELS + 4 + 1),
        "flags, counters and peak hold (recommended)": flags_and_counters() + peaks() +
        readback(1 + CHANNELS + 4 + 1 + (2 * LANES * PEAK_BITS + 31) // 32),
    }
    for name, items in variants.items():
        print(f"\nClip monitor, {name}, item by item (raw LUT, FF):")
        for d, p in items:
            print(f"  {p[0]:>4}, {p[1]:>4}  {d}")
        raw, alw = block(items)
        print(f"  sum raw {raw[0]} LUT, {raw[1]} FF -> {alw[0]:,} LUT, {alw[1]:,} FF, 0 DSP, 0 BRAM36 "
              f"({100 * alw[0] / DEVICE_LUT:.1f} % of the XC7Z015's LUTs)")
    print("\nOverdriven sine, amplitude A above the threshold T: fraction of samples beyond +-T, p = (2/pi) acos(T/A)")
    for ratio in (1.01, 1.05, 1.1, 1.2, 1.5, 2.0):
        p = 2 / pi * acos(1 / ratio)
        print(f"  A/T = {ratio}: p = {p:.3f}; at one clipped sample per clock, {p * F_CLK / 1e6:.1f} million clocks/s")
    rtsa_points_with_monitor({k: block(v)[1][0] for k, v in variants.items()})
    print(f"\n32-bit counter wraps after {2 ** 32 / F_CLK:.1f} s if every clock clips")
    print(f"Headroom from a peak code c (12-bit two's complement, full scale 2047): 20 log10(2047/c); "
          f"c = 1800 gives {20 * __import__('math').log10(2047 / 1800):.2f} dB")


if __name__ == "__main__":
    main()
