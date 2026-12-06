"""Demodulation at a fraction m/k of the external reference (Lockin_extref_implementation_plan.md, Section 10, and its
Figure 30).

The design checked here:
  - a rational NCO at (m/k) f0: an accumulator that adds q = floor(m S / k) per clock, S being the main NCO's step per
    clock, plus one more whenever a remainder accumulator rho (0 <= rho < k) passes k after adding r = m S mod k; so
    k A + rho = m U holds exactly, U being the main NCO's unwrapped phase, as long as both start together and every
    change of S reaches both at the same clock. The division happens only when S changes, once per output sample in
    the PLL mode, by a radix-4 sequential divider (58-bit dividend, divisor k <= 1023, 29 steps in the 32 clocks of an
    output sample at 4.88 MSa/s);
  - the PLL keeps the reference's measured residual theta_r within +-pi, and the rotation uses (m/k) times its
    unwrapped value: a turn counter on the residual adds 2 pi m/k to the rotation at every wrap, so a cycle slip of
    the loop does not change the branch;
  - the k branches: the fraction's phase is defined only up to multiples of 2 pi m/k, fixed by where the
    accumulators start; a marker at f_r/k, or the host's phase offset, chooses one.

Checks, one at a time with value, reference, error and tolerance:
  1. the rational accumulator stays exact over 10^5 output samples of a random-walking step, for several m/k;
  2. the radix-4 divider against Python's divmod;
  3. noise-free demodulation at m/k = 1/2, 1/3, 3/2, 1/8 and 5/3 of a 5 MHz square reference: the phase of the result
     against phi_s - (m/k) phi_r, through the chains of lockin_extref_model.py (625 MSa/s, 0.8 ns stagger, boxcar, CIC,
     half-band);
  4. the branches: m/k = 1/3 started on branches j = 0, 1, 2 gives phases 2 pi j / 3 apart;
  5. a forced cycle slip at m/k = 1/2: with the turn counter the phase stays put, without it it jumps by pi.
The extra hardware is counted with the rules of dhr_budget.py. A few seconds of run time.

Usage: python lockin_extref_fraction.py
"""

import random
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling scripts of this archive
import dhr_budget as dhr  # noqa: E402
import lockin_extref_model as lm  # noqa: E402

COLORS = dhr.COLORS
F_CLK = 156.25e6
CLOCKS = 32            # clocks per output sample at 4.88 MSa/s


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    print(f"{name}: value {value:.6g}, reference {reference:.6g}, error {err:.3g}, tolerance {tol:.3g} -> "
          f"{'pass' if ok else 'FAIL'}")
    return ok


