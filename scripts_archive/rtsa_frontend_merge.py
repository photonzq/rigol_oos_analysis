"""Can the RTSA front end's filtering and equalising move downstream to save resources? Applies the front-end variants
of dhr_merge_options.py (the main session's numbers of 26 Nov 2026) to the design points of RTSA_implementation_plan.md
and weighs the merges particular to a spectrum analyser.

Variants of the front end (LUT, FF, DSP, BRAM36 with the 1.5 allowance):
- V0, as counted: NCO, 16 mixer products, polyphase CIC, 48-tap FIR that decimates by 2 and corrects the CIC droop.
- V1, the droop correction moved after the FFT into a per-column dB offset of the level stage (Eq. 6), so that the
  decimate-by-2 filter can be a half-band (47 taps, 12 multipliers per output, 60 dB): dhr_merge_options.py for
  R_tot = 16; for R_tot = 8 the same half-band items on the counted R_tot = 8 front end (FIR coefficients 432 FF and
  its control replaced by 12 x 18 bit + 100 FF, 48 DSP by 24). The offset table, C entries of 16 bit in distributed
  RAM, adds about 200 LUTs to the level logic.
- V2, V1 with the polyphase CIC adders in DSP48E1 slices in SIMD mode (two 24-bit adds per slice):
  dhr_merge_options.py.
Rejected merges, with the block RAM they would cost (block RAM binds first in this plan):
- dropping the decimate-by-2 filter and keeping only the inner part of a twice as fast, twice as long FFT;
- applying the Hann window after the FFT (a three-tap kernel across neighbouring bins), which needs the natural-order
  buffer to hold complex values instead of 16-bit levels.
"""

from math import ceil

import rtsa_budget as rb

VARIANTS = {
    "V0 as counted": {16: (4800, 5700, 40, 4), 8: (4300, 5200, 64, 4)},
    "V1 half-band, droop per column": {16: (4800 + 200, 5400, 28, 4), 8: (4300 + 200, 4900, 40, 4)},
    "V2 V1 + CIC adders in DSP": {16: (1250 + 200, 1850, 77, 4), 8: (1250 + 200, 1850, 82, 4)},
}


def points():
    return [("F1", 16, 2048, "F", 512, 256, False), ("F2", 16, 2048, "F", 512, 192, True),
            ("F3", 8, 2048, "F", 512, 128, False), ("P1", 16, 2048, "P", 512, 256, False),
            ("H1", 16, 8192, "H", 1024, 0, True), ("H2", 8, 4096, "H", 1024, 0, False),
            ("H, 125 MHz, N 2048, I/Q capture", 8, 2048, "H", 1024, 0, True),
            ("H, 125 MHz, N 4096, I/Q capture", 8, 4096, "H", 1024, 0, True),
            ("F, 125 MHz, N 2048, 384 x 192, I/Q capture", 8, 2048, "F", 384, 192, True)]


def main():
    saved = dict(rb.FRONT_END)
    for vname, fe in VARIANTS.items():
        rb.FRONT_END.update(fe)
        print(f"\n{vname}: front end R16 {fe[16]}, R8 {fe[8]}")
        print("| Point | LUTs | DSP48E1 | BRAM36 | Verdict |")
        for name, r, n, opt, c, rows, iq in points():
            d = rb.design(name, r, n, opt, c, rows, iq=iq)
            t, p = d["tot"], d["pct"]
            print(f"| {name} | {t[0]:,.0f} ({p[0]:.0f} %) | {t[2]:.0f} ({p[2]:.0f} %) | {t[3]:.0f} ({p[3]:.0f} %) | "
                  f"{d['verdict']} |")
    rb.FRONT_END.clear()
    rb.FRONT_END.update(saved)

    print("\nRejected: no decimate-by-2 filter. The CIC alone rejects 60 dB only up to 0.2 of its output rate")
    print("(dhr_merge_options.py, item 2), so for the same span the FFT runs on twice the rate with twice the length:")
    for n in (2048, 4096, 8192):
        now = rb.fft_engine(n)[3] + rb.reorder(n)[3]
        alt = 2 * (rb.fft_engine(2 * n)[3] + rb.reorder(2 * n)[3])
        print(f"  span 62.5 MHz, N {n}: FFT and order buffer {now} BRAM36 -> {alt} BRAM36 with two engines of "
              f"{2 * n} (+{alt - now}), against 24 DSP saved")
    print("\nRejected: Hann window after the FFT. Saves the window table (9N bit) and 2 DSP per engine, but the")
    print("natural-order buffer must then hold complex values (2 x 20 bit) instead of 16-bit levels:")
    for n in (2048, 8192):
        table = ceil(9 * n * 1.25 / rb.BRAM_BITS)  # window table with the quarter for packing of Eq. (7)
        before = rb.reorder(n)[3] + table
        after = ceil(40 * n / rb.BRAM_BITS)
        print(f"  N {n}: level buffer {rb.reorder(n)[3]} + window table {table} = {before} BRAM36 -> complex buffer "
              f"{after} BRAM36 ({after - before:+} per engine)")
    print("\nDroop to correct per column (from dhr_merge_options.py): -2.85 dB at the 62.5 MHz span's edge, "
          "-2.72 dB at 125 MHz; the analog front end's response can share the same table.")
    span_125_with_iq()


def span_125_with_iq():
    """The 125 MHz span with I/Q capture at every FFT length, under each front end (Sections 3 and 8): option H
    (LUT shares behind Section 8's "88 % or more"), option F with a 512 x 128 map, and option F's largest maps at
    N = 1024 with the CIC adders in DSP slices."""
    saved = dict(rb.FRONT_END)
    print("\n125 MHz span with I/Q capture, LUT % / BRAM36 (verdict):")
    print("| Front end | Option | N = 1024 | 2048 | 4096 | 8192 |")
    for vname, fe in VARIANTS.items():
        rb.FRONT_END.update(fe)
        for opt, cols, rows in (("H", 1024, 0), ("F", 512, 128)):
            cells = []
            for n in (1024, 2048, 4096, 8192):
                d = rb.design("x", 8, n, opt, cols, rows, iq=True)
                cells.append(f"{d['pct'][0]:.1f} % / {d['tot'][3]:.0f} ({d['verdict']})")
            print(f"| {vname[:2]} | {opt}{'' if opt == 'H' else f' {cols} x {rows}'} | " + " | ".join(cells) + " |")
    rb.FRONT_END.update(VARIANTS["V2 V1 + CIC adders in DSP"])
    print("Option F at N = 1024 with the CIC adders in DSP slices, by map size:")
    for cols, rows in ((512, 128), (512, 192), (768, 128), (640, 160), (640, 192), (512, 256)):
        d = rb.design("x", 8, 1024, "F", cols, rows, iq=True)
        print(f"  {cols} x {rows}: LUT {d['pct'][0]:.1f} %, BRAM36 {d['tot'][3]:.0f} ({d['pct'][3]:.1f} %), "
              f"{d['verdict']}")
    rb.FRONT_END.clear()
    rb.FRONT_END.update(saved)


if __name__ == "__main__":
    main()
