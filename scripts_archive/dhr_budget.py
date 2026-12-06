"""Resource budget of the DDC receiver and the high-resolution digitizer on the DHO's XC7Z015; Figure 33 of
DDC_and_hires_implementation_plan.md (its Section 6).

Counts every block item by item with the counting rules of Time_tagging_implementation_plan.md, Eqs. (22)-(25)
(restated as Eqs. 16-19 of this plan): n LUTs and n flip-flops for an n-bit adder, counter or accumulator; n LUTs and
one flip-flop for an n-bit comparator; w * ceil(m/4) LUTs for an m:1 multiplexer of w bits (m <= 16); w LUTs for a
delay line up to 32 deep; one DSP48E1 per product up to 25 x 18; the fewest RAMB36 (RAMB18 = 0.5) for a memory; a
stated lump for control. LUTs and flip-flops of each block are multiplied by K_ALLOW = 1.5 and rounded up to 50;
DSP slices and block RAM are not.

Fixed figures (main note, Section 5.8, from scripts_archive/fpga_budget_xc7z015.py): the scope part 29,382 LUTs,
34,090 FFs, 10 DSP48E1, 45 BRAM36; the infrastructure of a dedicated image 18,818 LUTs, 22,953 FFs, 0 DSP, 31 BRAM36;
the x16 DDR3 controller 4,564 LUTs, 2,937 FFs, 0 DSP, 2 BRAM36 (a user report, FFs scaled with DS176); the generator
DDS 1,000 LUTs, 1,200 FFs, 2 DSP, 6 BRAM36 (a round estimate). The time tagger's blocks for D4 are the block figures
of scripts_archive/tt_budget.py. Nothing here is a synthesis result.
"""

from math import ceil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import tt_budget  # the time tagger's block figures for D4, so that D4 follows that count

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

DEVICE = {"LUT": 46200, "FF": 92400, "DSP": 160, "BRAM36": 95}
LIMIT = 0.85
K_ALLOW = 1.5

SCOPE_PART = (29382, 34090, 10, 45)
INFRASTRUCTURE = (18818, 22953, 0, 31)
DDR3_X16 = (4564, 2937, 0, 2)
DDS = (1000, 1200, 2, 6)
# Detector, four interpolators, merger and time base, histograms and snippet preview, as in the tagging plan's T1
TAGGER = tt_budget.add(*[tt_budget.B[name] for name in tt_budget.TAGGER])


def adder(n):
    return (n, n, 0, 0.0)


def comparator(n):
    return (n, 1, 0, 0.0)


def mux(m, w):
    luts = w * ceil(m / 4) if m <= 16 else w * (ceil(m / 4) + ceil(m / 16))
    return (luts, w, 0, 0.0)


def reg(w):
    return (0, w, 0, 0.0)


def srl(w, d):
    assert d <= 32
    return (w, 0, 0, 0.0)


def dsp(k):
    return (0, 0, k, 0.0)


def bram(depth, width):
    shapes36 = [(32768, 1), (16384, 2), (8192, 4), (4096, 9), (2048, 18), (1024, 36), (512, 72)]
    shapes18 = [(16384, 1), (8192, 2), (4096, 4), (2048, 9), (1024, 18), (512, 36)]
    n36 = min(ceil(depth / d) * ceil(width / w) for d, w in shapes36)
    n18 = min(ceil(depth / d) * ceil(width / w) for d, w in shapes18)
    return (0, 0, 0, min(float(n36), n18 / 2))


def lump(luts, ffs):
    return (luts, ffs, 0, 0.0)


def add(*parts):
    return tuple(sum(p[i] for p in parts) for i in range(4))


def times(k, part):
    return tuple(k * v for v in part)


