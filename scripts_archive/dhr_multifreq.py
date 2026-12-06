"""Many demodulation frequencies on one input: the numbers of Section 6.8 (Eqs. 35-38) and Figure 73 of
DDC_and_hires_implementation_plan.md, counted with the rules of dhr_budget.py (Eqs. 16-19) in the lock-in image of
Section 6.6 (dhr_shared_front.py).

1. Separate back ends behind the real front at 0 Hz (variant h of Section 6.6).
2. One back-end datapath time-shared by M frequencies: after the front, log2(M) half-band stages bring the input to
   f_s = f_clk / M; every input sample stays for M clocks and each clock one frequency takes its turn. The adders, the
   sine/cosine table, the mixer and the FIR are built once; each frequency keeps only its states (phase step and phase,
   CIC integrator and comb values), in flip-flops up to 4 deep and in shift-register LUTs up to 32 deep.
3. The same for many low frequencies (M = 64 to 1,024): the states in block RAM, read, updated and written back every
   clock; a first-order low-pass per frequency (the lock-in's time constant) in place of the compensation FIR.
4. Narrow IF bandwidth with the LOs anywhere in the front's window: a channelizer (a polyphase filter bank of K
   sub-bands, oversampled by 2) after the complex front of variant (d), then one time-shared datapath with M = K
   channels, each fine-tuned inside its sub-band.
5. Demodulating a decimated stream in software on the RK3399 instead (arithmetic only).
The FFT of the channelizer is counted with the spectrum-analyser plan's formula for its FFT engine (an estimate there,
without the window and |X|^2 slices). Nothing here is a synthesis result.
"""

import sys
from math import ceil, log2
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as d  # noqa: E402
import dhr_shared_front as sf  # noqa: E402

F_CLK = 156.25e6
F_FRONT = 78.125e6  # complex output rate of the one-input front with its half-band
DEVICE = sf.DEVICE
WINDOW_REAL_FRONT = 29.5e6  # 62 dB or more at the widest back end, one-channel mode (Eq. 32)


def cic_bits(r_max):
    """Integrator bits per path, pruned as the plan's 84/76/68/60/52 for R = 4096 (sum 340) and 79/.../47 for 2048."""
    return 5 * (24 + 5 * int(log2(r_max))) - 80


