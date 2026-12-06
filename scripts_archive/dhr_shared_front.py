"""Why not give every DDC the wideband front? Per-DDC first stages of first, second and fifth order against one shared
wideband front with cheap narrowband back ends behind it (a two-stage DDC), counted with the rules of dhr_budget.py
(Eqs. 16-19 of DDC_and_hires_implementation_plan.md) and placed in the lock-in image of its Section 6.4; the numbers of
its Section 6.6 (Eqs. 30-32) and Figure 60.

- Narrowband DDC as in the plan: 8-phase NCO, 16 products summed in the DSP cascade (a first-order boxcar of 8), CIC,
  FIR.
- Fifth order per DDC: the same, with the wideband grade's polyphase CIC by 8, three (1 + z^-1)^5 stages with / 2,
  7 adds per output, in place of the cascade sum.
- Second order per DDC: the same, with three (1 + z^-1)^2 stages with / 2, 2 adds per output, which equal a boxcar of
  8 squared; also with 2:1 routing at its tap inputs for the two- and four-channel modes.
- Shared front for one input: 8-phase NCO, 16 products, polyphase CIC by 8, half-band to 78.125 MSa/s complex, as the
  spectrum-analyser plan counts it; behind it back ends that each take one complex sample every second clock: a
  one-phase NCO, a complex mixer on 2 time-shared DSP slices, the CIC from 78.125 MSa/s, the time-shared FIR, output
  FIFO.
- Shared front for every channel mode: the same 98 adders serve one input in 8 lanes, two inputs in 4 lanes or four
  inputs in 2 lanes, with 2:1 routing at the tap inputs of the first two stages, and no half-band; one complex
  stream per input at 156.25 MSa/s; each back end picks its input and mixes one complex sample per clock (4 DSP).
- Shared real front at 0 Hz for every channel mode: the digitizer's polyphase CIC on the real samples, no NCO, no
  mixer; each back end picks its input and mixes the real stream with its own complex NCO (2 DSP).
Each lock-in image also carries the infrastructure, the generator's DDS, the DAC output stage, the AUX OUT modulator,
the stream formatter and the basic preview scope (preview_scope_budget.py). Nothing here is a synthesis result.
"""

import sys
from math import ceil
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as d  # noqa: E402

DEVICE = {"LUT": 46200, "FF": 92400, "DSP": 160, "BRAM36": 95}
F_CLK = 156.25e6
F_ADC = 1.25e9
NB_DECIMATOR = "Narrowband decimator: CIC N = 5 at 156.25 MHz, R = 16-4096, FIR 48 taps / 2 (one DDC)"
PREVIEW = (1750, 1600, 0, 5.5)  # preview_scope_budget.py, 16 k samples
HIRES_DSP = (1550, 1150, 64, 2)  # dhr_merge_options.py: digitizer adders and integrators in DSP slices


def backend_items_78():
    """Back end behind the one-input front, one complex sample every second clock."""
    return [
        ("NCO, one phase per two clocks: 48-bit accumulator", d.adder(48)),
        ("NCO folding: address complement and sine/cosine swap", d.add(d.mux(2, 10), d.mux(2, 36))),
        ("NCO table, 1,024 x 18 bit, sine and cosine from the two ports", d.bram(1024, 18)),
        ("Complex mixer: 4 real products per sample at 0.5 sample per clock, 2 adds",
         d.add(d.dsp(2), d.times(2, d.adder(24)))),
        ("CIC integrators from 78 MSa/s, pruned 79/71/63/55/47 bit, I and Q", d.times(2, d.adder(315))),
        ("CIC combs, time-shared 52-bit subtractor each, control", d.add(d.times(2, d.adder(52)), d.lump(40, 20))),
        ("Programmable scaling, I and Q", d.times(2, d.mux(16, 24))),
        ("Compensation FIR, time-shared, memory and control", d.add(d.dsp(2), d.bram(512, 36), d.lump(120, 120))),
        ("Rounding, output FIFO 512 x 64 bit, 48-bit sample counter",
         d.add(d.lump(40, 64), d.bram(512, 64), d.adder(48))),
        ("Control", d.lump(30, 30)),
    ]


