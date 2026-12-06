"""Budget and rates of a dedicated real-time spectrum-analyser (RTSA) image on the DHO800/DHO900's XC7Z015.

Prints the numbers of the planning note RTSA_implementation_plan.md:
- the signal-chain figures (span, RBW, spectra per second, 100 % POI duration, FFT engines) for R_tot = 16 and 8;
- the resource totals of the design points, with verdicts at the 85 % practical limit;
- the density-map rates of both options (histogram in the FPGA, histogram on the RK3399);
- the noise-floor statistics of a column's run (Eq. 9) and the level range a map needs (Eq. 24), with a Monte Carlo
  check of both formulas;
- option P (Section 7): the displayed brightness kept in block RAM with rise, decay and dithered rounding, after the
  open fosphor designs; its time constants, port load and link rate;
- the limits of each case (Section 8): the largest maps in block RAM with every shape that holds them, their readout,
  the longest FFT of option H and its column limits;
and draws Figures 6, 34 and 35 of that note.

Block figures: PCIe DMA from AMD's DMA/Bridge Subsystem v4.2 table (upper 7-series row), the DDR3 controller from
DS176 plus a user report (main note Section 5.8); every other block is an estimate (about +-30 %), not a synthesis
result.
"""

from math import ceil, comb, log, log2
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "teal_accent": "#3F7F82",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

DEVICE = {"LUT": 46200, "FF": 92400, "DSP": 160, "BRAM36": 95}
F_S = 1.25e9  # ADC rate, one channel
F_CLK = 156.25e6  # fabric clock
LIMIT = 85.0  # practical limit in % (rule of thumb)
BRAM_BITS = 36864
CELLS_PER_BRAM_9BIT = 4096  # BRAM36 as 4K x 9: one 9-bit cell per address

# (LUT, FF, DSP, BRAM36)
FIXED = {
    "PCIe DMA, Gen2 x4": (14318, 15453, 0, 28),
    "ADC capture, 28 lanes": (3000, 5000, 0, 2),
    "Registers, clocks, misc.": (1500, 2500, 0, 1),
}
# Front end: NCO with 8 phases, 16 mixer products, polyphase five-stage CIC built as binomial (1+z^-1)^5 stages with
# a decimation by 2 after each, 48-tap symmetric FIR / 2 on shift-register delay lines with register coefficients,
# counted item by item with the 1.5 allowance of DDC_and_hires_implementation_plan.md.
# R_tot = 16: that note's script dhr_budget.py, blocks "NCO" and "Wideband decimator", without the optional half-band,
#   the output FIFO, the rounding and the 48-bit sample counter: 3,172 LUT and 3,794 FF raw.
# R_tot = 8: hand count by the same rules (CIC by 4 in two binomial stages, FIR taking 2 samples per clock):
#   NCO 574 LUT, 910 FF, 4 BRAM36; mixer 16 DSP; CIC 84 adds of about 24 bit, 2,016 LUT and FF; rounding 50 LUT;
#   FIR 48 DSP, delay lines 96 LUT, coefficients 432 FF, control 100 LUT and 100 FF: 2,836 LUT, 3,458 FF raw.
FRONT_END = {16: (4800, 5700, 40, 4), 8: (4300, 5200, 64, 4)}


def reorder(n):
    """Natural-order buffer after the level stage, one per FFT engine: the pipelined FFT delivers its bins in
    bit-reversed order, while column peaks, vertical connection, traces and fosphor's even/odd banks need neighbours
    in order. One buffer of N 16-bit levels suffices if writes and reads swap between natural and bit-reversed
    addressing every frame (bit reversal is its own inverse). Address logic is an estimate."""
    return (150, 100, 0, ceil(16 * n / BRAM_BITS))
LOGCOL = (800, 1000, 1, 1)  # log2 / dB, column min-max, vertical connection, row quantiser
MAP_ENGINE = (1500, 2000, 0, 1)  # read-modify-write pipeline, banks, read-and-clear, DMA formatter
# option P: rise and decay pipelines (one DSP48E1 each, as in fosphor's f15_rise_decay), LFSR, scan, row output,
# and the one DSP48E1 of fosphor's f15_avg, which option P takes as its average trace (Section 7)
MAP_ENGINE_P = (1500, 2000, 3, 1)
STREAM = (500, 800, 0, 2)  # per-column stream formatter and FIFO (host option)
TRACE_LUT_FF = (600, 800, 0)
FMT = (500, 600, 0, 1)  # frequency-mask trigger
IQ_CAPTURE = (4564 + 1500, 2937 + 2000, 0, 2 + 4)  # DDR3 x16 controller + capture logic and FIFOs


def fft_engine(n):
    """One pipelined radix-2^2 engine with window and |X|^2 (estimates)."""
    d = log2(n / 1024)
    lut = 4500 + 300 * d
    ff = 6000 + 400 * d
    dsp = 3 * (ceil(log2(n) / 2) - 1) + 4
    # hop buffer 32N + delay lines 40N + twiddles 12N + window 9N bits, 25 % packing loss, half a BRAM for the log table
    bram = ceil(1.25 * 93 * n / BRAM_BITS + 0.5)
    return (lut, ff, dsp, bram)


def chain(r_tot, n):
    f_sc = F_S / r_tot
    return {
        "f_sc": f_sc,
        "span": 0.8 * f_sc,
        "rbw": 1.5 * f_sc / n,
        "spectra": 2 * f_sc / n,
        "t100": (n + n / 2 - 1) / f_sc,
        "engines": ceil(2 * f_sc / F_CLK),
    }


