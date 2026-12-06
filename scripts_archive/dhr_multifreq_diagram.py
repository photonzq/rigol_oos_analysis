"""Figure 72 of DDC_and_hires_implementation_plan.md (Section 6.8): where the work of many demodulation frequencies
sits. (a) The plan's narrowband DDC, repeated for every frequency at the full rate; (b) one shared front and a back end
per frequency; (c) one shared front and one back end time-shared by M frequencies; (d) a channelizer after the front
for narrow IF bands with the LOs anywhere in the window. Colours: built once, ahead of the channels; built once and
time-shared, with a set of states per frequency; one per frequency.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

COLORS = {"primary": "#385C9E", "warm": "#9E403D", "cool": "#477A57", "annotation": "#767676", "text": "#272727",
          "blue_fill": "#C4CEDD", "red_fill": "#E2C2BC", "green_fill": "#F7F7F4"}
plt.rcParams.update({
    "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "text.color": COLORS["text"],
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"], "font.size": 8.0,
    "legend.fontsize": 8.0, "legend.frameon": False, "text.usetex": False, "mathtext.fontset": "cm",
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "savefig.bbox": "tight"})

KIND = {"io": ("#FFFFFF", COLORS["annotation"]), "full": (COLORS["blue_fill"], COLORS["primary"]),
        "shared": (COLORS["green_fill"], COLORS["cool"]), "each": (COLORS["red_fill"], COLORS["warm"])}
GAP = 0.2


def box(ax, x, y, w, h, text, kind):
    fill, edge = KIND[kind]
    ax.add_patch(FancyBboxPatch((x, y - h / 2), w, h, boxstyle="round,pad=0.0,rounding_size=0.05", facecolor=fill,
                                edgecolor=edge, linewidth=0.9))
    ax.text(x + w / 2, y, text, ha="center", va="center", linespacing=1.3)
    return x + w


def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=COLORS["text"], linewidth=0.8, shrinkA=0, shrinkB=0,
                                mutation_scale=7))


def chain(ax, y, x, items, h=0.62):
    """Boxes left to right with arrows between them; returns the right edge of the last box."""
    for i, (w, text, kind) in enumerate(items):
        if i:
            arrow(ax, x, y, x + GAP, y)
            x += GAP
        x = box(ax, x, y, w, h, text, kind)
    return x


def output(ax, x, y, text):
    arrow(ax, x, y, x + 0.3, y)
    ax.text(x + 0.38, y, text, ha="left", va="center")


def main():
    fig, ax = plt.subplots(figsize=(7.2, 5.3))
    ax.set_xlim(0, 10.6)
    ax.set_ylim(1.45, 9.2)
    ax.axis("off")

    # (a) the plan's DDC, once per frequency
    ax.text(0.0, 8.95, "(a) The plan's narrowband DDC (Section 2), built again for every frequency", ha="left",
            va="center")
    y = 8.35
    x = chain(ax, y, 0.0, [(0.6, "ADC", "io"), (1.35, r"Oscillator $f_i$" + "\n8 phases", "each"),
                           (1.2, "16\nmultipliers", "each"), (1.05, "Sum of 8", "each"), (0.7, "CIC", "each"),
                           (0.7, "FIR", "each")])
    output(ax, x, y, r"frequency $i$")

    # (b) one shared front, one back end per frequency
    ax.text(0.0, 7.55, "(b) One shared front, a back end per frequency (Section 6.6)", ha="left", va="center")
    y = 6.6
    x = chain(ax, y, 0.0, [(0.6, "ADC", "io"), (1.35, r"Oscillator $f_c$" + "\n8 phases", "full"),
                           (1.2, "16\nmultipliers", "full"), (1.35, "CIC ÷8\nhalf-band ÷2", "full")])
    for yy, label, out in ((7.05, r"$f_1 - f_c$", "frequency 1"), (6.15, r"$f_N - f_c$", r"frequency $N$")):
        arrow(ax, x, y, x + 0.35, yy)
        xb = chain(ax, yy, x + 0.35, [(1.3, "Oscillator\n" + label, "each"), (0.8, "Mixer", "each"),
                                      (0.95, "CIC, FIR", "each")], h=0.56)
        output(ax, xb, yy, out)
    ax.text(x + 1.0, 6.62, r"$\vdots$", ha="center", va="center")

    # (c) one shared front, one time-shared back end
    ax.text(0.0, 5.5, "(c) One shared front, one back end time-shared by M frequencies (Section 6.8)", ha="left",
            va="center")
    y = 4.85
    x = chain(ax, y, 0.0, [(0.6, "ADC", "io"), (2.05, "Real front at 0 Hz\nCIC ÷8", "full"),
                           (1.6, "Half-bands to\n" + r"$f_s = f_\mathrm{clk}/M$", "full"),
                           (2.95, "One back end, time-shared:\nadder, table, mixer built once,\n"
                                  r"$M$ sets of states", "shared")], h=0.9)
    output(ax, x, y, r"$M$ frequencies")

    # (d) channelizer for narrow IF bands anywhere in the window
    ax.text(0.0, 3.85, "(d) Narrow IF bands, the LOs anywhere in the window: a channelizer (Section 6.8)",
            ha="left", va="center")
    y = 3.2
    x = chain(ax, y, 0.0, [(0.6, "ADC", "io"), (2.05, r"Complex front at $f_c$" + "\nto 78 MSa/s", "full"),
                           (1.6, "Channelizer\n" + r"$K$ sub-bands", "full"),
                           (2.95, r"One back end, $M = K$:" + "\nfine oscillator inside\neach channel's sub-band",
                            "shared")], h=0.9)
    output(ax, x, y, r"$K$ channels")

    # legend of the colours
    handles = [FancyBboxPatch((0, 0), 1, 1, facecolor=KIND[k][0], edgecolor=KIND[k][1], linewidth=0.9)
               for k in ("full", "shared", "each")]
    labels = ["Built once, ahead of the channels", "Built once and time-shared, a set of states per frequency",
              "Built once per frequency"]
    ax.legend(handles, labels, loc="lower left", bbox_to_anchor=(0.0, 0.0), ncol=1, handlelength=1.6,
              handleheight=1.0, borderaxespad=0.0)
    out = Path(__file__).resolve().parent.parent / "figures" / "dhr_multifreq_diagram"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
