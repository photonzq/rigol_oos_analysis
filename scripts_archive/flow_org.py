"""Flow diagrams of Own_images_organisation_plan.md: how the own FPGA images for the non-scope functions would be
organised, one figure per design considered.

Designs: one image per feature on the mainline platform (chosen); several modes in one image; partial
reconfiguration; our features patched into a copy of the mainline image (rejected); one feature core in two builds;
the stream to the host; capture into the DHO900's processing-system DDR3 or into the acquisition chip; the analog
outputs; the clock domains; packets and one parser; the ADC clipping warning; the host side; equalization in the platform, in each feature's
filters or on the host; the order of work. Drawn with flow_style.py in its "labelled" preset: the arrows carry the
interfaces of flow_interfaces.py (word format, rate). Every figure passes its layout check before it is saved.

Usage: python flow_org.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flow_interfaces as I  # noqa: E402
from flow_style import PRESETS, Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"
MAX_WIDTH = 7.2


def grid(cols, rows, verdict, kind, **kw):
    p = dict(PRESETS["labelled"])
    p.update(kw)
    return Diagram(cols, rows, verdict=verdict, verdict_kind=kind, **p)


def _mid(d, key, axis):
    b = d.blocks[key]
    return b.x + b.w / 2 if axis == "x" else b.y + b.h / 2


def _fy(d, key, y):
    """Fraction along a block's left or right side at height y."""
    b = d.blocks[key]
    return (y - b.y) / b.h


# -- the ways to organise the images ---------------------------------------------------------------------------------
def per_feature():
    d = grid(4, 4, "Chosen: one image per feature on the mainline platform; our blocks are written once; a switch "
                   "takes 5–15 s", "good")
    d.block("dacs", 2, 0, "DAC stage", ["and AUX OUT's", "modulator"], role="own")
    d.block("dac", 3, 0, "AD9744 DAC", ["S models"], role="port")
    d.block("adc", 0, 1, "ADC", ["RT8847IQ,", "12 bit"], role="stock")
    d.block("cap", 1, 1, "ADC capture", ["lane alignment,", "equalization"], role="mainline")
    d.block("feat", 2, 1, "Feature core", ["one per image"], role="own")
    d.block("fmt", 3, 1, "Stream formatter", ["numbered", "packets"], role="own")
    d.block("prev", 1, 2, "Preview scope", ["or the analyser's", "input snapshot"], role="own")
    d.block("dma", 3, 2, "PCIe DMA", ["card to host,", "host to card"], role="mainline")
    d.block("rk", 3, 3, "RK3399, OOS", ["loads the image", "for each mode"], role="soft")
    d.iface("adc", "cap", I.LANES)
    d.iface("cap", "feat", I.SAMPLES)
    d.iface("feat", "fmt", I.WORDS)
    d.iface("feat", "dacs", I.FEATURE_OUT, sa="t", sb="b")
    d.iface("dacs", "dac", I.DAC)
    d.link("cap", "prev", sa="b", sb="t")
    d.link("prev", "dma", label="records\nas packets")
    d.iface("fmt", "dma", I.PACKETS, sa="b", sb="t", label_side="left")
    d.iface("dma", "rk", I.PCIE_X4, sa="b", sb="t", label_side="left")
    return d


