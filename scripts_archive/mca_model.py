"""Model behind MCA_implementation_plan.md: what the DHO's own noise costs a pulse-height analysis, how Demin's MCPHA
pulse-height analyzer and a pole-zero corrected trapezoid behave on preamplifier pulses as the rate rises, and what a
software MCA on the stock FPGA's segmented frames records. Draws the plan's data figures.

Parts:
  1. The noise per sample (-50 dBFS at 1.25 GSa/s, main note Section 5.13) in volts, the trapezoid's noise (Eq. 2)
     and the line width it leaves (Eqs. 3-4), for the one-, two- and four-channel modes; a Monte Carlo check of Eq. (2).
  2. Preamplifier pulses (exponential tail of 50 us) on a Poisson train with the DHO's noise, analysed two ways, with the tail estimate of Eq. (11):
     (a) MCPHA's chain, i.e. smoothing with its 33-tap Blackman-Harris FIR and its pulse-height analyzer (baseline =
     the last local minimum before the rise, height = the next local maximum minus it, with its minimum threshold;
     red-pitaya-notes 71c3402a, cores/axis_pulse_height_analyzer.v); (b) a pole-zero corrected trapezoid sampled on
     its flat top. Pulses with a neighbour inside the shaper's span are rejected in both, so the comparison isolates
     what earlier pulses' tails do. The simulation runs at 15.625 MSa/s, the mean of 80 raw samples, which keeps the
     white noise density of the 1.25 GSa/s stream.
  3. Pile-up: the share of pulses with no neighbour within the shaper's span, and the largest accepted rate (Eq. 14).
  4. Step 0: frames per acquisition, the cycle of recording and reading, and the recorded rate and live share against
     the source rate (Eq. 22), for frames of 16,000 and 4,000 samples.
  5. Histogram memory and list-mode data rates (Eqs. 21 and 20).

Checks print value, reference, error and tolerance (or value, limit and margin). Run time is about a minute at most;
no array exceeds 8 million samples. Usage: python mca_model.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from dhr_budget import bram

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "teal_accent": "#3F7F82",
    "brown_accent": "#7D5C46",
    "grey_accent": "#6F6F6F",
    "highlight": "#EED671",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
HIGHLIGHT_ALPHA = 0.24
LW = 1.5
OUT = Path(__file__).resolve().parent.parent / "figures"

L_FS = -50.0                        # dBFS per sample, open input, one-channel mode (main note Section 5.13)
F_S = {"one channel, 1.25 GSa/s": 1.25e9, "two channels, 625 MSa/s": 625e6, "four channels, 312.5 MSa/s": 312.5e6}
RESULTS = []

# MCPHA's FIR (projects/mcpha/block_design.tcl, fir_compiler COEFFICIENTVECTOR; a 33-point Blackman-Harris window
# normalised to unit sum, projects/mcpha/filters/fir_0.r)
_x = np.arange(33) / 32.0
MCPHA_FIR = 0.35875 - 0.48829 * np.cos(2 * np.pi * _x) + 0.14128 * np.cos(4 * np.pi * _x) \
    - 0.01168 * np.cos(6 * np.pi * _x)
MCPHA_FIR = MCPHA_FIR / MCPHA_FIR.sum()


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


# ------------------------------------------------------------------------------------------------ part 1
def sigma_v(v_fs=1.0, l_fs=L_FS):
    """Eq. (1): rms noise per sample for a full-scale range v_fs (peak to peak); -50 dBFS refers to a full-scale
    sine, whose rms is v_fs / (2 sqrt 2)."""
    return v_fs / (2 * np.sqrt(2)) * 10 ** (l_fs / 20)


def fwhm_rel(tau_r, f_s, l_fs=L_FS):
    """Eq. (3): the line width (FWHM) of a trapezoid with rise time tau_r, relative to the full-scale range."""
    return 2.355 * sigma_v(1.0, l_fs) * np.sqrt(2.0 / (tau_r * f_s))


def trapezoid(x, k, m, b=None):
    """Trapezoid with rise k and flat top m samples. With b, the input is first pole-zero corrected for an
    exponential tail exp(-n/tau): u[n] = x[n] - b x[n-1], summed, so each pulse becomes a step. Output units: the
    height of a step (or of a corrected pulse)."""
    if b is not None:
        u = np.empty_like(x)
        u[0] = x[0]
        u[1:] = x[1:] - b * x[:-1]
        x = np.cumsum(u)
    c = np.concatenate(([0.0], np.cumsum(x)))
    n = np.arange(len(x))
    i1 = n + 1
    i0 = np.maximum(n + 1 - k, 0)
    j1 = np.maximum(n + 1 - k - m, 0)
    j0 = np.maximum(n + 1 - 2 * k - m, 0)
    return ((c[i1] - c[i0]) - (c[j1] - c[j0])) / k


def part1(rng):
    print("== Part 1: the noise floor of a pulse-height analysis")
    for v_div in (0.1,):
        v_fs = 8.74 * v_div
        print(f"  Eq. (1): at {v_div * 1e3:.0f} mV/div the range is {v_fs:.3f} V and the noise "
              f"{sigma_v(v_fs) * 1e3:.3f} mV rms per sample")
    check("Eq. (1) at 100 mV/div against the 1.0 mV rms measured with the input open (main note 5.13), mV",
          sigma_v(0.874) * 1e3, 1.0, 0.1)
    print("  Eq. (3), FWHM relative to the full-scale range (and for 3 MeV over 90 % of it, keV):")
    for name, f_s in F_S.items():
        row = ", ".join(f"{t * 1e6:g} us {fwhm_rel(t, f_s) * 1e4:.2f}e-4 ({fwhm_rel(t, f_s) * 3000 / 0.9:.2f} keV)"
                        for t in (0.1e-6, 1e-6, 4e-6))
        print(f"    {name}: {row}")
    # Monte Carlo of Eq. (2): white noise at 1.25 GSa/s, mean of 8 (156.25 MSa/s), trapezoid k = 156, m = 39
    sig = sigma_v(1.0)
    x = rng.standard_normal(8 * 400_000) * sig
    y = x.reshape(-1, 8).mean(axis=1)
    k, m = 156, 39
    t = trapezoid(y, k, m)[2 * k + m:]
    ref = sig * np.sqrt(2.0 / (8 * k))
    check("Eq. (2) by Monte Carlo, trapezoid k = 156 at 156.25 MSa/s, sigma / reference", t.std() / ref, 1.0, 0.03)
    tpz = trapezoid(y, k, m, b=np.exp(-1.0 / (50e-6 * 156.25e6)))[2 * k + m:]
    print(f"  with the pole-zero correction for a 50 us tail the noise is {tpz.std() / ref:.3f} times Eq. (2)")


# ------------------------------------------------------------------------------------------------ part 2
F_SIM = 15.625e6                    # mean of 80 raw samples
TAU_D = 50e-6                       # preamplifier tail
TAU_RISE = 30e-9
H = 0.3                             # line height, full-scale units
K_TRAP, M_TRAP = 16, 8              # 1.02 us rise, 0.51 us flat top at 15.625 MSa/s
T_SAMPLE = K_TRAP + M_TRAP - 2      # sample point after the pulse start: late in the flat top, past the 30 ns rise


def _pulse(frac, length):
    """One preamplifier pulse starting frac samples after sample 0: exp(-t/tau_d) - exp(-t/tau_rise)."""
    t0 = np.arange(length) / F_SIM - frac / F_SIM
    tp = np.maximum(t0, 0.0)
    return np.where(t0 >= 0, np.exp(-tp / TAU_D) - np.exp(-tp / TAU_RISE), 0.0)


def pulse_train(rate, n_pulses, rng, height=H):
    """Poisson train of preamplifier pulses with white noise of the DHO's density; returns samples and pulse
    positions (in samples). Exact sub-sample start times keep the line free of a sampling-phase spread."""
    dur = n_pulses / rate
    n = int(dur * F_SIM)
    times = np.sort(rng.uniform(0.0, dur, n_pulses))
    idx = (times * F_SIM).astype(int)
    tpl_len = int(8 * TAU_D * F_SIM)
    x = np.zeros(n + tpl_len)
    for i, t in zip(idx, times):
        x[i:i + tpl_len] += height * _pulse(t * F_SIM - i, tpl_len)
    x = x[:n] + rng.standard_normal(n) * sigma_v(1.0) / np.sqrt(80)
    return x, idx


def isolated_windows(n_pulses, rng, height=H, pre=625, post=1250):
    """Pulses with no earlier tails: each in its own window of noise (40 us before, 80 us after)."""
    length = pre + post
    x = np.zeros(n_pulses * length)
    idx = np.arange(n_pulses) * length + pre
    for j, i in enumerate(idx):
        x[i:(j + 1) * length] += height * _pulse(rng.uniform(0, 1), (j + 1) * length - i)
    x = x + rng.standard_normal(len(x)) * sigma_v(1.0) / np.sqrt(80)
    return x, idx


def mcpha_heights(x, idx, isolated, thr=0.05, pre=40, post=60):
    """MCPHA's pulse-height analyzer on a window around each pulse: smoothing by its FIR, then the last local minimum
    before the rise and the next local maximum whose height exceeds the threshold."""
    y = np.convolve(x, MCPHA_FIR, mode="same")
    out, dts = [], []
    for i in idx[isolated]:
        w = y[max(i - pre, 1):i + post]
        rising = w[1:] > w[:-1]
        mn, jmn, hgt = None, None, None
        for j in range(1, len(rising)):
            if not rising[j - 1] and rising[j]:
                mn, jmn = w[j], j
            if mn is not None and rising[j - 1] and not rising[j] and (w[j] - mn) > thr:
                hgt = w[j] - mn
                dts.append((j - jmn) / F_SIM)
                break
        out.append(np.nan if hgt is None else hgt)
    mcpha_heights.last_dt = float(np.mean(dts)) if dts else float("nan")
    return np.array(out)


def trap_heights(x, idx, isolated):
    b = np.exp(-1.0 / (TAU_D * F_SIM))
    t = trapezoid(x, K_TRAP, M_TRAP, b=b)
    # late in the flat top: the newer window starts 7 samples (0.45 us) after the pulse, where its 30 ns rise has
    # settled to 3e-6, and the older window ends 2 samples before it
    return t[idx[isolated] + T_SAMPLE]


def part2(rng):
    print("\n== Part 2: MCPHA's analyzer and a pole-zero corrected trapezoid on preamplifier pulses")
    span = 2 * K_TRAP + M_TRAP + 60   # the trapezoid's span plus MCPHA's window, in samples
    res = {}
    cases = [("isolated", None, 1000), (1e3, 1e3, 600), (3e3, 3e3, 900), (1e4, 1e4, 1200), (3e4, 3e4, 1200)]
    for key, rate, n_p in cases:
        if rate is None:
            x, idx = isolated_windows(n_p, rng)
            isolated = np.ones(len(idx), bool)
        else:
            x, idx = pulse_train(rate, n_p, rng)
            d = np.diff(idx)
            isolated = np.ones(len(idx), bool)
            isolated[1:] &= d > span
            isolated[:-1] &= d > span
            isolated[:5] = False
            isolated[-5:] = False
        hm = mcpha_heights(x, idx, isolated)
        ht = trap_heights(x, idx, isolated)
        miss = int(np.sum(~np.isfinite(hm)))
        hm = hm[np.isfinite(hm)]
        res[key] = {}
        for name, h in (("MCPHA", hm), ("trapezoid", ht)):
            res[key][name] = (np.mean(h), np.std(h), len(h))
        label = "isolated" if rate is None else f"{rate:7.0f} /s"
        print(f"  {label}: {isolated.sum()} pulses analysed ({miss} without an MCPHA height); MCPHA mean "
              f"{res[key]['MCPHA'][0]:.4f}, FWHM {2.355 * res[key]['MCPHA'][1] / res[key]['MCPHA'][0] * 100:.4f} %; "
              f"trapezoid mean {res[key]['trapezoid'][0]:.4f}, FWHM "
              f"{2.355 * res[key]['trapezoid'][1] / res[key]['trapezoid'][0] * 100:.4f} %")
    floor = 2.355 * sigma_v(1.0) / np.sqrt(80) * np.sqrt(2.0 / K_TRAP) / H
    print(f"  Eq. (3) for this trapezoid at this height: FWHM {floor * 100:.4f} % of the height")
    # Eq. (11): earlier tails sum to a level with spread H sqrt(n tau_d / 2) (Campbell's theorem); a baseline taken
    # before the rise misses its decay over the time dt from that minimum to the maximum.
    dt = mcpha_heights.last_dt
    print(f"  MCPHA's minimum-to-maximum time on the last train: {dt * 1e6:.2f} us")
    for rate in (1e3, 3e3, 1e4, 3e4):
        tail = 2.355 * np.sqrt(rate * TAU_D / 2) * dt / TAU_D
        sim = 2.355 * res[rate]["MCPHA"][1] / res[rate]["MCPHA"][0]
        print(f"  Eq. (11) at {rate:.0e} /s: {tail * 100:.2f} %, simulated {sim * 100:.2f} %")
    check("Eq. (11) at 1e4 /s against the simulated MCPHA line (ratio)",
          2.355 * np.sqrt(1e4 * TAU_D / 2) * dt / TAU_D / (2.355 * res[1e4]["MCPHA"][1] / res[1e4]["MCPHA"][0]),
          1.0, 0.25)
    t_iso = res["isolated"]["trapezoid"]
    check("trapezoid on isolated pulses, FWHM against Eq. (3) for its k and the line height (ratio)",
          2.355 * t_iso[1] / t_iso[0] / floor, 1.0, 0.25)
    # The rest of that ratio is a noiseless spread from where the pulse starts between the model's 64 ns samples; at
    # the design's 156.25 MSa/s (k = 160, m = 80, the same times) it all but vanishes.
    for f_s, k, m in ((F_SIM, K_TRAP, M_TRAP), (156.25e6, 160, 80)):
        pre, post = int(40e-6 * f_s), int(80e-6 * f_s)
        length = pre + post
        n_p = 200
        x = np.zeros(n_p * length)
        idx = np.arange(n_p) * length + pre
        for j, i in enumerate(idx):
            t0 = np.arange((j + 1) * length - i) / f_s - rng.uniform(0, 1) / f_s
            tp = np.maximum(t0, 0.0)
            x[i:(j + 1) * length] += H * np.where(t0 >= 0, np.exp(-tp / TAU_D) - np.exp(-tp / TAU_RISE), 0.0)
        hts = trapezoid(x, k, m, b=np.exp(-1.0 / (TAU_D * f_s)))[idx + k + m - 2]
        print(f"  noiseless spread of the trapezoid's height at {f_s / 1e6:.3f} MSa/s: {hts.std():.2e} (full scale)")
    check_limit("noiseless spread at 156.25 MSa/s, full-scale units", float(hts.std()), 1e-6)
    return res, floor


# ------------------------------------------------------------------------------------------------ part 3
def part3():
    """Pile-up for a flat-top sample timed from the trigger: a step at t1 changes the trapezoid at the sampling
    instant t0 + tau_r + tau_f only if t1 lies in (t0 - tau_r, t0 + tau_r + tau_f), a window of the span
    T_s = 2 tau_r + tau_f in all, so a pulse is clean with the probability exp(-n T_s). An analyzer that needs the
    whole output pulse clean, as MCPHA's search for the last minimum and the next maximum does, needs T_s on each
    side, exp(-2 n T_s)."""
    print("\n== Part 3: pile-up")
    for tau_r, tau_f in ((0.1e-6, 0.05e-6), (1e-6, 0.25e-6), (4e-6, 1e-6)):
        span = 2 * tau_r + tau_f
        n_best = 1 / span
        print(f"  Eq. (14): tau_r {tau_r * 1e6:g} us, flat top {tau_f * 1e6:g} us: span {span * 1e6:.2f} us; at 10 k/s "
              f"{np.exp(-1e4 * span) * 100:.1f} % pass; the most accepted counts, "
              f"{n_best * np.exp(-1) / 1e3:.1f} k/s, at an input rate of {n_best / 1e3:.0f} k/s; with the window on "
              f"both sides {np.exp(-2e4 * span) * 100:.1f} % and {np.exp(-1) / (2 * span) / 1e3:.1f} k/s")
    span = 2 * 1e-6 + 0.25e-6
    n = np.linspace(1, 2e6, 400000)
    acc = n * np.exp(-n * span)
    check("Eq. (14): the largest accepted rate for a 2.25 us span by search against 1/(e T), k/s",
          acc.max() / 1e3, 1 / (np.e * span) / 1e3, 0.05)
    # the window itself: the trapezoid's response to a step is zero outside (0, T_s) after the step
    k, m = 16, 4
    resp = trapezoid(np.concatenate([np.zeros(200), np.ones(400)]), k, m)
    support = np.flatnonzero(np.abs(resp) > 1e-12)
    check("support of the trapezoid's response to a step, in samples, against the span 2k + m",
          float(support[-1] - support[0] + 1), float(2 * k + m - 1), 0.0)


# ------------------------------------------------------------------------------------------------ part 4
M_SEG = 7680 * 16000          # samples per acquisition of hardware frames (yottabyte spec 03, Section 1.5)
GAMMA = 300e6                 # B/s, middle of the measured 280-340 MB/s
T0 = 6e-3                     # s, fixed cost of a read (main note Section 3.6)


def step0(rate, s, f_s=1.25e9, t_rearm=1e-6, gamma=GAMMA):
    frames = min(M_SEG // s, 500_000)
    t_acq = frames * (s / f_s + t_rearm + 1.0 / rate)
    t_read = 2 * s * frames / gamma + T0
    rec = frames / (t_acq + t_read)
    return rec, rec / rate, frames, t_acq, t_read


def part4():
    print("\n== Part 4: Step 0, a software MCA on hardware frames")
    for s in (16000, 4000):
        for rate in (1e3, 1e4, 1e5):
            rec, live, frames, t_acq, t_read = step0(rate, s)
            print(f"  Eq. (22): frames of {s} samples ({s / 1.25e3:.1f} us), {frames} per acquisition, source "
                  f"{rate:.0e} /s: recording {t_acq:.3f} s, reading {t_read:.3f} s, {rec:,.0f} pulses/s recorded "
                  f"({live * 100:.1f} % of the source); 1e6 counts in {1e6 / rec / 60:.1f} min")
        print(f"    read limit for {s} samples: {GAMMA / (2 * s):,.0f} frames/s at 300 MB/s")
    rec, live, *_ = step0(1e3, 16000)
    ref = 7680 / (7680 * (12.8e-6 + 1e-6 + 1e-3) + 2 * 16000 * 7680 / GAMMA + T0)
    check("Eq. (22) at 1 k/s, 16,000-sample frames, recorded rate against a hand substitution, /s", rec, ref, 1.0)


# ------------------------------------------------------------------------------------------------ part 5
def part5():
    print("\n== Part 5: histogram memory and list mode")
    for bins in (1024, 4096, 8192, 16384):
        print(f"  Eq. (21): {bins} x 32 bit: {bins * 32 / 36864:.1f} BRAM36 of bits, {bram(bins, 32)[3]:.0f} BRAM36 as "
              f"primitives")
    for rate in (1e4, 1e5, 1e6):
        print(f"  Eq. (20): {rate:.0e} events/s x 8 B = {8 * rate / 1e6:.2f} MB/s")
    check("Eq. (21): a 4096 x 32-bit histogram in BRAM36 primitives (MCPHA's size)", bram(4096, 32)[3], 4.0, 0.0)


# ------------------------------------------------------------------------------------------------ figures
def configure_plot_style():
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"], "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"], "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE, "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE, "axes.linewidth": 0.8,
        "axes.spines.top": True, "axes.spines.right": True, "xtick.top": True, "ytick.right": True,
        "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False, "axes.grid": False,
        "text.usetex": False, "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "savefig.bbox": "tight",
    })


def _fig_with_panel():
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 + 2.3, 3.24), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[4.2, 2.3])
    notes_ax.axis("off")
    return fig, ax, notes_ax


def _notes(ax, notes_ax, lines):
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes_ax.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)


def _save(fig, name):
    out = OUT / name
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


MEASURED = Path(__file__).resolve().parent.parent / "runs" / "noise_density_digitized" / "trapezoid_measured.csv"


def measured_trapezoid(pz=False):
    """The trapezoid's noise (V rms, flat top a quarter of the rise) against the rise, through the noise density measured
    on the user's unit at 1 V/div and 1 mV/div (noise_density_estimates.py, main note Section 5.13); None if absent.
    With pz, the same behind the pole-zero correction for the 50 us tails of Section 4 (the table's last two columns),
    which multiplies the scope's noise by 1 + 1/(2 pi f tau_d)^2."""
    if not MEASURED.exists():
        print("  no measured trapezoid table at", MEASURED.name, "- the measured curves are left out")
        return None
    rows = np.loadtxt(MEASURED, delimiter=",", skiprows=1)
    if pz:
        if rows.shape[1] < 5:
            print("  the measured trapezoid table has no pole-zero columns - rerun noise_density_estimates.py")
            return None
        return rows[:, 0], rows[:, 3], rows[:, 4]
    return rows[:, 0], rows[:, 1], rows[:, 2]


def figure_floor():
    fig, ax, notes_ax = _fig_with_panel()
    tau = np.logspace(np.log10(0.05e-6), np.log10(20e-6), 200)
    styles = [("-", COLORS["primary"]), ((0, (5, 2)), COLORS["cool_accent"]), ((0, (1.5, 1.5)), COLORS["warm_accent"])]
    for (name, f_s), (ls, c) in zip(F_S.items(), styles):
        ax.plot(tau * 1e6, fwhm_rel(tau, f_s) * 3000 / 0.9, ls=ls, color=c, lw=LW, label=f"DHO, {name}")
    # design B: the measured density behind the pole-zero correction for the 50 us tails of Section 4
    meas = measured_trapezoid(pz=True)
    if meas is not None:
        t_m, s_1v, _ = meas
        sel = (t_m >= 0.05e-6) & (t_m <= 20e-6)
        ax.plot(t_m[sel] * 1e6, 2.355 * s_1v[sel] / (0.9 * 8.74) * 3000, color=COLORS["purple_accent"], lw=LW,
                label="DHO, one channel, density\nmeasured on 1 V/div")
    for e, fw, mk in ((238, 2.35, "o"), (1460, 3.13, "s")):
        ax.axhline(fw, color=COLORS["neutral"], lw=1.0, ls=(0, (5, 2)), zorder=0)
    ax.plot([], [], color=COLORS["neutral"], lw=1.0, ls=(0, (5, 2)), label="Red Pitaya with HPGe, measured total")
    # labels kept left of the measured curve's rise toward long rise times
    ax.text(0.2, 3.13 * 1.08, "line at 1460 keV: 3.13 keV", fontsize=FONT_SIZE, color=COLORS["text"], va="bottom")
    ax.text(0.2, 2.35 / 1.08, "line at 238 keV: 2.35 keV", fontsize=FONT_SIZE, color=COLORS["text"], va="top")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.05, 20)
    ax.set_ylim(0.03, 10)
    ax.set_xlabel(r"Trapezoid rise time, $\tau_r$ ($\mu$s)")
    ax.set_ylabel("Line width (FWHM) from the scope's noise (keV)")
    _notes(ax, notes_ax, [
        "3 MeV over 90 % of the range;",
        "scales with the full-scale energy",
        r"Noise $-50$ dBFS per sample,",
        "white (main note Section 5.13);",
        "measured density: main note",
        "Section 5.13, flat top 0.25,",
        "behind the pole-zero correction",
        r"for 50 $\mu$s tails (Section 4)",
        "Red Pitaya 125-14 with HPGe,",
        "software shaping (ICHEP 2022",
        "poster, Carsi et al.)",
    ])
    _save(fig, "mca_noise_floor")


