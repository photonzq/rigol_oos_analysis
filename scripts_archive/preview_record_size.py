"""What sets the size of a basic preview scope in the FPGA, and what a 1k-point preview costs.

The ADC delivers 8 samples of 12 bits per 156.25 MHz clock in every mode (one channel at 1.25 GSa/s or four at
312.5 MSa/s), so a record taken at the full rate is written 96 bits wide. Block RAM comes in fixed aspect ratios
(a BRAM18 is at most 36 bits wide in simple dual-port use, 512 deep), so a 96-bit write needs three BRAM18 whatever
the depth; those three hold 512 clocks, i.e. 4,096 samples, which is 1k per channel in the four-channel mode.

The preview's items and counting rules are those of the main session's preview_scope_budget.py (imported, not
changed): K_ALLOW = 1.5 on LUTs and flip-flops, rounded up to 50. The lean variant drops the minimum/maximum
decimation, compares the trigger level on the 8 most significant bits, and adds near-rail counters (top 4 bits all
ones or all zeros) per channel so that the range can be checked at the full rate without min/max. The RTSA design
points come from rtsa_budget.py with the front-end variants of rtsa_frontend_merge.py. Nothing is a synthesis result.

Reference points: Tektronix TDS1000B/TDS2000B, "Record Length 2.5K points at all time bases on all models"
(tek2000ds.pdf, p. 3); the DHO's plot area, about 970 pixels wide (OOS phosphor maps).
"""

import sys
from math import ceil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling budget scripts of this archive
import dhr_budget as dhr  # noqa: E402
import preview_scope_budget as pv  # noqa: E402
import rtsa_budget as rb  # noqa: E402
import rtsa_frontend_merge as fm  # noqa: E402

add, times, adder, comparator, mux, reg, bram, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator, dhr.mux,
                                                       dhr.reg, dhr.bram, dhr.lump)
BITS_PER_CLOCK = 96  # 8 samples x 12 bit
DEVICE = rb.DEVICE  # XC7Z015: 46,200 LUT, 92,400 FF, 160 DSP, 95 BRAM36


def lutram_luts(depth, width=BITS_PER_CLOCK):
    """LUTs of a simple dual-port distributed RAM: about depth/64 x 2 LUTs per bit (RAM64X1D blocks)."""
    return ceil(depth / 64) * 2 * width


def lean_items(depth_clocks):
    """The preview reduced to its job (range, coupling, offset): 1-in-N only, 8-bit trigger, near-rail counters."""
    aw = max(1, (depth_clocks - 1).bit_length())
    return [
        ("Trigger: level and re-arm comparisons on 8 samples, 8 most significant bits", times(16, comparator(8))),
        ("Trigger: source lanes and first crossing", lump(30, 20)),
        ("Trigger: level, hysteresis, slope and source registers", reg(48)),
        ("Trigger: auto timeout, pre- and post-trigger counters, hold-off", add(adder(32), times(2, adder(16)),
                                                                                adder(24))),
        ("Trigger: state machine (auto, normal, single)", lump(60, 60)),
        ("Decimation, one sample in N: counter and lane selection", add(adder(24), lump(36, 16))),
        ("Near-rail flags: top 4 bits all ones or all zeros, 8 lanes x 2", lump(16, 0)),
        ("Near-rail flags: lanes to channels, sticky flags", add(lump(8, 0), reg(4))),
        ("Near-rail counters, 4 x 16 bit", times(4, adder(16))),
        (f"Record: {depth_clocks} clocks x 96 bit in block RAM", bram(depth_clocks, 96)),
        ("Record: write address, trigger address, stop logic", add(adder(aw), reg(aw), lump(40, 20))),
        ("Read-out into the DMA as a packet type: read address, 96 to 64 bit", add(adder(aw), lump(60, 100))),
        ("Clock count at the trigger, 48 bit", reg(48)),
        ("Host registers, 8 x 32 bit, with read-back", add(reg(256), mux(8, 32))),
    ]


def snapshot_items(depth_clocks, in_bram=True):
    """A plain snapshot of the samples the RTSA already receives (one channel, 8 per clock): no trigger, no
    decimation; the host arms it, it writes the next depth_clocks clocks, the host reads it through the DMA."""
    aw = max(1, (depth_clocks - 1).bit_length())
    record = (bram(depth_clocks, 96) if in_bram else lump(lutram_luts(depth_clocks), 0))
    where = "block RAM" if in_bram else "distributed RAM (RAM64X1D count)"
    return [
        (f"Record: {depth_clocks} clocks x 96 bit in {where}", record),
        ("Record: write address, arm and done", add(adder(aw), lump(20, 10))),
        ("Read-out into the DMA as a packet type: read address, 96 to 64 bit", add(adder(aw), lump(60, 100))),
        ("Near-rail flags: top 4 bits all ones or all zeros, 8 lanes x 2, OR to one flag", lump(16 + 4, 1)),
        ("Near-rail counter, 24 bit", adder(24)),
        ("Host registers, 2 x 32 bit, with read-back", add(reg(64), mux(2, 32))),
    ]


