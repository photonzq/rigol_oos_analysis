"""Flow diagrams of the time-tagger designs: Time_tagging_implementation_plan.md.

Designs: the dedicated tagger image (D1, D2) and the three images beside the scope part (T1-T3); the channel modes
and their lanes; the crossing detector, its hysteresis and its re-arm chain; the interpolator; the tag word, the
records beside the events and the merger; buffering and the output routes; two ways to share the DMA; the histograms
and the AUX OUT pulse; the snippets and the edge map; the error budget; the analog-filter route (rejected); the
calibrations; software walk correction; the constant-fraction discriminator; the stock record cycle (ruled out); tags
from segmented records with the stock FPGA; the MHO900; the delay generator on `AUX OUT` or the AFG
DAC. Drawn with flow_style.py; every figure passes its layout
check before it is saved.

Usage: python flow_tagging.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_style import Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def _cy(d, row):
    """Centre height of a grid row, inches."""
    return d.cell_xy(0, row)[1] + d.ch / 2


def _fr(d, key, y):
    """Fraction along a block's left or right side at height y."""
    b = d.blocks[key]
    return (y - b.y) / b.h


def _bus(d, keys, target, y_bus, label=None, kind="data"):
    """Join the bottoms of several blocks by a line at height y_bus that ends in the bottom of `target`."""
    first, t = d.blocks[keys[0]], d.blocks[target]
    x0, xt = first.x + first.w / 2, t.x + t.w / 2
    d.link(keys[0], target, sa="b", sb="b", via=[(x0, y_bus), (xt, y_bus)], label=label, label_side="below",
           label_at=1, kind=kind)
    for k in keys[1:]:
        b = d.blocks[k]
        d.link(k, (b.x + b.w / 2, y_bus), sa="b", arrow=False, kind=kind)