def figure_rate(res, floor):
    fig, ax, notes_ax = _fig_with_panel()
    rates = sorted(r for r in res if r != "isolated")
    for name, c, mk in (("MCPHA", COLORS["warm_accent"], "o"), ("trapezoid", COLORS["primary"], "s")):
        y = [2.355 * res[r][name][1] / res[r][name][0] * 100 for r in rates]
        lbl = "MCPHA's analyzer" if name == "MCPHA" else "Pole-zero corrected trapezoid"
        ax.plot(rates, y, color=c, lw=LW, marker=mk, ms=4, label=lbl)
        iso = 2.355 * res["isolated"][name][1] / res["isolated"][name][0] * 100
        ax.axhline(iso, color=c, lw=1.0, ls=(0, (1.5, 1.5)), label=f"{lbl}, isolated pulses")
    ax.axhline(floor * 100, color=COLORS["neutral"], lw=1.0, ls=(0, (5, 2)), label="Eq. (3) for the trapezoid")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Input rate (pulses/s)")
    ax.set_ylabel("Line width (FWHM, % of the height)")
    _notes(ax, notes_ax, [
        r"Preamplifier pulses, 50 $\mu$s tail,",
        "height 30 % of the range",
        r"Both shapers peak after about 1 $\mu$s",
        "Pulses with a neighbour inside",
        "the span rejected in both",
        r"Noise $-50$ dBFS per sample",
    ])
    _save(fig, "mca_rate_test")


