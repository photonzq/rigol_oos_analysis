"""The PLL mode of the external-reference lock-in: loop design, response, acquisition, noise and cost
(Lockin_extref_implementation_plan.md, Section 9, and its Figure 27).

The loop: the vectoring CORDIC's angle of R is the phase detector (linear over +-pi), a proportional-integral filter
updates the NCO's step once per output sample, and the NCO integrates frequency to phase. The detector sees the
reference through the decimation chain, so the loop carries the chain's delay, 13/f_out, plus the 0.26 us pipeline
(main note Eq. 31) and one angle of 32 clocks (plan Section 2). Continuous design with the proportional gain K_p in Hz
of frequency correction per radian of phase error and the integral path's zero at f_z:

    L(s) = 2 pi K_p (1 + 2 pi f_z / s) / s * exp(-s tau_d),   |L| = 1 at f_c = K_p,
    phase margin = atan(f_c / f_z) - 360 deg * f_c * tau_d,

so 45 deg of margin with f_z = f_c / r gives f_c = (atan(r) - 45 deg) / (360 deg * tau_d). The discrete loop at f_out,
with the delay rounded up to whole output samples and one more sample for the NCO's update, checks the margins, gives
the closed-loop response H = L / (1 + L), its -3 dB and noise bandwidths, and the time responses: settling after a
phase step (the hand-over from the FLL), the largest frequency step without a cycle slip, and the error under a ramp.
Lock time against the reference frequency adds the crossing gate and the FLL's settling (plan Section 2) to the
loop's own settling, with the chain chosen by Eq. (7) of the plan. Counting rules for the extra blocks as in
dhr_budget.py. Comparison: Zurich Instruments MFLI, lock time typically below max(100 cycles, 1.2 ms) (user manual,
specifications, Table 3); HF2 PLL option, 50 MHz, 50 kHz PLL bandwidth, locked when the error's rms is below 5 deg
(HF2 user manual, PLL tab). A few seconds of run time.

Usage: python lockin_extref_pll.py
"""

import sys
from math import atan, ceil, degrees, log10, pi, sqrt
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import LogFormatterMathtext

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as dhr  # noqa: E402

FONT_SIZE = 8.0
COLORS = dhr.COLORS
F_CLK = 156.25e6
F_MAIN_MIN = F_CLK / (2 * 4096)          # slowest main chain, 19.07 kSa/s
F_MAX = F_CLK / 32                       # fastest chain with 32 clocks per sample, 4.88 MSa/s
PIPE = 0.26e-6                           # main note Eq. (31)
ANGLE = 32 / F_CLK                       # one iterative CORDIC angle
N_FS = -49.2
F_CH = 625e6


def chain_rate(fr):
    """Output rate by Eq. (7) of the plan, f_out <= 3.3 f_r, on the integer rate changes of the two decimators."""
    target = min(3.3 * fr, F_MAX)
    if target >= F_MAIN_MIN:
        r = max(16, ceil(F_CLK / (2 * target)))
        return F_CLK / (2 * r), False
    r2 = min(1024, ceil(F_MAIN_MIN / target))
    return F_MAIN_MIN / r2, True


def loop_delay(f_out, extended):
    tau = 13 / f_out + PIPE + ANGLE
    if extended:
        tau += 13 / F_MAIN_MIN
    return tau


def design_fc(tau, ratio, pm=45.0):
    return (degrees(atan(ratio)) - pm) / (360 * tau)


def open_loop(f, f_out, fc, fz, d):
    """Discrete open loop: PI at f_out, NCO accumulator, detector delay d samples plus one for the NCO's update."""
    z = np.exp(1j * 2 * pi * f / f_out)
    ki = 2 * pi * fz * fc / f_out
    pi_filter = fc + ki / (1 - 1 / z)
    nco = (2 * pi / f_out) * (1 / z) / (1 - 1 / z)
    return pi_filter * nco * z ** (-d)


def margins(f_out, fc, fz, d):
    f = np.logspace(np.log10(fc / 1000), np.log10(f_out / 2 * 0.999), 20000)
    lp = open_loop(f, f_out, fc, fz, d)
    mag = np.abs(lp)
    i = np.argmax(mag < 1)
    f_cross = f[i]
    pm = 180 + degrees(np.angle(lp[i]))
    ph = np.unwrap(np.angle(lp))
    j = np.argmax(ph < -pi)
    gm = -20 * np.log10(mag[j]) if j > 0 else float("inf")
    h = lp / (1 + lp)
    hm = np.abs(h)
    peak = 20 * np.log10(hm.max())
    f3 = f[np.argmax((hm < 1 / sqrt(2)) & (f > fc / 10))]
    bn = np.trapezoid(hm ** 2, f)
    return {"f_cross": f_cross, "pm": pm, "gm": gm, "peak": peak, "f3": f3, "bn": bn, "f": f, "h": h, "lp": lp}


