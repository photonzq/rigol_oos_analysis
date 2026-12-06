"""Arithmetic check of the lock-in plan's Section 6 figures from copies of the budget scripts (no figure drawn)."""
import sys
from math import ceil
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "mods"))
import lockin_extref_budget as lb  # noqa: E402

dhr = lb.dhr
DEV = [lb.DEVICE[k] for k in lb.DEVICE]


def show(label, t):
    t = list(t)
    t[3] = ceil(t[3])
    p = [100 * t[i] / DEV[i] for i in range(4)]
    print(f"  {label}: " + ", ".join(f"{t[i]:,.0f} ({p[i]:.2f} %)" for i in range(4)) + f" -> {dhr.verdict(p)}")


print("Design points")
for f in ("A", "B"):
    for moved in (False, True):
        print(f"front {f}, {'moved' if moved else 'as counted'}")
        for k, t in lb.points(f, moved).items():
            show(k, t)

print("\nRaw NCO blocks")
nco4 = lb.raw(lb.NCO4)
nco2 = lb.raw(lb.NCO2)
print("  NCO4 raw", nco4, " allowed alone", lb.allowed(nco4))
print("  NCO2 raw", nco2, " allowed alone", lb.allowed(nco2))
print("  MIX2 raw", lb.raw(lb.MIX2), " MIX4 raw", lb.raw(lb.MIX4))
print("  DEC raw", lb.DEC, " DEC_DSP", lb.DEC_DSP)

a2 = lb.allowed(lb.add(lb.raw(lb.NCO4), lb.raw(lb.MIX2), lb.times(2, lb.DEC)))
a2h = lb.allowed(lb.add(lb.raw(lb.NCO4), nco4, lb.raw(lb.MIX2), lb.times(2, lb.DEC)))
print("\nFront A 2ch as counted", a2, " with a second NCO4 inside the allowance", a2h, " diff", lb.sub(a2h, a2))
a2m = lb.allowed(lb.add(lb.raw(lb.NCO4), lb.raw(lb.MIX2), lb.times(2, lb.DEC_DSP)))
a2mh = lb.allowed(lb.add(lb.raw(lb.NCO4), nco4, lb.raw(lb.MIX2), lb.times(2, lb.DEC_DSP)))
print("Front A 2ch moved", a2m, " with a second NCO4", a2mh, " diff", lb.sub(a2mh, a2m))
a4 = lb.allowed(lb.add(lb.raw(lb.NCO2), lb.raw(lb.MIX4), lb.times(4, lb.DEC)))
a4h = lb.allowed(lb.add(lb.raw(lb.NCO2), nco2, lb.raw(lb.MIX4), lb.times(4, lb.DEC)))
print("Front A 4ch", a4, " with a second NCO2", a4h, " diff", lb.sub(a4h, a4))
a4m = lb.allowed(lb.add(lb.raw(lb.NCO2), lb.raw(lb.MIX4), lb.times(4, lb.DEC_DSP)))
a4mh = lb.allowed(lb.add(lb.raw(lb.NCO2), nco2, lb.raw(lb.MIX4), lb.times(4, lb.DEC_DSP)))
print("Front A 4ch moved", a4m, " with a second NCO2", a4mh, " diff", lb.sub(a4mh, a4m))

print("\nDesign points with the harmonic NCO added to front A")
for moved in (False, True):
    base = lb.points("A", moved)
    d2 = lb.sub(a2mh, a2m) if moved else lb.sub(a2h, a2)
    d4 = lb.sub(a4mh, a4m) if moved else lb.sub(a4h, a4)
    for k, t in base.items():
        extra = d4 if k == "L5" else (d2 if k != "L4" else (0, 0, 0, 0))
        show(f"{k} {'moved' if moved else 'counted'} +NCO", lb.add(t, extra))

print("\nCore items")
for desc, part in lb.BLOCKS[lb.CORE_NAME]:
    print(" ", desc, part)
print("  core raw", lb.raw(lb.CORE_NAME), " allowed", lb.CORE)
print("  harmonic front A raw", lb.raw(lb.HARM), " allowed with DEC", lb.FRONTS["A"]["harmonic"])
print("  front B harmonic", lb.FRONTS["B"]["harmonic"])
print("  DDS", dhr.DDS, " DDR3", dhr.DDR3_X16, " DDR3 logic", dhr.B["DDR3 capture logic"])
print("  stream formatter", dhr.B["stream formatter"], " DAC out", dhr.B["DAC output stage"],
      " AUX", dhr.B["AUX OUT sigma-delta"])
print("  back end real raw", lb.BACKEND_RAW)
for desc, part in lb.sf.backend_items_real():
    print("    ", desc, part)
