"""Closed-form evaluation of vendor SPICE parameters for diode-connected BJTs
(base tied to collector, V_BC = 0) and JFET-type diodes.  No circuit simulation:
single-junction Gummel-Poon / diode equations evaluated at fixed bias.

Columns:
  I_user   : user's formula at 25 C with model values as given:
             IS*exp(V/(NF*Vt))*(1+1/BF) + ISE*exp(V/(NE*Vt)), Vt = 0.02569 V
  I25, I55 : SPICE3/ngspice temperature equations (TNOM per model), incl. q1 = 1/(1-V/VAR)
  V1m, V5m : terminal voltage at 1 mA and 5 mA, 25 C (IKF/VAR/RB/RE included, simple solve)
  C0       : CJE + emitter-to-(base/collector) package/pad capacitance at 0 V
  dCpair   : change of the anti-parallel pair's junction capacitance from 0 V to 0.18 V
"""
import math

k_q = 8.617333262e-5  # V/K

def vt(Tc):
    return k_q * (Tc + 273.15)

def ce_junction(V, CJ, VJ, M, FC=0.5):
    if CJ == 0:
        return 0.0
    if V < FC * VJ:
        return CJ / (1 - V / VJ) ** M
    return CJ / (1 - FC) ** (1 + M) * (1 - FC * (1 + M) + M * V / VJ)

def bjt_current(p, V, Tc, include_q1=True):
    Tn = p.get('TNOM', 27.0)
    T, T0 = Tc + 273.15, Tn + 273.15
    v = vt(Tc)
    EG, XTI, XTB = p.get('EG', 1.11), p.get('XTI', 3.0), p.get('XTB', 0.0)
    factlog = (T / T0 - 1) * EG / v + XTI * math.log(T / T0)
    bfac = (T / T0) ** XTB
    IS = p['IS'] * math.exp(factlog)
    BF = p['BF'] * bfac
    NF, NE = p.get('NF', 1.0), p.get('NE', 1.5)
    ISE = p.get('ISE', 0.0) * math.exp(factlog / NE) / bfac
    q1 = 1.0
    if include_q1 and p.get('VAR'):
        q1 = 1.0 / (1 - V / p['VAR'])
    e = math.exp(V / (NF * v))
    Ic = IS * e / q1
    Ib = IS / BF * e + ISE * math.exp(V / (NE * v))
    Isub = 0.0
    if 'SUB_IS' in p:  # substrate diode forward-biased in one of the two orientations
        Ts0 = p.get('TNOM', 27.0) + 273.15
        n = p['SUB_N']
        fl = (T / Ts0 - 1) * 1.11 / (n * v) + 3.0 / n * math.log(T / Ts0)
        Isub = p['SUB_IS'] * math.exp(fl) * math.exp(V / (n * v))
    return Ic + Ib, Isub

def user_formula(p, V=0.33, v=0.02569):
    NF, NE = p.get('NF', 1.0), p.get('NE', 1.5)
    return p['IS'] * math.exp(V / (NF * v)) * (1 + 1 / p['BF']) + p.get('ISE', 0.0) * math.exp(V / (NE * v))

def bjt_v_at(p, Itarget, Tc=25.0):
    # terminal voltage V = Vbe_int + Ie*RE + Ib*RB ; Ic reduced by qb (VAR via q1, IKF via q2)
    v = vt(Tc)
    lo, hi = 0.3, 1.2
    for _ in range(200):
        Vi = 0.5 * (lo + hi)
        NF = p.get('NF', 1.0)
        # temperature-scale IS to Tc using TNOM (small effect at 25 vs 27 C)
        Tn = p.get('TNOM', 27.0); T, T0 = Tc + 273.15, Tn + 273.15
        factlog = (T / T0 - 1) * p.get('EG', 1.11) / v + p.get('XTI', 3.0) * math.log(T / T0)
        IS = p['IS'] * math.exp(factlog)
        e = IS * math.exp(Vi / (NF * v))
        q1 = 1.0 / (1 - Vi / p['VAR']) if p.get('VAR') else 1.0
        q2 = e / p['IKF'] if p.get('IKF') else 0.0
        qb = q1 * (1 + math.sqrt(1 + 4 * q2)) / 2
        Ic = e / qb
        Ib = e / p['BF'] + p.get('ISE', 0.0) * math.exp(factlog / p.get('NE', 1.5)) * math.exp(Vi / (p.get('NE', 1.5) * v))
        Ie = Ic + Ib
        if Ie > Itarget:
            hi = Vi
        else:
            lo = Vi
    Vi = 0.5 * (lo + hi)
    Ib = Itarget / (1 + p['BF'])
    return Vi + Itarget * p.get('RE', 0.0) + Ib * p.get('RB', 0.0)