def design(name, r_tot, n, option, cols, rows=0, iq=False, fmt=True):
    ch = chain(r_tot, n)
    parts = (list(FIXED.values()) + [FRONT_END[r_tot]] + [fft_engine(n), reorder(n)] * ch["engines"] + [LOGCOL])
    if option in ("F", "P"):
        parts += [MAP_ENGINE if option == "F" else MAP_ENGINE_P, (0, 0, 0, ceil(cols * rows / CELLS_PER_BRAM_9BIT))]
    else:
        parts += [STREAM]
    parts += [TRACE_LUT_FF + (ceil(cols * 72 / BRAM_BITS),)]
    if fmt:
        parts += [FMT]
    if iq:
        parts += [IQ_CAPTURE]
    t = np.sum(np.array(parts, dtype=float), axis=0)
    p = 100 * t / np.array(list(DEVICE.values()))
    worst = max(p[0], p[2], p[3])
    verdict = "over the limit" if worst > LIMIT else ("tight" if worst > 80 else "fits")
    return {"name": name, "r": r_tot, "n": n, "opt": option, "cols": cols, "rows": rows, "iq": iq,
            "tot": t, "pct": p, "verdict": verdict, **ch}


DESIGNS = [
    design("F1: 62.5 MHz, N 2048, map 512 x 256", 16, 2048, "F", 512, 256),
    design("F2: 62.5 MHz, N 2048, map 512 x 192, I/Q capture", 16, 2048, "F", 512, 192, iq=True),
    design("F3: 125 MHz, N 2048, map 512 x 128", 8, 2048, "F", 512, 128),
    design("P1: 62.5 MHz, N 2048, map 512 x 256", 16, 2048, "P", 512, 256),
    design("H1: 62.5 MHz, N 8192, I/Q capture", 16, 8192, "H", 1024, iq=True),
    design("H2: 125 MHz, N 4096", 8, 4096, "H", 1024),
]
# Checked and rejected (printed for the record): the F maps with a longer FFT or with I/Q capture at full size.
REJECTED = [
    design("F with N 4096, map 512 x 256", 16, 4096, "F", 512, 256),
    design("F with N 2048, map 512 x 256, I/Q capture", 16, 2048, "F", 512, 256, iq=True),
    design("H with N 16384", 16, 16384, "H", 1024),
]


def rates(d, rows_display=512):
    """Density-map rates: k = 2 updates per column per spectrum (difference array)."""
    s = d["spectra"]
    out = {"updates": 2 * d["cols"] * s}
    if d["opt"] == "F":
        cells = d["cols"] * d["rows"]
        f_r = s / 255  # 9-bit signed difference cells
        out.update(read_hz=f_r, pcie=2 * cells * f_r, host_adds=cells * f_r,
                   port_load=(d["cols"] / d["n"]) * (2 + d["rows"] / 255) * (d["f_sc"] / (F_CLK / 2)))
    elif d["opt"] == "P":
        out = phosphor(d["cols"], d["rows"], d["n"], d["r"])
    else:
        out.update(pcie_pairs=2 * d["cols"] * s, pcie_bins=0.8 * d["n"] * s, host_scatter=2 * d["cols"] * s,
                   map_cells=d["cols"] * rows_display)
    return out


def phosphor(c, r, n, r_tot, m=1, tau_d=1.0, a_knee=1e-3, f_disp=30, v_max=511):
    """Option P (Eqs. 20-22): displayed brightness v in 9-bit cells. A hit raises its cell by k_r (V - v); a scan
    decays one row every m spectra, each visit lowering a cell by k_d v; both with dithered rounding. Decay time
    tau_d = m R / (k_d S); a cell hit in a fraction a of the spectra settles at a / (a + a_knee) of full scale with
    a_knee = k_d / (m R k_r). One point per column (peak of its bins) gives C S hits per second, every bin as its own
    point 0.8 N S; the decay scan adds C S / m visits. Each is a read-modify-write, one per clock per bank."""
    s = chain(r_tot, n)["spectra"]
    k_d = m * r / (tau_d * s)
    k_r = k_d / (m * r * a_knee)
    return {"S": s, "k_d": k_d, "k_r": k_r, "step_d": k_d * v_max, "step_r": k_r * v_max, "t_rise": 1 / (k_r * s),
            "rho_peak": c * s * (1 + 1 / m) / F_CLK, "rho_bins": (0.8 * n * s + c * s / m) / F_CLK,
            "link": c * r * f_disp, "one_hit": k_r}


N_FS_DBFS = -49.2  # measured noise of the DHO924S over 0 to f_s/2, re a full-scale sine (main note Eq. 33)
PCIE_BUDGET = 300e6  # planning budget for one direction: about half the 575 MiB/s an own image reached
B_LIM = {"85 %": int(0.85 * DEVICE["BRAM36"]), "100 %": DEVICE["BRAM36"]}  # 80 and 95 BRAM36


def other_bram(r_tot, n, option, iq, cols):
    """BRAM36 of everything except the map: infrastructure, front end, engines, logic, extras."""
    ch = chain(r_tot, n)
    b = (sum(v[3] for v in FIXED.values()) + FRONT_END[r_tot][3] + ch["engines"] * (fft_engine(n)[3] + reorder(n)[3])
         + LOGCOL[3])
    b += (MAP_ENGINE[3] if option in ("F", "P") else STREAM[3]) + ceil(cols * 72 / BRAM_BITS) + FMT[3]
    return b + (IQ_CAPTURE[3] if iq else 0)