def backend_items_156():
    """Back end behind the every-mode front, one complex sample per clock from the input it picks."""
    return [
        ("Input selection, 4:1 of 48 bit (I and Q of up to four inputs)", d.mux(4, 48)),
        ("NCO, one phase per clock: 48-bit accumulator", d.adder(48)),
        ("NCO folding: address complement and sine/cosine swap", d.add(d.mux(2, 10), d.mux(2, 36))),
        ("NCO table, 1,024 x 18 bit, sine and cosine from the two ports", d.bram(1024, 18)),
        ("Complex mixer: 4 real products per clock, 2 adds", d.add(d.dsp(4), d.times(2, d.adder(24)))),
        ("CIC, scaling, FIR, FIFO and counter of the plan's narrowband DDC", d.raw(NB_DECIMATOR)),
        ("Control", d.lump(30, 30)),
    ]


def front_items_every_mode():
    return [
        ("NCO, eight phases per clock, lane offsets set by the host for each mode",
         d.raw("NCO, eight phases per clock (one DDC)")),
        ("Mixer, 16 products", d.dsp(16)),
        ("Polyphase CIC by 8: 49 adds of 24 bit, I and Q", d.times(98, d.adder(24))),
        ("Rounding between the stages", d.lump(50, 0)),
        ("Routing at the 24 tap inputs of stage 1, I and Q, 2:1 of 24 bit", d.times(48, d.mux(2, 24))),
        ("Routing at the 12 tap inputs of stage 2, I and Q, 2:1 of 24 bit", d.times(24, d.mux(2, 24))),
        ("Two more clocks of history for the 2-lane inputs", d.reg(8 * 2 * 24)),
        ("Output selection: stage 3, 2 or 1 per input, 3:1 and 2:1 of 48 bit", d.add(d.mux(3, 48), d.mux(2, 48))),
        ("Control", d.lump(30, 30)),
    ]


def front_items_real():
    """Every-mode front on the real samples, oscillator at 0 Hz: the digitizer's polyphase CIC with full routing."""
    return [
        ("Polyphase CIC by 8 on real samples: 49 adds of 17 bit, as the digitizer", d.times(49, d.adder(17))),
        ("Rounding between the stages", d.lump(25, 0)),
        ("Routing at the 24 tap inputs of stage 1, 2:1 of 12 bit", d.times(24, d.mux(2, 12))),
        ("Routing at the 12 tap inputs of stage 2, 2:1 of 17 bit", d.times(12, d.mux(2, 17))),
        ("Two more clocks of history for the 2-lane inputs", d.reg(8 * 12)),
        ("Output selection: stage 3, 2 or 1 per input, 3:1 and 2:1 of 24 bit", d.add(d.mux(3, 24), d.mux(2, 24))),
        ("Control", d.lump(30, 30)),
    ]


def backend_items_real():
    """Back end behind the real front: picks its input, real x complex mixer, one sample per clock."""
    return [
        ("Input selection, 4:1 of 24 bit", d.mux(4, 24)),
        ("NCO, one phase per clock: 48-bit accumulator", d.adder(48)),
        ("NCO folding: address complement and sine/cosine swap", d.add(d.mux(2, 10), d.mux(2, 36))),
        ("NCO table, 1,024 x 18 bit, sine and cosine from the two ports", d.bram(1024, 18)),
        ("Mixer: 2 real products per clock", d.dsp(2)),
        ("CIC, scaling, FIR, FIFO and counter of the plan's narrowband DDC", d.raw(NB_DECIMATOR)),
        ("Control", d.lump(30, 30)),
    ]


def total(items):
    return d.add(*[p for _, p in items])