BLOCKS = {
    "NCO, eight phases per clock (one DDC)": [
        ("Phase accumulator, 48 bit", "adder", adder(48)),
        ("Phase offsets of samples 1-7, 7 x 48 bit, loaded by the host", "register", reg(336)),
        ("Per-sample phase, top 16 bits, 7 adds", "adder", times(7, adder(16))),
        ("Quarter-wave folding: address complement, 8 x 10 bit", "multiplexer", times(8, mux(2, 10))),
        ("Quarter-wave folding: sine/cosine swap, 8 x 36 bit", "multiplexer", times(8, mux(2, 36))),
        ("Signs to the DSP slices' add/subtract control", "lump", lump(16, 16)),
        ("Tables, 4 dual-port copies of 1,024 x 36 bit (12-bit phase, 72 dB)", "memory", times(4, bram(1024, 36))),
        ("Control", "lump", lump(30, 30)),
    ],
    "Mixer with the 8:1 sum in the DSP cascade (narrowband DDC)": [
        ("16 products, summed eight at a time along the cascade", "DSP", dsp(16)),
        ("Systolic alignment of samples and sine/cosine, 7 delays of 48 bit", "delay line", times(7, srl(48, 7))),
    ],
    "Narrowband decimator: CIC N = 5 at 156.25 MHz, R = 16-4096, FIR 48 taps / 2 (one DDC)": [
        ("CIC integrators, pruned widths 84/76/68/60/52 bit, I and Q", "adder", times(2, adder(340))),
        ("CIC combs, one time-shared 52-bit subtractor each for I and Q", "adder, lump",
         add(times(2, adder(52)), lump(40, 20))),
        ("Programmable scaling: 24 of the bits in 4-bit steps, I and Q", "multiplexer", times(2, mux(16, 24))),
        ("Compensation FIR, time-shared, I and Q", "DSP", dsp(2)),
        ("FIR data and coefficients, 512 x 36 bit", "memory", bram(512, 36)),
        ("FIR control", "lump", lump(120, 120)),
        ("Rounding to 16 or 32 bits", "lump", lump(40, 64)),
        ("Output FIFO, 512 x 64 bit", "memory", bram(512, 64)),
        ("Sample counter, 48 bit", "adder", adder(48)),
    ],
    "Wideband decimator: polyphase CIC N = 5 by 8, FIR 48 taps / 2, half-band (one DDC)": [
        ("Three binomial (1 + z^-1)^5 stages with / 2 each: 49 adds of 24 bit, I and Q", "adder",
         times(98, adder(24))),
        ("Rounding between the stages", "lump", lump(50, 0)),
        ("Compensation FIR at 156.25 MSa/s, symmetric, I and Q", "DSP", dsp(24)),
        ("FIR delay lines, 48 bit x 48 taps", "delay line", times(2, srl(48, 32))),
        ("FIR coefficients, 24 x 18 bit", "register", reg(432)),
        ("FIR control", "lump", lump(100, 100)),
        ("Optional half-band / 2, I and Q", "DSP, lump", add(dsp(6), lump(100, 200))),
        ("Rounding to 16 bits", "lump", lump(40, 64)),
        ("Output FIFO, 512 x 64 bit", "memory", bram(512, 64)),
        ("Sample counter, 48 bit", "adder", adder(48)),
    ],
    "High-resolution digitizer, four channels": [
        ("Polyphase CIC N = 5 by 8/4/2: 49 adds of 17 bit", "adder", times(49, adder(17))),
        ("Input routing of the first stage for the 2- and 4-channel modes, 24 x 12 bit", "multiplexer",
         times(24, mux(2, 12))),
        ("CIC integrators at 156.25 MHz, pruned 80/72/64/56/48 bit, 4 channels", "adder", times(4, adder(320))),
        ("CIC combs, one time-shared 48-bit subtractor", "adder, lump", add(adder(48), lump(60, 40))),
        ("Programmable scaling, 24 bits in 4-bit steps, 4 channels", "multiplexer", times(4, mux(16, 24))),
        ("Compensation FIR, time-shared over the channels", "DSP", dsp(3)),
        ("FIR data and coefficients, 1,024 x 36 bit", "memory", bram(1024, 36)),
        ("FIR control", "lump", lump(150, 150)),
        ("Rounding to 16 or 24 bits", "lump", lump(40, 64)),
        ("Output FIFO, 512 x 64 bit", "memory", bram(512, 64)),
        ("Sample counter, 48 bit", "adder", adder(48)),
    ],
    "DAC output stage (S models)": [
        ("Source selection, 8 x 16 bit", "multiplexer", mux(8, 16)),
        ("CIC interpolator N = 3 to 156.25 MSa/s: integrators 40 bit, combs 24 bit", "adder, lump",
         add(times(3, adder(40)), times(3, adder(24)), lump(40, 40))),
        ("Scale and offset", "DSP, register", add(dsp(1), reg(32))),
        ("Magnitude and phase by a time-shared CORDIC", "adder, lump", add(times(3, adder(24)), lump(40, 40))),
        ("IF modulator: accumulator, quarter-wave table, two products", "adder, memory, DSP",
         add(adder(48), bram(1024, 36), mux(2, 10), mux(2, 36), dsp(2), adder(18))),
        ("Sum with the generator's DDS, saturation", "adder, lump", add(adder(16), lump(16, 0))),
        ("DAC data register, 14 bit", "register", reg(14)),
        ("Control", "lump", lump(40, 40)),
    ],
    "AUX OUT sigma-delta modulator": [
        ("Second-order modulator, 2 x 24-bit integrators", "adder, lump", add(times(2, adder(24)), lump(10, 10))),
    ],
    "Stream formatter to the DMA": [
        ("Arbiter and header insertion, 8:1 of 64 bit", "multiplexer, lump", add(mux(8, 64), lump(80, 80))),
        ("Header fields", "register", reg(128)),
        ("Overflow counters, 8 x 32 bit", "adder", times(8, adder(32))),
        ("Elastic FIFO, 1,024 x 64 bit", "memory", bram(1024, 64)),
        ("Host registers, 16 x 32 bit, with read-back", "register, multiplexer", add(reg(512), mux(16, 32))),
        ("Control", "lump", lump(60, 60)),
    ],
    "Capture into the scope part's record memory": [
        ("Source selection into the record path, 2:1 of 128 bit", "multiplexer", mux(2, 128)),
    ],
    "DDR3 capture and elastic buffer logic (dedicated image)": [
        ("Write and read addresses, 2 x 32 bit", "adder", times(2, adder(32))),
        ("Burst FIFOs, 2 x 512 x 128 bit", "memory", times(2, bram(512, 128))),
        ("Source selection, 4:1 of 128 bit", "multiplexer", mux(4, 128)),
        ("Control", "lump", lump(100, 100)),
    ],
}


