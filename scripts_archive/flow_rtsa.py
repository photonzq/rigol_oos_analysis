"""Flow diagrams of the designs in RTSA_implementation_plan.md, the real-time spectrum analyser on the DHO800/DHO900.

One figure per design, variant or route the plan describes: the image swap; the decimation by 8 with two FFT engines;
the 250 MHz span (rejected); the infrastructure, with a lighter DMA as an option; the natural-order buffer and the
bit-reversed alternative; the four front-end variants; the input snapshot with its near-rail counter, and the hop
buffer as a preview (rejected); the three rasterisation rules; runs written cell by cell and difference cells;
persistence, density and colour on the RK3399, and option P's law applied there; option F with its clash handling,
logarithmic counters, 18-bit cells and a ping-pong pair of maps; option H with its two stream forms and OOS's own
deposit code; option P with fosphor's modules, the wider log-power input and the waterfall; the choice between the
options; the scattered-increment benchmark, the offline prototype and the POI test; the I/Q capture, the mask trigger
and the traces; the MHO900; the MXR-style zone trigger of Section 14 and the further designs of that section: the
X-Series' RBW method, the run-time FFT length, the half window, the second persistence law, the trigger criteria,
the level trigger, a second input channel, the mode separation, the readout, the settings counter, mask editing,
the waterfall of traces, saving results, remote access over SCPI and the captured I/Q's magnitude in dBm. Drawn
with flow_style.py; every figure passes its layout check before it is saved. The Section 14 figures use the
labelled layout of flow_style.PRESETS, with what each connection carries on its arrow (the names of
flow_interfaces.py where one applies).

Usage: python flow_rtsa.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

import flow_interfaces as I  # noqa: E402
from flow_style import FONT_SIZE, LINES, PRESETS, ROLES, Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def legend_in(d, ncol, rename=None):
    """Diagram.legend with a chosen number of columns: four entries in one row would leave a 7.2 in canvas.
    `rename` gives a role another legend text where the figure needs it."""
    rename = rename or {}
    handles = []
    for r in d.used_roles:
        name, edge, fill, ls = ROLES[r]
        handles.append(Patch(facecolor=fill, edgecolor=edge, linestyle=ls, linewidth=1.0,
                             label=rename.get(r, name)))
    for k in d.used_lines:
        name, color, ls = LINES[k]
        handles.append(Line2D([0], [0], color=color, linestyle=ls, linewidth=1.0, label=name))
    leg = d.ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(d.margin / d.width, 0.0), ncol=ncol,
                      frameon=False, fontsize=FONT_SIZE, handlelength=1.6, handleheight=0.8, columnspacing=1.2,
                      borderaxespad=0.15)
    d.legend_artist = leg
    return leg


def cx(b, f=0.5):
    """x of a point at fraction f along a block's width."""
    return b.x + f * b.w


def cy(b, f=0.5):
    """y of a point at fraction f along a block's height."""
    return b.y + f * b.h


def fy(b, y):
    """Fraction along a left or right side of block b at height y."""
    return (y - b.y) / b.h


def fx(b, x):
    """Fraction along a top or bottom side of block b at abscissa x."""
    return (x - b.x) / b.w


def image_swap():
    d = Diagram(4, 2, cell_w=1.5, cell_h=0.78, gap_x=0.3, gap_y=0.46, legend_rows=2,
                verdict="Chosen: the scope's own functions are not needed at the same time; a swap takes about "
                        "5–15 s", verdict_kind="good")
    oos = d.block("oos", 0, 0, "OOS", ["mode switch", "by image swap"], role="soft", rowspan=2)
    scope = d.block("scope", 1, 0, "Scope image", ["stock gateware,", "the scope's functions"], role="stock")
    rtsa = d.block("rtsa", 1, 1, "Analyser image", ["the whole fabric but", "the infrastructure"], role="own")
    d.block("dma", 2, 1, "PCIe DMA", ["results to", "the RK3399"], role="port")
    ui = d.block("ui", 3, 1, "OOS analyser", ["centre, span, RBW,", "rows, level range,", "persistence"],
                 role="soft")
    d.link("oos", "scope", fa=fy(oos, cy(scope)), kind="control", label="load")
    d.link("oos", "rtsa", fa=fy(oos, cy(rtsa)), kind="control", label="load")
    d.link("rtsa", "dma")
    d.link("dma", "ui")
    ym = rtsa.y + rtsa.h + d.gy / 2
    d.link("ui", "rtsa", sa="t", sb="t", kind="control", label="settings", via=[(cx(ui), ym), (cx(rtsa), ym)])
    return d


def r8():
    d = Diagram(6, 2, cell_w=0.96, cell_h=0.82, gap_x=0.24, gap_y=0.42, legend_rows=1,
                verdict="Fits: a 125 MHz span with two FFT engines takes about 64 % of the DSP slices (F3, H2)",
                verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["8 samples per", "clock at", "156.25 MHz"], role="own")
    d.block("nco", 1, 0, "NCO, mixer", ["16 DSP slices"], role="own")
    d.block("cic", 2, 0, "CIC by 4", ["5 stages,", "polyphase,", "84 adders"], role="own")
    d.block("fir", 3, 0, "FIR by 2", ["48 taps,", "48 DSP slices;", "span 125 MHz"], role="own")
    e1 = d.block("e1", 4, 0, "FFT engine 1", ["window, FFT", r"of length $N$,", r"$|X|^2$"], role="own")
    e2 = d.block("e2", 4, 1, "FFT engine 2", ["window, FFT", r"of length $N$,", r"$|X|^2$"], role="own")
    lev = d.block("lev", 5, 0, "Levels", ["natural order", "per engine,", "columns, rows", "to the map"], role="own",
                  rowspan=2)
    for a, b in (("cap", "nco"), ("nco", "cic"), ("cic", "fir"), ("fir", "e1")):
        d.link(a, b)
    d.link("fir", "e2", sa="b", sb="l")
    d.link("e1", "lev", fb=fy(lev, cy(e1)))
    d.link("e2", "lev", fb=fy(lev, cy(e2)))
    return d


def span250():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.82, gap_x=0.24, legend_rows=1,
                verdict="Rejected: about 96 + 64 + 16 = 176 DSP slices for a 250 MHz span; the device has 160",
                verdict_kind="bad")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("nco", 1, 0, "NCO, mixer", ["16 DSP slices"], role="own")
    d.block("cic", 2, 0, "CIC", ["output at 4", "samples per clock"], role="own")
    d.block("fir", 3, 0, "Decimation FIR", ["4 samples per", "clock, symmetric"], role="problem")
    d.block("fft", 4, 0, "Four FFT engines", ["one sample per", "clock each"], role="problem")
    for a, b in (("cap", "nco"), ("nco", "cic"), ("cic", "fir"), ("fir", "fft")):
        d.link(a, b)
    return d


def infra():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=3,
                verdict="Required: 18,818 LUTs (41 %) and 31 BRAM36 (33 %) before any signal processing",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["28 lanes;", "3,000 LUTs,", "2 BRAM36"], role="own")
    proc = d.block("proc", 2, 0, "Processing", ["front end, FFT,", "levels, map"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["XDMA, Gen2 ×4;", "14,318 LUTs,", "28 BRAM36"], role="port")
    mem = d.block("mem", 4, 0, "RK3399 memory", ["4 GB"], role="memory")
    d.block("reg", 2, 1, "Registers", ["and clocks;", "1,500 LUTs,", "1 BRAM36"], role="own")
    lite = d.block("lite", 3, 1, "Lighter DMA", ["card-to-host only,", "or another engine;", "saving not",
                                                  "quantified"], role="port")
    d.block("oos", 4, 1, "OOS", ["on the RK3399"], role="soft")
    for a, b in (("adc", "cap"), ("cap", "proc"), ("proc", "dma"), ("dma", "mem")):
        d.link(a, b)
    d.link("mem", "oos", sa="b", sb="t")
    d.link("reg", "proc", sa="t", sb="b", kind="control")
    xg = proc.x + proc.w + d.gx / 2
    d.link("proc", "lite", fa=0.22, kind="optional", via=[(xg, cy(proc, 0.22)), (xg, cy(lite))])
    xg2 = lite.x + lite.w + d.gx / 2
    d.link("lite", "mem", fb=0.2, kind="optional", via=[(xg2, cy(lite)), (xg2, cy(mem, 0.2))])
    return d


def nob():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=1,
                verdict=r"Required: one buffer of $N$ levels of 16 bits per engine, 1–8 BRAM36 for $N$ = 1024–16384",
                verdict_kind="good")
    d.block("fft", 0, 0, "FFT engine", ["pipelined", "radix-2²; bins in", "bit-reversed order"], role="own")
    d.block("lev", 1, 0, "Level stage", ["16-bit levels"], role="own")
    d.block("buf", 2, 0, "Natural order", ["one buffer per", r"engine, $N$ × 16 bits;", "1–8 BRAM36"],
            role="memory")
    d.block("col", 3, 0, "Column logic", ["neighbouring bins", "one after", "the other"], role="own")
    d.block("use", 4, 0, "Map and traces", ["column peaks,", "vertical connection,", "traces, option P's",
                                            "even and odd banks"], role="own")
    d.block("adr", 2, 1, "Address order", ["natural and bit-", "reversed swap", "every frame"], role="own")
    for a, b in (("fft", "lev"), ("lev", "buf"), ("buf", "col"), ("col", "use")):
        d.link(a, b)
    d.link("adr", "buf", sa="t", sb="b", kind="control")
    return d


def bitrev():
    d = Diagram(3, 2, cell_w=1.9, cell_h=0.86, gap_x=0.36, gap_y=0.42, legend_rows=2,
                verdict="Set aside: only a map with one point per bin could take the bins in bit-reversed order",
                verdict_kind="bad")
    d.block("fft", 0, 0, "FFT engine", ["bins in", "bit-reversed order"], role="own")
    d.block("lev", 1, 0, "Level stage", ["no reorder buffer"], role="own")
    d.block("map", 2, 0, "Map", ["one point per bin:", "any order will do"], role="memory")
    d.block("need", 1, 1, "Columns and traces", ["column peaks, vertical", "connection, traces and P's",
                                                 "banks need neighbouring", "bins one after the other"],
            role="problem")
    d.link("fft", "lev")
    d.link("lev", "map")
    d.link("lev", "need", sa="b", sb="t")
    legend_in(d, 2)
    return d


