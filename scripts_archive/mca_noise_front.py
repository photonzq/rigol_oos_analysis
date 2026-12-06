"""Noise analysis and front-end choice for MCA_implementation_plan.md (its Sections 3 and 5), with their figures.

Parts:
  A. Noise densities per full scale (Eqs. 5 and 9): the DHO's -50 dBFS per sample (main note Section 5.13) in its
     three channel modes, and the Red Pitaya STEMlab 125-14's sigma = 3.5 codes = 0.45 mV at 125 MSa/s on its +-1 V
     range, inputs terminated, white from 0 to 62.5 MHz (Red Pitaya documentation, "Fast Analog Inputs" of the
     original generation, Figures 4.8 and 4.9).
  B. Range use (Eq. 8) and the comparison at decade count rates (Eq. 10: the rise time that loses 10 % of the pulses
     to pile-up), for the DHO's modes and the Red Pitaya with and without an offset in front of it.
  C. 1/f noise (Eq. 6): the trapezoid's constant c(rho) by quadrature, a Monte Carlo of white plus 1/f noise through
     the trapezoid against Eq. (6), and the line width against the rise time for assumed corners (conditions; the
     corner is not measured).
  D. The front (Eqs. 15-19): the trapezoid on boxcar means equals the full-rate trapezoid (checked to rounding); the
     error the cores' offset pattern (+90 +14 +3 -18 -37 -20 -45 +9 codes, one channel, stored calibration; OOS
     docs/protocols/adc-mode.md, Section 6) leaves in a trapezoid against its window length; the spread that a coarse
     sampling grid leaves on the flat top, against the decimation; and the noise and span of the trapezoid behind the
     DDC plan's 47-tap half-band.
  E. Where the sampling rate helps (Section 3): the gap per sample in dBFS and in codes, the rise time that the 10 %
     pile-up budget at 1 M/s leaves for pulses rising in 5 ns on the Red Pitaya (8 ns samples), behind the one-clock
     boxcar (6.4 ns) and on the raw samples (0.8 ns), with Eq. (17)'s margin, the resulting line-width ratios, the
     unresolved pile-up fractions for pulse-pair resolutions of 15 and 4 ns, and the LUT estimate of a fast filter on
     the raw samples.

Checks print value, reference, error and tolerance (or value, limit and margin). Run time is about ten seconds; no
array exceeds 4.2 million samples. Usage: python mca_noise_front.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import firwin

from mca_model import COLORS, FONT_SIZE, LW, configure_plot_style, measured_trapezoid, sigma_v, trapezoid

OUT = Path(__file__).resolve().parent.parent / "figures"
RESULTS = []

L_FS = -50.0
DHO = {"DHO, one channel": 1.25e9, "DHO, two channels": 625e6, "DHO, four channels": 312.5e6}
RP_SIGMA = 0.45e-3      # V rms, Red Pitaya docs Figure 4.8 (Gaussian fit, 3.5 codes)
RP_FS = 2.0             # V peak to peak, +-1 V (LV jumpers)
RP_RATE = 125e6
RHO = 0.25              # flat top / rise time
H_FRAC = 0.9            # largest pulse as a share of the usable range
CORE_PATTERN = np.array([90, 14, 3, -18, -37, -20, -45, 9], float)  # codes, one turn, one-channel mode


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"CHECK {name}: value {value:.4g}, reference {reference:.4g}, error {err:+.3g}, tolerance {tol:.3g} -> "
          f"{'pass' if ok else 'FAIL'}")


def check_limit(name, value, limit, below=True):
    margin = (limit - value) if below else (value - limit)
    ok = margin >= 0
    RESULTS.append(ok)
    print(f"CHECK {name}: value {value:.4g}, limit {'below' if below else 'above'} {limit:.4g}, margin {margin:+.3g} "
          f"-> {'pass' if ok else 'FAIL'}")


def db(x):
    return 20 * np.log10(x)


# ------------------------------------------------------------------------------------------------ part A
def density_dbfs_hz(l_fs, f_s):
    """Eq. (9): per-sample noise relative to a full-scale sine, spread white over 0 to f_s/2, per hertz."""
    return l_fs - 10 * np.log10(f_s / 2)


def part_a():
    print("== Part A: noise densities per full scale")
    l_rp = db(RP_SIGMA / (RP_FS / (2 * np.sqrt(2))))
    check("Red Pitaya per-sample noise relative to a full-scale sine, dBFS (0.45 mV on +-1 V)", l_rp, -63.9, 0.05)
    out = {}
    for name, f_s in DHO.items():
        out[name] = density_dbfs_hz(L_FS, f_s)
        print(f"  Eq. (9): {name}: {L_FS:.1f} dBFS per sample at {f_s / 1e6:g} MSa/s -> {out[name]:.1f} dBFS/Hz")
    out["Red Pitaya"] = density_dbfs_hz(l_rp, RP_RATE)
    print(f"  Eq. (9): Red Pitaya: {l_rp:.1f} dBFS per sample at 125 MSa/s -> {out['Red Pitaya']:.1f} dBFS/Hz")
    for name in DHO:
        d = out[name] - out["Red Pitaya"]
        print(f"    {name} against the Red Pitaya: {d:+.1f} dB, line width x{10 ** (d / 20):.2f} for the same range use")
    # Eq. (5): the white density in volts at 100 mV/div, and the trapezoid's variance S_w / tau_r
    s_w = 2 * sigma_v(0.874) ** 2 / 1.25e9
    print(f"  Eq. (5): S_w at 100 mV/div = {np.sqrt(s_w) * 1e9:.1f} nV/rtHz; sigma_h at 1 us = "
          f"{np.sqrt(s_w / 1e-6) * 1e6:.2f} uV")
    check("Eq. (5) against Eq. (2) at 100 mV/div, 1 us (ratio)", np.sqrt(s_w / 1e-6) /
          (sigma_v(0.874) * np.sqrt(2 / (1e-6 * 1.25e9))), 1.0, 1e-9)
    return out, l_rp


# ------------------------------------------------------------------------------------------------ part B
def tau_rule(n, p_keep=0.9, rho=RHO):
    """Eq. (10): rise time at which pile-up rejects 1 - p_keep of the pulses, a pulse being clean when no other one
    falls in the trapezoid's support at the flat-top sample, a window of the span (2 + rho) tau_r in all (Eq. 14)."""
    return -np.log(p_keep) / (n * (2 + rho))