def _legend_cols(d, ncol):
    """The legend of Diagram.legend, with a set number of columns (for four entries that would not fit in a row)."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from flow_style import FONT_SIZE, LINES, ROLES
    handles = []
    for r in d.used_roles:
        name, edge, fill, ls = ROLES[r]
        handles.append(Patch(facecolor=fill, edgecolor=edge, linestyle=ls, linewidth=1.0, label=name))
    for k in d.used_lines:
        name, color, ls = LINES[k]
        handles.append(Line2D([0], [0], color=color, linestyle=ls, linewidth=1.0, label=name))
    d.legend_artist = d.ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(d.margin / d.width, 0.0),
                                  ncol=ncol, frameon=False, fontsize=FONT_SIZE, handlelength=1.6, handleheight=0.8,
                                  columnspacing=1.2, borderaxespad=0.15)


def _comb(d, src, keys, y_bus, fa=0.8):
    """Feed several blocks of one row from the bottom of `src` through a line at height y_bus."""
    s, last = d.blocks[src], d.blocks[keys[-1]]
    xs, xl = s.x + fa * s.w, last.x + last.w / 2
    d.link(src, keys[-1], sa="b", sb="b", via=[(xs, y_bus), (xl, y_bus)], fa=fa)
    for k in keys[:-1]:
        b = d.blocks[k]
        d.link((b.x + b.w / 2, y_bus), k, sa="t", sb="b")


# -- images ----------------------------------------------------------------------------------------------------------
def arch_own():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.80, gap_x=0.24, gap_y=0.46, bottom_extra=0.34,
                verdict="Recommended: D2 fits at 60 % of the LUTs and 74 % of the BRAM36; D1, without the preview "
                        "scope, fits at 57 % and 68 %", verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["core offsets,", "8 samples", "per clock"])
    d.block("cfd", 1, 0, "CFD", ["650 LUTs,", "8 DSP slices"])
    d.block("det", 2, 0, "Detector", ["four lanes,", "900 LUTs"])
    d.block("int", 3, 0, "Interpolators", ["four: 1,450", "LUTs, 8 BRAM36"])
    d.block("mrg", 4, 0, "Merger", ["and time base:", "1,500 LUTs,", "2 BRAM36"])
    d.block("dma", 5, 0, "PCIe DMA", ["Gen2 ×4"], role="port")
    d.block("bps", 0, 1, "Preview scope", ["only in D2:", "1,750 LUTs,", "5.5 BRAM36"])
    d.block("p1", 2, 1, "Snippets", ["450 LUTs,", "2.5 BRAM36"])
    d.block("p2", 3, 1, "Edge map", ["600 LUTs,", "8 BRAM36"])
    d.block("hist", 4, 1, "Histograms", ["1,800 LUTs,", "13 BRAM36"])
    d.block("rk", 5, 1, "RK3399", ["RAM ring,", "files, network"], role="soft")
    for a, b in (("cap", "cfd"), ("cfd", "det"), ("det", "int"), ("int", "mrg"), ("mrg", "dma")):
        d.link(a, b)
    d.link("cap", "bps", sa="b", sb="t", kind="optional")
    d.link("det", "p1", sa="b", sb="t")
    d.link("int", "p2", sa="b", sb="t")
    d.link("mrg", "hist", sa="b", sb="t")
    d.link("dma", "rk", sa="b", sb="t")
    y_bus = d.blocks["bps"].y - 0.14
    _bus(d, ["bps", "p1", "p2", "hist"], "rk", y_bus, label="read by the host through the DMA")
    return d


def _scope_image(verdict, kind, cfd=False, edge_map=False):
    """T1-T3: the tagger beside the full scope part, with the blocks each design point adds."""
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.80, gap_x=0.24, gap_y=0.40, bottom_extra=0.34, verdict=verdict,
                verdict_kind=kind)
    c = 1 if cfd else 0
    d.block("scope", 1, 0, "Scope's own blocks",
            ["trigger, DDR3 record and read path;", "the normal display (preview P3)"], colspan=3)
    d.block("dma", 5, 0, "PCIe DMA", ["shared by the", "scope and", "the tags"], role="port", rowspan=2)
    d.block("cap", 0, 1, "ADC capture", ["core offsets,", "8 samples", "per clock"])
    if cfd:
        d.block("cfd", 1, 1, "CFD", ["added in T2:", "650 LUTs,", "8 DSP slices"])
    d.block("det", 1 + c, 1, "Detector", ["four lanes,", "900 LUTs"])
    d.block("int", 2 + c, 1, "Interpolators", ["four: 1,450", "LUTs, 8 BRAM36"])
    d.block("mrg", 3 + c, 1, "Merger", ["and time base:", "1,500 LUTs,", "2 BRAM36"])
    d.block("p1", 1 + c, 2, "Snippets", ["450 LUTs,", "2.5 BRAM36"])
    if edge_map:
        d.block("p2", 2 + c, 2, "Edge map", ["added in T3:", "600 LUTs,", "8 BRAM36"], role="problem")
    d.block("hist", 3 + c, 2, "Histograms", ["1,800 LUTs,", "13 BRAM36"])
    d.block("rk", 5, 2, "RK3399, OOS", ["display, RAM", "ring, files"], role="soft")
    chain = ["cap"] + (["cfd"] if cfd else []) + ["det", "int", "mrg"]
    for a, b in zip(chain[:-1], chain[1:]):
        d.link(a, b)
    d.link("cap", "scope", sa="t", sb="l")
    d.link("scope", "dma", fb=_fr(d, "dma", _cy(d, 0)))
    d.link("mrg", "dma", fb=_fr(d, "dma", _cy(d, 1)))
    d.link("dma", "rk", sa="b", sb="t")
    d.link("det", "p1", sa="b", sb="t")
    if edge_map:
        d.link("int", "p2", sa="b", sb="t")
    d.link("mrg", "hist", sa="b", sb="t")
    y_bus = d.blocks["p1"].y - 0.14
    _bus(d, ["p1"] + (["p2"] if edge_map else []) + ["hist"], "rk", y_bus, label="read by the host through the DMA")
    return d


def dp_t1():
    return _scope_image("Fits: T1, the scope part with the tagger, histograms and snippets, at 77 % of the LUTs and "
                        "75 % of the BRAM36", "good")


def dp_t2():
    return _scope_image("Fits: T2, T1 with the CFD added, at 78 % of the LUTs, 22 DSP slices (14 %) and 75 % of the "
                        "BRAM36", "good", cfd=True)


def dp_t3():
    return _scope_image("Tight: T3, T1 with the edge map added; block RAM binds at 79 BRAM36 (83 %), LUTs at 78 %",
                        "limited", edge_map=True)


def modes():
    d = Diagram(5, 3, cell_w=1.15, cell_h=0.66, gap_x=0.30, gap_y=0.36, bottom_extra=0.22,
                verdict="Adopted: four lanes in every mode, up to 625, 312.5 or 156.25 M events/s per channel",
                verdict_kind="good")
    rows = [("One channel", ["8 samples a clock,", r"$T_s$ = 0.8 ns"], ["channel 1"] * 4),
            ("Two channels", ["4 samples each,", r"$T_s$ = 1.6 ns"], ["channel 1"] * 2 + ["channel 2"] * 2),
            ("Four channels", ["or three; 2 samples", r"each, $T_s$ = 3.2 ns"],
             ["channel 1", "channel 2", "channel 3", "channel 4"])]
    for r, (title, lines, lanes) in enumerate(rows):
        d.block(f"m{r}", 0, r, title, lines)
        keys = []
        for i, ch in enumerate(lanes):
            k = f"l{r}{i}"
            d.block(k, 1 + i, r, "Lane", [ch + ",", "two intervals"])
            keys.append(k)
        _comb(d, f"m{r}", keys, d.blocks[f"m{r}"].y - 0.15)
    return d


# -- detection and interpolation -------------------------------------------------------------------------------------
def det_lane4():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.80, gap_x=0.24, gap_y=0.46,
                verdict="Adopted: 900 LUTs and 1,400 flip-flops, no DSP slice or block RAM; crossings two sample "
                        "intervals apart land in different lanes", verdict_kind="good")
    d.block("in", 0, 0, "Samples", ["8 of the clock and", "the last of the", "previous clock"])
    d.block("cmp", 1, 0, "Comparators", ["32 of 12 bit: two", "thresholds, two", "re-arm levels"])
    d.block("lev", 2, 0, "Level registers", ["one set", "per sample"])
    d.block("arm", 3, 0, "Arming chains", ["hysteresis state", "through the", "samples"])
    d.block("sel", 4, 0, "Lane selection", ["four lanes, two", "intervals each"])
    d.block("int", 5, 0, "Interpolators", ["one per lane,", "one crossing", "per clock"], rowspan=2)
    d.block("pipe", 1, 1, "Sample pipeline", ["of the clock's", "samples"])
    d.block("mux", 4, 1, "Pair multiplexers", ["the pair around", "the first crossing"])
    for a, b in (("in", "cmp"), ("cmp", "lev"), ("lev", "arm"), ("arm", "sel")):
        d.link(a, b)
    d.link("sel", "int", fb=_fr(d, "int", _cy(d, 0)))
    d.link("in", "pipe", sa="b", sb="l")
    d.link("pipe", "mux")
    d.link("sel", "mux", sa="b", sb="t", kind="control")
    d.link("mux", "int", fb=_fr(d, "int", _cy(d, 1)))
    return d


def det_hyst():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.80, gap_x=0.30, gap_y=0.50, top_extra=0.22, bottom_extra=0.22,
                verdict=r"Adopted: hysteresis $H$ of about 25 LSB as a start; with both edges, a pulse narrower than "
                        r"$2T_s$ can lose one", verdict_kind="good")
    d.block("pair", 0, 0, "Sample pair", [r"$v_k$ and $v_{k+1}$", "of one lane"], rowspan=2)
    d.block("rt", 1, 0, "Rising test", [r"$v_k < V \leq v_{k+1}$"])
    d.block("ra", 2, 0, "Lane armed?", ["re-armed after", r"a time below $V - H$"])
    d.block("rc", 3, 0, "Rising crossing", ["to the", "interpolator"])
    d.block("ft", 1, 1, "Falling test", ["own threshold"])
    d.block("fa", 2, 1, "Lane armed?", ["own re-arm", "level"])
    d.block("fc", 3, 1, "Falling crossing", ["to the", "interpolator"])
    d.block("tag", 4, 0, "Edge bit", ["in the tag:", "rising or falling;", "both edges", "use both rows"],
            rowspan=2)
    for r, (t, a, c) in enumerate((("rt", "ra", "rc"), ("ft", "fa", "fc"))):
        d.link("pair", t, fa=_fr(d, "pair", _cy(d, r)))
        d.link(t, a)
        d.link(a, c)
        d.link(c, "tag", fb=_fr(d, "tag", _cy(d, r)))
    ra, rc, fa, fc = (d.blocks[k] for k in ("ra", "rc", "fa", "fc"))
    yt = ra.y + ra.h + 0.12
    d.link("rc", "ra", sa="t", sb="t", kind="feedback", label="disarms",
           via=[(rc.x + rc.w / 2, yt), (ra.x + ra.w / 2, yt)])
    yb = fa.y - 0.12
    d.link("fc", "fa", sa="b", sb="b", kind="feedback", label="disarms", label_side="below",
           via=[(fc.x + fc.w / 2, yb), (fa.x + fa.w / 2, yb)])
    return d


def arm_chain():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.78, gap_x=0.40, gap_y=0.50, top_extra=0.22, bottom_extra=0.22,
                verdict="Open: eight logic levels in series may not close at 156.25 MHz; the fallback costs latency, "
                        "not resources", verdict_kind="open")
    d.block("s0", 0, 0, "As planned", ["re-arm state", "from the last clock"])
    d.block("ser", 1, 0, "Serial chain", ["eight logic levels", "in series, one clock"], role="problem")
    d.block("o0", 2, 0, "Armed flags", ["for the samples", "of this clock"])
    d.block("l0", 3, 0, "Lanes", ["crossings", "of this clock"])
    d.block("s1", 0, 1, "Fallback", ["re-arm state", "from the last clock"])
    d.block("pp", 1, 1, "Parallel prefix", ["the same result", "in prefix form"])
    d.block("pipe", 2, 1, "Second stage", ["pipeline register,", "one more clock"])
    d.block("l1", 3, 1, "Lanes", ["crossings, one", "clock later"])
    for a, b in (("s0", "ser"), ("ser", "o0"), ("o0", "l0"), ("s1", "pp"), ("pp", "pipe"), ("pipe", "l1")):
        d.link(a, b)
    o0, s0, pipe, s1 = (d.blocks[k] for k in ("o0", "s0", "pipe", "s1"))
    yt = s0.y + s0.h + 0.12
    d.link("o0", "s0", sa="t", sb="t", kind="feedback", label="state for the next clock",
           via=[(o0.x + o0.w / 2, yt), (s0.x + s0.w / 2, yt)])
    yb = s1.y - 0.12
    d.link("pipe", "s1", sa="b", sb="b", kind="feedback", label="state for the next clock", label_side="below",
           via=[(pipe.x + pipe.w / 2, yb), (s1.x + s1.w / 2, yb)])
    return d


def interpolator():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.72, gap_x=0.24, gap_y=0.42,
                verdict="Adopted: 235 LUTs, 323 flip-flops, 1 DSP slice and 2 BRAM36 per lane; four take 1,450 LUTs "
                        "and 8 BRAM36", verdict_kind="good")
    d.block("in", 0, 0, "Lane input", [r"$v_k$, $v_{k+1}$, $V$", r"and $k$"])
    d.block("dif", 1, 0, "Differences", ["13 bit each"])
    d.block("lz", 2, 0, "Leading one", ["of the", "difference"])
    d.block("sh", 3, 0, "Shift", ["0–12 places,", "both values"])
    d.block("rec", 4, 0, "Reciprocal", ["table, 1,024", "× 18 bit"], role="memory")
    d.block("mul", 5, 0, "Product", ["1 DSP slice,", r"$x$ to 12 bit"])
    d.block("tab", 5, 1, "Bias and core", ["table, 2 × 512", "× 18 bit"], role="memory")
    d.block("add", 4, 1, "Correction", ["add, 16 bit"])
    d.block("asm", 3, 1, "Time assembly", ["18-bit add,", "carry into the", "clock count"])
    d.block("fifo", 2, 1, "Output FIFO", ["512 × 64 bit"], role="memory")
    d.block("mrg", 1, 1, "Merger", ["with the other", "three lanes"])
    d.block("lost", 2, 2, "Lost events", ["32-bit counter"])
    d.block("clk", 3, 2, "Clock count", ["43 bit, in the", "time base"])
    d.block("host", 5, 2, "Host software", ["loads the", "lane tables"], role="soft")
    for a, b in (("in", "dif"), ("dif", "lz"), ("lz", "sh"), ("rec", "mul")):
        d.link(a, b)
    d.link("sh", "rec")
    sh, mul = d.blocks["sh"], d.blocks["mul"]
    yv = sh.y - 0.15
    d.link("sh", "mul", sa="b", sb="b", fa=0.5, fb=0.3, label=r"$V - v_k$", label_side="below", label_at=1,
           via=[(sh.x + 0.5 * sh.w, yv), (mul.x + 0.3 * mul.w, yv)])
    d.link("mul", "tab", sa="b", sb="t", fa=0.7, fb=0.7, label=r"$x$")
    for a, b in (("tab", "add"), ("add", "asm"), ("asm", "fifo"), ("fifo", "mrg")):
        d.link(a, b, sa="l", sb="r")
    d.link("fifo", "lost", sa="b", sb="t", kind="control", label="full")
    d.link("clk", "asm", sa="t", sb="b", kind="control")
    d.link("host", "tab", sa="t", sb="b", kind="feedback", label="tables")
    return d


def tag_word():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.62, gap_x=0.24, gap_y=0.36,
                verdict="Adopted: one 64-bit word of 8 B per tag; the 58-bit time rolls over after 15.6 hours",
                verdict_kind="good")
    d.block("ty", 0, 0, "Type", ["bits 63–62"])
    d.block("ch", 1, 0, "Channel", ["bits 61–60:", "1 to 4"])
    d.block("ed", 2, 0, "Edge", ["bit 59: rising", "or falling"])
    d.block("sn", 3, 0, "Snippet", ["bit 58: a", "snippet follows"])
    d.block("ti", 4, 0, "Time", [r"bits 57–0: $t/\tau_0$"], colspan=2)
    d.block("tyv", 0, 1, "Type codes", ["00 event;  01 overflow, followed by a word with the number of lost events;",
                                        "10 heartbeat, followed by status words;  11 marker or status"], colspan=4)
    d.block("hi", 4, 1, "Upper bits", ["clock count,", "43 bit"])
    d.block("lo", 5, 1, "Lower bits", ["in the clock:", r"$\tau_0$ = 0.195 ps"])
    return d


# -- records, merger, buffering and links ----------------------------------------------------------------------------
def records():
    d = Diagram(5, 4, cell_w=1.15, cell_h=0.62, gap_x=0.30, gap_y=0.22,
                verdict="Adopted: losses are marked, not hidden; heartbeats prove that a quiet interval was quiet",
                verdict_kind="good")
    d.block("lanes", 0, 0, "Lanes", ["one crossing per", "lane per clock"])
    d.block("tb", 0, 1, "Time base", ["43-bit clock count,", "e.g. once per ms"])
    d.block("trig", 0, 2, "Scope trigger", ["T1–T3 only,", "same clock"])
    d.block("full", 0, 3, "Full FIFO", ["lane or elastic:", "losses counted"], role="problem")
    d.block("ev", 1, 0, "Event", ["type 00"])
    d.block("hb", 1, 1, "Heartbeat", ["type 10, then", "status words"])
    d.block("mk", 1, 2, "Marker", ["type 11"])
    d.block("ov", 1, 3, "Overflow", ["type 01, then", "a count word"])
    d.block("mrg", 2, 0, "Merger", ["time-ordered", "stream of", "64-bit words", "when there", "is room"],
            rowspan=4)
    d.block("host", 3, 0, "Host software", ["tags received", "+ losses reported", "= events detected"],
            role="soft", rowspan=4)
    d.block("ok", 4, 0, "Complete", ["intervals", "known"], role="soft", rowspan=4)
    for r, (a, b) in enumerate((("lanes", "ev"), ("tb", "hb"), ("trig", "mk"), ("full", "ov"))):
        d.link(a, b, kind="optional" if a == "trig" else "data")
        d.link(b, "mrg", fb=_fr(d, "mrg", _cy(d, r)), kind="optional" if a == "trig" else "data")
    d.link("mrg", "host")
    d.link("host", "ok")
    return d


def merge_tb():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.72, gap_x=0.24, gap_y=0.40,
                verdict="Adopted: 1,500 LUTs, 2,300 flip-flops and 2 BRAM36; one tag per clock, i.e. 156 M tags/s",
                verdict_kind="good")
    d.block("clk", 0, 0, "Time and counts", ["43-bit clock count,", "detected and", "lost events"])
    d.block("hb", 1, 0, "Heartbeats", ["time and", "status words"])
    d.block("aux", 2, 0, "AUX OUT logic", ["coincidence of", "16-bit counts,", r"$W$ = 0–255 clocks"])
    d.block("auxo", 3, 0, "AUX OUT", ["pulse"], role="port")
    d.block("reg", 4, 0, "Host registers", ["16"])
    d.block("rk", 5, 0, "RK3399", ["software"], role="soft")
    d.block("lf", 0, 1, "Lane FIFOs", ["four, 512 ×", "64 bit each"], role="memory")
    d.block("mrg", 1, 1, "Merge", ["time-ordered,", "one tag a clock,", "never stalls"])
    d.block("el", 2, 1, "Elastic FIFO", ["1,024 × 64 bit;", "drops and", "counts when full"], role="memory")
    d.block("dma", 3, 1, "PCIe DMA", ["to the RK3399"], role="port")
    d.block("cnt", 0, 2, "Lane counters", ["lost events,", "32 bit each"])
    d.block("ov", 1, 2, "Overflow", ["first lost time,", "count word"])
    d.block("hist", 2, 2, "Histograms", ["at the merger", "output"])
    d.link("clk", "hb")
    d.link("hb", "mrg", sa="b", sb="t")
    d.link("lf", "mrg")
    d.link("mrg", "el")
    d.link("el", "dma")
    d.link("mrg", "aux", fa=0.85)
    d.link("mrg", "hist", fa=0.15)
    d.link("aux", "auxo")
    d.link("rk", "reg", sa="l", sb="r", kind="control")
    d.link("cnt", "ov")
    d.link("ov", "mrg", sa="t", sb="b")
    dma, rk = d.blocks["dma"], d.blocks["rk"]
    d.link("dma", "rk", sb="b", via=[(rk.x + rk.w / 2, dma.y + dma.h / 2)])
    return d


def buffering():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.66, gap_x=0.24, gap_y=0.24,
                verdict="Adopted: gap-free up to what the destination takes, about 1.5–5 M tags/s sustained and "
                        "75–99 M tags/s in bursts", verdict_kind="limited")
    d.block("mrg", 0, 0, "Merger", ["one tag per", "clock: 156 M", "tags/s"])
    d.block("ff", 1, 0, "Elastic FIFO", ["1,024 tags, full", "within 12.7 µs,", "then drops"], role="memory")
    d.block("dma", 2, 0, "PCIe DMA", ["×2: 75 M tags/s", "×4: 99 M tags/s"], role="port")
    d.block("ring", 3, 0, "RAM ring", ["1 GiB holds", "134 M tags"], role="memory")
    d.block("rk", 4, 0, "RK3399", ["software:", "files and", "sending on"], role="soft", rowspan=3)
    d.block("usb", 5, 0, "USB stick", ["front USB-A:", "4.4–5.0 M tags/s"], role="port")
    d.block("pc", 5, 1, "PC over USB", ["rear port:", "1.8 M tags/s"], role="port")
    d.block("eth", 5, 2, "Ethernet", ["1.46 M tags/s"], role="port")
    for a, b in (("mrg", "ff"), ("ff", "dma"), ("dma", "ring")):
        d.link(a, b)
    d.link("ring", "rk", fb=_fr(d, "rk", _cy(d, 0)))
    for r, k in enumerate(("usb", "pc", "eth")):
        d.link("rk", k, fa=_fr(d, "rk", _cy(d, r)))
    return d


def link_share():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.98, gap_x=0.40, gap_y=0.40,
                verdict="Not counted: a packet multiplexer of about 100–200 LUTs, or a second card-to-host channel, "
                        "which would cost more", verdict_kind="open")
    for r in (0, 1):
        d.block(f"tag{r}", 0, r, "Tags", ["need priority"], h=0.42)
        d.block(f"sc{r}", 0, r, "Scope part", ["record reads"], h=0.42, dy=-0.56)
        d.block(f"rk{r}", 3, r, "RK3399", ["tags and", "records"], role="soft")
    d.block("mux", 1, 0, "Packet multiplexer", ["about 100–200 LUTs,", "not counted"])
    d.block("ch", 2, 0, "DMA channel", ["card to host,", "one shared"], role="port")
    d.block("ch2", 1, 1, "Second channel", ["costs more"], role="port", h=0.42)
    d.block("ch1", 1, 1, "First channel", ["card to host"], role="port", h=0.42, dy=-0.56)
    y_t0, y_s0 = (d.blocks[k].y + d.blocks[k].h / 2 for k in ("tag0", "sc0"))
    d.link("tag0", "mux", fb=_fr(d, "mux", y_t0))
    d.link("sc0", "mux", fb=_fr(d, "mux", y_s0))
    d.link("mux", "ch")
    d.link("ch", "rk0")
    d.link("tag1", "ch2")
    d.link("sc1", "ch1")
    for k in ("ch2", "ch1"):
        b = d.blocks[k]
        d.link(k, "rk1", fb=_fr(d, "rk1", b.y + b.h / 2))
    return d


def histograms():
    d = Diagram(6, 4, cell_w=1.02, cell_h=0.70, gap_x=0.24, gap_y=0.30,
                verdict="Adopted: 1,800 LUTs and 13 BRAM36; they see every detected event up to 156 M events/s",
                verdict_kind="good")
    d.block("mo", 0, 0, "Merger output", ["every tag,", "before the", "elastic FIFO"], rowspan=4)
    d.block("ss", 1, 0, "Start–stop units", ["two: each stop with the latest", "start, held in a 58-bit register"],
            colspan=2)
    d.block("cc", 1, 1, "Cross-correlation unit", ["each stop with every start in range,",
                                                   "from a history of 64 starts; a pair",
                                                   "walker behind a FIFO of 16 stops"], colspan=2)
    d.block("df", 3, 0, "Difference", ["58 bit, in", "each unit"], rowspan=2)
    d.block("bi", 4, 0, "Binning", [r"bins $2^{s}\tau_0$,", r"$s$ = 0–15;", "32-bit increment", "with forwarding"],
            rowspan=2)
    d.block("bins", 5, 0, "Bins", ["4,096 × 32 bit", "in each of", "three units"], role="memory", rowspan=2)
    d.block("rate", 1, 2, "Rate counters", [])
    d.block("host", 5, 2, "Host software", ["reads through", "the DMA"], role="soft")
    d.block("aux", 1, 3, "AUX OUT logic", [r"$W$ = 0–255 clocks", "counted with the", "merger block"])
    d.block("auxo", 2, 3, "AUX OUT", ["pulse"], role="port")
    for r, k in enumerate(("ss", "cc", "rate", "aux")):
        d.link("mo", k, fa=_fr(d, "mo", _cy(d, r)))
    d.link("ss", "df", fb=_fr(d, "df", _cy(d, 0)))
    d.link("cc", "df", fb=_fr(d, "df", _cy(d, 1)))
    d.link("df", "bi")
    d.link("bi", "bins", both=True)
    d.link("bins", "host", sa="b", sb="t")
    d.link("rate", "host")
    d.link("aux", "auxo")
    return d


# -- the delay generator ---------------------------------------------------------------------------------------------
def _ddg(verdict, kind, out):
    """Common chain of the delay generator: trigger from the interpolators, delay, queue, fire; `out` picks the outputs
    ('clock', 'serializer', 'dac' or 'both')."""
    rows = 3 if out == "both" else 2
    d = Diagram(5, rows, cell_w=1.15, cell_h=0.72, gap_x=0.30, gap_y=0.40, verdict=verdict, verdict_kind=kind)
    d.block("int", 0, 0, "Interpolators", ["first event of a", "clock, before the", "lane FIFOs"])
    d.block("dly", 1, 0, "Delay", ["added to the", "58-bit time"])
    d.block("q", 2, 0, "Pending queue", ["512 output times", "in block RAM"], role="memory")
    d.block("fire", 3, 0, "Fire", ["head time against", "the clock count"])
    d.block("gen", 0, 1, "Other triggers", ["prescaler, burst,", "rate generator,", "coincidence"])
    d.link("int", "dly")
    d.link("dly", "q")
    d.link("q", "fire")
    d.link("gen", "dly", sa="r", sb="b", kind="control")
    if out in ("clock", "serializer", "both"):
        lines = (["output register,", "6.4 ns grid"] if out == "clock" else ["serializer,", "0.8 or 1.6 ns grid"])
        d.block("ser", 4, 0, "AUX OUT path", lines)
        d.block("aux", 4, 1, "AUX OUT", ["3.3 V buffer,", "all models"], role="port")
        d.link("fire", "ser")
        d.link("ser", "aux", sa="b", sb="t")
    if out in ("dac", "both"):
        r = 2 if out == "both" else 1
        d.block("tab", 2, r, "Edge table", ["256 phases,", "interpolated;", "amplitude"], role="memory")
        d.block("dac", 3, r, "DAC stage", ["AD9744 at", "156.25 MSa/s"])
        d.block("afg", 4, r, "AFG OUT", ["filters to about", "90 MHz; S models"], role="port")
        if out == "dac":
            d.link("fire", "tab", sa="b", sb="t", fa=0.3, fb=0.7)
        else:
            f, t = d.blocks["fire"], d.blocks["tab"]
            y = t.y + t.h + d.gy / 2
            d.link("fire", "tab", sa="b", sb="t", fa=0.3, fb=0.7,
                   via=[(f.x + 0.3 * f.w, y), (t.x + 0.7 * t.w, y)])
        d.link("tab", "dac")
        d.link("dac", "afg")
    return d


def ddg_clock():
    return _ddg("Limited: the 6.4 ns clock grid gives 1.85 ns rms against a random input phase; enough for gates",
                "limited", "clock")


def ddg_serializer():
    return _ddg("Chosen for AUX OUT: 0.23 ns rms on a 0.8 ns grid, if the pin's bank and speed grade allow it",
                "open", "serializer")


def ddg_dac():
    return _ddg("Chosen on the S models: a 25 ps table grid, finer by interpolation; edges of about 10 ns",
                "good", "dac")


def ddg_both():
    return _ddg("Both outputs from one queue: a fast logic edge and a finely placed analog edge", "good", "both")


# -- previews and precision ------------------------------------------------------------------------------------------
def snippets():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.72, gap_x=0.24, gap_y=0.40,
                verdict="Fits beside the scope (T1): 450 LUTs and 2.5 BRAM36, for selected events only",
                verdict_kind="good")
    d.block("smp", 0, 0, "Samples", ["from the", "ADC capture"])
    d.block("dl", 1, 0, "Delay line", ["96 bit wide;", "4, 8 or 16", "whole clocks"])
    d.block("sf", 2, 0, "Snippet FIFO", ["512 × 96 bit"], role="memory")
    d.block("ro", 3, 0, "Read-out", ["16-bit samples:", "72, 136 or 264 B", "with the tag"])
    d.block("dma", 4, 0, "PCIe DMA", [r"$10^4$ per second:", "0.72–2.6 MB/s"], role="port")
    d.block("host", 5, 0, "Host software", ["overlay at", r"$\tau_j = (j-k-x)\,T_s$"], role="soft")
    d.block("cr", 0, 1, "Events", ["crossings and", "their tags from", "the lanes"])
    d.block("sel", 1, 1, "Selection", [r"every $n$-th, a rate", "cap, chosen", "channels"])
    d.block("tf", 2, 1, "Tag FIFO", ["512 × 64 bit"], role="memory")
    d.block("tag", 1, 2, "Main tag", ["snippet bit set", "if both FIFOs", "have room"])
    d.block("drop", 2, 2, "No room", ["dropped, bit left", "clear; counted in", "the heartbeats"])
    for a, b in (("smp", "dl"), ("dl", "sf"), ("sf", "ro"), ("ro", "dma"), ("dma", "host"), ("cr", "sel"),
                 ("sel", "tf")):
        d.link(a, b)
    sel, sf = d.blocks["sel"], d.blocks["sf"]
    yg = sel.y + sel.h + 0.18
    d.link("sel", "sf", sa="t", sb="b", fa=0.8, fb=0.3, kind="control",
           via=[(sel.x + 0.8 * sel.w, yg), (sf.x + 0.3 * sf.w, yg)])
    d.link("tf", "ro", sa="r", sb="b")
    d.link("sel", "tag", sa="b", sb="t", kind="control")
    dr = d.blocks["drop"]
    ym = sel.y - d.gy / 2
    d.link("sel", "drop", sa="b", sb="t", fa=0.85, kind="control",
           via=[(sel.x + 0.85 * sel.w, ym), (dr.x + dr.w / 2, ym)])
    return d


def edge_map():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.72, gap_x=0.24, gap_y=0.36,
                verdict="Fits easily in a dedicated image (D1, D2), but makes the scope image tight in block RAM (T3)",
                verdict_kind="good")
    d.block("smp", 0, 0, "Samples", ["from the", "ADC capture"])
    d.block("dl", 1, 0, "Delay line", ["96 bit wide"])
    d.block("win", 2, 0, "Window", [r"$W$ = 32 samples", "per event"])
    d.block("ser", 3, 0, "Serialiser", ["32 : 1"])
    d.block("bin", 4, 0, "Bin arithmetic", ["time bin and", "level bin"])
    d.block("inc", 5, 0, "Increment", ["16 bit, read-", "modify-write"])
    d.block("int", 4, 1, "Interpolator", [r"$k$ and $x$ of", "the event"])
    d.block("map", 5, 1, "Map", ["128 × 128 bins,", "16-bit counts"], role="memory")
    d.block("tab", 4, 2, "Lane tables", ["bias template:", "the mean edge"], role="memory")
    d.block("host", 5, 2, "Host software", ["reads and clears", "a few times a", "second"], role="soft")
    for a, b in (("smp", "dl"), ("dl", "win"), ("win", "ser"), ("ser", "bin"), ("bin", "inc")):
        d.link(a, b)
    d.link("int", "bin", sa="t", sb="b")
    d.link("inc", "map", sa="b", sb="t", both=True)
    d.link("map", "host", sa="b", sb="t")
    d.link("host", "tab", sa="l", sb="r", kind="feedback")
    return d


def error_budget():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.72, gap_x=0.40, gap_y=0.30,
                verdict="Open: the sample clock's jitter is unknown; near 50 ps it would exceed everything else by an "
                        "order of magnitude", verdict_kind="open")
    d.block("edge", 0, 0, "Edge", [r"height $A$, rise time", r"$t_r = 0.339/B$"], role="signal")
    d.block("slope", 1, 0, "Slope", [r"$S = 1.02\,A/t_r$"])
    d.block("noise", 2, 0, "Noise term", [r"$\sigma_t$ from 4.6 LSB:", "1.5–1.9 ps at 80 %"])
    d.block("tot", 3, 0, "Total", [r"$\sigma_\mathrm{tot}^2$, the sum", "of the three", "squares"], rowspan=3)
    d.block("clk", 0, 1, "Sample clock", ["LMX2582, 1.25 GHz,", "jitter unknown"], role="problem")
    d.block("pair", 1, 1, "Two channels", ["share the clock;", "slow wander cancels"])
    d.block("ct", 2, 1, "Clock term", [r"$\sigma_\mathrm{clk}(\Delta t)$: about 50 ps", "if the 50 MHz noise", "were jitter"])
    d.block("cal", 0, 2, "Calibration", ["code density"], role="soft")
    d.block("res", 2, 2, "Residual", [r"$\sigma_\mathrm{cal}$ after the", "lane tables"])
    for a, b in (("edge", "slope"), ("slope", "noise"), ("clk", "pair"), ("pair", "ct"), ("cal", "res")):
        d.link(a, b)
    for r, k in enumerate(("noise", "ct", "res")):
        d.link(k, "tot", fb=_fr(d, "tot", _cy(d, r)))
    return d


def bias_filter():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.74, gap_x=0.30, gap_y=0.40, bottom_extra=0.38, legend_rows=3,
                verdict="Rejected: this plan removes the bias by calibration instead of slowing every edge",
                verdict_kind="bad")
    d.block("in0", 0, 0, "Input edge", ["Moku:Pro route"], role="signal")
    d.block("flt", 1, 0, "Analog filter", ["60 MHz: slows", "every edge"], role="problem")
    d.block("ana", 2, 0, "Four analysers", ["sampled data,", "< 20 ps rms,", "optimum edge 6 ns"], role="stock")
    d.block("his", 3, 0, "Histograms", ["up to 1,024 bins,", "≥ 0.78 ps wide"], role="stock")
    d.block("in1", 0, 1, "Input edge", ["this plan's route"], role="signal")
    d.block("adc", 1, 1, "ADC", ["no added filter"], role="stock")
    d.block("int", 2, 1, "Interpolators", ["linear, with", "bias tables"])
    d.block("tags", 3, 1, "Tags", ["bias removed", "by the tables"])
    d.block("cd", 4, 1, "Code density", ["measures the", "bias curves"], role="soft")
    for a, b in (("in0", "flt"), ("flt", "ana"), ("ana", "his"), ("in1", "adc"), ("adc", "int"),
                 ("int", "tags"), ("tags", "cd")):
        d.link(a, b)
    intb, cd = d.blocks["int"], d.blocks["cd"]
    yb = intb.y - 0.12
    d.link("cd", "int", sa="b", sb="b", kind="feedback", label="tables", label_side="below",
           via=[(cd.x + cd.w / 2, yb), (intb.x + intb.w / 2, yb)])
    return d


def code_density():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.74, gap_x=0.30, gap_y=0.40, top_extra=0.24,
                verdict=r"Adopted: $10^7$ events, 10 s at $10^6$ events/s, give 0.13 ps on the curves and 0.67 ps "
                        "on the widths", verdict_kind="good")
    d.block("src", 0, 0, "Asynchronous", ["events, unrelated", "to the sample clock"], role="signal")
    d.block("int", 1, 0, "Interpolators", [r"measured $x$", r"and interval $c$"])
    d.block("hx", 2, 0, "Histogram", [r"of $x$ in each", "interval"], role="soft")
    d.block("cdf", 3, 0, "Cumulative", ["distribution:", r"$u = F_c(x)$"], role="soft")
    d.block("tab", 4, 0, "Lane tables", [r"$o_c + w_c F_c(x)$", r"at 512 values", r"of $x$"], role="memory",
            rowspan=2)
    d.block("cnt", 2, 1, "Counts", [r"$N_c$ per interval"], role="soft")
    d.block("wid", 3, 1, "Widths", [r"$w_c = T_\mathrm{clk}N_c/N$,", r"starts $o_c$"], role="soft")
    for a, b in (("src", "int"), ("int", "hx"), ("hx", "cdf"), ("cnt", "wid")):
        d.link(a, b)
    d.link("cdf", "tab", fb=_fr(d, "tab", _cy(d, 0)), kind="feedback")
    d.link("wid", "tab", fb=_fr(d, "tab", _cy(d, 1)), kind="feedback")
    d.link("int", "cnt", sa="b", sb="l")
    tab, intb = d.blocks["tab"], d.blocks["int"]
    yt = tab.y + tab.h + 0.14
    d.link("tab", "int", sa="t", sb="t", kind="feedback", label="loaded by the host, correct later events",
           via=[(tab.x + tab.w / 2, yt), (intb.x + intb.w / 2, yt)])
    return d


def sync_shape():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.74, gap_x=0.30, gap_y=0.40, bottom_extra=0.08, legend_rows=3,
                verdict="Optional, for events synchronous to the sample clock: the bias curve from the measured edge "
                        "shape", verdict_kind="open")
    d.block("src", 0, 0, "Synchronous", ["source, locked to", "the same reference"], role="signal", rowspan=2)
    d.block("int", 1, 0, "Interpolators", [r"measured $x$"])
    d.block("cd", 2, 0, "Code density", ["fails: the true", "positions are not", "uniform"], role="problem")
    d.block("pv", 1, 1, "Previews", ["snippets or", "the edge map"])
    d.block("shape", 2, 1, "Edge shape", ["the map's mean", "edge as template"], role="soft")
    d.block("curve", 3, 1, "Bias curve", ["computed from", "the shape"], role="soft")
    d.block("tab", 4, 1, "Lane tables", ["in the", "interpolators"], role="memory")
    d.link("src", "int", fa=_fr(d, "src", _cy(d, 0)))
    d.link("int", "cd")
    d.link("src", "pv", fa=_fr(d, "src", _cy(d, 1)))
    for a, b in (("pv", "shape"), ("shape", "curve")):
        d.link(a, b)
    d.link("curve", "tab", kind="feedback")
    tab, intb = d.blocks["tab"], d.blocks["int"]
    yg = intb.y - 0.18
    d.link("tab", "int", sa="t", sb="b", fa=0.5, fb=0.7, kind="feedback", label="tables",
           via=[(tab.x + tab.w / 2, yg), (intb.x + 0.7 * intb.w, yg)])
    return d


def sync_async_source():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.74, gap_x=0.30, gap_y=0.44,
                verdict="Optional, for events synchronous to the sample clock: calibrate with an asynchronous source "
                        "of the same edge shape", verdict_kind="open")
    d.block("asrc", 0, 0, "Asynchronous", ["source of the", "same edge shape"], role="signal")
    d.block("int", 1, 0, "Interpolators", [r"measured $x$"])
    d.block("cd", 2, 0, "Code density", ["curves and", "widths"], role="soft")
    d.block("tab", 3, 0, "Lane tables", ["stored"], role="memory")
    d.block("sig", 0, 1, "Synchronous", ["signal, locked to", "the reference"], role="signal")
    d.block("tag", 1, 1, "Tagger", ["uses the", "stored tables"])
    d.block("out", 2, 1, "Tags", ["calibrated"])
    for a, b in (("asrc", "int"), ("int", "cd"), ("sig", "tag"), ("tag", "out")):
        d.link(a, b)
    d.link("cd", "tab", kind="feedback")
    tab, tag = d.blocks["tab"], d.blocks["tag"]
    yg = tab.y - 0.20
    d.link("tab", "tag", sa="b", sb="t", fb=0.7, kind="feedback", label="then used for the signal",
           via=[(tab.x + tab.w / 2, yg), (tag.x + 0.7 * tag.w, yg)])
    return d


def walk_software():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.74, gap_x=0.30, gap_y=0.40,
                verdict="Optional: software corrects the walk from the pulse height, only for the events with snippets",
                verdict_kind="limited")
    d.block("pulse", 0, 0, "Pulses", ["of varying", "height"], role="signal")
    d.block("det", 1, 0, "Detector", ["fixed threshold,", "interpolator"])
    d.block("tags", 2, 0, "Tags", ["with walk"])
    d.block("wc", 3, 0, "Walk correction", ["from the pulse", "height, in", "software"], role="soft", rowspan=2)
    d.block("out", 4, 0, "Corrected tags", ["a subset:", "events with", "snippets"], role="soft", rowspan=2)
    d.block("snip", 1, 1, "Snippets", ["selected events"])
    d.block("ph", 2, 1, "Pulse height", ["read from", "the snippet"], role="soft")
    for a, b in (("pulse", "det"), ("det", "tags"), ("snip", "ph"), ("wc", "out")):
        d.link(a, b)
    d.link("det", "snip", sa="b", sb="t")
    d.link("tags", "wc", fb=_fr(d, "wc", _cy(d, 0)))
    d.link("ph", "wc", fb=_fr(d, "wc", _cy(d, 1)))
    _legend_cols(d, 2)
    return d


def cfd():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.74, gap_x=0.24, gap_y=0.40, top_extra=0.26,
                verdict="Optional: 650 LUTs, 1,000 flip-flops and 8 DSP slices, one multiplier per sample; T2 with it "
                        "fits at 78 %", verdict_kind="good")
    d.block("smp", 0, 0, "Samples", ["8 per clock"], rowspan=2)
    d.block("dly", 1, 0, "Delay lines", ["one per position,", "host-set tap,", "8 : 1 selection:",
                                        r"$D$ = 1–16"])
    d.block("prod", 2, 0, "Products", ["eight DSP slices:", r"$f\,v_k - v_{k-D}$"])
    d.block("sw", 3, 0, "Input switch", [r"$v$ or $y$"])
    d.block("det", 4, 0, "Detector", ["zero crossing", r"of $y$"])
    d.block("int", 5, 0, "Interpolator", [r"works on $y$"])
    d.block("arm", 4, 1, "Arming", [r"$v$ above an", "arming level"])
    d.link("smp", "dly", fa=_fr(d, "smp", _cy(d, 0)))
    d.link("dly", "prod")
    d.link("prod", "sw", label=r"$y$")
    d.link("sw", "det")
    d.link("det", "int")
    smp, prod, sw = d.blocks["smp"], d.blocks["prod"], d.blocks["sw"]
    yt = smp.y + smp.h + 0.14
    d.link("smp", "prod", sa="t", sb="t", fa=0.5, fb=0.5, label=r"$v_k$",
           via=[(smp.x + 0.5 * smp.w, yt), (prod.x + 0.5 * prod.w, yt)])
    y1 = _cy(d, 1) + 0.16
    d.link("smp", "sw", sa="r", sb="b", fa=_fr(d, "smp", y1), label=r"raw $v$",
           via=[(sw.x + 0.5 * sw.w, y1)])
    y2 = _cy(d, 1) - 0.12
    d.link("smp", "arm", fa=_fr(d, "smp", y2), fb=_fr(d, "arm", y2))
    d.link("arm", "det", sa="t", sb="b", kind="control")
    return d


def stock_cycle():
    d = Diagram(6, 1, cell_w=1.02, cell_h=0.74, gap_x=0.24, bottom_extra=0.34,
                verdict="Ruled out for gap-free tagging: the stock scope records, stops and then reads, so it is blind "
                        "between records", verdict_kind="bad")
    d.block("in", 0, 0, "Input", ["signal"], role="signal")
    d.block("trig", 1, 0, "Trigger", ["stock"], role="stock")
    d.block("rec", 2, 0, "Record", ["into DDR3"], role="memory")
    d.block("stop", 3, 0, "Stop", ["blind until", "the read ends"], role="problem")
    d.block("read", 4, 0, "Read", ["over PCIe"], role="port")
    d.block("disp", 5, 0, "OOS display", ["one record"], role="soft")
    for a, b in (("in", "trig"), ("trig", "rec"), ("rec", "stop"), ("stop", "read"), ("read", "disp")):
        d.link(a, b)
    read, trig = d.blocks["read"], d.blocks["trig"]
    yb = read.y - 0.14
    d.link("read", "trig", sa="b", sb="b", kind="control", label="re-arm, then the next record",
           label_side="below", via=[(read.x + read.w / 2, yb), (trig.x + trig.w / 2, yb)])
    return d


# -- calibration of skews, time base and offset; Step 0; MHO900 ------------------------------------------------------
def skews():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.70, gap_x=0.24, gap_y=0.36,
                verdict="Adopted: one edge split into all channels, measured again with the cables swapped",
                verdict_kind="good")
    d.block("edge", 0, 0, "Edge", ["one source"], role="signal", rowspan=2)
    d.block("spl", 1, 0, "Splitter", ["to all", "channels"], role="signal", rowspan=2)
    d.block("c0", 2, 0, "Matched cables", ["as connected"], role="signal")
    d.block("c1", 2, 1, "Matched cables", ["swapped"], role="signal")
    d.block("t0", 3, 0, "Channels", ["tag the edge"])
    d.block("t1", 3, 1, "Channels", ["tag the edge"])
    d.block("s0", 4, 0, "Skews", ["first set"], role="soft")
    d.block("s1", 4, 1, "Skews", ["second set"], role="soft")
    d.block("avg", 5, 0, "Channel skews", ["the cables'", "difference", "cancels"], role="soft", rowspan=2)
    d.link("edge", "spl")
    for r in (0, 1):
        d.link("spl", f"c{r}", fa=_fr(d, "spl", _cy(d, r)))
        d.link(f"c{r}", f"t{r}")
        d.link(f"t{r}", f"s{r}")
        d.link(f"s{r}", "avg", fb=_fr(d, "avg", _cy(d, r)))
    return d


def time_base_gps():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.70, gap_x=0.30, gap_y=0.36,
                verdict=r"Adopted: an error of $10^{-5}$ is 10 ps on 1 µs, so the host measures the scale factor and "
                        "applies it", verdict_kind="good")
    d.block("gps", 0, 0, "GPSDO", ["10 MHz"], role="signal")
    d.block("ch", 1, 0, "One channel", ["tags the", "10 MHz signal"])
    d.block("sf", 2, 0, "Scale factor", ["of the 1.25 GHz", "clock"], role="soft")
    d.block("sig", 0, 1, "Signals", ["other channels"], role="signal")
    d.block("tag", 1, 1, "Channels", ["tag events"])
    d.block("cor", 3, 0, "Host applies it", ["to every", "interval"], role="soft", rowspan=2)
    d.link("gps", "ch")
    d.link("ch", "sf")
    d.link("sig", "tag")
    d.link("sf", "cor", fb=_fr(d, "cor", _cy(d, 0)))
    d.link("tag", "cor", fb=_fr(d, "cor", _cy(d, 1)))
    _legend_cols(d, 2)
    return d


def time_base_lock():
    d = Diagram(5, 1, cell_w=1.15, cell_h=0.74, gap_x=0.30, bottom_extra=0.08, legend_rows=3,
                verdict="Ruled out: no model has a reference input, so the clock cannot be locked to a better one",
                verdict_kind="bad")
    d.block("ref", 0, 0, "Better clock", ["an external", "reference"], role="signal")
    d.block("inp", 1, 0, "Reference input", ["none on", "any model"], role="problem")
    d.block("pll", 2, 0, "LMX2582", ["1.25 GHz", "sample clock"], role="stock")
    d.block("adc", 3, 0, "ADC", ["8 cores"], role="stock")
    d.block("tags", 4, 0, "Tags", ["count the", "sample clock"])
    d.link("ref", "inp", kind="optional")
    d.link("inp", "pll", kind="optional")
    d.link("pll", "adc", kind="control")
    d.link("adc", "tags")
    return d


def baseline():
    d = Diagram(5, 2, cell_w=1.15, cell_h=0.70, gap_x=0.30, gap_y=0.36,
                verdict="Adopted: the threshold is a number and does not drift; the baseline in the previews tracks "
                        "the offset", verdict_kind="good")
    d.block("fe", 0, 0, "Front end", ["its offset", "drifts"], role="signal")
    d.block("adc", 1, 0, "ADC", ["12 bit"], role="stock")
    d.block("det", 2, 0, "Detector", ["threshold is", "a fixed number"])
    d.block("tags", 3, 0, "Tags", [])
    d.block("pv", 2, 1, "Previews", ["snippets or", "the edge map"])
    d.block("bl", 3, 1, "Baseline", ["tracks the", "offset"], role="soft")
    for a, b in (("fe", "adc"), ("adc", "det"), ("det", "tags"), ("pv", "bl")):
        d.link(a, b)
    d.link("adc", "pv", sa="b", sb="l")
    return d


def step0():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.74, gap_x=0.24, gap_y=0.44,
                verdict="Adopted as the first step: not gap-free, but it measures the noise, the clock and the bias "
                        "before any gateware", verdict_kind="limited")
    d.block("in", 0, 0, "Input", ["edges"], role="signal")
    d.block("seg", 1, 0, "Stock FPGA", ["edge trigger,", "frames of a few", "dozen samples"], role="stock")
    d.block("st", 2, 0, "Time stamps", ["48 bit, on the", "free-running", "0.8 ns counter"], role="stock")
    d.block("ddr", 3, 0, "DDR3", ["segmented", "memory"], role="memory")
    d.block("rd", 4, 0, "Read", ["dead time", "between frames"], role="problem")
    d.block("sw", 5, 0, "Software", ["interpolation", "per frame: tags"], role="soft")
    d.block("ca", 3, 1, "Noise check", ["one edge split", "into CH1, CH2"], role="soft")
    d.block("cb", 4, 1, "Clock check", [r"rms against $\Delta t$", "or a long cable"], role="soft")
    d.block("cc", 5, 1, "Bias check", [r"histogram of $x$,", "eight widths"], role="soft")
    for a, b in (("in", "seg"), ("seg", "st"), ("st", "ddr"), ("ddr", "rd"), ("rd", "sw")):
        d.link(a, b)
    sw = d.blocks["sw"]
    d.link("sw", "cc", sa="b", sb="t")
    for k, fa, dy in (("cb", 0.35, 0.12), ("ca", 0.15, 0.26)):
        b = d.blocks[k]
        y = sw.y - dy
        d.link("sw", k, sa="b", sb="t", fa=fa, via=[(sw.x + fa * sw.w, y), (b.x + b.w / 2, y)])
    return d


def mho():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.74, gap_x=0.24, gap_y=0.40, bottom_extra=0.08, legend_rows=3,
                verdict="Open: a noise term of about 0.4 ps on an 80 % edge, so the sample clock alone would set the "
                        "precision", verdict_kind="open")
    d.block("fe", 0, 0, "Front end", ["MHO98: 1 GHz,", r"$t_r$ = 0.34 ns"], role="signal")
    d.block("adc", 1, 0, "Two ADCs", ["RT8847IQ,", "interleaved:", "4 GSa/s"], role="stock")
    d.block("fab", 2, 0, "Fabric", ["XC7K160T,", "250 MHz, 16", "samples a clock"])
    d.block("lanes", 3, 0, "Eight lanes", ["resolving", "time 0.5 ns"])
    d.block("int", 4, 0, "Interpolators", ["eight"])
    d.block("tags", 5, 0, "Tags", [])
    d.block("al", 1, 1, "ADC timing", ["relative timing,", "one point open"], role="problem")
    d.block("img", 2, 1, "Image file", ["DONE after 3.0 s", "on an MHO98"], role="soft")
    d.block("cal", 4, 1, "Calibration", ["over 16", "intervals"], role="soft")
    for a, b in (("fe", "adc"), ("adc", "fab"), ("fab", "lanes"), ("lanes", "int"), ("int", "tags")):
        d.link(a, b)
    d.link("al", "adc", sa="t", sb="b", kind="control")
    d.link("img", "fab", sa="t", sb="b", kind="control")
    d.link("cal", "int", sa="t", sb="b", kind="feedback")
    return d


DIAGRAMS = {
    "tt_arch_own": arch_own,
    "tt_dp_t1": dp_t1,
    "tt_dp_t2": dp_t2,
    "tt_dp_t3": dp_t3,
    "tt_modes": modes,
    "tt_det_lane4": det_lane4,
    "tt_det_hyst": det_hyst,
    "tt_arm_chain": arm_chain,
    "tt_interpolator": interpolator,
    "tt_tag_word": tag_word,
    "tt_records": records,
    "tt_merge_tb": merge_tb,
    "tt_buffering": buffering,
    "tt_link_share": link_share,
    "tt_histograms": histograms,
    "tt_snippets": snippets,
    "tt_edge_map": edge_map,
    "tt_error_budget": error_budget,
    "tt_bias_filter": bias_filter,
    "tt_code_density": code_density,
    "tt_sync_shape": sync_shape,
    "tt_sync_async_source": sync_async_source,
    "tt_walk_software": walk_software,
    "tt_cfd": cfd,
    "tt_stock_cycle": stock_cycle,
    "tt_skews": skews,
    "tt_time_base_gps": time_base_gps,
    "tt_time_base_lock": time_base_lock,
    "tt_baseline": baseline,
    "tt_step0": step0,
    "tt_mho": mho,
    "tt_ddg_clock": ddg_clock,
    "tt_ddg_serializer": ddg_serializer,
    "tt_ddg_dac": ddg_dac,
    "tt_ddg_both": ddg_both,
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
