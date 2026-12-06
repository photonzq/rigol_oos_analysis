"""Flow diagrams of the designs in OOS_lockin_watch.md, Sections 2 to 5.7 (one figure per design).

Designs: the OOS platform and the stock signal chain; the stock data path (record, stop and read, the divider without
a filter, the software high resolution, the roll-mode stream, segmented memory with time stamps); the OOS and stock
Bode functions and a proper frequency-response analyser; the stock I/Q unit with the internal or an external
reference; the software lock-in on transferred records; own gateware and the ways to load it; the generator as an
output path and full-rate streaming to its DAC; toolchains; and the ports off the scope (Ethernet, Wi-Fi, USB, HDMI
with its capture options, the DHO1000's ports). Drawn with flow_style.py; every figure passes its layout check and is
at most 7.2 in wide before it is saved.

Usage: python flow_main_a.py [--preview=<folder>] [name ...]
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flow_interfaces as I  # noqa: E402
from flow_style import FONT_SIZE, LINES, PRESETS, ROLES, Diagram, preview  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"
MAX_WIDTH = 7.2


def legend_fit(d):
    """The legend of flow_style.Diagram.legend, with fewer columns when its row would leave the canvas (the shared
    helper puts up to four entries in one row)."""
    handles = []
    for r in d.used_roles:
        name, edge, fill, ls = ROLES[r]
        handles.append(Patch(facecolor=fill, edgecolor=edge, linestyle=ls, linewidth=1.0, label=name))
    for k in d.used_lines:
        name, color, ls = LINES[k]
        handles.append(Line2D([0], [0], color=color, linestyle=ls, linewidth=1.0, label=name))
    ncol = 3 if len(handles) > 4 else max(1, len(handles))
    while True:
        leg = d.ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(d.margin / d.width, 0.0), ncol=ncol,
                          frameon=False, fontsize=FONT_SIZE, handlelength=1.6, handleheight=0.8, columnspacing=1.2,
                          borderaxespad=0.15)
        d.fig.canvas.draw()
        bb = leg.get_window_extent(renderer=d.fig.canvas.get_renderer())
        x1 = d.ax.transData.inverted().transform((bb.x1, bb.y1))[0]
        if x1 <= d.width - 0.02 or ncol == 1:
            break
        leg.remove()
        ncol -= 1
    d.legend_artist = leg
    rows = math.ceil(len(handles) / ncol)
    if d.legend_h < 0.06 + 0.17 * rows - 1e-6:
        return f"legend needs {rows} rows; raise legend_rows"
    return None


def straight(d, a, b, kind="data", **kw):
    """Horizontal arrow from block a (right side) to block b (left side) at the centre height of the lower of the
    two blocks, so that an arrow into or out of a block spanning several rows stays straight."""
    A, B = d.blocks[a], d.blocks[b]
    if A.h <= B.h:
        y = A.y + A.h / 2
        return d.link(a, b, fb=(y - B.y) / B.h, kind=kind, **kw)
    y = B.y + B.h / 2
    return d.link(a, b, fa=(y - A.y) / A.h, kind=kind, **kw)


# -- Section 2: OOS and the hardware ---------------------------------------------------------------------------------

def oos_platform():
    d = Diagram(3, 2, cell_w=1.7, cell_h=0.72, gap_x=0.55, gap_y=0.5,
                verdict="Existing: verified on one DHO924S and one DHO804, with user reports for a DHO802",
                verdict_kind="good")
    d.block("sd", 0, 0, "SD card", ["OOS beside the", "stock system"], role="memory")
    d.block("oos", 1, 0, "OOS on the RK3399", ["Linux 6.12 kernel,", "scope application", "in Rust"], role="soft")
    d.block("fpga", 2, 0, "XC7Z015", ["stock FPGA image,", "unchanged"], role="stock")
    d.block("stock", 0, 1, "Stock system", ["Android-based;", "OOS can switch", "back to it"], role="stock")
    d.block("cal", 1, 1, "Factory files", ["calibration,", "read by OOS"], role="memory")
    d.block("flash", 2, 1, "Scope flash", ["stock FPGA image;", "OOS never", "writes it"], role="memory")
    d.link("sd", "oos", label="boots")
    d.link("oos", "fpga", kind="control", label="loads")
    d.link("sd", "stock", sa="b", sb="t", kind="optional", label="switch back")
    d.link("cal", "oos", sa="t", sb="b", label="read")
    d.link("flash", "fpga", sa="t", sb="b", label="image")
    return d


def stock_chain():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.82, gap_x=0.2, gap_y=0.45, legend_rows=3,
                verdict="Existing: identified from chip markings, the device tree, U-Boot output and the traced "
                        "generator board", verdict_kind="good")
    d.block("in", 0, 0, "Inputs", ["four analog", "channels"], role="signal")
    d.block("afe", 1, 0, "RT1642 ×4", ["coupling, gain,", "offset, filter;", "set by OOS"], role="stock")
    d.block("adc", 2, 0, "RT8847IQ", ["12-bit ADC,", "8 cores,", "1.25 GSa/s"], role="stock")
    d.block("fpga", 3, 0, "XC7Z015", ["ADC capture,", "trigger, sample", "memory, read", "path, DDS"],
            role="stock")
    d.block("pcie", 4, 0, "PCIe Gen2 ×2", ["Xilinx XDMA,", "the only data", "path"], role="port")
    d.block("rk", 5, 0, "RK3399", ["2 A72 and 4 A53", "cores, 4 GB;", "runs OOS"], role="soft")
    d.block("pll", 2, 1, "LMX2582", ["1.25 GHz clock;", "fabric and DDS", "at 156.25 MHz"], role="stock")
    d.block("mem", 3, 1, "Sample memory", ["per channel,", "by mode"], role="memory")
    d.block("dac", 4, 1, "AD9744", ["14-bit DAC,", "S models only"], role="stock")
    d.block("out", 5, 1, "Generator", ["output"], role="port")
    for a, b in (("in", "afe"), ("afe", "adc"), ("adc", "fpga"), ("fpga", "pcie"), ("pcie", "rk")):
        d.link(a, b)
    d.link("pll", "adc", sa="t", sb="b", kind="control")
    d.link("fpga", "mem", sa="b", sb="t", both=True)
    f, dac = d.blocks["fpga"], d.blocks["dac"]
    xg = f.x + f.w + d.gx / 2
    d.link("fpga", "dac", fa=0.2, via=[(xg, f.y + 0.2 * f.h), (xg, dac.y + dac.h / 2)], label="DDS", label_at=1)
    d.link("dac", "out")
    p = d.blocks["pll"]
    d.note(d.margin, p.y + p.h / 2, "Channel modes:\n1 channel: 1.25 GSa/s, 125 Mpts\n"
           "2: 625 MSa/s, 62.5 Mpts each\n3–4: 312.5 MSa/s, 31.25 Mpts each")
    return d


def record_stop_read():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.8, gap_x=0.2, gap_y=0.45, legend_rows=3,
                verdict="Existing: recording and reading never overlap; 280–340 MB/s, limited by the driver",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("rec", 1, 0, "Stock FPGA", ["records,", "then stops"], role="stock")
    d.block("mem", 2, 0, "Memory", ["one record", "at a time"], role="memory")
    d.block("play", 3, 0, "Read path", ["plays the", "record after", "the stop"], role="stock")
    d.block("pcie", 4, 0, "PCIe Gen2 ×2", ["same rate at", "2.5 and 5 GT/s"], role="port")
    d.block("drv", 5, 0, "XDMA driver", ["pins and maps", "the pages of", "every read"], role="problem")
    d.block("alt", 4, 1, "Persistent", ["DMA mapping,", "proposed: could", "raise the rate"], role="soft")
    d.block("ram", 5, 1, "RK3399 RAM", ["280–340 MB/s:", "80 MB in", "236–283 ms"], role="memory")
    for a, b in (("adc", "rec"), ("rec", "mem"), ("mem", "play"), ("play", "pcie"), ("pcie", "drv")):
        d.link(a, b)
    d.link("drv", "ram", sa="b", sb="t")
    d.link("pcie", "alt", sa="b", sb="t", kind="optional")
    d.link("alt", "ram", kind="optional")
    return d


def divider_no_filter():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.75, gap_x=0.25, gap_y=0.5,
                verdict="Measured: noise above half the reduced rate folds into the band", verdict_kind="limited")
    d.block("sig", 0, 0, "Test sine", ["20.3 MHz"], role="signal")
    d.block("adc", 1, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("div", 2, 0, "Stock divider", ["keeps one sample", r"in $N$, filters", "nothing"], role="problem")
    d.block("rec", 3, 0, "Record", ["at 31.25 MSa/s"], role="stock")
    d.block("oos", 4, 0, "OOS display", ["full-amplitude", "10.95 MHz sine"], role="soft")
    d.block("bits", 2, 1, "Filter bits", ["0x1004 bits 2", "and 12; 0x10dc"], role="soft")
    for a, b in (("sig", "adc"), ("adc", "div"), ("div", "rec"), ("rec", "oos")):
        d.link(a, b)
    d.link("bits", "div", sa="t", sb="b", kind="control", label="no effect")
    return d


def software_hires():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.8, gap_x=0.25,
                verdict="Existing: OOS's high resolution is a boxcar mean computed on the processor",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("rec", 1, 0, "Stock FPGA", ["record; no FPGA", "register for high", "resolution"], role="stock")
    d.block("pcie", 2, 0, "PCIe read", ["record to", "the RK3399"], role="port")
    d.block("box", 3, 0, "Boxcar mean", ["of the samples", "behind each", "screen point"], role="soft")
    d.block("disp", 4, 0, "OOS display", ["high-resolution", "trace"], role="soft")
    for a, b in (("adc", "rec"), ("rec", "pcie"), ("pcie", "box"), ("box", "disp")):
        d.link(a, b)
    return d


def roll_mode():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.8, gap_x=0.25,
                verdict="Existing: the roll mode streams without stopping, but only thinned display data",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("fpga", 1, 0, "Stock FPGA", ["216-byte chunks,", "without stopping"], role="stock")
    d.block("thin", 2, 0, "Read path", ["thins the chunks", "for display"], role="problem")
    d.block("pcie", 3, 0, "PCIe", ["about 1000", "chunks per second", "at 100 ms/div"], role="port")
    d.block("disp", 4, 0, "OOS display", ["roll mode; not a", "raw full-rate", "stream"], role="soft")
    for a, b in (("adc", "fpga"), ("fpga", "thin"), ("thin", "pcie"), ("pcie", "disp")):
        d.link(a, b)
    return d


def segment_stamps():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.78, gap_x=0.25, gap_y=0.5,
                verdict="Existing: the 48-bit time stamp is verified on the yottabyte unit", verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("seg", 1, 0, "Stock FPGA", ["hardware", "segments"], role="stock")
    d.block("mem", 2, 0, "Frame memory", ["header words 5–7", "hold the stamp", r"of segment $k-1$"],
            role="memory")
    d.block("pcie", 3, 0, "PCIe read", ["frames to", "the RK3399"], role="port")
    d.block("oos", 4, 0, "OOS", ["frames with", "time stamps"], role="soft")
    d.block("cnt", 0, 1, "Counter", ["free-running,", "0.8 ns steps"], role="stock")
    d.block("trig", 1, 1, "Trigger", ["latches the count", "in 0x40b0–0x40c4"], role="stock")
    for a, b in (("adc", "seg"), ("seg", "mem"), ("mem", "pcie"), ("pcie", "oos")):
        d.link(a, b)
    d.link("cnt", "trig", kind="control")
    d.link("trig", "mem", sb="b", kind="control", label="48-bit latch", label_at=1)
    return d


# -- Section 3: the Bode plot ----------------------------------------------------------------------------------------

def oos_bode():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.82, gap_x=0.25, gap_y=0.55,
                verdict="Works: a dual-phase lock-in with a boxcar filter, but over only about five periods per point",
                verdict_kind="limited")
    d.block("ctl", 0, 0, "Sweep control", ["both channels on,", "edge trigger at", "0 V, V/div fixed"],
            role="soft")
    d.block("gen", 1, 0, "Generator", ["internal DDS", "and DAC"], role="stock")
    d.block("dut", 2, 0, "DUT", ["device under", "test"], role="signal")
    d.block("ch", 3, 0, "Two channels", ["input and output,", "one trigger"], role="stock")
    d.block("rec", 4, 0, "Record", ["five periods on", "screen; two", "records skipped"], role="stock")
    d.block("win", 4, 1, "Screen window", ["every raw sample,", r"but $T \approx 5/f$"], role="problem")
    d.block("fit", 3, 1, "Sine fit", [r"$3 \times 3$ normal", "equations, whole", "periods"], role="soft")
    d.block("gp", 2, 1, "Gain and phase", ["ratio in dB,", "phase difference"], role="soft")
    d.block("pt", 1, 1, "Bode point", ["one record", "per point"], role="soft")
    d.link("ctl", "gen", kind="control")
    for a, b in (("gen", "dut"), ("dut", "ch"), ("ch", "rec")):
        d.link(a, b)
    d.link("rec", "win", sa="b", sb="t")
    for a, b in (("win", "fit"), ("fit", "gp"), ("gp", "pt")):
        d.link(a, b, sa="l", sb="r")
    d.link("pt", "ctl", sa="l", sb="b", kind="control", label="next\nfrequency")
    return d


def bode_usbtmc():
    d = Diagram(6, 1, cell_w=0.98, cell_h=0.8, gap_x=0.2,
                verdict="Works: stepped control of a USBTMC generator since 0.1.11, confirmed with a UNI-T UTG900",
                verdict_kind="good")
    d.block("ctl", 0, 0, "OOS sweep", ["steps the", "frequency"], role="soft")
    d.block("usb", 1, 0, "USBTMC", ["commands", "over USB"], role="port")
    d.block("gen", 2, 0, "External", ["generator; a", "UNI-T UTG900", "confirmed"], role="signal")
    d.block("dut", 3, 0, "DUT", ["device under", "test"], role="signal")
    d.block("ch", 4, 0, "Two channels", ["input and", "output"], role="stock")
    d.block("ana", 5, 0, "Bode analysis", ["in OOS"], role="soft")
    d.link("ctl", "usb", kind="control")
    d.link("usb", "gen", kind="control")
    for a, b in (("gen", "dut"), ("dut", "ch"), ("ch", "ana")):
        d.link(a, b)
    return d


def free_sweep():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.82, gap_x=0.2, gap_y=0.55,
                verdict="Works: the idea is sound, but the window again sets a bandwidth proportional to frequency",
                verdict_kind="limited")
    d.block("gen", 0, 0, "External", ["generator,", "sweeps on", "its own"], role="signal")
    d.block("dut", 1, 0, "DUT", ["device under", "test"], role="signal")
    d.block("ch", 2, 0, "Scope inputs", ["stimulus and", "response"], role="stock")
    d.block("rec", 3, 0, "One record", ["of the whole", "sweep"], role="stock")
    d.block("fit", 4, 0, "Local fits", ["four periods,", r"against $p(t)$;", r"bandwidth $\propto f$"],
            role="problem")
    d.block("gate", 5, 0, "Phase gate", ["kept where both", "fits explain", "≥ 80 % of power"], role="soft")
    d.block("plot", 5, 1, "Bode plot", ["gain and phase"], role="soft")
    for a, b in (("gen", "dut"), ("dut", "ch"), ("ch", "rec"), ("rec", "fit"), ("fit", "gate")):
        d.link(a, b)
    d.link("gate", "plot", sa="b", sb="t")
    g, r = d.blocks["gen"], d.blocks["rec"]
    ym = g.y - d.gy / 2
    d.link("gen", "rec", sa="b", sb="b", kind="control", label="sync pulse marks the start",
           via=[(g.x + g.w / 2, ym), (r.x + r.w / 2, ym)], label_side="below")
    return d


def proper_fra():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.82, gap_x=0.2, gap_y=0.55,
                verdict="Proposed: software changes within OOS; no issue addresses integration time or dynamic range",
                verdict_kind="open")
    d.block("gen", 0, 0, "Generator", ["internal or", "external"], role="stock")
    d.block("dut", 1, 0, "DUT", ["device under", "test"], role="signal")
    d.block("fe", 2, 0, "Front ends", ["V/div per point;", "20 MHz limit", "when allowed"], role="stock")
    d.block("rec", 3, 0, "Record", [r"rate $R \geq 2B$,", r"length from $T$"], role="stock")
    d.block("fit", 4, 0, "Fit", ["proposed:", "whole record,", r"settable $T$"], role="soft")
    d.block("avg", 5, 0, "Average", ["proposed:", r"$M$ records,", "complex ratio"], role="soft")
    d.block("auto", 2, 1, "Autorange", ["proposed:", "coarse pre-", "measurement"], role="soft")
    d.block("res", 4, 1, "Result", ["gain and phase", "per point"], role="soft")
    d.block("cor", 5, 1, "Corrections", ["proposed:", "crosstalk", "vector, through", "measurement"], role="soft")
    for a, b in (("gen", "dut"), ("dut", "fe"), ("fe", "rec"), ("rec", "fit"), ("fit", "avg")):
        d.link(a, b)
    d.link("avg", "cor", sa="b", sb="t")
    d.link("cor", "res", sa="l", sb="r")
    d.link("rec", "auto", sa="b", sb="r", kind="feedback")
    d.link("auto", "fe", sa="t", sb="b", kind="control", label="V/div")
    return d


def stock_bode():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.82, gap_x=0.2, gap_y=0.6,
                verdict="Existing: about 0.1 s per point; its 12-bit result word may limit it, by inference",
                verdict_kind="limited")
    d.block("dds", 0, 0, "DDS", ["generator,", "in the FPGA"], role="stock")
    d.block("dac", 1, 0, "Generator", ["DAC and", "output stage"], role="stock")
    d.block("dut", 2, 0, "DUT", ["device under", "test"], role="signal")
    d.block("ch", 3, 0, "Two channels", ["input and", "output"], role="stock")
    d.block("iq", 4, 0, "I/Q unit", ["I and Q, signed", "12-bit words:", "about 66 dB"], role="problem")
    d.block("rd", 5, 0, "Stock reads", ["99 per point,", "restart and", "1 ms sleep"], role="stock")
    d.block("avg", 5, 1, "Average", ["gain and phase,", "about 0.1 s", "per point"], role="stock")
    d.block("plot", 4, 1, "Bode plot", ["stock", "software"], role="stock")
    for a, b in (("dds", "dac"), ("dac", "dut"), ("dut", "ch"), ("ch", "iq"), ("iq", "rd")):
        d.link(a, b)
    d.link("rd", "avg", sa="b", sb="t")
    d.link("avg", "plot", sa="l", sb="r")
    s, q = d.blocks["dds"], d.blocks["iq"]
    ym = s.y - d.gy / 2
    d.link("dds", "iq", sa="b", sb="b", fb=0.3, kind="control", label="reference, most likely",
           via=[(s.x + s.w / 2, ym), (q.x + 0.3 * q.w, ym)], label_side="below")
    return d


# -- Section 3.6: the stimulus of a frequency-response analyser (drawn in the "labelled" preset) ---------------------
def _labelled(cols, rows, verdict, kind, **kw):
    p = dict(PRESETS["labelled"])
    p.update(kw)
    return Diagram(cols, rows, verdict=verdict, verdict_kind=kind, **p)


def fra_external_long():
    d = _labelled(4, 2, "Limited: every model can sweep this way, but long fits need the frequency estimated, and "
                        "multisines leak", "limited")
    d.block("sw", 0, 0, "OOS sweep", ["one point", "at a time"], role="soft")
    d.block("gen", 1, 0, "Generator", ["external, on", "its own clock"], role="signal")
    d.block("dut", 2, 0, "Device under test", [], role="signal")
    d.block("ch", 3, 0, "CH1, CH2", ["input and", "output"], role="stock")
    d.block("lock", 1, 1, "Unlocked clocks", ["no 10 MHz", "reference in", "or out"], role="problem")
    d.block("fit", 2, 1, "Ratio fit", ["frequency", "estimated", "from CH1"], role="soft")
    d.block("rec", 3, 1, "Records", ["record, stop,", "read"], role="stock")
    d.link("sw", "gen", kind="control", label="SCPI over\nUSB-A")
    d.link("gen", "dut", label="stimulus")
    d.link("dut", "ch", label="input and\noutput")
    d.link("ch", "rec", sa="b", sb="t")
    d.link("rec", "fit", sa="l", sb="r", label="records")
    return d


def fra_coherent_stepped():
    d = _labelled(4, 3, "Good: the stock DDS runs on the ADC's clock, so every frequency is exact and a fit may last "
                        "as long as wanted", "good")
    d.block("pll", 0, 0, "LMX2582", ["1.25 GHz for the", "ADC, ÷8 for", "the DDS"], role="stock")
    d.block("dds", 1, 0, "Stock DDS", [r"$2^{52}$ steps per", "cycle at", "156.25 MHz"], role="stock")
    d.block("dac", 2, 0, "AD9744", ["AFG OUT,", "S models"], role="port")
    d.block("dut", 3, 0, "Device under test", [], role="signal")
    d.block("sw", 1, 1, "OOS sweep", ["sets the", "increment"], role="soft")
    d.block("ch", 3, 1, "CH1, CH2", ["input and", "output"], role="stock")
    d.block("fit", 2, 2, "Ratio fit", ["at the exact", "frequency, whole", "periods"], role="soft")
    d.block("rec", 3, 2, "Records", ["any length,", "averaged as", "complex ratios"], role="stock")
    d.link("pll", "dds", kind="control", label="156.25 MHz\nclock")
    d.iface("dds", "dac", I.DAC)
    d.link("dac", "dut", label="stimulus")
    d.link("sw", "dds", sa="t", sb="b", kind="control", label="6 writes,\n0.4 ms")
    d.link("dut", "ch", sa="b", sb="t", label="input and\noutput", label_side="left")
    d.link("ch", "rec", sa="b", sb="t")
    d.link("rec", "fit", sa="l", sb="r", label="records")
    return d


def fra_multisine_table():
    d = _labelled(4, 2, "Good: the stock table plays an exact period, so one record gives every tone, with no window "
                        "and no estimate", "good")
    d.block("oos", 0, 0, "OOS", ["writes the table", "once, about 0.5 s"], role="soft")
    d.block("dds", 1, 0, "Stock DDS", ["8192 entries,", r"each held $2^p$", "clocks"], role="stock")
    d.block("dac", 2, 0, "AD9744", ["AFG OUT,", "S models"], role="port")
    d.block("dut", 3, 0, "Device under test", [], role="signal")
    d.block("all", 0, 1, "All points", ["one record; the", "device settles", "once"], role="soft")
    d.block("rat", 1, 1, "Ratio per tone", ["FFT bins of", "both channels"], role="soft")
    d.block("rec", 2, 1, "Records", ["whole periods of", r"$32{,}768 \cdot 2^p$ samples", "a channel"],
            role="stock")
    d.block("ch", 3, 1, "CH1, CH2", ["input and", "output"], role="stock")
    d.link("oos", "dds", kind="control", label="8192\nwrites")
    d.iface("dds", "dac", I.DAC)
    d.link("dac", "dut", label="multisine")
    d.link("dut", "ch", sa="b", sb="t", label="input and\noutput", label_side="left")
    d.link("ch", "rec", sa="l", sb="r")
    d.link("rec", "rat", sa="l", sb="r", label="no window")
    d.link("rat", "all", sa="l", sb="r")
    return d


def fra_demod_bank():
    d = _labelled(4, 2, "Open: an own image demodulates every tone on both channels without gaps; the gain is in the "
                        "demodulators, not the DDS", "open")
    d.block("dds", 0, 0, "Own DDS", ["multisine from", "a longer table"], role="own")
    d.block("dac", 1, 0, "AD9744", ["AFG OUT"], role="port")
    d.block("dut", 2, 0, "Device under test", [], role="signal")
    d.block("cap", 3, 0, "ADC capture", ["CH1, CH2"], role="mainline")
    d.block("oos", 0, 1, "OOS", ["ratio per tone"], role="soft")
    d.block("dma", 1, 1, "PCIe DMA", ["packets"], role="mainline")
    d.block("fmt", 2, 1, "Formatter", ["I/Q per tone"], role="own")
    d.block("bank", 3, 1, "Demodulators", ["M tones on", "both channels"], role="own")
    d.iface("dds", "dac", I.DAC)
    d.link("dac", "dut", label="multisine")
    d.link("dut", "cap", label="input and\noutput")
    d.iface("cap", "bank", I.SAMPLES, sa="b", sb="t", label_side="left")
    d.iface("bank", "fmt", I.WORDS, sa="l", sb="r")
    d.iface("fmt", "dma", I.PACKETS, sa="l", sb="r")
    d.iface("dma", "oos", I.PCIE_X4, sa="l", sb="r")
    return d


# -- Section 4: the stock I/Q unit -----------------------------------------------------------------------------------

def iq_unit_internal():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.6,
                verdict="Untested under OOS: the cheapest route to FPGA-side demodulation; 12-bit results, two "
                        "channels", verdict_kind="open")
    d.block("ch", 0, 0, "Two channels", ["input and output,", "chosen in 0x151c"], role="stock")
    d.block("iq", 1, 0, "I/Q unit", ["integrates the", "live sample stream", "over 0x1520"], role="stock")
    d.block("reg", 2, 0, "Results", ["0x1528, 0x152c:", "I and Q, signed", "12 bit each"], role="stock")
    d.block("poll", 3, 0, "Polling", ["proposed driver;", "stock code polls", "at about 1 kHz"], role="soft")
    d.block("out", 4, 0, "Output", ["I and Q of the", "two channels"], role="soft")
    d.block("dds", 1, 1, "Generator DDS", ["the reference,", "most likely; OOS", "caps sines at", "60 MHz"],
            role="stock")
    for a, b in (("ch", "iq"), ("iq", "reg"), ("reg", "poll"), ("poll", "out")):
        d.link(a, b)
    d.link("dds", "iq", sa="t", sb="b", fb=0.3, fa=0.3, kind="control")
    p, q = d.blocks["poll"], d.blocks["iq"]
    ym = p.y - d.gy / 2
    d.link("poll", "iq", sa="b", sb="b", fb=0.75, kind="control", label="enable, restart and latch pulses",
           via=[(p.x + p.w / 2, ym), (q.x + 0.75 * q.w, ym)], label_side="below")
    return d


def iq_unit_external():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.82, gap_x=0.25, gap_y=0.6,
                verdict="Untested: worth testing; the DDS and the I/Q unit exist on units without a generator too",
                verdict_kind="open")
    d.block("ref", 0, 0, "Reference", [r"external, at $f_x$"], role="signal")
    d.block("ch", 1, 0, "CH1 and CH2", ["CH1: reference", "(input); CH2:", "signal (output)"], role="stock")
    d.block("iq", 2, 0, "I/Q unit", [r"window $T$,", r"$|\Delta|\,T \lesssim 0.5$"], role="stock")
    d.block("ratio", 3, 0, "Ratio", [r"$Z_\mathrm{out}/Z_\mathrm{in}$,", "proposed"], role="soft")
    d.block("res", 4, 0, "Gain and phase", [r"at $f_x$"], role="soft")
    d.block("sig", 0, 1, "Signal", ["device or", "experiment"], role="signal")
    d.block("dds", 2, 1, "Generator DDS", [r"at $f_d$; output", "off or absent"], role="stock")
    d.block("loop", 3, 1, "Software loop", ["proposed: tracks", r"the rotation of $Z_\mathrm{in}$,",
                                             r"retunes the DDS", r"to within $1/(2T)$"], role="soft")
    for a, b in (("ref", "ch"), ("ch", "iq"), ("iq", "ratio"), ("ratio", "res")):
        d.link(a, b)
    d.link("sig", "ch", sb="b", fb=0.3)
    d.link("dds", "iq", sa="t", sb="b", kind="control", label="reference")
    d.link("ratio", "loop", sa="b", sb="t", kind="feedback")
    d.link("loop", "dds", sa="l", sb="r", kind="feedback")
    return d


def iq_chained_windows():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.84, gap_x=0.25, bottom_extra=0.5,
                verdict="Proposed: about 70 % duty at 1 ms windows, 97 % at 10 ms; better than software at high "
                        "frequencies", verdict_kind="good")
    d.block("dds", 0, 0, "Generator DDS", ["phase-continuous", "reference"], role="stock")
    d.block("iq", 1, 0, "I/Q unit", [r"windows of $T_w$,", "set in 0x1520"], role="stock")
    d.block("cyc", 2, 0, "Register cycle", ["latch, two reads,", "restart: four", "writes, 0.25–0.3 ms"],
            role="problem")
    d.block("avg", 3, 0, "Average", ["proposed:", r"$n$ windows,", r"$\sigma^2 = S_n/(n\,T_w)$"], role="soft")
    d.block("res", 4, 0, "Result", ["as one window", r"of length $n\,T_w$"], role="soft")
    d.link("dds", "iq", kind="control")
    for a, b in (("iq", "cyc"), ("cyc", "avg"), ("avg", "res")):
        d.link(a, b)
    c, q = d.blocks["cyc"], d.blocks["iq"]
    ym = c.y - 0.2
    d.link("cyc", "iq", sa="b", sb="b", fb=0.6, kind="control", label="next window",
           via=[(c.x + c.w / 2, ym), (q.x + 0.6 * q.w, ym)], label_side="below")
    return d


# -- Section 5.1: software lock-in on transferred records ------------------------------------------------------------

def software_lockin():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55,
                verdict="Works today: about 65 % of the time with the 20 MHz limit, about 11 % at full bandwidth",
                verdict_kind="limited")
    d.block("src", 0, 0, "Inputs", ["signal and", "reference"], role="signal")
    d.block("ch", 1, 0, "Two channels", ["20 MHz limit", "on or off"], role="stock")
    d.block("div", 2, 0, "Divider", [r"keeps one in $N$;", "folds noise if", r"$R < 2B$"], role="problem")
    d.block("rec", 3, 0, "Record", [r"$N$ points at $R$,", "then stop"], role="stock")
    d.block("pcie", 4, 0, "PCIe read", [r"$\Gamma \approx$ 300 MB/s,", "2 B per sample"], role="port")
    d.block("dec", 4, 1, "Decode", ["to floating", "point"], role="soft")
    d.block("dem", 3, 1, "Demodulation", ["proposed: NCO", "per record, ratio", "of the channels"], role="soft")
    d.block("avg", 2, 1, "Averaging", [r"proposed: $X$, $Y$,", r"$R$ and $\theta$ over", "records"], role="soft")
    d.block("out", 1, 1, "Output", ["SCPI and the", "web remote"], role="soft")
    for a, b in (("src", "ch"), ("ch", "div"), ("div", "rec"), ("rec", "pcie")):
        d.link(a, b)
    d.link("pcie", "dec", sa="b", sb="t")
    for a, b in (("dec", "dem"), ("dem", "avg"), ("avg", "out")):
        d.link(a, b, sa="l", sb="r")
    o = d.blocks["out"]
    d.note(d.margin, o.y + o.h / 2, r"$\eta = 0.65$, $B$ = 20 MHz;" + "\n" + r"$\eta = 0.11$, $B$ = 250 MHz;"
           + "\na result every\n0.1 s or more")
    return d


def software_lockin_generator():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.8, gap_x=0.25, gap_y=0.55,
                verdict="Possible: the DDS frequency is an exact rational multiple of the sample clock; a trigger "
                        "fixes its phase", verdict_kind="good")
    d.block("dds", 0, 0, "Generator DDS", ["S models"], role="stock")
    d.block("exp", 1, 0, "Experiment", ["driven by the", "generator"], role="signal")
    d.block("ch", 2, 0, "Channel", ["signal"], role="stock")
    d.block("rec", 3, 0, "Record", ["triggered on", "the generator"], role="stock")
    d.block("pcie", 4, 0, "PCIe read", ["record to", "the RK3399"], role="port")
    d.block("pll", 0, 1, "Sample clock", ["one PLL for the", "ADC and the DDS"], role="stock")
    d.block("nco", 4, 1, "Demodulation", ["proposed: NCO", "with the known", "frequency, phase"], role="soft")
    d.block("xy", 3, 1, "Output", [r"$X$, $Y$ over", "records"], role="soft")
    for a, b in (("dds", "exp"), ("exp", "ch"), ("ch", "rec"), ("rec", "pcie")):
        d.link(a, b)
    d.link("pll", "dds", sa="t", sb="b", kind="control")
    d.link("pll", "ch", sb="b", kind="control")
    d.link("pcie", "nco", sa="b", sb="t")
    d.link("nco", "xy", sa="l", sb="r")
    return d


def software_lockin_stamps():
    d = Diagram(6, 1, cell_w=0.98, cell_h=0.84, gap_x=0.2,
                verdict="Possible: with the time stamps verified in 0.8 ns steps, short segments can be stitched "
                        "phase-continuously", verdict_kind="good")
    d.block("in", 0, 0, "Inputs", ["signal and", "reference"], role="signal")
    d.block("ch", 1, 0, "Two channels", ["stock front", "ends and ADC"], role="stock")
    d.block("seg", 2, 0, "Segments", ["short, with", "48-bit stamps", "of 0.8 ns"], role="stock")
    d.block("pcie", 3, 0, "PCIe read", ["segments to", "the RK3399"], role="port")
    d.block("st", 4, 0, "Stitching", ["proposed:", "phase-", "continuous, by", "the stamps"], role="soft")
    d.block("dem", 5, 0, "Demodulation", ["proposed:", r"$X$, $Y$"], role="soft")
    for a, b in (("in", "ch"), ("ch", "seg"), ("seg", "pcie"), ("pcie", "st"), ("st", "dem")):
        d.link(a, b)
    return d


def software_lockin_stream():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.84, gap_x=0.25,
                verdict="Possible: such a stream alone would make a gap-free software lock-in possible",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("own", 1, 0, "Own image", ["experimental;", "streams without", "gaps"], role="own")
    d.block("pcie", 2, 0, "PCIe Gen2", ["575–752 MiB/s:", "301–394 MSa/s", "of 16-bit samples"], role="port")
    d.block("lock", 3, 0, "Lock-in", ["proposed: every", "sample, more than", r"$10^9$ samples/s"], role="soft")
    d.block("out", 4, 0, "Output", [r"$X$, $Y$ without", "dead time"], role="soft")
    for a, b in (("adc", "own"), ("own", "pcie"), ("pcie", "lock"), ("lock", "out")):
        d.link(a, b)
    return d


# -- Section 5.3: own gateware and how to load it ------------------------------------------------------------------

def own_ddc():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.84, gap_x=0.2, gap_y=0.55, legend_rows=3,
                verdict="Proposed: the only route to 100 % duty cycle at 1.25 GSa/s; the resources suffice",
                verdict_kind="open")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["IDELAY and", "ISERDES on", "28 lanes, 536–", "625 Mb/s each"], role="own")
    d.block("mix", 2, 0, "NCO and mixer", ["polyphase:", "16 DSP slices", "at 8 samples", "per clock"], role="own")
    d.block("tree", 3, 0, "Adder tree", ["first", "decimation"], role="own")
    d.block("cic", 4, 0, "CIC and FIR", ["compensation,", "at a low rate"], role="own")
    d.block("dma", 5, 0, "PCIe, XDMA", ["4 channels at", "1 MSa/s:", "32 MB/s"], role="port")
    d.block("unk", 1, 1, "Undocumented", ["pin map, ADC", "lane protocol"], role="problem")
    d.block("dac", 4, 1, "Generator DAC", ["S models:", "analog feedback"], role="port")
    d.block("rk", 5, 1, "RK3399, OOS", ["PLL, front ends,", "relays over GPIO"], role="soft")
    for a, b in (("adc", "cap"), ("cap", "mix"), ("mix", "tree"), ("tree", "cic"), ("cic", "dma")):
        d.link(a, b)
    d.link("dma", "rk", sa="b", sb="t")
    d.link("cic", "dac", sa="b", sb="t", kind="optional")
    return d


def maintainer_images():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.84, gap_x=0.2, gap_y=0.5, legend_rows=3,
                verdict="Measured on a DHO924S: a minimal path to a first live picture in a local OOS build; "
                        "experimental, not public",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["28 lanes,", "test patterns"], role="stock")
    d.block("cap", 1, 0, "Capture", ["all 28 lanes,", "aligned and", "error-free;", "configures ADC"], role="own")
    d.block("dec", 2, 0, "Two channels", ["decoded; core", "offsets' spread", "20 → 1.3 codes"], role="own")
    d.block("mem", 3, 0, "DDR3", ["DHO900's extra", "pair, 512 MiB,", "unused by stock;", "2.5 GB/s"], role="memory")
    d.block("pcie", 4, 0, "PCIe Gen2", ["575 MiB/s on ×2,", "752 MiB/s on ×4,", "limit on RK3399"], role="port")
    d.block("rk", 5, 0, "RK3399, OOS", ["reads triggered", "frames; a first", "live picture in a",
                                        "local test build"], role="soft")
    d.block("jtag", 0, 1, "JTAG", ["image into the", "FPGA only, no", "flash write"], role="host")
    d.block("trig", 2, 1, "Edge trigger", ["ring buffer,", "exact placement,", "triggered frames"], role="own")
    d.block("open", 4, 1, "Open", ["lane alignment", "across power", "cycles; OOS", "integration"], role="problem")
    for a, b in (("adc", "cap"), ("cap", "dec"), ("dec", "mem"), ("mem", "pcie"), ("pcie", "rk")):
        d.link(a, b)
    d.link("dec", "trig", sa="b", sb="t")
    d.link("trig", "mem", sb="b", kind="control", label="ring buffer", label_at=1)
    d.link("jtag", "cap", sb="b", kind="control", label="loads", label_at=1)
    return d


def boot_switch():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.84, gap_x=0.2, gap_y=0.6,
                verdict="Existing: verified under OOS, about 4 s extra per cold start; never seamless, 5–15 s per "
                        "switch", verdict_kind="limited")
    d.block("unmap", 0, 0, "Unmap", ["the register", "window"], role="soft")
    d.block("unload", 1, 0, "Unload", ["xdma and the", "PCIe host driver"], role="soft")
    d.block("boot", 2, 0, "Send BOOT", ["slot address,", "over SPI"], role="soft")
    d.block("mon", 3, 0, "Boot monitor", ["on the Zynq PS:", "multiboot", "register, reset"], role="stock")
    d.block("fsbl", 4, 0, "FSBL", ["boot ROM and", "FSBL load the", "slot's bitstream"], role="stock")
    d.block("flash", 5, 0, "Flash slots", ["4 MiB each:", "golden, stock,", "self-test"], role="memory")
    d.block("reload", 4, 1, "Reload", ["host driver,", "with retries"], role="soft")
    d.block("xdma", 3, 1, "Load xdma", ["check version", "register 0x4000"], role="soft")
    d.block("cold", 2, 1, "Cold boot", ["LMX2582,", "front ends,", "eye scan of", "28 lanes, trims"], role="soft")
    d.block("run", 1, 1, "Scope running", ["about 5–15 s", "per switch"], role="soft")
    for a, b in (("unmap", "unload"), ("unload", "boot"), ("boot", "mon"), ("mon", "fsbl")):
        d.link(a, b, kind="control")
    d.link("flash", "fsbl", sa="l", sb="r")
    d.link("fsbl", "reload", sa="b", sb="t", kind="control", label="wait 3 s (OOS),\n10 s (stock)")
    for a, b in (("reload", "xdma"), ("xdma", "cold"), ("cold", "run")):
        d.link(a, b, sa="l", sb="r", kind="control")
    return d


def jtag_load():
    d = Diagram(4, 1, cell_w=1.45, cell_h=0.84, gap_x=0.3,
                verdict="Works: the maintainer loads test images over JTAG, without any flash write",
                verdict_kind="good")
    d.block("pc", 0, 0, "Computer", ["with a JTAG", "adapter"], role="host")
    d.block("fpga", 1, 0, "FPGA fabric", ["own test image,", "experimental;", "volatile"], role="own")
    d.block("pcie", 2, 0, "PCIe link", ["drivers unloaded", "and reloaded"], role="port")
    d.block("rk", 3, 0, "RK3399, OOS", ["how the drivers", "were handled is", "not stated"], role="soft")
    d.link("pc", "fpga", kind="control")
    d.link("fpga", "pcie")
    d.link("pcie", "rk")
    return d


def own_boot_image():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55,
                verdict="Proposed: one flash write, then about 3 s per bitstream over SPI; no slot is known to be "
                        "free", verdict_kind="open")
    d.block("rk", 0, 0, "RK3399", ["proposed: sends", "bitstreams"], role="soft")
    d.block("spi", 1, 0, "SPI", ["10 MHz, 1.2 MB/s:", "3.5 MB in about", "3 s; later PCIe"], role="port")
    d.block("mon", 2, 0, "Own monitor", ["keeps BOOT, adds", "load from RAM"], role="own")
    d.block("ddr", 3, 0, "Zynq-side DDR", ["DHO900 only; on a", "DHO800 pieces via", "on-chip memory"],
            role="problem")
    d.block("fab", 4, 0, "Fabric", ["own bitstream,", "no flash write"], role="own")
    d.block("slot", 2, 1, "Flash slot", ["own boot image,", "written once;", "none known free"], role="problem")
    for a, b in (("rk", "spi"), ("spi", "mon"), ("mon", "ddr"), ("ddr", "fab")):
        d.link(a, b)
    d.link("slot", "mon", sa="t", sb="b", label="boots")
    d.link("rk", "slot", sa="b", sb="l", label="one write")
    return d


def partial_reconfig():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.8, gap_x=0.25, gap_y=0.55,
                verdict="Untested: changes functions without dropping the link or a cold boot; nobody has tried it",
                verdict_kind="open")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["fixed region"], role="own")
    d.block("proc", 2, 0, "Processing", ["reconfigurable", "region, swapped", "alone"], role="own")
    d.block("dma", 3, 0, "DMA and PCIe", ["fixed region;", "the link stays up"], role="own")
    d.block("rk", 4, 0, "RK3399", ["OOS"], role="soft")
    d.block("pbs", 2, 1, "Partial images", ["proposed, from", "the RK3399"], role="soft")
    for a, b in (("adc", "cap"), ("cap", "proc"), ("proc", "dma"), ("dma", "rk")):
        d.link(a, b)
    d.link("pbs", "proc", sa="t", sb="b", kind="control", label="swap")
    return d


def mho_file_load():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55, legend_rows=3,
                verdict="Works: the RK3399 loads the FPGA from a file in about 3 s; the obstacle is the FMK230T's "
                        "toolchain", verdict_kind="good")
    d.block("file", 0, 0, "Image file", ["/rigol/FPGA, by", "hardware code"], role="memory")
    d.block("rk", 1, 0, "RK3399", ["OOS bring-up, as", "the stock system"], role="soft")
    d.block("spi", 2, 0, "Slave serial", ["SPI at 25 MHz;", "PROGRAM_B,", "INIT_B and DONE", "on GPIOs"],
            role="port")
    d.block("fpga", 3, 0, "FPGA", ["DONE after 3.0 s", "on an MHO98"], role="stock")
    d.block("pcie", 4, 0, "PCIe ×4", ["trained"], role="port")
    d.block("own", 0, 1, "Own image file", ["proposed; a power", "cycle restores", "the stock file"], role="own")
    for a, b in (("file", "rk"), ("rk", "spi"), ("spi", "fpga"), ("fpga", "pcie")):
        d.link(a, b)
    d.link("own", "rk", sb="b", kind="optional", label="another file", label_at=1)
    return d


def pin_map_routes():
    d = Diagram(3, 5, cell_w=1.9, cell_h=0.5, gap_x=0.5, gap_y=0.16,
                verdict="Existing only in private: no public route gives the full pin map", verdict_kind="open")
    rows = [
        ("a", "(a) Stock bitstream with a Project X-Ray database", "no XC7Z015 database exists", "problem",
         "optional"),
        ("b", "(b) Tracing the BGA board by hand", "not realistic", "problem", "optional"),
        ("c", "(c) Private netlist of the yottabyte fork", "a pin map exists, but it is withheld", "host", "data"),
        ("d", "(d) The maintainer's own test images", "ADC interface solved for one unit; how is not stated",
         "own", "data"),
        ("e", "(e) Matching the Zynq's I/O banks to the board", "bank level only, no pin-level map", "stock",
         "data"),
    ]
    for i, (key, title, line, role, _) in enumerate(rows):
        d.block(key, 0, i, title, [line], role=role, colspan=2)
    m = d.block("map", 2, 0, "Pin map", ["balls of the", "ADC lanes, DAC,", "PCIe, triggers;", "I/O standards"],
                role="stock", rowspan=5)
    for key, _, _, _, kind in rows:
        y = d.blocks[key].side("r")[1]
        d.link(key, "map", fb=(y - m.y) / m.h, kind=kind)
    return d


def lane_protocol_ila():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.84, gap_x=0.25,
                verdict="Recommended: an integrated logic analyzer in an own design is the realistic way to find "
                        "the rest", verdict_kind="good")
    d.block("init", 0, 0, "Initialisation", ["stock set-up", "words, eye scan"], role="stock")
    d.block("adc", 1, 0, "ADC lanes", ["RT8847IQ, no", "data sheet"], role="stock")
    d.block("ila", 2, 0, "Logic analyser", ["in an own design;", "LiteScope in the", "open flow"], role="own")
    d.block("link", 3, 0, "PCIe or UART", ["to a computer"], role="port")
    d.block("ana", 4, 0, "Analysis", ["bit order,", "framing, lane to", "core, training", "patterns"], role="host")
    d.link("init", "adc", kind="control")
    for a, b in (("adc", "ila"), ("ila", "link"), ("link", "ana")):
        d.link(a, b)
    return d


# -- Section 5.4: the generator as an output path ------------------------------------------------------------------

def stock_generator():
    d = Diagram(6, 2, cell_w=0.98, cell_h=0.84, gap_x=0.2, gap_y=0.5, top_extra=0.45,
                verdict="Existing: register writes only; every new table causes a gap; a full start takes about 0.9 s",
                verdict_kind="limited")
    d.block("rk", 0, 0, "RK3399, OOS", ["register writes,", "60–70 µs each"], role="soft")
    d.block("bar", 1, 0, "BAR1", ["0x3000–0x3ffc,", "three banks"], role="port")
    d.block("dds", 2, 0, "Stock DDS", ["8192 × 16-bit", "table, one write", "per sample;", "AM, FM, PM", "table of 4096;",
                                      "phase step,", r"$2^{52}$ a cycle,", "at 156.25 MHz;", "amplitude and", "offset words"],
            role="stock", rowspan=2)
    d.block("dac", 3, 0, "AD9744", ["14-bit DAC"], role="stock")
    d.block("ana", 4, 0, "Analog chain", ["filter,", "amplifiers,", "relays"], role="stock")
    d.block("bnc", 5, 0, "AFG OUT", ["rear-panel", "BNC"], role="port")
    d.block("miss", 3, 1, "Missing in the stock FPGA", ["no DMA, FIFO, marker or sync output,",
                                                        "burst or sweep engine; the output is",
                                                        "off during every table upload"],
            role="problem", colspan=2)
    s = d.blocks["dds"]
    f0 = (d.blocks["bar"].y + d.blocks["bar"].h / 2 - s.y) / s.h  # row 0's centre on the tall DDS block
    d.link("rk", "bar")
    d.link("bar", "dds", fb=f0)
    d.link("dds", "dac", fa=f0)
    d.link("dac", "ana")
    d.link("ana", "bnc")
    r, a = d.blocks["rk"], d.blocks["ana"]
    yt = r.y + r.h + 0.25
    d.link("rk", "ana", sa="t", sb="t", kind="control", label="relays, attenuators and supply over GPIO",
           via=[(r.x + r.w / 2, yt), (a.x + a.w / 2, yt)], label_side="below")
    return d


def slow_output():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55, legend_rows=3,
                verdict="Limited: 5 kHz of updates, but the offset path passes about 4 Hz; static offsets and slow "
                        "levels only", verdict_kind="limited")
    d.block("src", 0, 0, "Result", ["I/Q readings at", "about 1 kHz, or", "software lock-in"], role="soft")
    d.block("wr", 1, 0, "Control words", ["proposed: three", "writes per update:", "about 5 kHz"], role="soft")
    d.block("word", 2, 0, "Offset word", ["16-bit", "control DAC"], role="stock")
    d.block("out", 3, 0, "Offset path", ["U7: about 4 Hz;", "DC mode ±2 V or", "±5 V by gear"], role="port")
    d.block("act", 4, 0, "Slow level", ["static offset or", "temperature set", "point"], role="signal")
    d.block("relay", 3, 1, "Relays", ["the gear must not", "change: glitches,", "3 ms"], role="problem")
    for a, b in (("src", "wr"), ("wr", "word"), ("word", "out"), ("out", "act")):
        d.link(a, b)
    d.link("relay", "out", sa="t", sb="b", kind="control", label="fixed gear")
    return d


def soft_oscillator():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.84, gap_x=0.3, gap_y=0.55, legend_rows=3,
                verdict="Possible: a slow digital PLL; the frequency may be briefly wrong between the writes",
                verdict_kind="limited")
    d.block("dev", 0, 0, "Device", ["resonance or", "beat note"], role="signal")
    d.block("in", 1, 0, "Scope input", ["records"], role="stock")
    d.block("trk", 2, 0, "Tracking", ["proposed: software", "follows the", "resonance or beat"], role="soft")
    d.block("wr", 3, 0, "Phase step", ["six writes, about", "2.6 kHz; may be", "briefly wrong", "between them"],
            role="problem")
    d.block("dds", 3, 1, "Stock DDS", ["new step, the", "accumulator", "keeps running"], role="stock")
    d.block("dac", 2, 1, "DAC and output", ["AD9744 and the", "analog chain"], role="stock")
    for a, b in (("dev", "in"), ("in", "trk"), ("trk", "wr")):
        d.link(a, b)
    d.link("wr", "dds", sa="b", sb="t", kind="control")
    d.link("dds", "dac", sa="l", sb="r")
    d.link("dac", "dev", sa="l", sb="b", kind="feedback", label="drives the device")
    return d


def table_refill():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55,
                verdict="Conditional: possible only if three unknowns work out; about 7.5 kSa/s with today's "
                        "write pause", verdict_kind="open")
    d.block("rk", 0, 0, "RK3399", ["proposed: new", "samples"], role="soft")
    d.block("wr", 1, 0, "Table writes", ["proposed: port", "0x3038, output on"], role="soft")
    d.block("ram", 2, 0, "Table RAM", ["8192 samples", "of 16 bit"], role="memory")
    d.block("dds", 3, 0, "Stock DDS", ["plays the table,", "zero-order hold,", "no interpolation"], role="stock")
    d.block("dac", 4, 0, "AD9744 output", ["7.5 kSa/s today;", "of order 1 MSa/s", "with millions of", "writes per second"],
            role="stock")
    d.block("pos", 1, 1, "Read position", ["from the 0.8 ns", "counter, latch", "at 0x40b8"], role="stock")
    d.block("unk", 2, 1, "Three unknowns", ["writes while the output runs,", "the read position, the write rate"],
            role="problem", colspan=2)
    for a, b in (("rk", "wr"), ("wr", "ram"), ("ram", "dds"), ("dds", "dac")):
        d.link(a, b)
    d.link("pos", "wr", sa="t", sb="b", kind="control")
    return d


def fast_output():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.8, gap_x=0.25, gap_y=0.55, legend_rows=3,
                verdict="Proposed: the generator becomes the natural fast output, with latency well below a "
                        "microsecond", verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("dem", 1, 0, "Demodulator", ["or servo, in the", "own image"], role="own")
    d.block("dac", 2, 0, "AD9744", ["driven directly;", "S models only"], role="stock")
    d.block("out", 3, 0, "Output", ["latency well", "below 1 µs"], role="port")
    d.block("act", 4, 0, "Actuator", ["or experiment"], role="signal")
    d.block("rk", 0, 1, "RK3399", ["proposed:", "waveforms"], role="soft")
    d.block("h2c", 1, 1, "Host-to-card", ["DMA channel,", "unused today"], role="own")
    for a, b in (("adc", "dem"), ("dem", "dac"), ("dac", "out"), ("out", "act")):
        d.link(a, b)
    d.link("rk", "h2c", kind="optional")
    d.link("h2c", "dac", sb="b", kind="optional")
    return d


# -- Section 5.5: streaming to the AD9744 at full rate -------------------------------------------------------------

def dac_stream():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55, legend_rows=3,
                verdict="Proposed: the link carries 2.5 times the 312.5 MB/s needed; the host-to-card rate needs a "
                        "test design", verdict_kind="open")
    d.block("src", 0, 0, "Source", ["proposed: RAM, or", "synthesis on the", "A72 cores"], role="soft")
    d.block("drv", 1, 0, "Driver", ["proposed: buffer", "ring, chained", "descriptors"], role="soft")
    d.block("pcie", 2, 0, "PCIe H2C", ["needs 312.5 MB/s;", "about 800 MB/s", "usable on ×2"], role="port")
    d.block("fifo", 3, 0, "FIFO", ["1 ms: 312.5 kB;", "BRAM holds about", "1 ms, else DDR3:", "1.7 s in 512 MiB"], role="memory")
    d.block("dac", 4, 0, "AD9744", ["14 bit,", "156.25 MSa/s"], role="stock")
    d.block("pc", 0, 1, "Computer", ["uploads slowly", "in advance"], role="host")
    d.block("unk", 1, 1, "Unknowns", ["the DAC's pins and clock routing;", "the real host-to-card rate"],
            role="problem", colspan=2)
    d.block("bnc", 3, 1, "AFG OUT", ["analog output"], role="port")
    d.block("chain", 4, 1, "Output chain", ["0.5 dB to 60 MHz;", "image there about", "45 dB down"], role="stock")
    for a, b in (("src", "drv"), ("drv", "pcie"), ("pcie", "fifo"), ("fifo", "dac")):
        d.link(a, b)
    d.link("dac", "chain", sa="b", sb="t")
    d.link("chain", "bnc", sa="l", sb="r")
    d.link("pc", "src", sa="t", sb="b", kind="optional")
    return d


def dac_preload():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.84, gap_x=0.25,
                verdict="Possible: a non-repeating sequence could be preloaded into the DDR3 and played without "
                        "streaming", verdict_kind="good")
    d.block("pc", 0, 0, "Computer", ["or the RK3399:", "slow upload in", "advance"], role="host")
    d.block("ddr", 1, 0, "FPGA-side DDR3", ["512 MiB: up to", "1.7 s of a non-", "repeating sequence"], role="memory")
    d.block("play", 2, 0, "Player", ["own gateware,", "no streaming"], role="own")
    d.block("dac", 3, 0, "AD9744", ["156.25 MSa/s"], role="stock")
    d.block("out", 4, 0, "AFG OUT", ["analog output"], role="port")
    for a, b in (("pc", "ddr"), ("ddr", "play"), ("play", "dac"), ("dac", "out")):
        d.link(a, b)
    return d


def dac_outside():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.8, gap_x=0.25, gap_y=0.5,
                verdict="Rejected: data from outside cannot arrive at the full rate", verdict_kind="bad")
    d.block("pc", 0, 0, "Computer", ["data from", "outside"], role="host")
    d.block("eth", 1, 0, "Ethernet", ["100 Mbit: about", "12 MB/s, 26 times", "too little"], role="problem")
    d.block("rk", 2, 0, "RK3399", ["would pass the", "data on"], role="soft")
    d.block("dac", 3, 0, "AD9744", ["needs 312.5 MB/s", "at full rate"], role="stock")
    d.block("out", 4, 0, "AFG OUT", ["analog output"], role="port")
    d.block("sd", 2, 1, "SD card", ["far too slow"], role="problem")
    for a, b in (("pc", "eth"), ("eth", "rk"), ("rk", "dac"), ("dac", "out")):
        d.link(a, b)
    d.link("sd", "rk", sa="t", sb="b")
    return d


# -- Section 5.6: toolchains -----------------------------------------------------------------------------------------

def toolchains_dho():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.7, gap_x=0.3, gap_y=0.4,
                verdict="Existing route: Vivado only, for building and, effectively, for reading the stock "
                        "bitstream", verdict_kind="limited")
    d.block("des", 0, 0, "Own design", ["HDL; XDMA IP", "comes with Vivado"], role="own", rowspan=2)
    d.block("viv", 1, 0, "Vivado", ["free edition", "supports the XC7Z015"], role="host")
    d.block("ys", 1, 1, "Yosys, nextpnr", ["open synthesis,", "place and route"], role="host")
    d.block("bit", 2, 0, "Bitstream", ["for the XC7Z015"], role="own")
    d.block("db", 2, 1, "Project X-Ray", ["openXC7 or F4PGA", "database: no", "XC7Z015"], role="problem")
    d.block("fz", 2, 2, "Fuzzers", ["run with Vivado:", "a long compute job"], role="host")
    d.block("fpga", 3, 0, "XC7Z015", ["DHO800/DHO900"], role="stock", rowspan=2)
    dz, fp = d.blocks["des"], d.blocks["fpga"]
    v, y = d.blocks["viv"], d.blocks["ys"]
    d.link("des", "viv", fa=(v.y + v.h / 2 - dz.y) / dz.h)
    d.link("des", "ys", fa=(y.y + y.h / 2 - dz.y) / dz.h)
    d.link("viv", "bit")
    d.link("ys", "db")
    b, db = d.blocks["bit"], d.blocks["db"]
    d.link("bit", "fpga", fb=(b.y + b.h / 2 - fp.y) / fp.h)
    d.link("db", "fpga", fb=(db.y + db.h / 2 - fp.y) / fp.h, kind="optional")
    d.link("fz", "db", sa="t", sb="b", kind="optional", label="tile grid, pins")
    return d


def mho_read_stock():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.8, gap_x=0.3, gap_y=0.5,
                verdict="Conditional: works only if the image is not encrypted, which has not been reported",
                verdict_kind="open")
    d.block("bit", 0, 0, "Stock image", ["sparrow3_", "K160T.bit"], role="memory")
    d.block("b2f", 1, 0, "bit2fasm", ["Project X-Ray tool"], role="host")
    d.block("feat", 2, 0, "Configuration", ["features"], role="host")
    d.block("io", 3, 0, "I/O tiles", ["pins, standard,", "termination, delay"], role="host")
    d.block("enc", 0, 1, "Encryption", ["not reported"], role="problem")
    d.block("db", 1, 1, "openXC7", ["database for", "xc7k160tffg676"], role="host")
    for a, b in (("bit", "b2f"), ("b2f", "feat"), ("feat", "io")):
        d.link(a, b)
    d.link("db", "b2f", sa="t", sb="b")
    return d


def mho_open_build():
    d = Diagram(5, 3, cell_w=1.16, cell_h=0.55, gap_x=0.25, gap_y=0.2,
                verdict="Possible in principle without any vendor tool; JESD204 and multi-lane PCIe are unproven",
                verdict_kind="open")
    d.block("dram", 0, 0, "LiteDRAM", ["DDR3"], role="own")
    d.block("pcie", 0, 1, "pcie_7x", ["×1 endpoint;", "multi-lane unproven"], role="problem")
    d.block("jesd", 0, 2, "LiteJESD204B", ["on the GTX lanes;", "unproven"], role="problem")
    d.block("ys", 1, 0, "Yosys, nextpnr", ["open synthesis,", "place and route"], role="host", rowspan=3)
    d.block("db", 2, 0, "openXC7", ["database for", "the XC7K160T"], role="host", rowspan=3)
    d.block("bit", 3, 0, "Bitstream", ["without a", "vendor tool"], role="own", rowspan=3)
    d.block("fpga", 4, 0, "XC7K160T", ["MHO900 boards", "with codes 1", "and 8–11"], role="stock", rowspan=3)
    y = d.blocks["ys"]
    for k in ("dram", "pcie", "jesd"):
        yc = d.blocks[k].side("r")[1]
        d.link(k, "ys", fb=(yc - y.y) / y.h)
    for a, b in (("ys", "db"), ("db", "bit"), ("bit", "fpga")):
        d.link(a, b)
    return d


# -- Section 5.7: ports off the scope ------------------------------------------------------------------------------

def ethernet():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55, legend_rows=3,
                verdict="Works: 11.7 MB/s over SSH, already at the 100 Mbit/s wire's limit", verdict_kind="limited")
    d.block("mac", 0, 0, "RK3399 GMAC", ["fe300000; driver", "dwmac-rk with", "stmmac"], role="stock")
    d.block("rmii", 1, 0, "RMII", ["2 bits each way,", "50 MHz clock fed", "into the MAC"], role="port")
    d.block("phy", 2, 0, "YT8512 PHY", ["10/100 only;", "MDIO 0, reset on", "GPIO3_B7"], role="stock")
    d.block("wire", 3, 0, "Link", ["100 Mbit/s; TCP", "ceiling 11.8 MB/s"], role="port")
    d.block("pc", 4, 0, "Computer", ["11.7 MB/s over", "SSH, measured"], role="host")
    d.block("gbe", 0, 1, "Gigabit, RGMII", ["needs another PHY", "and more lines:", "board redesign"],
            role="problem")
    d.block("neg", 2, 1, "Autonegotiation", ["OOS restarts it if", "the link comes up", "at 10 Mbit/s"], role="soft")
    for a, b in (("mac", "rmii"), ("rmii", "phy"), ("phy", "wire"), ("wire", "pc")):
        d.link(a, b)
    d.link("mac", "gbe", sa="b", sb="t", kind="optional", label="rejected")
    d.link("neg", "phy", sa="t", sb="b", kind="control")
    return d


def ethernet_stream():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.55, legend_rows=3,
                verdict="Proposed: plain TCP, because the wire is the limit; other framings give at most 4–6 % more",
                verdict_kind="good")
    d.block("fmt", 0, 0, "Formatter", ["own gateware:", "numbered packets"], role="own")
    d.block("dma", 1, 0, "PCIe DMA", ["into the RK3399's", "RAM"], role="port")
    d.block("ring", 2, 0, "RAM ring", ["about 92 s per", "GiB at 11.7 MB/s"], role="memory")
    d.block("srv", 3, 0, "Server", ["proposed: own TCP", "link beside port", "5555; socket", "buffer, a few MB"],
            role="soft")
    d.block("eth", 4, 0, "Ethernet", ["100 Mbit/s:", "11.7–11.8 MB/s"], role="port")
    d.block("alt", 0, 1, "Other framings", ["UDP, raw or jumbo frames: at", "most 4–6 % more; TCP kept"],
            role="problem", colspan=2)
    d.block("chk", 3, 1, "Link check", ["proposed:", "100 Mbit/s first;", "10 Mbit/s gives", "only 1.2 MB/s"],
            role="soft")
    d.block("pc", 4, 1, "Computer", ["sample counters,", "overflow counts"], role="host")
    for a, b in (("fmt", "dma"), ("dma", "ring"), ("ring", "srv"), ("srv", "eth")):
        d.link(a, b)
    d.link("eth", "pc", sa="b", sb="t")
    d.link("chk", "srv", sa="t", sb="b", kind="control")
    return d


def wifi():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.84, gap_x=0.3, gap_y=0.3,
                verdict="Works: a Wi-Fi 6 stick joined a 5 GHz network and moved 80 MiB in 8 s, about 10.5 MB/s",
                verdict_kind="limited")
    d.block("rk", 0, 0, "RK3399, OOS", ["Wi-Fi drivers"], role="soft", rowspan=2)
    d.block("usb", 1, 0, "Front USB-A", ["host port"], role="port", rowspan=2)
    d.block("c1", 2, 0, "RTL8188EU stick", ["driver works; joining", "a network not verified;", "a few MB/s"],
            role="port")
    d.block("c2", 2, 1, "Archer TX10UB Nano", ["RTL8851BU, rtw89 from", "Linux 6.18; 10.5 MB/s",
                                               "at a 540 Mbit/s link"], role="port")
    d.block("net", 3, 0, "Network", ["access point,", "computer"], role="host", rowspan=2)
    straight(d, "rk", "usb")
    straight(d, "usb", "c1")
    straight(d, "usb", "c2")
    straight(d, "c1", "net", kind="optional")
    straight(d, "c2", "net")
    return d


def usb_device():
    d = Diagram(5, 4, cell_w=1.16, cell_h=0.5, gap_x=0.25, gap_y=0.14,
                verdict="Works: 14.4 MB/s measured over USBTMC; larger requests should give 27–39 MB/s, no hardware "
                        "change", verdict_kind="good")
    d.block("rk", 0, 0, "RK3399, OOS", ["gadget functions,", "added 24 Nov 2026,", "off by default"], role="soft",
            rowspan=4)
    d.block("port", 1, 0, "Rear USB port", ["device mode,", "USB 2 High-", "Speed: at most", "53.2 MB/s"],
            role="port", rowspan=4)
    rows = [("d1", "USBTMC, as measured", "14.4 MB/s with pyvisa's 20 KiB requests", "data"),
            ("d2", "USBTMC with 1 MiB requests", "about 27–39 MB/s, no change on the scope", "optional"),
            ("d3", "USB network link", "RNDIS or CDC ECM; rate not reported", "optional"),
            ("d4", "Streaming bulk interface", "proposed: about 27–40 MB/s", "optional")]
    for i, (key, title, line, _) in enumerate(rows):
        d.block(key, 2, i, title, [line], role="soft", colspan=2)
    d.block("pc", 4, 0, "Computer", ["VISA or", "network"], role="host", rowspan=4)
    straight(d, "rk", "port")
    for key, _, _, kind in rows:
        straight(d, "port", key, kind=kind)
        straight(d, key, "pc", kind=kind)
    return d


def usb_storage():
    d = Diagram(3, 2, cell_w=1.9, cell_h=0.8, gap_x=0.4, gap_y=0.3,
                verdict="Works with USB sticks: about 35–40 MB/s if the port is USB 2, which is likely",
                verdict_kind="limited")
    d.block("rk", 0, 0, "RK3399, OOS", ["records to", "a storage device"], role="soft", rowspan=2)
    d.block("port", 1, 0, "Front USB-A", ["host port, no speed limit set;", "SuperSpeed routing is not", "documented"],
            role="port", rowspan=2)
    d.block("stick", 2, 0, "USB stick", ["works: about 35–40 MB/s", "on USB 2"], role="memory")
    d.block("ssd", 2, 1, "USB 3 SSD", ["300–400 MB/s only if", "SuperSpeed is routed:", "unlikely"], role="memory")
    straight(d, "rk", "port")
    straight(d, "port", "stick")
    straight(d, "port", "ssd", kind="optional")
    return d


def usb_ethernet():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.8, gap_x=0.3, gap_y=0.3,
                verdict="Proposed: about 30–35 MB/s to a PC through a USB 2 gigabit adapter, with a kernel change",
                verdict_kind="good")
    d.block("drv", 0, 0, "Kernel drivers", ["proposed: r8152 and", "usbnet, both off in", "the OOS kernel"],
            role="soft", rowspan=2)
    d.block("port", 1, 0, "Front USB-A", ["host port"], role="port", rowspan=2)
    d.block("f1", 2, 0, "Gigabit adapter", ["on USB 2: about", "30–35 MB/s, as the", "MHO900 shows"], role="port")
    d.block("f2", 2, 1, "If SuperSpeed", ["gigabit about", "110 MB/s, 2.5 Gbit", "about 280 MB/s;", "unlikely"],
            role="port")
    d.block("pc", 3, 0, "Computer", [], role="host", rowspan=2)
    straight(d, "drv", "port")
    straight(d, "port", "f1")
    straight(d, "port", "f2", kind="optional")
    straight(d, "f1", "pc")
    straight(d, "f2", "pc", kind="optional")
    return d


def gapped_stream():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.84, gap_x=0.25,
                verdict="Possible: a gapped stream at about 65 % duty; gapless output needs own gateware",
                verdict_kind="limited")
    d.block("ch", 0, 0, "Two channels", [r"$R = 2B$ = 40 MSa/s,", "20 MHz limit on"], role="stock")
    d.block("rd", 1, 0, "Stock transfers", ["160 MB/s over", "PCIe; duty", "about 65 %"], role="problem")
    d.block("flt", 2, 0, "Decimation", ["proposed: filter,", "for example to", "5 MSa/s per", "channel"], role="soft")
    d.block("usb", 3, 0, "USB 2 port", ["20 MB/s of a", "40 MB/s link"], role="port")
    d.block("pc", 4, 0, "Computer", ["gapped blocks"], role="host")
    for a, b in (("ch", "rd"), ("rd", "flt"), ("flt", "usb"), ("usb", "pc")):
        d.link(a, b)
    return d


def gapless_stream():
    d = Diagram(6, 1, cell_w=0.98, cell_h=0.84, gap_x=0.2, legend_rows=3,
                verdict="Proposed: a continuous stream of order 800 MB/s leaves USB or Ethernet as the only limit",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("own", 1, 0, "Own image", ["continuous", "stream"], role="own")
    d.block("pcie", 2, 0, "PCIe", ["of order", "800 MB/s"], role="port")
    d.block("rk", 3, 0, "RK3399", ["passes the", "stream on"], role="soft")
    d.block("port", 4, 0, "Port out", ["USB or", "Ethernet: the", "only limit"], role="problem")
    d.block("pc", 5, 0, "Computer", [], role="host")
    for a, b in (("adc", "own"), ("own", "pcie"), ("pcie", "rk"), ("rk", "port"), ("port", "pc")):
        d.link(a, b)
    return d


def hdmi_output():
    d = Diagram(5, 3, cell_w=1.16, cell_h=0.6, gap_x=0.25, gap_y=0.18, legend_rows=1,
                verdict="Untested: possibly the fastest way off a DHO800/900 without new hardware, at 124–372 MB/s",
                verdict_kind="open")
    d.block("data", 0, 0, "Data", ["stock transfers:", "2 × 40 MSa/s,", "160 MB/s; or an", "own stream"],
            role="soft", rowspan=3)
    d.block("rep", 1, 0, "Repacking", ["proposed, on the", "A72 cores; for", "16 bit, 498 MB/s", "of buffer writes"],
            role="soft", rowspan=3)
    d.block("hdmi", 2, 0, "HDMI 1.4", ["VOP-big and", "dw-hdmi;", "1080p60:", "124.4 Mpixel/s"], role="port",
            rowspan=3)
    d.block("j1", 3, 0, "Gray pixels", ["8 bit per pixel,", "124 MB/s"], role="port")
    d.block("j2", 3, 1, "Forced 4:2:2", ["16 bit per pixel,", "248 MB/s"], role="port")
    d.block("j3", 3, 2, "RGB 4:4:4", ["24 bit per pixel,", "372 MB/s"], role="port")
    d.block("cap", 4, 0, "Capture, PC", ["MS2130 stick for", "8 and 16 bit; an", "RGB 4:4:4 device", "for 24 bit"],
            role="host", rowspan=3)
    straight(d, "data", "rep")
    straight(d, "rep", "hdmi")
    for k in ("j1", "j2", "j3"):
        straight(d, "hdmi", k)
        straight(d, k, "cap")
    return d


def capture_devices():
    d = Diagram(4, 6, cell_w=1.45, cell_h=0.45, gap_x=0.3, gap_y=0.12,
                verdict="Untested with the DHO: two Magewell devices carry 24-bit RGB at 1080p60 with room to spare",
                verdict_kind="open")
    d.block("dho", 0, 0, "DHO HDMI", ["1080p60 needs", "248.8 MB/s in", "4:2:2, 373.2 in", "3-byte RGB,",
                                      "497.7 in 4 bytes"], role="port", rowspan=6)
    rows = [("k1", "MS2130 or MS2131 stick, USB 3.0", "YUYV 4:2:2 only: the 16-bit path; about USD 20", "port"),
            ("k2", "MS2130S or MS2131S stick, USB 3.0", "XRGB and NV12; XRGB rate open; about USD 20", "port"),
            ("k3", "USB 3.0 device with RGB24", "limited by USB: RGB24 needs 83 % of the better host", "problem"),
            ("k4", "USB 3.2 Gen 2×2 device", "RGB24 at 1080p60 from a 5 Gbit/s port: room to spare", "port"),
            ("k5", "PCIe Gen2 ×1 card", "about 400 MB/s of DMA: RGB24 takes 93 %", "port"),
            ("k6", "PCIe Gen2 ×4 card", "about 1600 MB/s of DMA: room to spare", "port")]
    for i, (key, title, line, role) in enumerate(rows):
        d.block(key, 1, i, title, [line], role=role, colspan=2)
    d.block("pc", 3, 0, "Computer", ["capture and", "counter test"], role="host", rowspan=6)
    for key, _, _, _ in rows:
        straight(d, "dho", key)
        straight(d, key, "pc")
    return d


def capture_build():
    d = Diagram(4, 4, cell_w=1.4, cell_h=0.62, gap_x=0.3, gap_y=0.14,
                verdict="Possible, but not needed for the rate: building pays only if bought devices fail the counter "
                        "test", verdict_kind="open")
    d.block("dho", 0, 0, "DHO HDMI", ["24-bit RGB at", "1080p60:", "373 MB/s"], role="port", rowspan=4)
    rows = [("l1", "RK3588 board with an HDMI receiver", ["mainline driver: 20–600 MHz, RGB888 as BGR24;",
                                                        "frames in the board's RAM; passthrough unchecked"],
             "host", "data"),
            ("l2", "FPGA board with HDMI input and PCIe", ["NeTV2 with LiteX HDMI2PCIe moves UYVY; RGB",
                                                         "needs a gateware change; availability unchecked"],
             "host", "data"),
            ("lz", "Digilent Zybo Z7", ["HDMI input, but only gigabit Ethernet and USB 2:",
                                       "slower than the MS2130 stick"], "problem", "optional"),
            ("l3", "Receiver chip and USB bridge on an own board", ["FX3: 394.0 MB/s at best, 95 % of RGB24; FX20 fits",
                                                                  "by inference; ADV7611 or IT6801; months of work"],
             "host", "data")]
    for i, (key, title, lines, role, _) in enumerate(rows):
        d.block(key, 1, i, title, lines, role=role, colspan=2)
    d.block("pc", 3, 0, "Computer", [], role="host", rowspan=4)
    for key, _, _, _, kind in rows:
        straight(d, "dho", key, kind=kind)
        straight(d, key, "pc", kind=kind)
    return d


def rk3588_egress():
    d = Diagram(4, 6, cell_w=1.4, cell_h=0.55, gap_x=0.3, gap_y=0.12,
                verdict="Possible: one 2.5GbE port carries the 16-bit variant; 24 bits need 10GbE, endpoint mode or "
                        "recording", verdict_kind="open")
    d.block("rk", 0, 0, "RK3588 board", ["captures RGB24", "as BGR24:", "373 MB/s at", "1080p60; ROCK 5B,",
                                         "Orange Pi 5 Plus", "or NanoPC-T6"], role="host", rowspan=6)
    rows = [("m1", "One 2.5GbE port", ["294 MB/s of TCP, 79 % of RGB24:", "carries the 16-bit variant"], "port",
             "data"),
            ("m1b", "Two 2.5GbE ports", ["about 588 MB/s together;", "not measured"], "port", "optional"),
            ("m2", "10GbE card in the M.2 slot", ["1.22 GB/s measured, 3.3 times RGB24;", "replaces the NVMe drive"],
             "port", "data"),
            ("m3", "USB-C as a USB 3 device", ["RK3399 gadget: 250–300 MB/s;", "probably only the 16-bit variant"],
             "port", "optional"),
            ("m4", "PCIe endpoint mode", ["about 2.1 GB/s of DMA; needs a crossed", "cable, none named for sale"],
             "port", "optional"),
            ("m5", "Recording on an NVMe drive", ["sustained writes above 373 MB/s;", "one hour is 1.34 TB"],
             "memory", "optional")]
    for i, (key, title, lines, role, _) in enumerate(rows):
        d.block(key, 1, i, title, lines, role=role, colspan=2)
    d.block("pc", 3, 0, "Computer", ["processing"], role="host", rowspan=6)
    for key, _, _, _, kind in rows:
        straight(d, "rk", key)
        straight(d, key, "pc", kind=kind)
    return d


def gbe_goal():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.84, gap_x=0.25, gap_y=0.3,
                verdict="Recommended: a 2.5GbE-class goal is enough; the 16-bit variant fills 85 % of such a port",
                verdict_kind="good")
    d.block("ddc", 0, 0, "Own DDC", ["half the payload,", "124 MB/s: 31 MS/s", "complex, a band", "of about 25 MHz"],
            role="own")
    d.block("fb", 0, 1, "Frame buffer", ["16-bit variant,", "data in G and R"], role="soft")
    d.block("hdmi", 1, 0, "DHO HDMI", ["1080p60, 248 MB/s", "of payload; status", "pixels give each", "line's length"],
            role="port", rowspan=2)
    d.block("stick", 2, 0, "MS2130 stick", ["in the computer's", "own USB 3 port;", "about USD 20"], role="port")
    d.block("board", 2, 1, "RK3588 board", ["captures BGR24,", "373.2 MB/s; drops", "the unused byte"],
            role="host")
    d.block("lan", 3, 1, "One 2.5GbE port", ["at most 294 MB/s;", "248.8 MB/s is 85 %"], role="port")
    d.block("pc", 4, 0, "Computer", ["the SDR", "processing"], role="host", rowspan=2)
    straight(d, "ddc", "hdmi", kind="optional")
    straight(d, "fb", "hdmi")
    straight(d, "hdmi", "stick")
    straight(d, "hdmi", "board")
    straight(d, "stick", "pc")
    straight(d, "board", "lan")
    straight(d, "lan", "pc")
    return d


def hsdaoh_hosts():
    d = Diagram(4, 4, cell_w=1.45, cell_h=0.55, gap_x=0.3, gap_y=0.14, legend_rows=1,
                verdict="Works on Linux first; Windows needs an own build, macOS is untested; a Linux relay serves any "
                        "system", verdict_kind="limited")
    d.block("stick", 0, 0, "MS2130 stick", ["USB 3; frames", "from the DHO's", "HDMI port"], role="port", rowspan=4)
    rows = [("o1", "Linux", ["libusb and libuvc from the distribution,", "udev rules"], "data"),
            ("o2", "Windows", ["MSYS2 build against steve-m/libuvc;", "WinUSB, for example by Zadig, inferred"],
             "optional"),
            ("o3", "macOS", ["should build; untested"], "optional"),
            ("o4", "Linux relay box", ["hsdaoh_tcp on port 1234, over 2.5GbE", "to a computer on any system"], "data")]
    for i, (key, title, lines, _) in enumerate(rows):
        d.block(key, 1, i, title, lines, role="host", colspan=2)
    d.block("pc", 3, 0, "Processing", ["computer"], role="host", rowspan=4)
    for key, _, _, kind in rows:
        straight(d, "stick", key, kind=kind)
        straight(d, key, "pc", kind=kind)
    return d


def dho1000_ports():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.62, gap_x=0.3, gap_y=0.18,
                verdict="Untested: inferred from the data sheet; nothing of this has been measured on a DHO1000",
                verdict_kind="open")
    d.block("dho", 0, 0, "DHO1000", ["RK3399 with the", "FPGA on PCIe;", "ports from the", "data sheet"],
            role="stock", rowspan=3)
    d.block("p1", 1, 0, "Rear USB 3.0 device port", ["500 MB/s raw, device side unmeasured;",
                                                     "at 300 MB/s: 75 MS/s complex, a band of about 60 MHz"],
            role="port", colspan=2)
    d.block("p2", 1, 1, "Gigabit Ethernet", ["117.7 MB/s of TCP payload:", "29 MS/s complex"], role="port",
            colspan=2)
    d.block("p3", 1, 2, "10 MHz reference input", ["the sample clock follows", "a laboratory reference"],
            role="port", colspan=2)
    d.block("pc", 3, 0, "Computer", [], role="host", rowspan=2)
    d.block("ref", 3, 2, "Laboratory", ["10 MHz reference"], role="signal")
    straight(d, "dho", "p1")
    straight(d, "dho", "p2")
    straight(d, "p1", "pc")
    straight(d, "p2", "pc")
    d.link("ref", "p3", sa="l", sb="r", kind="control")
    p3, dh = d.blocks["p3"], d.blocks["dho"]
    d.link("p3", "dho", sa="l", sb="r", fb=(p3.y + p3.h / 2 - dh.y) / dh.h, kind="control")
    return d


# == end of designs ==

DIAGRAMS = {
    "mn_2_1_a": oos_platform,
    "mn_2_2_a": stock_chain,
    "mn_2_3_a": record_stop_read,
    "mn_2_3_b": divider_no_filter,
    "mn_2_3_c": software_hires,
    "mn_2_3_e": roll_mode,
    "mn_2_3_f": segment_stamps,
    "mn_3_1_a": oos_bode,
    "mn_3_1_b": bode_usbtmc,
    "mn_3_3_a": free_sweep,
    "mn_3_4_a": proper_fra,
    "mn_3_5_a": stock_bode,
    "mn_3_6_a": fra_external_long,
    "mn_3_6_b": fra_coherent_stepped,
    "mn_3_6_c": fra_multisine_table,
    "mn_3_6_d": fra_demod_bank,
    "mn_4_a": iq_unit_internal,
    "mn_4_b": iq_unit_external,
    "mn_4_1_a": iq_chained_windows,
    "mn_5_1_a": software_lockin,
    "mn_5_1_b": software_lockin_generator,
    "mn_5_1_c": software_lockin_stamps,
    "mn_5_1_d": software_lockin_stream,
    "mn_5_3_a": own_ddc,
    "mn_5_3_b": maintainer_images,
    "mn_5_3_c": boot_switch,
    "mn_5_3_d": jtag_load,
    "mn_5_3_e": own_boot_image,
    "mn_5_3_f": partial_reconfig,
    "mn_5_3_g": mho_file_load,
    "mn_5_3_j": pin_map_routes,
    "mn_5_3_k": lane_protocol_ila,
    "mn_5_4_a": stock_generator,
    "mn_5_4_b": slow_output,
    "mn_5_4_c": soft_oscillator,
    "mn_5_4_d": table_refill,
    "mn_5_4_e": fast_output,
    "mn_5_5_a": dac_stream,
    "mn_5_5_b": dac_preload,
    "mn_5_5_c": dac_outside,
    "mn_5_6_ab": toolchains_dho,
    "mn_5_6_d": mho_read_stock,
    "mn_5_6_e": mho_open_build,
    "mn_5_7_a": ethernet,
    "mn_5_7_b": ethernet_stream,
    "mn_5_7_c": wifi,
    "mn_5_7_d": usb_device,
    "mn_5_7_e": usb_storage,
    "mn_5_7_f": usb_ethernet,
    "mn_5_7_h": gapped_stream,
    "mn_5_7_i": gapless_stream,
    "mn_5_7_j": hdmi_output,
    "mn_5_7_k": capture_devices,
    "mn_5_7_l": capture_build,
    "mn_5_7_m": rk3588_egress,
    "mn_5_7_n": gbe_goal,
    "mn_5_7_o": hsdaoh_hosts,
    "mn_5_7_p": dho1000_ports,
    # == end of entries ==
}


def main(names=None, preview_dir=None):
    failed = []
    if preview_dir:
        Path(preview_dir).mkdir(parents=True, exist_ok=True)
    for name, fn in DIAGRAMS.items():
        if names and name not in names:
            continue
        print(name)
        d = fn()
        if d.width > MAX_WIDTH + 1e-9:
            failed.append(f"{name}: {d.width:.2f} in wide")
            continue
        room = legend_fit(d)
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