def fwhm_over_hmax(sigma_rel_fs, f_s, tau, usable_share):
    """Line width relative to the largest pulse, for a noise of sigma_rel_fs (rms, relative to the range) per sample,
    when the largest pulse fills H_FRAC of a usable share of the range (Eq. 8)."""
    return 2.355 * sigma_rel_fs * np.sqrt(2.0 / (tau * f_s)) / (H_FRAC * usable_share)


def part_b():
    print("\n== Part B: range use and the comparison at decade count rates")
    s_dho = sigma_v(1.0)                 # relative to the DHO's range
    s_rp = RP_SIGMA / RP_FS              # relative to the Red Pitaya's 2 V range
    rows = []
    print("  | Rate | tau_r | DHO 1 ch | DHO 2 ch | DHO 4 ch | RP, half range | RP, offset in front |")
    for n in (1e3, 1e4, 1e5, 1e6):
        t = tau_rule(n)
        vals = [fwhm_over_hmax(s_dho, f, t, 1.0) for f in DHO.values()]
        vals += [fwhm_over_hmax(s_rp, RP_RATE, t, 0.5), fwhm_over_hmax(s_rp, RP_RATE, t, 1.0)]
        rows.append((n, t, vals))
        print(f"  | {n:.0e} /s | {t * 1e6:.3f} us | " + " | ".join(f"{v * 1e4:.2f}e-4 ({v * 3000:.2f} keV)"
                                                                 for v in vals) + " |")
    check("Eq. (10) at 1e4 /s, rise time, us", tau_rule(1e4) * 1e6, 4.683, 0.002)
    t = tau_rule(1e4)
    print(f"  samples per rise at 1e6 /s: DHO at 156.25 MSa/s {tau_rule(1e6) * 156.25e6:.1f}, "
          f"Red Pitaya {tau_rule(1e6) * RP_RATE:.1f}")
    return rows