def fe_b():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.92, gap_x=0.24, gap_y=0.42, legend_rows=2,
                verdict="Recommended: changes no verdict, frees 12–24 DSP slices and needs no compensation design",
                verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("nco", 1, 0, "NCO, mixer", ["16 DSP slices"], role="own")
    d.block("cic", 2, 0, "CIC by 8 or 4", ["5 stages; droop", "at the span edge", "−2.85 or −2.72 dB"], role="own")
    d.block("hb", 3, 0, "Half-band by 2", ["47 taps,", "25 non-zero;", "12 instead of 24", r"DSP at $R_\mathrm{tot}$ = 16"],
            role="own")
    d.block("fft", 4, 0, "FFT, levels", ["window, FFT,", r"$|X|^2$, levels,", "natural order,", "column min, max"],
            role="own")
    d.block("ana", 1, 1, "Record analysis", ["the RK3399", "corrects the droop"], role="soft")
    d.block("iq", 2, 1, "I/Q capture", ["keeps", "the droop"], role="own")
    d.block("tab", 3, 1, "Droop table", [r"$C$ entries of 16 bits,", "about 200 LUTs;", "OOS writes it on",
                                         "every change"], role="memory")
    d.block("rows", 4, 1, "Rows", ["offset per column,", r"added where $L_\mathrm{bot}$", "is subtracted"], role="own")
    for a, b in (("cap", "nco"), ("nco", "cic"), ("cic", "hb"), ("hb", "fft")):
        d.link(a, b)
    d.link("fft", "rows", sa="b", sb="t")
    d.link("tab", "rows")
    d.link("hb", "iq", sa="b", sb="t", fa=0.25)
    d.link("iq", "ana", sa="l", sb="r")
    legend_in(d, 2)
    return d


def fe_c():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.95, gap_x=0.24, legend_rows=1,
                verdict="Conditional: frees about 3,550 LUTs for 61–76 % of the DSP slices; worth it if the LUTs "
                        "bind", verdict_kind="open")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("nco", 1, 0, "NCO, mixer", ["16 DSP slices"], role="own")
    d.block("cic", 2, 0, "CIC in DSP", ["SIMD: two 24-bit", "additions per slice;", "98 adders in 49,",
                                       "or 84 in 42"], role="own")
    d.block("hb", 3, 0, "Half-band by 2", ["as recommended"], role="own")
    d.block("fft", 4, 0, "FFT, levels", ["droop corrected", "per column"], role="own")
    for a, b in (("cap", "nco"), ("nco", "cic"), ("cic", "hb"), ("hb", "fft")):
        d.link(a, b)
    return d


def fe_d():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.95, gap_x=0.24, legend_rows=1,
                verdict=r"Rejected: does not pay; +24 BRAM36 to save 24 DSP slices at $N$ = 2048",
                verdict_kind="bad")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("nco", 1, 0, "NCO, mixer", ["16 DSP slices"], role="own")
    d.block("cic", 2, 0, "CIC alone", ["60 dB only up to", "0.2 of its output", "rate; 29.7 dB at 0.4"], role="own")
    d.block("fft", 3, 0, "Two FFT engines", ["twice the rate and", r"length: 4096 points", r"for $N$ = 2048;",
                                            "32, not 8 BRAM36"], role="problem")
    d.block("bins", 4, 0, "Span's bins", ["62.5 MHz kept"], role="own")
    for a, b in (("cap", "nco"), ("nco", "cic"), ("cic", "fft"), ("fft", "bins")):
        d.link(a, b)
    return d


def fe_e():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.95, gap_x=0.24, legend_rows=2,
                verdict=r"Rejected: does not pay; 3 and 9 BRAM36 at $N$ = 2048 and 8192, against 2 and 7 for buffer and table",
                verdict_kind="bad")
    d.block("hop", 0, 0, "Hop buffer", [r"$N$ complex", "samples"], role="memory")
    d.block("fft", 1, 0, "FFT", ["no window: saves", "its table and two", "DSP slices per", "engine"], role="own")
    d.block("buf", 2, 0, "Natural order", ["complex values,", "40-bit words", "instead of 16-bit"], role="problem")
    d.block("hann", 3, 0, "Hann kernel", ["three taps across", "neighbouring bins"], role="own")
    d.block("lev", 4, 0, "Levels", [r"$|X|^2$, levels,", "columns"], role="own")
    for a, b in (("hop", "fft"), ("fft", "buf"), ("buf", "hann"), ("hann", "lev")):
        d.link(a, b)
    legend_in(d, 2)
    return d


def pv_snap():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.56, legend_rows=3,
                verdict="Chosen: changes no verdict; 300 LUTs, or 850 in distributed RAM, and 1.5 BRAM36 or none",
                verdict_kind="good")
    cap = d.block("cap", 0, 0, "ADC capture", ["96 bits per clock,", "taken before", "the NCO"], role="own",
                  rowspan=2)
    rec = d.block("rec", 1, 0, "Snapshot", ["128 clocks: 1024", "samples, 0.82 µs;", "1.5 BRAM36 or",
                                            "384 LUTs raw"], role="memory")
    d.block("ro", 2, 0, "Read-out", ["96 to 64 bits,", "read address"], role="own")
    dma = d.block("dma", 3, 0, "PCIe DMA", ["one more packet", "type: 46 kB/s at", "30 per second"], role="port")
    oos = d.block("oos", 4, 0, "OOS preview", ["minimum, maximum,", "mean; snapshots", "with persistence;",
                                               "reads the count"], role="soft", rowspan=2)
    rail = d.block("rail", 1, 1, "Near-rail flags", ["top 4 bits all ones", "or all zeros;", "16 flags to one"],
                   role="own")
    d.block("cnt", 2, 1, "Counter", ["24 bits: clocks", "with a flagged", "sample"], role="own")
    reg = d.block("reg", 3, 1, "Registers", ["2 × 32 bits", "with read-back"], role="own")
    d.block("thr", 1, 2, "Host threshold", ["16 comparisons of", "8 bits: 128 LUTs", "raw, about 200"], role="own")
    d.link("cap", "rec", fa=fy(cap, cy(rec)))
    d.link("cap", "rail", fa=fy(cap, cy(rail)))
    d.link("rec", "ro")
    d.link("ro", "dma")
    d.link("dma", "oos", fb=fy(oos, cy(dma)))
    d.link("rail", "cnt")
    d.link("cnt", "reg")
    d.link("reg", "oos", fb=fy(oos, cy(reg)), both=True, kind="control")
    # two nested paths that do not cross: the higher one uses the right-hand ends of both blocks
    y_done, y_arm = rec.y - 0.20, rec.y - 0.36
    d.link("rec", "reg", sa="b", sb="t", fa=0.85, fb=0.45, kind="control", label="done",
           via=[(cx(rec, 0.85), y_done), (cx(reg, 0.45), y_done)])
    d.link("reg", "rec", sa="t", sb="b", fa=0.2, fb=0.55, kind="control", label="arm", label_side="below",
           via=[(cx(reg, 0.2), y_arm), (cx(rec, 0.55), y_arm)])
    d.link("thr", "rail", sa="t", sb="b", kind="optional")
    return d


def pv_hop():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.86, gap_x=0.24, legend_rows=2,
                verdict="Rejected: the hop buffer cannot show the input's DC level or clipping caused outside the "
                        "span", verdict_kind="bad")
    d.block("cap", 0, 0, "ADC capture", ["raw samples"], role="own")
    d.block("nco", 1, 0, "NCO, mixer", ["the DC level", r"moves to $-f_\mathrm{NCO}$"], role="own")
    d.block("dec", 2, 0, "CIC and FIR", ["only the span", "passes"], role="own")
    d.block("hop", 3, 0, "Hop buffer", [r"$N$ complex samples,", "no extra cost"], role="problem")
    d.block("oos", 4, 0, "OOS preview", ["no DC level,", "no clipping from", "outside the span"], role="soft")
    for a, b in (("cap", "nco"), ("nco", "dec"), ("dec", "hop"), ("hop", "oos")):
        d.link(a, b)
    legend_in(d, 2)
    return d


def rast_vc():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=1,
                verdict="Chosen: every spectrum is drawn as an unbroken line; suits options F and H, not P",
                verdict_kind="good")
    d.block("lev", 0, 0, "Levels", ["natural order,", "16 bits per bin"], role="own")
    d.block("col", 1, 0, "Column", [r"$k = 0.8N/C$ bins"], role="own")
    d.block("mm", 2, 0, "Lowest, highest", ["level of its bins", "and the previous", "column's last bin"],
            role="own")
    d.block("rows", 3, 0, "Rows", [r"$r_\mathrm{lo}$ and $r_\mathrm{hi}$"], role="own")
    d.block("run", 4, 0, "Run of rows", ["on the noise floor", "6.0–18.7 dB wide:", "16–49 of 256 rows"],
            role="own")
    d.block("last", 2, 1, "Last bin", ["kept for the", "next column"], role="own")
    for a, b in (("lev", "col"), ("col", "mm"), ("mm", "rows"), ("rows", "run")):
        d.link(a, b)
    d.link("mm", "last", sa="b", sb="t", fa=0.3, fb=0.3)
    d.link("last", "mm", sa="t", sb="b", fa=0.7, fb=0.7, kind="feedback", label="next column")
    return d


def rast_pt():
    d = Diagram(4, 1, cell_w=1.5, cell_h=0.86, gap_x=0.3, legend_rows=1,
                verdict="Optional for options F and H; required in option P and with logarithmic counters",
                verdict_kind="open")
    d.block("lev", 0, 0, "Levels", ["natural order"], role="own")
    d.block("col", 1, 0, "Column", [r"$k = 0.8N/C$ bins"], role="own")
    d.block("pt", 2, 0, "One point", ["the largest bin in", r"option P; $r_\mathrm{hi} = r_\mathrm{lo}$"],
            role="own")
    d.block("map", 3, 0, "Map", ["one hit per column", "and spectrum"], role="memory")
    for a, b in (("lev", "col"), ("col", "pt"), ("pt", "map")):
        d.link(a, b)
    return d