def diode_current(d, V, Tc):
    v = vt(Tc)
    T, T0 = Tc + 273.15, d.get('TNOM', 27.0) + 273.15
    N, NR = d.get('N', 1.0), d.get('NR', 2.0)
    EG, XTI = d.get('EG', 1.11), d.get('XTI', 3.0)
    IS = d['IS'] * math.exp((T / T0 - 1) * EG / (N * v)) * (T / T0) ** (XTI / N)
    I = IS * (math.exp(V / (N * v)) - 1)
    if d.get('ISR'):
        ISR = d['ISR'] * math.exp((T / T0 - 1) * EG / (NR * v)) * (T / T0) ** (XTI / NR)
        Kgen = ((1 - V / d['VJ']) ** 2 + 0.005) ** (d['M'] / 2)
        I += ISR * (math.exp(V / (NR * v)) - 1) * Kgen
    return I

def diode_v_at(d, Itarget, Tc=25.0):
    lo, hi = 0.2, 1.5
    for _ in range(200):
        Vj = 0.5 * (lo + hi)
        if diode_current(d, Vj, Tc) > Itarget:
            hi = Vj
        else:
            lo = Vj
    return 0.5 * (lo + hi) + Itarget * d.get('RS', 0.0)

M = {}
M['BFU520A (NXP, SOT23)'] = dict(IS=71.49e-18, BF=133.81, NF=1.00, VAF=183.69, IKF=252.72e-3, ISE=89.40e-15, NE=2.50,
    VAR=2.40, RB=1.17, RE=0.59, RC=0.89, CJE=506.04e-15, VJE=0.95, MJE=0.33533, FC=0.85, TF=10.04e-12,
    CPKG=65e-15 + 95e-15 + 235e-15)
M['BFU520W (NXP, SOT323)'] = dict(M['BFU520A (NXP, SOT23)'], CPKG=45e-15 + 45e-15 + 235e-15)
M['BFR181 v3.0 (Infineon, SOT23)'] = dict(IS=9.57e-17, BF=131.1, NF=1, VAF=71.02, IKF=0.09745, ISE=1.618e-15, NE=1.692,
    VAR=4.081, RB=9.72444, RE=0.7979, RC=2.089, XTB=1.303, EG=1.11, XTI=6.548, CJE=8.287e-14, VJE=0.8281,
    MJE=0.7138, FC=0.6275, TF=1.72653e-11, TNOM=25.0, CPKG=78.5e-15 + 196.5e-15 + 15.67e-15 + 149.7e-15)
M['BFS481 T349 chip (Infineon 1996, SOT363)'] = dict(IS=1.0519e-18, BF=96.461, NF=0.90617, VAF=22.403, IKF=0.12146,
    ISE=1.2603e-14, NE=1.7631, VAR=5.1127, RB=9.9037, RE=2.1372, RC=2.2171, CJE=1.8168e-15, VJE=0.73155,
    MJE=0.43619, FC=0.99768, TF=1.7028e-11, XTB=0, EG=1.11, XTI=3, CPKG=84e-15 + 114e-15)
M['BFT25A (NXP/Philips, SOT23)'] = dict(IS=1.37749e-17, BF=85.6539, NF=0.9799, VAF=50.8049, IKF=10, ISE=2.19977e-15,
    NE=1.85715, VAR=2.49144, RB=80, RE=7.911, RC=5.3, EG=1.11, XTI=3, CJE=2.2303e-13, VJE=0.6697, MJE=0.0596638,
    TF=5.11209e-12, CPKG=2e-15 + 71e-15)
M['BFS25A (NXP/Philips, SOT323)'] = dict(M['BFT25A (NXP/Philips, SOT23)'], CPKG=2e-15)
M['BFR505 (NXP/Philips, SOT23)'] = dict(IS=1.34186e-16, BF=180, NF=0.988285, VAF=38.3491, IKF=0.15, ISE=2.78188e-14,
    NE=2.05149, VAR=2.45944, RB=20, RE=1.1719, RC=4.35, EG=1.11, XTI=3, CJE=2.84731e-13, VJE=0.6, MJE=0.303697,
    TF=7.03759e-12, CPKG=2e-15 + 71e-15)
