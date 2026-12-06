"""Model behind Generator_predistortion_plan.md: what the 14 bits limit when the generator's harmonics are cancelled by
predistorting the DDS waveform, and how a self-calibration loop converges with three ways of measuring the
harmonics. Draws the plan's Figures 5 and 11.

Parts:
  1. The stock sine table, trunc(32767 sinf(2 pi i / 8192)) (OOS docs/protocols/afg.md, section 3): its harmonics at
     16 bits and after dropping the two low bits (the mapping onto the DAC's 14 bits is assumed).
  2. Rounding a full-scale sine to 14 bits when the DAC sequence repeats every p samples: the largest harmonic
     k = 2..10, against the per-bin average of Eq. (10).
  3. A predistorted full-period table (8192 x s16, then 14 bits): how closely the set corrections come out; and the
     spurs of the stock DDS's 13-bit table address (52-bit accumulator, top 13 bits assumed, afg.md section 2.3).
  4. A code-domain lookup table (design C): the floor left by its integer outputs, and the limit that the traced
     reconstruction filter and the DAC's hold set for any memoryless correction (Eq. 8).
  5. The calibration loop of design A: a 14-bit DAC with an INL shaped like the AD9744's typical curve (Rev. C,
     Figure 15), played from a predistorted 8192-entry table at f = 53 f_clk / 8192; the traced reconstruction
     filter and output pi filter (afg_board_analysis.py); a weak polynomial in the AD8009 stage; a scope with a weak
     polynomial before and after its range gain and -50 dBFS of noise per sample. The harmonics are measured
     directly (M1), at two ranges (M2) or behind a diplexer, modelled as a notch of 50 dB, with the phase taken
     from a second channel (M3), and
     corrected by a Newton step whose gain is found by one probe step. The distortion levels are a test case, not
     measured values: the real split between generator and scope is not known (plan Section 1).
  6. Numbers quoted in the plan (depth against error, LSB sizes, dither cost, measurement noise, harmonics in band).

Checks print value, reference, error and tolerance. Run time is a few seconds; no array exceeds 2^18 samples.
Usage: python gen_predistortion.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator

from afg_board_analysis import OUT_PI, R6, R_TERM, RECON, ladder_response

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

F_CLK = 156.25e6       # DDS and DAC clock of the stock image
N_TAB = 8192           # stock carrier table, one period
FS14 = 8191.0          # largest positive 14-bit code; full-scale sine amplitude used here
SQNR14 = 10 * np.log10(FS14 ** 2 / 2 / (1 / 12))   # Eq. (10): full-scale sine against rounding error, dB

OUT = Path(__file__).resolve().parent.parent / "figures"
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"CHECK {name}: value {value:.4g}, reference {reference:.4g}, error {err:+.3g}, tolerance {tol:.3g} -> "
          f"{'pass' if ok else 'FAIL'}")


def check_limit(name, value, limit, below=True):
    """A bound rather than a reference: prints value, limit and the margin by which the value meets it."""
    margin = (limit - value) if below else (value - limit)
    ok = margin >= 0
    RESULTS.append(ok)
    print(f"CHECK {name}: value {value:.4g}, limit {'below' if below else 'above'} {limit:.4g}, margin {margin:+.3g} "
          f"-> {'pass' if ok else 'FAIL'}")


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-30))


def harmonics_of_period(x, kmax):
    """Harmonic amplitudes relative to the fundamental for a sequence that holds exactly one period."""
    X = np.fft.rfft(x) * 2 / len(x)
    return X[2:kmax + 1] / np.abs(X[1]), X


# ------------------------------------------------------------------------------------------------ part 1
def stock_table():
    """trunc(32767 * sinf(2 pi i / 8192)): float angle and sine, double product (afg.md section 3)."""
    i = np.arange(N_TAB, dtype=np.float32)
    ang = (np.float32(2.0 * np.pi) * i / np.float32(N_TAB)).astype(np.float32)
    s = np.sin(ang).astype(np.float32)
    t16 = np.trunc(32767.0 * s.astype(np.float64)).astype(np.int64)
    t14 = t16 >> 2  # assumed: the two low bits are dropped (floor)
    return t16, t14


def part1():
    print("\n== Part 1: the stock sine table")
    t16, t14 = stock_table()
    out = {}
    for name, t in (("16 bit", t16), ("14 bit", t14)):
        h, X = harmonics_of_period(t.astype(float), 10)
        allh = np.abs(X[2:N_TAB // 2]) / np.abs(X[1])
        k3 = db(h[1])
        print(f"  {name}: H2..H10 = " + ", ".join(f"{v:.1f}" for v in db(h)) +
              f" dBc; largest of all 4094 harmonics {db(allh.max()):.1f} dBc at k = {np.argmax(allh) + 2}")
        out[name] = (db(h), k3)
    # trunc toward zero is a square-wave error of 0.5 LSB16 in phase with the sine: H3 = 4/(3 pi) * 0.5 / 32767
    ref = db(4 / (3 * np.pi) * 0.5 / 32767)
    check("stock table H3 (16 bit) against the square-wave estimate of trunc, dBc", out["16 bit"][1], ref, 2.0)
    return out


# ------------------------------------------------------------------------------------------------ part 2
def part2(rng):
    print("\n== Part 2: rounding to 14 bits with p samples per repeat")
    p_values = np.unique(np.round(np.logspace(np.log10(5), np.log10(20000), 150)).astype(int))
    med_max, mean_bin = [], []
    for p in p_values:
        n = np.arange(p)
        kmax = min(10, (p - 1) // 2)
        maxes, pw = [], []
        for ph in rng.uniform(0, 2 * np.pi, 48):
            x = FS14 * np.cos(2 * np.pi * n / p + ph)
            e = np.round(x) - x
            E = np.fft.rfft(e) * 2 / p
            lv = np.abs(E[2:kmax + 1]) / FS14
            maxes.append(lv.max())
            pw.extend(lv ** 2)
        med_max.append(db(np.median(maxes)))
        mean_bin.append(10 * np.log10(np.mean(pw)))
    med_max, mean_bin = np.array(med_max), np.array(mean_bin)
    formula = -SQNR14 - 10 * np.log10(p_values / 2)
    print(f"  SQNR of a full-scale 14-bit sine: {SQNR14:.2f} dB")
    for p in (8, 16, 156, 625, 8192):
        i = np.argmin(np.abs(p_values - p))
        print(f"  Eq. (10) per-bin average at p = {p}: {-SQNR14 - 10 * np.log10(p / 2):.1f} dBc; largest of H2..H10 "
              f"(median over phases) at p = {p_values[i]}: {med_max[i]:.1f} dBc")
    sel = (p_values >= 200) & (p_values <= 4000)
    dev = mean_bin[sel] - formula[sel]
    check("rounding power per harmonic bin against Eq. (10), mean deviation over 200 <= p <= 4000, dB",
          float(np.mean(dev)), 0.0, 0.5)
    print(f"  single repeat lengths scatter by {dev.min():+.1f} to {dev.max():+.1f} dB (48 phases each; for even p the "
          f"half-wave symmetry leaves only odd harmonics)")
    big = p_values > 4000
    d2 = mean_bin[big] - formula[big]
    print(f"  for p > 4000 the low harmonics scatter by {d2.min():+.1f} to {d2.max():+.1f} dB around Eq. (10): the "
          f"errors near the sine's peaks are correlated")
    return p_values, med_max, mean_bin, formula


# ------------------------------------------------------------------------------------------------ part 3
def predistorted_table(c, rnd=np.round):
    """Full-period table cos(theta) + sum Re(c_k e^{i k theta}), scaled to +-32767 like OOS's arb path, then 14 bit."""
    th = 2 * np.pi * np.arange(N_TAB) / N_TAB
    w = np.cos(th)
    for k, ck in c.items():
        w = w + np.real(ck * np.exp(1j * k * th))
    t16 = rnd(32767.0 * w / np.abs(w).max()).astype(np.int64)
    return t16, t16 >> 2