# ------------------------------------------------------------------------------------------------ part C
def c_flicker(rho, x_max=400.0, n=4_000_001):
    """c(rho) of Eq. (6): integral over x = f tau_r of sinc^2(pi x) 4 sin^2(pi x (1 + rho)) / x."""
    x = np.linspace(1e-9, x_max, n)
    s = np.sinc(x) ** 2 * 4 * np.sin(np.pi * x * (1 + rho)) ** 2
    return np.trapezoid(s / x, x) + 1.0 / (2 * np.pi ** 2 * x_max ** 2)


def white_integral(rho, x_max=400.0, n=4_000_001):
    x = np.linspace(0.0, x_max, n)
    s = np.sinc(x) ** 2 * 4 * np.sin(np.pi * x * (1 + rho)) ** 2
    return np.trapezoid(s, x)


def colored_noise(n, f_s, s_w, f_c, rng):
    """Real noise with single-sided PSD S_w (1 + f_c / f), by shaping white noise in the frequency domain."""
    f = np.fft.rfftfreq(n, 1.0 / f_s)
    psd = np.zeros_like(f)
    psd[1:] = s_w * (1.0 + f_c / f[1:])
    amp = np.sqrt(n * f_s * psd / 2.0)
    spec = amp * (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) / np.sqrt(2.0)
    spec[0] = 0.0
    spec[-1] = spec[-1].real * np.sqrt(2.0)
    return np.fft.irfft(spec, n=n)


def part_c(rng):
    print("\n== Part C: 1/f noise")
    c = c_flicker(RHO)
    w = white_integral(RHO)
    print(f"  Eq. (6): c({RHO}) = {c:.3f}; white integral {w:.4f} (1 by Parseval)")
    check("white-noise integral of the trapezoid, against 1", w, 1.0, 0.002)
    # with no flat top the trapezoid is the difference of two adjacent means, i.e. twice the Allan variance, whose
    # flicker-noise factor is 2 ln 2
    check("Eq. (6): c(0) against 4 ln 2", c_flicker(0.0), 4 * np.log(2), 1e-4)
    f_sim = 15.625e6
    n = 2 ** 22
    s_w, f_c = 1.0, 1e5
    x = colored_noise(n, f_sim, s_w, f_c, rng)
    for k in (8, 32, 128):
        m = int(RHO * k)
        tau = k / f_sim
        t = trapezoid(x, k, m)[2 * k + m:]
        expect = s_w / tau * (1 + c * f_c * tau)
        print(f"  Monte Carlo, k = {k} ({tau * 1e6:.2f} us): variance / Eq. (6) = {t.var() / expect:.3f} "
              f"(1/f share {c * f_c * tau / (1 + c * f_c * tau) * 100:.0f} %)")
        if k == 32:
            check("Eq. (6) by Monte Carlo with a 100 kHz corner, k = 32 (variance ratio)", t.var() / expect, 1.0, 0.1)
    return c


# ------------------------------------------------------------------------------------------------ part D
def pattern_error_rms(k, m, pattern=CORE_PATTERN):
    """Eq. (16): rms over the eight start phases of the offset pattern's contribution to a trapezoid of windows k
    (raw samples) separated by k + m."""
    p = len(pattern)
    errs = []
    for phi in range(p):
        new = pattern[(phi + np.arange(k)) % p].mean()
        old = pattern[(phi - k - m + np.arange(k)) % p].mean()
        errs.append(new - old)
    return float(np.sqrt(np.mean(np.square(errs))))


def block_means_of_pulse(t0, block, n_blocks, tau_d=50e-6, tau_rise=20e-9):
    """Exact block means of h(t) = exp(-(t - t0)/tau_d) - exp(-(t - t0)/tau_rise) for t >= t0, blocks of length
    `block` seconds starting at t = 0 (the limit of fine raw sampling)."""
    a = np.arange(n_blocks) * block
    b = a + block
    lo = np.maximum(a, t0)
    hi = np.maximum(b, t0)

    def integ(tau):
        return tau * (np.exp(-(lo - t0) / tau) - np.exp(-(hi - t0) / tau))

    return (integ(tau_d) - integ(tau_rise)) / block