def other_lut(r_tot, n, option, iq):
    ch = chain(r_tot, n)
    lut = (sum(v[0] for v in FIXED.values()) + FRONT_END[r_tot][0] + ch["engines"] * (fft_engine(n)[0] + reorder(n)[0])
           + LOGCOL[0])
    lut += (MAP_ENGINE[0] if option in ("F", "P") else STREAM[0]) + TRACE_LUT_FF[0] + FMT[0]
    return lut + (IQ_CAPTURE[0] if iq else 0)


def noise_per_bin(r_tot, n):
    return N_FS_DBFS + 10 * np.log10(chain(r_tot, n)["rbw"] / (F_S / 2))


def run_width_db(k):
    """Mean width in dB of a column's run on the noise floor (Eq. 9): the range of the levels of n = k + 1
    independent bins, the k of the column plus the previous column's last. For exponentially distributed powers
    E[ln min] = -gamma - ln n and E[ln max] = -gamma - sum_j (-1)^(j-1) C(n, j) ln j. A non-integer k mixes columns
    of floor(k) and floor(k) + 1 bins."""
    def width(n):
        return 10 / log(10) * (log(n) - sum((-1) ** (j - 1) * comb(n, j) * log(j) for j in range(1, n + 1)))
    lo = int(np.floor(k))
    frac = k - lo
    return (1 - frac) * width(lo + 1) + frac * width(lo + 2)


def run_floor_db(noise_db, k):
    """Level above which 90 % of the runs' lower ends lie (Eq. 24): the smallest of n = k + 1 exponentially
    distributed powers is exponential with 1/n of their mean, so it falls below t times the mean with probability
    1 - exp(-n t), which is 10 % at t = -ln(0.9)/n."""
    return noise_db + 10 * np.log10(-np.log(0.9) / (k + 1))


def simulate_runs_hann(n_fft, cols, frames=200, seed=2):
    """Runs on white noise through the plan's own chain, without the independence that Eq. (9) assumes: complex
    Gaussian noise, periodic Hann window, FFT of length n_fft, the 0.8 N bins of the span grouped into `cols`
    columns, each run extended to the previous column's last bin. The Hann window correlates neighbouring bins
    (complex correlation coefficient -2/3), which narrows the runs. Returns the mean run width in dB and the 10 %
    point of the runs' lower ends in dB relative to the mean bin power."""
    rng = np.random.default_rng(seed)
    win = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n_fft) / n_fft)
    mean_power = 2 * np.sum(win ** 2)  # E|X|^2 for unit-variance real and imaginary parts
    nb = int(0.8 * n_fft)
    first = (n_fft - nb) // 2
    edges = np.floor(np.arange(cols + 1) * nb / cols).astype(int)
    widths, lows = [], []
    for _ in range(frames):
        x = (rng.standard_normal(n_fft) + 1j * rng.standard_normal(n_fft)) * win
        lv = 10 * np.log10(np.abs(np.fft.fftshift(np.fft.fft(x))) ** 2 / mean_power)
        lv = lv[first - 1:first + nb]  # one bin before the span, then the span
        own = lv[1:]
        hi = np.maximum(np.maximum.reduceat(own, edges[:-1]), lv[edges[:-1]])
        lo = np.minimum(np.minimum.reduceat(own, edges[:-1]), lv[edges[:-1]])
        widths.append(hi - lo)
        lows.append(lo)
    return float(np.mean(widths)), float(np.quantile(np.concatenate(lows), 0.1))


def check_run_statistics(trials=200_000, seed=1):
    """Plain check of Eqs. (9) and (24) against random exponential powers: value, reference, error, tolerance."""
    rng = np.random.default_rng(seed)
    for n in (2, 4, 14):
        lv = 10 * np.log10(rng.exponential(size=(trials, n)))
        w = lv.max(axis=1) - lv.min(axis=1)
        val, ref, tol = run_width_db(n - 1), float(w.mean()), 4 * float(w.std()) / np.sqrt(trials)
        print(f"  run width, n = {n}: formula {val:.3f} dB, Monte Carlo {ref:.3f} dB, error {val - ref:+.3f} dB, "
              f"tolerance {tol:.3f} dB")
        low = lv.min(axis=1)
        val, ref = run_floor_db(0.0, n - 1), float(np.quantile(low, 0.1))
        print(f"  10 % point of the lower end re the mean power, n = {n}: formula {val:.2f} dB, "
              f"Monte Carlo {ref:.2f} dB, error {val - ref:+.2f} dB, tolerance 0.05 dB")


def limits_fpga():
    """Option F: largest map per case, for 9-bit cells (4096 per BRAM36) and 18-bit cells (2048 per BRAM36)."""
    rows = []
    for r_tot in (16, 8):
        for iq in (False, True):
            for n in (1024, 2048, 4096, 8192):
                ch = chain(r_tot, n)
                lut_pct = 100 * other_lut(r_tot, n, "F", iq) / DEVICE["LUT"]
                b_oth = other_bram(r_tot, n, "F", iq, 512)
                rec = {"r": r_tot, "iq": iq, "n": n, "S": ch["spectra"], "lut": lut_pct, "b_other": b_oth,
                       "bins": int(0.8 * n), "noise": noise_per_bin(r_tot, n)}
                for lab, lim in B_LIM.items():
                    rec[f"m9_{lab}"] = max(0, lim - b_oth) * CELLS_PER_BRAM_9BIT
                    rec[f"m18_{lab}"] = max(0, lim - b_oth) * 2048
                rows.append(rec)
    return rows