def raw(name):
    return add(*[item[2] for item in BLOCKS[name]])


def round_up(v, step=50):
    return int(ceil(v / step) * step)


def allowed(part):
    lut, ff, d, b = part
    return (round_up(K_ALLOW * lut), round_up(K_ALLOW * ff), d, b)


NCO = raw("NCO, eight phases per clock (one DDC)")
B = {
    "narrowband DDC": allowed(add(NCO, raw("Mixer with the 8:1 sum in the DSP cascade (narrowband DDC)"),
                                  raw("Narrowband decimator: CIC N = 5 at 156.25 MHz, R = 16-4096, FIR 48 taps / 2 "
                                      "(one DDC)"))),
    "wideband DDC": allowed(add(NCO, dsp(16),
                                raw("Wideband decimator: polyphase CIC N = 5 by 8, FIR 48 taps / 2, half-band "
                                    "(one DDC)"))),
    "hi-res, four channels": allowed(raw("High-resolution digitizer, four channels")),
    "DAC output stage": allowed(raw("DAC output stage (S models)")),
    "AUX OUT sigma-delta": allowed(raw("AUX OUT sigma-delta modulator")),
    "stream formatter": allowed(raw("Stream formatter to the DMA")),
    "capture into the scope's memory": allowed(raw("Capture into the scope part's record memory")),
    "DDR3 capture logic": allowed(raw("DDR3 capture and elastic buffer logic (dedicated image)")),
}