def granularity_spread(d, tau_r, tau_f, n_pulses, rng, tau_rise=20e-9):
    """Noiseless spread of flat-top heights when the processing rate is 156.25 MSa/s / d and the trigger is the block
    holding the pulse's start (Eq. 17)."""
    t_d = d / 156.25e6
    k = max(1, int(round(tau_r / t_d)))
    m = max(1, int(round(tau_f / t_d)))
    pre = 2 * k + m + 4
    n_blocks = pre + 2 * k + m + 8
    b = np.exp(-t_d / 50e-6)
    hts = []
    for _ in range(n_pulses):
        t0 = (pre + rng.uniform(0, 1)) * t_d
        y = block_means_of_pulse(t0, t_d, n_blocks, tau_rise=tau_rise)
        tr = trapezoid(y, k, m, b=b)
        j0 = pre  # block holding the start
        hts.append(tr[j0 + k + m - 1])
    hts = np.array(hts)
    return float(np.std(hts) / np.median(hts)), k, m


def part_d(rng):
    print("\n== Part D: the front")
    # Eq. (15): trapezoid on block means equals the full-rate trapezoid at the blocks' last samples
    r = 8
    x = rng.standard_normal(r * 50_000)
    x[r * 20_000:] += 3.0
    y = x.reshape(-1, r).mean(axis=1)
    kd, md = 125, 31
    t_dec = trapezoid(y, kd, md)
    t_raw = trapezoid(x, r * kd, r * md)
    j = np.arange(2 * kd + md, len(y))
    diff = np.max(np.abs(t_dec[j] - t_raw[r * j + r - 1]))
    check_limit("Eq. (15): largest difference between the trapezoid on block means and on raw samples", diff, 1e-9)
    # Eq. (16): the offset pattern against the window length near 1 us at 1.25 GSa/s
    sig_codes = sigma_v(4096.0)
    for k in (1248, 1249, 1250, 1252, 1256):
        m = k // 4
        print(f"  Eq. (16): k = {k} (k mod 8 = {k % 8}): pattern error {pattern_error_rms(k, m):.4f} codes rms; "
              f"noise {sig_codes * np.sqrt(2 / k):.3f} codes rms")
    check_limit("Eq. (16): pattern error for k = 1248 (a multiple of 8), codes", pattern_error_rms(1248, 312), 1e-12)
    # Eq. (17): granularity
    spreads = {}
    for d in (1, 2, 4, 8, 16, 32, 64):
        s, k, m = granularity_spread(d, 2e-6, 0.25e-6, 120, rng)
        spreads[d] = s
        print(f"  Eq. (17): D = {d:2d} ({d * 6.4:6.1f} ns per sample): k = {k}, m = {m}, noiseless spread "
              f"{s:.2e} of the height")
    check_limit("Eq. (17): noiseless spread with D = 8 (51 ns grid, 0.25 us flat top)", spreads[8], 1e-5)
    # Eq. (18): delay depth
    for tau_r, tau_f in ((1e-6, 0.25e-6), (6e-6, 1.5e-6), (20e-6, 5e-6)):
        d = int(2 ** np.ceil(np.log2(max(1.0, (tau_r + tau_f) * 156.25e6 / 1024))))
        print(f"  Eq. (18): tau_r {tau_r * 1e6:g} us, flat top {tau_f * 1e6:g} us: D = {d}")
    # Eq. (19): the trapezoid behind the 47-tap half-band
    g = firwin(47, 0.5, window=("kaiser", 6.09))
    g = g / g.sum()
    k, m = 156, 39
    h = np.concatenate([np.full(k, 1.0 / k), np.zeros(m), np.full(k, -1.0 / k)])
    hg = np.convolve(h, g)
    ratio = np.sqrt(np.sum(hg ** 2) / np.sum(h ** 2))
    print(f"  Eq. (19): noise of the trapezoid behind the half-band / alone = {ratio:.4f}; span +{len(g) - 1} samples "
          f"= {(len(g) - 1) / 156.25e6 * 1e6:.2f} us")
    check_limit("Eq. (19): the half-band does not raise the trapezoid's noise (ratio)", ratio, 1.0)
    return spreads