def shapes_for(cells, n):
    """Every C x R within `cells` that holds the most cells: C a multiple of 128 up to 1024 and at most 0.8 N,
    R = 256, 192 or 128. Listed with the most rows first: for the same cells that shape has the fewest columns, so
    the fewest updates per spectrum (two per column) and the lowest port load."""
    cand = [(c, r) for c in range(128, 1025, 128) if c <= 0.8 * n for r in (256, 192, 128) if c * r <= cells]
    if not cand:
        return []
    most = max(c * r for c, r in cand)
    return sorted([s for s in cand if s[0] * s[1] == most], key=lambda s: -s[1])


def shape_for(cells, n):
    shapes = shapes_for(cells, n)
    return shapes[0] if shapes else None


def port_load(c, r, n, r_tot):
    """Eq. (16): updates plus read-and-clear accesses per clock for a C x R map of 9-bit difference cells."""
    return (c / n) * (2 + r / 255) * (2 * F_S / r_tot / F_CLK)


def limits_host():
    """Option H: longest FFT per case from block RAM, then the column limits from host and PCIe."""
    out = []
    for r_tot in (16, 8):
        for iq in (False, True):
            for lab, lim in B_LIM.items():
                n_max = None
                for n in (1024, 2048, 4096, 8192, 16384):
                    fits = (other_bram(r_tot, n, "H", iq, 1024) <= lim and
                            100 * other_lut(r_tot, n, "H", iq) / DEVICE["LUT"] <= LIMIT)
                    if fits:
                        n_max = n
                out.append({"r": r_tot, "iq": iq, "lim": lab, "n_max": n_max})
    return out


def draw_limit_figures():
    """Figure 34: largest map in block RAM against N; Figure 35: column limit of option H against the host rate."""
    out_dir = Path(__file__).resolve().parent.parent / "figures"
    # Figure 34
    width, height, panel = 4.2, 3.24, 2.1
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, lx = fig.subplots(1, 2, width_ratios=[width, panel])
    lx.axis("off")
    styles = {(16, False): (COLORS["primary"], "o", "62.5 MHz span"),
              (16, True): (COLORS["primary"], "s", "62.5 MHz span, I/Q capture"),
              (8, False): (COLORS["warm_accent"], "o", "125 MHz span"),
              (8, True): (COLORS["warm_accent"], "s", "125 MHz span, I/Q capture")}
    recs = limits_fpga()
    for key, (col, mk, lab) in styles.items():
        pts = [r for r in recs if (r["r"], r["iq"]) == key and r["lut"] <= LIMIT and r["m9_85 %"] > 0]
        if not pts:
            continue
        x = [r["n"] for r in pts]
        ax.plot(x, [r["m9_85 %"] / 1e3 for r in pts], color=col, marker=mk, markersize=4.5, linewidth=1.5, label=lab)
        ax.plot(x, [r["m9_100 %"] / 1e3 for r in pts], color=col, marker=mk, markersize=3, linewidth=1.0,
                linestyle=(0, (5, 2)), markerfacecolor="white", label="_nolegend_")
    scale = ((32768, "256 × 128"), (65536, "512 × 128"), (131072, "512 × 256"))
    for cells, _ in scale:
        ax.axhline(cells / 1e3, color=COLORS["annotation"], linewidth=0.8, linestyle=":")
    ax.set_xscale("log", base=2)
    ax.set_xticks([1024, 2048, 4096, 8192])
    ax.set_xticklabels(["1024", "2048", "4096", "8192"])
    ax.set_xlim(900, 9500)
    ax.set_ylim(0, 260)
    ax.tick_params(right=False)
    ax2 = ax.twinx()  # map sizes for scale, labelled on the right so that no label sits on the data
    ax2.set_ylim(ax.get_ylim())
    ax2.set_yticks([c / 1e3 for c, _ in scale])
    ax2.set_yticklabels([t for _, t in scale], color=COLORS["annotation"])
    ax2.tick_params(axis="y", length=0)
    ax.set_xlabel("FFT length $N$")
    ax.set_ylabel("Largest map in block RAM (thousand 9-bit cells)")
    leg = lx.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                    borderpad=0.0)
    notes = ["Solid: 85 % of block RAM", "Dashed, open: 100 %", "125 MHz with I/Q capture is", "over 85 % of the LUTs",
             "Dotted: map sizes for scale,", "labelled on the right"]
    lx.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                ha="left", va="top", linespacing=1.5)
    fig.savefig(out_dir / "rtsa_limits_fpga.png", dpi=600)
    fig.savefig(out_dir / "rtsa_limits_fpga.pdf")
    plt.close(fig)

    # Figure 35
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, lx = fig.subplots(1, 2, width_ratios=[width, panel])
    lx.axis("off")
    rs = np.logspace(7, 9, 200)
    cases = [((16, 8192), COLORS["primary"], "-", "62.5 MHz, $N$ = 8192"),
             ((16, 4096), COLORS["primary"], (0, (5, 2)), "62.5 MHz, $N$ = 4096"),
             ((16, 2048), COLORS["primary"], ":", "62.5 MHz, $N$ = 2048"),
             ((8, 4096), COLORS["warm_accent"], "-", "125 MHz, $N$ = 4096"),
             ((8, 2048), COLORS["warm_accent"], (0, (5, 2)), "125 MHz, $N$ = 2048")]
    for (r_tot, n), col, ls, lab in cases:
        s = chain(r_tot, n)["spectra"]
        cmax = np.minimum(np.minimum(rs / (2 * s), 0.8 * n), PCIE_BUDGET / (2 * s))
        ax.plot(rs, cmax, color=col, linestyle=ls, linewidth=1.5, label=lab)
    ax.axhline(512, color=COLORS["annotation"], linewidth=0.8, linestyle=":")
    ax.text(9.3e8, 540, "512 columns", color=COLORS["annotation"], ha="right", va="bottom")
    ax.set_xscale("log")
    ax.set_yscale("log", base=2)
    ax.set_yticks([64, 128, 256, 512, 1024, 2048, 4096, 8192])
    ax.set_yticklabels(["64", "128", "256", "512", "1024", "2048", "4096", "8192"])
    ax.set_xlim(1e7, 1e9)
    ax.set_ylim(32, 8192)
    ax.set_xlabel("Scattered increments per second on one A72 core, $r_s$")
    ax.set_ylabel("Largest column count $C$")
    leg = lx.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                    borderpad=0.0)
    notes = ["One core at full load", "Flat parts: bins in the span", "($0.8N$) or 300 MB/s of PCIe",
             "62.5 MHz at $N$ = 2048 and", "125 MHz at $N$ = 4096 share", "the rising line (same $S$)",
             "$r_s$ is not measured yet"]
    lx.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                ha="left", va="top", linespacing=1.5)
    fig.savefig(out_dir / "rtsa_limits_host.png", dpi=600)
    fig.savefig(out_dir / "rtsa_limits_host.pdf")
    plt.close(fig)
    print("saved rtsa_limits_fpga.png, rtsa_limits_host.png")