def phase_truncation_spur(inc, t14, n=2 ** 18):
    """Largest spur of the stock DDS (52-bit accumulator, top 13 bits address the table) away from the harmonics."""
    k = np.arange(n, dtype=np.uint64)
    acc = (k * np.uint64(inc)) & np.uint64((1 << 52) - 1)   # uint64 products wrap modulo 2^64, a multiple of 2^52
    idx = (acc >> np.uint64(39)).astype(np.int64)
    y = t14[idx].astype(float)
    a = [0.35875, 0.48829, 0.14128, 0.01168]                    # 4-term Blackman-Harris
    m = np.arange(n)
    win = a[0] - a[1] * np.cos(2 * np.pi * m / n) + a[2] * np.cos(4 * np.pi * m / n) - a[3] * np.cos(6 * np.pi * m / n)
    Y = np.abs(np.fft.rfft((y - y.mean()) * win))
    f = np.arange(len(Y)) * F_CLK / n
    f0 = inc * F_CLK / 2 ** 52
    i0 = int(np.round(f0 / F_CLK * n))
    carrier = Y[max(i0 - 3, 0):i0 + 4].max()
    mask = np.ones(len(Y), bool)
    mask[:6] = False
    for kk in range(1, 80):  # exclude the harmonics and their aliases
        fk = (kk * f0) % F_CLK
        fk = min(fk, F_CLK - fk)
        j = int(np.round(fk / F_CLK * n))
        mask[max(j - 6, 0):j + 7] = False
    j = np.argmax(np.where(mask, Y, 0))
    return db(Y[j] / carrier), f[j], f0