def shared_items(m):
    """One back-end datapath shared by m <= 32 frequencies, with the FIR, input at f_clk / m."""
    r_max = max(16, 4096 // m)
    ib = cic_bits(r_max)
    deep = 0 if m <= 4 else ceil(m / 32)  # shift-register LUTs per bit beyond 4 deep
    ff_extra = m - 1 if m <= 4 else 0  # up to 4 deep in flip-flops
    return [
        ("Phase accumulator, 48 bit, and its state loop", d.add(d.adder(48), d.lump(48 * deep, 48 * ff_extra))),
        ("Phase steps of the m frequencies, 48 bit, in LUT RAM", d.lump(48 * ceil(m / 32), 0)),
        ("Quarter-wave folding and a shared 1,024 x 18 table", d.add(d.mux(2, 10), d.mux(2, 36), d.bram(1024, 18))),
        ("Mixer: 2 real products per clock (real input, complex oscillator)", d.dsp(2)),
        (f"CIC integrators, {ib} bit per path, I and Q, adders built once", d.times(2, d.adder(ib))),
        ("CIC integrator states, m deep, I and Q", d.lump(2 * ib * deep, 2 * ib * ff_extra)),
        ("CIC combs: one 52-bit subtractor per path, comb delays of m frequencies in block RAM",
         d.add(d.times(2, d.adder(52)), d.lump(40, 20), d.bram(5 * m, 120))),
        ("Programmable scaling, I and Q", d.times(2, d.mux(16, 24))),
        ("Compensation FIR, time-shared over taps and frequencies", d.add(d.dsp(2), d.bram(48 * m, 36),
                                                                          d.lump(120, 120))),
        ("Rounding, output FIFO with frequency tags, sample counters of m frequencies",
         d.add(d.lump(40, 64), d.bram(512, 72), d.adder(48), d.lump(48 * ceil(m / 32), 0))),
        ("Sequencing of the m slots, control", d.lump(60, 60)),
    ]


def deep_items(m, complex_input=False, k_sub=0):
    """One datapath shared by m = 64 ... 1,024 frequencies, states in block RAM, a first-order low-pass per frequency
    instead of the FIR, one CIC rate change (R up to 4096) and one sample counter for all. With complex_input the mixer
    takes 4 products per clock and each frequency also stores the index of its sub-band (k_sub sub-bands)."""
    ib = cic_bits(4096)  # 340 bit per path
    idx = int(log2(k_sub)) if k_sub else 0
    items = [
        ("Phase accumulator, 48 bit", d.adder(48)),
        (f"Phase and step of the m frequencies{', sub-band index' if idx else ''}, block RAM", d.bram(m, 96 + idx)),
        ("Quarter-wave folding and a shared 1,024 x 18 table", d.add(d.mux(2, 10), d.mux(2, 36), d.bram(1024, 18))),
        ("Mixer: 4 real products per clock (complex input)" if complex_input else
         "Mixer: 2 real products per clock (real input)", d.dsp(4 if complex_input else 2)),
        (f"CIC integrator adders, {ib} bit per path, I and Q", d.times(2, d.adder(ib))),
        ("CIC integrator states of the m frequencies, I and Q, block RAM", d.bram(m, 2 * ib)),
        ("CIC combs: one 52-bit subtractor per path; comb states of the m frequencies in block RAM",
         d.add(d.times(2, d.adder(52)), d.lump(40, 20), d.bram(m, 2 * 5 * 52))),
        ("Programmable scaling, I and Q", d.times(2, d.mux(16, 24))),
        ("First-order low-pass per frequency, interleaved: 2 DSP, states 2 x 32 bit in block RAM",
         d.add(d.dsp(2), d.bram(m, 64), d.lump(60, 60))),
        ("Rounding, output FIFO with frequency tags, one shared sample counter",
         d.add(d.lump(40, 64), d.bram(512, 72), d.adder(48))),
        ("Read-modify-write pipeline registers and sequencing of the m slots", d.lump(150, 400)),
    ]
    if complex_input:
        items.append(("Complex adds of the mixer, I and Q", d.times(2, d.adder(24))))
    return items


def halfband_items(k):
    """k real half-band stages by 2 after the real front (47 taps, symmetric: 12 products per output)."""
    return [(f"Half-band stage {j}", d.add(d.dsp(ceil(12 / 2 ** j)), d.times(2, d.srl(18, 32)), d.reg(216),
                                           d.lump(40, 40))) for j in range(1, k + 1)]


def front_decimation(k):
    """Further decimation of the real front by 2^k: half-bands for the first 5 stages, a short CIC beyond."""
    hb = d.allowed(d.add(*[p for _, p in halfband_items(min(k, 5))])) if k else (0, 0, 0, 0.0)
    cic = d.allowed(d.add(d.times(10, d.adder(40)), d.lump(60, 60))) if k > 5 else (0, 0, 0, 0.0)
    return d.add(hb, cic)


def channelizer_items(k, taps=6):
    """Polyphase filter bank of k sub-bands, oversampled by 2, on the complex front's 78.125 MSa/s.
    Prototype k*taps long; FFT counted with the spectrum-analyser plan's FFT-engine formula, without its window and
    |X|^2 slices."""
    fft_lut = 4500 + 300 * log2(k / 1024)
    fft_ff = 6000 + 400 * log2(k / 1024)
    fft_dsp = 3 * (ceil(log2(k) / 2) - 1)
    fft_bits = (32 + 40 + 12) * k  # hop buffer, feedback delay lines, twiddles
    fir_dsp = ceil(4 * taps * F_FRONT / F_CLK)  # 4 * taps real products per input sample
    return [
        (f"Polyphase FIR: {k} branches x {taps} taps, {fir_dsp} DSP slices", d.add(d.dsp(fir_dsp), d.lump(150, 150))),
        ("Branch memory of k x taps complex samples, coefficients", d.add(d.bram(k * taps, 32), d.bram(k * taps, 18))),
        (f"FFT of {k} points, radix-2 squared, one sample per clock (spectrum-analyser formula, raw = block / 1.5)",
         d.add(d.lump(round(fft_lut / 1.5), round(fft_ff / 1.5)), d.dsp(fft_dsp),
               (0, 0, 0, ceil(2 * 1.25 * fft_bits / 36864) / 2))),
        ("Sign flip of every second frame (oversampling by 2)", d.lump(50, 0)),
        ("Frame buffer, reordering the sub-bands into the channels' order, 2 x k x 32 bit", d.bram(2 * k, 32)),
    ]


def main():
    base = sf.lockin_base()
    bl = sf.blocks()
    front_real = bl["real front"]
    front_complex = bl["front, one input"]
    be = bl["back end, real front"]
    out = {"separate": [], "shared": [], "deep": [], "channelizer": []}

    print("1. Separate back ends behind the real front (variant h of Section 6.6):")
    for n in (4, 5, 6, 8):
        t = d.add(base, front_real, d.times(n, be))
        p = sf.pct(t)
        out["separate"].append((n, t))
        print(f"  {n} frequencies: {t[0]:,.0f} LUT ({p[0]:.0f} %), {t[2]:.0f} DSP, {ceil(t[3])} BRAM36 -> {sf.verdict(p)}")
    n80 = int((0.80 * DEVICE["LUT"] - base[0] - front_real[0]) // be[0])
    print(f"  at most {n80} below 80 % of the LUTs; each costs {be[0]:,} LUT, {be[2]} DSP, {be[3]:g} BRAM36")

    print("\n2. One datapath shared by M frequencies, with the FIR (Eqs. 35 and 36):")
    print("| M | f_s | Window from DC | Fastest output per frequency | LUT per frequency | Datapath | Image | Verdict |")
    print("|---|---|---|---|---|---|---|---|")
    for m in (1, 2, 4, 8, 16, 32):
        k = int(log2(m))
        dp = d.allowed(d.add(*[p for _, p in shared_items(m)]))
        t = d.add(base, front_real, front_decimation(k), dp)
        p = sf.pct(t)
        f_s = F_CLK / m
        w = min(0.4 * f_s, WINDOW_REAL_FRONT)
        fastest = F_CLK / (32 * m)
        out["shared"].append((m, w, fastest, dp, t))
        print(f"| {m} | {f_s / 1e6:.2f} MSa/s | {w / 1e6:.2f} MHz | {fastest / 1e3:,.1f} kSa/s | {dp[0] / m:,.0f} | "
              f"{dp[0]:,} LUT, {dp[2]} DSP, {dp[3]:g} BRAM36 | {t[0]:,.0f} ({p[0]:.0f} %), {t[2]:.0f} DSP, "
              f"{ceil(t[3])} BRAM36 ({p[3]:.0f} %) | {sf.verdict(p)} |")
    for m in (16, 32):
        dp = d.allowed(d.add(*[p for _, p in shared_items(m)]))
        t = d.add(base, front_real, front_decimation(int(log2(m))), d.times(2, dp))
        p = sf.pct(t)
        print(f"  two datapaths of {m}: {2 * m} frequencies, {t[0]:,.0f} LUT ({p[0]:.0f} %), {t[2]:.0f} DSP, "
              f"{ceil(t[3])} BRAM36 ({p[3]:.0f} %) -> {sf.verdict(p)}")

    print("\n3. Low frequencies: one datapath with its states in block RAM, a low-pass per frequency, no FIR:")
    print("| M | f_s | Window from DC | Fastest output per frequency | Datapath | Image | Verdict |")
    print("|---|---|---|---|---|---|---|")
    for m in (64, 128, 256, 512, 1024):
        dp = d.allowed(d.add(*[p for _, p in deep_items(m)]))
        t = d.add(base, front_real, front_decimation(int(log2(m))), dp)
        p = sf.pct(t)
        f_s = F_CLK / m
        fastest = F_CLK / (5 * m)  # one comb subtractor per path, five subtractions per output
        out["deep"].append((m, 0.4 * f_s, fastest, dp, t))
        print(f"| {m} | {f_s / 1e3:,.1f} kSa/s | {0.4 * f_s / 1e3:,.1f} kHz | {fastest / 1e3:,.1f} kSa/s | "
              f"{dp[0]:,} LUT, {dp[2]} DSP, {dp[3]:g} BRAM36 | {t[0]:,.0f} ({p[0]:.0f} %), {t[2]:.0f} DSP, "
              f"{ceil(t[3])} BRAM36 ({p[3]:.0f} %) | {sf.verdict(p)} |")
    bits = 96 + 2 * cic_bits(4096) + 2 * 5 * 52 + 64
    print(f"  state per frequency: 96 + {2 * cic_bits(4096)} + {2 * 5 * 52} + 64 = {bits} bit "
          f"= {bits / 36864:.4f} BRAM36; {512 * bits / 36864:.1f} BRAM36 of bits for 512")

    print("\n4. Narrow IF anywhere in the window: complex front (d) + channelizer of K sub-bands + one datapath, M = K:")
    print("| K | Sub-band spacing | Sub-band rate | Fastest output per channel | IF band per channel | Front + channelizer "
          "| Datapath | Image | Verdict |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in (64, 128, 256, 512):
        ch_items = channelizer_items(k)
        ch = d.allowed(d.add(*[p for _, p in ch_items]))
        dp = d.allowed(d.add(*[p for _, p in deep_items(k, complex_input=True, k_sub=k)]))
        t = d.add(base, front_complex, ch, dp)
        p = sf.pct(t)
        spacing = F_FRONT / k
        rate = 2 * spacing
        fastest = min(F_CLK / (5 * k), rate / 2)
        band = min(0.8 * fastest, spacing / 2)
        out["channelizer"].append((k, band, fastest, ch, dp, t))
        print(f"| {k} | {spacing / 1e3:,.1f} kHz | {rate / 1e6:.3f} MSa/s | {fastest / 1e3:,.1f} kSa/s | "
              f"{band / 1e3:,.1f} kHz | {front_complex[0] + ch[0]:,} LUT, {front_complex[2] + ch[2]} DSP, "
              f"{front_complex[3] + ch[3]:g} BRAM36 | {dp[0]:,} LUT, {dp[2]} DSP, {dp[3]:g} BRAM36 | "
              f"{t[0]:,.0f} ({p[0]:.0f} %), {t[2]:.0f} DSP ({p[2]:.0f} %), {ceil(t[3])} BRAM36 ({p[3]:.0f} %) | "
              f"{sf.verdict(p)} |")
        if k == 256:
            print("  channelizer items for K = 256 (raw):")
            for n, q in ch_items:
                print(f"    {n}: {q[0]:.0f}, {q[1]:.0f}, {q[2]}, {q[3]:g}")
            print(f"    block by Eq. (19): {ch}")
    taps_needed = 60 / (22 * 0.5)
    print(f"  prototype taps per branch for 60 dB with a transition of half the spacing: {taps_needed:.1f} -> 6")
    print(f"  M x B = 0.16 f_clk = {0.16 * F_CLK / 1e6:.1f} MHz (one comb subtractor per path), sub-band limit "
          f"B <= spacing / 2 = f_front / (2K)")

    print("\n5. Software on the RK3399 (an estimate of the arithmetic, not measured):")
    for f_s, n in ((1.221e6, 16), (1.221e6, 64), (305e3, 64), (305e3, 256)):
        flops = 20
        print(f"  {n} frequencies on a {f_s / 1e3:,.0f} kSa/s real stream: {n * f_s * flops / 1e9:.2f} GFLOP/s at "
              f"{flops} operations per frequency and sample; stream {2 * f_s / 1e6:.2f} MB/s per channel")
    print("\nOutput data rates (16+16 bit):")
    for n, f_out in ((8, 19.07e3), (32, 152.6e3), (512, 1e3), (256, 10e3)):
        print(f"  {n} frequencies at {f_out / 1e3:.1f} kSa/s: {n * f_out * 4 / 1e6:.2f} MB/s")
    draw(out)


def draw(out):
    """Figure 73: frequencies per back end against the window that holds the LOs, or the IF band per channel."""
    import matplotlib.pyplot as plt

    colors = {"primary": "#385C9E", "warm": "#9E403D", "cool": "#477A57", "purple": "#6B5B95",
              "annotation": "#767676", "text": "#272727"}
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "axes.edgecolor": "#000000",
        "axes.labelcolor": colors["text"], "text.color": colors["text"], "xtick.color": "#000000",
        "ytick.color": "#000000", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": 8.0, "axes.labelsize": 8.0, "xtick.labelsize": 8.0, "ytick.labelsize": 8.0, "legend.fontsize": 8.0,
        "axes.linewidth": 0.8, "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white",
        "savefig.bbox": "tight"})
    from matplotlib.ticker import LogFormatterMathtext

    width, height, panel = 4.2, 3.24, 2.4
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    x = np.logspace(4, np.log10(4e7), 200)
    ax.plot(x, 0.4 * F_CLK / x, color=colors["primary"], linewidth=1.5,
            label=r"$M = 0.4\,f_\mathrm{clk}/W$, real front")
    ax.plot(x, 0.8 * F_CLK / x, color=colors["primary"], linewidth=1.5, linestyle=(0, (5, 2)),
            label=r"$M = 0.8\,f_\mathrm{clk}/W$, complex front")
    ax.plot(x, 0.16 * F_CLK / x, color=colors["warm"], linewidth=1.5,
            label=r"$M = 0.16\,f_\mathrm{clk}/B$, channelizer")
    def points(series, xi, marker, color, label):
        fits = [s for s in series if sf.verdict(sf.pct(s[-1])) != "over the limit"]
        over = [s for s in series if sf.verdict(sf.pct(s[-1])) == "over the limit"]
        ax.plot([s[xi] for s in fits], [s[0] for s in fits], marker, color=color, markersize=4, linestyle="none",
                label=label)
        if over:
            ax.plot([s[xi] for s in over], [s[0] for s in over], marker, color=color, markersize=4, linestyle="none",
                    markerfacecolor="white", label="_nolegend_")

    points(out["shared"], 1, "o", colors["primary"], "Counted: shared back end with FIR")
    points(out["deep"], 1, "s", colors["cool"], "Counted: states in block RAM")
    points(out["channelizer"], 1, "^", colors["warm"], "Counted: channelizer, IF band $B$")
    ax.axhline(512, color=colors["annotation"], linewidth=0.8, linestyle=":")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.yaxis.set_major_formatter(LogFormatterMathtext())
    ax.set_xlim(1e4, 4e7)
    ax.set_ylim(0.6, 3000)
    ax.set_xlabel(r"Window $W$ that holds the LOs, or IF band $B$ per channel (Hz)")
    ax.set_ylabel(r"Frequencies per back end, $M$")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["Dotted: about 512 frequencies,", "where the states fill the", "block RAM of a lock-in image",
             "Open marker: over the 85 % limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    path = Path(__file__).resolve().parent.parent / "figures" / "dhr_multifreq"
    fig.savefig(path.with_suffix(".png"), dpi=600)
    fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", path.with_suffix(".png").name)


if __name__ == "__main__":
    main()