def figure_step0():
    fig, ax, notes_ax = _fig_with_panel()
    rates = np.logspace(1, 6, 200)
    for s, c, ls in ((16000, COLORS["primary"], "-"), (4000, COLORS["cool_accent"], (0, (5, 2)))):
        rec = np.array([step0(r, s)[0] for r in rates])
        ax.plot(rates, rec, color=c, ls=ls, lw=LW, label=f"Frames of {s:,} samples ({s / 1250:.1f} $\\mu$s)")
    ax.plot(rates, rates, color=COLORS["neutral"], lw=1.0, ls=(0, (1.5, 1.5)), label="Every pulse recorded")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(10, 1e6)
    ax.set_ylim(10, 1e6)
    ax.set_xlabel("Source rate (pulses/s)")
    ax.set_ylabel("Pulses recorded (per s)")
    _notes(ax, notes_ax, [
        "One channel, 1.25 GSa/s; hardware",
        "frames, 122.9 M samples per",
        "acquisition, read at 300 MB/s",
        r"plus 6 ms; 1 $\mu$s re-arm assumed",
    ])
    _save(fig, "mca_step0_rate")


def main():
    rng = np.random.default_rng(20261127)
    part1(rng)
    res, floor = part2(rng)
    part3()
    part4()
    part5()
    figure_floor()
    figure_rate(res, floor)
    figure_step0()
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