def part3():
    print("\n== Part 3: a predistorted full-period table, and the stock DDS's phase truncation")
    rng = np.random.default_rng(3)
    c = {k: 10 ** (lv / 20) * np.exp(1j * rng.uniform(0, 2 * np.pi)) for k, lv in ((2, -60), (3, -66), (4, -75),
                                                                                       (5, -80))}
    _, t14 = predistorted_table(c)
    X = np.fft.rfft(t14.astype(float)) * 2 / N_TAB
    errs = []
    for k, ck in c.items():
        r = X[k] / X[1]  # the table's fundamental has phase 0
        errs.append(db(r - ck))
        print(f"  k = {k}: set {db(ck):.1f} dBc, table gives {db(r):.2f} dBc, error {db(r - ck):.1f} dBc")
    check_limit("largest error of the realised corrections in the 14-bit table, dBc", max(errs), -110.0)
    _, t14s = stock_table()
    res = {}
    cases = {
        "1 MHz (generic)": int(1e6 / F_CLK * 2 ** 52),
        "10 MHz (generic)": int(10e6 / F_CLK * 2 ** 52),
        "53 steps + 1/2 address step": 53 * 2 ** 39 + 2 ** 38,
        "53 steps + 1/3 address step": 53 * 2 ** 39 + (2 ** 39) // 3,
        "53 steps + 1/4 address step": 53 * 2 ** 39 + 2 ** 37,
        "53 steps exactly (no truncation)": 53 * 2 ** 39,
    }
    for name, inc in cases.items():
        lv, fs, f0 = phase_truncation_spur(inc, t14s)
        res[name] = lv
        print(f"  stock DDS at {f0 / 1e6:.6f} MHz ({name}): largest non-harmonic spur {lv:.1f} dBc at {fs / 1e6:.3f} MHz")
    # A sawtooth phase error of period 3 has the largest fundamental: 0.385 of the address step R = 2 pi / 8192,
    # shared by two sidebands: 0.192 R relative to the carrier.
    ref = db(0.1925 * 2 * np.pi / N_TAB)
    check("phase-truncation spur for a period-3 error pattern, dBc", res["53 steps + 1/3 address step"], ref, 1.5)
    # Eq. (13): at the half-step increment both tones at f_clk/2 +- f land on f_clk/2 - f: pi / 2^(P+1), P = 13.
    check("phase-truncation spur at the half-step increment against Eq. (13), -6.02 P + 20 log10(pi/2), dBc",
          res["53 steps + 1/2 address step"], db(np.pi / 2 ** 14), 0.5)
    return res


# ------------------------------------------------------------------------------------------------ part 4
def rec_response(f):
    """DAC hold and one leg of the traced reconstruction filter, normalised to 1 at DC."""
    f = np.maximum(np.atleast_1d(np.asarray(f, float)), 1.0)  # the tanks divide by zero at exactly 0 Hz
    h0 = R_TERM / (R6 + R_TERM)
    return np.sinc(f / F_CLK) * np.exp(-1j * np.pi * f / F_CLK) * ladder_response(f, RECON, R6, R_TERM) / h0


def out_response(f):
    f = np.maximum(np.atleast_1d(np.asarray(f, float)), 1.0)
    return ladder_response(f, OUT_PI, 50.0, 50.0) / 0.5


