"""Numbers of the external-reference lock-in (Lockin_extref_implementation_plan.md, Sections 2-5) and its Figure 14.

Inputs, all from the notes: the two-channel mode samples each channel at 625 MSa/s; the fabric clock is 156.25 MHz;
a chain with rate change R_CIC delivers f_out = 156.25 MHz / (2 R_CIC) with a flat band of 0.8 f_out and at least
63 dB rejection from 0.6 f_out (DDC plan Eqs. 4, 5 and Section 6.3); the noise is -49.2 dBFS per sample relative to a
full-scale sine, assumed the same in the two-channel mode (main note Eq. 33; DDC plan Section 2); full scale is
8.74 divisions (main note Section 5.10); the reference channel samples 0.8 ns after the signal channel (OOS
adc-mode.md, Section 3.2: even cores on the lower channel, odd cores on the higher one); the latency of a chain is
13/f_out + 0.26 us + 14 ns (DDC plan Eq. 15); the paths' rates are the DDC plan's Section 4 table. The front end's
own noise on the sensitive ranges is not measured; the one coarse reading is 0.07 mV rms at 10 mV/div in the
one-channel mode (main note Section 5.10). Commercial figures: Zurich Instruments MFLI user manual, specifications
(sources/zurich/pages/mfli_user_manual_spec.html, Tables 2, 3, 8 and 14); Liquid Instruments lock-in data sheets
(sources/moku/DS_Lock-in_Amplifier.pdf, pp. 1-2).

Usage: python lockin_extref_numbers.py
"""

from math import atan, ceil, degrees, gamma, log10, pi, sqrt
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import LogFormatterMathtext

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "teal_accent": "#3F7F82",
    "brown_accent": "#7D5C46",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

F_CLK = 156.25e6
F_CH = {1: 1.25e9, 2: 625e6, 4: 312.5e6}
N_FS = -49.2
DIVS = 8.74
STAGGER = 0.8e-9


def f_out(r_cic):
    return F_CLK / (2 * r_cic)


def snr_db(b, f_ch):
    return -N_FS + 10 * log10(f_ch / (2 * b))


def e_adc(v_div, f_ch):
    """Input-referred density of the ADC-side noise, V/sqrt(Hz): full-scale sine rms times 10^(N_FS/20), spread over
    the channel's Nyquist band."""
    return DIVS * v_div / (2 * sqrt(2)) * 10 ** (N_FS / 20) / sqrt(f_ch / 2)


def e_quant(v_div, f_ch):
    return DIVS * v_div / 4096 / sqrt(6 * f_ch)


def enbw_tau(m):
    return gamma(m - 0.5) / (4 * sqrt(pi) * gamma(m))


def f3db_tau(m):
    return sqrt(2 ** (1 / m) - 1) / (2 * pi)