# ------------------------------------------------------------------------------------------------ part E
def best_rise(t_sample, t_rise, budget):
    """Largest trapezoid rise k (samples) inside a span budget 2 k T + m T, with the flat top m the smallest number of
    samples that satisfies Eq. (17), (m - 1) T >= t_rise."""
    m = int(np.ceil(t_rise / t_sample - 1e-9)) + 1
    k = int(np.floor((budget - m * t_sample) / (2 * t_sample) + 1e-9))
    return k, m


def part_e():
    print("\n== Part E: where the sampling rate helps")
    gap_fs = L_FS - db(RP_SIGMA / (RP_FS / (2 * np.sqrt(2))))
    gap_codes = db((sigma_v(4096.0) / 4096) / (3.5 / 16384))
    print(f"  noise per sample: DHO above Red Pitaya by {gap_fs:.1f} dB in dBFS, {gap_codes:.1f} dB in codes; "
          f"Red Pitaya {RP_SIGMA * 1e3 / 3.5:.4f} mV per code against the nominal {2000 / 16384:.4f}")
    check("gap per sample in dBFS (Eq. 9's two levels)", gap_fs, 13.9, 0.05)
    check("gap per sample in codes, 4.6 LSB of 4096 against 3.5 of 16,384", gap_codes, 14.4, 0.05)
    budget = -np.log(0.9) / 1e6
    base = (sigma_v(1.0) / (RP_SIGMA / RP_FS)) * np.sqrt(RP_RATE / 1.25e9) * 0.5
    print(f"  span budget at 1 M/s: {budget * 1e9:.2f} ns; DHO one channel against a stock Red Pitaya: {base:.3f}")
    taus = {}
    for name, t_s in (("Red Pitaya", 8e-9), ("DHO behind the boxcar", 6.4e-9), ("DHO on raw samples", 0.8e-9)):
        k, m = best_rise(t_s, 5e-9, budget)
        taus[name] = k * t_s
        print(f"  {name}: k = {k}, m = {m}: rise {k * t_s * 1e9:.1f} ns, flat top {m * t_s * 1e9:.1f} ns, "
              f"span {(2 * k + m) * t_s * 1e9:.1f} ns, margin {(m - 1) * t_s * 1e9:.1f} ns")
    r_box = base * np.sqrt(taus["Red Pitaya"] / taus["DHO behind the boxcar"])
    r_raw = base * np.sqrt(taus["Red Pitaya"] / taus["DHO on raw samples"])
    check("line-width ratio at 1 M/s, 5 ns rise, DHO behind the boxcar against the Red Pitaya", r_box, 0.742, 0.002)
    check("line-width ratio at 1 M/s, 5 ns rise, DHO on raw samples against the Red Pitaya", r_raw, 0.711, 0.002)
    for t_pp in (15e-9, 4e-9):
        print(f"  unresolved pile-up at 1 M/s for t_pp = {t_pp * 1e9:g} ns: {(1 - np.exp(-1e6 * t_pp)) * 100:.2f} %")
    luts = 8 * (3 * 16 + 16) * 1.5
    print(f"  fast filter on raw samples: 8 x (3 x 16 + 16) x 1.5 = {luts:.0f} LUTs, rounded up to 50: "
          f"{int(np.ceil(luts / 50) * 50)}")


# ------------------------------------------------------------------------------------------------ figures
def _fig():
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 + 2.3, 3.24), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[4.2, 2.3])
    notes_ax.axis("off")
    return fig, ax, notes_ax


def _notes(ax, notes_ax, lines):
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    if lines:
        notes_ax.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10),
                          textcoords="offset points", ha="left", va="top", linespacing=1.5)


def _save(fig, name):
    out = OUT / name
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


