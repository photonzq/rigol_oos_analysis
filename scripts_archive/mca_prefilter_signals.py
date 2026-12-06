"""The signals along an XRF prefilter chain, for Section 12 of MCA_implementation_plan.md: one X-ray's step at a
reset preamplifier's output, the exponential pulse behind the analog high-pass that the scope samples, and what the
gateware makes of it, the pole-zero-corrected step and the trapezoid, with the two averaging windows whose difference
is the trapezoid's value. The traces are synthetic and show the concept.

Parameters:
- Mn K-alpha on a FAST SDD: h = 5.9 keV x 3.6 mV/keV = 21.2 mV (XR-100 FAST SDD user manual, p. 6);
- the staircase's level before the step, 1.234 V, an arbitrary point of the FAST SDD's reset range, -0.05 to 2 V;
- the high-pass, tau_d = 3.2 us (DP5 User Manual, Section 6.3, p. 14);
- the trapezoid, rise 4 us and flat top 1 us; samples at 156.25 MSa/s, the front's rate behind the one-clock boxcar;
- white noise of 0.17 mV rms per sample, the scope's floor on 50 mV/div behind the boxcar (the plan's Eq. 1 divided
  by the square root of 8), added both at the preamplifier's output and at the scope's input.
Checks print value, reference, error and tolerance.

Usage: python mca_prefilter_signals.py [output folder]   (default: the plan's figures folder)
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import lfilter

from mca_model import COLORS, HIGHLIGHT_ALPHA, LW, OUT, configure_plot_style, sigma_v, trapezoid

F_S = 156.25e6
H = 5.9 * 3.6e-3                          # V, the step of Mn K-alpha
LEVEL = 1.234                             # V, the staircase's level before the step
TAU_D = 3.2e-6
TAU_R, TAU_F = 4e-6, 1e-6
T0, T1 = -6e-6, 15e-6
SIGMA = sigma_v(8.74 * 0.05) / np.sqrt(8)  # V rms per sample at 156.25 MSa/s on 50 mV/div
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:66s} value {value:9.4f}  reference {reference:9.4f}  error {err:+8.4f}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def signals(rng):
    # a pre-roll of 40 us, more than 12 time constants of the high-pass, lets the filters settle; it is cut off below
    n = np.arange(int(round((T0 - 40e-6) * F_S)), int(round(T1 * F_S)))
    pre = LEVEL + np.where(n >= 0, H, 0.0) + rng.normal(0.0, SIGMA, n.size)
    b = np.exp(-1.0 / (TAU_D * F_S))
    # the analog high-pass, y[n] = b y[n-1] + x[n] - x[n-1]
    hp = lfilter([1.0, -1.0], [1.0, -b], pre - LEVEL)
    scope = hp + rng.normal(0.0, SIGMA, n.size)
    # the gateware: the pole-zero correction u[n] = y[n] - b y[n-1], summed, gives the step back; then the trapezoid
    u = scope.copy()
    u[1:] = scope[1:] - b * scope[:-1]
    pz = np.cumsum(u)
    k, m = int(round(TAU_R * F_S)), int(round(TAU_F * F_S))
    trap = trapezoid(pz, k, m)
    keep = n >= int(round(T0 * F_S))
    n, pre, scope, pz, trap = n[keep], pre[keep], scope[keep], pz[keep], trap[keep]
    t = n / F_S
    # the corrected signal's level is arbitrary (a running sum); show it against its baseline before the step
    pz = pz - pz[(t > -5e-6) & (t < -1e-6)].mean()
    return n, t, pre, scope, pz, trap, k, m


def windows(n, k, m):
    """The trapezoid's two windows for its value at the middle of the flat top, and that sample's index."""
    i_star = int(np.searchsorted(n, k + m // 2))
    after = (n[i_star - k + 1], n[i_star])
    before = (n[i_star - 2 * k - m + 1], n[i_star - k - m])
    return i_star, after, before


def run_checks(n, t, scope, pz, trap, k, m):
    flat = (n >= k) & (n <= k + m - 2)
    check("trapezoid's flat top against the step (mV)", trap[flat].mean() * 1e3, H * 1e3, 0.05)
    near_tau = np.abs(t - TAU_D) < 0.05e-6
    check("high-pass output at t = tau_d against h/e (mV)", scope[near_tau].mean() * 1e3, H / np.e * 1e3, 0.2)
    before = (t > -5e-6) & (t < -1e-6)
    check("high-pass output before the step, the level taken away (mV)", scope[before].mean() * 1e3, 0.0, 0.05)
    late = (t > 10e-6) & (t < 14e-6)
    check("pole-zero-corrected signal 10-14 us after the step against h (mV)", pz[late].mean() * 1e3, H * 1e3, 0.05)
    check("trapezoid back at zero 10-14 us after the step (mV)", trap[late].mean() * 1e3, 0.0, 0.05)
    check("noise per sample used, the scope's on 50 mV/div behind the boxcar (mV)", SIGMA * 1e3, 0.173, 0.001)


def figure(n, t, pre, scope, pz, trap, k, m, out_dir):
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 + 2.3, 5.4), constrained_layout=True)
    gs = fig.add_gridspec(3, 2, width_ratios=[4.2, 2.3])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[1, 0], sharex=ax_a)
    ax_c = fig.add_subplot(gs[2, 0], sharex=ax_a)
    notes = fig.add_subplot(gs[:, 1])
    notes.axis("off")
    us = t * 1e6
    i_star, after, before = windows(n, k, m)

    ax_a.plot(us, pre, color=COLORS["neutral"], linewidth=LW, label="Preamplifier output")
    ax_a.set_ylim(1.226, 1.262)
    ax_a.set_ylabel("Voltage (V)")
    ax_a.set_title("(a) Preamplifier output: a step on the staircase's level", loc="left")

    ax_b.plot(us, scope * 1e3, color=COLORS["warm_accent"], linewidth=LW, label="Behind the high-pass")
    ax_b.set_ylim(-3.0, 25.0)
    ax_b.set_ylabel("Voltage (mV)")
    ax_b.set_title("(b) Behind the analog high-pass: what the scope samples", loc="left")

    for lo, hi in (before, after):
        ax_c.axvspan(lo / F_S * 1e6, hi / F_S * 1e6, color=COLORS["highlight"], alpha=HIGHLIGHT_ALPHA, linewidth=0,
                     label="_nolegend_", zorder=0)
    ax_c.plot(us, pz * 1e3, color=COLORS["grey_accent"], linewidth=LW, label="Pole-zero corrected")
    ax_c.plot(us, trap * 1e3, color=COLORS["primary"], linewidth=LW, label="Trapezoid")
    ax_c.plot(us[i_star], trap[i_star] * 1e3, "o", markersize=4, color=COLORS["primary"], label="_nolegend_")
    ax_c.set_ylim(-3.0, 25.0)
    ax_c.set_ylabel("Voltage (mV)")
    ax_c.set_xlabel("Time after the X-ray (µs)")
    ax_c.set_title("(c) In the gateware: pole-zero correction and trapezoid", loc="left")
    ax_c.set_xlim(T0 * 1e6, T1 * 1e6)
    for ax in (ax_a, ax_b):
        ax.tick_params(labelbottom=False)

    handles, labels = [], []
    for ax in (ax_a, ax_b, ax_c):
        h, lab = ax.get_legend_handles_labels()
        handles += h
        labels += lab
    leg = notes.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                       borderpad=0.0)
    lines = [
        "Synthetic traces, Mn Kα on a FAST SDD:",
        r"$h$ = 5.9 keV × 3.6 mV/keV = 21.2 mV",
        r"high-pass $\tau_d$ = 3.2 µs",
        "trapezoid: rise 4 µs, flat top 1 µs",
        "156.25 MSa/s, white noise of",
        "0.17 mV rms per sample",
        "",
        "(a) The step sits on the staircase's",
        "level, here 1.234 V.",
        "(b) The level is gone: the pulse",
        r"decays with $\tau_d$ and fits 50 mV/div.",
        "(c) The correction restores the step;",
        "the trapezoid's value at the dot is",
        "the mean over the right yellow",
        "window minus that over the left one.",
    ]
    notes.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                   ha="left", va="top", linespacing=1.5)
    out = Path(out_dir) / "mca_prefilter_signals"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    rng = np.random.default_rng(20261127)
    n, t, pre, scope, pz, trap, k, m = signals(rng)
    run_checks(n, t, scope, pz, trap, k, m)
    figure(n, t, pre, scope, pz, trap, k, m, out_dir)
    print(f"{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
