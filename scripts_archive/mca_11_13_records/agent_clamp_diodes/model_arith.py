"""Closed-form arithmetic on vendor diode SPICE parameters (no circuit simulation).

For each model: forward current at +0.33 V (brief's formula, Vt = 25.69 mV),
the 55 C value from the SPICE temperature law (TNOM taken as 25 C here),
V_F at 1 mA (IS/N with IKF and RS, plus ISR/NR), and TT * I_F charges.
"""
import math

VT25 = 0.02569           # kT/q at 25 C, as in the brief
K_EV = 8.617333e-5       # Boltzmann constant in eV/K
T25, T55 = 298.15, 328.15

# name: dict of parameters; 'D2' = (IS2, N2) for subcircuit helper diodes;
# 'R1' = parallel resistor in the subcircuit.
MODELS = {
    'Nexperia BAV199/BAV170/BAW156/BAS116/BAS416/BAS116H/BAV199W (PSPICE)':
        dict(IS=805.84e-18, N=1.0246, RS=50e-3, IKF=362.16e-6, ISR=298.95e-15,
             NR=2.0, CJO=1.9002e-12, VJ=1.2722, M=0.35193, TT=1.0230e-6),
    'Nexperia BAS716 (SPICE2)':
        dict(IS=3.519e-15, N=1.093, RS=0.7423, CJO=1.817e-12, VJ=0.6508,
             M=0.3689, TT=8.656e-7),
    'Nexperia BAS116L/LS/LS-Q/QA, BAV170M/QA (SPICE3, D1+D2+R1)':
        dict(IS=2e-16, N=1.0, RS=0.8, CJO=1.572e-12, VJ=1.1, M=0.56, TT=0.0,
             EG=1.1, XTI=3, D2=(5e-14, 1.6), R1=1e13),
    'Nexperia BAS116GW (SPICE3, D1+D2+R1)':
        dict(IS=2e-16, N=1.0, RS=0.58, CJO=2e-12, VJ=0.7, M=0.3, TT=0.0,
             EG=1.1, XTI=3, D2=(5e-14, 1.6), R1=1e13),
    'Nexperia BAS116DY/VY (SPICE3, D1+D2+R1)':
        dict(IS=7e-16, N=1.11, RS=0.58, CJO=2e-12, VJ=0.7, M=0.3, TT=0.0,
             EG=1.1, XTI=3, D2=(5e-14, 1.4), R1=1e13),
    'Nexperia BAS116T (SPICE3)':
        dict(IS=1.472e-15, N=1.05, RS=0.4571, CJO=1.821e-12, VJ=0.5358,
             M=0.3461, TT=0.0, EG=0.69, XTI=2),
    'Nexperia BAV199QC / BAV199S-Q (SPICE3, D1+D2+R1)':
        dict(IS=2e-9, N=2.12, RS=0.3, CJO=1.9e-12, VJ=1.2, M=0.33, TT=0.0,
             EG=1.1, XTI=3, D2=(2e-13, 1.2), R1=8e10),
    'Nexperia BAS45A / BAS45AL (PSPICE)':
        dict(IS=7.0e-9, N=2.2707, RS=1e-3, IKF=22.121, ISR=10.010e-21, NR=4.995,
             CJO=2.9332e-12, VJ=0.3905, M=0.24677, TT=1.75e-6),
    'LSI SSTPAD10 (2026, T_MEAS 21.11 C)':
        dict(IS=5.878e-15, N=1.113, RS=18.11, ISR=0.4e-12, NR=2.0, CJO=1.34e-12,
             VJ=0.977, M=0.33, TT=10e-9, EG=1.125, XTI=3),
    'Nexperia BAS21 (reference, lifetime-controlled)':
        dict(IS=8e-10, N=1.75, RS=0.77, CJO=8e-13, VJ=0.28, M=0.1, TT=0.0,
             EG=1.1, XTI=3, D2=(2e-9, 1.9), R1=2e10),
}