def rast_bin():
    d = Diagram(3, 1, cell_w=1.9, cell_h=0.86, gap_x=0.36, legend_rows=1,
                verdict=r"Not decided: fosphor's rule; in option P it raises the hits to $0.8NS$ per second",
                verdict_kind="open")
    d.block("fft", 0, 0, "FFT engine", [r"$0.8N$ bins", "in the span"], role="own")
    d.block("lev", 1, 0, "Levels and rows", ["one row per bin", "and spectrum"], role="own")
    d.block("map", 2, 0, "Map", ["a column per bin,", "as in fosphor"], role="memory")
    d.link("fft", "lev")
    d.link("lev", "map")
    return d


def cell():
    d = Diagram(3, 1, cell_w=1.9, cell_h=0.86, gap_x=0.36, legend_rows=2,
                verdict="Set aside: writing every cell of a run multiplies the update rate by 16–49 at 256 rows",
                verdict_kind="bad")
    d.block("run", 0, 0, "Run of rows", [r"$r_\mathrm{lo}$ to $r_\mathrm{hi}$ per", "column and spectrum"],
            role="own")
    d.block("wr", 1, 0, "Cell by cell", ["one update per row:", "16–49 rows on the", "noise floor"],
            role="problem")
    d.block("map", 2, 0, "Map", ["each cell read,", "incremented, written"], role="memory")
    d.link("run", "wr")
    d.link("wr", "map", fa=0.68, fb=0.68)
    d.link("map", "wr", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    return d


def diff():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.86, gap_x=0.24, legend_rows=2,
                verdict=r"Chosen: two updates per column and spectrum, $U = 2CS$, whatever the run length",
                verdict_kind="good")
    d.block("run", 0, 0, "Run of rows", [r"$r_\mathrm{lo}$ and $r_\mathrm{hi}$", "per column"], role="own")
    d.block("upd", 1, 0, "Two updates", [r"+1 at $r_\mathrm{lo}$,", r"−1 at $r_\mathrm{hi} + 1$"], role="own")
    d.block("map", 2, 0, "Difference map", [r"$D$, linear", "counters only"], role="memory")
    d.block("sum", 3, 0, "Running sum", ["down each column", "when the map", "is read"], role="soft")
    d.block("h", 4, 0, "Hit counts", [r"$h$, to the", "persistence stage"], role="soft")
    d.link("run", "upd")
    d.link("upd", "map", fa=0.68, fb=0.68)
    d.link("map", "upd", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    d.link("map", "sum")
    d.link("sum", "h")
    return d


def hostdisp():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.9, gap_x=0.24, gap_y=0.42, legend_rows=2,
                verdict="Chosen for options F and H: light work for the A72 cores, even at 1024 × 512 and 60 frames "
                        "per second", verdict_kind="good")
    d.block("hits", 0, 0, "Hit counts", [r"$h_k$ and spectra $n_k$", r"of frame $k$,", "from F or H"], role="soft")
    pers = d.block("pers", 1, 0, "Persistence", [r"$P_k = \alpha P_{k-1} + h_k$", r"$N_k = \alpha N_{k-1} + n_k$"],
                   role="soft")
    d.block("dens", 2, 0, "Density", [r"$d = P_k/N_k$"], role="soft")
    d.block("col", 3, 0, "Colour index", ["log scale above", r"$d_\mathrm{min}$, 256 levels"], role="soft")
    d.block("draw", 4, 0, "Draw", ["palette; map", "scaled to the", "plot area"], role="soft")
    alpha = d.block("alpha", 0, 1, "Persistence time", [r"$\alpha$ = 0 off, 1 infinite;", r"0.967 at $\tau$ = 1 s",
                                                         "and 30 frames per", "second"], role="soft")
    d.block("buf", 1, 1, "Last frame", [r"$P_{k-1}$ and $N_{k-1}$"], role="memory")
    d.block("dmin", 3, 1, "Floor", [r"$d_\mathrm{min}$ near one", "hit per window:", r"$1.3 \times 10^{-5}$ for 1 s",
                                    r"at $N$ = 2048"], role="soft")
    for a, b in (("hits", "pers"), ("pers", "dens"), ("dens", "col"), ("col", "draw")):
        d.link(a, b)
    d.link("pers", "buf", sa="b", sb="t", fa=0.45, fb=0.45)
    d.link("buf", "pers", sa="t", sb="b", fa=0.8, fb=0.8, kind="feedback")
    ym = pers.y - d.gy / 2
    d.link("alpha", "pers", sa="t", sb="b", fb=0.15, kind="control", via=[(cx(alpha), ym), (cx(pers, 0.15), ym)])
    d.link("dmin", "col", sa="t", sb="b", kind="control")
    return d


def hostlaw():
    d = Diagram(4, 1, cell_w=1.5, cell_h=0.86, gap_x=0.3, legend_rows=1,
                verdict="Not decided: stated as possible; gr-fosphor applies the law to its hit counts this way",
                verdict_kind="open")
    d.block("hits", 0, 0, "Hit counts", ["per cell and batch", "of spectra, from", "F or H"], role="soft")
    d.block("law", 1, 0, "Brightness law", ["option P's law, its", "exact solution, once", "per cell and batch"],
            role="soft")
    d.block("col", 2, 0, "Colour", ["palette"], role="soft")
    d.block("draw", 3, 0, "Draw", ["map scaled to", "the plot area"], role="soft")
    for a, b in (("hits", "law"), ("law", "col"), ("col", "draw")):
        d.link(a, b)
    return d


