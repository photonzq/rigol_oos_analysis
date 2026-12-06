"""The clamp of the passive prefilter (Section 12 of MCA_implementation_plan.md): what each candidate's capacitance
and its conduction below the clamping level do to the node, from data-sheet curves.

The node: the source (100 ohm + R1 = 1.0 kohm) drives C1 = 330 pF into R2 = 9.09 kohm || 1 Mohm, with the scope's
15 pF, about 2 pF of the adapter's own and the clamp's capacitance C_n. The network then has two poles; the slow one,
which the gateware's pole-zero correction must match, is tau_s = tau_d + a R2' C_n to first order, so the node's
capacitance is part of it. The clamp is two strings of k diodes each, one per polarity:
- BAV99 (onsemi BAV99L data sheet): forward 0.1 mA at 0.50 V and 100 mV per decade at 25 C, 0.1 mA at 0.44 V at
  55 C (Figure 1); capacitance 0.59 pF at 0 V and 0.555 pF at 1 V reverse, typical (Figure 3), modelled as
  C0 / (1 - V/0.7)^0.08; 1.5 pF at most and 6 ns reverse recovery at most (p. 2);
- MMBT3904 base-emitter junction, base tied to collector (onsemi MMBT3904L data sheet): forward 0.1 mA at 0.61 V
  and 60 mV per decade at 25 C (Figure 19), 2 mV/K lower with temperature (Figure 20); base-emitter capacitance
  4.3 pF at 0.1 V and 3.6 pF at 1 V reverse, typical (Figure 3, C_ibo), modelled as 4.43 pF / (1 - V/0.75)^0.246;
  8 pF at most at 0.5 V reverse (p. 2).
Forward laws are I = I0 * 10^((V - V0)/S) less their value at 0 V, extrapolated below the curves' lowest points. The
BAV199 is not modelled: its data sheet gives its forward voltage only from 1 mA (900 mV at most) and on a linear
scale, which bounds nothing below 0.4 V; its capacitance is 2 pF typical and its recovery 0.8 us typical, 3 us at
most (Nexperia BAV199 data sheet, Table 7).
The node is integrated through a step of the source on a ramp: none, or that of 10^6 X-rays of 5.9 keV a second,
which sets the high-pass's offset, the tails' mean of the plan's Eq. (30). The samples at 156.25 MSa/s go through a
pole-zero correction calibrated on the same network without the clamp's nonlinearity (its capacitance at 0 V kept)
and a trapezoid of 1 us rise and 0.25 us flat top; the height, less the trapezoid's value before the step, is
compared with that linear network's.
Checks print value, reference, error and tolerance.

Usage: python mca_clamp_choice.py
"""
import math
import sys

import numpy as np
from scipy.integrate import solve_ivp

from mca_model import trapezoid

F_S = 156.25e6
RS, C1 = 1.1e3, 330e-12
R2P = 9.09e3 * 1e6 / (9.09e3 + 1e6)
A = R2P / (RS + R2P)
TAU_D = (RS + R2P) * C1
C_FIXED = 15e-12 + 2e-12          # the scope's input and the adapter's own
MV_PER_KEV = 3.6
SLOPE_1E6 = 1e6 * 5.9 * MV_PER_KEV * 1e-3     # V/s at the source
RESULTS = []

CLAMPS = {   # name: diodes per string k, forward I0, V0 at 25 C, V0 at 55 C, S; capacitance C0, m, phi; at most
    "one BAV99, a diode per polarity": dict(k=1, i0=1e-4, v25=0.50, v55=0.44, s=0.10, c0=0.59e-12, m=0.08,
                                            phi=0.7, cmax=1.5e-12),
    "two BAV99, two diodes in series per polarity": dict(k=2, i0=1e-4, v25=0.50, v55=0.44, s=0.10, c0=0.59e-12,
                                                         m=0.08, phi=0.7, cmax=1.5e-12),
    "two MMBT3904 as diodes, one per polarity": dict(k=1, i0=1e-4, v25=0.61, v55=0.55, s=0.060, c0=4.43e-12,
                                                     m=0.246, phi=0.75, cmax=8e-12),
}


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:84s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def i_string(v, c, v0):
    return c["i0"] * (10 ** ((v / c["k"] - v0) / c["s"]) - 10 ** (-v0 / c["s"]))


