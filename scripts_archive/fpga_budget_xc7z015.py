"""Resource budget of three possible own FPGA images for the DHO800/DHO900's XC7Z015.

Prints the budget table used in Section 5.8 of the note and draws Figure 68.

Sources of the component figures (see the note for the reasoning):
- XC7Z015 totals: Zynq-7000 overview DS190 (46,200 LUTs, 92,400 FFs, 160 DSP48E1, 95 BRAM36).
- PCIe DMA (XDMA, Gen2 x4, one H2C and one C2H channel): AMD's resource-utilization page for the
  DMA/Bridge Subsystem v4.2, 7-series rows (Virtex-7): 13,109-14,318 LUTs, 14,183-15,453 FFs,
  25-26 BRAM36 + 4 BRAM18. The upper row is used.
- DDR3 controller (MIG): DS176 gives 14,016 LUTs and 9,019 FFs for a 72-bit interface; a user report puts
  a x16 MIG at about 14 % of an XC7S50 (32,600 LUTs), i.e. about 4,600 LUTs. FFs are scaled with
  DS176's FF/LUT ratio; x32 is interpolated linearly in data width.
- Every other block: estimates from the arithmetic in the note (Eqs. 20-26), not synthesis results.
"""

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

FF_PER_LUT_MIG = 9019 / 14016  # DS176, 72-bit DDR3
MIG_X16_LUT = 0.14 * 32600
MIG_X32_LUT = MIG_X16_LUT + (32 - 16) / (72 - 16) * (14016 - MIG_X16_LUT)

# (LUT, FF, DSP, BRAM36)
C = {
    "PCIe DMA, Gen2 x4": (14318, 15453, 0, 26 + 4 / 2),
    "DDR3 controller x16 (acquisition memory)": (MIG_X16_LUT, FF_PER_LUT_MIG * MIG_X16_LUT, 0, 2),
    "DDR3 controller x32 (the two extra chips)": (MIG_X32_LUT, FF_PER_LUT_MIG * MIG_X32_LUT, 0, 2),
    "ADC capture, 28 lanes, alignment, core correction": (3000, 5000, 0, 2),
    "Trigger, ring buffer, read path (scope)": (5000, 7000, 8, 6),
    "Registers, clocks, misc.": (1500, 2500, 0, 1),
    "Generator DDS (S models)": (1000, 1200, 2, 6),
    "DDC front end (NCO, mixer, 8:1 sum)": (800, 1200, 16, 4),
    "Lock-in back end (CIC, FIR, packer)": (2500, 2800, 2, 2),
    "RTSA decimation (CIC + 48-tap FIR, R = 16)": (2200, 3000, 24, 2),
    "RTSA FFT 1024, 50 % overlap, window, |X|^2": (4500, 6000, 16, 9),
    "RTSA density map 512 x 256 x 8 bit, traces": (1500, 1500, 0, 31),
    # 256 x 128 x 8 bit = 262,144 bit = 7.1 -> 8 BRAM36 for the map, plus 2 for the traces as in the full map
    "RTSA density map 256 x 128 x 8 bit, traces": (1500, 1500, 0, 8 + 2),
    # Section 5.9 resources table: PID servo from a demodulator to the DAC
    "PID servo from a demodulator to the DAC": (600, 800, 4, 0),
}

CONFIGS = {
    "Scope image (both DDR3 controllers)": [
        ("PCIe DMA, Gen2 x4", 1),
        ("DDR3 controller x16 (acquisition memory)", 1),
        ("DDR3 controller x32 (the two extra chips)", 1),
        ("ADC capture, 28 lanes, alignment, core correction", 1),
        ("Trigger, ring buffer, read path (scope)", 1),
        ("Registers, clocks, misc.", 1),
        ("Generator DDS (S models)", 1),
    ],
    "Lock-in image, 4 demodulators": [
        ("PCIe DMA, Gen2 x4", 1),
        ("ADC capture, 28 lanes, alignment, core correction", 1),
        ("Registers, clocks, misc.", 1),
        ("Generator DDS (S models)", 1),
        ("DDC front end (NCO, mixer, 8:1 sum)", 4),
        ("Lock-in back end (CIC, FIR, packer)", 4),
    ],
    "Spectrum-analyser image": [
        ("PCIe DMA, Gen2 x4", 1),
        ("ADC capture, 28 lanes, alignment, core correction", 1),
        ("Registers, clocks, misc.", 1),
        ("DDC front end (NCO, mixer, 8:1 sum)", 1),
        ("RTSA decimation (CIC + 48-tap FIR, R = 16)", 1),
        ("RTSA FFT 1024, 50 % overlap, window, |X|^2", 1),
        ("RTSA density map 512 x 256 x 8 bit, traces", 1),
    ],
}

# Several modes in one image (Section 5.8, "Several modes in one image"). The scope part is like the stock image:
# one x16 DDR3 controller, ADC capture, trigger and read path, registers, and the generator DDS with arbitrary
# memory and modulation. It leaves out the x32 controller for the two extra DRAM chips that CONFIGS' scope image has.
SCOPE_PART = [
    ("PCIe DMA, Gen2 x4", 1),
    ("DDR3 controller x16 (acquisition memory)", 1),
    ("ADC capture, 28 lanes, alignment, core correction", 1),
    ("Trigger, ring buffer, read path (scope)", 1),
    ("Registers, clocks, misc.", 1),
    ("Generator DDS (S models)", 1),
]
DEMOD = [("DDC front end (NCO, mixer, 8:1 sum)", 1), ("Lock-in back end (CIC, FIR, packer)", 1)]
RTSA_BASE = [
    ("DDC front end (NCO, mixer, 8:1 sum)", 1),
    ("RTSA decimation (CIC + 48-tap FIR, R = 16)", 1),
    ("RTSA FFT 1024, 50 % overlap, window, |X|^2", 1),
]
RTSA_FULL = RTSA_BASE + [("RTSA density map 512 x 256 x 8 bit, traces", 1)]
RTSA_SMALL = RTSA_BASE + [("RTSA density map 256 x 128 x 8 bit, traces", 1)]
PID = [("PID servo from a demodulator to the DAC", 1)]

