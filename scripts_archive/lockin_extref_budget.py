"""Resource budget of the external-reference lock-in on the DHO's XC7Z015 (Lockin_extref_implementation_plan.md,
Section 6, and its Figure 21).

The counting rules, the allowance and the shared blocks are imported from dhr_budget.py (Eqs. 16-19 of
DDC_and_hires_implementation_plan.md): n LUTs and n flip-flops for an n-bit adder, counter or accumulator; n LUTs and
one flip-flop for an n-bit comparator; w * ceil(m/4) LUTs for an m:1 multiplexer of w bits (m <= 16, more above);
w LUTs for a delay line up to 32 deep; one DSP48E1 per product up to 25 x 18; the fewest RAMB36 for a memory; a stated
lump for control. LUTs and flip-flops of each block are multiplied by 1.5 and rounded up to 50; DSP slices and block
RAM are not. The preview scope is the 16 k-sample one of preview_scope_budget.py. Nothing here is a synthesis result.

Two front ends are counted for the same lock-in core:
  A. two narrowband chains in the two-channel mode, four samples per clock and channel, sharing one NCO for n = 1
     (a harmonic n >= 2 adds a second accumulator, counted in the note's Section 6 text): the mixers
     sum their four products along the DSP cascade, then the DDC plan's narrowband decimator (its Section 2);
  B. the DDC plan's real front at 0 Hz with one back end per channel (its Section 6.6, variant h, from
     dhr_shared_front.py): the digitizer's polyphase CIC brings every channel to 156.25 MSa/s without a mixer, and each
     back end mixes with its own NCO and decimates.
The core: two iterative CORDICs take the reference's angle and rotate the signal; a time-shared filter of first-order
stages makes the time constant; acquisition, frequency tracking (FLL, or PLL), output and registers. The moves of the
DDC plan's Section 6.3 are counted as a second case: CIC integrators in DSP slices (Eq. 22 there), the real front's
additions in DSP slices, and the rotation by a sine table instead of the second CORDIC.

Usage: python lockin_extref_budget.py
"""

import sys
from math import ceil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as dhr  # noqa: E402
import dhr_shared_front as sf  # noqa: E402
import preview_scope_budget as pvs  # noqa: E402

add, times, adder, comparator, mux, reg, srl, dsp, bram, lump = (dhr.add, dhr.times, dhr.adder, dhr.comparator,
                                                               dhr.mux, dhr.reg, dhr.srl, dhr.dsp, dhr.bram, dhr.lump)
allowed = dhr.allowed
DEVICE = dhr.DEVICE
COLORS = dhr.COLORS


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cordic_items(name):
    return [
        (f"{name}: x and y adders of 30 bit, angle adder of 32 bit", add(times(2, adder(30)), adder(32))),
        (f"{name}: shifters of 30 bit by 0-27 places", times(2, mux(28, 30))),
        (f"{name}: angle table 28 x 32 bit, quadrant pre-rotation, registers, iteration control",
         add(lump(32, 0), lump(60, 30), reg(92), lump(40, 40))),
    ]