def main():
    fch = F_CH[2]
    print("Chain settings, two-channel mode")
    print("| R_CIC | f_out | band 0.8 f_out | lowest f_r, sine or symmetric square (Eq. 7) | lowest f_r with even "
          "harmonics | SNR in the band | tau from 2/f_out to 2^24/f_out | X and Y, 16+16 bit |")
    rows = [(16, 1), (64, 1), (256, 1), (1024, 1), (4096, 1), (4096, 32), (4096, 1024)]
    for r, r2 in rows:
        fo = f_out(r) / r2
        print(f"| {r}{'' if r2 == 1 else f' and {r2}'} | {fo:,.4g} Sa/s | {0.8 * fo:,.4g} Hz | {0.3 * fo:,.4g} Hz | "
              f"{0.6 * fo:,.4g} Hz | {snr_db(0.8 * fo, fch):.1f} dB | {2 / fo:.3g} s to {2 ** 24 / fo:.3g} s | "
              f"{4 * fo / 1e6:.3g} MB/s |")

    print("\nFront A's alias rejection at the band edge, first stage a boxcar of P samples (DDC plan Eq. 3):")
    for p in (4, 2):
        vals = []
        for r in (16, 64, 256):
            d = 0.4 * f_out(r)
            h = pi * d / (F_CLK * p * __import__("math").sin(pi / p))
            vals.append(f"{f_out(r) / 1e6:.3g} MSa/s {-20 * log10(h):.1f} dB")
        print(f"  P = {p}: " + "; ".join(vals) + "; the CIC's 63 dB below that (DDC plan Eq. 5)")

    narrowband_fronts()

    print("\nTime-constant filters: m first-order stages of time constant tau (Eqs. 10 and 11)")
    for m in (1, 2, 3, 4, 8):
        print(f"  m = {m} ({6 * m} dB/oct): f_3dB tau = {f3db_tau(m):.4f}, ENBW tau = {enbw_tau(m):.5f}")

    print("\nNoise, two-channel mode")
    s1 = snr_db(1.0, fch)
    sphi = 10 ** (N_FS / 20) / sqrt(fch / 2)
    print(f"  SNR of a full-scale sine in 1 Hz: {s1:.2f} dB; one-channel mode {snr_db(1.0, F_CH[1]):.2f} dB")
    print(f"  phase noise of one full-scale channel: {sphi * 1e6:.4f} urad/rtHz; signal and reference both at full "
          f"scale: {sqrt(2) * sphi * 1e6:.4f} urad/rtHz")
    print(f"  ADC-side floor referred to the input: {e_adc(1e-3, fch) * 1e9:.4f} nV/rtHz per mV/div "
          f"(one-channel mode {e_adc(1e-3, F_CH[1]) * 1e9:.4f}); quantisation {e_quant(1e-3, fch) * 1e9:.4f} nV/rtHz "
          f"per mV/div")
    for vd in (0.5e-3, 1e-3, 2e-3, 5e-3, 10e-3, 20e-3, 50e-3, 0.1, 0.2, 0.5, 1.0):
        print(f"    {vd * 1e3:g} mV/div: full scale {DIVS * vd * 1e3:.3g} mVpp, ADC-side floor "
              f"{e_adc(vd, fch) * 1e9:.3g} nV/rtHz")
    v1 = 0.07e-3
    print(f"  coarse reading at 10 mV/div, one-channel mode: {v1 * 1e3} mV rms = "
          f"{20 * log10(v1 / (DIVS * 10e-3 / (2 * sqrt(2)))):.1f} dBFS; over 250 MHz {v1 / sqrt(250e6) * 1e9:.2f}, "
          f"over 20 MHz {v1 / sqrt(20e6) * 1e9:.2f} nV/rtHz")
    # example: 1 mV rms at 5 MHz on 1 mV/div, tau = 1 ms, m = 4
    tau, m, vs = 1e-3, 4, 1e-3
    b = enbw_tau(m) / tau
    nv = e_adc(1e-3, fch) * sqrt(b)
    print(f"  example: {vs * 1e3:g} mV rms on 1 mV/div ({20 * log10(vs / (DIVS * 1e-3 / (2 * sqrt(2)))):.1f} dBFS), "
          f"tau = 1 ms, m = 4, ENBW {b:.1f} Hz: noise {nv * 1e9:.2f} nV rms if the ADC side limits, SNR "
          f"{20 * log10(vs / nv):.1f} dB, phase noise {nv / vs * 1e6:.2f} urad rms")

    print("\nPhase budget at 5 MHz")
    f = 5e6
    print(f"  sampling stagger 0.8 ns: {2 * pi * f * STAGGER:.5f} rad = {degrees(2 * pi * f * STAGGER):.3f} deg "
          f"(known; removed by Eq. 3)")
    print(f"  residual of the stagger correction at df = 1.2345 kHz: {2 * pi * 1234.5 * STAGGER * 1e6:.2f} urad")
    print(f"  skew: {degrees(2 * pi * f * 0.1e-9):.3f} deg per 0.1 ns")
    for fc in (100e6, 20e6):
        d = degrees(atan(f / fc) - atan(f / (1.05 * fc)))
        print(f"  first-order front ends at {fc / 1e6:g} MHz and 5 % higher: {degrees(atan(f / fc)):.3f} deg and "
              f"{degrees(atan(f / (1.05 * fc))):.3f} deg, difference {d:.3f} deg")
    print(f"  CORDIC, 28 iterations: residual angle below atan(2^-27) = {atan(2 ** -27) * 1e9:.2f} nrad; 32-bit angle "
          f"step {2 * pi / 2 ** 32 * 1e9:.2f} nrad")
    print(f"  image leaking at -63 dB: phase ripple {10 ** (-63 / 20) * 1e3:.3f} mrad at the alias frequency")
    j = 50e-12
    print(f"  50 ps rms white jitter at 5 MHz: {2 * pi * f * j * 1e3:.3f} mrad per sample, "
          f"{2 * pi * f * j / sqrt(fch / 2) * 1e9:.1f} nrad/rtHz")

    print("\nOutputs")
    for r in (16, 64):
        fo = f_out(r)
        print(f"  f_out {fo / 1e6:.4g} MSa/s: X and Y at 16+16 bit {4 * fo / 1e6:.2f} MB/s, at 32+32 bit "
              f"{8 * fo / 1e6:.2f} MB/s")
    paths = {"Ethernet, 100 Mbit": (11.7, 11.7), "USBTMC, pyvisa's 20 KiB requests": (14.4, 14.4),
             "USBTMC, 1 MiB requests (DDC plan Eq. 12)": (27.0, 38.7),
             "streaming bulk interface (DDC plan Section 4)": (27.0, 40.0),
             "PCIe x2 into the RK3399's RAM": (602.9, 602.9)}
    for k, (lo, hi) in paths.items():
        print(f"  {k}: 16+16 bit up to {lo / 4:.2f}-{hi / 4:.2f} MSa/s, 32+32 bit up to {lo / 8:.2f}-{hi / 8:.2f} "
              f"MSa/s")
    # DDR3 (main note Sections 5.8 and 6.1): a DHO900's processing-system pair, 512 MiB as the stock boot loader
    # sets it up, reached through the AXI HP ports; the acquisition chip of every model, 256 MiB reachable through the
    # stock interface's 14 row bits, 512 MiB only if its A14 is wired
    for label, size in (("DHO900, processing-system pair, 512 MiB", 512 * 2 ** 20),
                        ("acquisition chip, 256 MiB reachable", 256 * 2 ** 20),
                        ("acquisition chip, 512 MiB if A14 is wired", 512 * 2 ** 20)):
        print(f"  DDR3, {label}: {size / (4 * f_out(16)):.1f} s at 4.88 MSa/s with 16+16 bit, "
              f"{size / (8 * f_out(16)):.1f} s with 32+32 bit")
    lat = 13 / f_out(16) + 0.26e-6 + 14e-9
    core = 96 / F_CLK
    print(f"  latency to the DAC at 4.88 MSa/s: chain {lat * 1e6:.2f} us + core 96 clocks {core * 1e6:.3f} us = "
          f"{(lat + core) * 1e6:.2f} us, plus about m tau of the filter")
    tl = 13 / f_out(16) + 0.26e-6 + 32 / F_CLK  # chain and one angle; the output filter is outside the loop
    print(f"  PLL loop delay, the chain without the output filter plus one angle: {tl * 1e6:.2f} us -> "
          f"f_c = 1/(8 tau) = {1 / (8 * tl) / 1e3:.1f} kHz")
    draw()


