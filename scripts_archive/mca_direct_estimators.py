"""Pulse-height estimators as weight vectors, for Section 11 of MCA_implementation_plan.md: the trapezoid against
three more direct ways to read a height from the high-passed pulse that the scope samples:
- the peak sample of the pulse, less a baseline average taken before it;
- a gated integral of the pulse, less a baseline average, as a charge-to-digital converter takes it;
- a semi-Gaussian CR-(RC)^4 shaper sampled at its peak, the classic analog chain, applied to the restored step.
Each estimator is a weighted sum of samples. For white noise of unit variance per sample at the preamplifier's output
(the detector's series noise), its variance is the sum of its squared weights referred to that output, once they are
scaled to read the pulse's own step as one. Weights on the high-passed signal are referred back through the transpose
of the high-pass. The footprint is the span of arrival times over which a second step moves the result by more than
1 % of its own height, the time that pile-up must keep clear. Sampling at 156.25 MSa/s, high-pass tau_d = 3.2 us.
Checks print value, reference, error and tolerance.

Usage: python mca_direct_estimators.py
"""
import math
import sys

import numpy as np
from scipy.signal import lfilter

FS = 156.25e6
TAU_D = 3.2e-6
B = math.exp(-1.0 / (TAU_D * FS))
N = int(round(80e-6 * FS))
P0 = int(round(50e-6 * FS))          # the sample at which the step arrives
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:72s} value {value:9.4f}  reference {reference:9.4f}  error {err:+8.4f}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def samples(t):
    return int(round(t * FS))


def refer_to_x(w_y):
    """Weights on y = CR(x), referred to x: the transpose of the causal high-pass, applied by time reversal."""
    return lfilter([1.0, -1.0], [1.0, -B], w_y[::-1])[::-1]


def evaluate(w_x):
    g = np.cumsum(w_x[::-1])[::-1]       # g[m]: what a unit step arriving at sample m adds to the result
    w, g = w_x / g[P0], g / g[P0]
    busy = np.nonzero(np.abs(g) > 0.01)[0]
    return float(np.sum(w ** 2)), (busy[-1] - busy[0] + 1) / FS


def trapezoid(tau_r, tau_f):
    w = np.zeros(N)
    L, M = samples(tau_r), samples(tau_f)
    a = P0 - M // 2
    w[a - L:a] = -1.0 / L
    w[a + M:a + M + L] = 1.0 / L
    return w


def peak_sample(t_base, guard=0.1e-6):
    w = np.zeros(N)
    nb, d = samples(t_base), samples(guard)
    w[P0] = 1.0
    w[P0 - d - nb:P0 - d] = -1.0 / nb
    return refer_to_x(w)


def gated_integral(t_gate, t_base, guard=0.1e-6):
    w = np.zeros(N)
    ng, nb, d = samples(t_gate), samples(t_base), samples(guard)
    w[P0:P0 + ng] = 1.0
    w[P0 - d - nb:P0 - d] = -ng / nb
    return refer_to_x(w)


def semi_gaussian(t_peak, n=4):
    tau = t_peak / n
    t = np.arange(N) / FS
    s = (t / tau) ** n * np.exp(-t / tau) / math.factorial(n)      # step response of CR-(RC)^n
    g = np.diff(s, prepend=0.0)                                      # its impulse response, per sample
    k = samples(t_peak)
    w = np.zeros(N)
    idx = np.arange(N)
    lag = P0 + k - idx                                               # the output read k samples after the step
    ok = (lag >= 0) & (lag < N)
    w[ok] = g[lag[ok]]
    return w


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    v_ref, f_ref = evaluate(trapezoid(1e-6, 0.25e-6))
    check("trapezoid 1 us + 0.25 us: variance x L, Eq. (2)'s 2", v_ref * samples(1e-6), 2.0, 0.01)
    check("trapezoid 1 us + 0.25 us: footprint (us), 2 (0.99 tau_r) + tau_f at the 1 % threshold", f_ref * 1e6,
          2 * 0.99 * 1.0 + 0.25, 0.005)

    def row(label, w_x):
        v, f = evaluate(w_x)
        same_f = math.sqrt(2.25e-6 / f)          # the trapezoid's sigma at this footprint, against the reference
        print(f"  {label:58s} sigma {math.sqrt(v / v_ref):6.2f}, footprint {f * 1e6:6.2f} us; a trapezoid with this "
              f"footprint: sigma {same_f:5.2f}, ratio {math.sqrt(v / v_ref) / same_f:5.2f}")
        return v, f

    print("\nSigma against the trapezoid of 1 us rise and 0.25 us flat top, white noise at the preamplifier's output:")
    v_peak, _ = row("peak sample less 1 us of baseline", peak_sample(1e-6))
    check("peak sample: variance per sample, one sample's noise", v_peak, 1.0, 0.05)
    for tg in (1e-6, 2e-6, 3.2e-6, 6.4e-6):
        row(f"gated integral of {tg * 1e6:g} us less 1 us of baseline", gated_integral(tg, 1e-6))
    row("gated integral of 3.2 us less 10 us of baseline", gated_integral(3.2e-6, 10e-6))
    for tp in (1e-6, 2.25e-6, 4e-6):
        row(f"semi-Gaussian CR-(RC)^4 read at its peak of {tp * 1e6:g} us", semi_gaussian(tp))
    for tp in (0.5e-6, 1e-6):
        row(f"single CR-RC, equal time constants, read at its peak of {tp * 1e6:g} us", semi_gaussian(tp, n=1))
    for tr in (2e-6, 4e-6):
        row(f"trapezoid {tr * 1e6:g} us + {tr / 4 * 1e6:g} us", trapezoid(tr, tr / 4))

    print("\nThe FAST SDD's 126 eV at 1 us (Mn K-alpha), if its electronic part were white at the preamplifier's output,"
          "\nwith the Fano limits of the plan's Eq. (28), 120.8 eV (Rodrigues et al.) and 123.6 eV (Kotov et al.):")
    v_peak = evaluate(peak_sample(1e-6))[0]
    v_sg = evaluate(semi_gaussian(1e-6))[0]
    k_sg_same_f = math.sqrt(v_sg / v_ref) / math.sqrt(2.25e-6 / evaluate(semi_gaussian(1e-6))[1])
    for label, k in (("semi-Gaussian, same footprint as the trapezoid", k_sg_same_f),
                     ("peak sample, noise white to 78 MHz", math.sqrt(v_peak / v_ref)),
                     ("peak sample, noise bandwidth 10 MHz", math.sqrt(v_peak / v_ref) * math.sqrt(10 / 78.125))):
        lines = []
        for fano in (120.8, 123.6):
            e = math.sqrt(126.0 ** 2 - fano ** 2)
            lines.append(f"{math.sqrt(fano ** 2 + (k * e) ** 2):6.1f} eV (electronic {e:4.1f} eV x {k:4.2f})")
        print(f"  {label:48s}: " + ";  ".join(lines))
    check("peak sample with a 10 MHz noise bandwidth: sigma against the trapezoid",
          math.sqrt(v_peak / v_ref) * math.sqrt(10 / 78.125), 3.17, 0.02)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