COMBINED = {
    "Scope part (x16 memory, generator DDS)": SCOPE_PART,
    "+ 2 demodulators": SCOPE_PART + 2 * DEMOD,
    "+ 2 demodulators + PID servo": SCOPE_PART + 2 * DEMOD + PID,
    "+ 4 demodulators": SCOPE_PART + 4 * DEMOD,
    "+ RTSA, 512 x 256 map": SCOPE_PART + RTSA_FULL,
    "+ RTSA, 256 x 128 map": SCOPE_PART + RTSA_SMALL,
    "+ 2 demodulators + RTSA, 256 x 128 map": SCOPE_PART + 2 * DEMOD + RTSA_SMALL,
}

# Practical limit used for the verdicts: a rule of thumb for placement and timing closure, not a property of a design.
PRACTICAL_LIMIT = 85.0


def verdict(p):
    worst = max(p[0], p[2], p[3])  # LUTs, DSP, BRAM (flip-flops never bind here)
    if worst > PRACTICAL_LIMIT:
        return "over the practical limit"
    if worst > 80.0:
        return "tight"
    return "fits"


def totals(cfg):
    t = np.zeros(4)
    for name, n in cfg:
        t += n * np.array(C[name], dtype=float)
    return t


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
    keys = list(DEVICE)
    print("Component figures (LUT, FF, DSP, BRAM36):")
    for k, v in C.items():
        print(f"  {k}: {v[0]:.0f}, {v[1]:.0f}, {v[2]:.0f}, {v[3]:.0f}")
    print("\n| Image | LUTs | FFs | DSP48E1 | BRAM36 |")
    print("|---|---|---|---|---|")
    pct = {}
    for name, cfg in CONFIGS.items():
        t = totals(cfg)
        p = 100 * t / np.array([DEVICE[k] for k in keys])
        pct[name] = p
        cells = [f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4)]
        print(f"| {name} | " + " | ".join(cells) + " |")
    print(f"| XC7Z015 | {DEVICE['LUT']:,} | {DEVICE['FF']:,} | {DEVICE['DSP']} | {DEVICE['BRAM36']} |")

    print("\nSeveral modes in one image:")
    print("| One image holding | LUTs | FFs | DSP48E1 | BRAM36 | Verdict |")
    print("|---|---|---|---|---|---|")
    cpct = {}
    for name, cfg in COMBINED.items():
        t = totals(cfg)
        p = 100 * t / np.array([DEVICE[k] for k in keys])
        cpct[name] = p
        cells = [f"{t[i]:,.0f} ({p[i]:.0f} %)" for i in range(4)]
        print(f"| {name} | " + " | ".join(cells) + f" | {verdict(p)} |")

    configure_plot_style()
    fig = plt.figure(figsize=(9.4, 4.05), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[4.2, 5.2], height_ratios=[3.3, 0.5])
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    lx = fig.add_subplot(gs[1, :])
    lx.axis("off")

    # (a) three separate images, all four resources
    x = np.arange(4)
    w = 0.26
    colors = [COLORS["neutral"], COLORS["primary"], COLORS["warm_accent"]]
    labels = ["Scope image, both DDR3 memories", "Lock-in image, 4 demodulators", "Spectrum-analyser image"]
    for j, p in enumerate(pct.values()):
        ax.bar(x + (j - 1) * w, p, width=w, color=colors[j], label=labels[j])
    ax.axhline(PRACTICAL_LIMIT, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax.axhline(100, color=COLORS["text"], linewidth=1.0, linestyle=(0, (5, 2)))
    ax.set_xticks(x)
    ax.set_xticklabels(["LUTs", "Flip-flops", "DSP48E1", "BRAM36"])
    ax.set_ylabel("Share of the XC7Z015 (%)")
    ax.set_ylim(0, 110)
    ax.set_title("(a) Separate images", loc="left")

    # (b) several modes in one image: the binding resources, LUTs and block RAM
    names = list(cpct)
    y = np.arange(len(names))[::-1]
    h = 0.36
    bx.barh(y + h / 2, [cpct[n][0] for n in names], height=h, color=COLORS["teal_accent"], label="LUTs, one image")
    bx.barh(y - h / 2, [cpct[n][3] for n in names], height=h, color=COLORS["purple_accent"], label="BRAM36, one image")
    bx.axvline(PRACTICAL_LIMIT, color=COLORS["annotation"], linewidth=1.0, linestyle=(0, (5, 2)),
               label="85 %: practical limit (rule of thumb)")
    bx.axvline(100, color=COLORS["text"], linewidth=1.0, linestyle=(0, (5, 2)), label="100 %: device capacity")
    bx.set_yticks(y)
    bx.set_yticklabels([n.replace(" x ", " × ").replace("x16", "×16") for n in names])
    bx.set_xlim(0, 110)
    bx.set_xlabel("Share of the XC7Z015 (%)")
    bx.set_title("(b) Several modes in one image", loc="left")

    handles, labs = [], []
    for a in (ax, bx):
        hh, ll = a.get_legend_handles_labels()
        handles += hh
        labs += ll
    lx.legend(handles, labs, loc="upper left", ncol=3, bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0, borderpad=0.0)
    out = Path(__file__).resolve().parent.parent / "figures" / "fpga_budget_xc7z015"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png"))


if __name__ == "__main__":
    main()