def simulate(f_out, fc, fz, d, n, ref_phase):
    """Time-domain loop: returns the phase error e[k] = ref - nco for a given reference phase sequence."""
    ki = 2 * pi * fz * fc / f_out
    nco = np.zeros(n + 1)
    e = np.zeros(n)
    integ = 0.0
    for k in range(n):
        e[k] = ref_phase[k] - nco[k]
        obs = e[k - d] if k >= d else 0.0
        integ += ki * obs
        u = fc * obs + integ
        nco[k + 1] = nco[k] + 2 * pi * u / f_out
    return e


def settle_time(f_out, fc, fz, d, tol=0.01):
    n = int(40 * f_out / fc) + 4 * d
    e = simulate(f_out, fc, fz, d, n, np.ones(n))
    outside = np.nonzero(np.abs(e) > tol)[0]
    return (outside[-1] + 1) / f_out if len(outside) else 0.0


def max_step(f_out, fc, fz, d):
    """Largest frequency step (Hz) whose phase error stays below pi, by bisection."""
    lo, hi = 0.0, 50 * fc
    n = int(60 * f_out / fc) + 4 * d
    t = np.arange(n) / f_out
    for _ in range(40):
        mid = (lo + hi) / 2
        e = simulate(f_out, fc, fz, d, n, 2 * pi * mid * t)
        if np.max(np.abs(e)) < pi:
            lo = mid
        else:
            hi = mid
    return lo


def acquisition_time(fr, f_out):
    gate = max(2 ** 7 / F_CLK, 4 / fr)
    fll = 256 / f_out            # four FLL updates, each a mean over 64 output samples
    return gate, fll


def main():
    f_out = F_MAX
    tau = loop_delay(f_out, False)
    d = ceil(tau * f_out)
    print(f"4.88 MSa/s chain: loop delay {tau * 1e6:.3f} us = {tau * f_out:.2f} output samples, modelled as {d} + 1")
    print(f"  one integrator only (main note Eq. 43): f_c = 1/(8 tau) = {1 / (8 * tau) / 1e3:.1f} kHz")
    rows = []
    for ratio in (4, 10):
        fc = design_fc(tau, ratio)
        fz = fc / ratio
        m = margins(f_out, fc, fz, d)
        ts = settle_time(f_out, fc, fz, d)
        dfmax = max_step(f_out, fc, fz, d)
        rows.append((ratio, fc, fz, m, ts, dfmax))
        print(f"  PI with f_z = f_c/{ratio}: f_c = {fc / 1e3:.1f} kHz, f_z = {fz / 1e3:.2f} kHz; discrete: crossover "
              f"{m['f_cross'] / 1e3:.1f} kHz, phase margin {m['pm']:.1f} deg, gain margin {m['gm']:.1f} dB; closed "
              f"loop: peaking {m['peak']:.1f} dB, -3 dB at {m['f3'] / 1e3:.1f} kHz, noise bandwidth "
              f"{m['bn'] / 1e3:.1f} kHz")
        print(f"    settling to 1 % after a phase step: {ts * 1e6:.0f} us; largest frequency step without a slip: "
              f"{dfmax / 1e3:.1f} kHz; ramp error for 1 MHz/s: {1e6 / (fc * 2 * pi * fz) * 1e3:.2f} mrad")
        s_phi = 10 ** (N_FS / 20) / sqrt(F_CH / 2)
        print(f"    locked NCO's phase noise from a full-scale reference's white noise: {s_phi * 1e6:.3f} urad/rtHz x "
              f"sqrt({m['bn'] / 1e3:.1f} kHz) = {s_phi * sqrt(m['bn']) * 1e6:.1f} urad rms")
    print(f"  in NCO units: 1 Hz = {2 ** 48 / 1.25e9:.4g} steps of the 48-bit accumulator (DDC plan Eq. 1)")

    # scaling with the reference frequency
    print("\nLoop bandwidth and lock time against the reference frequency (f_z = f_c/4, 45 deg):")
    fr_grid = np.logspace(np.log10(6.0), np.log10(5e7), 49)   # from the lowest f_r that Eq. (7) allows, 5.6 Hz
    out = []
    for fr in fr_grid:
        fo, ext = chain_rate(fr)
        tau_r = loop_delay(fo, ext)
        fc = design_fc(tau_r, 4)
        d_r = ceil(tau_r * fo)
        ts = settle_time(fo, fc, fc / 4, d_r)
        gate, fll = acquisition_time(fr, fo)
        out.append((fr, fo, fc, gate + fll + ts))
    for fr, fo, fc, tl in out:
        if any(abs(log10(fr) - log10(x)) < 0.07 for x in (6, 100, 1e3, 1e4, 1e5, 1e6, 5e6, 5e7)):
            mfli = max(100 / fr, 1.2e-3) if fr <= 5e6 else float("nan")
            print(f"  f_r {fr:9.3g} Hz: chain {fo:9.4g} Sa/s, f_c {fc:9.3g} Hz (f_r/f_c = {fr / fc:6.1f}), lock "
                  f"{tl:9.3g} s = {tl * fr:9.3g} periods; MFLI {mfli:9.3g} s")

    # what the PLL mode adds to the core (the PI path itself is already in the core's count)
    add, times, adder, comparator, mux, reg, dsp, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator, dhr.mux,
                                                          dhr.reg, dhr.dsp, dhr.lump)
    items = [
        ("Lane offsets from the step every update: K/4, K/2, 3K/4 by wiring and one add, top 16 bits", adder(16)),
        ("Acquisition sequencer: counter, FLL, PLL hand-over; integrator preset from the FLL's step", lump(60, 60)),
        ("Hold-over: the integrator frozen while the lock indicator is off", lump(20, 10)),
        ("Lock indicator's rms: squared error (time-shared product) and a 48-bit mean", add(dsp(1), adder(48))),
        ("Unwrapped phase: 16-bit turn counter with slip detection", add(adder(16), times(2, comparator(32)))),
        ("Control", lump(40, 40)),
        # demodulation at fractions m/k of the reference is counted in lockin_extref_fraction.py (plan Section 10)
    ]
    raw = add(*[p for _, p in items])
    print("\nPLL mode beyond the core's proportional-integral path (raw LUT, FF, DSP, BRAM36):")
    for desc, p in items:
        print(f"  {desc}: {p}")
    print(f"  sum {raw}; after the allowance {dhr.allowed(raw)}")
    draw(rows[0], out)