def lut_depth_limit(f, k):
    """Eq. (8): residual of a memoryless correction placed before the filter, for a nonlinearity behind it."""
    delta = 1 - rec_response(k * f) / rec_response(f) ** k
    return -db(delta)[0]


def poly(v, a2, a3):
    return v + a2 * v ** 2 + a3 * v ** 3


def part4():
    print("\n== Part 4: a code-domain lookup table (design C)")
    a2, a3 = 2 * 10 ** (-60 / 20), 4 * 10 ** (-66 / 20)  # HD2 -60 dBc, HD3 -66 dBc at full scale
    codes = np.arange(-8192, 8192)
    v = codes / FS14
    u = v.copy()
    for _ in range(40):
        u -= (poly(u, a2, a3) - v) / (1 + 2 * a2 * u + 3 * a3 * u ** 2)
    lut_int = np.clip(np.round(u * FS14), -8192, 8191)
    lut_frac = u * FS14
    nph = 2 ** 16
    th = 2 * np.pi * (np.arange(nph) + 0.37) / nph
    cin = np.round(8000 * np.cos(th)).astype(np.int64)  # -0.2 dBFS, so that the corrected codes stay in range
    out = {}
    for name, y in (("no correction", poly(cin / FS14, a2, a3)),
                    ("integer lookup", poly(lut_int[cin + 8192] / FS14, a2, a3)),
                    ("ideal lookup", poly(lut_frac[cin + 8192] / FS14, a2, a3))):
        h, _ = harmonics_of_period(y, 10)
        out[name] = db(h)
        print(f"  {name}: H2..H10 = " + ", ".join(f"{x:.1f}" for x in db(h)) + " dBc")
    check_limit("ideal (fractional) lookup: largest of H2..H10, dBc", float(out["ideal lookup"].max()), -110.0)
    print("  Eq. (8), depth of a memoryless correction before the traced filter, dB:")
    tab = {}
    for f in (0.5e6, 1e6, 2e6, 5e6, 10e6, 15e6, 20e6, 25e6):
        row = [lut_depth_limit(f, k) for k in (2, 3)]
        tab[f] = row
        print(f"    f = {f / 1e6:5.1f} MHz: k = 2 {row[0]:5.1f} dB, k = 3 {row[1]:5.1f} dB")
    check_limit("depth limit at 0.1 MHz, k = 2, dB", lut_depth_limit(0.1e6, 2), 60.0, below=False)
    return out, tab


