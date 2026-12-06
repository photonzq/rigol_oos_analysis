"""Closed-form numbers for the final board variants (no circuit simulation).

All noise is referred to the preamp output in step units (V rms) for a
trapezoid of rise tr and flat top tf, with digital deconvolution of the
board's CR pole (factor K = 1/tr + (tr/3 + tf/2)/td^2 for white noise
added after the CR).  Random-walk terms from a noise current i into the
CR node use i/C * sqrt(tr/3 + tf/2).  Divide by the CR attenuation 'att'
where the source sits after the CR.
"""
import numpy as np

FOURKT = 4 * 1.380649e-23 * 295.0
tf = 0.2e-6

def K(tr, td):
    return 1 / tr + (tr / 3 + tf / 2) / td ** 2

def rw(i, C, tr):
    return i / C * np.sqrt(tr / 3 + tf / 2)

def johnson(R):
    return np.sqrt(FOURKT * R)

dets = {"FAST SDD 3.6 uV/eV": (3.6e-6, {1e-6: 4.0 * 3.65, 4e-6: 3.1 * 3.65, 25.6e-6: None}),
        "0.05 pF CSA 0.878 uV/eV": (0.878e-6, {1e-6: 4.0 * 3.65, 4e-6: 3.1 * 3.65, 25.6e-6: None}),
        "Si-PIN 1 uV/eV": (1e-6, {1e-6: None, 4e-6: None, 25.6e-6: 10 * 3.65})}

def report(name, comps, tr):
    tot = np.sqrt(sum(v ** 2 for v in comps.values()))
    parts = "  ".join(f"{k} {v*1e6:5.2f}" for k, v in comps.items())
    line = f"  {name:34s} tr={tr*1e6:5.1f}us: {parts} -> {tot*1e6:5.2f} uV"
    eV = []
    for dn, (S, sig) in dets.items():
        sE = sig.get(tr)
        if sE:
            add = tot / S
            eV.append(f"{dn}: {add:5.2f} eV ({100*add**2/sE**2:4.1f}% of var)")
    print(line)
    if eV:
        print("        " + "; ".join(eV))
    return tot

Ro = 100.0  # XR100 output resistor (DP5 User Manual p.16); used for all preamps here
for tr in (1e-6, 4e-6, 25.6e-6):
    print(f"\n=== tr = {tr*1e6} us ===")
    # A0/A1: R1=1.00k series, C1=330p, R2=9.09k shunt
    R1, C1, R2 = 1.00e3, 330e-12, 9.09e3
    att = R2 / (R2 + R1 + Ro)
    td = (R1 + R2 + Ro) * C1
    base = {"R1": johnson(R1) / np.sqrt(tr),
            "R2": rw(np.sqrt(FOURKT / R2), C1, tr) / att}
    report("A0 passive, at scope input", dict(base), tr)
    for op, en, inn in (("ADA4841", 2.1e-9, 1.4e-12), ("OPA828", 4.0e-9, 1.2e-15)):
        c = dict(base)
        c["en"] = en * np.sqrt(K(tr, td)) / att
        c["in"] = rw(inn, C1, tr) / att
        report(f"A1 + {op} follower", c, tr)
    # B: U1 ADA4898 follower, R3=100, C1=6.8n, R2=374 (3.2us) or 2.87k (20us); U2 ADA4897 G=4 (Rf=300,Rg=100); U3 OPA698
    for R2b in (374.0, 2.87e3):
        R3, C1b = 100.0, 6.8e-9
        attb = R2b / (R2b + R3)
        tdb = (R2b + R3) * C1b
        c = {"U1": 0.9e-9 / np.sqrt(tr),
             "R3": johnson(R3) / np.sqrt(tr),
             "R2": rw(np.sqrt(FOURKT / R2b), C1b, tr) / attb,
             "U2en": np.sqrt(1.0e-9 ** 2 + FOURKT * 75.0) * np.sqrt(K(tr, tdb)) / attb,
             "U2in": rw(2.8e-12, C1b, tr) / attb,
             "U3": 4.0e-9 / 4 * np.sqrt(K(tr, tdb)) / attb}
        report(f"B buffered, td={tdb*1e6:4.1f}us, G=4x4", c, tr)
    # C: DC-coupled inverting G=4: Rin=249, Rf=1k, U2 ADA4897; U1 ADA4898; no CR
    c = {"U1": 0.9e-9 / np.sqrt(tr),
         "Rin": johnson(249.0) / np.sqrt(tr),
         "Rf": johnson(1e3) / 4 / np.sqrt(tr),
         "U2en": 1.0e-9 * 5 / 4 / np.sqrt(tr)}
    report("C DC-coupled, G=4", c, tr)

print("\nHigh-frequency poles:")
print(f"  A0 at scope input: R=(R1+Ro)||R2 = {1/(1/1100+1/9090):.0f} ohm, C=15+3+2 pF -> f = {1/(2*np.pi*(1/(1/1100+1/9090))*20e-12)/1e6:.1f} MHz")
print(f"  A1/B output: 49.9 ohm with 0.5 m RG-316 (~48 pF) + 15 pF -> f = {1/(2*np.pi*49.9*63e-12)/1e6:.1f} MHz")

print("\nBaseline shift and pile-up wander at a CR output (FAST SDD, G=1, 6 keV, h = 21.6 mV):")
h = 3.6e-3 * 6
for r in (1e4, 1e5, 1e6):
    for td in (1.6e-6, 3.2e-6, 20e-6):
        print(f"  r={r:8.0f}/s td={td*1e6:4.1f}us: mean {r*h*td*1e3:6.1f} mV, rms {h*np.sqrt(r*td/2)*1e3:5.1f} mV; reset every {2.05/(r*h)*1e6:7.1f} us")

print("\nRamp slopes (V/s at the preamp output, 6 keV photons):")
for name, S in (("FAST SDD 3.6 mV/keV", 3.6e-3), ("Si-PIN 1 mV/keV", 1e-3), ("0.05 pF 0.878 mV/keV", 0.878e-3)):
    for r in (1e4, 1e5, 1e6):
        print(f"  {name:22s} r={r:8.0f}: {r*6*S:9.1f} V/s")

print("\nServo variant (C): mean offset G*s*tau_s and Poisson wander G*h*sqrt(r*tau_s/2), FAST SDD, G=1:")
for r in (1e3, 1e4, 1e5):
    s = r * h
    for ts in (20e-6, 100e-6, 1e-3):
        print(f"  r={r:7.0f} tau_s={ts*1e6:6.0f}us: mean {s*ts*1e3:8.1f} mV, rms {h*np.sqrt(r*ts/2)*1e3:7.1f} mV")