def option_f():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=3,
                verdict="Tight (F1, F2) or fits (F3); added only if exact densities or vertical connection are "
                        "wanted", verdict_kind="limited")
    d.block("col", 0, 0, "Column logic", [r"$r_\mathrm{lo}$ and $r_\mathrm{hi}$ per", "column and",
                                          r"spectrum, $U = 2CS$"], role="own")
    d.block("eng", 1, 0, "Map engine", ["three-stage", "read-modify-write,", "+1 and −1"], role="own")
    d.block("map", 2, 0, "Difference map", [r"$C \times R$ cells of", "9 bits, signed; one", "or two banks"],
            role="memory")
    d.block("swp", 3, 0, "Read and clear", [r"$F_r \geq S/255$:", "299 Hz (F1, F2),", "598 Hz (F3)"], role="own")
    d.block("dma", 4, 0, "PCIe DMA", ["2 B per cell:", "59–78 MB/s", "(F1–F3)"], role="port")
    d.block("cmp", 2, 1, "Comparator", ["a clear meeting", "an update, over", "the three stages"], role="own")
    d.block("draw", 1, 2, "Colour, draw", ["density and", "log colour"], role="soft")
    d.block("pers", 2, 2, "Persistence", ["sums added into", "the persistence", "buffer"], role="soft")
    d.block("sums", 3, 2, "Running sums", ["down each column:", r"$CRF_r$ additions", "per second, 39",
                                          "million for F1"], role="soft")
    d.block("ring", 4, 2, "Ring buffer", ["written by", "the DMA"], role="memory")
    d.link("col", "eng")
    d.link("eng", "map", fa=0.68, fb=0.68)
    d.link("map", "eng", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    d.link("map", "swp", fa=0.68, fb=0.68)
    d.link("swp", "map", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    d.link("swp", "dma")
    d.link("swp", "cmp", sa="b", sb="r", kind="control")
    d.link("cmp", "eng", sa="l", sb="b", kind="control")
    d.link("dma", "ring", sa="b", sb="t")
    d.link("ring", "sums", sa="l", sb="r")
    d.link("sums", "pers", sa="l", sb="r")
    d.link("pers", "draw", sa="l", sb="r")
    return d


def f_coll():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.8, gap_x=0.24, gap_y=0.42, top_extra=0.3, bottom_extra=0.3,
                legend_rows=2,
                verdict="Not decided: either way handles a clear that meets an update to the same cell",
                verdict_kind="open")
    for r, k in ((0, "a"), (1, "b")):
        d.block("u" + k, 0, r, "Update", ["+1 or −1 in the", "three-stage pipeline"], role="own")
        d.block("c" + k, 1, r, "Comparator", ["the same cell", "as the clear?"], role="own")
    aa = d.block("aa", 2, 0, "Let it count", ["towards the", "next read"], role="own")
    ab = d.block("ab", 2, 1, "Hold it", ["for one clock,", "then apply"], role="own")
    mp = d.block("map", 3, 0, "Map cell", ["9 bits, signed"], role="memory", rowspan=2)
    sw = d.block("swp", 4, 0, "Read and clear", ["sweeps", "the map"], role="own", rowspan=2)
    ca, cb = d.blocks["ca"], d.blocks["cb"]
    for k, act in (("a", aa), ("b", ab)):
        d.link("u" + k, "c" + k)
        d.link("c" + k, "a" + k)
        d.link("a" + k, "map", fb=fy(mp, cy(act)))
    d.link("swp", "map", sa="l", sb="r", kind="feedback")
    yt = mp.y + mp.h + 0.15
    yb = mp.y - 0.15
    d.link("swp", "ca", sa="t", sb="t", kind="control", via=[(cx(sw), yt), (cx(ca), yt)])
    d.link("swp", "cb", sa="b", sb="b", kind="control", via=[(cx(sw), yb), (cx(cb), yb)])
    return d


def flog():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=3,
                verdict="Not decided: read only at the display rate, but one hit per column and no vertical "
                        "connection", verdict_kind="open")
    d.block("col", 0, 0, "Column logic", ["one point per", "column, no vertical", "connection"], role="own")
    d.block("upd", 1, 0, "Counter update", [r"adds 1 to $v$ with", r"probability $2^{-v/a}$"], role="own")
    d.block("map", 2, 0, "Map cells", [r"9 bits: $a$ = 64,", r"$v$ up to 511: 7.4 %,", "23,000 hits"],
            role="memory")
    d.block("rd", 3, 0, "Read", ["at the display", "rate only"], role="own")
    d.block("dma", 4, 0, "PCIe DMA", ["to the", "RK3399"], role="port")
    d.block("rng", 1, 1, "Random number", ["compared with", "a table"], role="own")
    d.block("oos", 4, 1, "OOS colour", ["the cell value maps", "to colour almost", "directly"], role="soft")
    d.link("col", "upd")
    d.link("upd", "map", fa=0.68, fb=0.68)
    d.link("map", "upd", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    d.link("map", "rd")
    d.link("rd", "dma")
    d.link("dma", "oos", sa="b", sb="t")
    d.link("rng", "upd", sa="t", sb="b", kind="control")
    return d


def f18():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.92, gap_x=0.24, legend_rows=2,
                verdict="Not decided: half the cells, for a readout only at the display rate",
                verdict_kind="open")
    d.block("eng", 0, 0, "Map engine", ["+1 and −1", "per column"], role="own")
    d.block("map", 1, 0, "18-bit cells", ["2048 per BRAM36:", "half the cells;", "overflow after",
                                          "131,071 spectra"], role="memory")
    d.block("rd", 2, 0, "Read and clear", ["at the display", "rate; above", "2.3 Hz suffices"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["map at the", "display rate"], role="port")
    d.block("sums", 4, 0, "Running sums", ["on the RK3399"], role="soft")
    d.link("eng", "map", fa=0.68, fb=0.68)
    d.link("map", "eng", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    d.link("map", "rd", fa=0.68, fb=0.68)
    d.link("rd", "map", sa="l", sb="r", fa=0.32, fb=0.32, kind="feedback")
    d.link("rd", "dma")
    d.link("dma", "sums")
    return d


def fpp():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.8, gap_x=0.24, gap_y=0.42, legend_rows=3,
                verdict="Not decided: no read-and-clear arbitration, but each map holds half the cells",
                verdict_kind="open")
    eng = d.block("eng", 0, 0, "Map engine", ["+1 and −1", "per column"], role="own", rowspan=2)
    a = d.block("a", 1, 0, "Map A", ["being written"], role="memory")
    b = d.block("b", 1, 1, "Map B", ["being read", "and cleared"], role="memory")
    rd = d.block("rd", 2, 0, "Read and clear", ["the idle map;", "then the two", "swap"], role="own", rowspan=2)
    d.block("dma", 3, 0, "PCIe DMA", ["to the", "RK3399"], role="port", rowspan=2)
    d.block("sums", 4, 0, "Running sums", ["on the RK3399"], role="soft", rowspan=2)
    d.link("eng", "a", fa=fy(eng, cy(a)))
    d.link("eng", "b", fa=fy(eng, cy(b)), kind="optional")
    d.link("a", "rd", fb=fy(rd, cy(a)), kind="optional")
    d.link("b", "rd", fa=0.68, fb=fy(rd, cy(b, 0.68)))
    d.link("rd", "b", sa="l", sb="r", fa=fy(rd, cy(b, 0.32)), fb=0.32, kind="feedback")
    d.link("rd", "dma")
    d.link("dma", "sums")
    return d


def option_h():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.5, top_extra=0.32,
                verdict="Tight (H1) or fits (H2); built first, and chosen if the RK3399 keeps up with the updates",
                verdict_kind="limited")
    fe = d.block("fe", 0, 0, "Front end, FFT", ["levels in", "natural order"], role="own")
    d.block("col", 1, 0, "Column logic", [r"$r_\mathrm{lo}$, $r_\mathrm{hi}$ per", "column"], role="own")
    fmt = d.block("fmt", 2, 0, "Formatter", ["500 LUTs and", "2 BRAM36; adds", "spectrum numbers"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["39–250 MB/s", "for H1 and H2"], role="port")
    ring = d.block("ring", 4, 0, "Ring buffer", ["64 MiB rides out", "0.27 s at 250 MB/s"], role="memory")
    d.block("bins", 4, 1, "Bins to columns", ["H-bins only:", "a dense pass"], role="soft")
    upd = d.block("upd", 3, 1, "Updates", ["two per column and", "spectrum: 39–156", "million per second"],
                  role="soft")
    d.block("map", 2, 1, "Difference map", ["16-bit cells;", "512 × 256 takes", "256 KiB"], role="memory")
    d.block("sums", 1, 1, "Running sums", ["once per frame"], role="soft")
    d.block("disp", 0, 1, "Persistence", ["density, colour,", "draw"], role="soft")
    d.link("fe", "col", label=None)
    d.link("col", "fmt")
    yt = fe.y + fe.h + 0.14
    d.link("fe", "fmt", sa="t", sb="t", label="H-bins: one level byte per bin", via=[(cx(fe), yt), (cx(fmt), yt)])
    d.link("fmt", "dma")
    d.link("dma", "ring")
    d.link("ring", "bins", sa="b", sb="t", label="H-bins")
    ym = ring.y - d.gy / 2
    d.link("ring", "upd", sa="b", sb="t", fa=0.2, label="H-pairs", via=[(cx(ring, 0.2), ym), (cx(upd), ym)])
    d.link("bins", "upd", sa="l", sb="r")
    d.link("upd", "map", sa="l", sb="r", fa=0.68, fb=0.68)
    d.link("map", "upd", fa=0.32, fb=0.32, kind="feedback")
    d.link("map", "sums", sa="l", sb="r")
    d.link("sums", "disp", sa="l", sb="r")
    return d


def hpairs():
    d = Diagram(4, 1, cell_w=1.5, cell_h=0.9, gap_x=0.3, legend_rows=1,
                verdict="Not decided: one of two stream forms; 39 MB/s for H1 and 156 MB/s for H2 at 1024 columns",
                verdict_kind="open")
    d.block("col", 0, 0, "Column logic", [r"$r_\mathrm{lo}$ and $r_\mathrm{hi}$ of every", "column and spectrum"],
            role="own")
    d.block("fmt", 1, 0, "Formatter", ["one byte each up to", "256 rows, two beyond;", "spectrum number"],
            role="own")
    d.block("dma", 2, 0, "PCIe DMA", [r"$2\ \mathrm{B} \times CS$"], role="port")
    d.block("upd", 3, 0, "RK3399 updates", ["two per column into", "the difference map"], role="soft")
    for a, b in (("col", "fmt"), ("fmt", "dma"), ("dma", "upd")):
        d.link(a, b)
    return d


def hbins():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.9, gap_x=0.24, legend_rows=1,
                verdict="Not decided: one of two stream forms, inside the 300 MB/s budget; also the front end's test "
                        "output", verdict_kind="open")
    d.block("lev", 0, 0, "Levels", ["natural order"], role="own")
    d.block("fmt", 1, 0, "Formatter", ["one level byte per", "bin of the span;", "spectrum number"], role="own")
    d.block("dma", 2, 0, "PCIe DMA", [r"$1.6\ \mathrm{B} \times f_{s,c}$:", "125 or 250 MB/s"], role="port")
    d.block("cols", 3, 0, "Bins to columns", [r"$C$, zoom and range", "change freely"], role="soft")
    d.block("upd", 4, 0, "Updates", ["two per column", "and spectrum"], role="soft")
    for a, b in (("lev", "fmt"), ("fmt", "dma"), ("dma", "cols"), ("cols", "upd")):
        d.link(a, b)
    return d


def h_oosdep():
    d = Diagram(4, 2, cell_w=1.5, cell_h=0.86, gap_x=0.3, gap_y=0.42, legend_rows=2,
                verdict="Not decided: OOS already has most of option H's host side, for its waveforms",
                verdict_kind="open")
    d.block("pairs", 0, 0, "H-pairs stream", ["two row indices", "per column"], role="port")
    d.block("dep", 1, 0, "Deposit workers", ["A53 cores: spans per", "column from minimum", "and maximum pairs"],
            role="soft")
    d.block("map", 2, 0, "Phosphor map", ["hit counts per pixel,", "970 × 448 per", "channel"], role="memory")
    d.block("gpu", 3, 0, "oos-gpu", ["uploads 16-bit", "hit-count maps", "and colours them"], role="soft")
    d.block("dec", 2, 1, "Decay pass", ["over the map"], role="soft")
    d.link("pairs", "dep")
    d.link("dep", "map")
    d.link("map", "gpu")
    d.link("map", "dec", sa="b", sb="t", fa=0.3, fb=0.3)
    d.link("dec", "map", sa="t", sb="b", fa=0.7, fb=0.7, kind="feedback")
    return d