def figure_compare():
    fig, ax, notes_ax = _fig()
    n = np.logspace(np.log10(300), np.log10(3e6), 200)
    t = tau_rule(n)
    s_dho = sigma_v(1.0)
    s_rp = RP_SIGMA / RP_FS
    styles = [("-", COLORS["primary"]), ((0, (5, 2)), COLORS["primary"]), ((0, (1.5, 1.5)), COLORS["primary"])]
    dec = np.array([1e3, 1e4, 1e5, 1e6])
    td = tau_rule(dec)
    for (name, f_s), (ls, c) in zip(DHO.items(), styles):
        ax.plot(n, fwhm_over_hmax(s_dho, f_s, t, 1.0) * 100, ls=ls, color=c, lw=LW, label=name)
        ax.plot(dec, fwhm_over_hmax(s_dho, f_s, td, 1.0) * 100, "o", ms=3, color=c, label="_nolegend_")
    for share, ls, lbl in ((0.5, "-", "Red Pitaya, half range"), (1.0, (0, (5, 2)), "Red Pitaya, offset in front")):
        ax.plot(n, fwhm_over_hmax(s_rp, RP_RATE, t, share) * 100, color=COLORS["warm_accent"], lw=LW, ls=ls,
                label=lbl)
        ax.plot(dec, fwhm_over_hmax(s_rp, RP_RATE, td, share) * 100, "s", ms=3, color=COLORS["warm_accent"],
                label="_nolegend_")
    meas = measured_trapezoid()
    if meas is not None:
        # with the measured density a longer rise is not better: take the quietest rise the rate allows
        t_m, s_1v, _ = meas
        log_t, log_s = np.log(t_m), np.log(s_1v)
        def best(tmax):
            grid = np.exp(np.linspace(log_t[0], np.log(tmax), 400))
            return np.exp(np.interp(np.log(grid), log_t, log_s)).min()
        y = np.array([best(x) for x in t]) * 2.355 / (0.9 * 8.74) * 100
        yd = np.array([best(x) for x in td]) * 2.355 / (0.9 * 8.74) * 100
        ax.plot(n, y, color=COLORS["purple_accent"], lw=LW, label="DHO, one channel, density\nmeasured on 1 V/div")
        ax.plot(dec, yd, "D", ms=3, color=COLORS["purple_accent"], label="_nolegend_")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(300, 3e6)
    ax.set_xlabel("Input rate (pulses/s)")
    ax.set_ylabel("Line width from the digitizer (FWHM, % of the largest pulse)")
    _notes(ax, notes_ax, [
        "Points: 1 k, 10 k, 100 k, 1 M per s,",
        "with the rise time for 10 % pile-up",
        r"loss: 46.8 $\mu$s, 4.68 $\mu$s, 468 ns, 46.8 ns",
        "Largest pulse at 90 % of the",
        "usable range; white noise, but for",
        "the measured density, which takes",
        "the quietest rise the rate allows",
        "DHO: $-50$ dBFS per sample;",
        "Red Pitaya: 0.45 mV at 125 MSa/s",
        r"on $\pm$1 V (its documentation)",
    ])
    _save(fig, "mca_rp_compare")


def figure_flicker(c):
    fig, ax, notes_ax = _fig()
    tau = np.logspace(np.log10(0.05e-6), np.log10(30e-6), 200)
    base = 2.355 * sigma_v(1.0) * np.sqrt(2.0 / (tau * 1.25e9)) * 3000 / 0.9
    cols = [COLORS["primary"], COLORS["cool_accent"], COLORS["brown_accent"], COLORS["warm_accent"]]
    styles = ["-", (0, (5, 2)), (0, (3, 1, 1, 1)), (0, (1.5, 1.5))]
    for f_c, col, ls in zip((0.0, 1e4, 1e5, 1e6), cols, styles):
        y = base * np.sqrt(1 + c * f_c * tau)
        lbl = "White only" if f_c == 0 else (f"Corner {f_c / 1e6:g} MHz" if f_c >= 1e6 else f"Corner {f_c / 1e3:g} kHz")
        ax.plot(tau * 1e6, y, color=col, ls=ls, lw=LW, label=lbl)
    meas = measured_trapezoid()
    if meas is not None:
        t_m, s_1v, _ = meas
        sel = (t_m >= 0.05e-6) & (t_m <= 30e-6)
        ax.plot(t_m[sel] * 1e6, 2.355 * s_1v[sel] / (0.9 * 8.74) * 3000, color=COLORS["purple_accent"], lw=LW,
                label="Density measured\non 1 V/div")
    # the same density behind the pole-zero correction for the 50 us tails of Section 4 (design B)
    meas_pz = measured_trapezoid(pz=True)
    if meas_pz is not None:
        t_m, s_1v, _ = meas_pz
        sel = (t_m >= 0.05e-6) & (t_m <= 30e-6)
        ax.plot(t_m[sel] * 1e6, 2.355 * s_1v[sel] / (0.9 * 8.74) * 3000, color=COLORS["purple_accent"], lw=LW,
                ls=(0, (5, 2)), label="The same behind the\npole-zero correction")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.05, 30)
    ax.set_xlabel(r"Trapezoid rise time, $\tau_r$ ($\mu$s)")
    ax.set_ylabel("Line width from the scope's noise (keV)")
    _notes(ax, notes_ax, [
        "DHO one channel, 3 MeV over",
        "90 % of the range; flat top a",
        f"quarter of the rise, c = {c:.2f}",
        "Corners (conditions) and the",
        "solid purple curve, the density",
        "measured on 1 V/div (main",
        "note Section 5.13): plain",
        "trapezoid. Dashed purple: the",
        "same behind the pole-zero",
        r"correction for 50 $\mu$s tails",
        "(Section 4)",
    ])
    _save(fig, "mca_flicker")