# ------------------------------------------------------------------------------------------------ part 5
M_ODD = 53                       # f = 53 f_clk / 8192: every table entry is used, no phase truncation
F0 = M_ODD * F_CLK / N_TAB
OVS = 8                          # scope samples per DAC sample: 1.25 GSa/s
NS = N_TAB * OVS                 # one exact repeat: 65,536 scope samples, 53 periods
F_LONG = np.arange(NS // 2 + 1) * F_CLK / N_TAB
H_DAC = rec_response(F_LONG[:N_TAB // 2 + 1])
H_DAC[-1] = 0.0                  # the DAC's Nyquist bin is ambiguous; it carries only rounding noise
H_OUT = out_response(F_LONG)

# Test case (not measured): generator HD2 -60, HD3 -66 dBc; scope stage before the range gain HD2 -72, HD3 -78 dBc at
# the generator's level; stage after the range gain HD2 -66, HD3 -74 dBc at -2.7 dBFS.
G2, G3 = 2 * 10 ** (-60 / 20), 4 * 10 ** (-66 / 20)
P2, P3 = 2 * 10 ** (-72 / 20), 4 * 10 ** (-78 / 20)
A_R1 = 10 ** (-2.7 / 20)         # CH1 level at 0.25 V/div in OOS's error budget (main note Eq. 49)
Q2, Q3 = 2 * 10 ** (-66 / 20) / A_R1, 4 * 10 ** (-74 / 20) / A_R1 ** 2
NOISE_DBFS = -50.0               # per sample, main note Section 5.13
SIGMA_N = np.sqrt(0.5 * 10 ** (NOISE_DBFS / 10))
M_REC = 2000                     # records of 65,536 samples averaged per measurement (0.10 s of data)
KS = (2, 3, 4, 5)


def inl(u):
    """INL in LSB against the offset-binary code u, shaped like AD9744 Rev. C Figure 15 (typical, not this unit)."""
    sig = lambda x: 1 / (1 + np.exp(-x))  # noqa: E731
    saw = 2 * ((u / 512.0) % 1.0) - 1
    return -0.40 + 0.40 * sig((u - 4600) / 120) + 0.35 * sig((u - 12300) / 120) + 0.30 * saw


def generator(c, g2=G2, g3=G3):
    """Waveform at the socket, one repeat at 1.25 GSa/s, in units of the full-scale amplitude."""
    _, t14 = predistorted_table(c)
    idx = (np.arange(N_TAB) * M_ODD) % N_TAB
    code = t14[idx]
    dac = code + inl(code + 8192)
    D = np.fft.rfft(dac) * H_DAC
    Y = np.zeros(NS // 2 + 1, complex)
    Y[:N_TAB // 2 + 1] = D * (NS / N_TAB)
    v = np.fft.irfft(Y, n=NS) / FS14
    y = poly(v, g2, g3)
    return np.fft.irfft(np.fft.rfft(y) * H_OUT, n=NS)


def rel(X, k, ref=None):
    """Harmonic k relative to the fundamental of ref (default X), with its phase referred to k times the
    fundamental's phase."""
    R = X if ref is None else ref
    a1 = R[M_ODD]
    return X[k * M_ODD] * np.conj(a1) ** k / np.abs(a1) ** (k + 1)


def true_harmonics(s):
    X = np.fft.rfft(s) * 2 / NS
    return {k: rel(X, k) for k in KS}


def scope(x, gain, rng):
    """One channel: stage before the range gain, range gain, stage after it, averaged noise. Input-referred spectrum."""
    w = gain * poly(x, P2, P3)
    z = poly(w, Q2, Q3)
    Z = np.fft.rfft(z) * 2 / NS
    sig = 2 * SIGMA_N / np.sqrt(NS * M_REC)
    Z = Z + sig / np.sqrt(2) * (rng.standard_normal(len(Z)) + 1j * rng.standard_normal(len(Z)))
    return Z / gain


def notch_response(f, f0=F0, depth_detune=1.0016, q=1.0):
    """Second-order notch, slightly detuned so that the fundamental is about 50 dB down."""
    w = f / (f0 * depth_detune)
    return (1 - w ** 2) / (1 - w ** 2 + 1j * w / q)


H_NOTCH = notch_response(F_LONG)


def measure(method, s, rng):
    X1 = np.fft.rfft(s) * 2 / NS
    g1 = A_R1 / np.abs(X1[M_ODD])
    if method == "M1":
        Z = scope(s, g1, rng)
        return {k: rel(Z, k) for k in KS}
    if method == "M2":
        Za, Zb = scope(s, g1, rng), scope(s, g1 / 2, rng)
        out = {}
        for k in KS:
            r = 0.5 ** (k - 1)
            out[k] = (rel(Zb, k) - r * rel(Za, k)) / (1 - r)
        return out
    if method == "M3":
        x = np.fft.irfft(np.fft.rfft(s) * H_NOTCH, n=NS)
        g3 = 0.5 / np.abs(x).max()
        Z = scope(x, g3, rng)
        Zr = scope(s, g1, rng)   # second channel, the phase reference
        return {k: rel(Z, k, ref=Zr) for k in KS}
    raise ValueError(method)


def run_loop(method, rng, n_newton=6):
    c = {k: 0j for k in KS}
    hist = []
    s = generator(c)
    hist.append(true_harmonics(s))
    m0 = measure(method, s, rng)
    c1 = {k: -0.5 * m0[k] for k in KS}              # probe step, with a gain guess of 1
    s = generator(c1)
    hist.append(true_harmonics(s))
    m1 = measure(method, s, rng)
    gain = {k: (m1[k] - m0[k]) / (c1[k] - 0j) for k in KS}
    c, m = c1, m1
    for _ in range(n_newton):
        c = {k: c[k] - m[k] / gain[k] for k in KS}
        s = generator(c)
        hist.append(true_harmonics(s))
        m = measure(method, s, rng)
    drift = true_harmonics(generator(c, 1.05 * G2, 1.05 * G3))
    m = measure(method, generator(c, 1.05 * G2, 1.05 * G3), rng)
    c2 = {k: c[k] - m[k] / gain[k] for k in KS}
    again = true_harmonics(generator(c2, 1.05 * G2, 1.05 * G3))
    return hist, drift, again, gain


def scope_own(level_gain):
    """Input-referred harmonics of the scope alone, for a clean sine at the generator's level."""
    th = 2 * np.pi * np.arange(NS) * M_ODD / NS
    x = np.cos(th)
    z = poly(level_gain * poly(x, P2, P3), Q2, Q3) / level_gain
    X = np.fft.rfft(z) * 2 / NS
    return {k: rel(X, k) for k in KS}


def part5(rng):
    print("\n== Part 5: the calibration loop (design A, f = 53 f_clk / 8192 = %.4f MHz)" % (F0 / 1e6))
    print(f"  measurement noise per harmonic at -2.7 dBFS: "
          f"{db(2 * SIGMA_N / np.sqrt(NS * M_REC) / A_R1):.1f} dBc ({M_REC} records of {NS} samples)")
    base = true_harmonics(generator({k: 0j for k in KS}))
    print("  generator alone, true: " + ", ".join(f"H{k} {db(v):.1f}" for k, v in base.items()) + " dBc")
    own = scope_own(A_R1)
    print("  scope alone at -2.7 dBFS: " + ", ".join(f"H{k} {db(v):.1f}" for k, v in own.items()) + " dBc")
    pre = scope_own(1e-6)  # with a tiny range gain only the stage before it counts
    print("  scope stage before the range gain: " + ", ".join(f"H{k} {db(v):.1f}" for k, v in pre.items()) + " dBc")
    runs = {}
    for method in ("M1", "M2", "M3"):
        hist, drift, again, gain = run_loop(method, rng)
        runs[method] = (hist, drift, again)
        h2 = [db(h[2]) for h in hist]
        h3 = [db(h[3]) for h in hist]
        print(f"  {method}: H2 " + ", ".join(f"{x:.1f}" for x in h2) + " dBc")
        print(f"  {method}: H3 " + ", ".join(f"{x:.1f}" for x in h3) + " dBc")
        print(f"  {method}: after a 5 % drift H2 {db(drift[2]):.1f}, H3 {db(drift[3]):.1f} dBc; one more step "
              f"H2 {db(again[2]):.1f}, H3 {db(again[3]):.1f} dBc; probed gain |G2| {np.abs(gain[2]):.3f}, "
              f"arg {np.degrees(np.angle(gain[2])):.1f} deg")
    check("M1 final H2 against the scope's own H2 at -2.7 dBFS, dB", db(runs["M1"][0][-1][2]), db(own[2]), 1.0)
    check("M2 final H2 against the scope's stage before the range gain, dB", db(runs["M2"][0][-1][2]), db(pre[2]), 1.0)
    check_limit("M3 final H2, dBc", db(runs["M3"][0][-1][2]), -100.0)
    check("M3 after a 5 % drift, H2 against 0.05 x the generator's own H2, dB", db(runs["M3"][1][2]),
          db(0.05 * base[2]), 1.5)
    return runs, base, own, pre


# ------------------------------------------------------------------------------------------------ part 6
def part6():
    print("\n== Part 6: numbers quoted in the plan")
    for ea, ep in ((0.01, 0.0), (0.01, np.radians(0.57)), (0.02, np.radians(1.4)), (0.05, 0.0), (0.10, 0.0)):
        d = -db(np.abs((1 + ea) * np.exp(1j * ep) - 1))
        print(f"  Eq. (6): amplitude error {ea * 100:.0f} %, phase error {np.degrees(ep):.2f} deg -> depth {d:.1f} dB")
    check("Eq. (6) with 1 % and 0.57 deg, against -20 log10 sqrt(eps_a^2 + eps_phi^2), dB",
          -db(np.abs(1.01 * np.exp(1j * np.radians(0.57)) - 1)), -db(np.hypot(0.01, np.radians(0.57))), 0.2)
    lsb = db(1 / 8191.5)
    print(f"  Eq. (9): one LSB is {lsb:.2f} dB below a full-scale amplitude; corrections of -60, -80, -100 dBc are "
          + ", ".join(f"{8191.5 * 10 ** (x / 20):.3g}" for x in (-60, -80, -100)) + " LSB")
    sqnr_d = SQNR14 - 10 * np.log10(3)
    floor_d = -sqnr_d - 10 * np.log10(F_CLK / 2)
    print(f"  Eq. (11): with TPDF dither the rounding error is {sqnr_d:.2f} dB below the carrier, "
          f"{floor_d:.1f} dBc/Hz at 156.25 MSa/s")
    # The data sheet's SNR integrates to half the clock at which it was specified (main note Section 5.11).
    for snr, f_spec in ((77.0, 125e6), (70.0, 165e6)):
        dac = -snr - 10 * np.log10(f_spec / 2)
        tot = 10 * np.log10(10 ** (dac / 10) + 10 ** (floor_d / 10))
        print(f"  Eq. (12): DAC floor {dac:.1f} dBc/Hz (SNR {snr:.0f} dB at {f_spec / 1e6:.0f} MSa/s), with dither "
              f"{tot:.1f} dBc/Hz (+{tot - dac:.2f} dB)")
    dens = NOISE_DBFS - 10 * np.log10(1.25e9 / 2) - (-2.7)
    print(f"  Eq. (16): noise in the harmonic estimate {dens:.1f} dBc in 1 Hz at -2.7 dBFS, 1.25 GSa/s")

    def chain(fx):
        return (np.abs(ladder_response(np.atleast_1d(fx), RECON, R6, R_TERM))
                * np.abs(ladder_response(np.atleast_1d(fx), OUT_PI, 50.0, 50.0)) * np.abs(np.sinc(fx / F_CLK)))[0]

    for fc in (40e6, 50e6, 55e6, 60e6, 65e6, 70e6):
        print(f"  Eq. (7): a correction tone at {fc / 1e6:.0f} MHz has its image at {(F_CLK - fc) / 1e6:.2f} MHz, "
              f"{db(chain(F_CLK - fc) / chain(fc)):.0f} dB below it")
    for f in (1e6, 5e6, 10e6, 15e6, 20e6, 25e6, 30e6, 35e6):
        kmax = int(60e6 // f)
        print(f"  Eq. (7): f = {f / 1e6:4.0f} MHz -> harmonics 2..{kmax} up to 60 MHz" if kmax >= 2 else
              f"  Eq. (7): f = {f / 1e6:4.0f} MHz -> no harmonic up to 60 MHz")
    for n, lv in ((4, -50), (10, -60), (4, -60)):
        s = n * 10 ** (lv / 20)
        print(f"  Eq. (2), N_c: {n} corrections at {lv} dBc take {db(1 / (1 + s)):.2f} dB of headroom at most")
    for name, r in (("k = 2, rho = 1/2", 0.5), ("k = 3, rho = 1/2", 0.25)):
        print(f"  Eq. (18) noise factor, {name}: {np.sqrt(1 + r ** 2) / (1 - r):.2f}")
    print(f"  Eq. (19): the scope's stage after its range gain at -66 dBc, behind 50 dB of rejection: "
          f"{-66 - 50:.0f} dBc (before the diplexer's gain at kf)")
    from scipy.signal import ellip, ellipord, freqs
    for gstop in (50, 60, 70):
        n, wn = ellipord(1.8, 1.0, 0.1, gstop, analog=True)
        b, a = ellip(n, 0.1, gstop, wn, btype="highpass", analog=True)
        _, h = freqs(b, a, worN=[1.0, 2.0])
        print(f"  diplexer's harmonic arm: elliptic high-pass passing 1.8 f and up with 0.1 dB ripple, at least "
              f"{gstop} dB at f: order {n} ({db(h[0]):.1f} dB at f, {db(h[1]):.2f} dB at 2f)")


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


def figure_floor(p_values, med_max, formula, lut_floor):
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 + 2.3, 3.24), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[4.2, 2.3])
    notes_ax.axis("off")
    dither_1hz = -(SQNR14 - 10 * np.log10(3)) - 10 * np.log10(F_CLK / 2)
    ax.plot(p_values, formula, color=COLORS["neutral"], lw=LW, ls=(0, (5, 2)),
            label="Average per harmonic")
    keep = med_max > -200  # p = 6: the only harmonic in band is H2, exactly zero by half-wave symmetry
    ax.plot(p_values[keep], med_max[keep], color=COLORS["primary"], lw=LW,
            label="Largest of $H_2$ to $H_{10}$ (median)")
    ax.axhline(dither_1hz, color=COLORS["cool_accent"], lw=LW, ls=(0, (5, 2)), label="TPDF dither, in 1 Hz")
    ax.axhline(lut_floor, color=COLORS["warm_accent"], lw=LW, ls=(0, (1.5, 1.5)),
               label="Integer code lookup (design C)")
    tab = -SQNR14 - 10 * np.log10(N_TAB / 2)
    ax.plot([N_TAB], [tab], "o", ms=4, color=COLORS["purple_accent"], label="Full-period table, all 8192 entries")
    ax.set_xscale("log")
    ax.set_xlim(4, 3e4)
    ax.set_ylim(-170, -60)
    ax.set_xlabel("Samples before the DAC sequence repeats, $p$")
    ax.set_ylabel("Level relative to a full-scale sine (dBc)")
    top = ax.secondary_xaxis("top", functions=(lambda p: F_CLK / 1e6 / np.maximum(p, 1e-9),
                                               lambda f: F_CLK / 1e6 / np.maximum(f, 1e-9)))
    top.set_xlabel(r"Tone frequency for one period per repeat, $f_\mathrm{clk}/p$ (MHz)")
    top.xaxis.set_major_locator(FixedLocator([0.01, 0.1, 1, 10]))
    top.xaxis.set_minor_locator(NullLocator())
    top.set_xticklabels(["0.01", "0.1", "1", "10"])
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [
        "14-bit DAC, full-scale sine,",
        "rounding only (no DAC errors)",
        "For comparison, AD9744 SFDR:",
        "85 dBc at 1 MHz and 65 MSa/s,",
        "73 dBc at 21 MHz and 165 MSa/s",
        "OOS loopback (generator and",
        "scope together): about $-49$ dBc",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = OUT / "genpd_quantisation_floor"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


def figure_loop(runs):
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 + 2.3, 3.24), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[4.2, 2.3])
    notes_ax.axis("off")
    col = {"M1": COLORS["primary"], "M2": COLORS["cool_accent"], "M3": COLORS["warm_accent"]}
    name = {"M1": "M1, direct", "M2": "M2, two ranges", "M3": "M3, behind a diplexer"}
    for method, (hist, drift, again) in runs.items():
        it = np.arange(len(hist))
        ax.plot(it, [db(h[2]) for h in hist], color=col[method], lw=LW, marker="o", ms=3,
                label=f"{name[method]}, $H_2$")
        ax.plot(it, [db(h[3]) for h in hist], color=col[method], lw=LW, ls=(0, (5, 2)), marker="s", ms=3,
                label=f"{name[method]}, $H_3$")
    hist, drift, again = runs["M3"]
    xd = len(hist)
    ax.plot([xd], [db(drift[2])], marker="o", ms=4, mfc="white", color=COLORS["warm_accent"], ls="none",
            label="M3, $H_2$ after a 5 % drift")
    ax.plot([xd + 1], [db(again[2])], marker="o", ms=4, color=COLORS["warm_accent"], ls="none",
            label="M3, $H_2$ one step later")
    ax.axvspan(xd - 0.5, xd + 1.5, color=COLORS["highlight"], alpha=HIGHLIGHT_ALPHA, lw=0, label="_nolegend_", zorder=0)
    ax.set_xticks(list(range(xd + 2)))
    ax.set_xticklabels(["0", "P"] + [str(i) for i in range(1, xd - 1)] + ["D", "D+1"])
    ax.set_xlim(-0.5, xd + 1.5)
    ax.set_ylim(-145, -50)
    ax.set_xlabel("Step (0: none, P: probe, 1 to 6: Newton, D: drift)")
    ax.set_ylabel("Generator harmonic at the socket (dBc)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [
        "Test case, not measured:",
        "generator $-60$ / $-66$ dBc,",
        "scope before its range gain",
        "$-72$ / $-78$ dBc, after it",
        "$-66$ / $-74$ dBc at $-2.7$ dBFS",
        "Rejection at $f$: 50 dB",
        "2000 records per step",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = OUT / "genpd_calibration_loop"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


def main():
    rng = np.random.default_rng(20261127)
    part1()
    p_values, med_max, mean_bin, formula = part2(rng)
    part3()
    lut, _ = part4()
    runs, base, own, pre = part5(rng)
    part6()
    figure_floor(p_values, med_max, formula, float(lut["integer lookup"].max()))
    figure_loop(runs)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