def blocks():
    """Block figures (LUT, FF, DSP, BRAM36) after the allowance of Eq. (19)."""
    nco = d.raw("NCO, eight phases per clock (one DDC)")
    raw_every = total(front_items_every_mode())
    raw_real = total(front_items_real())
    return {
        "narrowband DDC": d.B["narrowband DDC"],
        # per-DDC first stages: drop the cascade's alignment delay lines (7 x 48 = 336 raw LUT), add the polyphase adds
        "DDC, fifth-order first stage": d.allowed(d.add(nco, d.dsp(16), d.raw(NB_DECIMATOR), d.times(98, d.adder(24)),
                                                        d.lump(50, 0))),
        "DDC, second-order first stage": d.allowed(d.add(nco, d.dsp(16), d.raw(NB_DECIMATOR),
                                                         d.times(28, d.adder(24)), d.lump(30, 0))),
        # the same with 2:1 routing at the tap inputs of its first two stages (12 + 6 per path); the cascade sum of the
        # plan needs none, since a plain sum does not depend on the order of the lanes
        "DDC, second-order first stage, every mode": d.allowed(d.add(nco, d.dsp(16), d.raw(NB_DECIMATOR),
                                                                     d.times(28, d.adder(24)), d.lump(30, 0),
                                                                     d.times(36, d.mux(2, 24)))),
        "front, one input": d.allowed(d.add(nco, d.dsp(16), d.times(98, d.adder(24)), d.lump(50, 0),
                                            d.times(2, d.srl(48, 32)), d.lump(100, 100), d.reg(12 * 18),
                                            d.lump(0, 100), d.dsp(12))),
        "front, one input, adds in DSP": (1250, 1850, 77, 4),  # dhr_merge_options.py, half-band
        "back end at 78 MSa/s": d.allowed(total(backend_items_78())),
        "front, every mode": d.allowed(raw_every),
        "front, every mode, adds in DSP": d.add(d.allowed(tuple(a - b for a, b in
                                                                zip(raw_every, d.times(98, d.adder(24))))),
                                                d.dsp(49)),
        "back end at 156 MSa/s": d.allowed(total(backend_items_156())),
        "real front": d.allowed(raw_real),
        "real front, adds in DSP": d.add(d.allowed(tuple(a - b for a, b in zip(raw_real, d.times(49, d.adder(17))))),
                                         d.dsp(25)),
        "back end, real front": d.allowed(total(backend_items_real())),
    }


def lockin_base():
    """Everything of the lock-in image except its DDCs."""
    return d.add(d.INFRASTRUCTURE, d.DDS, d.B["DAC output stage"], d.B["AUX OUT sigma-delta"], d.B["stream formatter"],
                 PREVIEW)


def lockin_images(bl=None):
    """DDC parts of the lock-in image variants (a)-(i)."""
    bl = bl or blocks()
    return {
        "(a) 4 narrowband DDCs (plan)": d.times(4, bl["narrowband DDC"]),
        "(b) 4 DDCs, a fifth-order first stage each": d.times(4, bl["DDC, fifth-order first stage"]),
        "(c) 4 DDCs, a second-order first stage each, one-channel mode only":
            d.times(4, bl["DDC, second-order first stage"]),
        "(c') the same, with routing for every channel mode":
            d.times(4, bl["DDC, second-order first stage, every mode"]),
        "(d) 1 shared front, one input + 4 back ends": d.add(bl["front, one input"],
                                                             d.times(4, bl["back end at 78 MSa/s"])),
        "(e) the same, front adds in DSP slices": d.add(bl["front, one input, adds in DSP"],
                                                        d.times(4, bl["back end at 78 MSa/s"])),
        "(f) 1 shared front, every channel mode + 4 back ends": d.add(bl["front, every mode"],
                                                                      d.times(4, bl["back end at 156 MSa/s"])),
        "(g) the same, front adds in DSP slices": d.add(bl["front, every mode, adds in DSP"],
                                                       d.times(4, bl["back end at 156 MSa/s"])),
        "(h) 1 shared real front at 0 Hz, every channel mode + 4 back ends":
            d.add(bl["real front"], d.times(4, bl["back end, real front"])),
        "(i) the same, front adds in DSP slices": d.add(bl["real front, adds in DSP"],
                                                        d.times(4, bl["back end, real front"])),
    }


def pct(t):
    return [100 * t[i] / DEVICE[k] if k != "BRAM36" else 100 * ceil(t[i]) / DEVICE[k] for i, k in enumerate(DEVICE)]


def verdict(p):
    return "fits" if max(p) < 80 else ("tight" if max(p) <= 85 else "over the limit")


def h_boxcar(f, p, f_s):
    """Boxcar of p samples at the channel rate f_s, response at offset f from the oscillator."""
    return abs(np.sin(np.pi * p * f / f_s) / (p * np.sin(np.pi * f / f_s)))