def estimated_parts(d):
    """LUTs and BRAM36 of a design point that rest on judgment, as opposed to tables (PCIe DMA, DDR3 controller) or
    counting (multipliers, bits): all LUTs except the PCIe DMA and the DDR3 controller, and the block RAM of ADC
    capture, registers, map engine or stream formatter, mask trigger and I/Q capture. The front end's LUTs are counted
    item by item but with an allowance, so they stay on the estimated side; its block RAM (NCO tables) is counted."""
    lut_est = d["tot"][0] - FIXED["PCIe DMA, Gen2 x4"][0] - (4564 if d["iq"] else 0)
    bram_est = (FIXED["ADC capture, 28 lanes"][3] + FIXED["Registers, clocks, misc."][3]
                + (MAP_ENGINE[3] if d["opt"] in ("F", "P") else STREAM[3]) + FMT[3]
                + (IQ_CAPTURE[3] if d["iq"] else 0))
    return lut_est, bram_est


def side_numbers():
    """Every other number quoted in the plan, in the order of its sections."""
    out = []
    # Section 2: CIC alias at the span edge, FIR length, log2 table
    for r_cic in (8, 4):
        a = abs(np.sin(0.8 * np.pi) / (r_cic * np.sin(0.8 * np.pi / r_cic))) ** 5
        out.append(f"CIC /{r_cic}, five stages, at 1.6 f_sc: {a:.3g} = {-20 * np.log10(a):.1f} dB")
    out.append(f"Kaiser taps for 60 dB over 0.4-0.6 f_sc: {(60 - 8) / (2.285 * 2 * np.pi * 0.2 / 2):.1f}")
    res = 1 / 1024 / np.log(2)
    out.append(f"log2 table of 1024 entries: {res:.2e} in log2 m, {10 * np.log10(2) * res:.4f} dB")
    # Section 3: 250 MHz span
    fir_dsp = 48 * (F_S / 4 / F_CLK) / 2 * 2  # 48 taps at f_sc = 312.5 MSa/s, symmetric, I and Q
    out.append(f"250 MHz span: DDC 16 + FIR {fir_dsp:.0f} + 4 FFT engines x {fft_engine(1024)[2]} = "
               f"{16 + fir_dsp + 4 * fft_engine(1024)[2]:.0f} DSP48E1")
    # Section 4: noise statistics, persistence, colour
    out.append(f"sigma_L = {10 / np.log(10) * np.pi / np.sqrt(6):.2f} dB, W_2 = {run_width_db(1):.2f} dB")
    out.append(f"alpha at 30 frames/s and tau 1 s: {np.exp(-1 / 30):.3f}; d_min for 1 s at N 2048: "
               f"{1 / chain(16, 2048)['spectra']:.2e}; colour work for 1024 x 512 at 60 frames/s: {1024 * 512 * 60:.2e}")
    # Section 5: Morris counter
    a, v = 64, 511
    out.append(f"Morris counter a {a}: error {np.sqrt((2 ** (1 / a) - 1) / 2):.3f}, range "
               f"{(2 ** (v / a) - 1) / (2 ** (1 / a) - 1):,.0f} hits; spectra per frame at 30 frames/s, 125 MHz, "
               f"N 1024: {chain(8, 1024)['spectra'] / 30:,.0f}")
    # Sections 6 and 7: host rates, cache, ring buffer, 18-bit cells
    for name, r_tot, n in (("H1", 16, 8192), ("H2", 8, 4096)):
        u = 2 * 1024 * chain(r_tot, n)["spectra"]
        out.append(f"{name}: U {u / 1e6:.0f} M/s, r_s at eta 0.5 on one core {2 * u / 1e6:.0f} M/s")
    out.append(f"host maps of 16-bit cells: 512 x 256 {512 * 256 * 2 / 2 ** 10:.0f} KiB, 1024 x 512 "
               f"{1024 * 512 * 2 / 2 ** 20:.0f} MiB")
    out.append(f"ring of 64 MiB at 250 MB/s: {64 * 2 ** 20 / 250e6:.2f} s")
    out.append(f"18-bit cells: {2 ** 17 - 1:,} spectra, {(2 ** 17 - 1) / chain(8, 1024)['spectra']:.2f} s at "
               f"S = {chain(8, 1024)['spectra']:,.0f}, readout above {chain(8, 1024)['spectra'] / (2 ** 17 - 1):.1f} Hz")
    out.append(f"PCIe planning budget: 575 MiB/s = {575 * 2 ** 20 / 1e6:.0f} MB/s, half of it "
               f"{575 * 2 ** 20 / 2e6:.0f} MB/s")
    # Section 10: I/Q capture into the 512 MiB DDR3 chip
    for r_tot in (16, 8):
        g = 4 * F_S / r_tot
        out.append(f"I/Q at R_tot {r_tot}: {g / 1e6:.1f} MB/s, 512 MiB last {512 * 2 ** 20 / g:.2f} s")
    # Section 12: MHO900
    f_sc = 4e9 / 16
    out.append(f"MHO900, R_tot 16: f_sc {f_sc / 1e6:.0f} MSa/s, span {0.8 * f_sc / 1e6:.0f} MHz, T_100% at N 1024 "
               f"{(1024 + 512 - 1) / f_sc * 1e6:.2f} us; XC7K160T / XC7Z015: LUT {101400 / 46200:.2f}, "
               f"BRAM {325 / 95:.2f}, DSP {600 / 160:.2f}")
    return out


