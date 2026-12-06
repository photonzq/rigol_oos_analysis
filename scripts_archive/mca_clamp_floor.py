"""How low a clamp can hold a reset on the passive prefilter's node, and what an active circuit adds, for Section 12
of MCA_implementation_plan.md (the paragraphs on clamping lower and on a reset switch).

- The passive floor. A junction's current is I = I0 exp(V/(N V_T)), so its differential conductance is
  g = I/(N V_T). At the largest node voltage of a normal pulse, V_max, g must stay below a fraction eps of the
  shunt's 1/R2' (R2' = R2 || 1 Mohm); at the clamping level V_c the junction must carry the reset's current I_c.
  Between the two lie V_c - V_max = N V_T ln(I_c R2' / (eps N V_T)). Computed for N = 1 (the ideal junction; real
  parts sit higher, since recombination current with N near 2 dominates at low current), I_c = 1 and 5 mA,
  eps = 1e-5 and 1e-6, at 25 and 55 C, with V_max = 0.18 V (a 40 keV pulse on the tails of 1e6/s) and 0.33 V.
- What a lower clamping level buys. The node returns from V_c on the slow pole tau_s, to 18 mV after
  tau_s ln(V_c / 18 mV), for V_c = 0.72, 0.5, 0.25 and 0.1 V. The fraction of time locked out is that times the
  reset rate, n x 21.24 mV / 2.05 V for a FAST SDD at n X-rays of 5.9 keV a second.
- A switch that holds the node at ground after a reset. The 330 pF recharges through R_out + R1 + R_on. When the
  switch opens, the charge still missing, times the network's gain a, appears at the node and decays on tau_s; it is
  below 18 mV (1 mV) once V_reset exp(-t/tau_sw) a is. The switch's charge injection Q adds Q / (C1 + C_n) at the
  node, also decaying on tau_s.
Checks print value, reference, error and tolerance.

Usage: python mca_clamp_floor.py
"""
import math
import sys

K_B, Q_E = 1.380649e-23, 1.602176634e-19
R_OUT, R1, C1, R2, R_IN = 100.0, 1.0e3, 330e-12, 9.09e3, 1e6
R2P = R2 * R_IN / (R2 + R_IN)
A = R2P / (R_OUT + R1 + R2P)                    # step attenuation, Eq. (32)
TAU_S = 3.504e-6                                # slow pole with the BAV199 pair (mca_clamp_spice.py)
C_N = 15e-12 + 2e-12 + 3.8e-12                  # scope, adapter, BAV199 pair
V_RESET, STEP = 2.05, 21.24e-3                  # FAST SDD
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:78s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def v_t(temp_c):
    return K_B * (temp_c + 273.15) / Q_E


def floor_gap(i_c, eps, temp_c, n=1.0):
    """V_c - V_max for a junction that carries i_c at V_c and whose g at V_max is eps / R2'."""
    vt = n * v_t(temp_c)
    return vt * math.log(i_c * R2P / (eps * vt))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Network: R2' {R2P:.1f} ohm, a {A:.4f}, tau_s {TAU_S * 1e6:.3f} us, C_n {C_N * 1e12:.1f} pF\n")
    print("The passive floor, N = 1: lowest clamping level V_c for a largest pulse V_max")
    for v_max in (0.18, 0.33):
        for eps in (1e-5, 1e-6):
            for i_c in (1e-3, 5e-3):
                vals = [v_max + floor_gap(i_c, eps, t) for t in (25, 55)]
                print(f"  V_max {v_max:.2f} V, eps {eps:.0e}, I_c {i_c * 1e3:.0f} mA: V_c {vals[0]:.3f} V at 25 C, "
                      f"{vals[1]:.3f} V at 55 C (gap {vals[0] - v_max:.3f} / {vals[1] - v_max:.3f} V)")
    print(f"  one decade of current per {v_t(25) * math.log(10) * 1e3:.1f} mV at 25 C, "
          f"{v_t(55) * math.log(10) * 1e3:.1f} mV at 55 C")

    resets = {n: n * STEP / V_RESET for n in (1e5, 1e6)}
    print("\nWhat a lower clamping level buys: back to 18 mV and 1 mV on tau_s, and the time locked out")
    for v_c in (0.72, 0.5, 0.25, 0.1):
        t18, t1 = TAU_S * math.log(v_c / 0.018), TAU_S * math.log(v_c / 0.001)
        print(f"  V_c {v_c:.2f} V: 18 mV after {t18 * 1e6:5.2f} us, 1 mV after {t1 * 1e6:5.2f} us; locked out "
              f"{100 * t18 * resets[1e5]:.2f} % at 1e5/s, {100 * t18 * resets[1e6]:.1f} % at 1e6/s")

    print("\nA switch that holds the node at ground after a reset (fall 50 ns, latency 0.1 us)")
    for r_on in (10.0, 50.0, 100.0):
        tau_sw = (R_OUT + R1 + r_on) * C1
        t18 = tau_sw * math.log(A * V_RESET / 0.018)
        t1 = tau_sw * math.log(A * V_RESET / 0.001)
        i_pk = V_RESET / (R_OUT + R1 + r_on)
        lock = 50e-9 + 0.1e-6 + t18
        print(f"  R_on {r_on:5.0f} ohm: tau {tau_sw * 1e6:.3f} us, peak current {i_pk * 1e3:.2f} mA, node held at "
              f"{-i_pk * r_on * 1e3:6.1f} mV; open after {t18 * 1e6:.2f} us (18 mV) or {t1 * 1e6:.2f} us (1 mV); "
              f"locked out {100 * lock * resets[1e6]:.1f} % at 1e6/s")
    for q in (0.1e-12, 0.3e-12, 1e-12, 5e-12):
        dv = q / (C1 + C_N)
        t1 = TAU_S * math.log(dv / 0.001) if dv > 0.001 else 0.0
        print(f"  charge injection {q * 1e12:.1f} pC: {dv * 1e3:.2f} mV at the node after the first tens of ns "
              f"({q / C_N * 1e3:.0f} mV on C_n alone at first), below 1 mV after {t1 * 1e6:.2f} us more")

    print()
    check("network gain a, Eq. (32)", A, 0.891, 0.0005)
    check("BAV199 pair: back to 18 mV from 0.72 V (us), tau_s ln(0.72/0.018), the plan's 12.9 us",
          TAU_S * math.log(0.72 / 0.018) * 1e6, 12.9, 0.05)
    check("locked out at 1e6/s with 14.8 us per reset (%), the plan's 15.3 %", 100 * 14.8e-6 * resets[1e6], 15.3, 0.05)
    check("one decade per mV at 25 C, N V_T ln 10", v_t(25) * math.log(10) * 1e3, 59.16, 0.05)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