def option_p():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.44, legend_rows=3,
                verdict="Tight (P1); built after option H, adapted from fosphor's core once its licence is cleared",
                verdict_kind="limited")
    d.block("fe", 0, 0, "FFT engine", ["window, FFT,", r"$|X|^2$"], role="own")
    d.block("lev", 1, 0, "Levels", ["leading zeros and a", r"$\log_2$ table, as in", "f15_logpwr.v"], role="own")
    nb = d.block("nob", 2, 0, "Natural order", ["buffer, one", "per engine"], role="memory")
    pk = d.block("peak", 3, 0, "Column peak", ["largest bin; added", "in f15_core.v"], role="own")
    d.block("row", 4, 0, "Row", ["f15_binmap.v:", "one DSP, 128 or", "256 rows"], role="own")
    tr = d.block("tr", 0, 1, "Traces", ["f15_avg.v and", "f15_maxhold.v on", "the column levels"], role="own")
    d.block("rng", 1, 1, "Random bits", ["rng.v: four", "LFSRs, dither"], role="own")
    rise = d.block("rise", 2, 1, "Rise and decay", ["f15_rise_decay.v:", "one DSP per update;",
                                                     r"$k_r$, $k_d$ registers"], role="own")
    d.block("histo", 3, 1, "Map banks", ["f15_histo_mem.v:", "9-bit cells, 4K × 9,", "even and odd"],
            role="memory")
    d.block("eo", 4, 1, "Even and odd", ["f15_eoseq.v:", "alternate clocks"], role="own")
    d.block("gpu", 1, 2, "oos-gpu", ["texture, linear", "filtering, palette", "in a shader"], role="soft")
    d.block("dma", 2, 2, "PCIe DMA", ["8 bits per cell at", "the display rate:", "0.5–4.4 MB/s"], role="port")
    scan = d.block("scan", 3, 2, "Decay scan", [r"a row every $m$", "spectra; also", "the readout"], role="own")
    for a, b in (("fe", "lev"), ("lev", "nob"), ("nob", "peak"), ("peak", "row")):
        d.link(a, b)
    d.link("row", "eo", sa="b", sb="t")
    d.link("eo", "histo", sa="l", sb="r")
    d.link("histo", "rise", sa="l", sb="r", fa=0.68, fb=0.68)
    d.link("rise", "histo", fa=0.32, fb=0.32, kind="feedback")
    d.link("rng", "rise", kind="control")
    y01 = nb.y - d.gy / 2
    d.link("peak", "tr", sa="b", sb="t", fa=0.2, via=[(cx(pk, 0.2), y01), (cx(tr), y01)])
    d.link("histo", "scan", sa="b", sb="t", fa=0.55, fb=0.55)
    y12 = scan.y + scan.h + d.gy / 2
    d.link("scan", "rise", sa="t", sb="b", fa=0.15, kind="control", via=[(cx(scan, 0.15), y12), (cx(rise), y12)])
    d.link("scan", "dma", sa="l", sb="r")
    d.link("dma", "gpu", sa="l", sb="r")
    return d


def p_log20():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=2,
                                verdict=r"Required: $|X|^2$ from the FFT engine, squares on the top 18 bits, one more "
                        "normaliser stage", verdict_kind="good")
    d.block("f16", 0, 0, "16-bit input", ["noise per bin", "0.38–1.09 LSB rms;", "rounding 0.29 LSB"],
            role="problem")
    d.block("sq16", 1, 0, "Squares", [r"$|X|^2$ in two", "DSP slices"], role="own")
    d.block("nm16", 2, 0, "Normaliser", ["leading zeros,", "random fill"], role="own")
    d.block("tb16", 3, 0, "Log table", ["2048 entries,", "one BRAM36"], role="memory")
    d.block("lv16", 4, 0, "Level", ["floor mostly", "rounding"], role="own")
    d.block("f20", 0, 1, "20-bit input", ["noise per bin", "6–17 LSB"], role="own")
    d.block("sq20", 1, 1, "Squares", ["in the FFT engine:", "top 18 bits,", "one DSP each"], role="own")
    d.block("nm20", 2, 1, "Normaliser", ["one more stage"], role="own")
    d.block("tb20", 3, 1, "Log table", ["stays"], role="memory")
    d.block("lv20", 4, 1, "Level", ["to the rows"], role="own")
    for s in ("16", "20"):
        for a, b in (("f", "sq"), ("sq", "nm"), ("nm", "tb"), ("tb", "lv")):
            d.link(a + s, b + s)
    legend_in(d, 2)
    return d


def p_wf():
    d = Diagram(3, 1, cell_w=1.9, cell_h=0.86, gap_x=0.36, legend_rows=1,
                verdict="Optional: fosphor's waterfall module would give a spectrogram",
                verdict_kind="open")
    d.block("lev", 0, 0, "Levels", ["per bin, in", "natural order"], role="own")
    d.block("wf", 1, 0, "Waterfall lines", ["f15_wf_agg.v: maximum", "or average over", "several spectra"],
            role="own")
    d.block("sg", 2, 0, "Spectrogram", ["optional"], role="soft")
    d.link("lev", "wf")
    d.link("wf", "sg", kind="optional")
    return d


def rule():
    d = Diagram(3, 3, cell_w=1.9, cell_h=0.78, gap_x=0.36, gap_y=0.5, legend_rows=1,
                verdict="Not decided: the winner depends on four numbers still to be measured; option H is built "
                        "first", verdict_kind="open")
    d.block("meas", 0, 0, "Measure first", [r"$r_s$ of one A72 core;", "the CPU time the", "interface leaves"],
            role="soft")
    d.block("h", 2, 0, "Option H", ["counts on", "the RK3399"], role="soft")
    d.block("fpga", 0, 1, "Map in the FPGA", ["option P or F"], role="own")
    d.block("p", 2, 1, "Option P", ["brightness in", "the FPGA"], role="own")
    d.block("f", 2, 2, "Option F", ["counts in", "the FPGA"], role="own")
    d.link("meas", "h", label="updates keep up with margin,\nno spectra lost under full load")
    d.link("meas", "fpga", sa="b", sb="t", label="if not, or if the FPGA's map sizes are acceptable\n"
                                                  "and the POI must hold whatever the host does", label_side="right")
    d.link("fpga", "p", label="brightness law acceptable")
    d.link("fpga", "f", sa="b", sb="l", label="exact densities or\nvertical connection wanted")
    return d


def bench():
    d = Diagram(3, 2, cell_w=1.9, cell_h=0.86, gap_x=0.36, gap_y=0.42, legend_rows=2,
                verdict="Required: the first number to measure, today under OOS and with no own image",
                verdict_kind="good")
    d.block("rep", 0, 0, "Replayed rows", ["row pairs with the", "statistics of the", "noise floor"], role="soft")
    upd = d.block("upd", 1, 0, "Scattered updates", ["on one or two", "A72 cores"], role="soft")
    d.block("res", 2, 0, "Result", [r"$r_s$ per core; whether", "the update budget", "holds for H1 and H2"],
            role="soft")
    ui = d.block("ui", 0, 1, "OOS interface", ["running or not:", "its spare CPU time"], role="soft")
    d.block("map", 1, 1, "Difference maps", ["512 and 1024 columns,", "16-bit cells:", "256 KiB to 1 MiB"],
            role="memory")
    d.link("rep", "upd")
    d.link("upd", "res")
    d.link("upd", "map", sa="b", sb="t", fa=0.45, fb=0.45)
    d.link("map", "upd", sa="t", sb="b", fa=0.8, fb=0.8, kind="feedback")
    ym = upd.y - d.gy / 2
    d.link("ui", "upd", sa="t", sb="b", fb=0.12, kind="control", via=[(cx(ui), ym), (cx(upd, 0.12), ym)])
    return d


def proto():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.86, gap_x=0.24, gap_y=0.42, legend_rows=2,
                verdict="Chosen: done now, with no own image; its outputs become the reference for the FPGA",
                verdict_kind="good")
    d.block("rec", 0, 0, "Raw records", ["stock FPGA, up to", "125 Mpts: 0.1 s at", "1.25 GSa/s"], role="stock")
    d.block("mix", 1, 0, "Mixer", ["the span to zero", "frequency"], role="soft")
    d.block("dec", 2, 0, "CIC and FIR", ["decimation"], role="soft")
    d.block("fft", 3, 0, "Window, FFT", [r"$|X|^2$"], role="soft")
    d.block("lev", 4, 0, "Levels", ["levels in dB,", "rows"], role="soft")
    d.block("rast", 4, 1, "Rasterisation", ["runs per column"], role="soft")
    d.block("diff", 3, 1, "Difference map", ["two updates per", "run; running sums"], role="soft")
    d.block("pers", 2, 1, "Persistence", ["density, colour"], role="soft")
    d.block("ref", 1, 1, "Reference", ["for the FPGA", "later"], role="soft")
    d.block("dir", 3, 2, "Direct count", ["cell by cell"], role="soft")
    for a, b in (("rec", "mix"), ("mix", "dec"), ("dec", "fft"), ("fft", "lev")):
        d.link(a, b)
    d.link("lev", "rast", sa="b", sb="t")
    d.link("rast", "diff", sa="l", sb="r")
    d.link("diff", "pers", sa="l", sb="r")
    d.link("pers", "ref", sa="l", sb="r")
    d.link("rast", "dir", sa="b", sb="r")
    d.link("diff", "dir", sa="b", sb="t", fa=0.3, fb=0.3, kind="control", both=True, label="equal exactly")
    legend_in(d, 3, rename={"soft": "Software, offline prototype"})
    return d


def poi():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.9, gap_x=0.24, top_extra=0.32, legend_rows=2,
                verdict="Required: detection probability 1 for bursts longer than the minimum duration for 100 % POI",
                verdict_kind="good")
    gen = d.block("gen", 0, 0, "Generator", ["the S models' own,", "in burst mode, or", "an external one"],
                  role="signal")
    d.block("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("img", 2, 0, "Analyser image", ["front end, FFT,", "levels"], role="own")
    d.block("map", 3, 0, "Density map", ["option H first,", "then P or F"], role="soft")
    cnt = d.block("cnt", 4, 0, "Count", ["bursts seen", "against bursts", "sent"], role="soft")
    for a, b in (("gen", "adc"), ("adc", "img"), ("img", "map"), ("map", "cnt")):
        d.link(a, b)
    yt = gen.y + gen.h + 0.14
    d.link("gen", "cnt", sa="t", sb="t", kind="control", label="number and length of the bursts sent",
           via=[(cx(gen), yt), (cx(cnt), yt)])
    return d


def iq():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.92, gap_x=0.24, gap_y=0.42, legend_rows=2,
                verdict="Optional: 6,064 LUTs and 6 BRAM36; with it F2 and H1 are tight and F's map drops to "
                        "512 × 192", verdict_kind="limited")
    d.block("dec", 0, 0, "Decimation", ["complex samples:", r"$4\ \mathrm{B} \times f_{s,c}$ =", "312.5 MB/s at",
                                        r"$R_\mathrm{tot}$ = 16"], role="own")
    d.block("cap", 1, 0, "Capture logic", ["1,500 LUTs,", "4 BRAM36; pre- and", "post-trigger lengths"],
            role="own")
    d.block("ctl", 2, 0, "DDR3 controller", ["×16: 4,564 LUTs,", "2 BRAM36"], role="own")
    d.block("ddr", 3, 0, "DDR3", ["512 MiB: 1.7 s,", "256 MiB: 0.86 s", r"at $R_\mathrm{tot}$ = 16;", "half at 8"],
            role="memory")
    d.block("dma", 4, 0, "PCIe DMA", ["the record to", "the RK3399"], role="port")
    d.block("trig", 1, 1, "Mask trigger", ["fires on a mask", "violation"], role="own")
    d.block("ana", 4, 1, "Record analysis", ["the RK3399 corrects", "the droop with the", "half-band front end"],
            role="soft")
    for a, b in (("dec", "cap"), ("cap", "ctl"), ("ctl", "ddr"), ("ddr", "dma")):
        d.link(a, b)
    d.link("trig", "cap", sa="t", sb="b", kind="control")
    d.link("dma", "ana", sa="b", sb="t")
    return d


