"""The numbers behind the interface lessons of RTSA_implementation_plan.md, Section 14 (Eqs. 31-32): what the
suggestions taken from Keysight's MXR and X-Series analysers cost in this plan.

Prints, with the counting rules of dhr_budget.py (Eqs. 16-19 of the DDC plan) and the plan's design points of
Section 3 from rtsa_budget.py:
- a run-time FFT length: a pipelined radix-2^2 engine built for N_max computes N_max/4^j when the samples enter j
  stage pairs later; per entry point one 2:1 multiplexer on the 40-bit complex sample, a multiplexer on the window
  address for the stride (full and half window for each length), and control; the lengths' RBW, T_100% (Eq. 4) and
  spectra per second, and the half-window mode, whose window covers N/2 samples of an N-point frame;
- the trigger criteria of Eq. (32): the edges of the zone trigger's result and a duration qualifier counted in spectra;
- a level trigger on the down-converted I/Q samples (the MXR's "IF magnitude trigger");
- a settings counter in the stream's header;
- the block RAM and LUTs of a second input channel (front end, FFT engines, natural-order buffers, level stage);
- the design points with the small additions, and with them plus the zone trigger in place of the mask trigger;
- the X-Series' minimum duration for 100 % POI (9018-04715, p. 361) against the window lengths of its RBW list (p. 216)
  and its ratio table (p. 217): the sample rate, the hop and transform rate this implies (an inference), and the
  product T_100% x RBW of Eq. (28);
- host-side sizes: the persistence law of Eq. (31) and a waterfall history.
Every block carries about +-30 %, like the plan's other blocks; the verdicts use the 85 % rule of thumb.
"""

import sys
from math import ceil, log2
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as d  # noqa: E402
import rtsa_budget as rb  # noqa: E402
import rtsa_zone_trigger as zt  # noqa: E402

WORD = 40       # complex sample inside the FFT pipeline, bits (the delay lines of Eq. 7 hold about N words of 40 bits)
N_FLOOR = 512   # shortest length counted in the run-time list; Section 8's limits decide the usable floor


def runtime_length_items(n_max, engines):
    k = ceil(log2(n_max))
    entries = 0
    while n_max // 4 ** (entries + 1) >= N_FLOOR:
        entries += 1
    choices = 2 * (entries + 1)  # full and half window for each length
    per_engine = d.add(d.times(entries, d.mux(2, WORD)), d.mux(choices, k), d.lump(9, 0), d.lump(40, 30))
    return entries, [
        (f"Entry multiplexers: {entries} x 2:1 on the {WORD}-bit sample, window-address stride "
         f"({choices} choices on {k} bits), half-window zeroing (9 bits), length control; x {engines} engine(s)",
         d.times(engines, per_engine)),
    ]


def criteria_items():
    return [
        ("Previous result and the two edges (Enter, Leave)", d.add(d.reg(1), d.lump(2, 0))),
        ("Run counter q of Eq. (32), 16 bits", d.adder(16)),
        ("Qualifier thresholds Q1, Q2 from the host, 2 x 16 bits", d.reg(32)),
        ("Two comparisons of q", d.times(2, d.comparator(16))),
        ("Criterion and qualifier selection (six criteria, five qualifier modes)", d.lump(16, 4)),
    ]


def level_trigger_items():
    return [
        ("|I|^2 + |Q|^2 in two DSP48E1 (multiply, then multiply-add through the cascade)", d.dsp(2)),
        ("Threshold from the host and its comparison, 32 bits", d.add(d.reg(32), d.comparator(32))),
        ("Edge, hold-off counter (16 bits) and selection", d.add(d.adder(16), d.lump(10, 2))),
    ]


def hysteresis_items():
    """The MXR's edge mode with a hysteresis in dB (programmer's guide 11.30, pp. 1600-1602), as an option beside the
    level trigger above and not included in the design points' additions: a second threshold from the host and a 2:1
    multiplexer that compares with the re-arming threshold while the trigger is disarmed."""
    return [("Second threshold from the host, 32 bits, and its 2:1 multiplexer before the comparison",
             d.add(d.reg(32), d.mux(2, 32))),
            ("Armed flag and edge-or-level selection", d.lump(4, 2))]


def settings_counter_items():
    return [("Settings counter, 8 bits, written into the stream's header", d.add(d.adder(8), d.lump(8, 0)))]


def block(items):
    return d.allowed(d.add(*[p for _, p in items]))


def show(title, items):
    raw = d.add(*[p for _, p in items])
    print(f"\n{title}:")
    for name, p in items:
        print(f"  {name}: {p[0]:.0f} LUT, {p[1]:.0f} FF, {p[2]:.0f} DSP")
    print(f"  raw {raw[0]:.0f} LUT, {raw[1]:.0f} FF, {raw[2]:.0f} DSP -> block {d.allowed(raw)}")
    return d.allowed(raw)


def pct(t):
    return [100 * t[i] / v for i, v in enumerate(d.DEVICE.values())]


def verdict(p):
    worst = max(p[0], p[2], p[3])
    return "over the limit" if worst > rb.LIMIT else ("tight" if worst > 80 else "fits")