def nco_items(lanes, label):
    copies = max(1, lanes // 2)
    return [
        (f"{label}: phase accumulator of 48 bit with its step register", add(adder(48), reg(48))),
        (f"{label}: phase offsets of samples 1-{lanes - 1}, loaded by the host", reg(48 * (lanes - 1))),
        (f"{label}: per-sample phase, top 16 bits", times(lanes - 1, adder(16))),
        (f"{label}: quarter-wave folding, address complement and sine/cosine swap",
         add(times(lanes, mux(2, 10)), times(lanes, mux(2, 36)))),
        (f"{label}: signs to the DSP slices, control", add(lump(2 * lanes, 2 * lanes), lump(30, 30))),
        (f"{label}: tables, {copies} dual-port cop{'y' if copies == 1 else 'ies'} of 1,024 x 36 bit",
         times(copies, bram(1024, 36))),
    ]


NCO4 = "Front A: NCO for four samples per clock, shared by both mixers"
MIX2 = "Front A: mixers for signal and reference"
HARM = "Front A: harmonic demodulator, two-channel mode (a second n on the same signal)"
NCO2 = "Front A: NCO for two samples per clock (four-channel mode)"
MIX4 = "Front A: mixers, four-channel mode, three signals and the reference"
CORE_NAME = "Lock-in core"

BLOCKS = {
    NCO4: nco_items(4, "NCO"),
    MIX2: [
        ("Signal mixer: 8 products, summed four at a time along the DSP cascade", dsp(8)),
        ("Reference mixer: the same, with the same sine and cosine", dsp(8)),
        ("Systolic alignment, 3 delays of 48 bit per mixer", times(6, srl(48, 3))),
    ],
    CORE_NAME: (
        cordic_items("Vectoring CORDIC on R")
        + [("Stagger correction, phase offset, harmonic multiple n x theta_r (32 x 10 bit)",
            add(times(2, adder(32)), dsp(2), reg(64)))]
        + cordic_items("Rotation CORDIC on S")
        + [
            ("Delay of S while R's angle is computed, 2 samples x 60 bit", srl(60, 2)),
            ("Gain to volts or division by the mean |R| (time-shared product), mean of |R|",
             add(dsp(2), lump(30, 30), adder(48))),
            ("Time-constant filter: 1-8 first-order stages on X and Y, time-shared: difference, product, state, "
             "sequencing", add(adder(48), dsp(4), lump(64, 0), reg(32), lump(60, 60))),
            ("Output: rate divider, rounding to 16 or 32 bit, FIFO of 512 x 64 bit, 48-bit sample counter",
             add(adder(24), lump(20, 20), lump(40, 64), bram(512, 64), adder(48))),
            ("Low-frequency extension: a second CIC and half-band, time-shared over the four streams",
             add(adder(64), lump(48, 0), lump(60, 60), mux(16, 24), dsp(1), bram(512, 36))),
            ("Reference acquisition: crossings with hysteresis on 4 samples, gate of 2^g clocks, step by shifting",
             add(times(8, comparator(12)), lump(20, 10), times(2, adder(32)), reg(32), mux(8, 48))),
            ("Frequency tracking: rotation of R per sample, its mean, step update; the PLL's proportional and "
             "integral path", add(adder(32), adder(40), times(2, adder(48)), dsp(2), lump(60, 60))),
            ("Lock indicator: |R| and the frequency within range", add(times(2, comparator(32)), lump(20, 20))),
            ("Host registers, 24 x 32 bit, with read-back", add(reg(768), mux(24, 32))),
            ("Control", lump(100, 100)),
        ]
    ),
    HARM: (
        nco_items(4, "NCO at n f0")
        + [("Mixer: 8 products along the cascade, alignment", add(dsp(8), times(3, srl(48, 3))))]
        + cordic_items("Rotation CORDIC")
    ),
    NCO2: nco_items(2, "NCO"),
    MIX4: [
        ("Four mixers of 4 products each, summed two at a time along the cascade", dsp(16)),
        ("Systolic alignment, 1 delay of 48 bit per mixer", times(4, srl(48, 1))),
    ],
}


def raw(name):
    return add(*[p for _, p in BLOCKS[name]])


DEC = dhr.raw("Narrowband decimator: CIC N = 5 at 156.25 MHz, R = 16-4096, FIR 48 taps / 2 (one DDC)")
INTEG = times(2, adder(340))                       # the decimator's CIC integrators, I and Q
DEC_DSP = add(sub(DEC, INTEG), dsp(20))            # integrators in DSP slices (DDC plan Eq. 22)
CORDIC_ROT = add(*[p for _, p in cordic_items("x")])
ROT_TABLE = add(bram(4096, 18), dsp(3), adder(32), lump(60, 60), reg(64))   # quarter-wave table, correction, product
PREVIEW = allowed(add(*[p for _, p in pvs.preview_items(2048)]))
SFB = sf.blocks()
BACKEND_RAW = sf.total(sf.backend_items_real())
BACKEND_DSP = add(sub(BACKEND_RAW, INTEG), dsp(20))
CORE = allowed(raw(CORE_NAME))
CORE_MOVED = allowed(add(*[p for d, p in BLOCKS[CORE_NAME] if not d.startswith("Rotation CORDIC")], ROT_TABLE))
HARM_A_MOVED = allowed(add(*[p for d, p in BLOCKS[HARM] if not d.startswith("Rotation CORDIC")], ROT_TABLE, DEC_DSP))

FRONTS = {
    "A": {"2ch": allowed(add(raw(NCO4), raw(MIX2), times(2, DEC))),
          "4ch": allowed(add(raw(NCO2), raw(MIX4), times(4, DEC))),
          "harmonic": allowed(add(raw(HARM), DEC))},
    "B": {"2ch": add(SFB["real front"], times(2, SFB["back end, real front"])),
          "4ch": add(SFB["real front"], times(4, SFB["back end, real front"])),
          "harmonic": add(SFB["back end, real front"], allowed(CORDIC_ROT))},
}
FRONTS_MOVED = {
    "A": {"2ch": allowed(add(raw(NCO4), raw(MIX2), times(2, DEC_DSP))),
          "4ch": allowed(add(raw(NCO2), raw(MIX4), times(4, DEC_DSP))),
          "harmonic": HARM_A_MOVED},
    "B": {"2ch": add(SFB["real front, adds in DSP"], times(2, allowed(BACKEND_DSP))),
          "4ch": add(SFB["real front, adds in DSP"], times(4, allowed(BACKEND_DSP))),
          "harmonic": add(allowed(BACKEND_DSP), allowed(ROT_TABLE))},
}
OUTS = [dhr.B["DAC output stage"], dhr.B["AUX OUT sigma-delta"], dhr.B["stream formatter"]]
NAMES = {
    "L1": "L1: signal and reference, X on the DAC, Y on AUX OUT, streams",
    "L2": "L2: L1 with DDR3 capture",
    "L3": "L3: L1 with the generator's DDS",
    "L4": "L4: L1 with a second harmonic",
    "L5": "L5: four-channel mode, three signals and the reference",
    "S-L": "S-L: L1 beside the full scope part",
}


def points(front, moved=False):
    fr = (FRONTS_MOVED if moved else FRONTS)[front]
    core = CORE_MOVED if moved else CORE
    rot2 = allowed(times(2, ROT_TABLE if moved else CORDIC_ROT))
    base = add(dhr.INFRASTRUCTURE, PREVIEW)
    l1 = add(base, fr["2ch"], core, *OUTS)
    return {
        "L1": l1,
        "L2": add(l1, dhr.DDR3_X16, dhr.B["DDR3 capture logic"]),
        "L3": add(l1, dhr.DDS),
        "L4": add(l1, fr["harmonic"]),
        "L5": add(base, fr["4ch"], core, rot2, *OUTS),
        "S-L": add(dhr.SCOPE_PART, fr["2ch"], core, *OUTS, dhr.B["capture into the scope's memory"]),
    }


def pct(t):
    t = np.array(t, dtype=float)
    t[3] = ceil(t[3])
    return t, 100 * t / np.array([DEVICE[k] for k in DEVICE])


def fmt(v):
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"


def main():
    for name in BLOCKS:
        print(f"\n{name}")
        print("| Item | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
        print("|---|---|---|---|---|")
        for desc, part in BLOCKS[name]:
            print(f"| {desc} | " + " | ".join(fmt(v) for v in part) + " |")
        print("| Sum of the items | " + " | ".join(fmt(v) for v in raw(name)) + " |")
    print(f"\nnarrowband decimator (DDC plan), raw: {DEC}; with its integrators in DSP slices: {DEC_DSP}")
    print(f"back end behind the real front (dhr_shared_front.py), raw: {BACKEND_RAW}; integrators in DSP: {BACKEND_DSP}")
    print(f"rotation CORDIC, raw: {CORDIC_ROT}; rotation by table, raw: {ROT_TABLE}")
    print("\nBlock figures (items x 1.5 for LUTs and FFs, rounded up to 50):")
    print("| Block | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
    print("|---|---|---|---|---|")
    rows = {"lock-in core": CORE, "lock-in core, rotation by table": CORE_MOVED, "preview scope": PREVIEW,
            "real front at 0 Hz (dhr_shared_front.py)": SFB["real front"],
            "real front, additions in DSP slices": SFB["real front, adds in DSP"],
            "back end behind the real front": SFB["back end, real front"],
            "back end, integrators in DSP slices": allowed(BACKEND_DSP)}
    for f in ("A", "B"):
        for k, v in FRONTS[f].items():
            rows[f"front {f}, {k}"] = v
        for k, v in FRONTS_MOVED[f].items():
            rows[f"front {f}, {k}, with the moves"] = v
    for k, v in rows.items():
        print(f"| {k} | " + " | ".join(fmt(x) for x in v) + " |")
    shares = {}
    for f in ("A", "B"):
        for moved in (False, True):
            print(f"\nFront {f}, {'with the moves' if moved else 'as counted'}")
            print("| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |")
            print("|---|---|---|---|---|---|")
            for key, t in points(f, moved).items():
                t, p = pct(t)
                print(f"| {NAMES[key]} | " + " | ".join(f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4))
                      + f" | {dhr.verdict(p)} |")
                if f == "A" and not moved:
                    shares[NAMES[key]] = p
    # the moves as a dial (DDC plan Section 6.3): L5 with front B, the front's additions in DSP slices, the rotations by
    # table, and the integrators of only two of the four back ends in DSP slices
    base = add(dhr.INFRASTRUCTURE, PREVIEW)
    l5_dial = add(base, SFB["real front, adds in DSP"], times(2, allowed(BACKEND_DSP)),
                  times(2, SFB["back end, real front"]), CORE_MOVED, allowed(times(2, ROT_TABLE)), *OUTS)
    t, p = pct(l5_dial)
    print("\n| L5, front B, two of four back ends moved | " + " | ".join(f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4))
          + f" | {dhr.verdict(p)} |")
    draw(shares)


def draw(pct_points):
    dhr.configure_plot_style()
    width, height, panel = 4.2, 3.24, 2.6
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    x = np.arange(4)
    n = len(pct_points)
    w = 0.8 / n
    colors = [COLORS["primary"], COLORS["purple_accent"], COLORS["cool_accent"], COLORS["teal_accent"],
              COLORS["brown_accent"], COLORS["warm_accent"]]
    for j, (name, p) in enumerate(pct_points.items()):
        ax.bar(x + (j - (n - 1) / 2) * w, p, width=w, color=colors[j], label=name.split(":")[0])
    ax.axhline(80, color=COLORS["annotation"], linewidth=1.0, linestyle=":")
    ax.axhline(85, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax.axhline(100, color=COLORS["text"], linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(["LUTs", "Flip-flops", "DSP48E1", "BRAM36"])
    ax.set_ylabel("Share of the XC7Z015 (%)")
    ax.set_ylim(0, 110)
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0, ncol=2)
    notes = ["Front A, two narrowband chains, as counted",
             "L: dedicated image with the preview scope",
             "L1: signal and reference; X on the DAC,", "      Y on AUX OUT; streams",
             "L2: L1 with DDR3 capture", "L3: L1 with the generator's DDS", "L4: L1 with a second harmonic",
             "L5: four-channel mode, three signals", "S-L: L1 beside the full scope part",
             "Dotted: 80 %; dashed: 85 % practical limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "lockin_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