def mask():
    d = Diagram(3, 2, cell_w=1.9, cell_h=0.86, gap_x=0.36, gap_y=0.42, legend_rows=2,
                verdict="Chosen: 500 LUTs and 1 BRAM36; fires on a mask violation within one spectrum",
                verdict_kind="good")
    d.block("lev", 0, 0, "Column levels", ["from the", "column logic"], role="own")
    d.block("trig", 1, 0, "Mask trigger", ["500 LUTs, 600", "flip-flops, 1 BRAM36"], role="own")
    d.block("iq", 2, 0, "I/Q capture", ["pre- and post-", "trigger record"], role="own")
    d.block("aux", 2, 1, "AUX OUT", ["one FPGA output", "behind a 3.3 V buffer"], role="port")
    d.link("lev", "trig")
    d.link("trig", "iq", kind="control")
    d.link("trig", "aux", sa="b", sb="l", kind="optional")
    return d


def traces():
    d = Diagram(4, 2, cell_w=1.5, cell_h=0.86, gap_x=0.3, gap_y=0.42, legend_rows=2,
                verdict="Chosen: 600 LUTs and 1 BRAM36 per 512 columns; markers keep the levels' full resolution",
                verdict_kind="good")
    d.block("lev", 0, 0, "Column levels", ["full resolution", "of the levels"], role="own")
    mx = d.block("max", 1, 0, "Maximum hold", ["per column"], role="own")
    av = d.block("avg", 1, 1, "Average", ["per column"], role="own")
    mem = d.block("mem", 2, 0, "Trace memory", ["72 bits per column,", "1 BRAM36 per", "512 columns"],
                  role="memory", rowspan=2)
    d.block("mk", 3, 0, "Markers", ["read levels finer", "than a row"], role="soft", rowspan=2)
    d.link("lev", "max")
    d.link("lev", "avg", sa="b", sb="l")
    d.link("max", "mem", fb=fy(mem, cy(mx)))
    d.link("avg", "mem", fb=fy(mem, cy(av)))
    d.link("mem", "mk")
    legend_in(d, 2)
    return d