def boxcar(f, r, f_ch):
    """DDC plan Eq. (24): boxcar of r samples at the rate f_ch, magnitude at the frequency f."""
    from math import sin
    x = pi * f / f_ch
    return 1.0 if abs(sin(x)) < 1e-15 else abs(sin(r * x) / (r * sin(x)))


def narrowband_fronts():
    """What each front lets into a narrow measurement band B_L around the reference.

    Front A mixes first, then sums P samples (a boxcar at f_ch = P f_clk): whatever lands near DC after the decimation
    to f_clk came from f_0 + k f_clk, exactly at the boxcar's nulls, so within B_L it is rejected by DDC plan Eq. (3)
    with delta = B_L, at any reference frequency. Front B decimates the real samples first, a five-stage CIC of P
    (Eq. 24 to the fifth power): the band folds about f_clk/2, so a line at k f_clk - f_r or k f_clk + f_r lands exactly
    on f_r, where no later filter separates it; the rejection is the ratio of the front's responses, whatever B_L.
    """
    from math import sin
    print("\nNarrowband measurement: front A, rejection within B_L of its nulls (DDC plan Eq. 3 with delta = B_L)")
    for p in (4, 2):
        vals = [f"B_L = {b:g} Hz: {-20 * log10(pi * b / (F_CLK * p * sin(pi / p))):.0f} dB"
                for b in (1, 100, 1e3, 1e4, 1e5)]
        print(f"  P = {p}: " + "; ".join(vals))
    print("Front B, the real front at 0 Hz: the worst line folding onto f_r, |H(k f_clk -/+ f_r) / H(f_r)|^5, "
          "k = 1, 2 inside the channel's Nyquist band")
    for p, mode in ((4, "two-channel"), (2, "four-channel"), (8, "one-channel")):
        f_ch = p * F_CLK
        out = []
        for fr in (5e6, 10e6, 20e6, 28e6, 40e6, 50e6, 60e6, 70e6):
            h0 = boxcar(fr, p, f_ch) ** 5
            worst = 0.0
            for k in (1, 2):
                for sgn in (-1, 1):
                    fa = k * F_CLK + sgn * fr
                    if 0 < fa < f_ch / 2:
                        worst = max(worst, boxcar(fa, p, f_ch) ** 5 / h0)
            out.append(f"{fr / 1e6:g} MHz {-20 * log10(worst):.1f} dB")
        print(f"  {mode} mode (P = {p}): " + "; ".join(out))

    print("\nPhase budget at 50 MHz (references above the real front's window)")
    f = 50e6
    print(f"  stagger 0.8 ns: {degrees(2 * pi * f * STAGGER):.2f} deg; skew {degrees(2 * pi * f * 0.1e-9):.2f} deg per "
          f"0.1 ns")
    for fc in (100e6, 250e6):
        d = degrees(atan(f / fc) - atan(f / (1.05 * fc)))
        print(f"  first-order front ends at {fc / 1e6:g} MHz and 5 % higher: {degrees(atan(f / fc)):.2f} deg, "
              f"difference {d:.2f} deg; amplitude {20 * log10(1 / sqrt(1 + (f / fc) ** 2)):.2f} dB")
    j = 50e-12
    fch = F_CH[2]
    print(f"  50 ps rms white jitter: {2 * pi * f * j * 1e3:.2f} mrad per sample, "
          f"{2 * pi * f * j / sqrt(fch / 2) * 1e6:.3f} urad/rtHz against the additive "
          f"{10 ** (N_FS / 20) / sqrt(fch / 2) * 1e6:.3f} urad/rtHz of a full-scale channel")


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