def wrap(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


# 1. exactness of the rational accumulator ------------------------------------------------------------------------
def rational_run(m, k, n_updates, seed=3):
    rnd = random.Random(seed)
    s = round(5e6 / F_CLK * 2 ** 48)          # main step per clock for 5 MHz
    u = 0                                      # main NCO, unwrapped
    a, rho = 0, 0                              # rational accumulator and remainder
    worst = 0
    for _ in range(n_updates):
        s += rnd.randint(-2 ** 20, 2 ** 20)    # the PLL's correction, once per output sample
        q, r = divmod(m * s, k)
        u += CLOCKS * s
        a += CLOCKS * q + (rho + CLOCKS * r) // k
        rho = (rho + CLOCKS * r) % k
        worst = max(worst, abs(k * a + rho - m * u))
    return worst


# 2. radix-4 sequential divider -------------------------------------------------------------------------------------
def radix4_divide(dividend, k, bits=58):
    p, q = 0, 0
    for i in range(bits // 2 - 1, -1, -1):
        p = 4 * p + ((dividend >> (2 * i)) & 3)
        digit = 3 if p >= 3 * k else 2 if p >= 2 * k else 1 if p >= k else 0
        p -= digit * k
        q = 4 * q + digit
    return q, p


# 3.-5. demodulation through the model's chains -----------------------------------------------------------------------
def demodulate(m, k, branch=0, slip_at=None, n=2 ** 20, phi_s=0.7, phi_r=0.3, tau=10e-6):
    f0 = fr = 5e6
    t = np.arange(n) / lm.F_CH
    theta0 = 2 * np.pi * f0 * t
    if slip_at is not None:                    # the loop slips: its NCO gains one turn over 10 us
        ramp = np.clip((t - slip_at) / 10e-6, 0.0, 1.0)
        theta0 = theta0 + 2 * np.pi * ramp
    frac = m / k
    s = np.cos(2 * np.pi * frac * fr * t + phi_s)
    r = 0.9 * lm.square(2 * np.pi * fr * (t + lm.STAGGER) + phi_r)
    s_out = lm.chain(s * np.exp(-1j * (frac * theta0 + 2 * np.pi * m * branch / k)), 16)
    r_out = lm.chain(r * np.exp(-1j * theta0), 16)
    f_out = F_CLK / 32
    res = np.angle(r_out) - 2 * np.pi * f0 * lm.STAGGER          # wrapped residual, within +-pi while locked
    res_unw = np.unwrap(np.angle(r_out)) - 2 * np.pi * f0 * lm.STAGGER
    z_counted = lm.tc_filter(s_out * np.exp(-1j * frac * res_unw), f_out, tau, 4)
    z_plain = lm.tc_filter(s_out * np.exp(-1j * frac * res), f_out, tau, 4)
    expect = phi_s - frac * phi_r - 2 * np.pi * m * branch / k
    return np.arange(len(z_counted)) / f_out, z_counted, z_plain, expect


def main():
    print("1. rational accumulator, k A + rho = m U exactly:")
    for m, k in ((1, 2), (1, 3), (1, 8), (3, 2), (5, 3), (7, 1023), (250, 1), (1, 1023)):
        check(f"   m/k = {m}/{k}, largest |k A + rho - m U| over 10^5 updates", rational_run(m, k, 100000), 0, 0)

    print("2. radix-4 divider:")
    rnd = random.Random(5)
    bad = 0
    for _ in range(20000):
        k = rnd.randint(1, 1023)
        x = rnd.getrandbits(58)
        bad += radix4_divide(x, k) != divmod(x, k)
    check("   mismatches with divmod in 20,000 random cases", bad, 0, 0)

    print("3. phase of the result against phi_s - (m/k) phi_r:")
    for m, k in ((1, 2), (1, 3), (3, 2), (1, 8), (5, 3)):
        t, zc, _, expect = demodulate(m, k)
        ph = np.angle(np.mean(zc[len(zc) // 2:]))
        check(f"   m/k = {m}/{k}, phase error (rad)", wrap(ph - expect), 0.0, 1e-6)

    print("4. branches of m/k = 1/3:")
    ref = None
    branches = []
    for j in (0, 1, 2):
        t, zc, _, expect = demodulate(1, 3, branch=j)
        ph = np.angle(np.mean(zc[len(zc) // 2:]))
        branches.append((t, zc))
        if ref is None:
            ref = ph
        check(f"   branch {j}: phase step from branch 0 (rad)", wrap(ph - ref), wrap(-2 * np.pi * j / 3), 1e-6)

    print("5. a cycle slip at m/k = 1/2, at 0.8 ms:")
    t, zc, zp, expect = demodulate(1, 2, slip_at=0.8e-3)
    late = t > 1.2e-3
    check("   with the turn counter: phase error after the slip (rad)", wrap(np.angle(np.mean(zc[late])) - expect),
          0.0, 1e-6)
    check("   without it: phase step at the slip (rad)", abs(wrap(np.angle(np.mean(zp[late])) - expect)), np.pi, 1e-6)
    resources()
    draw(branches, (t, zc, zp, expect))


def resources():
    add, times, adder, comparator, mux, reg, dsp, bram, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator,
                                                                dhr.mux, dhr.reg, dhr.dsp, dhr.bram, dhr.lump)
    nco4 = [
        ("Rational NCO's accumulator of 48 bit with its step register", add(adder(48), reg(48))),
        ("Its phase offsets of samples 1-3 from q: q/4 and q/2 by wiring, 3q/4 by one 16-bit add, registers",
         add(adder(16), reg(144))),
        ("Per-sample phase, top 16 bits", times(3, adder(16))),
        ("Quarter-wave folding for four lanes, signs, control",
         add(times(4, mux(2, 10)), times(4, mux(2, 36)), lump(8, 8), lump(30, 30))),
        ("Tables, 2 dual-port copies of 1,024 x 36 bit", times(2, bram(1024, 36))),
    ]
    rational = [
        ("Remainder accumulator: 10-bit add, compare with k, subtract", add(adder(10), comparator(10), adder(10))),
        ("m x S once per update, 48 x 10 bit", dsp(2)),
        ("Radix-4 divider by k: 3k from k, three 12-bit comparisons, the subtraction, 58-bit dividend and quotient",
         add(adder(12), times(3, comparator(12)), mux(4, 12), adder(12), reg(116), lump(30, 10))),
    ]
    rotation = [
        ("(m/k) theta_r: the core's product by m, then times the host's 1/k", add(dsp(1), reg(32))),
        ("Branch phase: plus or minus m 2^32/k added at every wrap that the turn counter sees", add(adder(32),
                                                                                                    reg(32))),
        ("Marker: an edge latches the fraction's phase and the turn count", add(reg(48), lump(20, 10))),
        ("Control", lump(40, 40)),
    ]
    print("\nFractional demodulation, extra blocks (raw LUT, FF, DSP, BRAM36):")
    groups = {"front A: the signal's rational NCO with four lanes": nco4 + rational,
              "front B: rational step for a back end's NCO": rational,
              "rotation, branch and marker (both fronts)": rotation}
    for name, items in groups.items():
        raw = add(*[p for _, p in items])
        print(f"  {name}:")
        for d, p in items:
            print(f"    {d}: {p}")
        print(f"    sum {raw}; after the allowance {dhr.allowed(raw)}")


def draw(branches, slip):
    dhr.configure_plot_style()
    fig = plt.figure(figsize=(4.2 * 2 + 2.4, 3.24), constrained_layout=True)
    ax1, ax2, notes = fig.subplots(1, 3, width_ratios=[4.2, 4.2, 2.4])
    notes.axis("off")
    cols = [COLORS["teal_accent"], COLORS["purple_accent"], COLORS["brown_accent"]]
    for j, (t, zc) in enumerate(branches):
        ax1.plot(t * 1e3, np.degrees(np.angle(zc)), color=cols[j], linewidth=1.5,
                 label=f"$m/k = 1/3$, branch {j}")
    ax1.set_xlim(0, branches[0][0][-1] * 1e3)
    ax1.set_ylim(-180, 180)
    ax1.set_yticks([-180, -120, -60, 0, 60, 120, 180])
    ax1.set_xlabel("Time (ms)")
    ax1.set_ylabel("Phase of the result (deg)")
    ax1.text(0.03, 0.05, "(a)", transform=ax1.transAxes)
    t, zc, zp, expect = slip
    ax2.plot(t * 1e3, np.degrees(np.unwrap(np.angle(zp) - expect)), color=COLORS["warm_accent"], linewidth=1.5,
             label="$m/k = 1/2$, no turn counter")
    ax2.plot(t * 1e3, np.degrees(np.unwrap(np.angle(zc) - expect)), color=COLORS["primary"], linewidth=1.5,
             linestyle=(0, (5, 2)), label="$m/k = 1/2$, with the turn counter")
    ax2.axvline(0.8, color=COLORS["annotation"], linewidth=1.0, linestyle=":", label="Slip of the loop, 10 µs")
    ax2.set_xlim(0, t[-1] * 1e3)
    ax2.set_ylim(-200, 200)
    ax2.set_yticks([-180, -90, 0, 90, 180])
    ax2.set_xlabel("Time (ms)")
    ax2.set_ylabel("Phase error (deg)")
    ax2.text(0.03, 0.05, "(b)", transform=ax2.transAxes)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    leg = notes.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                       borderpad=0.0)
    lines = ["5 MHz square reference, signal at",
             "$(m/k)\\,f_r$, chains at 4.88 MSa/s,",
             "fourth-order filter, $\\tau$ = 10 µs",
             "(a) the three starts give phases",
             "120° apart: the branch",
             "(b) the loop gains one turn over",
             "10 µs at 0.8 ms; the step follows",
             "after the filter's delay"]
    notes.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                   ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "lockin_fraction"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
