"""Numerical check of the external-reference lock-in of Lockin_extref_implementation_plan.md (its Section 2), and its
Figure 7.

The model follows the plan's signal path in floating point, with the two-channel mode's numbers: each channel at
625 MSa/s (four samples per 156.25 MHz clock), the reference channel sampled 0.8 ns after the signal channel (OOS
reads the calibration mapping as even ADC cores on the lower channel and odd cores on the higher one), one shared NCO
for both mixers, and identical decimation chains for signal and reference: the four-sample boxcar of the DSP cascade,
a five-stage CIC with rate change R_CIC at 156.25 MSa/s, and a 47-tap half-band filter with a final decimation by 2
(DDC_and_hires_implementation_plan.md, Sections 2 and 6.3). The reference's phase is taken from the reference
chain's output R, corrected for the sampling stagger, multiplied by the harmonic number n and removed from the signal
chain's output S; a cascade of first-order IIR stages is the time-constant filter. The NCO is exact (no table), and
nothing is quantised: the model checks the method and the noise formula, not the word widths.

Checks, run one at a time, each printing value, reference, error and tolerance:
  1. noise-free, 5 MHz square reference 1.2345 kHz away from the NCO: phase and amplitude of the result;
  2. harmonic n = 2: signal at twice the reference frequency;
  3. white noise of -49.2 dBFS per sample on both channels: phase noise after a fourth-order filter against
     Eq. (16) of the plan;
  4. a 100 kHz reference through the chain built for 4.88 MSa/s (too wide by Eq. 7) and through the chain for
     305 kSa/s: the quadrature output is lost in the first and kept in the second.

Run time is a few seconds; arrays are at most 2^21 samples. Usage: python lockin_extref_model.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import firwin

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

F_CH = 625e6            # samples per second per channel, two-channel mode
P = 4                   # samples per clock per channel
F_CLK = 156.25e6
STAGGER = 0.8e-9        # reference sampled one ADC core slot after the signal
N_FS_DB = -49.2         # noise per sample relative to a full-scale sine (main note Eq. 33)
HB = firwin(47, 0.5, window=("kaiser", 6.09))   # half-band, about 64 dB (DDC plan Section 6.3)


def moving_sum(x, m):
    c = np.concatenate(([0.0], np.cumsum(x)))
    return c[m:] - c[:-m]


def chain(x, r_cic):
    """Boxcar of 4 and decimation by 4, five-stage CIC by r_cic, half-band and decimation by 2."""
    y = moving_sum(x, P)[::P]
    for _ in range(5):
        y = moving_sum(y, r_cic)
    y = y[::r_cic]
    y = np.convolve(y, HB, mode="valid")[::2]
    return y / (P * r_cic ** 5)


def tc_filter(z, f_out, tau, order):
    a = 1.0 - np.exp(-1.0 / (f_out * tau))
    for _ in range(order):
        out = np.empty_like(z)
        acc = z[0]
        for k in range(len(z)):       # short arrays only (a few thousand samples)
            acc = acc + a * (z[k] - acc)
            out[k] = acc
        z = out
    return z


def enbw_one_sided(f_out, tau, order, n=20000):
    """One-sided noise bandwidth of the discrete filter, (f_out/2) * sum(h^2) / sum(h)^2."""
    h = np.zeros(n)
    h[0] = 1.0
    a = 1.0 - np.exp(-1.0 / (f_out * tau))
    for _ in range(order):
        h = np.array(_iir(h, a))
    return f_out / 2 * np.sum(h ** 2) / np.sum(h) ** 2


def _iir(x, a):
    y = np.empty_like(x)
    acc = 0.0
    for k in range(len(x)):
        acc += a * (x[k] - acc)
        y[k] = acc
    return y


def square(phase, n_harm=15):
    """Band-limited square wave of unit peak whose fundamental has the phase `phase`."""
    out = np.zeros_like(phase)
    for k in range(1, n_harm + 1, 2):
        out += (-1) ** ((k - 1) // 2) * np.cos(k * phase) / k
    return out * 4 / np.pi


def run(f0, fr, phi_s, phi_r, r_cic, n_samples, ref="square", a_s=1.0, a_r=0.9, n_harm=1, noise=False, seed=1,
        tau=None, order=4):
    k = np.arange(n_samples)
    t = k / F_CH
    rng = np.random.default_rng(seed)
    s = a_s * np.cos(2 * np.pi * n_harm * fr * t + phi_s)
    ph_r = 2 * np.pi * fr * (t + STAGGER) + phi_r
    r = a_r * (square(ph_r) if ref == "square" else np.cos(ph_r))
    if noise:
        sigma = np.sqrt(0.5) * 10 ** (N_FS_DB / 20)
        s = s + sigma * rng.standard_normal(n_samples)
        r = r + sigma * rng.standard_normal(n_samples)
    nco = np.exp(-1j * 2 * np.pi * f0 * t)
    s_out = chain(s * nco ** n_harm, r_cic)
    r_out = chain(r * nco, r_cic)
    f_out = F_CLK / (2 * r_cic)
    theta_r = np.unwrap(np.angle(r_out)) - 2 * np.pi * f0 * STAGGER   # stagger corrected with the NCO frequency
    z = s_out * np.exp(-1j * n_harm * theta_r)
    if tau is not None:
        z = tc_filter(z, f_out, tau, order)
    return z, f_out, r_out


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    print(f"{name}: value {value:.6g}, reference {reference:.6g}, error {err:.3g}, tolerance {tol:.3g} -> "
          f"{'pass' if ok else 'FAIL'}")
    return ok


def wrap(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def main():
    f0, df = 5e6, 1234.5
    fr = f0 + df
    phi_s, phi_r = 0.9, 0.3

    # 1. noise-free, square reference
    z, f_out, _ = run(f0, fr, phi_s, phi_r, 16, 2 ** 20, tau=10e-6)
    tail = z[len(z) // 2:]
    ph = np.angle(np.mean(tail))
    resid_stagger = -2 * np.pi * df * STAGGER          # from correcting the stagger with f0 instead of fr
    print(f"f_out = {f_out / 1e6:.4f} MSa/s, {len(z)} output samples")
    check("1a phase, rad", wrap(ph - (phi_s - phi_r)), resid_stagger, 2e-6)
    check("1b amplitude 2|Z| / A_s", 2 * np.abs(np.mean(tail)), 1.0, 1e-3)

    # 2. harmonic n = 2
    z2, _, _ = run(f0, fr, 1.7, phi_r, 16, 2 ** 20, n_harm=2, tau=10e-6)
    ph2 = np.angle(np.mean(z2[len(z2) // 2:]))
    check("2  phase at n = 2, rad", wrap(ph2 - (1.7 - 2 * phi_r)), 2 * resid_stagger, 4e-6)

    # 3. phase noise against Eq. (16): both channels' white noise, signal and reference fundamental at their levels
    tau, order = 1e-6, 4
    a_s, a_r = 1.0, 0.9
    n0 = 10 ** (N_FS_DB / 10) * 0.5 / (F_CH / 2)        # one-sided noise density, full-scale sine power 0.5
    c_s, c_r = a_s ** 2 / 2, (4 * a_r / np.pi) ** 2 / 2  # carrier powers: the square's fundamental is 4/pi x peak
    s_phi = n0 / c_s + n0 / c_r
    b = enbw_one_sided(F_CLK / 32, tau, order)
    print(f"   discrete fourth-order filter: ENBW {b / 1e3:.2f} kHz (continuous 5/(64 tau) = "
          f"{5 / (64 * tau) / 1e3:.2f} kHz); sqrt(S_phi) = {np.sqrt(s_phi) * 1e6:.3f} urad/rtHz")
    devs, t_total = [], 0.0
    for seed in (7, 8, 9, 10):
        zn, f_out, _ = run(f0, fr, phi_s, phi_r, 16, 2 ** 21, a_s=a_s, a_r=a_r, noise=True, tau=tau, order=order,
                           seed=seed)
        steady = zn[200:]
        devs.append(np.angle(steady * np.exp(-1j * np.angle(np.mean(steady)))))
        t_total += len(steady) / f_out
    sig_meas = np.std(np.concatenate(devs))
    n_ind = t_total * 2 * b
    check("3  phase noise, urad rms", sig_meas * 1e6, np.sqrt(s_phi * b) * 1e6,
          np.sqrt(s_phi * b) * 1e6 * 3 / np.sqrt(2 * n_ind))

    # 4. the low-frequency trap: a 100 kHz sine reference through a chain that is too wide, and one that is not
    fr4 = 100e3
    sweep = np.linspace(-np.pi, np.pi, 13)[:-1] + 0.05
    zc = {16: [], 256: []}
    for d in sweep:
        for rc, n_s in ((16, 2 ** 19), (256, 2 ** 20)):
            z4, f4, _ = run(fr4, fr4, d, 0.0, rc, n_s, ref="sine", tau=20e-6, order=4)
            zc[rc].append(np.mean(z4[len(z4) // 2:]))
    zc = {k: np.array(v) for k, v in zc.items()}
    meas = {k: np.angle(v) for k, v in zc.items()}
    # too wide: R = A cos(wt + phi_r) e^{-iwt} and S = A_s cos(wt + phi_s) e^{-iwt}, so S R*/|R| =
    # A_s cos(wt + phi_s) sign(cos(wt + phi_r)), whose mean is the real number (2/pi) A_s cos(phi_s - phi_r)
    rectified = 2 / np.pi * np.cos(sweep)
    check("4a too-wide chain: largest |Z - (2/pi) A_s cos(dphi)| / A_s", np.max(np.abs(zc[16] - rectified)), 0.0,
          0.02)
    print(f"   too-wide chain: largest |Im Z| / A_s {np.max(np.abs(zc[16].imag)):.4f}; largest phase error "
          f"{np.max(np.abs(wrap(meas[16] - sweep))):.3f} rad (the quadrature component is lost)")
    check("4b chain for 305 kSa/s, largest phase error, rad", np.max(np.abs(wrap(meas[256] - sweep))), 0.0, 1e-4)
    check("4c chain for 305 kSa/s, largest |2|Z| - A_s| / A_s", np.max(np.abs(2 * np.abs(zc[256]) - 1.0)), 0.0, 1e-3)

    # Figure 7, from the first noisy run
    zn, f_out, _ = run(f0, fr, phi_s, phi_r, 16, 2 ** 21, a_s=a_s, a_r=a_r, noise=True, tau=tau, order=order, seed=7)
    t_ms = np.arange(len(zn)) / f_out * 1e3
    err_urad = wrap(np.angle(zn) - (phi_s - phi_r) - resid_stagger) * 1e6
    draw(t_ms, err_urad, np.sqrt(s_phi * b) * 1e6, sweep, meas, tau, b)


def configure_plot_style():
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"], "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"], "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE, "xtick.labelsize": FONT_SIZE, "ytick.labelsize": FONT_SIZE,
        "legend.fontsize": FONT_SIZE, "axes.linewidth": 0.8, "xtick.top": True, "ytick.right": True,
        "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False, "axes.grid": False,
        "text.usetex": False, "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "savefig.bbox": "tight"})


def draw(t_ms, err_urad, sigma, sweep, meas, tau, b):
    configure_plot_style()
    fig = plt.figure(figsize=(4.2 * 2 + 2.3, 3.24), constrained_layout=True)
    ax1, ax2, notes = fig.subplots(1, 3, width_ratios=[4.2, 4.2, 2.3])
    notes.axis("off")
    ax1.plot(t_ms, err_urad, color=COLORS["primary"], linewidth=1.0, label="Model output, phase error")
    for sgn in (1, -1):
        ax1.axhline(sgn * sigma, color=COLORS["warm_accent"], linewidth=1.5, linestyle=(0, (5, 2)),
                    label=r"$\pm\sigma$ predicted by Eq. (16)" if sgn > 0 else "_nolegend_")
    ax1.set_xlim(0, t_ms[-1])
    ax1.set_xlabel("Time (ms)")
    ax1.set_ylabel(r"Phase error ($\mu$rad)")
    ax1.text(0.03, 0.95, "(a)", transform=ax1.transAxes, va="top")
    x = np.degrees(sweep)
    ax2.plot(x, np.degrees(sweep), color=COLORS["neutral"], linewidth=1.5, linestyle=(0, (5, 2)),
             label="True phase difference")
    ax2.plot(x, np.degrees(meas[256]), "o", markersize=3.5, color=COLORS["cool_accent"],
             label="Chain at 305 kSa/s (Eq. 7 met)")
    ax2.plot(x, np.degrees(meas[16]), "s", markersize=3.5, color=COLORS["warm_accent"],
             label="Chain at 4.88 MSa/s (too wide)")
    ax2.set_xlabel(r"True phase difference, $\varphi_s - \varphi_r$ (deg)")
    ax2.set_ylabel("Measured phase (deg)")
    ax2.set_xticks([-180, -90, 0, 90, 180])
    ax2.set_yticks([-180, -90, 0, 90, 180])
    ax2.text(0.03, 0.95, "(b)", transform=ax2.transAxes, va="top")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    leg = notes.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                       borderpad=0.0)
    lines = ["(a) 5 MHz square reference, signal at",
             "full scale, white noise of $-49.2$ dBFS",
             "per sample on both channels; chain at",
             "4.88 MSa/s, fourth-order filter,",
             rf"$\tau$ = {tau * 1e6:.0f} $\mu$s, ENBW {b / 1e3:.1f} kHz",
             "(b) 100 kHz sine reference, no noise;",
             "the reference's image at $-2f_r$ lies",
             "in the band of the wide chain"]
    notes.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                   ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "lockin_model_check"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