def draw():
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.5
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    vd = np.logspace(np.log10(0.5e-3), np.log10(1.0), 200)
    ax.loglog(vd * 1e3, [e_adc(v, F_CH[2]) * 1e9 for v in vd], color=COLORS["primary"], linewidth=1.5,
              label="ADC side, two-channel mode")
    ax.loglog(vd * 1e3, [e_adc(v, F_CH[1]) * 1e9 for v in vd], color=COLORS["primary"], linewidth=1.5,
              linestyle=(0, (5, 2)), label="ADC side, one-channel mode")
    ax.loglog(vd * 1e3, [e_quant(v, F_CH[2]) * 1e9 for v in vd], color=COLORS["neutral"], linewidth=1.5,
              linestyle=":", label="Quantisation, two-channel mode")
    ax.errorbar([10], [sqrt(15.65 * 4.43)], yerr=[[sqrt(15.65 * 4.43) - 4.43], [15.65 - sqrt(15.65 * 4.43)]],
                fmt="o", markersize=3.5, color=COLORS["warm_accent"], capsize=2.5, linewidth=1.0,
                label="Reading at 10 mV/div, total")
    ax.axhline(2.5, color=COLORS["cool_accent"], linewidth=1.5, linestyle=(0, (5, 2)),
               label="MFLI, 1 and 3 mV ranges, above 1 kHz")
    ax.axhline(10, color=COLORS["teal_accent"], linewidth=1.5, linestyle=(0, (5, 2)), label="Moku:Delta, upper bound")
    ax.axhline(30, color=COLORS["brown_accent"], linewidth=1.5, linestyle=(0, (5, 2)), label="Moku:Pro, at 100 Hz")
    ax.set_xlabel("Vertical scale (mV/div)")
    ax.set_ylabel(r"Input noise density (nV/$\sqrt{\mathrm{Hz}}$)")
    ax.set_xlim(0.5, 1000)
    ax.set_ylim(0.01, 1000)
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.yaxis.set_major_formatter(LogFormatterMathtext())
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    lines = ["ADC side: $-49.2$ dBFS per sample,",
             "full scale 8.74 div, white (Eq. 14)",
             "Front end below 10 mV/div: not measured",
             "Reading: 0.07 mV rms, spread over",
             "20 MHz (top) or 250 MHz (bottom)",
             "Commercial lines: best-range data-sheet",
             "values, not functions of the scale"]
    notes_ax.annotate("\n".join(lines), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "lockin_noise_floor"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