def i_pair(v, c, v0):
    return i_string(v, c, v0) - i_string(-v, c, v0)


def c_diode(vd, c):
    """Junction capacitance of one diode with vd across it (forward positive), SPICE-like above phi/2."""
    fc = 0.5 * c["phi"]
    if vd < fc:
        return c["c0"] / (1 - vd / c["phi"]) ** c["m"]
    cf = c["c0"] / (1 - fc / c["phi"]) ** c["m"]
    return cf * (1 + c["m"] * (vd - fc) / (c["phi"] - fc))


def c_clamp(v, c):
    """Both strings: k diodes in series each, one forward and one reverse."""
    vd = v / c["k"]
    return (c_diode(vd, c) + c_diode(-vd, c)) / c["k"]


def slow_tau(cn):
    """The slow pole of the two-pole network: R_s C1 tau2 s^2 + (tau_d + tau2) s + 1 = 0, tau2 = R2' C_n."""
    tau2 = R2P * cn
    p, q = RS * C1 * tau2, TAU_D + tau2
    s_slow = (-q + math.sqrt(q * q - 4 * p)) / (2 * p)
    s_fast = (-q - math.sqrt(q * q - 4 * p)) / (2 * p)
    return -1 / s_slow, -1 / s_fast


def g0_pair(c, v0):
    """Small-signal conductance of the clamp at 0 V."""
    dv = 1e-6
    return (i_pair(dv, c, v0) - i_pair(-dv, c, v0)) / (2 * dv)


def slow_tau_g(cn, g):
    """Slow pole with the clamp's small-signal conductance g in parallel with R2'."""
    r2 = 1.0 / (1.0 / R2P + g)
    tau_d, tau2 = (RS + r2) * C1, r2 * cn
    p, q = RS * C1 * tau2, tau_d + tau2
    return -2 * p / (-q + math.sqrt(q * q - 4 * p))


