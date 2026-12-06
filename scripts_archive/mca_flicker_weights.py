"""How much a noise-weighted filter can win over the trapezoid of MCA_implementation_plan.md when the noise is not
white, and why a baseline correction cannot remove a 1/f component.

The height of a step is estimated by generalized least squares (Eq. 23 of the plan's Section 11) from the samples of
a window around it, with the baseline as a second unknown, so that the weights sum to zero, as the trapezoid's do.
Two kinds of non-white noise are added to white noise of one-sided density S_w:
- 1/f noise with a corner f_c, S(f) = S_w (1 + f_c / f), the model of the plan's Eq. (6);
- a random walk, S(f) = S_w (f_r / f)^2 at low frequencies, which is what a detector's leakage current (parallel
  noise) becomes at the output of a charge-sensitive preamplifier.
Units: one sample per clock of the plan's front, f_s = 156.25 MSa/s; the results depend only on f_c tau_r and on
f_r tau_r, so they hold for any sample rate.

Checks print value, reference, error and tolerance; the other lines print derived numbers.
Usage: python mca_flicker_weights.py
"""
import math
import sys

import numpy as np
from scipy.integrate import quad
from scipy.special import sici

F_S = 156.25e6
RHO = 0.25          # flat top / rise of the plan's trapezoids


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:78s} value {value:10.5g}  reference {reference:10.5g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def c_rho(rho):
    """The plan's Eq. (6): c(rho) = int_0^inf sinc^2(pi x) 4 sin^2(pi x (1 + rho)) / x dx."""
    f = lambda x: (math.sin(math.pi * x) / (math.pi * x)) ** 2 * 4 * math.sin(math.pi * x * (1 + rho)) ** 2 / x
    total, x0 = 0.0, 1e-12
    for k in range(0, 400):                       # integrate period by period; the tail falls as 1/x^3
        a, b = max(x0, k * 0.5), (k + 1) * 0.5
        total += quad(f, a, b, limit=200)[0]
    return total


def cov_white_flicker(n, fc, fmin):
    """Covariance (units S_w = 1, sample period 1) of white plus 1/f noise from f_min to 1/2."""
    k = np.arange(n)
    r = np.empty(n)
    r[0] = 0.5 + fc * math.log(0.5 / fmin)
    ci_hi = sici(np.pi * k[1:])[1]
    ci_lo = sici(2 * np.pi * k[1:] * fmin)[1]
    r[1:] = fc * (ci_hi - ci_lo)
    idx = np.abs(np.subtract.outer(k, k))
    return r[idx]


def cov_white_walk(n, fr):
    """White noise (0.5 per sample) plus a random walk whose density equals the white one at f_r."""
    sig_e2 = 2 * math.pi ** 2 * fr ** 2               # S_rw(f) ~ sig_e2 / (2 pi^2 f^2) = (f_r / f)^2
    i = np.arange(n)
    return 0.5 * np.eye(n) + sig_e2 * np.minimum.outer(i, i)


def windows(l_before, gap, l_after):
    """Step template over the used samples (gap samples dropped) and the index of the used samples."""
    s = np.r_[np.zeros(l_before), np.ones(l_after)]
    used = np.r_[np.arange(l_before), l_before + gap + np.arange(l_after)]
    return s, used


def gls_var(C_full, s, used):
    """Variance of the step height by GLS with an unknown baseline."""
    C = C_full[np.ix_(used, used)]
    X = np.c_[np.ones(len(s)), s]
    A = X.T @ np.linalg.solve(C, X)
    return float(np.linalg.inv(A)[1, 1])


def trap_var(C_full, l, gap):
    s, used = windows(l, gap, l)
    w = np.r_[-np.ones(l) / l, np.ones(l) / l]
    C = C_full[np.ix_(used, used)]
    return float(w @ C @ w)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    c25, c0 = c_rho(0.25), c_rho(0.0)
    check("c(0.25) of the plan's Eq. (6), by quadrature", c25, 3.32, 0.005)
    check("c(0) = 4 ln 2", c0, 4 * math.log(2), 1e-3)

    L = 156                                        # tau_r = 1 us at 156.25 MSa/s
    G = round(RHO * L)
    print(f"\nTrapezoid of {L} samples ({L / F_S * 1e6:.2f} us) with a flat top of {G}; white plus 1/f noise:")
    print("  f_c*tau_r   trapezoid var / (S_w/tau_r)   Eq. (6)   GLS same window: gain   GLS 3x baseline: gain")
    for x in (0.03, 0.1, 0.3, 1.0, 3.0):
        fc = x / L
        n = 3 * L + G + L
        C = cov_white_flicker(n, fc, fmin=1e-7)
        vt = trap_var(C, L, G) * L
        s, used = windows(L, G, L)
        vg = gls_var(C, s, used) * L
        s3, used3 = windows(3 * L, G, L)
        vg3 = gls_var(C, s3, used3) * L
        print(f"  {x:8.2f}   {vt:12.4f}   {1 + c25 * x:12.4f}   {vt / vg:10.4f}   {vt / vg3:10.4f}")
        if x == 0.3:
            check("trapezoid, discrete, f_c tau_r = 0.3: variance against Eq. (6)", vt / (1 + c25 * x), 1.0, 0.02)
            # the zero-sum weights make the result independent of the lower cut-off of the 1/f band
            vg_lo = gls_var(cov_white_flicker(n, fc, fmin=1e-10), s, used) * L
            check("GLS variance with f_min 1000 x lower, ratio", vg_lo / vg, 1.0, 1e-6)
            fixed_baseline = gls_var(C, s3, used3) * L
            print(f"    a baseline taken over 3 x {L} samples before the step leaves {fixed_baseline:.4f} S_w/tau_r "
                  f"against {vg:.4f} over {L}")

    Cw = cov_white_flicker(2 * L + G, 0.0, 1e-7)
    s, used = windows(L, G, L)
    check("white noise only: GLS against trapezoid, variance ratio", trap_var(Cw, L, G) / gls_var(Cw, s, used), 1.0,
          1e-9)

    # Parallel noise: a random walk. Optimum of a triangle (no flat top) against the long-window GLS (the cusp).
    fr = 1 / (2 * math.pi * 60)                    # corner, per sample
    n_long = 1600
    Crw = cov_white_walk(2 * n_long + 1, fr)
    best_tri = min((trap_var(Crw, l, 0), l) for l in range(10, 400, 2))
    s_l, used_l = windows(n_long, 0, n_long)
    v_cusp = gls_var(Crw, s_l, used_l)
    print(f"\nWhite noise plus a random walk (corner at f_s/{1 / fr:.0f}): triangle at its best rise of "
          f"{best_tri[1]} samples against the least-squares filter on {2 * n_long} samples")
    check("variance ratio triangle / infinite cusp (known 2/sqrt(3) = 1.1547)", best_tri[0] / v_cusp,
          2 / math.sqrt(3), 0.01)
    print(f"  -> in line width (ENC) the cusp gains {100 * (math.sqrt(best_tri[0] / v_cusp) - 1):.1f} % over the "
          "triangle at the triangle's best rise time")
    for span in (1, 2, 3):
        l = best_tri[1]
        s_k, used_k = windows(span * l, 0, span * l)
        v_k = gls_var(Crw, s_k, used_k)
        print(f"  least squares on {span} x the triangle's samples on each side: variance gain "
              f"{best_tri[0] / v_k:.4f}, ENC gain {100 * (math.sqrt(best_tri[0] / v_k) - 1):.1f} %")


if __name__ == "__main__":
    main()