def i_terms(p, v, vt=VT25):
    """Brief's formula: IS term, ISR term (NR=2 if absent), D2 term, R1 term."""
    i_is = p['IS'] * (math.exp(v / (p['N'] * vt)) - 1.0)
    i_isr = 0.0
    if p.get('ISR'):
        nr = p.get('NR', 2.0)
        i_isr = p['ISR'] * (math.exp(v / (nr * vt)) - 1.0)
    i_d2 = 0.0
    if p.get('D2'):
        is2, n2 = p['D2']
        i_d2 = is2 * (math.exp(v / (n2 * vt)) - 1.0)
    i_r1 = v / p['R1'] if p.get('R1') else 0.0
    return i_is, i_isr, i_d2, i_r1


def kgen(p, v):
    """PSpice generation factor multiplying the ISR term."""
    return ((1.0 - v / p['VJ']) ** 2 + 0.005) ** (p['M'] / 2.0)


def is_at(isat, n, eg, xti, t, tnom):
    """SPICE saturation-current temperature law."""
    vt = K_EV * t
    return isat * (t / tnom) ** (xti / n) * math.exp((t / tnom - 1.0) * eg / (n * vt))


def i_at_temp(p, v, t, tnom=T25):
    """Forward current at temperature t (IS and ISR/D2 scaled, TNOM = 25 C)."""
    eg, xti = p.get('EG', 1.11), p.get('XTI', 3.0)
    vt = K_EV * t
    i = is_at(p['IS'], p['N'], eg, xti, t, tnom) * (math.exp(v / (p['N'] * vt)) - 1)
    if p.get('ISR'):
        nr = p.get('NR', 2.0)
        i += is_at(p['ISR'], nr, eg, xti, t, tnom) * (math.exp(v / (nr * vt)) - 1)
    if p.get('D2'):
        is2, n2 = p['D2']
        i += is_at(is2, n2, 1.11, 3.0, t, tnom) * (math.exp(v / (n2 * vt)) - 1)
    if p.get('R1'):
        i += v / p['R1']
    return i


def vf_at(p, i_target, vt=VT25):
    """Terminal voltage at a forward current: bisection on the junction
    voltage with IKF high-injection (PSpice form) and RS on the main diode."""
    def i_of_vj(vj):
        inrm = p['IS'] * (math.exp(vj / (p['N'] * vt)) - 1)
        if p.get('IKF'):
            inrm *= math.sqrt(p['IKF'] / (p['IKF'] + inrm))
        if p.get('ISR'):
            inrm += p['ISR'] * (math.exp(vj / (p.get('NR', 2.0) * vt)) - 1)
        return inrm
    lo, hi = 0.0, 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if i_of_vj(mid) < i_target:
            lo = mid
        else:
            hi = mid
    vj = 0.5 * (lo + hi)
    return vj + i_target * p.get('RS', 0.0), vj


def main():
    v = 0.33
    for name, p in MODELS.items():
        a, b, c, d = i_terms(p, v)
        tot = a + b + c + d
        print('=' * 78)
        print(name)
        print('  I(+0.33 V, 25 C) terms: IS %.3e  ISR %.3e  D2 %.3e  R1 %.3e  ->  total %.3e A'
              % (a, b, c, d, tot))
        if p.get('ISR'):
            print('  Kgen(0.33 V) = %.3f  (ISR term x Kgen = %.3e A)' % (kgen(p, v), b * kgen(p, v)))
        print('  total / 36.6 uA = %.5f %%' % (100 * tot / 36.6e-6))
        i55 = i_at_temp(p, v, T55)
        i25 = i_at_temp(p, v, T25)
        print('  SPICE T-law (TNOM=25 C): I(25 C) %.3e  I(55 C) %.3e A  ratio %.1f'
              % (i25, i55, i55 / i25))
        vf1, vj1 = vf_at(p, 1e-3)
        vf5, vj5 = vf_at(p, 5e-3)
        vf_1u, _ = vf_at(p, 1e-6)
        print('  V_F: 1 uA %.3f V | 1 mA %.3f V (junction %.3f) | 5 mA %.3f V'
              % (vf_1u, vf1, vj1, vf5))
        tt = p.get('TT', 0.0)
        for i_f in (1e-3, 5e-3):
            for tp in (0.1e-6, 0.5e-6):
                q = i_f * tt * (1 - math.exp(-tp / tt)) if tt > 0 else 0.0
                print('  TT %.3g s: Q after %.1f us at %.0f mA = %.3e C'
                      % (tt, tp * 1e6, i_f * 1e3, q))


if __name__ == '__main__':
    main()
