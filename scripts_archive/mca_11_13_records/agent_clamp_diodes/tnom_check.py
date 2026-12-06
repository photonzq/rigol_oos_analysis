"""TNOM sensitivity of the forward current at +0.33 V (closed-form arithmetic).

Reproduces the BAV199 numbers with SPICE's default TNOM = 27 C, and evaluates
the LSI SSTPAD10 model with its stated measurement temperature (21.11 C).
"""
import math

K_EV = 8.617333e-5


def isat(i0, n, eg, xti, t, tnom):
    return i0 * (t / tnom) ** (xti / n) * math.exp((t / tnom - 1.0) * eg / (n * K_EV * t))


def i_fwd(p, v, t_c, tnom_c, kgen=True):
    t, tn = t_c + 273.15, tnom_c + 273.15
    vt = K_EV * t
    eg, xti = p.get('EG', 1.11), p.get('XTI', 3.0)
    i1 = isat(p['IS'], p['N'], eg, xti, t, tn) * (math.exp(v / (p['N'] * vt)) - 1)
    i2 = 0.0
    if p.get('ISR'):
        nr = p.get('NR', 2.0)
        kg = ((1 - v / p['VJ']) ** 2 + 0.005) ** (p['M'] / 2) if kgen else 1.0
        i2 = isat(p['ISR'], nr, eg, xti, t, tn) * (math.exp(v / (nr * vt)) - 1) * kg
    return i1, i2


BAV199 = dict(IS=805.84e-18, N=1.0246, ISR=298.95e-15, NR=2.0, VJ=1.2722, M=0.35193)
SSTPAD10 = dict(IS=5.878e-15, N=1.113, ISR=0.4e-12, NR=2.0, VJ=0.977, M=0.33,
                EG=1.125, XTI=3)
SHUNT = 0.33 / 9.09e3

for name, p, tnoms in (('BAV199', BAV199, (25.0, 27.0)),
                       ('SSTPAD10', SSTPAD10, (21.11, 25.0, 27.0))):
    for tnom in tnoms:
        for t in (25.0, 55.0):
            a, b = i_fwd(p, 0.33, t, tnom)
            print('%-9s TNOM %5.2f C  T %4.1f C: IS-term %.3e  ISR-term(Kgen) %.3e  '
                  'total %.3e A = %.5f %% of %.1f uA'
                  % (name, tnom, t, a, b, a + b, 100 * (a + b) / SHUNT, SHUNT * 1e6))
