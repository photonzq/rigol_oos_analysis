"""Measure proposed block texts at Arial 8 pt (mathtext cm) against a block's inner box, as the diagrams lay them out:
title bold on top, lines below at 8 pt x 1.25 spacing, centred; inner box = block less 0.06 in at the sides and
0.02 in at top and bottom. Standalone; draws nothing to disk."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
                     "font.size": 8.0, "mathtext.fontset": "cm", "text.usetex": False})
FS = 8.0
LINE_H = FS * 1.25 / 72.0
PAD = 0.06


def check(name, w, h, title, lines):
    fig = plt.figure(figsize=(w + 1, h + 1))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w + 1)
    ax.set_ylim(0, h + 1)
    x0, y0 = 0.5, 0.5
    n = 1 + len(lines)
    yc = y0 + h / 2 + (n - 1) * LINE_H / 2
    texts = [ax.text(x0 + w / 2, yc, title, ha="center", va="center", fontsize=FS, fontweight="bold")]
    for i, ln in enumerate(lines):
        texts.append(ax.text(x0 + w / 2, yc - (i + 1) * LINE_H, ln, ha="center", va="center", fontsize=FS))
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    inner = (x0 + PAD, y0 + 0.02, x0 + w - PAD, y0 + h - 0.02)
    ok = True
    worst_w = 0.0
    for t in texts:
        bb = t.get_window_extent(renderer=r)
        (a, b), (c, d) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
        worst_w = max(worst_w, c - a)
        if a < inner[0] or c > inner[2] or b < inner[1] or d > inner[3]:
            ok = False
            print(f"   does not fit: '{t.get_text()}' x {a - x0:.3f}-{c - x0:.3f} y {b - y0:.3f}-{d - y0:.3f}")
    plt.close(fig)
    print(f"{name}: {'fits' if ok else 'DOES NOT FIT'}; widest text {worst_w:.3f} in of {w - 2 * PAD:.3f} in")


def badge(name, width_in, text):
    fig = plt.figure(figsize=(width_in + 1, 1))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width_in + 1)
    ax.set_ylim(0, 1)
    t = ax.text(0.12, 0.5, text, fontsize=FS, bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.08"))
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    bb = t.get_bbox_patch().get_window_extent(renderer=r)
    (a, _), (c, _) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
    plt.close(fig)
    print(f"{name}: badge from {a:.3f} to {c:.3f} in, canvas width {width_in:.3f} in -> "
          f"{'fits' if c <= width_in else 'LEAVES THE CANVAS'}")


# existing texts, as references that pass the layout check today
check("ref fe2 (limit_20mhz)", 1.45, 0.62, "Front end", ["full bandwidth, below", "the Nyquist frequency",
                                                          "of 312.5 MHz"])
check("ref lim4 (limit_20mhz)", 1.45, 0.62, "20 MHz limit", ["on: keeps aliasing", "at the ADC out of",
                                                              "the signal channels"])
check("ref cmp (acq)", 1.16, 0.66, "Comparators", ["with hysteresis,", "four samples", "per clock"])
check("ref edge (logic)", 1.16, 0.66, "Edge", ["placed to within", "1.6 ns: 2.9°", "at 5 MHz"])
check("ref tab (cal)", 1.16, 2 * 0.66 + 0.40, "Table", [r"$(\Delta_1 + \Delta_2)/2$", "for each pair of",
                                                         "ranges at the", "working frequency"])
check("ref dds (plo)", 1.16, 0.62, "Generator's DDS", [r"sine at $nf_r$"])
check("ref step (acq)", 1.16, 0.66, "Step from count", [r"$K = N_x\,2^{44-g}$:", "a shift, no", "division"])

print("--- proposed")
check("lock (acq)", 1.16, 0.66, "Lock indicator", [r"$|R|$ and $\Delta\hat f$", "against host-set", "limits"])
check("tab (cal)", 1.16, 2 * 0.66 + 0.40, "Host's table", [r"$(\Delta_1 + \Delta_2)/2$", "for each pair of",
                                                            "ranges and the", "working frequency,", "in a file on",
                                                            "the scope"])
check("mean (norm)", 1.45, 0.66, r"Mean of $|R|$", [r"over $2^k$ output", "samples: a shift"])
check("edge (logic)", 1.16, 0.66, "Edge phasor", ["NCO's phase at the", "edge, to 1.6 ns:", "2.9° at 5 MHz"])
check("dds (plo)", 1.16, 0.62, "Generator's DDS", ["the NCO's phase", "plus an offset:", r"sine at $nf_r$"])
check("s4 (bwl)", 1.45, 0.62, "CH1 to CH4", ["four-channel mode:", "three signals and", "the reference"])
check("lim4 (bwl)", 1.45, 0.62, "20 MHz limit", ["on all four channels", "below 20 MHz; an", "external filter above"])
check("link (rawsr)", 1.16, 0.80, "Ways out", [r"those of $X$", r"and $Y$"])

# verdict badges: canvas width = 2 x 0.12 + cols x cell_w + (cols - 1) x gap_x
badge("ref rawsr verdict", 2 * 0.12 + 5 * 1.16 + 4 * 0.28, "Not budgeted: twice the data rate of $X$ and $Y$")
badge("rawsr verdict", 2 * 0.12 + 5 * 1.16 + 4 * 0.28,
      "Within L1 as counted: two more packet sources, at twice the data rate of $X$ and $Y$")
badge("ref lfx verdict", 2 * 0.12 + 4 * 1.45 + 3 * 0.36,
      "Fits: in the lock-in core of every design point, 268 LUTs, 1 DSP slice and 0.5 BRAM36")

# Figure 1 block (lockin_extref_block_diagram.py): w = 14.5 of 100 units on 7.0 in, h = 13 of 63 units on 4.6 in
check("fig1 nco (block diagram, no padding rule)", 14.5 / 100 * 7.0 + 0.12, 13.0 / 63 * 4.6 + 0.04, "",
      ["NCOs, 48 bit:", "$f_0$ and $n f_0$,", "started", "together"])