def main():
    crit = show("Trigger criteria of Eq. (32)", criteria_items())
    level = show("Level trigger on the I/Q samples", level_trigger_items())
    show("Option beside it, not in the additions: edge mode with a hysteresis (MXR's IF magnitude trigger)",
         hysteresis_items())
    setc = show("Settings counter", settings_counter_items())

    print("\nRun-time FFT length per design point (lengths N_max/4^j down to", N_FLOOR, "):")
    for dp in rb.DESIGNS:
        entries, items = runtime_length_items(dp["n"], dp["engines"])
        rt = block(items)
        lengths = [dp["n"] // 4 ** j for j in range(entries + 1)]
        f_sc = dp["f_sc"]
        rows = ", ".join(f"N {n}: RBW {1.5 * f_sc / n / 1e3:.1f} kHz, T100 {(1.5 * n - 1) / f_sc * 1e6:.1f} us, "
                         f"{2 * f_sc / n:,.0f} spectra/s" for n in lengths)
        half = ", ".join(f"N {n} half window: RBW {3 * f_sc / n / 1e3:.1f} kHz, T100 {(n - 1) / f_sc * 1e6:.1f} us"
                         for n in lengths)
        print(f"  {dp['name']}: {entries} entry point(s), block {rt[:3]}")
        print(f"    {rows}")
        print(f"    {half}")
        dp["rt"] = rt

    print("\nDesign points with the small additions (run-time length, criteria, level trigger, settings counter):")
    for dp in rb.DESIGNS:
        tot = tuple(float(x) for x in dp["tot"])
        # the level trigger is counted in every design point: it can mark events and drive AUX OUT without a capture
        small = d.add(dp["rt"], crit, setc, level)
        with_small = d.add(tot, small)
        z = zt.POINTS[dp["name"]]
        zones = d.allowed(d.add(*[p for _, p in zt.zone_items(dp["n"], dp["engines"])]))
        with_zones = tuple(with_small[i] - zt.MASK_TRIGGER[i] + zones[i] for i in range(4))
        p0, p1, p2 = pct(tot), pct(with_small), pct(with_zones)
        print(f"  {dp['name']}: now {p0[0]:.1f} % LUT, {p0[2]:.1f} % DSP ({verdict(p0)}); "
              f"+{small[0]:.0f} LUT, +{small[2]:.0f} DSP -> {p1[0]:.1f} % LUT, {p1[2]:.1f} % DSP ({verdict(p1)}); "
              f"and zones in place of the mask trigger -> {p2[0]:.1f} % LUT, {with_zones[3]:.0f} BRAM36 "
              f"({p2[3]:.0f} %) ({verdict(p2)})")
        assert z[1] == dp["engines"]

    print("\nA second input channel (front end, FFT engines with their buffers, level stage; option H adds a stream):")
    for dp in rb.DESIGNS:
        parts = [rb.FRONT_END[dp["r"]]] + [rb.fft_engine(dp["n"]), rb.reorder(dp["n"])] * dp["engines"] + [rb.LOGCOL]
        if dp["opt"] == "H":
            parts.append(rb.STREAM)
        second = d.add(*parts)
        tot = d.add(tuple(float(x) for x in dp["tot"]), second)
        p = pct(tot)
        print(f"  {dp['name']}: +{second[0]:.0f} LUT, +{second[2]:.0f} DSP, +{second[3]:.0f} BRAM36 -> "
              f"{p[0]:.1f} % LUT, {p[2]:.1f} % DSP, {tot[3]:.0f} BRAM36 = {p[3]:.0f} % ({verdict(p)})")

    print("\nKeysight X-Series RTSA (9018-04715), option B1X, 160 MHz span:")
    span, bins = 160e6, 821  # rectangular ratio 821 = span / bin width at the 1024-point window (p. 217)
    f_s = 1024 * span / bins
    print(f"  sample rate 1024 x span / 821 = {f_s / 1e6:.1f} MSa/s (inference)")
    lengths = [1024, 512, 256, 128, 64, 32]                      # RBW1..RBW6 window lengths (p. 216)
    kaiser = [418, 209, 105, 52, 26, 13]                         # ratios, B1X (p. 217)
    hanning = [551, 276, 138, 69, 34, 17]
    for name, msdur, idx in (("preset (Kaiser, RBW2)", 5.97e-6, 1), ("minimum (RBW6)", 3.57e-6, 5)):
        hop_t = msdur - lengths[idx] / f_s
        print(f"  {name}: MSDUR {msdur * 1e6:.2f} us - {lengths[idx]}/f_s = {hop_t * 1e6:.3f} us "
              f"-> hop {hop_t * f_s:.0f} samples, {1 / hop_t:,.0f} transforms/s")
    hop_t = 5.97e-6 - 512 / f_s
    for i, n in enumerate(lengths):
        t = n / f_s + hop_t
        rk, rh = span / kaiser[i], span / hanning[i]
        print(f"  RBW{i + 1}: window {n}, T100 {t * 1e6:.2f} us (fit), Kaiser RBW {rk / 1e3:,.1f} kHz "
              f"(product {t * rk:.2f}), Hanning RBW {rh / 1e3:,.1f} kHz (product {t * rh:.2f}); "
              f"ENBW in bins: Kaiser {bins / kaiser[i] * n / 1024:.2f}, Hanning {bins / hanning[i] * n / 1024:.2f}")
    print("  this plan's half-window mode, Hann: 1.5 x (1 + 1) =", 1.5 * 2, "; full window 1.5 x 1.5 =", 1.5 * 1.5)

    print("\nHost side:")
    for c, r, fps in ((512, 256, 30), (1024, 512, 60)):
        print(f"  Eq. (31) on a {c} x {r} map at {fps} frames/s: {c * r * fps:.2e} cell updates per second; "
              f"colour value 16 bit + opacity 8 bit = {c * r * 3 / 2 ** 20:.2f} MiB")
    for c, lines in ((512, 10000), (1024, 10000)):
        print(f"  waterfall {lines} lines x {c} columns x 2 B = {lines * c * 2 / 1e6:.1f} MB; "
              f"at 30 lines/s that is {lines / 30:.0f} s of history")


if __name__ == "__main__":
    main()