def mho():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.9, gap_x=0.24, gap_y=0.42, legend_rows=2,
                verdict="Fits, with more room: a map several times the DHO's size comes within reach; option H "
                        "unchanged", verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["4 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["16 samples per", "clock at 250 MHz"], role="own")
    d.block("fe", 2, 0, "Front end", [r"$R_\mathrm{tot}$ = 16,", r"$f_{s,c}$ = 250 MSa/s,", "about 200 MHz span"],
            role="own")
    d.block("fft", 3, 0, "FFT", ["100 % POI from", r"6.1 µs at $N$ = 1024"], role="own")
    d.block("map", 4, 0, "Map in the FPGA", ["XC7K160T: 3.4 times", "the block RAM"], role="memory")
    d.block("h", 4, 1, "Option H", ["the same RK3399,", "unchanged"], role="soft")
    d.block("load", 1, 1, "Image load", ["3.0 s from a file,", "no flash write"], role="soft")
    for a, b in (("adc", "cap"), ("cap", "fe"), ("fe", "fft"), ("fft", "map")):
        d.link(a, b)
    d.link("fft", "h", sa="b", sb="l")
    d.link("load", "cap", sa="t", sb="b", kind="control")
    return d


def _labelled(cols, rows, verdict, kind, **kw):
    """Diagram in the "labelled" layout of flow_style.PRESETS, which leaves room for a two-line interface label on
    every arrow; the same helper as in flow_main_a.py."""
    p = dict(PRESETS["labelled"])
    p.update(kw)
    return Diagram(cols, rows, verdict=verdict, verdict_kind=kind, **p)


def zone_trigger():
    """Section 14, the MXR-style zone trigger: eight zones in bin and level, each "must intersect" or "must not
    intersect", tested on every bin with a 12-bit copy of the level taken before the row is clipped, and ANDed once
    per spectrum. The host writes the zone edges as bin indices and level codes. Costs from rtsa_zone_trigger.py."""
    d = _labelled(4, 3, "Fits in every design point: eight zones for 700–1,300 LUTs, no DSP or BRAM; decides once per "
                        "spectrum", "good", legend_rows=2)
    d.block("fft", 0, 1, "FFT", ["one or two", "engines"], role="own")
    d.block("lev", 1, 1, "Level in dB", [r"$10\,\log_{10}|X|^2$", "per bin"], role="own")
    d.block("zt", 2, 1, "Zone tests", ["8 zones: bin and", "level in range,", "sticky hit flag"], role="own")
    d.block("trig", 3, 1, "Trigger", ["AND over the", "enabled zones"], role="own")
    d.block("map", 1, 2, "Density map", ["as in options", "F, H and P"], role="own")
    d.block("iq", 3, 2, "I/Q capture", ["pre- and post-", "trigger record"], role="own")
    d.block("reg", 2, 0, "Zone registers", ["bin and level", "edges, must or", "must not, enable"], role="own")
    d.block("oos", 1, 0, "OOS", ["converts drawn", "zones to bins", "and level codes"], role="soft")
    d.block("aux", 3, 0, "AUX OUT", ["FPGA output,", "3.3 V buffer"], role="port")
    d.link("fft", "lev", label="1 or 2 bins\nper clock")
    d.link("lev", "zt", label="12-bit copy\nper bin")
    d.link("zt", "trig", label="8 hit flags\nper spectrum")
    d.link("lev", "map", sa="b", sb="t", label="row, clipped\nper bin")
    d.iface("oos", "reg", I.REGS)
    d.link("reg", "zt", sa="b", sb="t", kind="control", label="edges, flags\nper zone")
    d.link("trig", "iq", sa="b", sb="t", kind="control", label="trigger\nper spectrum", label_side="left")
    d.link("trig", "aux", sa="t", sb="b", kind="optional", label="trigger\nper spectrum", label_side="left")
    return d

def s14_xseries():
    """Section 14: the X-Series' resolution bandwidth as the plan reads its manual's tables (an inference): a fixed
    transform length and hop, the RBW list a list of window lengths, shorter windows padded with zeros."""
    d = _labelled(4, 2, "Not the main RBW list: with a fixed hop the POI product grows as the window shortens; "
                        "used for the half window", "limited", legend_rows=2)
    d.block("fe", 0, 0, "Front end", ["complex samples"], role="own")
    d.block("win", 1, 0, "Window", ["one length from", "the RBW list"], role="own")
    d.block("pad", 2, 0, "Zero padding", ["up to the", "fixed length"], role="own")
    d.block("fft", 3, 0, "FFT engine", ["fixed length,", "fixed hop"], role="problem")
    d.block("oos", 1, 1, "OOS", ["picks the RBW"], role="soft")
    d.block("map", 3, 1, "Levels, map", ["the same points", "for every RBW"], role="own")
    d.link("fe", "win", label="complex\nsamples")
    d.link("win", "pad", label="short\nframe")
    d.link("pad", "fft", label="padded\nframe")
    d.link("fft", "map", sa="b", sb="t", label="bins\nper hop")
    d.link("oos", "win", sa="t", sb="b", kind="control", label="window\nlength")
    return d


def s14_runlen():
    """Section 14: a run-time FFT length. A radix-2^2 pipeline built for N_max computes N_max/4^j when the samples
    enter j stage pairs later; the window table is read at a stride of 4^j. The host picks the length."""
    d = _labelled(4, 2, r"Take: one engine computes $N_\mathrm{max}/4^j$ at run time; the hop follows the length, so "
                        "every length keeps the same POI product", "good", legend_rows=2)
    d.block("fe", 0, 0, "Front end", ["complex samples"], role="own")
    d.block("entry", 1, 0, "Entry point", ["samples enter", r"$j$ stage pairs", "later"], role="own")
    d.block("fft", 2, 0, "FFT engine", [r"built for $N_\mathrm{max}$;", "the pairs after", "the entry point"],
            role="own")
    d.block("map", 3, 0, "Levels, map", ["spectra every", "half length"], role="own")
    d.block("oos", 1, 1, "OOS", ["length from", "the RBW list"], role="soft")
    d.block("tab", 2, 1, "Window table", ["read at a", r"stride of $4^j$"], role="memory")
    d.link("fe", "entry", label="complex\nsamples")
    d.link("entry", "fft", label="into stage\n" r"pair $j$")
    d.link("fft", "map", label="bins of\nthe length")
    d.link("oos", "entry", sa="t", sb="b", kind="control", label="entry\npoint")
    d.link("oos", "tab", kind="control", label="stride")
    d.link("tab", "fft", sa="t", sb="b", label="window\nvalues")
    return d


def s14_halfwin():
    """Section 14: the half window. A Hann window over the first half of the frame, zeros after it, at the same N
    and hop: twice the RBW; it fills the factor-2 gaps between the run-time lengths."""
    d = _labelled(4, 2, "Take: twice the RBW at the same length and hop, filling the gaps between the run-time "
                        "lengths", "good", legend_rows=2, legend_ncol=2)
    d.block("fe", 0, 0, "Front end", ["complex samples"], role="own")
    d.block("win", 1, 0, "Window", ["Hann over the", "first half,", "zeros after it"], role="own")
    d.block("fft", 2, 0, "FFT engine", ["same length,", "same hop"], role="own")
    d.block("map", 3, 0, "Levels, map", ["twice the RBW"], role="own")
    d.block("oos", 0, 1, "OOS", ["full or half", "window"], role="soft")
    d.block("gate", 1, 1, "Gate", ["zeros the", "coefficients of", "the second half"], role="own")
    d.link("fe", "win", label="complex\nsamples")
    d.link("win", "fft", label="windowed\nframe")
    d.link("fft", "map", label="bins\nper hop")
    d.link("oos", "gate", kind="control", label="half\nmode")
    d.link("gate", "win", sa="t", sb="b", kind="control", label="gated\ncoefficients")
    return d


def s14_persist():
    """Section 14, Eq. (31): the X-Series' persistence law on the RK3399 in options F and H. A hit cell takes the
    latest frame's density as its colour at full opacity; a cell not hit keeps its colour and fades."""
    d = _labelled(4, 2, "Take, as a second mode: the colour tells how often within a frame, the opacity how long ago",
                  "good", legend_rows=1)
    d.block("hits", 0, 0, "Hit counts", ["per cell, from", "option F or H"], role="soft")
    d.block("test", 1, 0, "Cell hit?", ["in this frame"], role="soft")
    d.block("new", 2, 0, "New colour", [r"$c_k = h_k/n_k$,", r"$a_k = 1$"], role="soft")
    d.block("fade", 2, 1, "Fade", [r"$c_k = c_{k-1}$;", r"$a_k$ drops by", r"$\Delta t/\tau$"], role="soft")
    d.block("draw", 3, 0, "Draw", ["palette and", "opacity"], role="soft")
    d.link("hits", "test", label=r"$h_k$ of $n_k$" "\nspectra")
    d.link("test", "new", label="hit")
    d.link("test", "fade", sa="b", sb="l", label="no hit")
    d.link("new", "draw", label="colour,\nopacity")
    d.link("fade", "draw", sb="b", label="colour,\nopacity")
    return d


def s14_trigcrit():
    """Section 14, Eq. (32): the trigger criteria and the duration qualifier from the zone trigger's result t_s:
    the edges Enter and Leave, a run counter q_s, and thresholds Q1 and Q2 counted in spectra."""
    d = _labelled(4, 2, "Take: all six criteria and the duration qualifiers come from one result per spectrum",
                  "good", legend_rows=1)
    d.block("zt", 0, 0, "Zone trigger", ["one result", r"$t_s$ per spectrum"], role="own")
    d.block("edge", 1, 0, "Edges", ["Enter and", "Leave"], role="own")
    d.block("crit", 2, 0, "Criteria", ["Inside, Outside,", "Enter, Leave and", "their sequences"], role="own")
    d.block("iq", 3, 0, "I/Q capture", ["or AUX OUT"], role="own")
    d.block("run", 1, 1, "Run counter", [r"$q_s$: spectra", r"since $t$ became", "true"], role="own")
    d.block("qual", 2, 1, "Qualifier", ["the run against", r"$Q_1$ and $Q_2$"], role="own")
    d.link("zt", "edge", label=r"$t_s$ and" "\n" r"$t_{s-1}$")
    d.link("edge", "crit", label="Enter,\nLeave")
    d.link("crit", "iq", kind="control", label="trigger")
    d.link("zt", "run", sa="b", sb="l", label=r"$t_s$")
    d.link("run", "qual", label=r"$q_s$")
    d.link("qual", "crit", sa="t", sb="b", kind="control", label="duration\nmet")
    return d


def s14_leveltrig():
    """Section 14: a level trigger on the I/Q samples, I^2 + Q^2 against a threshold at every sample, in the MXR's two
    modes: a level mode, which is the comparison itself, and an edge mode that re-arms only at a second threshold
    (a hysteresis in dB, an option). It starts the I/Q capture, drives AUX OUT or marks the time of an event in the
    waterfall. It does not select frequencies."""
    d = _labelled(4, 3, "Take: decides at every sample, by level or by edge with hysteresis, but cannot pick "
                        "frequencies within the span", "good", legend_rows=2)
    d.block("fe", 0, 1, "Front end", ["I/Q samples"], role="own")
    d.block("mag", 1, 1, "Magnitude", [r"$I^2 + Q^2$", "in DSP slices"], role="own")
    d.block("cmp", 2, 1, "Compare", ["against the", "threshold;", "hold-off"], role="own")
    d.block("reg", 2, 0, "Registers", ["two thresholds,", "mode, output"], role="own")
    d.block("edge", 2, 2, "Edge mode", ["re-arms at a", "second level,", "hysteresis in dB"], role="own")
    d.block("iq", 3, 0, "I/Q capture", ["starts the", "record"], role="own")
    d.block("aux", 3, 1, "AUX OUT", ["leaves the", "instrument"], role="port")
    d.block("wf", 3, 2, "Waterfall", ["marks the time", "of the event"], role="soft")
    d.link("fe", "mag", label="I/Q per\nsample")
    d.link("mag", "cmp", label="magnitude\nper sample")
    d.link("reg", "cmp", sa="b", sb="t", kind="control", label="threshold")
    d.link("edge", "cmp", sa="t", sb="b", kind="optional", label="re-arm\nthreshold")
    d.link("cmp", "iq", fa=0.8, kind="control", label="start", label_at=2)
    d.link("cmp", "aux", kind="optional", label="trigger")
    d.link("cmp", "wf", fa=0.2, kind="optional", label="event\ntime", label_at=1)
    return d


def s14_ch2():
    """Section 14: a second input channel needs its own front end, FFT engines, natural-order buffers and level
    stage; every design point then exceeds the limit, so the plan leaves it to the MHO900."""
    d = _labelled(4, 2, "Not taken: a second front end, engines and buffers exceed the limit in every design point; "
                        "left to the MHO900", "bad", legend_rows=1)
    d.block("adc", 0, 0, "ADC capture", ["two channels"], role="own")
    d.block("fe1", 1, 0, "Front end", ["first channel"], role="own")
    d.block("fft1", 2, 0, "FFT engines", ["and their", "natural-order", "buffers"], role="own")
    d.block("lev1", 3, 0, "Level stage", ["to the map"], role="own")
    d.block("fe2", 1, 1, "Front end", ["second channel"], role="problem")
    d.block("fft2", 2, 1, "FFT engines", ["and their", "natural-order", "buffers"], role="problem")
    d.block("lev2", 3, 1, "Level stage", ["a second map"], role="problem")
    d.link("adc", "fe1", label="first\nchannel")
    d.link("adc", "fe2", sa="b", sb="l", label="second\nchannel")
    d.link("fe1", "fft1", label="complex\nsamples")
    d.link("fft1", "lev1", label="bins")
    d.link("fe2", "fft2", label="complex\nsamples")
    d.link("fft2", "lev2", label="bins")
    return d


def s14_modes():
    """Section 14, lessons 1 and 2: OOS keeps the two modes apart. Each mode keeps its own settings and gets them back
    on return, only the current mode's controls are shown, and frequencies never pass through the time base."""
    d = _labelled(4, 2, "Take: each mode keeps its own settings and controls, and frequencies never pass through "
                        "the time base", "good", legend_rows=1)
    d.block("sw", 0, 0, "Mode switch", ["scope or", "analyser image"], role="soft")
    d.block("ss", 1, 0, "Settings", ["of the scope,", "kept meanwhile"], role="memory")
    d.block("tb", 2, 0, "Time base", ["scope screens"], role="soft")
    d.block("scr", 3, 0, "Screen", ["only the current", "mode's controls"], role="soft")
    d.block("as", 1, 1, "Settings", ["of the analyser,", "back on return"], role="memory")
    d.block("fx", 2, 1, "Frequency axis", ["labels and masks", "in Hz and dB"], role="soft")
    d.link("sw", "ss", label="scope\nmode")
    d.link("sw", "as", sa="b", sb="l", label="analyser\nmode")
    d.link("ss", "tb", label="time and\nvolts")
    d.link("tb", "scr", label="scope\nscreens")
    d.link("as", "fx", label="frequency\nand level")
    d.link("fx", "scr", sb="b", label="analyser\nscreens")
    return d


def s14_readout():
    """Section 14, lesson 3: RBW, T_100% and lost spectra on screen, with a warning in place of the POI when the
    spectrum numbers show a gap."""
    d = _labelled(4, 2, "Take: the real-time guarantee is shown on screen, and a gap in the spectrum numbers "
                        "turns it into a warning", "good", legend_rows=1)
    d.block("fmt", 0, 0, "Stream formatter", ["numbered", "spectra"], role="own")
    d.block("par", 1, 0, "Host parser", ["counts missing", "numbers"], role="soft")
    d.block("ro", 2, 0, "Readout", ["RBW, shortest", "whole event,", "lost spectra"], role="soft")
    d.block("scr", 3, 0, "Screen", ["readout, or a", "warning on a gap"], role="soft")
    d.block("set", 2, 1, "Settings", ["span, length,", "window"], role="soft")
    d.link("fmt", "par", label="spectra with\nnumbers")
    d.link("par", "ro", label="lost\nspectra")
    d.link("ro", "scr", label="readout")
    d.link("set", "ro", sa="t", sb="b", label="span, length,\nwindow")
    return d


def s14_settings():
    """Section 14, lesson 5: a settings counter in the stream's header. Every change of centre, span, N, window or
    input range advances it and brings a recomputed droop table; the host drops spectra of old settings."""
    d = _labelled(4, 2, "Take: calibration follows every change of settings, and the host drops spectra of old "
                        "settings by their count", "good", legend_rows=2)
    d.block("oos", 0, 0, "OOS", ["a setting", "changes"], role="soft")
    d.block("reg", 1, 0, "Registers", ["centre, span,", "length, window,", "input range"], role="own")
    d.block("cnt", 2, 0, "Settings counter", ["advances on", "every change"], role="own")
    d.block("fmt", 3, 0, "Stream formatter", ["the count in", "every header"], role="own")
    d.block("tab", 1, 1, "Droop table", ["for the new", "settings"], role="memory")
    d.block("host", 2, 1, "Host parser", ["drops spectra", "of old settings"], role="soft")
    d.block("dma", 3, 1, "PCIe DMA", ["spectra to", "the RK3399"], role="port")
    d.iface("oos", "reg", I.REGS)
    d.link("reg", "cnt", kind="control", label="any\nchange")
    d.link("cnt", "fmt", label="settings\ncount")
    d.iface("fmt", "dma", I.PACKETS, sa="b", sb="t", label_side="left")
    d.link("dma", "host", sa="l", sb="r", label="spectra\nand counts")
    d.link("oos", "tab", sa="b", sb="l", kind="control", label="recomputed\ntable")
    return d


def s14_maskedit():
    """Section 14, lesson 8: masks built from a trace, kept relative to the centre and the top of the level range,
    saved by name; zones drawn on the density display; both written as bin indices and level codes."""
    d = _labelled(4, 2, "Take: masks come from a trace, stay relative to the centre and the top level, and are saved "
                        "by name", "good", legend_rows=2)
    d.block("tr", 0, 0, "Trace", ["on the screen"], role="soft")
    d.block("ed", 1, 0, "Mask editor", ["from a trace;", "points dragged"], role="soft")
    d.block("mk", 2, 0, "Mask", ["relative to the", "centre and the", "top level"], role="soft")
    d.block("reg", 3, 0, "Registers", ["bins and", "level codes"], role="own")
    d.block("den", 0, 1, "Density display", ["zones drawn", "on it"], role="soft")
    d.block("nm", 2, 1, "Named masks", ["saved and", "loaded by name"], role="memory")
    d.block("trig", 3, 1, "Mask trigger", ["or the zone", "trigger"], role="own")
    d.link("tr", "ed", label="trace\npoints")
    d.link("ed", "mk", label="mask\npoints")
    d.iface("mk", "reg", I.REGS)
    d.link("reg", "trig", sa="b", sb="t", kind="control", label="mask or\nzones")
    d.link("den", "ed", sb="b", label="drawn\nzones")
    d.link("mk", "nm", sa="b", sb="t", both=True, label="files")
    return d


def s14_waterfall():
    """Section 14, lesson 9: a waterfall of the traces with a history to step back through and markers on the line
    shown, on the host; option P can use fosphor's waterfall module."""
    d = _labelled(4, 2, "Take, as a target of the plan: a history in host memory and markers on the line shown",
                  "good", legend_rows=2)
    d.block("tr", 0, 0, "Traces", ["maximum hold", "or average"], role="own")
    d.block("hist", 1, 0, "History", ["lines to step", "back through"], role="memory")
    d.block("wf", 2, 0, "Waterfall", ["lines in time,", "level in colour"], role="soft")
    d.block("scr", 3, 0, "Screen", ["waterfall under", "the spectrum"], role="soft")
    d.block("p", 0, 1, "Option P", ["fosphor's", "waterfall module"], role="own")
    d.block("ln", 2, 1, "Line shown", ["by number or", "start time"], role="soft")
    d.block("mk", 3, 1, "Markers", ["on the line", "shown"], role="soft")
    d.link("tr", "hist", label="lines via\nthe DMA")
    d.link("hist", "wf", label="lines in\ntime")
    d.link("wf", "scr", label="image")
    d.link("p", "hist", sb="b", fb=0.3, kind="optional", label="aggregated\nlines")
    d.link("hist", "ln", sa="b", sb="l", fa=0.7, label="chosen\nline")
    d.link("ln", "mk", label="levels")
    d.link("mk", "scr", sa="t", sb="b", label="readings")
    return d


def s14_save():
    """Section 14, lesson 10: saving what is shown, with its settings and the frequency the NCO's phase increment
    gives, not the one asked for."""
    d = _labelled(4, 2, "Take, as a target of the plan: each file carries its settings and the frequency the NCO "
                        "realises", "good", legend_rows=2, legend_ncol=2)
    d.block("res", 0, 0, "Results", ["map, traces,", "waterfall, I/Q"], role="soft")
    d.block("wr", 1, 0, "File writer", ["each result with", "its settings"], role="soft")
    d.block("fl", 2, 0, "Files", ["on the scope or", "a computer"], role="memory")
    d.block("pc", 3, 0, "Computer", ["opens results", "with settings"], role="host")
    d.block("set", 0, 1, "Settings", ["centre, span,", "RBW, length,", "window, scale"], role="soft")
    d.block("nco", 2, 1, "NCO frequency", ["as the phase", "increment", "realises it"], role="soft")
    d.link("res", "wr", label="what is\nshown")
    d.link("wr", "fl", label="files")
    d.link("fl", "pc", label="files")
    d.link("set", "wr", sb="b", fb=0.3, label="settings")
    d.link("nco", "wr", sa="l", sb="b", fb=0.7, label="frequency")
    return d

def s14_remote():
    """Section 14, lesson 13: every setting and every result reachable remotely through OOS's SCPI server, with a
    query for the valid range of each setting."""
    d = _labelled(4, 2, "Take: every setting and result reachable over SCPI, each setting with a query for its valid "
                        "range", "good", legend_rows=3, legend_ncol=2)
    d.block("pc", 0, 0, "Computer", ["scripts and", "programs"], role="host")
    d.block("scpi", 1, 0, "SCPI server", ["in OOS"], role="soft")
    d.block("set", 2, 0, "Settings", ["values and", "valid ranges"], role="soft")
    d.block("reg", 3, 0, "Registers", ["of the FPGA", "image"], role="own")
    d.block("res", 1, 1, "Results", ["map, traces,", "I/Q, counts"], role="soft")
    d.block("dma", 2, 1, "PCIe DMA", ["streams to", "the RK3399"], role="port")
    d.block("fpga", 3, 1, "FPGA image", ["map engines,", "traces, I/Q"], role="own")
    d.link("pc", "scpi", both=True, label="SCPI over\nthe network")
    d.link("scpi", "set", both=True, label="set, read,\nrange query")
    d.iface("set", "reg", I.REGS)
    d.link("reg", "fpga", sa="b", sb="t", kind="control", label="settings", label_side="left")
    d.iface("fpga", "dma", I.PACKETS, sa="l", sb="r")
    d.link("dma", "res", sa="l", sb="r", label="results")
    d.link("res", "scpi", sa="t", sb="b", label="results\non query", label_side="left")
    return d


def s14_iqmag():
    """Section 14, lesson 14: after an I/Q capture, OOS draws the record's magnitude in dBm against time, so that the
    level trigger's threshold is set from what the instrument itself shows."""
    d = _labelled(4, 2, "Take: the level trigger is set from the captured record's magnitude in dBm", "good",
                  legend_rows=2)
    d.block("cap", 0, 0, "I/Q capture", ["a record", "in DDR3"], role="own")
    d.block("dma", 1, 0, "PCIe DMA", ["record to", "the RK3399"], role="port")
    d.block("plot", 2, 0, "Magnitude", [r"$I^2 + Q^2$ in dBm", "against time"], role="soft")
    d.block("scr", 3, 0, "Screen", ["the user reads", "a level"], role="soft")
    d.block("lt", 3, 1, "Level trigger", ["threshold", "in dBm"], role="own")
    d.link("cap", "dma", label="I/Q\nrecord")
    d.link("dma", "plot", label="I/Q\nsamples")
    d.link("plot", "scr", label="plot")
    d.link("scr", "lt", sa="b", sb="t", kind="control", label="threshold", label_side="left")
    d.link("lt", "cap", sa="l", sb="b", kind="control", label="starts the next record")
    return d


DIAGRAMS = {
    "rt_image_swap": image_swap,
    "rt_r8": r8,
    "rt_span250": span250,
    "rt_infra": infra,
    "rt_nob": nob,
    "rt_bitrev": bitrev,
    "rt_fe_b": fe_b,
    "rt_fe_c": fe_c,
    "rt_fe_d": fe_d,
    "rt_fe_e": fe_e,
    "rt_pv_snap": pv_snap,
    "rt_pv_hop": pv_hop,
    "rt_rast_vc": rast_vc,
    "rt_rast_pt": rast_pt,
    "rt_rast_bin": rast_bin,
    "rt_cell": cell,
    "rt_diff": diff,
    "rt_hostdisp": hostdisp,
    "rt_hostlaw": hostlaw,
    "rt_f": option_f,
    "rt_f_coll": f_coll,
    "rt_flog": flog,
    "rt_f18": f18,
    "rt_fpp": fpp,
    "rt_h": option_h,
    "rt_hpairs": hpairs,
    "rt_hbins": hbins,
    "rt_h_oosdep": h_oosdep,
    "rt_p": option_p,
    "rt_p_log20": p_log20,
    "rt_p_wf": p_wf,
    "rt_rule": rule,
    "rt_bench": bench,
    "rt_proto": proto,
    "rt_poi": poi,
    "rt_iq": iq,
    "rt_mask": mask,
    "rt_traces": traces,
    "rt_mho": mho,
    "rt_zone": zone_trigger,
    "rt_xs_rbw": s14_xseries,
    "rt_runlen": s14_runlen,
    "rt_halfwin": s14_halfwin,
    "rt_persist2": s14_persist,
    "rt_trigcrit": s14_trigcrit,
    "rt_leveltrig": s14_leveltrig,
    "rt_ch2": s14_ch2,
    "rt_modes": s14_modes,
    "rt_readout": s14_readout,
    "rt_settings": s14_settings,
    "rt_maskedit": s14_maskedit,
    "rt_wf": s14_waterfall,
    "rt_save": s14_save,
    "rt_remote": s14_remote,
    "rt_iqmag": s14_iqmag,
}


def main(names=None, preview_dir=None):
    failed = []
    for name, fn in DIAGRAMS.items():
        if names and name not in names:
            continue
        print(name)
        d = fn()
        try:
            d.save(OUT / name)
        except SystemExit as e:
            failed.append(str(e))
            continue
        if preview_dir:
            preview(OUT / f"{name}.png", Path(preview_dir) / f"{name}.png")
    if failed:
        raise SystemExit("; ".join(failed))


if __name__ == "__main__":
    args = sys.argv[1:]
    pdir = None
    if args and args[0].startswith("--preview="):
        pdir = args.pop(0).split("=", 1)[1]
    main(args or None, pdir)