def draw(design, scan):
    dhr.configure_plot_style()
    ratio, fc, fz, m, ts, dfmax = design
    fig = plt.figure(figsize=(4.2 * 2 + 2.4, 3.24), constrained_layout=True)
    ax1, ax2, notes = fig.subplots(1, 3, width_ratios=[4.2, 4.2, 2.4])
    notes.axis("off")
    f = m["f"]
    sel = f <= 2e6
    ax1.semilogx(f[sel], 20 * np.log10(np.abs(m["h"][sel])), color=COLORS["primary"], linewidth=1.5,
                 label="Reference phase to NCO phase, $H$")
    ax1.semilogx(f[sel], 20 * np.log10(np.abs(1 - m["h"][sel])), color=COLORS["warm_accent"], linewidth=1.5,
                 linestyle=(0, (5, 2)), label="Phase error, $1 - H$")
    ax1.axvline(fc, color=COLORS["annotation"], linewidth=1.0, linestyle=":", label="Design crossover $f_c$")
    ax1.set_xlim(1e2, 2e6)
    ax1.set_ylim(-60, 10)
    ax1.set_xlabel("Frequency (Hz)")
    ax1.set_ylabel("Magnitude (dB)")
    ax1.xaxis.set_major_formatter(LogFormatterMathtext())
    ax1.text(0.03, 0.06, "(a)", transform=ax1.transAxes)
    fr = np.array([s[0] for s in scan])
    tl = np.array([s[3] for s in scan])
    fcs = np.array([s[2] for s in scan])
    ax2.loglog(fr, tl, color=COLORS["primary"], linewidth=1.5, label="Lock time, this plan's PLL")
    mf = fr <= 5e6
    ax2.loglog(fr[mf], np.maximum(100 / fr[mf], 1.2e-3), color=COLORS["cool_accent"], linewidth=1.5,
               linestyle=(0, (5, 2)), label="MFLI, typical lock time")
    ax2.loglog(fr, 1 / fcs, color=COLORS["neutral"], linewidth=1.5, linestyle=":", label="$1/f_c$ of the loop")
    ax2.set_xlabel(r"Reference frequency, $f_r$ (Hz)")
    ax2.set_ylabel("Time (s)")
    ax2.xaxis.set_major_formatter(LogFormatterMathtext())
    ax2.yaxis.set_major_formatter(LogFormatterMathtext())
    ax2.text(0.03, 0.06, "(b)", transform=ax2.transAxes)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    leg = notes.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                       borderpad=0.0)
    lines = [f"(a) 4.88 MSa/s chain, delay 3.13 µs;",
             rf"PI with $f_z = f_c/{ratio}$, 45° designed,",
             f"{m['pm']:.1f}° in the discrete loop:",
             rf"$f_c$ = {fc / 1e3:.1f} kHz, noise bandwidth",
             f"{m['bn'] / 1e3:.0f} kHz, peaking {m['peak']:.1f} dB",
             "(b) chain by Eq. (7); lock time = crossing",
             "gate + FLL + loop settling to 1 %"]
    notes.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                   ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "lockin_pll_loop"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