def modes():
    d = grid(4, 3, "Limited: modes switch at once, but beside the scope part only two demodulators and a PID servo fit",
             "limited")
    d.block("adc", 0, 0, "ADC", ["RT8847IQ,", "12 bit"], role="stock")
    d.block("lim", 0, 1, "XC7Z015", ["46,200 LUTs:", "two demodulators", "and PID 79 %,", "four 92 %"],
            role="problem", rowspan=2)
    d.block("cap", 1, 0, "ADC capture", ["lane alignment,", "equalization"], role="mainline", rowspan=3)
    d.block("scope", 2, 0, "Scope part", ["trigger, DDR3", "record, read path"], role="mainline")
    d.block("dem", 2, 1, "Demodulators", ["2 or 4; 3,300", "LUTs each"], role="own")
    d.block("sa", 2, 2, "RTSA", ["map of 256 × 128", "or 512 × 256"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["shared; OOS", "switches modes", "by a register", "write"], role="mainline",
            rowspan=3)
    d.iface("adc", "cap", I.LANES, fb=_fy(d, "cap", _mid(d, "adc", "y")))
    for r, k in enumerate(("scope", "dem", "sa")):
        y = _mid(d, k, "y")
        if r == 0:
            d.iface("cap", k, I.SAMPLES, fa=_fy(d, "cap", y))
        else:
            d.link("cap", k, fa=_fy(d, "cap", y))
        d.link(k, "dma", fb=_fy(d, "dma", y))
    return d


def partial():
    d = grid(4, 2, "Open: a feature is swapped without dropping the PCIe link or a cold boot; nobody has tried it on "
                   "these scopes", "open")
    d.block("cap", 0, 0, "ADC capture", ["static region"], role="mainline")
    d.block("feat", 1, 0, "Feature core", ["reconfigurable", "region, swapped", "alone"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["static region"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["static region;", "the link stays up"], role="mainline")
    d.block("pimg", 1, 1, "Partial images", ["one per feature,", "from the RK3399"], role="soft")
    d.block("fp", 2, 1, "Floorplan", ["regions fixed", "before any", "feature is built"], role="problem")
    d.iface("cap", "feat", I.SAMPLES)
    d.iface("feat", "fmt", I.WORDS)
    d.iface("fmt", "dma", I.PACKETS)
    d.link("pimg", "feat", sa="t", sb="b", kind="control", label="swap")
    return d


def fork():
    d = grid(4, 2, "Rejected: every upstream change would be merged by hand into code that has diverged", "bad",
             legend_rows=3)
    d.block("up", 0, 0, "Mainline image", ["upstream,", "changes often"], role="mainline")
    d.block("copy", 1, 0, "Our copy", ["scope part with", "our features", "patched in"], role="own")
    d.block("img", 2, 0, "Images", ["one per", "feature"], role="own")
    d.block("rk", 3, 0, "RK3399, OOS", ["loads them"], role="soft")
    d.block("chg", 0, 1, "Upstream change", ["fix or new", "function"], role="mainline")
    d.block("mrg", 1, 1, "Merge by hand", ["into code that", "has diverged"], role="problem")
    d.link("up", "copy", label="copied\nonce")
    d.link("copy", "img")
    d.link("img", "rk")
    d.link("up", "chg", sa="b", sb="t", kind="control")
    d.link("chg", "mrg", label="every\nrelease")
    d.link("mrg", "copy", sa="t", sb="b", kind="feedback")
    return d


def two_builds():
    d = grid(4, 2, "Chosen with it: one feature core, built beside the scope where it fits or into a dedicated image",
             "good")
    d.block("ba", 0, 0, "Mainline scope image", ["capture, trigger, DDR3 record,", "read path, DMA"],
            role="mainline", colspan=2)
    d.block("bb", 0, 1, "Platform and our shell", ["mainline capture and DMA;", "our preview and formatter"],
            role="own", colspan=2)
    d.block("feat", 2, 0, "Feature core", ["one code base,", "the same", "interfaces"], role="own", rowspan=2)
    d.block("ia", 3, 0, "Build A", ["beside the scope:", "tagger T1 77 %,", "digitizer S2 76 %"], role="own")
    d.block("ib", 3, 1, "Build B", ["dedicated: tagger", "D2 60 %,", "lock-in L1 69 %"], role="own")
    lab = "8 × 12 bit in\n64-bit out"
    for r, (src, dst) in enumerate((("ba", "ia"), ("bb", "ib"))):
        y = _mid(d, src, "y")
        d.link(src, "feat", fb=_fy(d, "feat", y), label=lab, both=True)
        d.link("feat", dst, fa=_fy(d, "feat", y))
    return d


# -- the paths every image uses --------------------------------------------------------------------------------------
def stream():
    d = grid(4, 3, "Adopted: one path from the ADC to the RK3399's RAM in every image; only the feature core differs",
             "good")
    d.block("adc", 0, 0, "ADC", ["RT8847IQ,", "12 bit"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["lane alignment,", "equalization"], role="mainline")
    d.block("feat", 2, 0, "Feature core", ["one per image"], role="own")
    d.block("fmt", 3, 0, "Stream formatter", ["arbiter, header,", "elastic FIFO"], role="own")
    d.block("prev", 2, 1, "Preview scope", ["edge trigger,", "16 k samples"], role="own")
    d.block("rk", 1, 2, "RK3399, OOS", ["ring of 1 GiB,", "one parser"], role="soft")
    d.block("dma", 2, 2, "PCIe DMA", ["XDMA,", "14,318 LUTs"], role="mainline")
    d.iface("adc", "cap", I.LANES)
    d.iface("cap", "feat", I.SAMPLES)
    d.iface("feat", "fmt", I.WORDS)
    c = d.blocks["cap"]
    p = d.blocks["prev"]
    d.link("cap", "prev", sa="b", sb="l", via=[(c.x + c.w / 2, p.y + p.h / 2)])
    f = d.blocks["fmt"]
    d.link("prev", "fmt", sa="r", sb="b", fb=0.3, label="records", label_at=0,
           via=[(f.x + 0.3 * f.w, p.y + p.h / 2)])
    m = d.blocks["dma"]
    d.iface("fmt", "dma", I.PACKETS, sa="b", sb="r", fa=0.7, label_at=1,
            via=[(f.x + 0.7 * f.w, m.y + m.h / 2)])
    d.iface("dma", "rk", I.PCIE_X4, sa="l", sb="r")
    return d


def ddr_ps():
    d = grid(4, 2, "Preferred on the DHO900: 512 MiB written at 2.5 GB/s; the cost of the AXI paths is not estimated",
             "good")
    d.block("fmt", 0, 0, "Stream formatter", ["packets, as", "to the host"], role="own")
    d.block("axi", 1, 0, "AXI HP paths", ["write and read;", "no controller", "in the fabric"], role="mainline")
    d.block("ddr", 2, 0, "PS DDR3 pair", ["DHO900 only,", "512 MiB"], role="memory")
    d.block("dma", 1, 1, "PCIe DMA", ["reads the capture", "out afterwards"], role="mainline")
    d.block("rk", 2, 1, "RK3399, OOS", ["one parser"], role="soft")
    d.iface("fmt", "axi", I.PACKETS)
    d.iface("axi", "ddr", I.AXI_HP, both=True)
    d.link("axi", "dma", sa="b", sb="t")
    d.iface("dma", "rk", I.PCIE_X4)
    return d


def ddr_x16():
    d = grid(4, 2, "Limited: works on every model, for a 4,564-LUT controller; 256 MiB for certain, and the scope owns "
                   "the chip", "limited")
    d.block("fmt", 0, 0, "Stream formatter", ["packets, as", "to the host"], role="own")
    d.block("ctl", 1, 0, "×16 controller", ["4,564 LUTs, a", "user report;", "logic 450 LUTs"], role="mainline")
    d.block("ddr", 2, 0, "Acquisition DDR3", ["every model;", "256 MiB, 512 if", "A14 is wired"], role="memory")
    d.block("dma", 1, 1, "PCIe DMA", ["reads the capture", "out afterwards"], role="mainline")
    d.block("rk", 2, 1, "RK3399, OOS", ["one parser"], role="soft")
    d.iface("fmt", "ctl", I.PACKETS)
    d.iface("ctl", "ddr", I.X16, both=True)
    d.link("ctl", "dma", sa="b", sb="t")
    d.iface("dma", "rk", I.PCIE_X4)
    return d


def outputs():
    d = grid(4, 2, "Adopted from the DDC plan: one DAC stage per image, fed by the feature or by a host stream, and "
                   "AUX OUT", "good")
    d.block("feat", 0, 0, "Feature core", ["X, Y, R or an IF;", "a digitizer stream"], role="own")
    d.block("dacs", 1, 0, "DAC stage", ["8 sources, a", "CORDIC, the DDS"], role="own")
    d.block("dac", 2, 0, "AD9744 DAC", ["S models only"], role="port")
    d.block("afg", 3, 0, "AFG OUT", ["flat to 25 MHz"], role="port")
    d.block("ent", 0, 1, "Stream entry", ["32 KiB FIFO,", "timed start"], role="own")
    d.block("aux", 2, 1, "AUX modulator", ["second order,", "100 LUTs"], role="own")
    d.block("auxo", 3, 1, "AUX OUT", ["RC filter", "outside"], role="port")
    d.iface("feat", "dacs", I.FEATURE_OUT)
    d.iface("dacs", "dac", I.DAC)
    d.link("dac", "afg")
    s = d.blocks["dacs"]
    e = d.blocks["ent"]
    d.iface("ent", "dacs", I.H2C, sa="r", sb="b", fb=0.3, label_at=0, via=[(s.x + 0.3 * s.w, e.y + e.h / 2)])
    d.link("dacs", "aux", sa="b", sb="l", fa=0.8, via=[(s.x + 0.8 * s.w, e.y + e.h / 2)])
    d.iface("aux", "auxo", I.AUX)
    return d


def clocks():
    d = grid(4, 3, "Open: the plans run everything on 156.25 MHz; the DMA's and the PS ports' clocks are not stated",
             "open", gap_x=0.80, gap_y=0.62)
    d.block("cap", 0, 0, "ADC capture", ["1.25 GSa/s from", "the LMX2582"], role="mainline")
    d.block("feat", 0, 1, "Feature core", ["formatter,", "preview scope"], role="own")
    d.block("dacs", 0, 2, "DAC stage", ["and AUX OUT"], role="own")
    d.block("axc", 1, 0, "AXI crossing", ["into the PS", "clock"], role="own")
    d.block("c2h", 1, 1, "Crossing FIFO", ["card to host"], role="own")
    d.block("h2c", 1, 2, "Crossing FIFO", ["host to card,", "4,096 × 64 bit"], role="own")
    d.block("ddr", 2, 0, "PS DDR3", ["DHO900"], role="memory")
    d.block("dma", 2, 1, "PCIe DMA", ["user clock", "not stated"], role="mainline", rowspan=2)
    d.block("rk", 3, 1, "RK3399, OOS", [], role="soft", rowspan=2)
    d.iface("cap", "feat", I.SAMPLES, sa="b", sb="t")
    d.link("feat", "c2h", label="64-bit\n156.25 MHz")
    d.link("c2h", "dma", fb=_fy(d, "dma", _mid(d, "c2h", "y")), label="64-bit\nuser clock")
    d.link("dma", "h2c", sa="l", sb="r", fa=_fy(d, "dma", _mid(d, "h2c", "y")), label="64-bit\nuser clock")
    d.link("h2c", "dacs", sa="l", sb="r", label="16 bit\n156.25 MHz")
    f = d.blocks["feat"]
    a = d.blocks["axc"]
    d.link("feat", "axc", sa="r", sb="l", fa=0.85, via=[(f.x + f.w + 0.20, f.y + 0.85 * f.h),
                                                         (f.x + f.w + 0.20, a.y + a.h / 2)])
    d.iface("axc", "ddr", I.AXI_HP)
    d.iface("dma", "rk", I.PCIE_X4)
    d.domain(["cap", "feat", "dacs"], "156.25 MHz", label_pos="bottom")
    return d


def packets():
    d = grid(4, 3, "Adopted: every image sends numbered packets that name their source, so one parser reads them all",
             "good", legend_ncol=2)
    d.block("feat", 0, 0, "Feature words", ["I/Q, tags, map", "or digitizer"], role="own")
    d.block("prev", 0, 1, "Preview records", ["or the analyser's", "snapshot"], role="own")
    d.block("hb", 0, 2, "Status", ["counts, losses,", "heartbeats"], role="own")
    d.block("fmt", 1, 0, "Formatter", ["header: source,", "sequence, first", "sample, losses,", "length"],
            role="own", rowspan=3)
    d.block("dma", 2, 0, "PCIe DMA", ["into the", "RK3399's ring"], role="mainline", rowspan=3)
    d.block("par", 3, 0, "One parser", ["per packet type:", "pages, servers,", "files"], role="soft", rowspan=3)
    labels = (I.WORDS.label(), "records\non request", "status\ne.g. each ms")
    for r, k in enumerate(("feat", "prev", "hb")):
        d.link(k, "fmt", fb=_fy(d, "fmt", _mid(d, k, "y")), label=labels[r])
    d.iface("fmt", "dma", I.PACKETS)
    d.iface("dma", "par", I.PCIE_X4)
    return d


def clip():
    d = grid(4, 2, "Proposed: every image checks every sample near full scale, before any processing, and warns per "
                   "channel", "good", legend_ncol=2)
    d.block("adc", 0, 0, "ADC capture", ["lanes aligned,", "offsets corrected"], role="mainline")
    d.block("mon", 1, 0, "Clip monitor", ["each lane against", "two thresholds;", "peaks, counts"], role="own")
    d.block("feat", 2, 0, "Feature core", ["reads clip bits", "if needed; adds", "saturation flags"], role="own")
    d.block("fmt", 3, 0, "Stream formatter", ["header flags:", "clip bits per", "channel"], role="own")
    d.block("reg", 1, 1, "Monitor registers", ["sticky flags,", "counters, peaks;", "read and cleared"],
            role="own")
    d.block("warn", 2, 1, "OOS warning", ["per channel: clip,", "count, headroom;", "held for a second"],
            role="soft")
    d.block("out", 3, 1, "DMA, records", ["files, TCP and", "HDMI frames keep", "the clip bits"], role="port")
    d.iface("adc", "mon", I.SAMPLES)
    d.iface("mon", "feat", I.SAMPLES)
    d.link("mon", "feat", fa=0.2, fb=0.2, kind="control", label="clip bits\nper lane", label_side="below")
    d.iface("feat", "fmt", I.WORDS)
    d.link("mon", "reg", sa="b", sb="t", label="flags, counts,\npeaks", label_side="left")
    d.iface("reg", "warn", I.REGS)
    d.iface("fmt", "out", I.PACKETS, sa="b", sb="t", fa=0.85, fb=0.85, label_side="left")
    yg = d.blocks["mon"].y - d.gy / 2
    d.link("mon", "fmt", sa="b", sb="b", fa=0.85, fb=0.12, kind="control", label="clip bits",
           via=[(d.blocks["mon"].x + 0.85 * d.blocks["mon"].w, yg), (d.blocks["fmt"].x + 0.12 * d.blocks["fmt"].w, yg)])
    return d


def host():
    d = grid(4, 3, "Adopted: OOS loads one image per mode; one ring and one parser serve every image", "good")
    d.block("load", 0, 0, "Image loader", ["JTAG now; a", "flash slot, or a", "file on the MHO"], role="soft")
    d.block("drv", 1, 0, "Driver reload", ["unbind, load,", "rebind: 5–15 s"], role="soft")
    d.block("ring", 2, 0, "DMA ring", ["1 GiB, chained", "descriptors"], role="memory")
    d.block("par", 3, 0, "Packet parser", ["one for", "every image"], role="soft")
    d.block("out", 2, 1, "Outputs", ["TCP beside SCPI,", "USB bulk, files"], role="port")
    d.block("mod", 3, 1, "Feature module", ["settings, display,", "loss accounting"], role="soft")
    d.block("reg", 3, 2, "FPGA registers", ["written 60–70 µs", "apart"], role="own")
    d.link("load", "drv", kind="control")
    d.link("drv", "ring", kind="control")
    d.link("ring", "par")
    d.link("par", "mod", sa="b", sb="t")
    d.link("mod", "out", sa="l", sb="r", label="streams")
    d.iface("mod", "reg", I.REGS, sa="b", sb="t", label_side="left")
    return d


# -- where the equalization sits -------------------------------------------------------------------------------------
def eq_platform():
    d = grid(4, 2, "Open: one correction for the scope and every feature, if mainline builds it; its cost at eight "
                   "samples per clock is not known", "open")
    d.block("adc", 0, 0, "ADC", ["RT8847IQ,", "12 bit"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["core offsets", "corrected"], role="mainline")
    d.block("eq", 2, 0, "Equalizer", ["full-rate FIR", "on all samples"], role="mainline")
    d.block("use", 3, 0, "Every user", ["the scope and", "each feature"], role="own")
    d.block("st", 2, 1, "Stock FIR", ["16 taps in", "4 branches;", "place unknown"], role="problem")
    d.iface("adc", "cap", I.LANES)
    d.iface("cap", "eq", I.SAMPLES)
    d.iface("eq", "use", I.SAMPLES)
    return d


def eq_feature():
    d = grid(4, 2, "Planned: the analog response goes into each chain's compensation filter, with no block of its own",
             "good")
    d.block("cap", 0, 0, "ADC capture", ["core offsets", "corrected"], role="mainline")
    d.block("dec", 1, 0, "Decimation", ["NCO, CIC"], role="own")
    d.block("comp", 2, 0, "Compensation", ["droop and the", "analog response", "in its coefficients"], role="own")
    d.block("out", 3, 0, "Output", ["stream, DAC", "or AUX OUT"], role="own")
    d.block("tab", 2, 1, "Response table", ["measured on our", "own unit"], role="soft")
    d.iface("cap", "dec", I.SAMPLES)
    d.link("dec", "comp", label="far fewer\nsamples")
    d.link("comp", "out")
    d.link("tab", "comp", sa="t", sb="b", kind="control", label="coefficients")
    return d


def eq_host():
    d = grid(4, 2, "Limited: fits streams that end on a computer, not outputs or decisions made in the FPGA",
             "limited")
    d.block("cap", 0, 0, "ADC capture", ["core offsets", "corrected"], role="mainline")
    d.block("feat", 1, 0, "Feature core", ["uncorrected", "response"], role="own")
    d.block("dma", 2, 0, "PCIe DMA", ["then Ethernet", "or USB"], role="mainline")
    d.block("sw", 3, 0, "Host software", ["corrects with a", "fixed curve"], role="host")
    d.block("no", 1, 1, "Not for", ["DAC, AUX OUT,", "triggers or", "tag thresholds"], role="problem")
    d.iface("cap", "feat", I.SAMPLES)
    d.iface("feat", "dma", I.WORDS)
    d.link("dma", "sw")
    d.link("feat", "no", sa="b", sb="t", kind="optional")
    return d


# -- the order of the work -------------------------------------------------------------------------------------------
def order():
    d = grid(4, 2, "Now: models, interfaces, cores alone and the host parser; the images wait for the mainline image",
             "good")
    d.block("mod", 0, 0, "Bit-true models", ["NumPy, on stock", "recordings"], role="host")
    d.block("spec", 1, 0, "Interfaces", ["streams, packets,", "registers"], role="own")
    d.block("core", 2, 0, "Cores alone", ["simulated against", "the models"], role="own")
    d.block("par", 3, 0, "Host parser", ["tested on", "recorded packets"], role="soft")
    d.block("ml", 0, 1, "Mainline image", ["public: capture,", "equalization,", "DMA, DDR"], role="mainline")
    d.block("first", 1, 1, "First image", ["digitizer on", "the shell"], role="own")
    d.block("feats", 2, 1, "Feature images", ["one by one, with", "their checks"], role="own")
    d.block("oos", 3, 1, "OOS pages", ["and servers"], role="soft")
    for a, b in (("mod", "spec"), ("spec", "core"), ("core", "par"), ("ml", "first"), ("first", "feats"),
                 ("feats", "oos")):
        d.link(a, b)
    d.link("core", "feats", sa="b", sb="t", label="cores")
    d.link("par", "oos", sa="b", sb="t", label="parser")
    return d


DIAGRAMS = {
    "org_per_feature": per_feature,
    "org_modes": modes,
    "org_partial": partial,
    "org_fork": fork,
    "org_two_builds": two_builds,
    "org_stream": stream,
    "org_ddr_ps": ddr_ps,
    "org_ddr_x16": ddr_x16,
    "org_outputs": outputs,
    "org_clocks": clocks,
    "org_packets": packets,
    "org_clip": clip,
    "org_host": host,
    "org_eq_platform": eq_platform,
    "org_eq_feature": eq_feature,
    "org_eq_host": eq_host,
    "org_order": order,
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
