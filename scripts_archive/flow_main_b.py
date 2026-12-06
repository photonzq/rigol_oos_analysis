"""Flow diagrams of the designs in OOS_lockin_watch.md, Sections 5.8 to 5.13, 6 and 7, and of every row of the
wishlist table of Section 5.12 (one small figure per row).

One function per design returns a Diagram drawn with flow_style.py. Every figure passes its layout check before it
is saved; the images carry no equation, figure or section numbers, which the captions in the note give.

Usage: python flow_main_b.py [--preview=<folder>] [name ...]
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from flow_style import FONT_SIZE, LINES, ROLES, Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def legend_cols(d, ncol):
    """The legend of flow_style.Diagram.legend with a chosen number of columns (for figures whose legend would
    otherwise run off the canvas)."""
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
    d.legend_ncol = ncol


def legend_room(d):
    """Problem text if the space reserved for the legend holds fewer rows than the legend needs."""
    n = len(d.used_roles) + len(d.used_lines)
    ncol = getattr(d, "legend_ncol", 3 if n > 4 else max(1, n))
    rows = math.ceil(n / ncol)
    if d.legend_h < 0.06 + 0.17 * rows - 1e-6:
        return f"legend needs {rows} rows, legend_rows is too small"
    return None


def fy(d, key, ref):
    """Fraction along the left or right side of block `key` that lies level with the centre of block `ref`."""
    b, r = d.blocks[key], d.blocks[ref]
    return (r.y + r.h / 2 - b.y) / b.h


def chain(d, keys, kind="data"):
    for a, b in zip(keys[:-1], keys[1:]):
        d.link(a, b, kind=kind)


# ---------------------------------------------------------------------------------------------------------------
# Section 5.8: what fits into the XC7Z015
# ---------------------------------------------------------------------------------------------------------------

def s5_8_a():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.46,
                verdict="Fits: the XDMA alone takes up to 14,318 LUTs and 26 BRAM36; a scope image built on it, "
                        "79 % of the LUTs",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s,", "28 lanes"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["and alignment,", "estimated"], role="own")
    d.block("proc", 2, 0, "Processing", ["the image's", "own blocks,", "estimated"], role="own")
    d.block("xdma", 3, 0, "XDMA", ["13,109–14,318", "LUTs, 25–26", "BRAM36 and", "4 BRAM18"], role="own")
    d.block("pcie", 4, 0, "PCIe", ["Gen2 ×4, one", "channel each", "way"], role="port")
    d.block("rk", 5, 0, "RK3399", ["OOS"], role="soft")
    d.block("trig", 1, 1, "Trigger", ["read path,", "registers,", "generator:", "estimated"], role="own")
    d.block("c16", 2, 1, "DDR3 ×16", ["controller,", "about 4,560", "LUTs"], role="own")
    d.block("m16", 3, 1, "DDR3 chip", ["the fitted", "4 Gbit chip"], role="memory")
    d.block("c32", 4, 1, "Path to the PS", ["AXI ports; held", "at 7,300 LUTs"], role="own")
    d.block("m32", 5, 1, "Two extra", ["DRAM chips:", "DHO900, on the", "PS's DDR bus"], role="memory")
    chain(d, ["adc", "cap", "proc", "xdma"])
    d.link("xdma", "pcie", both=True)
    d.link("pcie", "rk", both=True)
    d.link("cap", "trig", sa="b", sb="t")
    d.link("proc", "c16", sa="b", sb="t", fa=0.4, fb=0.4)
    d.link("proc", "c32", sa="b", sb="t", fa=0.8, fb=0.5)
    d.link("c16", "m16", both=True)
    d.link("c32", "m32", both=True)
    return d


def s5_8_b():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.46, legend_rows=3,
                verdict="Fits: about eight demodulators at 1.25 GSa/s; each costs 18 DSP slices, 6 BRAM36 and "
                        "3,300 LUTs",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "8 samples per", "6.4 ns clock"], role="stock")
    d.block("mix", 1, 0, "Mixer", ["real × complex,", "16 DSP slices"], role="own")
    d.block("box", 2, 0, "8:1 boxcar", ["sums the eight", "products"], role="own")
    d.block("cic", 3, 0, "CIC", [r"$N$ = 5, $R$ = 1024,", "83-bit registers"], role="own")
    d.block("comp", 4, 0, "Compensation", ["filter,", "decimates by 2"], role="own")
    d.block("dma", 5, 0, "PCIe DMA", ["76.3 kSa/s", "complex, about", "0.6 MB/s"], role="port")
    d.block("tab", 0, 1, "Sine and cosine", ["tables: eight", "BRAM18, 1024", "entries, 56 dB", "SFDR at worst"],
            role="memory")
    d.block("nco", 1, 1, "NCO", ["accumulator,", "eight phase", "offsets"], role="own")
    d.block("rk", 5, 1, "RK3399", ["further filtering", "sets the time", "constant"], role="soft")
    chain(d, ["adc", "mix", "box", "cic", "comp", "dma"])
    d.link("tab", "nco", both=True)
    d.link("nco", "mix", sa="t", sb="b", kind="control", label="LO")
    d.link("dma", "rk", sa="b", sb="t")
    return d


def s5_8_c1():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.72, gap_x=0.26, gap_y=0.52, legend_rows=3,
                verdict="Fits: S models only; the DDS runs on the ADC's PLL, so the reference is known in frequency "
                        "and phase",
                verdict_kind="good")
    d.block("pll", 0, 0, "PLL", ["LMX2582,", "1.25 GHz"], role="stock")
    d.block("dds", 1, 0, "DDS", ["the generator's", "oscillator"], role="own")
    d.block("dac", 2, 0, "AD9744 DAC", ["14 bit"], role="stock")
    d.block("out", 3, 0, "AFG OUT", ["S models"], role="port")
    d.block("dut", 4, 0, "Device", ["under test"], role="signal")
    d.block("rk", 0, 1, "RK3399", [r"OOS reads $X$", r"and $Y$"], role="soft")
    d.block("dma", 1, 1, "PCIe DMA", [], role="port")
    d.block("dem", 2, 1, "Demodulator", ["mixer, CIC", "and filters"], role="own")
    d.block("adc", 3, 1, "ADC", ["1.25 GSa/s"], role="stock")
    d.block("fe", 4, 1, "Front end", ["input channel"], role="stock")
    d.link("pll", "dds", kind="control")
    chain(d, ["dds", "dac", "out", "dut"])
    d.link("dut", "fe", sa="b", sb="t")
    d.link("fe", "adc", sa="l", sb="r")
    d.link("adc", "dem", sa="l", sb="r")
    d.link("dem", "dma", sa="l", sb="r")
    d.link("dma", "rk", sa="l", sb="r")
    dds, dem, pll, adc = d.blocks["dds"], d.blocks["dem"], d.blocks["pll"], d.blocks["adc"]
    y1 = dds.y - 0.17
    d.link("dds", "dem", sa="b", sb="t", fa=0.5, fb=0.5, kind="control", label="same phase",
           via=[(dds.x + dds.w / 2, y1), (dem.x + dem.w / 2, y1)], label_at=1, label_dx=0.0)
    y2 = dds.y - 0.36
    d.link("pll", "adc", sa="b", sb="t", fa=0.5, fb=0.5, kind="control",
           via=[(pll.x + pll.w / 2, y2), (adc.x + adc.w / 2, y2)])
    return d


def _two_channel(d, col_in=0, ref_label=("External", ["reference"])):
    """Signal and reference into one ADC block spanning three rows, two demodulators and one NCO between them."""
    d.block("sig", col_in, 0, "Signal", ["on one", "channel"], role="signal")
    d.block("ref", col_in, 2, ref_label[0], ref_label[1], role="signal")
    d.block("adc", col_in + 1, 0, "ADC", ["two channels", "at 625 MSa/s", "each"], role="stock", rowspan=3)
    d.block("dem1", col_in + 2, 0, "Demodulator", ["signal"], role="own")
    d.block("nco", col_in + 2, 1, "NCO", ["one oscillator", "for both"], role="own")
    d.block("dem2", col_in + 2, 2, "Demodulator", ["reference"], role="own")
    d.link("sig", "adc", fb=fy(d, "adc", "sig"))
    d.link("ref", "adc", fb=fy(d, "adc", "ref"))
    d.link("adc", "dem1", fa=fy(d, "adc", "dem1"))
    d.link("adc", "dem2", fa=fy(d, "adc", "dem2"))
    d.link("nco", "dem1", sa="t", sb="b", kind="control")
    d.link("nco", "dem2", sa="b", sb="t", kind="control")


def s5_8_c2():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.6, gap_x=0.24, gap_y=0.3, legend_rows=3,
                verdict="Fits: a signal and a reference at 625 MSa/s each cost the same 16 mixer DSP slices as one "
                        "channel",
                verdict_kind="good")
    _two_channel(d)
    d.block("ratio", 3, 0, "Ratio", [r"$Z_\mathrm{sig}/Z_\mathrm{ref}$", "formed in", "hardware"], role="own",
            rowspan=3)
    d.block("dma", 4, 1, "PCIe DMA", [], role="port")
    d.block("rk", 5, 1, "RK3399", ["OOS"], role="soft")
    d.link("dem1", "ratio", fb=fy(d, "ratio", "dem1"))
    d.link("dem2", "ratio", fb=fy(d, "ratio", "dem2"))
    d.link("ratio", "dma", fa=fy(d, "ratio", "dma"))
    d.link("dma", "rk")
    return d


def s5_8_c3():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.6, gap_x=0.24, gap_y=0.3, legend_rows=3,
                verdict="Fits: the digital PLL costs a second demodulator plus a loop filter",
                verdict_kind="good")
    _two_channel(d)
    d.block("loop", 3, 1, "Loop filter", ["steers the", "oscillator"], role="own")
    d.block("dma", 4, 0, "PCIe DMA", [r"$X$ and $Y$"], role="port")
    d.block("rk", 5, 0, "RK3399", ["OOS"], role="soft")
    d.link("dem1", "dma")
    d.link("dma", "rk")
    d.link("dem2", "loop", sa="r", sb="b", kind="feedback", label="phase")
    d.link("loop", "nco", sa="l", sb="r", kind="feedback")
    return d


def s5_8_d():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.9, gap_x=0.26, gap_y=0.42,
                verdict="Fits as a dedicated image: 77 of 95 BRAM36; beside the scope only tightly, with a smaller "
                        "map",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("ddc", 1, 0, "Down-converter", ["NCO and mixer,", "tuned within the", "analog band"], role="own")
    d.block("dec", 2, 0, "Decimation", [r"$R_\mathrm{tot}$ = 16: CIC and", "48-tap filter,", "about 24 DSP slices"],
            role="own")
    d.block("fft", 3, 0, "FFT engine", [r"$N$ = 1024, $H$ = 512,", "Hann window,", "one engine,",
                                        "16 DSP slices"], role="own")
    d.block("map", 4, 0, "Density map", ["512 × 256 × 8 bit,", "29 BRAM36,", "0.5 updates", "per clock"],
            role="memory")
    d.block("tr", 3, 1, "Traces", ["2 BRAM36"], role="memory")
    d.block("dma", 4, 1, "PCIe DMA", ["map read at", "30 frames/s,", "about 4 MB/s"], role="port")
    chain(d, ["adc", "ddc", "dec", "fft", "map"])
    d.link("map", "dma", sa="b", sb="t")
    d.link("fft", "tr", sa="b", sb="t")
    d.link("tr", "dma")
    x0, _ = d.cell_xy(0, 1)
    d.note(x0, d.blocks["tr"].y + d.blocks["tr"].h / 2,
           "78.125 MSa/s complex: span 62.5 MHz, RBW 114 kHz,\n152,588 spectra per second, 100 % intercept\n"
           "for signals of 19.6 µs or longer")
    return d


def s5_8_e():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.78, gap_x=0.26, gap_y=0.42,
                verdict="Possible: DSP slices near 100–120 of 160 and block RAM near the limit, without room for "
                        "much else",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("ddc", 1, 0, "Down-converter", ["NCO and mixer"], role="own")
    d.block("pp", 2, 0, "Polyphase filter", ["8:1, sharper,", "to 156.25 MSa/s", "complex"], role="problem")
    d.block("f1", 3, 0, "FFT engine", ["first of two,", r"$N$ = 1024"], role="own")
    d.block("map", 4, 0, "Density map", ["block RAM", "near the limit"], role="memory")
    d.block("f2", 3, 1, "Second FFT", ["engine, needed", r"at $R_\mathrm{tot}$ = 8"], role="problem")
    d.block("disp", 4, 1, "OOS display", ["reads the map"], role="soft")
    chain(d, ["adc", "ddc", "pp", "f1", "map"])
    d.link("pp", "f2", sa="b", sb="t", fa=0.75)
    d.link("f2", "map", sa="r", sb="l", fb=0.22)
    d.link("map", "disp", sa="b", sb="t", fa=0.7, fb=0.7)
    x0, _ = d.cell_xy(0, 1)
    d.note(x0, d.blocks["f2"].y + d.blocks["f2"].h / 2,
           "Span about 125 MHz, RBW 229 kHz,\n305,176 spectra per second, 100 %\n"
           "intercept for signals of 9.8 µs or longer")
    return d


def s5_8_f():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.78, gap_x=0.26, gap_y=0.42, legend_rows=3,
                verdict=r"Possible: full intercept only up to $f_{s,c,\max} = P/100$, about 16 MHz of span if "
                        r"$P = 2\times10^{9}$ operations per second",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("ddc", 1, 0, "DDC and filter", ["decimated", "complex samples"], role="own")
    d.block("dma", 2, 0, "PCIe DMA", ["decimated I/Q"], role="port")
    d.block("fft", 3, 0, "FFT on the RK3399", ["A72 cores, sustained", r"rate $P$ not measured"], role="problem")
    d.block("disp", 4, 0, "OOS display", ["spectra"], role="soft")
    d.block("skip", 3, 1, "Above the limit", ["frames are skipped;", "intercept falls to the", "share analysed"],
            role="soft")
    chain(d, ["adc", "ddc", "dma", "fft", "disp"])
    d.link("fft", "skip", sa="b", sb="t", kind="optional")
    return d


def s5_8_g():
    d = Diagram(5, 1, cell_w=1.25, cell_h=0.85, gap_x=0.26,
                verdict="Works: decimated I/Q at 312 MB/s for 78 MSa/s, within the measured 575–752 MiB/s; analysis "
                        "comes later",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("ddc", 1, 0, "DDC and filter", ["78 MSa/s complex,", "4 bytes per sample"], role="own")
    d.block("dma", 2, 0, "PCIe DMA", ["312 MB/s; 575–752", "MiB/s measured"], role="port")
    d.block("ram", 3, 0, "RK3399 RAM", ["gap-free record"], role="memory")
    d.block("ana", 4, 0, "Later analysis", ["not in real time"], role="soft")
    chain(d, ["adc", "ddc", "dma", "ram", "ana"])
    return d


def s5_8_h():
    d = Diagram(4, 3, cell_w=1.5, cell_h=0.62, gap_x=0.42, gap_y=0.3,
                verdict="Fits: each image fits on its own; a switch costs about 5–15 s and a restart of the "
                        "acquisition",
                verdict_kind="limited")
    d.block("oos", 0, 0, "OOS on the RK3399", ["chooses the image"], role="soft", rowspan=3)
    d.block("sw", 1, 0, "Switch", ["drivers unloaded,", "image loaded by", "JTAG or BOOT,", "drivers reloaded,",
                                   "cold boot again:", "about 5–15 s"], role="problem", rowspan=3)
    d.block("scope", 2, 0, "Scope image", ["79 % of the LUTs, 49 % of the block RAM"], role="own", colspan=2)
    d.block("lock", 2, 1, "Lock-in image, 4 demodulators", ["71 % of the LUTs, 64 % of the block RAM"], role="own",
            colspan=2)
    d.block("rtsa", 2, 2, "Spectrum-analyser image", [r"$R_\mathrm{tot}$ = 16: 60 % of the LUTs, 81 % of the "
                                                      "block RAM"], role="own", colspan=2)
    d.link("oos", "sw", kind="control")
    for k in ("scope", "lock", "rtsa"):
        d.link("sw", k, fa=fy(d, "sw", k), kind="control")
    legend_cols(d, 2)
    return d


def s5_8_i():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.7, gap_x=0.24, gap_y=0.42, legend_rows=3,
                verdict="Fits: scope, two demodulators and a PID servo at 79 % of the LUTs; the RTSA only tightly; "
                        "all three do not fit",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["scope part"], role="own")
    d.block("trig", 2, 0, "Trigger", ["and read path,", "scope part"], role="own")
    d.block("ddr", 3, 0, "DDR3 ×16", ["one controller", "and its chip"], role="memory")
    d.block("dma", 4, 0, "PCIe DMA", ["scope part"], role="own")
    d.block("oos", 5, 0, "OOS", ["switches modes", "by a register", "write"], role="soft")
    d.block("dem", 1, 1, "Demodulators", ["2 or 4; 3,300", "LUTs and 18", "DSP each"], role="own")
    d.block("pid", 2, 1, "PID servo", ["600 LUTs,", "4 DSP slices"], role="own")
    d.block("rtsa", 3, 1, "RTSA", ["map of 256 × 128", "or 512 × 256", "counts"], role="own")
    d.block("gen", 1, 2, "Generator DDS", ["arbitrary memory", "and modulation,", "scope part"], role="own")
    d.block("dac", 2, 2, "AD9744 DAC", ["S models"], role="stock")
    d.block("out", 3, 2, "AFG OUT", [], role="port")
    chain(d, ["adc", "cap", "trig", "ddr", "dma", "oos"])
    d.link("gen", "dac")
    d.link("dac", "out")
    d.link("cap", "dem", sa="b", sb="t", kind="optional")
    d.link("dem", "pid", kind="optional")
    d.link("pid", "dac", sa="b", sb="t", kind="optional")
    d.link("cap", "rtsa", sa="b", sb="t", fa=0.85, kind="optional")
    d.link("rtsa", "dma", sa="r", sb="b", fb=0.3, kind="optional")
    dem, dma = d.blocks["dem"], d.blocks["dma"]
    yg = dem.y - 0.21
    d.link("dem", "dma", sa="b", sb="b", fa=0.25, fb=0.75, kind="optional",
           via=[(dem.x + 0.25 * dem.w, yg), (dma.x + 0.75 * dma.w, yg)])
    return d


def s5_8_l():
    d = Diagram(3, 2, cell_w=2.0, cell_h=0.8, gap_x=0.6, gap_y=0.42,
                verdict="Thought experiment: pin-compatible, but 100 of the XC7Z030's I/Os take only 1.2–1.8 V",
                verdict_kind="open")
    d.block("z15", 0, 0, "XC7Z015, CLG485", ["46,200 LUTs, 160 DSP, 95 BRAM36,", "150 high-range I/Os"],
            role="stock")
    d.block("z30", 1, 0, "XC7Z030, SBG485", ["78,600 LUTs, 400 DSP, 265 BRAM36;", "50 high-range I/Os and 100",
                                             "at 1.2–1.8 V only"], role="problem")
    d.block("des", 2, 0, "New design", ["for the new part"], role="own")
    d.block("bank", 1, 1, "Bank voltages", ["of the DHO's board:", "not known"], role="problem")
    d.link("z15", "z30", label="BGA swap")
    d.link("z30", "des")
    d.link("bank", "z30", sa="t", sb="b", kind="control", label="decide the swap")
    return d


def s5_8_m():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.8, gap_x=0.26, gap_y=0.42, legend_rows=3,
                verdict="Possible: scope, lock-in and RTSA in one image are plausible on the XC7K160T, not "
                        "estimated block by block",
                verdict_kind="open")
    d.block("adc", 0, 0, "Two ADCs", ["RT8847IQ,", "interleaved to", "4 GSa/s"], role="stock")
    d.block("img", 1, 0, "One image: scope, lock-in, RTSA", ["DDC: 32 DSP per mixer, 16 samples per clock",
                                                             "RTSA: 250 MSa/s, about 200 MHz span, 6.1 µs",
                                                             "fabric: 101,400 LUTs, 600 DSP, 325 BRAM36"],
            role="own", colspan=2)
    d.block("dma", 3, 0, "PCIe Gen2 ×4", [], role="port")
    d.block("rk", 4, 0, "RK3399", ["OOS"], role="soft")
    d.block("viv", 1, 1, "Vivado or openXC7", ["codes 1 and 8–11:", "XC7K160T"], role="host")
    d.block("fmk", 2, 1, "Fudan's tools", ["codes 2–7: FMK230T,", "every unit so far"], role="problem")
    chain(d, ["adc", "img", "dma", "rk"])
    d.link("viv", "img", sa="t", sb="b", fb=0.25, kind="control", label="build")
    d.link("fmk", "img", sa="t", sb="b", fb=0.75, kind="control", label="build")
    return d


# ---------------------------------------------------------------------------------------------------------------
# Section 5.9: a DDS on the generator's DAC
# ---------------------------------------------------------------------------------------------------------------

def s5_9_a():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.8, gap_x=0.24, gap_y=0.5, legend_rows=3,
                verdict="Fits: one tone takes 300 LUTs, 1 DSP slice and 1 BRAM36; the DAC limits the purity before "
                        "the table does",
                verdict_kind="good")
    d.block("pll", 0, 0, "PLL", ["156.25 MHz,", "the ADC's clock"], role="stock")
    d.block("core", 1, 0, "DDS, single tone", ["48-bit accumulator,", r"$5.6\times10^{-7}$ Hz steps;",
                                               "quarter-wave table,", "amplitude, offset"], role="own", colspan=2)
    d.block("dac", 3, 0, "AD9744 DAC", ["14 bit,", "156.25 MSa/s"], role="stock")
    d.block("chain", 4, 0, "Analog chain", ["filters,", "amplifiers,", "relays"], role="stock")
    d.block("out", 5, 0, "AFG OUT", ["S models,", r"$f_\mathrm{out} \leq$ 62.5 MHz"], role="port")
    d.block("mod", 0, 1, "Second DDS", ["AM, FM, PM;", "+2 DSP,", "+1 BRAM36"], role="own")
    d.block("tay", 1, 1, "Taylor", ["correction:", "lower spurs,", "+1 DSP"], role="own")
    d.block("arb", 2, 1, "Arbitrary", ["memory, 16384", "× 16 bit,", "+8 BRAM36"], role="memory")
    d.block("ton", 3, 1, "Further tones", ["+1 DSP each,", "sharing the", "table"], role="own")
    d.link("pll", "core", kind="control")
    chain(d, ["core", "dac", "chain", "out"])
    core = d.blocks["core"]
    yg = core.y - 0.25
    for key, fb in (("mod", 0.08), ("ton", 0.92)):
        b = d.blocks[key]
        d.link(key, "core", sa="t", sb="b", fb=fb, kind="optional",
               via=[(b.x + b.w / 2, yg), (core.x + fb * core.w, yg)])
    d.link("tay", "core", sa="t", sb="b", fb=0.51 / core.w, kind="optional")
    d.link("arb", "core", sa="t", sb="b", fb=(d.blocks["arb"].x + 0.51 - core.x) / core.w, kind="optional")
    return d


def s5_9_b():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.72, gap_x=0.26, gap_y=0.55, legend_rows=3,
                verdict="Fits: no reference channel is needed; each further tone costs about one DSP slice",
                verdict_kind="good")
    d.block("pll", 0, 0, "PLL", ["one clock for", "ADC and DDS"], role="stock")
    d.block("dds", 1, 0, "DDS", ["phase accumulator", "and sine table"], role="own")
    d.block("dac", 2, 0, "AD9744 DAC", ["S models"], role="stock")
    d.block("out", 3, 0, "AFG OUT", [], role="port")
    d.block("dut", 4, 0, "Device", ["under test"], role="signal")
    d.block("adc", 4, 1, "Front end, ADC", ["1.25 GSa/s"], role="stock")
    d.block("dem", 3, 1, "Demodulator", ["mixer and", "filters"], role="own")
    d.block("dma", 2, 1, "PCIe DMA", [], role="port")
    d.block("cor", 1, 1, "Delay correction", ["one complex factor", "per frequency"], role="soft")
    d.block("rk", 0, 1, "OOS", [r"$X$ and $Y$"], role="soft")
    d.link("pll", "dds", kind="control")
    chain(d, ["dds", "dac", "out", "dut"])
    d.link("dut", "adc", sa="b", sb="t", fa=0.6, fb=0.6)
    for a, b in (("adc", "dem"), ("dem", "dma"), ("dma", "cor"), ("cor", "rk")):
        d.link(a, b, sa="l", sb="r")
    dds, dem, pll, adc = d.blocks["dds"], d.blocks["dem"], d.blocks["pll"], d.blocks["adc"]
    y1 = dds.y - 0.18
    d.link("dds", "dem", sa="b", sb="t", kind="control", label="same phase as LO",
           via=[(dds.x + dds.w / 2, y1), (dem.x + dem.w / 2, y1)])
    y2 = dds.y - 0.40
    d.link("pll", "adc", sa="b", sb="t", fb=0.25, kind="control",
           via=[(pll.x + pll.w / 2, y2), (adc.x + 0.25 * adc.w, y2)])
    return d


def s5_9_c():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.72, gap_x=0.26, gap_y=0.55, legend_rows=3,
                verdict=r"Fits: 200 points in 0.24 s at $T$ = 1 ms and 0.2 ms of settling; the stock Bode takes "
                        "about 0.1 s per point",
                verdict_kind="good")
    d.block("step", 0, 0, "Sweep control", ["steps the DDS,", r"same time $T$ at", "every point"], role="own")
    d.block("dds", 1, 0, "DDS", ["on the ADC's", "clock"], role="own")
    d.block("dac", 2, 0, "AD9744 DAC", ["S models"], role="stock")
    d.block("out", 3, 0, "AFG OUT", [], role="port")
    d.block("dut", 4, 0, "Device", ["under test"], role="signal")
    d.block("adc", 4, 1, "Front ends, ADC", ["input and output", "channels"], role="stock")
    d.block("dem", 3, 1, "Two demodulators", ["one per channel,", "together"], role="own")
    d.block("ratio", 2, 1, "Ratio", [r"$Z_\mathrm{out}/Z_\mathrm{in}$", "per point"], role="own")
    d.block("rk", 1, 1, "OOS", ["Bode plot"], role="soft")
    d.link("step", "dds", kind="control")
    chain(d, ["dds", "dac", "out", "dut"])
    d.link("dut", "adc", sa="b", sb="t", fa=0.75, fb=0.75, label="output")
    out, adc, dds, dem = d.blocks["out"], d.blocks["adc"], d.blocks["dds"], d.blocks["dem"]
    ym = out.y - 0.2
    d.link("out", "adc", sa="b", sb="t", fa=0.8, fb=0.3, label="input",
           via=[(out.x + 0.8 * out.w, ym), (adc.x + 0.3 * adc.w, ym)], label_at=1)
    y1 = dds.y - 0.38
    d.link("dds", "dem", sa="b", sb="t", fb=0.3, kind="control", label="LO",
           via=[(dds.x + dds.w / 2, y1), (dem.x + 0.3 * dem.w, y1)], label_at=1)
    for a, b in (("adc", "dem"), ("dem", "ratio"), ("ratio", "rk")):
        d.link(a, b, sa="l", sb="r")
    return d


def s5_9_d():
    d = Diagram(5, 3, cell_w=1.25, cell_h=0.66, gap_x=0.26, gap_y=0.42, legend_rows=3,
                verdict="Fits: a sine-only tracking generator takes the RTSA image from 77 to 78 of 95 BRAM36; with "
                        "an arbitrary memory 86, tight",
                verdict_kind="good")
    d.block("dds", 0, 0, "Tracking DDS", ["swept, or a", "multi-tone comb"], role="own")
    d.block("dac", 1, 0, "AD9744 DAC", ["up to 60 MHz"], role="stock")
    d.block("out", 2, 0, "AFG OUT", [], role="port")
    d.block("dut", 3, 0, "Device", ["under test"], role="signal")
    d.block("adc", 3, 1, "Front end, ADC", [], role="stock")
    d.block("rtsa", 2, 1, "RTSA", ["DDC, filter, FFT,", "density map"], role="own")
    d.block("rk", 1, 1, "OOS display", ["scalar response"], role="soft")
    d.block("dem", 2, 2, "Demodulators", ["with them: vector", "network analysis"], role="own")
    chain(d, ["dds", "dac", "out", "dut"])
    d.link("dut", "adc", sa="b", sb="t")
    d.link("adc", "rtsa", sa="l", sb="r")
    d.link("rtsa", "rk", sa="l", sb="r")
    d.link("rtsa", "dds", sa="t", sb="b", fa=0.2, fb=0.5, kind="control", label="in step with the spectra",
           label_at=1)
    d.link("adc", "dem", sa="b", sb="r", kind="optional")
    d.link("dem", "rk", sa="l", sb="b", kind="optional")
    return d


def s5_9_e():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.5,
                verdict="Fits: about 0.26 µs of pipeline plus about 0.02 µs of DAC and output stage; the input "
                        "delay is not measured",
                verdict_kind="good")
    d.block("plant", 0, 0, "Plant", ["the system", "under control"], role="signal")
    d.block("fe", 1, 0, "Front end, ADC", ["delay not", "measured"], role="stock")
    d.block("dem", 2, 0, "Demodulator", ["and filter"], role="own")
    d.block("pid", 3, 0, "PID", ["+600 LUTs,", "+4 DSP slices"], role="own")
    d.block("codes", 4, 0, "DAC codes", ["DC level or", "modulation"], role="own")
    d.block("dac", 5, 0, "AD9744 DAC", ["S models"], role="stock")
    d.block("chain", 5, 1, "Output chain", ["filters 13 ns;", "with the DAC", "about 0.02 µs"], role="stock")
    d.block("out", 4, 1, "AFG OUT", ["relays must not", "switch in a loop"], role="port")
    chain(d, ["plant", "fe", "dem", "pid", "codes", "dac"])
    d.link("dac", "chain", sa="b", sb="t")
    d.link("chain", "out", sa="l", sb="r")
    plant, out = d.blocks["plant"], d.blocks["out"]
    yf = out.y + 0.22 * out.h
    d.link("out", "plant", sa="l", sb="b", fa=0.22, kind="feedback",
           via=[(plant.x + plant.w / 2, yf)])
    x0, _ = d.cell_xy(1, 1)
    d.note(x0, out.y + 0.62 * out.h, "Demodulator, filter and PID: 40 pipeline cycles,\n"
                                     "0.26 µs at 156.25 MHz (an estimate)")
    return d


def s5_9_f():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.78, gap_x=0.26, gap_y=0.42,
                verdict="Conditional: an own image needs a JESD204B transmitter, and the generator option, standard "
                        "on the MHO98",
                verdict_kind="open")
    d.block("dds", 0, 0, "Two own DDS", ["48-bit accumulators,", r"$8.9\times10^{-7}$ Hz steps", "at 250 MHz"],
            role="own")
    d.block("jesd", 1, 0, "JESD204B", ["transmitter, needed;", "LiteJESD204B is", "one candidate"],
            role="problem")
    d.block("dac", 2, 0, "DAC38J82", ["dual 16 bit,", "option board"], role="stock")
    d.block("amp", 3, 0, "THS3491", ["amplifier"], role="stock")
    d.block("out", 4, 0, "Two outputs", ["up to 100 MHz", "with AFG100"], role="port")
    d.block("mem", 0, 1, "Waveform", ["memories, 16384", "samples each"], role="memory")
    chain(d, ["dds", "jesd", "dac", "amp", "out"])
    d.link("mem", "dds", sa="t", sb="b")
    return d


# ---------------------------------------------------------------------------------------------------------------
# Section 5.10: ENOB, noise and the front end
# ---------------------------------------------------------------------------------------------------------------

def s5_10_a():
    d = Diagram(5, 1, cell_w=1.25, cell_h=0.95, gap_x=0.26,
                verdict="Existing: 7.6–7.9 effective bits up to 10 MHz, a lower bound for the converter, since the "
                        "generator is in the chain",
                verdict_kind="limited")
    d.block("gen", 0, 0, "Built-in generator", ["1.6 Vpp sine at", "1, 10 and 50 MHz;", "its harmonics and",
                                                "noise are included"], role="problem")
    d.block("fe", 1, 0, "CH1 front end", ["0.25 V/div,", "sine at −2.7 dBFS"], role="stock")
    d.block("adc", 2, 0, "ADC", ["one channel,", "1.25 GSa/s, cores'", "offsets matched"], role="stock")
    d.block("ana", 3, 0, "OOS error budget", ["SINAD, noise,", "harmonics,", "core spurs"], role="soft")
    d.block("res", 4, 0, "Result", ["SINAD 44.6 and", "46.4 dB at 1 and", "10 MHz, 35.2 dB", "at 50 MHz"],
            role="soft")
    chain(d, ["gen", "fe", "adc", "ana", "res"])
    legend_cols(d, 2)
    return d


def s5_10_b():
    d = Diagram(5, 1, cell_w=1.25, cell_h=0.8, gap_x=0.26,
                verdict="Untested: would give the ADC's own figures; the MHO900's data sheet gives 8.0–8.5 bits at "
                        "10 MHz",
                verdict_kind="open")
    d.block("gen", 0, 0, "External generator", ["low distortion"], role="signal")
    d.block("bpf", 1, 0, "Band-pass filter", [], role="signal")
    d.block("fe", 2, 0, "Front end", ["one input"], role="stock")
    d.block("adc", 3, 0, "ADC", ["1.25 GSa/s"], role="stock")
    d.block("ana", 4, 0, "OOS analysis", ["the ADC's own", "figures"], role="soft")
    chain(d, ["gen", "bpf", "fe", "adc", "ana"])
    legend_cols(d, 2)
    return d


def s5_10_c():
    d = Diagram(5, 1, cell_w=1.25, cell_h=0.85, gap_x=0.26,
                verdict=r"Untested: easy under OOS; the front end's $1/f$ corner and its offset drift have not been "
                        "measured",
                verdict_kind="open")
    d.block("term", 0, 0, "Input shorted", ["or terminated"], role="signal")
    d.block("fe", 1, 0, "Front end", ["most sensitive", "range, 20 MHz", "limit on"], role="stock")
    d.block("adc", 2, 0, "ADC", ["1–10 MSa/s"], role="stock")
    d.block("rec", 3, 0, "Long raw records", ["under OOS"], role="soft")
    d.block("psd", 4, 0, "Welch PSD", ["from about 1 Hz:", r"$1/f$ corner", "and drift"], role="soft")
    chain(d, ["term", "fe", "adc", "rec", "psd"])
    legend_cols(d, 2)
    return d


# ---------------------------------------------------------------------------------------------------------------
# Section 5.11: the generator board of a DHO914S
# ---------------------------------------------------------------------------------------------------------------

def s5_11_a():
    d = Diagram(6, 3, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.42, legend_rows=1,
                verdict="Existing: DC-coupled throughout; its parts would allow about −150 dBc/Hz and −60 to "
                        "−70 dBc, Rigol specifies −40 dBc",
                verdict_kind="good")
    d.block("j1", 0, 0, "J1, 40 pins", ["14 data bits,", "CLOCK, REFIO,", "Offsets, K1–K5,", "AFG_EN"], role="port")
    d.block("dac", 1, 0, "AD9744 (U1)", [r"$R_\mathrm{SET}$ = 2 kΩ,", r"$I_\mathrm{FS}$ = 2–20 mA,",
                                         "49.9 Ω loads"], role="stock")
    d.block("flt", 2, 0, "Reconstruction", ["filter, 9th order,", "elliptic, zeros", "from 100.3 MHz"],
            role="stock")
    d.block("amp", 3, 0, "AD8009 (U6)", ["difference", "amplifier,", "gain 1.83"], role="stock")
    d.block("src", 4, 0, "Source 63.2 Ω", ["13.3 Ω, BAV99W", "clamp, 49.9 Ω"], role="stock")
    d.block("att", 5, 0, "Relay π pads", ["K1 10.2 dB,", "K2 and K3", "19.8 dB each"], role="stock")
    d.block("cm", 1, 1, "Common mode", ["TP1282 (U5) and", "Q5 hold the", "outputs at 0 V"], role="stock")
    d.block("ofp", 3, 1, "Offset path", ["×5.02 by U7,", "pole at 4 Hz,", "11 µF, 259 Ω"], role="stock")
    d.block("node", 5, 1, "Offset node", ["after the pads"], role="stock")
    d.block("ths", 5, 2, "K4: THS3095", ["gain 10.09 or", "bypassed; 49.9 Ω", "back-termination"], role="stock")
    d.block("k5", 4, 2, "K5, π filter", ["37 pF, 160 nH,", "37 pF"], role="stock")
    d.block("bnc", 3, 2, "J2 pin 5", ["to the BNC,", "AFG OUT"], role="port")
    d.block("prot", 1, 2, "Protection", ["four LM339: ±3.4 V after the", "pads, ±11.5 V at the output;",
                                         "J2 pin 9"], role="stock", colspan=2)
    chain(d, ["j1", "dac", "flt", "amp", "src", "att"])
    d.link("cm", "dac", sa="t", sb="b", kind="control")
    j1, ofp = d.blocks["j1"], d.blocks["ofp"]
    yg = j1.y - 0.21
    d.link("j1", "ofp", sa="b", sb="t", kind="control", label="Offsets",
           via=[(j1.x + j1.w / 2, yg), (ofp.x + ofp.w / 2, yg)], label_at=1, label_dx=0.55)
    d.link("att", "node", sa="b", sb="t")
    d.link("ofp", "node")
    d.link("node", "ths", sa="b", sb="t")
    d.link("ths", "k5", sa="l", sb="r")
    d.link("k5", "bnc", sa="l", sb="r")
    return d


def s5_11_b():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.8, gap_x=0.26, gap_y=0.42,
                verdict="Conditional: tones up to about 75 MHz become usable, if the CLOCK line on J1 comes from an "
                        "FPGA pin",
                verdict_kind="open")
    d.block("dds", 0, 0, "Own DDS", ["at 210 MSa/s"], role="own")
    d.block("dac", 1, 0, "AD9744 DAC", ["rated to", "210 MSa/s"], role="stock")
    d.block("flt", 2, 0, "Reconstruction", ["filter, zeros", "from 100.3 MHz"], role="stock")
    d.block("chain", 3, 0, "Output chain", ["as traced"], role="stock")
    d.block("out", 4, 0, "AFG OUT", ["images of 60 and", "70 MHz tones at", "−90 and −87 dBc"], role="port")
    d.block("clk", 1, 1, "CLOCK on J1", ["driven by an FPGA", "pin? Not yet known"], role="problem")
    chain(d, ["dds", "dac", "flt", "chain", "out"])
    d.link("clk", "dac", sa="t", sb="b", kind="control", label="210 MHz")
    return d


def s5_11_c():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.78, gap_x=0.26, gap_y=0.42,
                verdict=r"Recommended: DDS at full scale, 20 dB by REFIO and 0–50 dB by relays; a tenfold cut of "
                        r"$I_\mathrm{FS}$ costs about 16 dB of S/N",
                verdict_kind="good")
    d.block("dds", 0, 0, "DDS", ["at full digital", "scale"], role="own")
    d.block("dac", 1, 0, "AD9744 DAC", [r"$I_\mathrm{FS}$ = 2–20 mA"], role="stock")
    d.block("amp", 2, 0, "Filter, AD8009", [], role="stock")
    d.block("att", 3, 0, "Relay π pads", ["0–50 dB in", "10 dB steps:", "the quiet way down"], role="stock")
    d.block("out", 4, 0, "AFG OUT", [], role="port")
    d.block("ref", 1, 1, "Control DAC", ["amplitude word;", "REFIO 0.1–1.25 V,", "20 dB"], role="stock")
    d.block("gpio", 3, 1, "RK3399 GPIOs", ["switch the relays"], role="soft")
    chain(d, ["dds", "dac", "amp", "att", "out"])
    d.link("ref", "dac", sa="t", sb="b", kind="control")
    d.link("gpio", "att", sa="t", sb="b", kind="control")
    return d


def s5_11_d():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.78, gap_x=0.26, gap_y=0.42,
                verdict="Recommended: DC and slow servo signals through the DAC codes; the analog offset path suits "
                        "static offsets only",
                verdict_kind="good")
    d.block("srv", 0, 0, "Servo or DC level", ["in the own image"], role="own")
    d.block("codes", 1, 0, "DAC codes", ["at full speed"], role="own")
    d.block("dac", 2, 0, "AD9744 DAC", [], role="stock")
    d.block("chain", 3, 0, "Output chain", ["DC-coupled from", "the DAC to the", "socket"], role="stock")
    d.block("out", 4, 0, "AFG OUT", [], role="port")
    d.block("ofs", 3, 1, "Analog offset path", ["poles at 4 Hz and", "2.9 kHz: static", "offsets only"],
            role="problem")
    chain(d, ["srv", "codes", "dac", "chain", "out"])
    d.link("ofs", "chain", sa="t", sb="b", kind="optional")
    return d


def s5_11_e():
    d = Diagram(3, 2, cell_w=2.0, cell_h=0.8, gap_x=0.6, gap_y=0.42,
                verdict="Works: the module ran on a DHO804 but kept 5–10 mVpp of noise and crosstalk; its builder "
                        "suspects the regulators",
                verdict_kind="limited")
    d.block("main", 0, 0, "DHO804 main board", ["the same FPGA file", "as the S models"], role="stock")
    d.block("mod", 1, 0, "Generator module", ["built by a forum", "user for a DHO804"], role="port")
    d.block("out", 2, 0, "Output", ["5–10 mVpp of noise", "and crosstalk"], role="port")
    d.block("reg", 1, 1, "Switching regulators", ["of the module,", "suspected by", "its builder"], role="problem")
    chain(d, ["main", "mod", "out"])
    d.link("reg", "mod", sa="t", sb="b", kind="control", label="noise")
    return d


# ---------------------------------------------------------------------------------------------------------------
# A compact form for the smaller figures: blocks (key, col, row, title, lines, role[, options]) and links
# (a, b[, options]). The legend gets the rows it needs: two columns for up to four entries, else three.
# ---------------------------------------------------------------------------------------------------------------

def fig(verdict, kind, blocks, links, cols=5, rows=1, cell_w=1.25, cell_h=0.78, gap_x=0.26, gap_y=0.42, **kw):
    roles = {b[5] for b in blocks}
    kinds = {(lk[2] if len(lk) > 2 else {}).get("kind", "data") for lk in links}
    n = len(roles) + len(kinds)
    ncol = 2 if n <= 4 else 3
    kw.setdefault("legend_rows", math.ceil(n / ncol))
    d = Diagram(cols, rows, cell_w=cell_w, cell_h=cell_h, gap_x=gap_x, gap_y=gap_y, verdict=verdict,
                verdict_kind=kind, **kw)
    for b in blocks:
        d.block(*b[:6], **(b[6] if len(b) > 6 else {}))
    for lk in links:
        d.link(lk[0], lk[1], **(lk[2] if len(lk) > 2 else {}))
    legend_cols(d, ncol)
    return d


OPT = {"kind": "optional"}
CTL = {"kind": "control"}
FB = {"kind": "feedback"}
DOWN = {"sa": "b", "sb": "t"}
UP = {"sa": "t", "sb": "b"}
LEFT = {"sa": "l", "sb": "r"}


def now_path(blocks, links, col_from, col_to, src="adc", dst="oos"):
    """The reduced version that works now (the * of the wishlist): software on gapped records, as an optional row."""
    blocks.append(("now", col_from, 1, "Now: software", ["on gapped", "records"], "soft", {"colspan": col_to - col_from + 1}))
    links.append((src, "now", {"sa": "b", "sb": "l", "kind": "optional"}))
    links.append(("now", dst, {"sa": "r", "sb": "b", "kind": "optional"}))


# ---------------------------------------------------------------------------------------------------------------
# Section 5.12: the wishlist, one figure per row of its table
# ---------------------------------------------------------------------------------------------------------------

def w01():
    b = [("sig", 0, 0, "Signal", ["and, if external,", "a reference"], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("dem", 2, 0, "4–8 demodulators", ["own image"], "own"),
         ("dma", 3, 0, "PCIe DMA", [r"gap-free $X$, $Y$"], "port"),
         ("oos", 4, 0, "OOS", ["lock-in display"], "soft")]
    lk = [("sig", "adc"), ("adc", "dem"), ("dem", "dma"), ("dma", "oos")]
    now_path(b, lk, 2, 3)
    return fig("Class I* on the DHO and DHO S, T* on the MHO900: 4–8 demodulators fit; a gapped version works now",
               "good", b, lk, rows=2)


def w02():
    b = [("sig", 0, 0, "Signal", ["strong", "fundamental"], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("dem", 2, 0, "Demodulators", [r"at $f$, $2f$, $3f$, …"], "own"),
         ("dma", 3, 0, "PCIe DMA", [], "port"),
         ("oos", 4, 0, "OOS", [r"$X_n$ and $Y_n$"], "soft"),
         ("harm", 1, 1, "The scope's own", ["harmonics, −47 to", r"−58 dBc, land on $nf$"], "problem")]
    lk = [("sig", "adc"), ("adc", "dem"), ("dem", "dma"), ("dma", "oos"),
          ("harm", "dem", {"sa": "r", "sb": "b", "label": "bias"})]
    return fig("Class I* on the DHO and DHO S, T* on the MHO900: the chain's own harmonics bias the readings at $nf$",
               "good", b, lk, rows=2)


def w03():
    b = [("sig", 0, 0, "Modulated signal", [r"carrier $f_c$,", r"modulation $f_m$"], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("dem", 2, 0, "Three", ["demodulators", r"at $f_c$ and $f_c \pm f_m$"], "own"),
         ("dma", 3, 0, "PCIe DMA", [], "port"),
         ("oos", 4, 0, "OOS", ["AM, FM and", "sidebands"], "soft")]
    lk = [("sig", "adc"), ("adc", "dem"), ("dem", "dma"), ("dma", "oos")]
    return fig("Class I on the DHO and DHO S, T on the MHO900: fits a lock-in image, but not beside the scope",
               "good", b, lk)


def w04():
    b = [("sig", 0, 0, "Signal", ["e.g. a beat note"], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("dem", 2, 0, "Demodulator", ["phase detector"], "own"),
         ("loop", 3, 0, "Loop filter", ["tracks the", "phase"], "own"),
         ("oos", 4, 0, "OOS", ["phase and", "frequency"], "soft"),
         ("clk", 1, 1, "Sample clock", ["close-in phase", "noise not measured"], "stock"),
         ("nco", 2, 1, "NCO", ["steered by", "the loop"], "own")]
    lk = [("sig", "adc"), ("adc", "dem"), ("dem", "loop"), ("loop", "oos"),
          ("loop", "nco", {"sa": "b", "sb": "r", "kind": "feedback"}),
          ("nco", "dem", {"sa": "t", "sb": "b", "kind": "control"}),
          ("clk", "adc", {"sa": "t", "sb": "b", "kind": "control"})]
    return fig("Class I on the DHO and DHO S, T on the MHO900: white floor 0.14 µrad/√Hz; $1/f$ and clock "
               "noise unmeasured", "good", b, lk, rows=2)


def w05():
    b = [("sig", 0, 0, "Signal", [], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("rec", 2, 0, "Stock records", ["long records"], "stock"),
         ("dma", 3, 0, "PCIe read", ["280–340 MB/s"], "port"),
         ("oos", 4, 0, "FFT in OOS", ["fine RBW from", "long records"], "soft")]
    lk = [("sig", "adc"), ("adc", "rec"), ("rec", "dma"), ("dma", "oos")]
    return fig("Class N on all three: an FFT of transferred records works today; long records give a fine RBW",
               "good", b, lk)


def w06():
    b = [("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("ddc", 1, 0, "DDC and filter", ["decimation"], "own"),
         ("fft", 2, 0, "FFT", ["on every sample,", "with overlap"], "own"),
         ("map", 3, 0, "Density map", ["block RAM"], "memory"),
         ("oos", 4, 0, "OOS display", [], "soft")]
    lk = [("adc", "ddc"), ("ddc", "fft"), ("fft", "map"), ("map", "oos")]
    return fig("Class T on all three: a dedicated image, 77 of 95 BRAM36 for a 62.5 MHz real-time span",
               "limited", b, lk)


def w07():
    b = [("sig", 0, 0, "RF input", [], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("ddc", 2, 0, "Several DDCs", ["receivers in an", "own image"], "own"),
         ("rk", 3, 0, "RK3399", ["OOS"], "soft"),
         ("usb", 4, 0, "USB 2.0", ["at most 3.6 MSa/s", "complex"], "problem"),
         ("pc", 5, 0, "Computer", ["SDR software"], "host")]
    lk = [("sig", "adc"), ("adc", "ddc"), ("ddc", "rk"), ("rk", "usb"), ("usb", "pc")]
    return fig("Class I on the DHO and DHO S, T on the MHO900: output at most 3.6 MSa/s complex over USB 2.0",
               "good", b, lk, cols=6, cell_w=1.02, gap_x=0.24)


def w08():
    b = [("sig", 0, 0, "Pulses", ["or edges"], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("edge", 2, 0, "Edge detector", ["interpolated;", "jitter up to about", "50 ps rms"], "own"),
         ("dma", 3, 0, "PCIe DMA", ["gap-free time", "stamps"], "port"),
         ("oos", 4, 0, "OOS", ["interval", "statistics"], "soft")]
    lk = [("sig", "adc"), ("adc", "edge"), ("edge", "dma"), ("dma", "oos")]
    now_path(b, lk, 2, 3)
    return fig("Class I* on the DHO and DHO S, T* on the MHO900: interpolation on 1.25 GSa/s, planned gap-free",
               "good", b, lk, rows=2)


def w09():
    b = [("sig", 0, 0, "Pulses", [], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("ph", 2, 0, "Pulse height", ["or counts"], "own"),
         ("hist", 3, 0, "Histogram", ["16k × 32 bit:", "16 BRAM36"], "memory"),
         ("oos", 4, 0, "OOS", ["reads it"], "soft")]
    lk = [("sig", "adc"), ("adc", "ph"), ("ph", "hist"), ("hist", "oos")]
    now_path(b, lk, 2, 3)
    return fig("Class I* on the DHO and DHO S, T* on the MHO900: 16 BRAM36 per 16k × 32-bit histogram",
               "good", b, lk, rows=2)


def w10():
    b = [("sig", 0, 0, "Signal", ["periodic"], "signal"),
         ("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("gate", 2, 0, "Gated sums", ["on 0.8 ns", "samples"], "own"),
         ("pwa", 3, 0, "Waveform", ["analyser: 1024", "bins, 2 BRAM36"], "memory"),
         ("oos", 4, 0, "OOS", [], "soft"),
         ("trg", 2, 1, "Trigger", ["from an input or", "the generator"], "signal")]
    lk = [("sig", "adc"), ("adc", "gate"), ("gate", "pwa"), ("pwa", "oos"),
          ("trg", "gate", {"sa": "t", "sb": "b", "kind": "control"})]
    return fig("Class I* on the DHO and DHO S, T* on the MHO900: gated sums on 0.8 ns samples, 2 BRAM36 for 1024 "
               "bins", "good", b, lk, rows=2)


def w11():
    b = [("sig", 0, 0, "Source", ["under test, on", "two channels"], "signal"),
         ("adc", 1, 0, "Two inputs", ["625 MSa/s each"], "stock"),
         ("ph", 2, 0, "Two phase", ["demodulators"], "own"),
         ("dma", 3, 0, "PCIe DMA", ["gap-free data"], "port"),
         ("oos", 4, 0, "OOS", ["cross-spectrum,", "Allan deviation"], "soft")]
    lk = [("sig", "adc"), ("adc", "ph"), ("ph", "dma"), ("dma", "oos")]
    return fig(r"Class I* on the DHO and DHO S, T* on the MHO900: $M$ cross-spectra lower the floor by "
               r"$5\log_{10}M$ dB", "good", b, lk)


def w12():
    b = [("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("dem", 1, 0, "Demodulators", [], "own"),
         ("ar", 2, 0, "Arithmetic", ["a few DSP", "slices"], "own"),
         ("dma", 3, 0, "PCIe DMA", [], "port"),
         ("oos", 4, 0, "OOS", ["ratios,", "normalisation"], "soft"),
         ("sw", 3, 1, "Software", ["for slow data"], "soft")]
    lk = [("adc", "dem"), ("dem", "ar"), ("ar", "dma"), ("dma", "oos"),
          ("dem", "sw", {"sa": "b", "sb": "l", "kind": "optional"}),
          ("sw", "oos", {"sa": "r", "sb": "b", "kind": "optional"})]
    return fig("Class I* on the DHO and DHO S, T* on the MHO900: a few DSP slices, or software for slow data",
               "good", b, lk, rows=2)


def w13():
    b = [("rec", 0, 0, "Records", ["stock FPGA,", "gapped"], "stock"),
         ("rk", 1, 0, "RK3399", ["OOS"], "soft"),
         ("usb", 2, 0, "USB 2.0 gadget", ["14.4 MB/s: 3.6", "MSa/s complex"], "port"),
         ("pc", 3, 0, "Computer", ["logging"], "host"),
         ("eth", 2, 1, "100 Mbit Ethernet", ["11.7 MB/s: 2.9", "MSa/s complex"], "port")]
    lk = [("rec", "rk"), ("rk", "usb"), ("usb", "pc"),
          ("rk", "eth", {"sa": "b", "sb": "l"}), ("eth", "pc", {"sa": "r", "sb": "b"})]
    return fig("Class N on all three: 3.6 MSa/s complex, the range of Zurich's streams; raw full-rate streaming "
               "is blocked", "good", b, lk, cols=4, rows=2, cell_w=1.5, gap_x=0.42)


def w14():
    b = [("dds", 0, 0, "DDS in the FPGA", ["stock: 25 MHz;", "own: to 60 MHz"], "stock"),
         ("dac", 1, 0, "AD9744 DAC", ["S models"], "stock"),
         ("chain", 2, 0, "Analog chain", [], "stock"),
         ("out", 3, 0, "AFG OUT", [], "port"),
         ("ddr", 0, 1, "DDR3", ["long waveforms"], "memory"),
         ("miss", 1, 1, "No generator board", ["on the DHO800 and the plain DHO900"], "problem", {"colspan": 2})]
    lk = [("dds", "dac"), ("dac", "chain"), ("chain", "out"), ("ddr", "dds", {"sa": "t", "sb": "b",
                                                                              "kind": "optional"})]
    return fig("Class B on the DHO, N on the DHO S and the MHO900: stock to 25 MHz, an own DDS to 60 MHz",
               "limited", b, lk, cols=4, rows=2, cell_w=1.5, gap_x=0.42)


def w15():
    b = [("gen", 0, 0, "Generator", ["built-in, or an", "external source"], "signal"),
         ("dut", 1, 0, "Device", ["under test; currents", "through a shunt"], "signal"),
         ("adc", 2, 0, "Two channels", ["input and output"], "stock"),
         ("rec", 3, 0, "Stock records", ["read over PCIe"], "stock"),
         ("oos", 4, 0, "OOS Bode", ["with the software", "fixes"], "soft"),
         ("coh", 3, 1, "Coherent version", ["own image"], "own")]
    lk = [("gen", "dut"), ("dut", "adc"), ("adc", "rec"), ("rec", "oos"),
          ("adc", "coh", {"sa": "b", "sb": "l", "kind": "optional"}),
          ("coh", "oos", {"sa": "r", "sb": "b", "kind": "optional"})]
    return fig("Class N* on the DHO, N on the DHO S and the MHO900: OOS's Bode with the software fixes",
               "good", b, lk, rows=2)


def _loop_back(lk, src, dst, src_block_side="b"):
    lk.append((src, dst, {"sa": src_block_side, "sb": "b", "kind": "feedback"}))


def w16():
    b = [("plant", 0, 0, "Plant", [], "signal"),
         ("adc", 1, 0, "Front end, ADC", [], "stock"),
         ("pid", 2, 0, "PID or IIR filter", [r"$\tau$ = 0.3–1 µs:", "420–125 kHz"], "own"),
         ("dac", 3, 0, "AD9744 DAC", ["one output,", "S models"], "stock"),
         ("out", 4, 0, "AFG OUT", [], "port"),
         ("miss", 2, 1, "No analog output", ["on the DHO without", "the generator"], "problem", {"colspan": 2})]
    lk = [("plant", "adc"), ("adc", "pid"), ("pid", "dac"), ("dac", "out")]
    d = fig("Class B on the DHO, I on the DHO S, T on the MHO900: one output, 420–125 kHz of loop bandwidth",
            "limited", b, lk, rows=2, gap_y=0.5, legend_rows=3)
    out, plant = d.blocks["out"], d.blocks["plant"]
    yb = out.y - 0.2
    d.link("out", "plant", sa="b", sb="b", kind="feedback",
           via=[(out.x + out.w / 2, yb), (plant.x + plant.w / 2, yb)])
    legend_cols(d, 3)
    return d


def w17():
    b = [("las", 0, 0, "Two lasers", [], "signal"),
         ("pd", 1, 0, "Photodiode", ["beat note within", "the input band"], "signal"),
         ("adc", 2, 0, "ADC", ["12 bit,", "1.25 GSa/s"], "stock"),
         ("pll", 3, 0, "Phase detector", ["and PID"], "own"),
         ("dac", 4, 0, "AD9744 DAC", ["one output"], "stock"),
         ("miss", 3, 1, "No analog output", ["on the DHO without", "the generator"], "problem", {"colspan": 2})]
    lk = [("las", "pd"), ("pd", "adc"), ("adc", "pll"), ("pll", "dac")]
    d = fig("Class B on the DHO, I on the DHO S, T on the MHO900: one output suffices for an offset lock",
            "limited", b, lk, rows=2, gap_y=0.5)
    dac, las = d.blocks["dac"], d.blocks["las"]
    yb = dac.y - 0.2
    d.link("dac", "las", sa="b", sb="b", kind="feedback", label="laser current",
           via=[(dac.x + dac.w / 2, yb), (las.x + las.w / 2, yb)], label_at=1, label_dx=-0.9)
    legend_cols(d, 3)
    return d


def w18():
    b = [("las", 0, 0, "Diode laser", [], "signal"),
         ("cav", 1, 0, "Cavity", [], "signal"),
         ("pd", 2, 0, "Photodiode", [], "signal"),
         ("adc", 3, 0, "ADC", [], "stock"),
         ("dem", 4, 0, "Demodulator", ["and PID"], "own"),
         ("sum", 4, 1, "Sum", ["correction and", "modulation"], "own"),
         ("dac", 3, 1, "One output", ["both must drive", "the same actuator"], "problem")]
    lk = [("las", "cav"), ("cav", "pd"), ("pd", "adc"), ("adc", "dem"), ("dem", "sum", DOWN),
          ("sum", "dac", LEFT), ("dac", "las", {"sa": "l", "sb": "b", "kind": "feedback"})]
    return fig("Class B on the DHO, T on the DHO S and the MHO900: one output carries both the modulation and the "
               "correction", "limited", b, lk, rows=2)


def w19():
    b = [("plant", 0, 0, "Plant", ["several actuators,", "each dithered"], "signal"),
         ("adc", 1, 0, "Four inputs", [], "stock"),
         ("dem", 2, 0, "Four", ["demodulators,", "one per tone"], "own"),
         ("pid", 3, 0, "Controllers", ["one per", "actuator"], "own"),
         ("out", 4, 0, "One output", ["each actuator", "needs its own"], "problem")]
    lk = [("plant", "adc"), ("adc", "dem"), ("dem", "pid"), ("pid", "out")]
    d = fig("Class B on the DHO, T on the DHO S and the MHO900: four tones can be demodulated, but there is one "
            "output", "limited", b, lk, gap_y=0.5, bottom_extra=0.3)
    out, plant = d.blocks["out"], d.blocks["plant"]
    yb = out.y - 0.2
    d.link("out", "plant", sa="b", sb="b", kind="feedback",
           via=[(out.x + out.w / 2, yb), (plant.x + plant.w / 2, yb)])
    legend_cols(d, 3)
    return d


def w20():
    b = [("seq", 0, 0, "Pulse sequence", ["DDS bursts"], "own"),
         ("dac", 1, 0, "AD9744 DAC", [], "stock"),
         ("out", 2, 0, "AFG OUT", ["transmit"], "port"),
         ("smp", 3, 0, "Sample or", ["transducer"], "signal"),
         ("aux", 0, 1, "AUX OUT", ["gate or blanking"], "port"),
         ("oos", 1, 1, "OOS", ["records"], "soft"),
         ("ddc", 2, 1, "DDC", ["receive"], "own"),
         ("adc", 3, 1, "Front end, ADC", [], "stock"),
         ("miss", 4, 1, "No generator", ["on the DHO"], "problem")]
    lk = [("seq", "dac"), ("dac", "out"), ("out", "smp"), ("smp", "adc", DOWN), ("adc", "ddc", LEFT),
          ("ddc", "oos", LEFT), ("seq", "aux", {"sa": "b", "sb": "t", "kind": "control"})]
    return fig("Class B on the DHO, T on the DHO S and the MHO900: transmit on the generator, receive by DDC",
               "limited", b, lk, rows=2)


def w21():
    b = [("oos", 0, 0, "OOS", ["mode register"], "soft", {"rowspan": 2}),
         ("img", 1, 0, "One image", ["scope, two demodulators and a", "PID servo: modes switch at once"], "own",
          {"colspan": 2}),
         ("sw", 1, 1, "Switch", ["5–15 s"], "problem"),
         ("sep", 2, 1, "Separate image", ["spectrum analyser", "or more demodulators"], "own"),
         ("pr", 3, 1, "Partial", ["reconfiguration:", "not tried"], "own")]
    lk = [("oos", "img", {"fa": 0.80303, "kind": "control"}), ("oos", "sw", {"fa": 0.19697, "kind": "control"}),
          ("sw", "sep", {"kind": "control"}), ("sep", "pr", {"kind": "optional"})]
    d = fig("Class T on all three: scope, two demodulators and a PID servo fit one image; more needs a separate "
            "image", "limited", b, lk, cols=4, rows=2, cell_w=1.5, gap_x=0.42)
    return d


def w22():
    b = [("adc", 0, 0, "ADC", [], "stock"),
         ("shell", 1, 0, "Open shell", ["ADC capture,", "PCIe, DAC"], "own"),
         ("slot", 2, 0, "User slot", ["own logic"], "own"),
         ("dma", 3, 0, "PCIe DMA", [], "port"),
         ("oos", 4, 0, "OOS", [], "soft"),
         ("pin", 1, 1, "Pin map", ["not public"], "problem")]
    lk = [("adc", "shell"), ("shell", "slot"), ("slot", "dma"), ("dma", "oos"),
          ("pin", "shell", {"sa": "t", "sb": "b", "kind": "control"})]
    return fig("Class T on all three: needs the pin map and an open shell around ADC, PCIe and DAC", "limited",
               b, lk, rows=2)


def w23():
    b = [("adc", 0, 0, "ADC", [], "stock"),
         ("dem", 1, 0, "Demodulator", ["or PID values"], "own"),
         ("thr", 2, 0, "Threshold logic", ["conditions", "combined"], "own"),
         ("aux", 3, 0, "AUX OUT", ["one bit, 3.3 V", "buffer"], "port"),
         ("ext", 4, 0, "External", ["logic input"], "signal")]
    lk = [("adc", "dem"), ("dem", "thr"), ("thr", "aux"), ("aux", "ext")]
    return fig("Class I on the DHO and DHO S, T on the MHO900: one bit on AUX OUT, an FPGA output", "good", b, lk)


def w24():
    b = [("ref", 0, 0, "10 MHz reference", [], "signal"),
         ("miss", 1, 0, "Reference input", ["none on any", "model"], "problem"),
         ("pll", 2, 0, "Sample-clock PLL", ["LMX2582 or", "LMK04821"], "stock"),
         ("adc", 3, 0, "ADC", [], "stock")]
    lk = [("ref", "miss"), ("miss", "pll", {"kind": "control"}), ("pll", "adc", {"kind": "control"})]
    return fig("Class B on all three: no reference input on any model", "bad", b, lk, cols=4, cell_w=1.5,
               gap_x=0.42)


def w25():
    b = [("src", 0, 0, "Current or", ["differential", "signal"], "signal"),
         ("tia", 1, 0, "External amplifier", ["transimpedance", "or differential"], "signal"),
         ("fe", 2, 0, "Front end", ["voltage input"], "stock"),
         ("adc", 3, 0, "ADC", [], "stock"),
         ("oos", 4, 0, "OOS", [], "soft"),
         ("miss", 1, 1, "Current input", ["none on the scope"], "problem"),
         ("pd", 2, 1, "Two channels", ["subtracted: limited", "by their matching"], "soft", {"colspan": 2})]
    lk = [("src", "tia"), ("tia", "fe"), ("fe", "adc"), ("adc", "oos")]
    return fig("Class B on all three: needs an external transimpedance or differential amplifier", "bad", b, lk,
               rows=2)


def w26():
    b = [("pat", 0, 0, "Pattern logic", ["own image"], "own"),
         ("aux", 1, 0, "AUX OUT", ["one bit only"], "port"),
         ("ext", 2, 0, "External logic", [], "signal"),
         ("miss", 1, 1, "Parallel outputs", ["none"], "problem"),
         ("la", 2, 1, "Logic-analyser port", ["input only"], "problem")]
    lk = [("pat", "aux"), ("aux", "ext"), ("pat", "miss", {"sa": "b", "sb": "l", "kind": "optional"})]
    return fig("Class B on all three: one bit only, on AUX OUT; the logic-analyser port is input-only", "bad", b,
               lk, cols=3, rows=2, cell_w=2.0, gap_x=0.6)


def w27():
    b = [("rk", 0, 0, "RK3399", ["data in RAM"], "soft", {"rowspan": 3}),
         ("eth", 1, 0, "100 Mbit Ethernet", ["11.7 MB/s"], "port"),
         ("usb", 1, 1, "USB 2.0", ["14.4 MB/s measured"], "port"),
         ("gbe", 1, 2, "10–100 GbE port", ["none"], "problem"),
         ("pc", 2, 0, "Computer", [], "host", {"rowspan": 3})]
    lk = []
    d = fig("Class B on all three: 100 Mbit Ethernet and USB 2.0 only", "bad", b, lk, cols=3, rows=3, cell_w=2.0,
            gap_x=0.6, cell_h=0.5, gap_y=0.25, legend_rows=2)
    for k, kind in (("eth", "data"), ("usb", "data"), ("gbe", "optional")):
        d.link("rk", k, fa=fy(d, "rk", k), kind=kind)
        d.link(k, "pc", fb=fy(d, "pc", k), kind=kind)
    legend_cols(d, 3)
    return d


def s5_12_a():
    b = [("reg", 0, 0, "OOS", ["register 0x1430", "selects the source"], "soft"),
         ("mux", 1, 0, "Stock selector", ["trigger out, flag,", "low or pass/fail"], "stock"),
         ("pin", 2, 0, "FPGA output", ["one pin"], "stock"),
         ("buf", 3, 0, "3.3 V buffer", [], "stock"),
         ("aux", 4, 0, "AUX OUT", ["at least 2.5 V", "open circuit"], "port"),
         ("own", 1, 1, "Own image", ["any logic signal,", "e.g. a gate or flag"], "own")]
    lk = [("reg", "mux", CTL), ("mux", "pin"), ("pin", "buf"), ("buf", "aux"),
          ("own", "pin", {"sa": "r", "sb": "b", "kind": "optional"})]
    return fig("Possible: an own image can put any one-bit logic signal on AUX OUT; its edge speed is not measured",
               "good", b, lk, rows=2)


def s5_12_b():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.7, gap_x=0.26, gap_y=0.3, top_extra=0.28, bottom_extra=0.28,
                legend_rows=3,
                verdict="Blocked on one DHO S: the two loops need two outputs, so two DHO S units or one MHO900",
                verdict_kind="limited")
    d.block("comb", 0, 0, "Frequency comb", ["two actuators"], role="signal", rowspan=2)
    d.block("ceo", 1, 0, r"$f_\mathrm{CEO}$ beat", [], role="signal")
    d.block("rep", 1, 1, r"$f_\mathrm{rep}$ signal", [], role="signal")
    d.block("adc", 2, 0, "Two inputs", ["ADC"], role="stock", rowspan=2)
    d.block("l1", 3, 0, "Loop 1", ["demodulator, PID"], role="own")
    d.block("l2", 3, 1, "Loop 2", ["demodulator, PID"], role="own")
    d.block("o1", 4, 0, "AFG OUT", ["the one output"], role="port")
    d.block("o2", 4, 1, "Second output", ["missing on a", "DHO S"], role="problem")
    d.link("comb", "ceo", fa=fy(d, "comb", "ceo"))
    d.link("comb", "rep", fa=fy(d, "comb", "rep"))
    d.link("ceo", "adc", fb=fy(d, "adc", "ceo"))
    d.link("rep", "adc", fb=fy(d, "adc", "rep"))
    d.link("adc", "l1", fa=fy(d, "adc", "l1"))
    d.link("adc", "l2", fa=fy(d, "adc", "l2"))
    d.link("l1", "o1")
    d.link("l2", "o2")
    o1, o2, comb = d.blocks["o1"], d.blocks["o2"], d.blocks["comb"]
    yt, yb = o1.y + o1.h + 0.16, o2.y - 0.16
    d.link("o1", "comb", sa="t", sb="t", kind="feedback",
           via=[(o1.x + o1.w / 2, yt), (comb.x + comb.w / 2, yt)])
    d.link("o2", "comb", sa="b", sb="b", kind="feedback",
           via=[(o2.x + o2.w / 2, yb), (comb.x + comb.w / 2, yb)])
    return d


# ---------------------------------------------------------------------------------------------------------------
# Section 5.13: noise or distortion
# ---------------------------------------------------------------------------------------------------------------

def s5_13_a():
    b = [("gen", 0, 0, "Built-in generator", ["1.6 Vpp sine"], "signal"),
         ("fe", 1, 0, "CH1 front end", ["0.25, 0.5, 1 V/div:", "−2.7, −8.7 and", "−14.7 dBFS"], "stock"),
         ("adc", 2, 0, "ADC", ["1.25 GSa/s,", "cores matched"], "stock"),
         ("bud", 3, 0, "OOS error budget", ["levels in dBc"], "soft"),
         ("conv", 4, 0, "Referred to", ["full scale:", r"$L_\mathrm{FS} = L_\mathrm{c} + S$"], "host"),
         ("noi", 2, 1, "Noise", ["same dBFS on every", "range, −48.7 to", "−53.6 dBFS: the", "scope's own"],
          "stock"),
         ("har", 3, 1, "Harmonics", ["same dBc on every", "range, −47 to", "−58 dBc: they", "follow the signal"],
          "signal")]
    lk = [("gen", "fe"), ("fe", "adc"), ("adc", "bud"), ("bud", "conv"),
          ("conv", "har", {"sa": "b", "sb": "r"}),
          ("conv", "noi", {"sa": "b", "sb": "t", "fa": 0.3})]
    return fig("Existing: the noise is the scope's own; the harmonics follow the signal, so only a filtered "
               "source can settle them", "good", b, lk, rows=2, cell_h=0.85)


# ---------------------------------------------------------------------------------------------------------------
# Section 6: what the forum says
# ---------------------------------------------------------------------------------------------------------------

def s6_1_a():
    b = [("adc", 0, 0, "ADC", ["eight cores,", "1.25 GSa/s"], "stock"),
         ("pk", 1, 0, "Peak detect", [r"min and max over", r"$2N$ samples across", "all eight cores"], "stock"),
         ("ddr", 2, 0, "DDR3", ["record"], "memory"),
         ("rd", 3, 0, "PCIe read", [], "port"),
         ("oos", 4, 0, "OOS display", [], "soft")]
    lk = [("adc", "pk"), ("pk", "ddr"), ("ddr", "rd"), ("rd", "oos")]
    return fig(r"Existing: min and max over $2N$ samples across all eight cores, by fumingcaps's analysis", "good",
               b, lk)


def s6_1_b():
    b = [("adc", 0, 0, "ADC", ["1.25 GSa/s"], "stock"),
         ("avg", 1, 0, "Averaging unit", ["stock gateware"], "stock"),
         ("ddr", 2, 0, "DDR3", ["read-modify-write,", "not yet verified"], "memory"),
         ("rd", 3, 0, "PCIe read", [], "port"),
         ("oos", 4, 0, "OOS display", ["averaged record"], "soft")]
    lk = [("adc", "avg"), ("avg", "ddr", {"both": True}), ("ddr", "rd"), ("rd", "oos")]
    return fig("Existing: appears to be a read-modify-write in DDR3, which fumingcaps says is not yet verified",
               "open", b, lk)


def s6_1_d():
    b = [("adc", 0, 0, "ADC", ["28 lanes"], "stock"),
         ("fab", 1, 0, "Open Zynq design", ["replaces the whole", "stock image"], "own"),
         ("pcie", 2, 0, "PCIe", ["OOS's register and", "DMA interface"], "port"),
         ("oos", 3, 0, "OOS", ["unchanged"], "soft"),
         ("full", 0, 1, "Stock image", ["nearly full"], "problem"),
         ("a9", 1, 1, "Two Cortex-A9", ["today only the SPI", "boot monitor"], "own"),
         ("ddr", 2, 1, "Two empty DDR3", ["footprints, possibly"], "memory")]
    lk = [("adc", "fab"), ("fab", "pcie", {"both": True}), ("pcie", "oos", {"both": True}),
          ("a9", "fab", {"sa": "t", "sb": "b", "fa": 0.4, "fb": 0.4, "both": True})]
    d = fig("Untested: a long-term plan, parked on 23 November; its author calls it a large project",
            "open", b, lk, cols=4, rows=2, cell_w=1.5, gap_x=0.42, legend_rows=3)
    ddr, fab = d.blocks["ddr"], d.blocks["fab"]
    yg = fab.y - 0.19
    d.link("ddr", "fab", sa="t", sb="b", fb=0.85, kind="optional",
           via=[(ddr.x + ddr.w / 2, yg), (fab.x + 0.85 * fab.w, yg)])
    legend_cols(d, 3)
    return d


def s6_1_e():
    b = [("oos", 0, 0, "OOS 0.1.15", ["segments above", "256 MiB"], "soft"),
         ("mi", 1, 0, "Stock memory", ["interface: 22 pins,", "14 row bits"], "stock"),
         ("lo", 2, 0, "Lower 256 MiB", ["the only half", "it addresses"], "memory"),
         ("test", 0, 1, "Test on a DHO804", ["79 of 80 segments at 1 M points, 5 of 5",
                                             "at 10 M, 3 of 3 at 25 M; none of 7140",
                                             "unrelated pairs"], "soft", {"colspan": 2}),
         ("up", 2, 1, "Upper 256 MiB", ["reads back the", "segment 256 MiB", "below: a mirror"], "problem")]
    lk = [("oos", "mi"), ("mi", "lo"), ("up", "lo", {"sa": "t", "sb": "b", "kind": "control", "label": "mirror"}),
          ("test", "up", {"kind": "control"})]
    return fig("Rejected: the upper half mirrors the lower; the stock image addresses 256 MiB of the 512 MiB chip",
               "bad", b, lk, cols=3, rows=2, cell_w=2.0, gap_x=0.6, cell_h=0.8)


def s6_1_g():
    b = [("rec", 0, 0, "Stock record", ["in DDR3"], "stock", {"rowspan": 3}),
         ("oos", 1, 0, "OOS", ["reads over PCIe"], "soft", {"rowspan": 3}),
         ("live", 2, 0, "Live display", ["min/max pairs", "above 1 Mpts"], "soft"),
         ("raw", 2, 1, "Screen window raw", ["about once a second,", "for mean and RMS;", "costs about 5 %", "of the records"], "soft"),
         ("scpi", 2, 2, "SCPI raw read", [":WAV:MODE RAW,", "paging added", "by W4R"], "soft"),
         ("eth", 3, 2, "100 Mbit Ethernet", ["SSH 11.7 MB/s;", "SCPI rate not", "reported"], "port"),
         ("pc", 4, 2, "Computer", [], "host")]
    lk = [("rec", "oos"), ("scpi", "eth"), ("eth", "pc")]
    d = fig("Existing: raw records over SCPI with paging; no SCPI rate is reported, 11.7 MB/s over SSH", "limited",
            b, lk, rows=3, cell_h=0.8, gap_y=0.3)
    for k in ("live", "raw", "scpi"):
        d.link("oos", k, fa=fy(d, "oos", k))
    return d


def s6_2_a():
    b = [("qspi", 0, 0, "QSPI flash", ["0x000000 per unit,", "0x400000 BOOT.bin,", "0x800000 self-test"], "memory"),
         ("fsbl", 1, 0, "FSBL", ["Xilinx, release", "2020.2"], "stock"),
         ("pcap", 2, 0, "PCAP", ["configuration", "port"], "stock"),
         ("fab", 3, 0, "Fabric", ["SPU_H12S1.bit"], "stock"),
         ("rk", 0, 1, "RK3399", ["over SPI:", "PROG and BOOT"], "soft"),
         ("mon", 1, 1, "Boot monitor", ["update.elf in", "on-chip memory"], "stock")]
    lk = [("qspi", "fsbl"), ("fsbl", "pcap"), ("pcap", "fab"),
          ("fsbl", "mon", {"sa": "b", "sb": "t", "fa": 0.3, "fb": 0.3, "label": "starts"}),
          ("mon", "fsbl", {"sa": "t", "sb": "b", "fa": 0.7, "fb": 0.7, "kind": "control", "label": "reset"}),
          ("rk", "mon", {"kind": "control"})]
    return fig("Existing: a plain Xilinx FSBL boot; the log shows no encryption or authentication lines", "good",
               b, lk, cols=4, rows=2, cell_w=1.5, gap_x=0.42, gap_y=0.45)


def s6_2_d():
    b = [("img", 0, 0, "DHO1000/4000", ["image, built for", "an Artix-7"], "memory"),
         ("slot", 1, 0, "Zynq boot slot", ["written"], "memory"),
         ("rom", 2, 0, "Zynq boot", ["no Zynq boot header;", "IDCODE refused"], "problem"),
         ("fb", 3, 0, "Fallback", ["most likely another", "slot booted"], "stock"),
         ("sc", 4, 0, "Scope", ["\"works the same\",", "with spikes"], "stock")]
    lk = [("img", "slot"), ("slot", "rom"), ("rom", "fb"), ("fb", "sc")]
    return fig("Rejected: an Artix bitstream lacks the Zynq boot header, and its IDCODE would be refused", "bad",
               b, lk)


def s6_2_e():
    b = [("pll", 0, 0, "LMX2582 PLL", ["locks up to 2 GHz", "under OOS"], "stock"),
         ("adc", 1, 0, "ADC", ["above 1.25 GSa/s"], "stock"),
         ("cap", 2, 0, "Stock capture", [], "stock"),
         ("rec", 3, 0, "Full-rate records", ["lose about 5 %", "of their samples"], "problem")]
    lk = [("pll", "adc", {"kind": "control"}), ("adc", "cap"), ("cap", "rec")]
    return fig("Blocked: the PLL locks up to 2 GHz under OOS, but full-rate records lose about 5 % of their samples",
               "bad", b, lk, cols=4, cell_w=1.5, gap_x=0.42)


def s6_3_c():
    b = [("src", 0, 0, "Documented", ["behaviour, never the", "vendor's bitstream"], "stock"),
         ("im", 1, 0, "Interface model", [], "own"),
         ("mt", 2, 0, "Memory timing", ["and bandwidth", "budget"], "own"),
         ("sim", 3, 0, "Capture-path", ["simulation harness"], "own"),
         ("tc", 3, 1, "Toolchain choice", ["vendor free edition", "or open toolchain"], "host"),
         ("ci", 2, 1, "Bitstream build", ["reproducible, in CI"], "host"),
         ("ld", 1, 1, "Safe test loading", ["with a documented", "way back"], "soft"),
         ("goal", 0, 1, "Four features", ["persistence histogram,", "min/max decimation,", "per-sample triggers,",
                                  "averaging, high res"], "own")]
    lk = [("src", "im"), ("im", "mt"), ("mt", "sim"), ("sim", "tc", DOWN), ("tc", "ci", LEFT), ("ci", "ld", LEFT),
          ("ld", "goal", LEFT)]
    return fig("Untested: ten items on the project board, all Todo; no HDL is public", "open", b, lk, cols=4, rows=2,
               cell_w=1.5, gap_x=0.42, cell_h=0.86)


def s6_3_d():
    b = [("lib", 0, 0, "Stock library", ["of the DHO1000"], "stock"),
         ("rec", 1, 0, "Reconstructed", ["trigger engine,", "averaging, serial", "receivers"], "soft"),
         ("port", 2, 0, "DHO1000 port", ["not yet run as", "OOS code"], "soft"),
         ("acq", 3, 0, "Acquisition", ["from scratch: 1 M", "samples at 10 MSa/s,", "no gaps"], "soft"),
         ("exp", 4, 0, "Record export", ["12–20 MB/s"], "port"),
         ("ld", 2, 1, "FPGA load", ["K7 GPIO handshake", "plus 49 MHz SPI"], "soft"),
         ("fp", 3, 1, "Which FPGA", ["Zynq or Artix-7:", "not settled"], "problem"),
         ("op", 4, 1, "Still open", ["FPGA start, front", "panel, calibration"], "problem")]
    lk = [("lib", "rec"), ("rec", "port"), ("port", "acq"), ("acq", "exp"), ("port", "ld", DOWN),
          ("ld", "fp", {"kind": "control"})]
    return fig("Existing: measurements on a DHO1204, but nothing has run as OOS code yet", "open", b, lk, rows=2)


def s6_3_e():
    b = [("st", 0, 0, "Stock system", ["cold start of the", "acquisition board"], "stock"),
         ("chk", 1, 0, "mho-check.py", ["--capture-all,", "--snapshot"], "soft"),
         ("rec", 2, 0, "Recording", ["of each owner's", "unit"], "memory"),
         ("rep", 3, 0, "OOS replay", ["writes the same", "registers"], "soft"),
         ("acq", 4, 0, "Acquisition", ["board"], "stock"),
         ("nu", 3, 1, "Not understood", ["JESD204 and ADC", "set-up: copied"], "problem"),
         ("me", 4, 1, "Measurement", ["one channel, every", "recorded scale and", "time base"], "soft")]
    lk = [("st", "chk"), ("chk", "rec"), ("rec", "rep"), ("rep", "acq"), ("acq", "me", DOWN),
          ("nu", "rep", {"sa": "t", "sb": "b", "kind": "control"})]
    return fig("Works: the first measurement under OOS came from it; the JESD204 and ADC set-up are copied, not "
               "understood", "good", b, lk, rows=2)


# ---------------------------------------------------------------------------------------------------------------
# Section 7: the MHO900
# ---------------------------------------------------------------------------------------------------------------

def s7_1_a():
    b = [("fe", 0, 0, "Front end", ["RT1642IQ per", "channel, 50 Ω path"], "stock"),
         ("adc", 1, 0, "Two RT8847IQ", ["interleaved to", "4 GSa/s"], "stock"),
         ("fpga", 2, 0, "Acquisition FPGA", ["XC7K160T or", "FMK230T"], "stock"),
         ("pcie", 3, 0, "PCIe Gen2 ×4", ["XDMA 10ee:7024"], "port"),
         ("rk", 4, 0, "RK3399", ["the DHO's main", "board"], "stock"),
         ("clk", 1, 1, "LMK04821", ["sample clock"], "stock"),
         ("ddr", 2, 1, "Four DDR3L", ["about 2 GiB"], "memory"),
         ("gen", 3, 1, "Generator", ["DDS in the FPGA,", "DAC38J82 board"], "stock"),
         ("file", 4, 1, "Image file", ["/rigol/FPGA, by", "hardware code"], "memory")]
    lk = [("fe", "adc"), ("adc", "fpga"), ("fpga", "pcie"), ("pcie", "rk"), ("clk", "adc", UP | CTL),
          ("fpga", "ddr", {"sa": "b", "sb": "t", "fa": 0.4, "fb": 0.4, "both": True}),
          ("fpga", "gen", {"sa": "b", "sb": "t", "fa": 0.85, "fb": 0.3}), ("file", "rk", UP)]
    d = fig("Existing: two ADCs interleaved to 4 GSa/s, an FPGA loaded by the RK3399 at every start, PCIe Gen2 ×4",
            "good", b, lk, rows=2, top_extra=0.3)
    rk, fpga = d.blocks["rk"], d.blocks["fpga"]
    yt = rk.y + rk.h + 0.13
    d.link("rk", "fpga", sa="t", sb="t", kind="control", label="slave serial, 25 MHz, about 3 s",
           via=[(rk.x + rk.w / 2, yt), (fpga.x + fpga.w / 2, yt)])
    return d


def s7_1_c():
    b = [("adc", 0, 0, "Two ADCs", ["4 GSa/s"], "stock"),
         ("fir", 1, 0, "FIR block", ["sets the model", "bandwidth; a 1.6 GHz", "set is present"], "stock"),
         ("aa", 2, 0, "Anti-alias", ["setting 0x10dc"], "stock"),
         ("div", 3, 0, "Divider", ["lower sample", "rates"], "stock"),
         ("rec", 4, 0, "Record", ["DDR3L"], "memory"),
         ("sys", 1, 1, "Stock system", ["loads the", "coefficients"], "stock"),
         ("q", 3, 1, "Order unknown", ["whether it filters", "before decimating"], "problem")]
    lk = [("adc", "fir"), ("fir", "aa"), ("aa", "div"), ("div", "rec"), ("sys", "fir", UP | CTL),
          ("sys", "aa", {"sa": "r", "sb": "b", "kind": "control"})]
    return fig("Existing: the stock FIR sets the model bandwidth; whether it acts before the decimation is not "
               "known", "open", b, lk, rows=2)


def s7_1_d():
    b = [("oos", 0, 0, "OOS", ["writes tables and", "phase steps"], "soft"),
         ("win", 1, 0, "Register window", ["16384 × 16 bit", "per generator"], "memory"),
         ("dds", 2, 0, "Two DDS", ["in the FPGA; steps", "referenced to", "250 MHz; AM, FM, PM"], "stock"),
         ("dac", 3, 0, "DAC38J82", ["dual 16 bit, and", "a THS3491"], "stock"),
         ("out", 4, 0, "Two outputs", ["AFG50 or AFG100"], "port"),
         ("mcu", 3, 1, "Microcontroller", ["on ttyS4: relays", "and DAC set-up"], "stock")]
    lk = [("oos", "win"), ("win", "dds"), ("dds", "dac", {"label": None}), ("dac", "out"),
          ("oos", "mcu", {"sa": "b", "sb": "l", "kind": "control"}), ("mcu", "dac", UP | CTL)]
    return fig("Existing: two DDS in the FPGA, verified under OOS on an MHO98; the option board carries the DAC",
               "good", b, lk, rows=2)


def s7_1_e():
    b = [("s1", 0, 0, "Clock chip", ["TI vendor ID read"], "soft"),
         ("s2", 1, 0, "FPGA image", ["loaded over SPI,", "DONE high"], "soft"),
         ("s3", 2, 0, "PCIe ×4", ["trained"], "soft"),
         ("s4", 3, 0, "FPGA version", ["0x20260110"], "soft"),
         ("s5", 4, 0, "ADC registers", ["all 32 of both", "ADCs read"], "soft"),
         ("s6", 4, 1, "Replay", ["the unit's own", "recording"], "soft"),
         ("s7", 3, 1, "Acquisition", ["board measures"], "stock"),
         ("nu", 0, 1, "Not understood", ["JESD204 link and ADC set-up: the", "stock XOR mask is unknown"],
          "problem", {"colspan": 2})]
    lk = [("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s4", "s5"), ("s5", "s6", DOWN), ("s6", "s7", LEFT)]
    return fig("Works: verified on an MHO98; the JESD204 link and the ADC set-up are replayed, not understood",
               "good", b, lk, rows=2)


def s7_1_f():
    b = [("oos", 0, 0, "OOS replay", ["after every", "setting"], "soft", {"rowspan": 2}),
         ("sel", 1, 0, "ADC select", ["bits 19:12", "of 0x1014"], "stock", {"rowspan": 2}),
         ("word", 2, 0, "Alignment word", ["0x1020, written", "to both ADCs"], "stock", {"rowspan": 2}),
         ("a0", 3, 0, "ADC 0", [], "stock"),
         ("a1", 3, 1, "ADC 1", [], "stock"),
         ("fr", 4, 0, "Frames", ["no wrong-slope", "frames: 50 of 50", "right at 100 Hz", "and 1 kHz"], "stock",
          {"rowspan": 2}),
         ("todo", 1, 2, "Still open", ["at 4 GSa/s the ADCs sit 12–14 ns apart: fast edges not right;",
                                       "the best value differs per start; measure it at each start"],
          "problem", {"colspan": 3})]
    lk = [("oos", "sel", CTL), ("sel", "word", CTL)]
    d = fig("In part: since mho-dev-51 no frames on the wrong slope; the ADCs are still 12–14 ns apart at 4 GSa/s",
            "limited", b, lk, rows=3, cell_h=0.55, gap_y=0.3, legend_rows=2)
    for k in ("a0", "a1"):
        d.link("word", k, fa=fy(d, "word", k), kind="control")
        d.link(k, "fr", fb=fy(d, "fr", k))
    legend_cols(d, 3)
    return d


def s7_2_a():
    b = [("adc", 0, 0, "Two ADCs", ["4 GSa/s"], "stock"),
         ("mix", 1, 0, "Polyphase DDC", ["16 samples per", "4 ns clock,", "32 DSP per mixer"], "own"),
         ("dec", 2, 0, "Decimation", ["8 GB/s of samples", "against 2 GB/s", "of raw link"], "own"),
         ("pcie", 3, 0, "PCIe Gen2 ×4", ["2000 MB/s raw,", "about 1.6 GB/s"], "port"),
         ("rk", 4, 0, "RK3399", ["OOS"], "soft"),
         ("file", 0, 1, "Own image file", ["no flash write, about 3 s;", "a power cycle restores stock"],
          "memory", {"colspan": 2}),
         ("fmk", 2, 1, "FMK230T boards", ["codes 2–7, every unit so far:", "Fudan's tools"], "problem",
          {"colspan": 2})]
    lk = [("adc", "mix"), ("mix", "dec"), ("dec", "pcie"), ("pcie", "rk"),
          ("file", "mix", {"sa": "t", "sb": "b", "fa": 0.775, "kind": "control"})]
    return fig("Fits: a mixer takes 32 of 600 DSP slices on the XC7K160T boards, hardware codes 1 and 8–11", "good",
               b, lk, rows=2)


def s7_2_b():
    b = [("rf", 0, 0, "RF signal", ["up to hundreds", "of MHz"], "signal"),
         ("in", 1, 0, "50 Ω input", ["about 1 GHz on", "one channel"], "stock"),
         ("adc", 2, 0, "Two ADCs", ["4 GSa/s on", "one channel"], "stock"),
         ("ddc", 3, 0, "DDC", ["lock-in, own", "image"], "own"),
         ("oos", 4, 0, "OOS", [r"$X$ and $Y$"], "soft"),
         ("ref", 2, 1, "Reference", ["on a second channel:", "2 GSa/s each"], "signal"),
         ("gen", 3, 1, "Own generator", ["as the reference"], "own")]
    lk = [("rf", "in"), ("in", "adc"), ("adc", "ddc"), ("ddc", "oos"),
          ("ref", "adc", {"sa": "t", "sb": "b", "kind": "optional"}),
          ("gen", "ddc", {"sa": "t", "sb": "b", "kind": "optional"})]
    return fig("Possible: with a DDC, an RF lock-in up to hundreds of MHz; the reference takes a channel or the "
               "generator", "good", b, lk, rows=2)


def s7_2_c():
    b = [("plant", 0, 0, "Plant", [], "signal"),
         ("adc", 1, 0, "Front end, ADCs", [], "stock"),
         ("pid", 2, 0, "DDC and PID", ["own image"], "own"),
         ("jesd", 3, 0, "JESD204B", ["transmitter, needed"], "problem"),
         ("dac", 4, 0, "DAC38J82", ["two 16-bit", "channels"], "stock"),
         ("opt", 4, 1, "Generator option", ["standard on", "the MHO98"], "stock")]
    lk = [("plant", "adc"), ("adc", "pid"), ("pid", "jesd"), ("jesd", "dac")]
    d = fig("Possible: two 16-bit outputs with sub-microsecond latency; needs the option and a JESD204B "
            "transmitter", "good", b, lk, rows=2, gap_y=0.5, legend_rows=2)
    dac, plant = d.blocks["dac"], d.blocks["plant"]
    yb = dac.y - 0.2
    d.link("dac", "plant", sa="b", sb="b", fa=0.3, kind="feedback",
           via=[(dac.x + 0.3 * dac.w, yb), (plant.x + plant.w / 2, yb)])
    legend_cols(d, 3)
    return d


def s7_2_d():
    b = [("lmk", 0, 0, "LMK04821", ["SYSREF serves", "either case"], "stock", {"rowspan": 2}),
         ("a0", 1, 0, "Two RT8847IQ", [], "stock"),
         ("a1", 1, 1, "Two RT8847IQ", [], "stock"),
         ("l0", 2, 0, "Hypothesis A", ["JESD204 lanes, as", "OOS's notes assume"], "port"),
         ("l1", 2, 1, "Hypothesis B", ["LVDS lanes with", "an eye scan, as", "on the DHO"], "port"),
         ("r0", 3, 0, "JESD204 receiver", ["LiteJESD204B or", "a paid Xilinx core"], "own"),
         ("r1", 3, 1, "Lane receivers", ["bit-slip words", "0x101c, 0x102c"], "own"),
         ("f0", 4, 0, "FPGA fabric", [], "own"),
         ("f1", 4, 1, "FPGA fabric", [], "own")]
    lk = [("a0", "l0"), ("l0", "r0"), ("r0", "f0"), ("a1", "l1"), ("l1", "r1"), ("r1", "f1")]
    d = fig("Untested: OOS assumes JESD204; the teardown and the bit-slip words point to LVDS lanes", "open", b, lk,
            rows=2, legend_rows=2)
    for k in ("a0", "a1"):
        d.link("lmk", k, fa=fy(d, "lmk", k), kind="control")
    legend_cols(d, 3)
    return d


def s7_2_e():
    b = [("unit", 0, 0, "MHO900 unit", [], "stock", {"rowspan": 2}),
         ("chk", 1, 0, "mho-check.py", ["reports the", "hardware code"], "soft", {"rowspan": 2}),
         ("k", 2, 0, "XC7K160T", ["codes 1 and 8–11"], "stock"),
         ("f", 2, 1, "FMK230T", ["codes 2–7, every", "unit so far"], "problem"),
         ("viv", 3, 0, "Vivado or openXC7", ["openXC7 can also", "decode the image"], "host"),
         ("fud", 3, 1, "Fudan's Procise", ["availability", "unknown"], "problem"),
         ("own", 4, 0, "Own image", [], "own", {"rowspan": 2})]
    lk = [("unit", "chk"), ("k", "viv"), ("f", "fud")]
    d = fig("Conditional: codes 1 and 8–11 build with Vivado or openXC7; codes 2–7, every unit so far, need Fudan's "
            "tools", "limited", b, lk, rows=2)
    for k in ("k", "f"):
        d.link("chk", k, fa=fy(d, "chk", k))
    for k in ("viv", "fud"):
        d.link(k, "own", fb=fy(d, "own", k))
    return d


def s7_2_f():
    b = [("adc", 0, 0, "Two ADCs", ["4 GSa/s"], "stock"),
         ("fpga", 1, 0, "Stock FPGA", ["record, stop,", "then read"], "stock"),
         ("ddr", 2, 0, "DDR3L", ["records"], "memory"),
         ("pcie", 3, 0, "PCIe Gen2 ×4", ["2000 MB/s raw"], "port"),
         ("drv", 4, 0, "XDMA driver", ["rate not measured;", "on the DHO it limits", "to 280–340 MB/s"],
          "problem"),
         ("sw", 4, 1, "Software lock-in", ["on the RK3399"], "soft")]
    lk = [("adc", "fpga"), ("fpga", "ddr"), ("ddr", "pcie"), ("pcie", "drv"), ("drv", "sw", DOWN)]
    return fig("Untested: the ×4 read rate under OOS is not measured; if the driver limits it as on the DHO, little "
               "is gained", "open", b, lk, rows=2)


def s7_3_a():
    b = [("rec", 0, 0, "Stock records", [], "stock"),
         ("scpi", 1, 0, "Stock SCPI read", ["built its reply", "byte by byte"], "stock"),
         ("lan", 2, 0, "100 Mbit LAN", ["about 10.8 MB/s"], "port"),
         ("pc", 3, 0, "Computer", [], "host"),
         ("hook", 1, 1, "Frida hooks", ["in RAM: memcpy"], "soft"),
         ("usb", 2, 1, "USB 2 gigabit", ["adapter: 28.5 MB/s"], "port")]
    lk = [("rec", "scpi"), ("scpi", "lan", {"fa": 0.65, "fb": 0.65}), ("lan", "pc", {"fa": 0.65, "fb": 0.65}),
          ("hook", "scpi", UP | CTL), ("scpi", "usb", {"sa": "r", "sb": "l", "fa": 0.3}),
          ("usb", "pc", {"sa": "r", "sb": "b"})]
    return fig("Works: 10.8 MB/s on the built-in LAN, 28.5 MB/s through a USB 2 gigabit adapter, stock firmware "
               "hooked", "good", b, lk, cols=4, rows=2, cell_w=1.5, gap_x=0.42)


def s7_3_b():
    b = [("acq", 0, 0, "Stock acquisition", ["records of at", "most 1 Mpts"], "stock"),
         ("fn", 1, 0, "Stock functions", ["arm and", "capture-done"], "stock"),
         ("tap", 2, 0, "Tap", ["hooks them and", "copies records"], "soft"),
         ("usb", 3, 0, "USB 2 gigabit", ["adapter:", "35.2 MB/s"], "port"),
         ("pc", 4, 0, "Computer", ["FFT viewer"], "host"),
         ("gap", 0, 1, "Gaps", ["20 ms every 62 ms:", "about a third of", "the time observed"], "problem")]
    lk = [("acq", "fn"), ("fn", "tap"), ("tap", "usb"), ("usb", "pc"), ("acq", "gap", {"sa": "b", "sb": "t",
                                                                                      "kind": "optional"})]
    return fig("Works: 35.2 MB/s, 17.5 records per second at 1 Mpts on one channel; about a third of the time is "
               "observed", "limited", b, lk, rows=2)


def s7_3_c():
    b = [("sig", 0, 0, "Signal", ["on CH1"], "signal"),
         ("ref", 0, 1, "Reference", ["on CH2"], "signal"),
         ("adc", 1, 0, "Two channels", ["2 GSa/s each"], "stock", {"rowspan": 2}),
         ("rec", 2, 0, "Stock records", ["at most 1 Mpts;", "about a third of", "the time observed"], "problem",
          {"rowspan": 2}),
         ("tap", 3, 0, "Tap", ["copies the records", "out, no OOS"], "soft", {"rowspan": 2}),
         ("pc", 4, 0, "Computer", ["software lock-in"], "host", {"rowspan": 2})]
    lk = [("rec", "tap"), ("tap", "pc")]
    d = fig("Possible today, without OOS: records of at most 1 Mpts, about a third of the time observed", "limited",
            b, lk, rows=2, cell_h=0.6, gap_y=0.3)
    for k in ("sig", "ref"):
        d.link(k, "adc", fb=fy(d, "adc", k))
    d.link("adc", "rec")
    return d


DIAGRAMS = {
    "mn_5_8_a": s5_8_a,
    "mn_5_8_b": s5_8_b,
    "mn_5_8_c1": s5_8_c1,
    "mn_5_8_c2": s5_8_c2,
    "mn_5_8_c3": s5_8_c3,
    "mn_5_8_d": s5_8_d,
    "mn_5_8_e": s5_8_e,
    "mn_5_8_f": s5_8_f,
    "mn_5_8_g": s5_8_g,
    "mn_5_8_h": s5_8_h,
    "mn_5_8_i": s5_8_i,
    "mn_5_8_l": s5_8_l,
    "mn_5_8_m": s5_8_m,
    "mn_5_9_a": s5_9_a,
    "mn_5_9_b": s5_9_b,
    "mn_5_9_c": s5_9_c,
    "mn_5_9_d": s5_9_d,
    "mn_5_9_e": s5_9_e,
    "mn_5_9_f": s5_9_f,
    "mn_5_10_a": s5_10_a,
    "mn_5_10_b": s5_10_b,
    "mn_5_10_c": s5_10_c,
    "mn_5_11_a": s5_11_a,
    "mn_5_11_b": s5_11_b,
    "mn_5_11_c": s5_11_c,
    "mn_5_11_d": s5_11_d,
    "mn_5_11_e": s5_11_e,
    "mn_w01": w01,
    "mn_w02": w02,
    "mn_w03": w03,
    "mn_w04": w04,
    "mn_w05": w05,
    "mn_w06": w06,
    "mn_w07": w07,
    "mn_w08": w08,
    "mn_w09": w09,
    "mn_w10": w10,
    "mn_w11": w11,
    "mn_w12": w12,
    "mn_w13": w13,
    "mn_w14": w14,
    "mn_w15": w15,
    "mn_w16": w16,
    "mn_w17": w17,
    "mn_w18": w18,
    "mn_w19": w19,
    "mn_w20": w20,
    "mn_w21": w21,
    "mn_w22": w22,
    "mn_w23": w23,
    "mn_w24": w24,
    "mn_w25": w25,
    "mn_w26": w26,
    "mn_w27": w27,
    "mn_5_12_a": s5_12_a,
    "mn_5_12_b": s5_12_b,
    "mn_5_13_a": s5_13_a,
    "mn_6_1_a": s6_1_a,
    "mn_6_1_b": s6_1_b,
    "mn_6_1_d": s6_1_d,
    "mn_6_1_e": s6_1_e,
    "mn_6_1_g": s6_1_g,
    "mn_6_2_a": s6_2_a,
    "mn_6_2_d": s6_2_d,
    "mn_6_2_e": s6_2_e,
    "mn_6_3_c": s6_3_c,
    "mn_6_3_d": s6_3_d,
    "mn_6_3_e": s6_3_e,
    "mn_7_1_a": s7_1_a,
    "mn_7_1_c": s7_1_c,
    "mn_7_1_d": s7_1_d,
    "mn_7_1_e": s7_1_e,
    "mn_7_1_f": s7_1_f,
    "mn_7_2_a": s7_2_a,
    "mn_7_2_b": s7_2_b,
    "mn_7_2_c": s7_2_c,
    "mn_7_2_d": s7_2_d,
    "mn_7_2_e": s7_2_e,
    "mn_7_2_f": s7_2_f,
    "mn_7_3_a": s7_3_a,
    "mn_7_3_b": s7_3_b,
    "mn_7_3_c": s7_3_c,
}


def main(names=None, preview_dir=None):
    failed = []
    for name, fn in DIAGRAMS.items():
        if names and name not in names:
            continue
        print(name)
        d = fn()
        room = legend_room(d)
        if room:
            print("   PROBLEM:", room)
            failed.append(f"{name}: {room}")
            continue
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
