"""High resolution as an acquisition mode of the scope part: DDC_and_hires_implementation_plan.md, Section 6.5,
Eqs. (23)-(29) and Figure 50, and the same text in OOS_lockin_watch.md, Section 5.14, as Eqs. (53)-(59) and Figure 128.
The printed equation numbers below are the plan's.

1. The boxcar (the minimal high-resolution filter): noise gain (Eq. 23), response (Eq. 24), rejection of the worst
   alias at a band edge (Eq. 25) for one boxcar, three boxcars in cascade, and the plan's chain of Section 3 in the
   form of Section 6.3 (five-stage CIC to twice the output rate, then the 47-tap Kaiser half-band of
   dhr_merge_options.py, droop corrected downstream).
2. Why a one-stage multiplier FIR at the ADC rate is not the minimal filter: its length by harris' rule of thumb
   (Eq. 26) and its DSP slices (Eq. 27), which do not depend on the decimation, plus the samples it must hold.
3. The trigger's place in a high-resolution record (Eq. 28) and the frame rate (Eq. 29).
4. Resources, counted with the rules of Section 6.1 (the helpers of dhr_budget.py): the boxcar mode, the trigger on
   the filtered samples, and rough item lists for the segmented memory and the stock trigger types, for the case that
   the scope part's round 5,000 LUTs for the trigger and read path do not hold them; design points H1-H5.

Inputs: N_FS = -49.2 dBFS per sample in the one-channel mode (main note Eq. 33); 1.25 GSa/s over 8 samples per clock
at 156.25 MHz; the scope part and the digitizer block from dhr_budget.py. Nothing here is a synthesis result.
"""

import sys
from math import ceil, log10
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.signal import firwin, freqz, kaiser_beta, remez  # noqa: E402

from dhr_budget import (B, COLORS, DEVICE, SCOPE_PART, add, adder, allowed, bram, comparator,  # noqa: E402
                        configure_plot_style, fmt, lump, mux, reg, srl, times, verdict)

F_ADC = 1.25e9          # samples per second over all channels
P_CLK = 8               # samples per clock over all channels
N_FS = -49.2            # dBFS per sample, one-channel mode
T_REARM = 1e-6          # re-arm time bound, from the stock 1,000,000 frames per second

# ---------------------------------------------------------------------------------------------------------------
# 1. The boxcar and its relatives
# ---------------------------------------------------------------------------------------------------------------


def h_boxcar(x, r):
    """|H| of a boxcar of r samples at the input rate, against x = f / f_out with f_out = f_in / r (Eq. 24)."""
    return np.abs(np.sinc(x) / np.sinc(x / r))


def h_chain(x, r, hb):
    """The plan's chain in the form of Section 6.3: five-stage CIC of r/2 to 2 f_out, then a half-band by 2."""
    cic = np.abs(np.sinc(x / 2) / np.sinc(x / r)) ** 5
    n = np.arange(len(hb))
    hbr = np.abs(np.exp(-1j * np.pi * np.outer(x, n)) @ hb)
    return cic * hbr


