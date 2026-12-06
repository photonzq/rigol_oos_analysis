"""Scratch checks for the RTSA plan fixes: imports the plan's budget modules without plotting and prints the numbers
the proposed text uses. Run with -B so that no bytecode is written next to the scripts."""

import sys
from math import ceil, log10

sys.path.insert(0, r"<notes folder>/scripts_archive")
import numpy as np  # noqa: E402

import rtsa_budget as rb  # noqa: E402
import rtsa_frontend_merge as m  # noqa: E402

DEV = rb.DEVICE

print("1. Item 1: window-after-FFT buffer")
for n in (2048, 8192):
    win = ceil(9 * n * 1.25 / rb.BRAM_BITS)
    buf16 = ceil(16 * n / rb.BRAM_BITS)
    buf40 = ceil(40 * n / rb.BRAM_BITS)
    print(f"  N {n}: window table {win} (exact {9 * n * 1.25 / rb.BRAM_BITS:.3f}), 16-bit buffer {buf16} "
          f"({16 * n / rb.BRAM_BITS:.3f}), sum {win + buf16}; 40-bit buffer {buf40} ({40 * n / rb.BRAM_BITS:.3f})")

print("\n2. Item 2: adders of the binomial stages, a = 7 per output per rail")
for stages, outs in ((3, (4, 2, 1)), (2, (4, 2))):
    print(f"  {stages} stages: outputs per clock {outs}, adders I and Q = 2 x 7 x {sum(outs)} = {2 * 7 * sum(outs)}")

print("\n3. Item 3: P1 DSP with and without fosphor's average DSP, per front-end variant")
saved_p = rb.MAP_ENGINE_P
saved_fe = dict(rb.FRONT_END)
for vname, fe in m.VARIANTS.items():
    rb.FRONT_END.update(fe)
    for mp in ((1500, 2000, 2, 1), (1500, 2000, 3, 1)):
        rb.MAP_ENGINE_P = mp
        d = rb.design("P1", 16, 2048, "P", 512, 256)
        t, p = d["tot"], d["pct"]
        print(f"  {vname}: P engine DSP {mp[2]}: P1 DSP {t[2]:.0f} = {p[2]:.4f} % -> '{p[2]:.0f} %', "
              f"LUT {p[0]:.0f} %, BRAM {p[3]:.0f} %, {d['verdict']}")
rb.MAP_ENGINE_P = saved_p
rb.FRONT_END.clear()
rb.FRONT_END.update(saved_fe)
print("  breakdown at V0: front end", rb.FRONT_END[16][2], "+ FFT engine", rb.fft_engine(2048)[2],
      "+ levels", rb.LOGCOL[2], "+ rise/decay 2 + average 1")
print(f"  format of 62.5: '{np.float64(62.5):.0f}', 31.875: '{np.float64(31.875):.0f}', 39.375: "
      f"'{np.float64(39.375):.0f}'")

print("\n4. Item 3: two more DSP per engine (20-bit squares) - do verdicts change?")
saved_engine = rb.fft_engine


def engine_plus2(n):
    e = saved_engine(n)
    return (e[0], e[1], e[2] + 2, e[3])


for vname, fe in m.VARIANTS.items():
    rb.FRONT_END.update(fe)
    for name, r, n, opt, c, rows, iq in m.points():
        rb.fft_engine = saved_engine
        a = rb.design(name, r, n, opt, c, rows, iq=iq)
        rb.fft_engine = engine_plus2
        b = rb.design(name, r, n, opt, c, rows, iq=iq)
        flag = "" if a["verdict"] == b["verdict"] else "  <-- VERDICT CHANGES"
        print(f"  {vname[:2]} {name}: DSP {a['tot'][2]:.0f} ({a['pct'][2]:.1f} %) -> {b['tot'][2]:.0f} "
              f"({b['pct'][2]:.1f} %), verdict {a['verdict']} -> {b['verdict']}{flag}")
rb.fft_engine = saved_engine
rb.FRONT_END.clear()
rb.FRONT_END.update(saved_fe)

print("\n5. Item 3: noise per bin per I or Q, full-scale tone just fits, by output width")
for n in (1024, 2048, 8192):
    s16 = 32767 * 10 ** (rb.noise_per_bin(16, n) / 20) / np.sqrt(2)
    for bits, scale in ((16, 1), (18, 4), (20, 16)):
        s = scale * s16
        rise = 10 * log10(1 + (1 / 12) / s ** 2)
        print(f"  N {n}, {bits} bit: {s:.2f} LSB rms, rounding raises the floor by {rise:.3f} dB")

print("\n6. Item 6: spectra per frame at 30 frames/s")
for r, n in ((16, 2048), (8, 1024)):
    s = rb.chain(r, n)["spectra"]
    print(f"  R {r}, N {n}: S {s:,.2f}, per frame {s / 30:,.2f}")
print("  F readout at 125 MHz, N 1024, 640 x 192:",
      f"{2 * 640 * 192 * rb.chain(8, 1024)['spectra'] / 255 / 1e6:.1f} MB/s")
print("  live I/Q at R 16:", 4 * rb.F_S / 16 / 1e6, "MB/s; at R 8:", 4 * rb.F_S / 8 / 1e6, "MB/s")

print("\n7. Item 7: bins outside the span")
for n in (1024, 2048):
    print(f"  N {n}: span bins int(0.8 N) = {int(0.8 * n)}, outside {n - int(0.8 * n)}, per edge {0.1 * n}")

print("\n8. Item 8: LUT share before any map at 125 MHz with I/Q, per front end, options F and H")
for vname, fe in m.VARIANTS.items():
    rb.FRONT_END.update(fe)
    for opt in ("F", "H"):
        vals = []
        for n in (1024, 2048, 4096, 8192):
            lut = rb.other_lut(8, n, opt, True)
            cols = 512 if opt == "F" else 1024
            bram = rb.other_bram(8, n, opt, True, cols)
            vals.append(f"N {n}: {100 * lut / DEV['LUT']:.1f} % LUT, B_other {bram}")
        print(f"  {vname[:2]} {opt}: " + "; ".join(vals))
rb.FRONT_END.clear()
rb.FRONT_END.update(saved_fe)