M['BFM505 (NXP/Philips, SOT363, per transistor)'] = dict(M['BFR505 (NXP/Philips, SOT23)'], CPKG=27e-15 + 17e-15)
M['BFR92A (NXP/Philips, SOT23)'] = dict(IS=4.11877e-16, BF=102.639, NF=0.997275, VAF=62.6719, IKF=3.20054, ISE=4.01062e-15,
    NE=1.57708, VAR=3.36915, RB=10, RE=1.1645, RC=2.32, EG=1.11, XTI=3, CJE=8.90512e-13, VJE=0.6, MJE=0.25857,
    TF=1.54973e-11, CPKG=2e-15 + 71e-15)
M['BFS17 (NXP/Philips, SOT23)'] = dict(IS=2.26749e-16, BF=42.7829, NF=0.998081, VAF=30.9206, IKF=2.80682, ISE=1.25812e-11,
    NE=2.69052, VAR=13.18, RB=10, RE=0.3, RC=2.76, EG=1.11, XTI=3, CJE=8.93473e-13, VJE=0.6, MJE=0.281933,
    TF=1.037e-10, CPKG=2e-15 + 71e-15)
M['PBR941 (NXP/Philips XB510, SOT23)'] = dict(IS=4.66e-16, BF=150.4, NF=1, VAF=53.06, IKF=0.18, ISE=5.73e-14, NE=2,
    RB=12.14, RE=0.5974, RC=1.988, CJE=5.681e-13, VJE=0.6, MJE=0.4122, TF=2.037e-12, EG=1.11, XTI=3,
    CPKG=7e-15 + 80e-15 + 84e-15)
M['BFP410 v3.0 (Infineon, SOT343) B-E only'] = dict(IS=1.899e-17, BF=105.8, NF=0.9951, VAF=55.11, IKF=0.4494, ISE=7.029e-14,
    NE=2.811, VAR=3.56, RB=13.87, RE=0.3799, RC=4.224, XTB=-0.1945, EG=1.11, XTI=5.65, CJE=2.2012e-13, VJE=0.16,
    MJE=0.0865484, FC=0.5, TF=4.42467e-12, TNOM=25.0,
    CPKG=307.788e-15 + 112.531e-15 + 62.19e-15 + 64.27e-15 + 133.653e-15,
    SUB_IS=6.662e-16, SUB_N=0.9692)
M['BFU710F (NXP SiGe, SOT343F) B-E only'] = dict(IS=59.79e-18, BF=275.1, NF=0.9926, VAF=10.34, IKF=24.45e-3, ISE=24.75e-15,
    NE=2.024, VAR=4.245, RB=3.32, RE=1.841, RC=50.31, CJE=70.04e-15, VJE=0.6656, MJE=0.1099, TF=1.3236e-12,
    EG=1.11, XTI=3, TNOM=25.0, CPKG=157.58e-15 + 64.818e-15 + 130.84e-15 + 49.13e-15 + 298.9e-15)
M['MMBTH10 Fairchild model (Process 42)'] = dict(IS=69.28e-18, BF=308.6, NF=1.0, VAF=100, IKF=22.83e-3, ISE=69.28e-18,
    NE=1.197, RB=10, RC=4, XTB=1.5, EG=1.11, XTI=3, CJE=1.52e-12, VJE=0.75, MJE=0.3223, TF=135.8e-12, CPKG=0)
M['MMBTH10 Diodes Inc model'] = dict(IS=1.26e-16, BF=95.8, NF=1.0, VAF=114, IKF=24.3e-3, ISE=1.28e-12, NE=2.0, VAR=16.0,
    RE=1.51, RB=6.05, RC=0.605, XTB=1.5, CJE=6.27e-12, VJE=1.10, MJE=0.5, TF=130e-12, EG=1.12, XTI=3, CPKG=0)
M['PMBT2369 (Nexperia)'] = dict(IS=1.751e-15, NF=0.998, ISE=3.503e-16, NE=1.148, BF=121.3, IKF=0.17, VAF=57, VAR=17,
    RB=35, RE=0.729, RC=1.01, XTB=0, EG=1.11, XTI=3, CJE=3.807e-12, VJE=0.55, MJE=0.3135, TF=2.073e-10, CPKG=0)
M['BC847B (Nexperia)'] = dict(IS=1.329e-14, NF=1.005, ISE=2.542e-15, NE=1.353, BF=272, EG=1.11, XTI=0.1241,
    CJE=15.55e-12, VJE=0.6394, MJE=0.2591, TF=6.486e-10, CPKG=0)
M['BCM847BS (Nexperia, per transistor)'] = dict(IS=1.822e-14, NF=0.9932, ISE=2.894e-16, NE=1.4, BF=324.4, CJE=12.44e-12,
    VJE=0.7579, MJE=0.3656, TF=4.908e-10, XTI=3, EG=1.11, CPKG=0)