def main():
    print("Back end behind the one-input front (raw):")
    for n, p in backend_items_78():
        print(f"  {n}: {p[0]}, {p[1]}, {p[2]}, {p[3]}")
    print("\nEvery-mode front (raw):")
    for n, p in front_items_every_mode():
        print(f"  {n}: {p[0]}, {p[1]}, {p[2]}, {p[3]}")
    print("\nReal front at 0 Hz (raw):")
    for n, p in front_items_real():
        print(f"  {n}: {p[0]}, {p[1]}, {p[2]}, {p[3]}")
    bl = blocks()
    print("\nBlock figures (LUT, FF, DSP, BRAM36):")
    for k, v in bl.items():
        print(f"  {k}: {v}")
    nb = bl["narrowband DDC"]
    for k in ("DDC, second-order first stage", "DDC, second-order first stage, every mode",
              "DDC, fifth-order first stage"):
        print(f"  {k}: +{bl[k][0] - nb[0]} LUT against the narrowband DDC")

    base = lockin_base()
    print(f"\nLock-in image without its DDCs: {base}")
    print("| Design | DDC part: LUTs, DSP, BRAM36 | Image: LUTs | DSP48E1 | BRAM36 | Verdict |")
    print("|---|---|---|---|---|---|")
    images = lockin_images(bl)
    totals = {}
    for name, c in images.items():
        t = d.add(base, c)
        totals[name] = t
        p = pct(t)
        print(f"| {name} | {c[0]:,.0f}, {c[2]:.0f}, {c[3]:g} | {t[0]:,.0f} ({p[0]:.0f} %) | {t[2]:.0f} ({p[2]:.0f} %) | "
              f"{ceil(t[3])} ({p[3]:.0f} %) | {verdict(p)} |")
    mixed = d.add(base, bl["real front"], d.times(3, bl["back end, real front"]), nb)
    p = pct(mixed)
    print(f"Real front + 3 back ends + 1 narrowband DDC: {mixed[0]:,.0f} LUT ({p[0]:.1f} %), {mixed[2]:.0f} DSP "
          f"({p[2]:.0f} %), {ceil(mixed[3])} BRAM36 ({p[3]:.0f} %) -> {verdict(p)}")

    # the DDC + digitizer image of preview_scope_budget.py, with the two DDCs as back ends on the digitizer's own
    # polyphase CIC (the real front), instead of two narrowband DDCs
    rest = d.add(d.INFRASTRUCTURE, d.DDS, d.DDR3_X16, d.B["DAC output stage"], d.B["AUX OUT sigma-delta"],
                 d.B["stream formatter"], d.B["DDR3 capture logic"], PREVIEW)
    together = {
        "DDC + digitizer image, 2 narrowband DDCs (Section 6.4)": d.add(rest, d.times(2, nb),
                                                                        d.B["hi-res, four channels"]),
        "  2 narrowband DDCs, digitizer adders in DSP slices": d.add(rest, d.times(2, nb), HIRES_DSP),
        "DDC + digitizer image, 2 back ends on the digitizer's CIC": d.add(rest, d.times(2, bl["back end, real front"]),
                                                                         d.B["hi-res, four channels"]),
        "  2 back ends, digitizer adders in DSP slices": d.add(rest, d.times(2, bl["back end, real front"]), HIRES_DSP),
    }
    print("\nDDC + digitizer image with the preview scope:")
    for name, t in together.items():
        p = pct(t)
        print(f"  {name}: {t[0]:,.0f} LUT ({p[0]:.0f} %), {t[2]:.0f} DSP ({p[2]:.0f} %), {ceil(t[3])} BRAM36 "
              f"({p[3]:.0f} %) -> {verdict(p)}")

    print("\nAlias rejection at the band edge, one-channel mode (dB); CIC stage of Eq. (5):")
    cic = 5 * 20 * np.log10(abs(np.sin(0.8 * np.pi) / (0.8 * np.pi)))
    print(f"  CIC stage: {cic:.1f}")
    for f_out in (19.07e3, 76.3e3, 305e3, 1.221e6, 4.883e6):
        h = 20 * np.log10(h_boxcar(F_CLK - 0.4 * f_out, 8, F_ADC))
        print(f"  f_out = {f_out / 1e3:8.1f} kSa/s: first stage of order 1: {h:6.1f}, order 2: {2 * h:6.1f}, "
              f"order 5: {5 * h:6.1f} -> with the CIC: {max(h, cic):6.1f}, {max(2 * h, cic):6.1f}, {max(5 * h, cic):6.1f}")
    target = 10 ** (cic / 20)
    delta = target * F_CLK * 8 * np.sin(np.pi / 8) / np.pi
    print(f"  first order reaches the CIC's {cic:.1f} dB up to f_out = {delta / 0.4 / 1e3:.0f} kSa/s "
          f"(delta = {delta / 1e3:.1f} kHz, |H| = {target:.2e})")
    print(f"  at 31.25 MHz: order 1 {20 * np.log10(h_boxcar(F_CLK - 31.25e6, 8, F_ADC)):.1f} dB, order 5 "
          f"{100 * np.log10(h_boxcar(F_CLK - 31.25e6, 8, F_ADC)):.1f} dB")

    print("\nShared front: rejection of the alias of a back-end channel's band edge, against the channel's offset nu "
          "from the front's oscillator (dB), fifth order, widest back end (4.88 MSa/s):")
    for m, p in ((1, 8), (2, 4), (4, 2)):
        f_s = F_ADC / m
        row = []
        for nu in (0.0, 15e6, 25e6, 29.3e6, 31.25e6):
            edge = nu + 0.4 * 4.883e6
            row.append(f"{nu / 1e6:5.2f} MHz: {5 * 20 * np.log10(h_boxcar(F_CLK - edge, p, f_s)):6.1f}")
        # largest offset with at least 62 dB
        nus = np.linspace(0, 40e6, 40001)
        rej = np.array([5 * 20 * np.log10(h_boxcar(F_CLK - (n + 0.4 * 4.883e6), p, f_s)) for n in nus])
        nu62 = nus[rej <= -62.0].max()
        print(f"  {m}-channel mode (P = {p}): " + "; ".join(row) + f"; >= 62 dB up to nu = {nu62 / 1e6:.1f} MHz")
    draw(totals)