def figure_pattern():
    fig, ax, notes_ax = _fig()
    ks = np.arange(1232, 1281)
    err = [pattern_error_rms(k, k // 4) for k in ks]
    noise = sigma_v(4096.0) * np.sqrt(2 / ks)
    ax.plot(ks, err, color=COLORS["warm_accent"], lw=LW, marker="o", ms=2.5, label="Offset pattern, rms over phases")
    ax.plot(ks, noise, color=COLORS["primary"], lw=LW, ls=(0, (5, 2)), label="Noise, Eq. (2)")
    ax.set_xlabel("Trapezoid window, $k$ (samples at 1.25 GSa/s)")
    ax.set_ylabel("Error in the height (codes rms)")
    ax.set_ylim(0, 0.25)
    _notes(ax, notes_ax, [
        "Pattern of one turn:",
        "+90 +14 +3 $-18$ $-37$ $-20$ $-45$ +9",
        "codes (stored calibration,",
        "one channel; OOS adc-mode.md)",
        "Zero at every multiple of 8",
        "Gap between the windows k/4",
    ])
    _save(fig, "mca_core_pattern")


def figure_granularity(spreads):
    fig, ax, notes_ax = _fig()
    ds = sorted(spreads)
    grid = [d * 6.4 for d in ds]
    ax.plot(grid, [max(spreads[d], 1e-9) for d in ds], color=COLORS["primary"], lw=LW, marker="s", ms=3,
            label="Noiseless spread of the height")
    floor = sigma_v(1.0) * np.sqrt(2.0 / (2e-6 * 1.25e9)) / 0.3   # Eq. (2) relative to a pulse of 30 % of the range
    ax.axhline(floor, color=COLORS["neutral"], lw=1.0, ls=(0, (5, 2)), label="Noise, Eq. (2), 30 % pulse")
    # Eq. (17) with the flat top rounded to whole samples, m = round(0.25 us / T_D): it fails once m = 1, i.e. for
    # sample periods above 0.25 us / 1.5 = 167 ns (with m = 2 it holds, since T_D > 44 ns there)
    ax.axvspan(250 / 1.5, 2000, color=COLORS["highlight"], alpha=0.24, lw=0, zorder=0)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(5, 500)
    ax.set_xlabel("Sample period after the front (ns)")
    ax.set_ylabel("Spread of the height (rms, relative)")
    _notes(ax, notes_ax, [
        r"Rise 2 $\mu$s, flat top 0.25 $\mu$s;",
        "pulse rise 44 ns (10-90 %)",
        "Trigger: the sample holding",
        "the pulse's start",
        "Shaded: the flat top, in whole",
        "samples, is shorter than the",
        "rise plus one sample (Eq. 17)",
    ])
    _save(fig, "mca_granularity")


def main():
    rng = np.random.default_rng(20261127)
    part_a()
    part_b()
    c = part_c(rng)
    spreads = part_d(rng)
    part_e()
    figure_compare()
    figure_flicker(c)
    figure_pattern()
    figure_granularity(spreads)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