def height(h_v, slope, c=None, temp="25", mode="full", cal_temp=None):
    """Trapezoid height (V, in source units) for a source step h_v on a ramp of slope (V/s).
    mode "full": the clamp's conduction and capacitance as they are; "linear": the clamp replaced by its
    small-signal conductance and its capacitance at 0 V, which a calibration at that temperature removes.
    The pole-zero correction is calibrated on the linear network at cal_temp (default: temp)."""
    t0, t_step, t1 = -40e-6, 0.0, 12e-6
    v0 = (c["v25"] if temp == "25" else c["v55"]) if c else None
    cn0 = C_FIXED + (c_clamp(0.0, c) if c else 0.0)
    g = g0_pair(c, v0) if c else 0.0
    cal = cal_temp or temp
    g_cal = g0_pair(c, c["v25"] if cal == "25" else c["v55"]) if c else 0.0
    tau_s = slow_tau_g(cn0, g_cal)

    def vs(t):
        return slope * (t - t0) + (h_v if t >= t_step else 0.0)

    def rhs(t, y):
        q, v = y
        i1 = (vs(t) - q / C1 - v) / RS
        if c and mode == "full":
            cn, i_d = C_FIXED + c_clamp(v, c), i_pair(v, c, v0)
        else:
            cn, i_d = cn0, g * v
        return [i1, (i1 - v / R2P - i_d) / cn]

    t_eval = np.arange(int(round(t0 * F_S)), int(round(t1 * F_S))) / F_S
    sol = solve_ivp(rhs, (t0, t1), [0.0, 0.0], t_eval=t_eval, method="LSODA", max_step=4e-9, rtol=1e-10,
                    atol=1e-14)
    v = sol.y[1]
    kk, mm = int(round(1e-6 * F_S)), int(round(0.25e-6 * F_S))
    tr = trapezoid(v, kk, mm, b=math.exp(-1.0 / (tau_s * F_S))) / A
    i_step = int(np.searchsorted(t_eval, t_step))
    return tr[i_step + kk + mm // 2] - tr[i_step - 2], v, tau_s


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"network: a = {A:.3f}, (R_s + R2') C1 = {TAU_D * 1e6:.3f} us; R2's current at 0.15 V "
          f"{0.15 / R2P * 1e6:.1f} uA, at 0.33 V {0.33 / R2P * 1e6:.1f} uA")
    ts, tf = slow_tau(C_FIXED)
    check("slow pole with 17 pF at the node (us), against tau_d + a R2' C_n", ts * 1e6,
          (TAU_D + A * R2P * C_FIXED) * 1e6, 0.01)
    h0, _, tau0 = height(40 * MV_PER_KEV * 1e-3, 0.0)
    check("linear network, correction on the slow pole: height of a 40 keV step (mV), 144 mV x R2'C1/(tau_s a)",
          h0 * 1e3, 144.0 * R2P * C1 / (tau0 * A), 0.15)

    print("\nCandidates: node capacitance, the slow pole, the edge, conduction against R2's current, clamping level:")
    for name, c in CLAMPS.items():
        cn = C_FIXED + c_clamp(0.0, c)
        cn_max = C_FIXED + 2 * c["cmax"] / c["k"]
        ts, tf = slow_tau(cn)
        dc = [C_FIXED + c_clamp(v, c) - cn for v in (0.15, 0.33)]
        g = [i_pair(v, c, c["v25"]) / (v / R2P) for v in (0.15, 0.33)]
        v_clamp = c["k"] * (c["v25"] + c["s"] * math.log10(1e-3 / c["i0"]))
        print(f"  {name:46s}: {cn * 1e12:4.1f} pF ({cn_max * 1e12:4.1f} at most), slow pole {ts * 1e6:5.3f} us, fast "
              f"{tf * 1e9:4.1f} ns (rise {2.197 * tf * 1e9:3.0f} ns); capacitance up {dc[0] * 1e15:5.1f} fF at "
              f"0.15 V, {dc[1] * 1e15:5.1f} fF at 0.33 V; conduction {100 * g[0]:.2g} % and {100 * g[1]:.2g} %; "
              f"clamps at {v_clamp:.2f} V for 1 mA")
    dts = (slow_tau(C_FIXED + 1e-12)[0] - slow_tau(C_FIXED)[0]) / slow_tau(C_FIXED)[0]
    print(f"  one picofarad at the node moves the slow pole by {dts * 100:.3f} %")

    print("\nHeight error against the same clamp linearized at 0 V (what a calibration at that temperature removes),"
          "\nFAST SDD (3.6 mV/keV), trapezoid 1 us + 0.25 us; and the drift of a calibration made at 25 C, at 55 C:")
    for name, c in CLAMPS.items():
        for temp in ("25", "55"):
            parts = []
            for e_kev in (5.9, 40.0):
                for sl, lab in ((0.0, "no tails"), (SLOPE_1E6, "tails of 10^6/s")):
                    ref = height(e_kev * MV_PER_KEV * 1e-3, sl, c, temp, mode="linear")[0]
                    hgt = height(e_kev * MV_PER_KEV * 1e-3, sl, c, temp)[0]
                    rel = hgt / ref - 1
                    parts.append(f"{e_kev:4.1f} keV {lab:16s} {rel * 1e6:+9.1f} ppm ({rel * e_kev * 1e3:+7.2f} eV)")
            print(f"  {name:46s} at {temp} C:\n      " + "\n      ".join(parts))
        h25 = height(5.9 * MV_PER_KEV * 1e-3, 0.0, c, "25", mode="linear")[0]
        h55 = height(5.9 * MV_PER_KEV * 1e-3, 0.0, c, "55", mode="linear", cal_temp="25")[0]
        print(f"      calibrated at 25 C and used at 55 C: small heights move by {(h55 / h25 - 1) * 1e6:+.1f} ppm; the "
              f"clamp's conductance at 0 V is {g0_pair(c, c['v25']) * R2P * 1e6:.1f} ppm of R2's at 25 C and "
              f"{g0_pair(c, c['v55']) * R2P * 1e6:.1f} ppm at 55 C")
    _, v, _ = height(40 * MV_PER_KEV * 1e-3, SLOPE_1E6)
    print(f"\n  with the tails of 10^6/s the node sits at {v[200] * 1e3:.1f} mV before the step and peaks at "
          f"{v.max() * 1e3:.1f} mV")
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