POINTS = {
    "S1: scope + 2 narrowband DDCs + DAC output": (
        SCOPE_PART, [("narrowband DDC", 2), ("DAC output stage", 1), ("stream formatter", 1),
                     ("capture into the scope's memory", 1)]),
    "S2: scope + hi-res digitizer, four channels": (
        SCOPE_PART, [("hi-res, four channels", 1), ("stream formatter", 1), ("capture into the scope's memory", 1)]),
    "S3: scope + 1 narrowband DDC + hi-res + DAC output": (
        SCOPE_PART, [("narrowband DDC", 1), ("hi-res, four channels", 1), ("DAC output stage", 1),
                     ("stream formatter", 1), ("capture into the scope's memory", 1)]),
    "D1: 2 narrowband DDCs + hi-res + DAC output + DDR3": (
        add(INFRASTRUCTURE, DDS, DDR3_X16),
        [("narrowband DDC", 2), ("hi-res, four channels", 1), ("DAC output stage", 1), ("AUX OUT sigma-delta", 1),
         ("stream formatter", 1), ("DDR3 capture logic", 1)]),
    "D2: 4 narrowband DDCs + DAC output": (
        add(INFRASTRUCTURE, DDS),
        [("narrowband DDC", 4), ("DAC output stage", 1), ("AUX OUT sigma-delta", 1), ("stream formatter", 1)]),
    "D3: DDC receiver, saving to DDR3 or streaming": (
        add(INFRASTRUCTURE, DDR3_X16), [("wideband DDC", 1), ("stream formatter", 1), ("DDR3 capture logic", 1)]),
    "D4: time tagger + 2 narrowband DDCs + hi-res": (
        add(INFRASTRUCTURE, TAGGER), [("narrowband DDC", 2), ("hi-res, four channels", 1), ("stream formatter", 1)]),
}


def total(base, items):
    return add(base, *[times(n, B[k]) for k, n in items])


def verdict(p):
    m = max(p)
    return "fits" if m < 80 else ("tight" if m <= 100 * LIMIT else "over the limit")


def fmt(v):
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"


def main():
    for name, items in BLOCKS.items():
        print(f"\n{name}")
        print("| Item | Rule | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
        print("|---|---|---|---|---|---|")
        for desc, rule, part in items:
            print(f"| {desc} | {rule} | " + " | ".join(fmt(v) for v in part) + " |")
        print("| Sum of the items | | " + " | ".join(fmt(v) for v in raw(name)) + " |")
    print("\nBlock figures (items x 1.5 for LUTs and FFs, rounded up to 50):")
    print("| Block | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
    print("|---|---|---|---|---|")
    for k, v in B.items():
        print(f"| {k} | " + " | ".join(fmt(x) for x in v) + " |")
    keys = list(DEVICE)
    print("\n| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |")
    print("|---|---|---|---|---|---|")
    pct = {}
    for name, (base, items) in POINTS.items():
        t = np.array(total(base, items), dtype=float)
        t[3] = ceil(t[3])
        p = 100 * t / np.array([DEVICE[k] for k in keys])
        pct[name] = p
        print(f"| {name} | " + " | ".join(f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4)) + f" | {verdict(p)} |")
    draw(pct)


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


def draw(pct):
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.6
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    x = np.arange(4)
    n = len(pct)
    w = 0.8 / n
    colors = [COLORS["primary"], COLORS["purple_accent"], COLORS["cool_accent"], COLORS["warm_accent"],
              COLORS["teal_accent"], COLORS["brown_accent"], COLORS["neutral"]]
    for j, (name, p) in enumerate(pct.items()):
        ax.bar(x + (j - (n - 1) / 2) * w, p, width=w, color=colors[j], label=name.split(":")[0])
    ax.axhline(100 * LIMIT, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax.axhline(100, color=COLORS["text"], linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(["LUTs", "Flip-flops", "DSP48E1", "BRAM36"])
    ax.set_ylabel("Share of the XC7Z015 (%)")
    ax.set_ylim(0, 110)
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0, ncol=2)
    notes = ["S: beside the scope part; D: dedicated image", "S1: 2 narrowband DDCs, DAC output",
             "S2: hi-res digitizer, four channels", "S3: 1 DDC, hi-res, DAC output",
             "D1: 2 DDCs, hi-res, DAC, DDR3", "D2: 4 DDCs, DAC output", "D3: DDC receiver, DDR3 or stream",
             "D4: time tagger, 2 DDCs, hi-res", "Dashed: 85 % practical limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