def draw(totals):
    """Figure 60 of DDC_and_hires_implementation_plan.md: LUT and DSP shares of the lock-in image variants."""
    import matplotlib.pyplot as plt

    colors = {"primary": "#385C9E", "warm": "#9E403D", "annotation": "#767676", "text": "#272727"}
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "axes.edgecolor": "#000000",
        "axes.labelcolor": colors["text"], "text.color": colors["text"], "xtick.color": "#000000",
        "ytick.color": "#000000", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": 8.0, "axes.labelsize": 8.0, "xtick.labelsize": 8.0, "ytick.labelsize": 8.0, "legend.fontsize": 8.0,
        "axes.linewidth": 0.8, "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white",
        "savefig.bbox": "tight"})
    short = {
        "(a)": "(a) 4 narrowband DDCs, the plan",
        "(b)": "(b) fifth order in each DDC",
        "(c)": "(c) second order in each DDC, 1-ch. mode",
        "(c')": "(c') the same, every channel mode",
        "(d)": "(d) shared front, one input",
        "(e)": "(e) the same, adds in DSP",
        "(f)": "(f) shared front, every mode",
        "(g)": "(g) the same, adds in DSP",
        "(h)": "(h) shared real front at 0 Hz",
        "(i)": "(i) the same, adds in DSP",
    }
    names = [short[k.split()[0]] for k in totals]
    lut = np.array([100 * t[0] / DEVICE["LUT"] for t in totals.values()])
    dsp = np.array([100 * t[2] / DEVICE["DSP"] for t in totals.values()])
    width, height, panel = 4.2, 3.6, 2.0
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    y = np.arange(len(names))[::-1]
    h = 0.36
    ax.barh(y + h / 2, lut, height=h, color=colors["primary"], label="LUTs")
    ax.barh(y - h / 2, dsp, height=h, color=colors["warm"], label="DSP48E1 slices")
    for v, ls in ((80, ":"), (85, (0, (5, 2))), (100, "-")):
        ax.axvline(v, color=colors["annotation"] if v < 100 else colors["text"], linewidth=0.8, linestyle=ls)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlim(0, 110)
    ax.set_xlabel("Share of the XC7Z015 (%)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["Lock-in image with DDS, DAC", "output, AUX OUT, formatter", "and the basic preview scope",
             "Dotted: 80 %; dashed: 85 %,", "the practical limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_shared_front"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