def block(items):
    raw = add(*[p for _, p in items])
    return raw, dhr.allowed(raw)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("Record memory per length (written 96 bit wide at the full rate):")
    print("| Record | samples in all | depth (clocks) | BRAM36 | bit count / 36,864 | or LUTs as RAM |")
    for name, samples in [("256 per channel, four channels", 1024), ("1k per channel, four channels", 4096),
                          ("2k per channel, four channels (8 k in all)", 8192),
                          ("2.5k per channel, four channels (TDS1000B/2000B class)", 10240),
                          ("4k per channel, four channels (16 k in all)", 16384)]:
        depth = samples // 8
        print(f"| {name} | {samples:,} | {depth} | {bram(depth, 96)[3]} | {samples * 12 / 36864:.2f} | "
              f"{lutram_luts(depth):,} |")

    variants = {}
    print("\nThe main session's preview at 512 clocks (1k per channel), item by item (raw LUT, FF, DSP, BRAM36):")
    for d, p in pv.preview_items(512):
        print(f"  {p[0]:>4}, {p[1]:>4}, {p[2]}, {p[3]}  {d}")
    for label, depth in (("as counted, 16 k samples", 2048), ("as counted, 1k per channel", 512)):
        raw, alw = block(pv.preview_items(depth))
        variants[label] = alw
        print(f"Preview {label}: raw {raw[0]:,} LUT -> {alw[0]:,} LUT, {alw[1]:,} FF, {alw[3]} BRAM36")
    print("\nLean preview at 512 clocks, item by item:")
    for d, p in lean_items(512):
        print(f"  {p[0]:>4}, {p[1]:>4}, {p[2]}, {p[3]}  {d}")
    raw, alw = block(lean_items(512))
    variants["lean, 1k per channel"] = alw
    print(f"Preview lean, 1k per channel: raw {raw[0]:,} LUT -> {alw[0]:,} LUT, {alw[1]:,} FF, {alw[3]} BRAM36")
    for label, in_bram in (("snapshot of the RTSA input, 1k, BRAM", True),
                           ("snapshot of the RTSA input, 1k, LUT RAM", False)):
        print(f"\n{label}, item by item:")
        for d, p in snapshot_items(128, in_bram):
            print(f"  {p[0]:>4}, {p[1]:>4}, {p[2]}, {p[3]}  {d}")
        raw, alw = block(snapshot_items(128, in_bram))
        variants[label] = alw
        print(f"Snapshot: raw {raw[0]:,} LUT -> {alw[0]:,} LUT, {alw[1]:,} FF, {alw[3]} BRAM36")
    for k, v in variants.items():
        print(f"  {k}: {100 * v[0] / DEVICE['LUT']:.1f} % of LUTs, {100 * v[3] / DEVICE['BRAM36']:.1f} % of BRAM36")

    saved = dict(rb.FRONT_END)
    for vname in ("V0 as counted", "V1 half-band, droop per column"):
        rb.FRONT_END.update(fm.VARIANTS[vname])
        print(f"\nRTSA design points, front end {vname}; LUT % / BRAM36 % and verdict (>80 tight, >85 over):")
        print("| Point | no preview | " + " | ".join(variants) + " |")
        for name, r, n, opt, c, rows, iq in fm.points()[:6]:
            d = rb.design(name, r, n, opt, c, rows, iq=iq)
            cells = [d["tot"]] + [add(tuple(d["tot"]), v) for v in variants.values()]
            out = []
            for t in cells:
                p = [100 * t[0] / DEVICE["LUT"], 100 * t[2] / DEVICE["DSP"], 100 * t[3] / DEVICE["BRAM36"]]
                w = max(p)
                v = "over" if w > rb.LIMIT else ("tight" if w > 80 else "fits")
                out.append(f"{p[0]:.1f} / {p[2]:.1f} ({t[3]:.1f}) {v}")
            print(f"| {name} | " + " | ".join(out) + " |")
    rb.FRONT_END.clear()
    rb.FRONT_END.update(saved)

    print(f"\nDisplay: about 970 columns; 1k samples at full rate span {1024 / 1.25e9 * 1e6:.2f} us (one channel) "
          f"or {1024 / 312.5e6 * 1e6:.2f} us (each of four)")
    print(f"Read-out of 4 x 1k samples (16 bit each): {4096 * 2 * 30 / 1e6:.2f} MB/s at 30 records/s")


if __name__ == "__main__":
    main()