print(f"{'model':46s} {'I_user':>9s} {'I25':>9s} {'I55':>9s} {'r55/25':>6s} {'Isub25':>8s} {'Isub55':>8s} {'V1m':>6s} {'V5m':>6s} {'C0[pF]':>7s} {'dCpair':>7s} {'TF[ps]':>7s}")
for name, p in M.items():
    Iu = user_formula(p)
    I25, Is25 = bjt_current(p, 0.33, 25.0)
    I55, Is55 = bjt_current(p, 0.33, 55.0)
    V1 = bjt_v_at(p, 1e-3)
    V5 = bjt_v_at(p, 5e-3)
    FC = p.get('FC', 0.5)
    c0 = p['CJE'] + p['CPKG']
    cp0 = 2 * ce_junction(0.0, p['CJE'], p['VJE'], p['MJE'], FC)
    cp18 = ce_junction(0.18, p['CJE'], p['VJE'], p['MJE'], FC) + ce_junction(-0.18, p['CJE'], p['VJE'], p['MJE'], FC)
    print(f"{name:46s} {Iu:9.3e} {I25:9.3e} {I55:9.3e} {I55/I25:6.1f} {Is25:8.1e} {Is55:8.1e} {V1:6.3f} {V5:6.3f} {c0*1e12:7.3f} {(cp18-cp0)*1e15:6.1f}f {p['TF']*1e12:7.1f}")

print()
D = {}
D['SSTPAD10 (LIS 2026 diode model)'] = dict(IS=5.878e-15, N=1.113, RS=18.11, VJ=0.977, ISR=0.4e-12, NR=2.0, CJ0=1.34e-12, M=0.33,
    TT=10e-9, EG=1.125, XTI=3, TNOM=21.11)
for name, d in D.items():
    print(name, 'I(0.33,25C)=%.3e' % diode_current(d, 0.33, 25.0), 'I(0.33,55C)=%.3e' % diode_current(d, 0.33, 55.0),
          'V(1mA)=%.3f' % diode_v_at(d, 1e-3), 'V(5mA)=%.3f' % diode_v_at(d, 5e-3))
# InterFET 2N4117-L gate junctions (two in parallel when D=S); IS fitted to leakage, N defaults to 1
for IS in (12.3e-15, 14.0e-12):
    print('2N4117-L InterFET, IS=%.3g per junction: 2*IS*exp(0.33/Vt) = %.3e A' % (IS, 2 * IS * math.exp(0.33 / 0.02569)))
# ideal-diode reference: current at 0.33 V for a junction carrying 1 mA at V1 (n = 1, 25 C)
for V1 in (0.70, 0.75, 0.78, 0.80, 0.85):
    print('ideal n=1 junction with V(1mA)=%.2f V -> I(0.33 V) = %.2e A (25 C)' % (V1, 1e-3 * math.exp(-(V1 - 0.33) / 0.02569)))
# temperature ratio for an ideal junction at fixed 0.33 V, EG = 1.11, XTI = 3 (25 -> 55 C)
T1, T2 = 298.15, 328.15
r = (T2 / T1) ** 3 * math.exp((1.11 - 0.33) / k_q * (1 / T1 - 1 / T2))
print('ideal junction ratio I(0.33,55C)/I(0.33,25C), EG=1.11, XTI=3: %.1f' % r)
# BFU520A reverse base current extrapolation (Fig 7, 25 C): 1.46e-8 A at 1.0 V, 2.6e-7 A at 1.5 V (read from graph)
a, b = 1.46e-8, 2.6e-7
slope = math.log(b / a) / 0.5
print('BFU520A I_BR exponential extrapolation to 0.33 V: %.2e A; to 0.1 V: %.2e A; to 0.7 V: %.2e A' % (
    a * math.exp(-slope * 0.67), a * math.exp(-slope * 0.9), a * math.exp(-slope * 0.3)))
# field-type (BTBT-like) extrapolation: J ~ E^2 exp(-E0/E), E ~ sqrt(Vbi+V), Vbi = 0.9 V
Vbi = 0.9
def F(V):
    return math.sqrt(Vbi + V)
E0 = (math.log(b / a) - 2 * math.log(F(1.5) / F(1.0))) / (1 / F(1.0) - 1 / F(1.5))
for V in (0.33, 0.1, 0.7):
    J = a * (F(V) / F(1.0)) ** 2 * math.exp(-E0 * (1 / F(V) - 1 / F(1.0)))
    print('BFU520A I_BR field-type extrapolation to %.2f V: %.2e A' % (V, J))
