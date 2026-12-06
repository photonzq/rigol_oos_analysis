"""Print the block figures and design-point totals that the DDC plan's text quotes, by importing the archived budget
scripts without calling their drawing functions (nothing is written)."""

import sys
from math import ceil, log10, sin, pi

SA = r"<notes folder>\scripts_archive"
sys.path.insert(0, SA)
sys.dont_write_bytecode = True

import dhr_budget as d  # noqa: E402
import dhr_shared_front as sf  # noqa: E402

print("== dhr_budget: raw sums per BLOCKS entry")
for name in d.BLOCKS:
    print(f"  {name}: {d.raw(name)}")
print("\n== dhr_budget: block figures B")
for k, v in d.B.items():
    print(f"  {k}: {v}")
print("\n== dhr_budget: design points")
for name, (base, items) in d.POINTS.items():
    t = list(d.total(base, items))
    t[3] = ceil(t[3])
    named = [k for k, _ in items]
    print(f"  {name}: {t}  items={items}")

print("\n== D1 and D2 without the AUX modulator")
for key in ("D1: 2 narrowband DDCs + hi-res + DAC output + DDR3", "D2: 4 narrowband DDCs + DAC output"):
    base, items = d.POINTS[key]
    t_all = d.total(base, items)
    t_noaux = d.total(base, [(k, n) for k, n in items if k != "AUX OUT sigma-delta"])
    print(f"  {key}: with {t_all[0]}, without AUX {t_noaux[0]}, difference {t_all[0] - t_noaux[0]}")

print("\n== wideband DDC itemized")
nco = d.raw("NCO, eight phases per clock (one DDC)")
wbdec = d.raw("Wideband decimator: polyphase CIC N = 5 by 8, FIR 48 taps / 2, half-band (one DDC)")
print("  NCO raw", nco, " decimator raw", wbdec, " mixer 16 DSP")
tot = d.add(nco, d.dsp(16), wbdec)
print("  raw total", tot, " allowed", d.allowed(tot))
for desc, rule, part in d.BLOCKS["Wideband decimator: polyphase CIC N = 5 by 8, FIR 48 taps / 2, half-band (one DDC)"]:
    print(f"    {desc} | {rule} | {part}")
# the front end without the optional half-band, rounding, FIFO and counter (Section 6.1's RTSA sentence)
fe = d.add(nco, d.dsp(16), d.times(98, d.adder(24)), d.lump(50, 0), d.dsp(24), d.times(2, d.srl(48, 32)),
           d.reg(432), d.lump(100, 100))
print("  front end, FIR form, raw", fe, " allowed", d.allowed(fe))

print("\n== dhr_shared_front blocks")
bl = sf.blocks()
for k, v in bl.items():
    print(f"  {k}: {v}")
base = sf.lockin_base()
print("\n  lockin_base (image without its DDCs):", base)
print("  parts: infra", d.INFRASTRUCTURE, " DDS", d.DDS, " DAC", d.B["DAC output stage"], " AUX",
      d.B["AUX OUT sigma-delta"], " formatter", d.B["stream formatter"], " preview", sf.PREVIEW)
print("  five blocks without the infrastructure:",
      d.add(d.DDS, d.B["DAC output stage"], d.B["AUX OUT sigma-delta"], d.B["stream formatter"], sf.PREVIEW))
for name, c in sf.lockin_images(bl).items():
    t = d.add(base, c)
    print(f"  {name}: DDC part {c}, image {t}")

print("\n== word widths, Eqs. (6)-(8)")
N_FS = -49.2
for m in (1, 2, 4):
    f_ch = 1.25e9 / m
    for B in (7629.39, 15258.8, 8.09e3, 1e3, 1.0):
        s = -N_FS + 10 * log10(f_ch / (2 * B))
        print(f"  m={m} B={B:10.2f} Hz: 10log10 term {10 * log10(f_ch / (2 * B)):.3f}, SNR {s:.2f} dB, "
              f"ENOB {(s - 1.76) / 6.02:.2f}")
w16, w24, w32 = 6.02 * 16 + 1.76, 6.02 * 24 + 1.76, 6.02 * 32 + 1.76
print(f"  words: 16 bit {w16:.2f} dB, 24 bit {w24:.2f} dB, 32 bit {w32:.2f} dB")
for w, lab in ((w16, 16), (w24, 24)):
    B = 1.25e9 / (2 * 10 ** ((w + N_FS) / 10))
    print(f"  Eq. (6) reaches the {lab}-bit word's {w:.2f} dB at B = {B:.4g} Hz (one-channel mode)")
    for m in (2, 4):
        B = 1.25e9 / m / (2 * 10 ** ((w + N_FS) / 10))
        print(f"     m={m}: B = {B:.4g} Hz")
f_low = 156.25e6 / (2 * 4096)
print(f"  lowest rate f_clk/(2*4096) = {f_low:.2f} Sa/s; 0.4 f_out = {0.4 * f_low:.2f} Hz; 0.8 f_out = {0.8 * f_low:.2f}")

print("\n== Eq. (21), CIC alone, beta = 0.2 and smaller")
for beta in (0.4, 0.25, 0.2, 0.1, 0.05):
    a = 100 * log10(abs(sin((1 - beta) * pi) / ((1 - beta) * pi)))
    print(f"  beta {beta}: {a:.1f} dB")