def rejection(hfun, beta, r):
    """Band-edge value over the largest alias that folds onto the band edge, in dB."""
    k = np.arange(1, r // 2 + 1)
    alias = np.concatenate([k - beta, k + beta])
    return 20 * log10(hfun(np.array([beta]))[0] / hfun(alias).max())


def part1():
    print("1. The boxcar of R samples (one-channel mode, f_ch = 1.25 GSa/s)")
    x = np.linspace(1e-6, 0.5, 200001)
    h = h_boxcar(x, 4096)
    x3 = x[np.argmin(np.abs(20 * np.log10(h) + 3.0103))]
    print(f"   -3 dB point {x3:.3f} f_out; response at f_out/2 {20 * log10(h_boxcar(np.array([0.5]), 4096)[0]):.2f} dB")
    print("   | R | f_out | -3 dB bandwidth | SNR (Eq. 23) | ENOB (Eq. 7) | frames/s, 1,000 samples (Eq. 29) |")
    for r in (16, 256, 4096, 65536):
        f_out = F_ADC / r
        snr = -N_FS + 10 * log10(r)
        enob = (snr - 1.76) / 6.02
        frames = 1 / (1000 * r / F_ADC + T_REARM)
        print(f"   | {r:,} | {f_out / 1e6:.4g} MSa/s | {x3 * f_out / 1e6:.3g} MHz | {snr:.1f} dB | {enob:.1f} | "
              f"{frames:,.0f} |")
    beta_k = kaiser_beta(60.0)
    hb = firwin(47, 0.5, window=("kaiser", beta_k))
    r = 64
    filters = {
        "one boxcar (K = 1)": lambda xx: h_boxcar(xx, r),
        "three boxcars (K = 3)": lambda xx: h_boxcar(xx, r) ** 3,
        "Section 3 chain (CIC 5 + half-band)": lambda xx: h_chain(xx, r, hb),
    }
    print(f"\n   Rejection of the worst alias at a band edge beta f_out, R = {r}:")
    table = {}
    for name, f in filters.items():
        vals = [rejection(f, b, r) for b in (0.01, 0.1, 0.25, 0.4)]
        table[name] = vals
        print(f"   {name:38s} " + "  ".join(f"beta={b}: {v:5.1f} dB" for b, v in zip((0.01, 0.1, 0.25, 0.4), vals)))
    for b in (0.01, 0.1, 0.25, 0.4):
        print(f"   asymptote beta/(1-beta) (Eq. 25), K = 1: {-20 * log10(b / (1 - b)):.1f} dB at beta = {b}")
    return filters, table, hb


# ---------------------------------------------------------------------------------------------------------------
# 2. A one-stage multiplier FIR at the ADC rate
# ---------------------------------------------------------------------------------------------------------------


def remez_taps(a_db, beta, r, ripple_pp_db=0.1):
    """Shortest odd-length Parks-McClellan low-pass with >= a_db stopband from (1 - beta) f_out and a passband of
    0 to beta f_out with ripple_pp_db peak to peak; frequencies normalised to the input rate."""
    d_p = 10 ** (ripple_pp_db / 40) - 1
    d_s = 10 ** (-a_db / 20)
    f_p, f_s = beta / r, (1 - beta) / r
    guess = a_db * r / (22 * (1 - 2 * beta))
    for n in range(int(0.7 * guess) | 1, int(1.5 * guess) + 3, 2):
        h = remez(n, [0, f_p, f_s, 0.5], [1, 0], weight=[1, d_p / d_s], fs=1.0, maxiter=200)
        f, hr = freqz(h, worN=32768, fs=1.0)
        mag = np.abs(hr)
        stop = -20 * log10(mag[f >= f_s].max())
        ripple = 20 * log10(mag[f <= f_p].max() / mag[f <= f_p].min())
        if stop >= a_db and ripple <= ripple_pp_db:
            return n, stop, ripple
    return None


def part2():
    print("\n2. One-stage FIR before the decimation by R, equiripple, harris' rule N = A / (22 df / f_in)")
    for a, beta, r in ((60.0, 0.4, 16), (60.0, 0.25, 16), (60.0, 0.4, 32)):
        res = remez_taps(a, beta, r)
        print(f"   check, Parks-McClellan: A = {a:.0f} dB, band edge {beta} f_out, R = {r}, 0.1 dB ripple: "
              f"{res[0]} taps ({res[1]:.1f} dB, ripple {res[2]:.3f} dB); rule: {a * r / (22 * (1 - 2 * beta)):.0f}")
    for a, beta in ((60.0, 0.4), (60.0, 0.25), (40.0, 0.25)):
        n_per_r = a / (22 * (1 - 2 * beta))
        n_dsp = P_CLK * n_per_r / 2          # symmetric: N/2 products per output, 8/R outputs per clock
        print(f"   A = {a:.0f} dB, band edge {beta} f_out: N = {n_per_r:.2f} R taps (Eq. 26); "
              f"DSP48E1 = 8 N / (2 R) = {n_dsp:.1f} for every R (Eq. 27)")
        for r in (16, 1024):
            n = ceil(n_per_r * r)
            print(f"      R = {r}: N = {n:,} taps; samples held per channel {n:,} x 12 bit = "
                  f"{fmt(bram(n, 12)[3])} BRAM36; {ceil(n / 2):,} coefficients for this R alone")


# ---------------------------------------------------------------------------------------------------------------
# 3. Resources
# ---------------------------------------------------------------------------------------------------------------

ITEMS = {
    "Boxcar high-resolution mode, four channels, R = 2-65,536": [
        ("Adder tree over the 8 samples of a clock: sums of 2, 4 and 8 (4 x 13, 2 x 14, 1 x 15 bit)", "Eq. (16)",
         add(times(4, adder(13)), times(2, adder(14)), adder(15))),
        ("Accumulators across clocks, 4 x 28 bit, started from the rounding constant", "Eq. (16)",
         times(4, adder(28))),
        ("Hold registers for the finished sums, 4 x 28 bit; rounding constant, 28 bit", "register",
         reg(4 * 28 + 28)),
        ("Window counter, 16 bit, and its end comparison", "Eq. (16)", add(adder(16), comparator(16))),
        ("Scaling to 16 bits with 4 fraction bits, 15 shifts, 4 channels", "Eq. (17)", times(4, mux(15, 16))),
        ("Slot selection: tree level or accumulator, 4 slots x 16 bit, up to 4:1", "Eq. (17)",
         times(4, mux(4, 16))),
        ("Packer into writes of 8 words: shift by 1, 2 or 4 words, 128 bit; fill count, write strobe",
         "Eq. (17), Eq. (16)", add(mux(4, 128), adder(3), reg(1))),
        ("Trigger phase: window count and lane at the trigger, 19 bit; trigger delayed 4 clocks to the pipeline",
         "register, delay line", add(reg(19), srl(5, 4))),
        ("Host registers (mode, R) and control", "lump", lump(30, 40)),
    ],
    "Trigger on the filtered samples": [
        ("Trigger input: raw or filtered words, 2:1 of 8 x 16 bit", "Eq. (17)", mux(2, 128)),
        ("Four more bits in each level comparison: 8 lanes x 4 comparisons", "Eq. (16)", times(32, comparator(4))),
        ("Gating of the trigger's state by the word strobe", "lump", lump(20, 10)),
    ],
    "Segmented memory with time stamps (if not in the scope part)": [
        ("Frame counter, 20 bit, and the frame limit", "Eq. (16)", add(adder(20), comparator(20))),
        ("Frame base address, 32 bit", "Eq. (16)", adder(32)),
        ("Timeout counter, 32 bit, and its limit", "Eq. (16)", add(adder(32), comparator(32))),
        ("Frame header: 48-bit stamp, 32-bit trigger address, 19-bit phase, flags", "register", reg(112)),
        ("Header insertion into the write path, 2:1 of 128 bit", "Eq. (17)", mux(2, 128)),
        ("Re-arm and hold-off", "lump", lump(60, 60)),
    ],
    "Timing, pattern and video triggers (if not in the scope part)": [
        ("Second level with hysteresis on 8 lanes, 12 bit", "Eq. (16)", times(16, comparator(12))),
        ("Crossing positions within the clock for two levels", "lump", lump(40, 20)),
        ("Three interval timers, 40 bit", "Eq. (16)", times(3, adder(40))),
        ("Six limit comparisons, 40 bit", "Eq. (16)", times(6, comparator(40))),
        ("Pattern and duration logic over CH1-CH4 and D0-D15", "lump", lump(100, 50)),
        ("Nth-edge counter, 16 bit", "Eq. (16)", adder(16)),
        ("Video: line counter, 11 bit, field and standard logic", "Eq. (16), lump", add(adder(11), lump(150, 100))),
        ("State machines and host registers of the 11 types", "lump", lump(200, 300)),
    ],
    "Serial triggers, RS232/UART, I2C, SPI, CAN, LIN (if not in the scope part)": [
        ("Thresholds and edge detection on 8 lanes, 4 sources", "lump", lump(64, 32)),
        ("Bit-rate counters for UART, CAN and LIN, 3 x 24 bit", "Eq. (16)", times(3, adder(24))),
        ("Shift registers: UART 10, I2C 18, SPI 32, CAN 128, LIN 80 bit", "register", reg(268)),
        ("Masked pattern comparison over the same 268 bits", "lump", lump(268, 5)),
        ("CAN destuffing and CRC-15; I2C start, stop, acknowledge; LIN break and sync; UART parity", "lump",
         lump(180, 90)),
        ("Pattern and mask registers, 2 x 268 bit", "register", reg(536)),
        ("Control", "lump", lump(100, 100)),
    ],
}


def raw(name):
    return add(*[item[2] for item in ITEMS[name]])


def part3():
    print("\n3. Resources (rules of Section 6.1; blocks x 1.5 for LUTs and FFs, rounded up to 50)")
    blocks = {}
    for name, items in ITEMS.items():
        print(f"\n   {name}")
        print("   | Item | Rule | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
        print("   |---|---|---|---|---|---|")
        for desc, rule, part in items:
            print(f"   | {desc} | {rule} | " + " | ".join(fmt(v) for v in part) + " |")
        s = raw(name)
        blocks[name] = allowed(s)
        print("   | Sum of the items | | " + " | ".join(fmt(v) for v in s) + " |")
        print(f"   block: {blocks[name]}")
    box = blocks["Boxcar high-resolution mode, four channels, R = 2-65,536"]
    ftrig = blocks["Trigger on the filtered samples"]
    stock = add(blocks["Segmented memory with time stamps (if not in the scope part)"],
                blocks["Timing, pattern and video triggers (if not in the scope part)"],
                blocks["Serial triggers, RS232/UART, I2C, SPI, CAN, LIN (if not in the scope part)"])
    cap = B["capture into the scope's memory"]
    dig = B["hi-res, four channels"]
    dig_dsp = (1550, dig[1], 64, dig[3])  # Section 6.3: polyphase adds and integrators in DSP slices
    print(f"\n   boxcar mode with the record-path selector: {add(box, cap)}")
    print(f"   stock features if missing (segments + timing + serial triggers): {stock}")
    points = {
        "H1: scope part + boxcar mode": add(SCOPE_PART, box, cap),
        "H2: H1 + trigger on the filtered samples": add(SCOPE_PART, box, cap, ftrig),
        "H3: H2 + segments, timing and serial triggers": add(SCOPE_PART, box, cap, ftrig, stock),
        "H4: scope part + Section 3 digitizer + filtered trigger": add(SCOPE_PART, dig, cap, ftrig),
        "H5: H4 + segments, timing and serial triggers": add(SCOPE_PART, dig, cap, ftrig, stock),
        "H5 with the digitizer's adders in DSP slices": add(SCOPE_PART, dig_dsp, cap, ftrig, stock),
    }
    keys = list(DEVICE)
    print("\n   | Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |")
    print("   |---|---|---|---|---|---|")
    for name, t in points.items():
        t = np.array(t, dtype=float)
        t[3] = ceil(t[3])
        p = 100 * t / np.array([DEVICE[k] for k in keys])
        print(f"   | {name} | " + " | ".join(f"{t[i]:,.0f} ({p[i]:.1f} %)" for i in range(4))
              + f" | {verdict(p)} |")


# ---------------------------------------------------------------------------------------------------------------
# 4. Figure 50 of the DDC plan (Figure 128 of the main note)
# ---------------------------------------------------------------------------------------------------------------


def draw(filters, table):
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.5
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    x = np.linspace(0.0005, 3.0, 12001)
    for k in (1, 2, 3):
        ax.axvspan(k - 0.25, min(k + 0.25, 3.0), color="#EED671", alpha=0.24, linewidth=0, zorder=0,
                   label="_nolegend_")
    styles = [("one boxcar (K = 1)", COLORS["primary"], "-"),
              ("three boxcars (K = 3)", COLORS["cool_accent"], (0, (5, 2))),
              ("Section 3 chain (CIC 5 + half-band)", COLORS["warm_accent"], "-")]
    labels = {"one boxcar (K = 1)": "One boxcar, the minimal mode",
              "three boxcars (K = 3)": "Three boxcars in cascade",
              "Section 3 chain (CIC 5 + half-band)": "Chain of Section 3, half-band form"}
    for name, color, ls in styles:
        h = filters[name](x)
        ax.plot(x, 20 * np.log10(np.maximum(h, 1e-12)), color=color, linestyle=ls, linewidth=1.5,
                label=labels[name])
    ax.set_xlim(0, 3)
    ax.set_ylim(-100, 5)
    ax.set_xlabel(r"Frequency, $f\,/\,f_\mathrm{out}$")
    ax.set_ylabel(r"Response, $|H(f)|$ (dB)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    b1 = table["one boxcar (K = 1)"]
    b3 = table["three boxcars (K = 3)"]
    bc = table["Section 3 chain (CIC 5 + half-band)"]
    notes = [r"$R = 64$, $f_\mathrm{out} = f_\mathrm{ch}/R$",
             r"Shaded: folds onto 0 to $0.25\,f_\mathrm{out}$",
             "Worst alias at a band edge of",
             r"0.1, 0.25 and 0.4 $f_\mathrm{out}$:",
             f"one boxcar {b1[1]:.0f}, {b1[2]:.1f}, {b1[3]:.1f} dB",
             f"three boxcars {b3[1]:.0f}, {b3[2]:.0f}, {b3[3]:.1f} dB",
             f"chain {bc[1]:.0f}, {bc[2]:.0f}, {bc[3]:.0f} dB"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "hires_in_scope"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


def main():
    filters, table, _ = part1()
    part2()
    part3()
    draw(filters, table)


if __name__ == "__main__":
    main()
