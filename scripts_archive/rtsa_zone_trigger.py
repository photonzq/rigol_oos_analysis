"""An MXR-style zone trigger for the RTSA plan (RTSA_implementation_plan.md, Section 14): what it costs and where it fits.

The Infiniium MXR's frequency-mask trigger takes up to 8 zones, each a rectangle in frequency and level marked "must
intersect" or "must not intersect", combined with AND (MXR B-Series data sheet 3123-1557, p. 30). Here every zone is
tested on every FFT bin, before the bins are reduced to display columns, so that a signal's skirt that crosses a zone
below the column's maximum is not missed:
- per bin and zone: the bin index against the zone's two frequency edges, the bin's level against its two level edges,
  and a sticky "hit" flag that is set when all four tests pass and cleared at the start of each spectrum;
- per spectrum: for each zone, hit (must intersect) or not hit (must not intersect), ANDed over the enabled zones;
  the result fires the I/Q capture and AUX OUT, as the plan's mask trigger does.
The level is a 12-bit copy of Eq. (6)'s level (1/32 dB over 128 dB), taken before it is clipped to the map's rows.
At 62.5 MHz one bin arrives per clock; at 125 MHz the two FFT engines deliver two bins per clock, so the per-bin tests
are doubled. Counting rules and the allowance as in dhr_budget.py (Eqs. 16-19 of the DDC plan).

Prints the items, the block figures, and the plan's design points of Section 3, imported from rtsa_budget.py, with the
zone trigger instead of, or beside, the planned mask trigger (500 LUTs, 600 flip-flops, 1 BRAM36). Like every block of
the plan, the zone trigger's figures carry about +-30 %, and the verdicts use the 85 % rule of thumb. The shares use the
counted front end of rtsa_budget.py's DESIGNS; Section 14 of the plan states how the half-band front end of Section 3
(rtsa_frontend_merge.py) moves them.
"""

import sys
from math import ceil, log2
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as d  # noqa: E402

import rtsa_budget as rb  # noqa: E402  (the plan's design points of Section 3 and its mask trigger)

ZONES = 8
LEVEL_BITS = 12
MASK_TRIGGER = tuple(rb.FMT)  # the plan's frequency-mask trigger, Section 3: 500 LUTs, 600 FFs, 1 BRAM36
# The plan's design points of Section 3, taken from rtsa_budget.py (they include the mask trigger): name ->
# (totals as LUTs, flip-flops, DSP48E1, BRAM36; bins per clock = number of FFT engines; FFT length)
POINTS = {d["name"]: (tuple(float(x) for x in d["tot"]), d["engines"], d["n"]) for d in rb.DESIGNS}


def zone_items(n_fft, bins_per_clock):
    k = ceil(log2(n_fft))
    per_zone_per_lane = d.add(d.times(2, d.comparator(k)), d.times(2, d.comparator(LEVEL_BITS)),
                              d.lump(2, 1))  # the AND of the four tests and the sticky flag
    return [
        (f"Tests per bin lane and zone: bin index against two {k}-bit edges, level against two {LEVEL_BITS}-bit edges, "
         f"AND and sticky flag; {ZONES} zones x {bins_per_clock} lane(s)",
         d.times(ZONES * bins_per_clock, per_zone_per_lane)),
        (f"Zone settings from the host: {ZONES} x (2 x {k} + 2 x {LEVEL_BITS} bit, enable, must/must not)",
         d.reg(ZONES * (2 * k + 2 * LEVEL_BITS + 2))),
        (f"Bin index and level pipeline, {bins_per_clock} lane(s) x 2 stages",
         d.reg(bins_per_clock * 2 * (k + LEVEL_BITS))),
        ("Per spectrum: hit or not per zone, AND over the enabled zones, trigger register", d.lump(12, 2)),
        ("Control: start and end of spectrum, arming, holdoff, the trigger's spectrum count", d.lump(40, 40)),
    ]


def pct(t):
    return [100 * t[i] / v for i, v in enumerate(d.DEVICE.values())]


def verdict(p):
    """The rule of rtsa_budget.py: the worst of LUTs, DSP slices and block RAM against 80 % and the 85 % limit."""
    worst = max(p[0], p[2], p[3])
    return "over the limit" if worst > rb.LIMIT else ("tight" if worst > 80 else "fits")


def main():
    blocks = {}
    for n_fft, lanes in ((2048, 1), (4096, 1), (8192, 1), (2048, 2), (4096, 2)):
        items = zone_items(n_fft, lanes)
        raw = d.add(*[p for _, p in items])
        blocks[(n_fft, lanes)] = d.allowed(raw)
        print(f"\nN = {n_fft}, {lanes} bin(s) per clock:")
        for name, p in items:
            print(f"  {name}: {p[0]:.0f} LUT, {p[1]:.0f} FF")
        print(f"  sum {raw[0]:.0f} LUT, {raw[1]:.0f} FF -> block {blocks[(n_fft, lanes)][:2]}, no DSP, no BRAM")

    print("\nDesign points of Section 3 with the zone trigger instead of the mask trigger, and beside it:")
    for name, (tot, lanes, n_fft) in POINTS.items():
        z = blocks[(n_fft, lanes)]
        instead = tuple(tot[i] - MASK_TRIGGER[i] + z[i] for i in range(4))
        beside = tuple(tot[i] + z[i] for i in range(4))
        p0, p1, p2 = pct(tot), pct(instead), pct(beside)
        print(f"  {name}: now {p0[0]:.1f} % LUT, {tot[3]:.0f} BRAM36 ({verdict(p0)}); zones instead "
              f"{instead[0]:,.0f} LUT ({p1[0]:.1f} %), {instead[3]:.0f} BRAM36 ({p1[3]:.0f} %) -> {verdict(p1)}; "
              f"zones beside {beside[0]:,.0f} LUT ({p2[0]:.1f} %) -> {verdict(p2)}")
    # time resolution of the trigger: one decision per spectrum, H = N/2 samples apart
    for span, fsc in (("62.5 MHz", 1.25e9 / 16), ("125 MHz", 1.25e9 / 8)):
        for n_fft in (2048, 4096, 8192):
            print(f"  {span}, N = {n_fft}: a decision every {n_fft / 2 / fsc * 1e6:.1f} us, "
                  f"the frame it judges lasts {n_fft / fsc * 1e6:.1f} us")


if __name__ == "__main__":
    main()