def configure_plot_style():
    plt.rcParams.update(
        {
            "figure.facecolor": COLORS["background"],
            "axes.facecolor": COLORS["background"],
            "axes.edgecolor": COLORS["axes"],
            "axes.labelcolor": COLORS["text"],
            "text.color": COLORS["text"],
            "xtick.color": COLORS["axes"],
            "ytick.color": COLORS["axes"],
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
            "font.size": FONT_SIZE,
            "axes.labelsize": FONT_SIZE,
            "xtick.labelsize": FONT_SIZE,
            "ytick.labelsize": FONT_SIZE,
            "legend.fontsize": FONT_SIZE,
            "axes.linewidth": 0.8,
            "xtick.top": True,
            "ytick.right": True,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": False,
            "axes.grid": False,
            "text.usetex": False,
            "mathtext.fontset": "cm",
            "axes.formatter.use_mathtext": True,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def main():
    print("Signal chain (50 % overlap, Hann):")
    print("| R_tot | N | span (MHz) | RBW (kHz) | spectra/s | T_100% (us) | FFT engines |")
    for r in (16, 8):
        for n in (1024, 2048, 4096, 8192, 16384):
            c = chain(r, n)
            print(f"| {r} | {n} | {c['span'] / 1e6:.1f} | {c['rbw'] / 1e3:.1f} | {c['spectra']:,.0f} | "
                  f"{c['t100'] * 1e6:.1f} | {c['engines']} |")
    print("\nFFT engine estimates (LUT, FF, DSP, BRAM36):")
    for n in (1024, 2048, 4096, 8192, 16384):
        e = fft_engine(n)
        print(f"  N = {n}: {e[0]:.0f}, {e[1]:.0f}, {e[2]}, {e[3]}; natural-order buffer {reorder(n)[3]} BRAM36")
    print("\nFront end (LUT, FF, DSP, BRAM36), counted item by item with the allowance:")
    for r in (16, 8):
        fe = FRONT_END[r]
        print(f"  R_tot {r}: {fe}; LUT {100 * fe[0] / DEVICE['LUT']:.1f} % of the device")
    base = np.sum(np.array(list(FIXED.values()), dtype=float), axis=0)
    print(f"\nFixed infrastructure: {base[0]:,.0f} LUT ({100 * base[0] / DEVICE['LUT']:.0f} %), "
          f"{base[3]:.0f} BRAM36 ({100 * base[3] / DEVICE['BRAM36']:.0f} %)")
    print("\n| Design point | LUTs | FFs | DSP48E1 | BRAM36 | Verdict |")
    print("|---|---|---|---|---|---|")
    for d in DESIGNS + REJECTED:
        t, p = d["tot"], d["pct"]
        cells = [f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4)]
        print(f"| {d['name']} | " + " | ".join(cells) + f" | {d['verdict']} |")
    print("\nRates of the density map (difference array, 2 updates per column per spectrum):")
    for d in DESIGNS:
        rt = rates(d)
        if d["opt"] == "F":
            print(f"  {d['name']}: {d['spectra']:,.0f} spectra/s, updates {rt['updates'] / 1e6:.1f} M/s, "
                  f"read-and-clear >= {rt['read_hz']:.0f} Hz, PCIe {rt['pcie'] / 1e6:.0f} MB/s (16-bit cells), "
                  f"host prefix-sum adds {rt['host_adds'] / 1e6:.0f} M/s, port load {rt['port_load']:.2f} per clock")
        elif d["opt"] == "P":
            print(f"  {d['name']}: {d['spectra']:,.0f} spectra/s; for a 1 s decay and a knee at a = 1e-3: "
                  f"k_d {rt['k_d']:.2e} ({rt['step_d']:.2f} LSB per visit at full scale), k_r {rt['k_r']:.4f} "
                  f"({rt['step_r']:.1f} LSB per hit from zero), rise time {rt['t_rise'] * 1e3:.2f} ms when hit every "
                  f"spectrum; port load {rt['rho_peak']:.2f} (peak per column) or {rt['rho_bins']:.2f} (every bin); "
                  f"link {rt['link'] / 1e6:.1f} MB/s at 30 frames/s")
        else:
            print(f"  {d['name']}: {d['spectra']:,.0f} spectra/s, host scattered increments "
                  f"{rt['host_scatter'] / 1e6:.0f} M/s, PCIe {rt['pcie_pairs'] / 1e6:.0f} MB/s as column pairs or "
                  f"{rt['pcie_bins'] / 1e6:.0f} MB/s as per-bin levels, map {rt['map_cells']:,} cells")
    print("Option P, brightness of a cell hit in a fraction a of the spectra, knee 1e-3: " + ", ".join(
        f"a {a:g}: {a / (a + 1e-3):.3f}" for a in (1.0, 1e-1, 1e-2, 1e-3, 1e-4, 1e-5)))

    print("\nOption P at the 85 % shapes of Section 8 (first shape), m = 1, 1 s decay, 30 frames/s:")
    for rec in limits_fpga():
        shapes = shapes_for(rec["m9_85 %"], rec["n"])
        if not shapes or rec["lut"] > LIMIT:
            continue
        c, r = shapes[0]
        p = phosphor(c, r, rec["n"], rec["r"])
        print(f"| {0.8 * F_S / rec['r'] / 1e6:.1f} MHz | {'yes' if rec['iq'] else 'no'} | {rec['n']} | {c} x {r} | "
              f"{p['rho_peak']:.2f} | {p['rho_bins']:.2f} | {p['link'] / 1e6:.1f} MB/s | {p['k_d']:.2e} |")

    print("\nNoise-floor statistics of a column's run, Eqs. (9) and (24), checked against random powers:")
    check_run_statistics()
    print("Hann window, simulated (200 spectra each) against independent bins (Eqs. 9, 24):")
    hann = {}
    for n, cols in ((1024, 819), (1024, 512), (2048, 512), (4096, 512), (8192, 512), (2048, 256), (2048, 1024),
                    (4096, 384), (8192, 256)):
        k = 0.8 * n / cols
        w_h, l_h = simulate_runs_hann(n, cols)
        hann[(n, cols)] = (w_h, l_h)
        print(f"  N {n}, {cols} columns, k {k:.2f}: width Hann {w_h:.2f} dB, independent {run_width_db(k):.2f} dB; "
              f"10 % point of the lower ends Hann {l_h:.2f} dB, independent {run_floor_db(0.0, k):.2f} dB")
    print("Rows for 512 columns, Hann values: | span | N | bins per column k | run width | noise per bin | 90 % point "
          "of the lower ends | range from 0 dBFS | dB per row at 256 rows | at 128 rows |")
    for r_tot in (16, 8):
        for n in (1024, 2048, 4096, 8192):
            k = 0.8 * n / 512
            l_n = noise_per_bin(r_tot, n)
            w_h, l_h = hann[(n, 512)]
            l90 = l_n + l_h
            print(f"| {0.8 * F_S / r_tot / 1e6:.1f} MHz | {n} | {k:.1f} | {w_h:.1f} dB | {l_n:.1f} dBFS | "
                  f"{l90:.1f} dBFS | {-l90:.1f} dB | {-l90 / 256:.2f} | {-l90 / 128:.2f} |")
    print("Rows per run at 100 dB over 256 rows (W/Delta + 1), Hann: " + ", ".join(
        f"N {n} / {c} columns: {hann[(n, c)][0] / (100 / 256) + 1:.1f}"
        for n, c in ((1024, 819), (1024, 512), (2048, 512), (4096, 512), (8192, 512))))

    print("\nOption F limits (map in block RAM; traces for 512 columns):")
    print("| R_tot | I/Q | N | spectra/s | LUT % without map | BRAM36 other | 9-bit cells at 85 % | at 100 % | "
          "18-bit cells at 85 % | shapes at 85 % (9-bit), most rows first | noise per bin (dBFS) |")
    for rec in limits_fpga():
        shapes = shapes_for(rec["m9_85 %"], rec["n"])
        print(f"| {rec['r']} | {'yes' if rec['iq'] else 'no'} | {rec['n']} | {rec['S']:,.0f} | {rec['lut']:.0f} | "
              f"{rec['b_other']} | {rec['m9_85 %']:,} | {rec['m9_100 %']:,} | {rec['m18_85 %']:,} | "
              f"{', '.join(f'{c} x {r}' for c, r in shapes) or '-'} | {rec['noise']:.1f} |")
    print("\nOption F rates at the 85 % shapes (9-bit cells, read-and-clear >= S/255); the first shape is the table's:")
    for rec in limits_fpga():
        shapes = shapes_for(rec["m9_85 %"], rec["n"])
        if not shapes or rec["lut"] > LIMIT:
            continue
        f_r = rec["S"] / 255
        for i, (c, r) in enumerate(shapes):
            rho = port_load(c, r, rec["n"], rec["r"])
            print(f"  {'' if i == 0 else '  alt: '}R {rec['r']}, I/Q {'yes' if rec['iq'] else 'no'}, N {rec['n']}: "
                  f"{c} x {r}, read {f_r:.0f} Hz, PCIe {2 * c * r * f_r / 1e6:.0f} MB/s, "
                  f"host adds {c * r * f_r / 1e6:.0f} M/s, port load {rho:.2f} -> {ceil(rho)} bank(s), "
                  f"run width {run_width_db(0.8 * rec['n'] / c):.1f} dB")
    print("  other shape of interest: R 8, N 2048, 384 x 192: "
          f"PCIe {2 * 384 * 192 * chain(8, 2048)['spectra'] / 255 / 1e6:.0f} MB/s, "
          f"port load {port_load(384, 192, 2048, 8):.2f}")
    print("\nOption H: longest FFT that fits (block RAM and LUTs, 1024-column traces):")
    for rec in limits_host():
        n = rec["n_max"]
        s = chain(rec["r"], n)["spectra"] if n else float("nan")
        print(f"  R {rec['r']}, I/Q {'yes' if rec['iq'] else 'no'}, limit {rec['lim']}: N_max {n}, "
              f"S = {s:,.0f} /s")
    print("\nOption H column limits, C <= min(0.8 N, r_s/(2 S), PCIe 300 MB/s / (2 S)), one core:")
    for r_tot, n in ((16, 2048), (16, 4096), (16, 8192), (8, 2048), (8, 4096)):
        s = chain(r_tot, n)["spectra"]
        pcie_cap = PCIE_BUDGET / (2 * s)
        caps = [f"r_s {rs / 1e6:.0f} M/s -> {min(0.8 * n, rs / (2 * s), pcie_cap):.0f}"
                for rs in (50e6, 100e6, 200e6, 400e6)]
        print(f"  R {r_tot}, N {n} (S {s:,.0f}): PCIe cap {pcie_cap:.0f}, bins cap {0.8 * n:.0f}, "
              f"r_s for 512 columns {2 * s * 512 / 1e6:.1f} M/s; " + "; ".join(caps))
    print("\nRing buffer for a 0.1 s host stall at the H rates: "
          + ", ".join(f"{g / 1e6:.0f} MB/s -> {g * 0.1 / 2 ** 20:.1f} MiB" for g in (39e6, 125e6, 156e6, 250e6)))

    print("\nfosphor's core with few changes (Section 7): one column per bin, power-of-two maps, the plan's budget rules:")
    for name, n, cols, rows, iq in (("as Ettus runs it", 1024, 1024, 64, False),
                                    ("as Ettus runs it, I/Q capture", 1024, 1024, 64, True),
                                    ("128 rows", 1024, 1024, 128, False),
                                    ("N 2048, one column per bin", 2048, 2048, 64, False)):
        d = design(name, 16, n, "P", cols, rows, iq=iq)
        print(f"  {name}: N {n}, {cols} x {rows}: map {ceil(cols * rows / CELLS_PER_BRAM_9BIT)} BRAM36, image "
              f"{d['tot'][3]:.0f} BRAM36 ({d['pct'][3]:.0f} %), {d['pct'][0]:.0f} % LUT, {d['verdict']}; "
              f"{100 / rows:.2f} dB per row over 100 dB")
    print("  16-bit FFT output, full-scale tone at 32,767: rms noise per I or Q = "
          + ", ".join(f"N {n}: {32767 * 10 ** (noise_per_bin(16, n) / 20) / np.sqrt(2):.2f} LSB (20 bit: "
                      f"{16 * 32767 * 10 ** (noise_per_bin(16, n) / 20) / np.sqrt(2):.1f})"
                      for n in (1024, 2048, 8192)) + "; rounding alone 0.29 LSB")

    print("\nWhat rests on judgment (Section 13): estimated LUTs and BRAM36 per design point and +-30 % on them:")
    for d in DESIGNS + REJECTED:
        lut_est, bram_est = estimated_parts(d)
        print(f"  {d['name']}: estimated LUTs {lut_est:,.0f} of {d['tot'][0]:,.0f} "
              f"(+-{0.3 * lut_est / DEVICE['LUT'] * 100:.0f} % of the device, share {d['pct'][0]:.0f} %); "
              f"estimated BRAM36 {bram_est} of {d['tot'][3]:.0f} (+-{0.3 * bram_est:.1f} BRAM36 = "
              f"+-{0.3 * bram_est * CELLS_PER_BRAM_9BIT:,.0f} map cells)")

    print("\nOther numbers quoted in the plan:")
    for line in side_numbers():
        print("  " + line)

    configure_plot_style()
    draw_limit_figures()
    fig = plt.figure(figsize=(6.4, 3.0), constrained_layout=True)
    gs = fig.add_gridspec(1, 2, width_ratios=[4.4, 2.0])
    ax = fig.add_subplot(gs[0, 0])
    lx = fig.add_subplot(gs[0, 1])
    lx.axis("off")
    names = [d["name"].split(":")[0] for d in DESIGNS]
    y = np.arange(len(DESIGNS))[::-1]
    h = 0.26
    ax.barh(y + h, [d["pct"][0] for d in DESIGNS], height=h, color=COLORS["teal_accent"], label="LUTs")
    ax.barh(y, [d["pct"][2] for d in DESIGNS], height=h, color=COLORS["warm_accent"], label="DSP48E1")
    ax.barh(y - h, [d["pct"][3] for d in DESIGNS], height=h, color=COLORS["purple_accent"], label="BRAM36")
    ax.axvline(LIMIT, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)),
               label="85 %: practical limit")
    ax.axvline(100, color=COLORS["text"], linewidth=1.0, linestyle=(0, (5, 2)), label="100 %: capacity")
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlim(0, 110)
    ax.set_xlabel("Share of the XC7Z015 (%)")
    leg = lx.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                    borderaxespad=0.0, borderpad=0.0)
    notes = ["F: counts in the FPGA", "P: brightness in the FPGA", "H: counts on the RK3399", "Design points as in",
             "the note's table"]
    lx.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "rtsa_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
