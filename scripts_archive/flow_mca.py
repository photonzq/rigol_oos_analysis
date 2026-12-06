"""Flow diagrams of the designs in MCA_implementation_plan.md, one figure each: the fronts F1-F6 of its Section 5 (a
one-clock boxcar and a second boxcar on the slow path, chosen; a FIR filter with downsampling and no front, rejected;
MCPHA's CIC and FIR, limited; a boxcar to the Red Pitaya's rates, rejected), noise records of the terminated input
without a pulser, MCPHA's chain ported (limited), the pole-zero corrected trapezoid (chosen), list mode with
histograms on the host (chosen beside it), a test pulser in an own image, clipped pulses kept out of the histogram,
the previews P1-P4 for scale and offset (the basic preview scope, the spectrum analyser's raw snapshot and no preview,
limited; a pulse snapshot stopped by the MCA's trigger, chosen), the persistence designs V1-V5 (a snapshot armed per
waveform, limited; a streaming snapshot into OOS's phosphor maps and oos-gpu, chosen; a hit map in the FPGA, limited;
deposits on the GPU, open; the stock frames into OOS's maps for Step 0), the autorange A1-A3 (on the host, chosen;
during the run and in gateware, rejected), Step 0 as a software MCA on the stock FPGA's hardware frames, the stock generator as
a Step 0 pulser, 16k-bin histograms in block RAM (limited), the MCA beside the scope part, and the MCA with the time
tagger; and, in the labelled layout with what each connection carries on its arrow, Section 11's pulse-shape
methods (a template filter at every sample, rejected; snippets to the host, limited; a triggered dot-product engine,
chosen; a noise-weighted energy filter, open; the rise time of the integrated pulse, open), Section 12's XRF
inputs (straight in, limited; AC coupled, rejected; behind a prefilter, chosen), the prefilter's designs (a
passive network on the BNC, chosen; a board with gain, open; a DC-coupled servo, limited; a transformer,
rejected) and the one-channel XRF image, with its rise-time discrimination and rise histograms in OOS (chosen)
and a rise histogram in the gateware (rejected), and Section 13's single-channel analysers (in the FPGA,
chosen; on the host, limited; the shaped pulse on an analog output, open). Drawn with flow_style.py; every figure passes
its layout check before it is saved.

Usage: python flow_mca.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flow_interfaces as I  # noqa: E402
from flow_style import PRESETS, Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"

CELL = dict(cell_w=1.16, cell_h=0.70, gap_x=0.30, gap_y=0.46)


def design_a():
    d = Diagram(5, 2, **CELL,
                verdict="Limited: built for shaped pulses; on preamplifier tails its line widens with the rate "
                        "(0.9 % at 1 k/s, 6 % at 30 k/s in the model)",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("front", 1, 0, "Front", ["one sample per", "clock and channel"], role="own")
    d.block("cic", 2, 0, "CIC", ["6 stages,", "rate 4 to 8192"], role="own")
    d.block("fir", 3, 0, "FIR", ["33 taps,", "Blackman-Harris"], role="own")
    d.block("pha", 4, 0, "Pulse heights", ["last minimum,", "next maximum;", "no pole-zero"], role="problem")
    d.block("tmr", 2, 1, "Timer", ["64 bit, preset;", "validator"], role="own")
    d.block("hst", 4, 1, "Histogram", ["4096 × 32 bit,", "block RAM"], role="memory")
    d.block("host", 3, 1, "Host", ["reads the", "histogram"], role="soft")
    for a, b in (("adc", "front"), ("front", "cic"), ("cic", "fir"), ("fir", "pha")):
        d.link(a, b)
    d.link("pha", "hst", sa="b", sb="t")
    d.link("hst", "host", sa="l", sb="r")
    d.link("tmr", "host", kind="control", sa="r", sb="l")
    return d


def clipped():
    d = Diagram(5, 2, **CELL,
                verdict="Proposed: a pulse with a clipped sample in its shaping span is counted and flagged, and kept "
                        "out of the histogram",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("mon", 1, 0, "Clip monitor", ["one bit per", "clock and channel"], role="own")
    d.block("tmr", 2, 0, "Window timer", ["reloaded with the", "span on each", "clipped clock"], role="own")
    d.block("smp", 3, 0, "Flat top", ["pulse sampled;", "clipped if the", "timer runs"], role="own")
    d.block("hst", 4, 0, "Histogram", ["clean pulses", "only"], role="memory")
    d.block("cnt", 3, 1, "Clipped pulses", ["counter per channel;", "list-mode flag"], role="own")
    d.block("host", 2, 1, "OOS", ["clipped fraction", "beside the", "live time"], role="soft")
    d.link("adc", "mon")
    d.link("mon", "tmr", kind="control")
    d.link("tmr", "smp", kind="control")
    d.link("smp", "hst", label="clean")
    d.link("smp", "cnt", sa="b", sb="t", label="clipped", label_side="left")
    d.link("cnt", "host", sa="l", sb="r")
    return d


def design_b():
    d = Diagram(5, 2, **CELL,
                verdict="Chosen: the line stays at the noise floor up to 30 k/s in the model; 1,550 LUTs, 2 DSP "
                        "slices and 7 BRAM36 per channel",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("front", 1, 0, "Front", ["one sample per", "clock and channel"], role="own")
    d.block("pz", 2, 0, "Pole-zero", [r"$u = x - b\,x[n-1]$,", "summed to a step"], role="own")
    d.block("trap", 3, 0, "Trapezoid", ["second running sum,", "moving sums,", "delays in BRAM"], role="own")
    d.block("smp", 4, 0, "Flat top", ["sample, baseline", "restorer"], role="own")
    d.block("fast", 1, 1, "Fast filter", ["short trapezoid", "in delay lines"], role="own")
    d.block("trg", 2, 1, "Trigger", ["pile-up inspector,", "live time"], role="own")
    d.block("out", 4, 1, "Outputs", ["4k histogram,", "list-mode record"], role="memory")
    for a, b in (("adc", "front"), ("front", "pz"), ("pz", "trap"), ("trap", "smp")):
        d.link(a, b)
    d.link("front", "fast", sa="b", sb="t")
    d.link("fast", "trg")
    trg, smp = d.blocks["trg"], d.blocks["smp"]
    y_mid = (d.blocks["trap"].y + d.blocks["fast"].y + d.blocks["fast"].h) / 2
    d.link("trg", "smp", sa="t", sb="b", fb=0.25, kind="control",
           via=[(trg.x + trg.w / 2, y_mid), (smp.x + 0.25 * smp.w, y_mid)])
    d.link("smp", "out", sa="b", sb="t", fa=0.75, fb=0.75)
    return d


def list_mode():
    d = Diagram(5, 1, **CELL, legend_rows=2, legend_ncol=2,
                verdict="Chosen beside B: 8 bytes per event, 8 MB/s at a million events per second, histograms of any "
                        "size on the host",
                verdict_kind="good")
    d.block("ch", 0, 0, "MCA channels", ["design B,", "up to four"], role="own")
    d.block("rec", 1, 0, "Records", ["64 bit: time,", "height, flags"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["packets with", "header"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["to the", "RK3399"], role="mainline")
    d.block("host", 4, 0, "RK3399 or PC", ["histograms, gates,", "coincidences"], role="soft")
    for a, b in (("ch", "rec"), ("rec", "fmt"), ("fmt", "dma"), ("dma", "host")):
        d.link(a, b)
    return d


def pulser():
    d = Diagram(5, 2, **CELL,
                verdict="Fits: 400 LUTs, 2 DSP slices and 4 BRAM36, after MCPHA's generator; any spectrum with "
                        "Poisson timing",
                verdict_kind="good")
    d.block("lfsr", 0, 0, "Intervals", ["LFSR and", "exponential table"], role="own")
    d.block("cnt", 1, 0, "Interval counter", ["32 bit"], role="own")
    d.block("imp", 2, 0, "Impulse", ["one clock,", "drawn height"], role="own")
    d.block("iir", 3, 0, "Two IIRs", ["rise and", "decay"], role="own")
    d.block("dac", 4, 0, "DAC stage", ["AD9744,", "S models"], role="port")
    d.block("amp", 2, 1, "Height table", ["4096 entries,", "any spectrum"], role="memory")
    d.block("ch1", 4, 1, "CH1", ["through 50 Ω", "for a test"], role="signal")
    for a, b in (("lfsr", "cnt"), ("cnt", "imp"), ("imp", "iir"), ("iir", "dac")):
        d.link(a, b)
    d.link("amp", "imp", sa="t", sb="b")
    d.link("dac", "ch1", sa="b", sb="t", kind="optional")
    return d


def step0():
    d = Diagram(5, 1, **CELL,
                verdict="Untested first step, no gateware: about 4,500 pulses/s recorded at 10 k/s with 12.8 µs "
                        "frames, 24,000/s with 3.2 µs frames at 100 k/s",
                verdict_kind="open")
    d.block("det", 0, 0, "Detector", ["and its", "preamplifier"], role="signal")
    d.block("ch1", 1, 0, "CH1", ["50 Ω feed-", "through"], role="signal")
    d.block("fpga", 2, 0, "Stock FPGA", ["edge trigger,", "hardware frames,", "0.8 ns stamps"], role="stock")
    d.block("oos", 3, 0, "OOS", ["reads frames at", "280–340 MB/s"], role="soft")
    d.block("pc", 4, 0, "Computer", ["trapezoid per", "frame, histogram,", "live time"], role="host")
    for a, b in (("det", "ch1"), ("ch1", "fpga"), ("fpga", "oos"), ("oos", "pc")):
        d.link(a, b)
    return d


def stock_pulser():
    d = Diagram(5, 1, **CELL,
                verdict="Step 0 aid, limited: a fixed period, not Poisson; its line width bounds the scope's from "
                        "above, with the generator's noise in it",
                verdict_kind="limited")
    d.block("pc", 0, 0, "Computer", ["table: one or", "several pulses"], role="host")
    d.block("oos", 1, 0, "OOS", ["arbitrary-wave", "upload"], role="soft")
    d.block("dds", 2, 0, "Stock DDS", ["8192 entries,", "one period"], role="stock")
    d.block("dac", 3, 0, "AD9744", ["and the", "output chain"], role="port")
    d.block("ch1", 4, 0, "CH1", ["into Step 0's", "analysis"], role="signal")
    for a, b in (("pc", "oos"), ("oos", "dds"), ("dds", "dac"), ("dac", "ch1")):
        d.link(a, b)
    return d


def big_histograms():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Limited: over on four channels (121 % of the block RAM), tight on two (81 %); list mode gives "
                        "any size instead",
                verdict_kind="limited")
    d.block("ch", 0, 0, "MCA channels", ["design B"], role="own")
    d.block("h16", 1, 0, "16k histograms", ["16384 × 32 bit,", "16 BRAM36 each"], role="problem")
    d.block("reg", 2, 0, "Read-out", ["registers or", "the DMA"], role="own")
    d.block("host", 3, 0, "Host", ["spectra"], role="soft")
    for a, b in (("ch", "h16"), ("h16", "reg"), ("reg", "host")):
        d.link(a, b)
    return d


def beside_scope():
    d = Diagram(4, 2, cell_w=1.40, cell_h=0.70, gap_x=0.42, gap_y=0.46,
                verdict="Fits at 73 %: two MCA channels beside the full scope part, which keeps its triggers, record "
                        "and display",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline", rowspan=2)
    d.block("scope", 1, 0, "Scope part", ["triggers, record,", "read path"], role="mainline")
    d.block("front", 1, 1, "Front", ["one sample per", "clock and channel"], role="own")
    d.block("mca", 2, 1, "Two MCA channels", ["design B,", "4k histograms"], role="own")
    d.block("fmt", 3, 1, "Formatter", ["list mode"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["to the", "RK3399"], role="mainline")
    adc = d.blocks["adc"]
    y0 = d.blocks["scope"].y + d.blocks["scope"].h / 2
    y1 = d.blocks["front"].y + d.blocks["front"].h / 2
    d.link("adc", "scope", fa=(y0 - adc.y) / adc.h)
    d.link("adc", "front", fa=(y1 - adc.y) / adc.h)
    d.link("front", "mca")
    d.link("mca", "fmt")
    d.link("scope", "dma")
    d.link("fmt", "dma", sa="t", sb="b")
    return d


def with_tagger():
    d = Diagram(4, 2, cell_w=1.40, cell_h=0.70, gap_x=0.42, gap_y=0.46, legend_rows=2, legend_ncol=2,
                verdict="Fits at 75 %: energy and arrival time on one time base, coincidences in software",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline", rowspan=2)
    d.block("tag", 1, 0, "Time tagger", ["crossings,", "interpolators"], role="own")
    d.block("mca", 1, 1, "Four MCA channels", ["design B,", "list mode only"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["tags and", "energies"], role="own", rowspan=2)
    d.block("host", 3, 0, "Host", ["coincidences", "by time stamp"], role="soft", rowspan=2)
    adc, fmt = d.blocks["adc"], d.blocks["fmt"]
    y0 = d.blocks["tag"].y + d.blocks["tag"].h / 2
    y1 = d.blocks["mca"].y + d.blocks["mca"].h / 2
    d.link("adc", "tag", fa=(y0 - adc.y) / adc.h)
    d.link("adc", "mca", fa=(y1 - adc.y) / adc.h)
    d.link("tag", "fmt", fb=(y0 - fmt.y) / fmt.h)
    d.link("mca", "fmt", fb=(y1 - fmt.y) / fmt.h)
    d.link("fmt", "host")
    return d


def front_f1():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42,
                verdict="Chosen: transparent to the trapezoid, cancels the cores' offset pattern, 300 LUTs for all "
                        "channels",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC capture", ["8 samples per clock,", "shared by the channels"], role="mainline")
    d.block("box", 1, 0, "One-clock boxcar", ["the channel's 8, 4", "or 2 samples summed"], role="own")
    d.block("out", 2, 0, "156.25 MSa/s", ["per channel; one", "core turn per sample"], role="own")
    d.block("shp", 3, 0, "Shapers", ["trapezoid and", "fast filter"], role="own")
    for a, b in (("adc", "box"), ("box", "out"), ("out", "shp")):
        d.link(a, b)
    return d


def front_f2():
    d = Diagram(4, 2, cell_w=1.40, cell_h=0.70, gap_x=0.42, gap_y=0.46,
                verdict="Chosen for long rise times: D = 2 for 6 µs, 4 for 20 µs on the slow path; the fast path keeps "
                        "6.4 ns",
                verdict_kind="good")
    d.block("box", 0, 0, "One-clock boxcar", ["156.25 MSa/s", "per channel"], role="own", rowspan=2)
    d.block("fast", 1, 0, "Fast filter", ["trigger, pile-up,", "6.4 ns steps"], role="own")
    d.block("box2", 1, 1, "Second boxcar", ["D = 1 to 16,", "slow path only"], role="own")
    d.block("trap", 2, 1, "Trapezoid", ["delays of 1024", "samples"], role="own")
    d.block("smp", 3, 0, "Flat-top sample", ["timed by the", "fast filter"], role="own", rowspan=2)
    box, smp = d.blocks["box"], d.blocks["smp"]
    y0 = d.blocks["fast"].y + d.blocks["fast"].h / 2
    y1 = d.blocks["box2"].y + d.blocks["box2"].h / 2
    d.link("box", "fast", fa=(y0 - box.y) / box.h)
    d.link("box", "box2", fa=(y1 - box.y) / box.h)
    d.link("box2", "trap")
    d.link("trap", "smp", fb=(y1 - smp.y) / smp.h)
    d.link("fast", "smp", fb=(y0 - smp.y) / smp.h, kind="control")
    return d


def front_f3():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Rejected for the energy path: no lower noise behind the trapezoid, a longer span, tens of DSP "
                        "slices",
                verdict_kind="bad")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("fir", 1, 0, "FIR at the ADC rate", ["60 dB alias rejection:", "about 55 DSP slices"], role="problem")
    d.block("dn", 2, 0, "Downsampling", ["to 156.25 MSa/s", "or lower"], role="own")
    d.block("trap", 3, 0, "Trapezoid", ["noise ×0.999,", "span +0.29 µs"], role="own")
    for a, b in (("adc", "fir"), ("fir", "dn"), ("dn", "trap")):
        d.link(a, b)
    return d


def front_f4():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42,
                verdict="Limited: needed only for MCPHA's Gaussian-like shaping (design A); a trapezoid needs one boxcar",
                verdict_kind="limited")
    d.block("box", 0, 0, "One-clock boxcar", ["156.25 MSa/s"], role="own")
    d.block("cic", 1, 0, "CIC", ["6 stages, 94-bit", "registers"], role="problem")
    d.block("fir", 2, 0, "FIR", ["33 taps,", "Blackman-Harris"], role="own")
    d.block("pha", 3, 0, "Pulse heights", ["last minimum,", "next maximum"], role="own")
    for a, b in (("box", "cic"), ("cic", "fir"), ("fir", "pha")):
        d.link(a, b)
    return d


def front_f5():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Rejected: the same result as a one-clock boxcar, with eight-wide sums and eight times the delay "
                        "memory",
                verdict_kind="bad")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("sums", 1, 0, "Eight-wide sums", ["running and moving", "sums per sample"], role="own")
    d.block("del", 2, 0, "Delays", ["8192 samples for", "6.6 µs, 8× deeper"], role="problem")
    d.block("trap", 3, 0, "Trapezoid", ["at 1.25 GSa/s"], role="own")
    for a, b in (("adc", "sums"), ("sums", "del"), ("del", "trap")):
        d.link(a, b)
    return d


def front_f6():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Rejected: the offset pattern stays unless every window spans whole core turns; up to 0.12 "
                        "codes rms",
                verdict_kind="bad")
    d.block("adc", 0, 0, "ADC capture", ["8 cores, offsets", "up to 90 codes"], role="mainline")
    d.block("box", 1, 0, "Boxcar of R", ["R = 5 or 10:", "not a core turn"], role="problem")
    d.block("trap", 2, 0, "Trapezoid", ["windows of", "R k samples"], role="own")
    d.block("err", 3, 0, "Height", ["pattern error", "with the phase"], role="own")
    for a, b in (("adc", "box"), ("box", "trap"), ("trap", "err")):
        d.link(a, b)
    return d


def noise_records():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42,
                verdict="Step 0: measures the scope's line width against the rise time, and its 1/f corner, with no "
                        "pulser",
                verdict_kind="good")
    d.block("in", 0, 0, "Input terminated", ["50 Ω at the", "chosen range"], role="signal")
    d.block("rec", 1, 0, "Stock FPGA", ["long records,", "full rate"], role="stock")
    d.block("oos", 2, 0, "OOS", ["transfers the", "records"], role="soft")
    d.block("pc", 3, 0, "Computer", ["trapezoids at many", "rise times; white", "and 1/f fit"], role="host")
    for a, b in (("in", "rec"), ("rec", "oos"), ("oos", "pc")):
        d.link(a, b)
    return d


def preview_basic():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Limited: it works, but 1,750 LUTs, most of them for a decimation that setting scale and "
                        "offset does not need",
                verdict_kind="limited")
    d.block("trg", 0, 0, "Edge trigger", ["one channel,", "level and slope"], role="own")
    d.block("dec", 1, 0, "Decimation", ["1 in N, or min", "and max of N"], role="problem")
    d.block("rec", 2, 0, "Record", ["512 clocks × 96 bit,", "1.5 BRAM36"], role="memory")
    d.block("oos", 3, 0, "OOS", ["draws the", "trace"], role="soft")
    for a, b in (("trg", "dec"), ("dec", "rec"), ("rec", "oos")):
        d.link(a, b)
    return d


def preview_raw():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Limited: 300 LUTs and enough for the baseline, but an untriggered 0.82 µs window holds a "
                        "pulse's rise about once in 40 s at 1 k/s",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("snap", 1, 0, "Raw snapshot", ["1,024 samples on", "request, no trigger"], role="problem")
    d.block("rec", 2, 0, "Record", ["128 clocks × 96 bit,", "1.5 BRAM36"], role="memory")
    d.block("oos", 3, 0, "OOS", ["min, max, mean,", "persistence"], role="soft")
    for a, b in (("adc", "snap"), ("snap", "rec"), ("rec", "oos")):
        d.link(a, b)
    return d


def preview_snapshot():
    d = Diagram(5, 2, **CELL,
                verdict="Chosen: 300 LUTs and 1 BRAM36; the MCA's own trigger stops it, so it shows the pulse, its "
                        "tail and the trapezoid's flat top",
                verdict_kind="good")
    d.block("front", 0, 0, "Front", ["one sample per", "clock and channel"], role="own")
    d.block("src", 1, 0, "Source", ["front, slow path", "or trapezoid"], role="own")
    d.block("rec", 2, 0, "Ring record", ["512 clocks × 64 bit,", "1 BRAM36"], role="memory")
    d.block("dma", 3, 0, "DMA packet", ["one more", "packet type"], role="mainline")
    d.block("oos", 4, 0, "OOS", ["pulse, baseline,", "flat top"], role="soft")
    d.block("trg", 2, 1, "Stop", ["MCA trigger,", "or a timeout"], role="own")
    for a, b in (("front", "src"), ("src", "rec"), ("rec", "dma"), ("dma", "oos")):
        d.link(a, b)
    d.link("trg", "rec", sa="t", sb="b", kind="control")
    return d


def preview_none():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Limited: no logic at all, but every look at the input costs two image switches of about "
                        "5–15 s",
                verdict_kind="limited")
    d.block("mca", 0, 0, "MCA image", ["no waveform"], role="own")
    d.block("sw", 1, 0, "Image switch", ["about 5–15 s", "each way"], role="problem")
    d.block("scope", 2, 0, "Scope image", ["range and", "offset by eye"], role="stock")
    d.block("back", 3, 0, "MCA image", ["settings kept", "by OOS"], role="own")
    for a, b in (("mca", "sw"), ("sw", "scope"), ("scope", "back")):
        d.link(a, b)
    return d


def autorange_host():
    d = Diagram(4, 2, cell_w=1.40, cell_h=0.70, gap_x=0.42, gap_y=0.46,
                verdict="Chosen: no new gateware; two or three steps of about a second each, run on request before a "
                        "spectrum",
                verdict_kind="good")
    d.block("clip", 0, 0, "Clip monitor", ["peak hold,", "clip flags"], role="own")
    d.block("mca", 0, 1, "MCA", ["baseline mean,", "clipped pulses"], role="own")
    d.block("ar", 1, 0, "OOS autorange", ["baseline to 5 %,", "excursion to 95 %"], role="soft", rowspan=2)
    d.block("fe", 2, 0, "Front end", ["range and offset,", "set by OOS"], role="signal", rowspan=2)
    d.block("run", 3, 0, "Spectrum", ["range fixed", "for the run"], role="memory", rowspan=2)
    ar = d.blocks["ar"]
    y0 = d.blocks["clip"].y + d.blocks["clip"].h / 2
    y1 = d.blocks["mca"].y + d.blocks["mca"].h / 2
    d.link("clip", "ar", fb=(y0 - ar.y) / ar.h)
    d.link("mca", "ar", fb=(y1 - ar.y) / ar.h)
    d.link("ar", "fe", kind="control")
    d.link("fe", "run")
    return d


def autorange_live():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Rejected: each range's gain is only within ±1 % of nominal, so a range change during a run "
                        "shifts the lines",
                verdict_kind="bad")
    d.block("clip", 0, 0, "Clipping", ["during", "the run"], role="own")
    d.block("rng", 1, 0, "Range change", ["new gain", "and offset"], role="soft")
    d.block("gain", 2, 0, "Gain step", ["±1 % per range,", "data sheet"], role="problem")
    d.block("spec", 3, 0, "Spectrum", ["lines split", "or smeared"], role="memory")
    for a, b in (("clip", "rng"), ("rng", "gain"), ("gain", "spec")):
        d.link(a, b)
    return d


def autorange_fpga():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Rejected: the FPGA would need OOS's range table and offset calibration, for no gain in speed",
                verdict_kind="bad")
    d.block("pk", 0, 0, "Peak hold", ["clip monitor"], role="own")
    d.block("loop", 1, 0, "Gateware loop", ["range table and", "offset calibration"], role="problem")
    d.block("fe", 2, 0, "Front end", ["range and", "offset"], role="signal")
    d.block("oos", 3, 0, "OOS", ["told after", "the fact"], role="soft")
    for a, b in (("pk", "loop"), ("loop", "fe")):
        d.link(a, b)
    d.link("fe", "oos", kind="control")
    return d


def rate_armed():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Limited: a register write of 60–70 µs per snapshot caps it below 15 k/s, and in practice at "
                        "the display's 30/s",
                verdict_kind="limited")
    d.block("arm", 0, 0, "OOS", ["writes the arm", "register"], role="soft")
    d.block("snap", 1, 0, "Snapshot", ["one record,", "then waits"], role="problem")
    d.block("dma", 2, 0, "DMA packet", ["one record"], role="mainline")
    d.block("draw", 3, 0, "OOS", ["draws it,", "arms again"], role="soft")
    d.link("arm", "snap", kind="control")
    d.link("snap", "dma")
    d.link("dma", "draw")
    return d


def rate_stream():
    d = Diagram(5, 2, **CELL,
                verdict="Chosen: reuses OOS's phosphor maps and oos-gpu; 97 % of the pulses at 10 k/s, 75 % at "
                        "100 k/s, if the host keeps up",
                verdict_kind="good")
    d.block("front", 0, 0, "Front", ["one sample per", "clock and channel"], role="own")
    d.block("snap", 1, 0, "Two buffers", ["re-arm by", "themselves"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["one channel,", "sequence number"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["into the", "1 GiB ring"], role="mainline")
    d.block("dep", 4, 0, "Deposit workers", ["kernel of", "ADR 0083"], role="soft")
    d.block("map", 4, 1, "Phosphor map", ["970 × 448, 16 bit,", "decay pass"], role="memory")
    d.block("gpu", 3, 1, "oos-gpu", ["uploads and", "colours it"], role="soft")
    d.block("scr", 2, 1, "Display", ["30 frames", "a second"], role="port")
    for a, b in (("front", "snap"), ("snap", "fmt"), ("fmt", "dma"), ("dma", "dep")):
        d.link(a, b)
    d.link("dep", "map", sa="b", sb="t")
    d.link("map", "gpu", sa="l", sb="r")
    d.link("gpu", "scr", sa="l", sb="r")
    return d


def rate_fpga_map():
    d = Diagram(5, 1, **CELL, legend_rows=2, legend_ncol=2,
                verdict="Limited: up to 305 k/s whatever the host, but its 16 BRAM36 fit only when the histograms "
                        "move to list mode",
                verdict_kind="limited")
    d.block("front", 0, 0, "Front", ["one sample per", "clock and channel"], role="own")
    d.block("snap", 1, 0, "Two buffers", ["re-arm by", "themselves"], role="own")
    d.block("map", 2, 0, "Hit map", ["512 × 128 × 9 bit,", "16 BRAM36"], role="problem")
    d.block("sweep", 3, 0, "Sweep", ["read and clear", "once a frame"], role="own")
    d.block("oos", 4, 0, "OOS", ["adds, decays;", "oos-gpu colours"], role="soft")
    for a, b in (("front", "snap"), ("snap", "map"), ("map", "sweep"), ("sweep", "oos")):
        d.link(a, b)
    return d


def rate_gpu():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Open: possible on the T860 with GLES 3.1 compute, not measured; CPU compositing already beats "
                        "the GPU path with several channels",
                verdict_kind="open")
    d.block("snap", 0, 0, "Snapshots", ["streamed", "as in V2"], role="own")
    d.block("gpu", 1, 0, "oos-gpu", ["GLES 3.1 compute,", "from 300 es"], role="problem")
    d.block("tex", 2, 0, "Map texture", ["atomic adds", "or blending"], role="memory")
    d.block("scr", 3, 0, "Display", ["30 frames", "a second"], role="port")
    for a, b in (("snap", "gpu"), ("gpu", "tex"), ("tex", "scr")):
        d.link(a, b)
    return d


def rate_stock():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, legend_rows=2, legend_ncol=2,
                verdict="Step 0, no gateware: 4,500 to 24,000 waveforms a second from the stock frames, if the "
                        "host's deposits keep up",
                verdict_kind="good")
    d.block("fpga", 0, 0, "Stock FPGA", ["segmented frames,", "0.8 ns stamps"], role="stock")
    d.block("oos", 1, 0, "OOS", ["reads the frames", "at 300 MB/s"], role="soft")
    d.block("dep", 2, 0, "Deposit workers", ["every frame", "into the map"], role="soft")
    d.block("gpu", 3, 0, "oos-gpu", ["colours the", "phosphor map"], role="soft")
    for a, b in (("fpga", "oos"), ("oos", "dep"), ("dep", "gpu")):
        d.link(a, b)
    return d


def _labelled(cols, rows, verdict, kind, **kw):
    """Diagram in the "labelled" layout of flow_style.PRESETS, which leaves room for a two-line label on every arrow."""
    p = dict(PRESETS["labelled"])
    p.update(kw)
    return Diagram(cols, rows, verdict=verdict, verdict_kind=kind, **p)


def shape_fir():
    """Section 11: a template filter at every sample, one DSP48E1 per tap and output (rejected)."""
    d = _labelled(4, 1, "Rejected: eight DSP slices per tap at the full rate allow only very short templates", "bad",
                  legend_rows=2, legend_ncol=2)
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("fir", 1, 0, "Template filter", ["one DSP slice per", "tap and output"], role="problem")
    d.block("peak", 2, 0, "Peak search", ["largest output", "near the trigger"], role="own")
    d.block("res", 3, 0, "Height, time", ["per pulse"], role="own")
    d.iface("adc", "fir", I.SAMPLES)
    d.link("fir", "peak", label="8 outputs\nper clock")
    d.link("peak", "res", label="one result\nper pulse")
    return d


def shape_snip():
    """Section 11: snippets of raw samples to the host, which fits them (limited)."""
    d = _labelled(4, 2, "Limited: every pulse's samples cross the link and keep a host core busy; right for learning "
                        "templates", "limited", legend_rows=2)
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("trig", 1, 0, "Fast filter", ["finds each pulse,", "delays samples"], role="own")
    d.block("fifo", 2, 0, "Snippet FIFO", ["raw samples", "around the pulse"], role="memory")
    d.block("fmt", 3, 0, "Stream formatter", ["samples and", "tag per pulse"], role="own")
    d.block("dma", 3, 1, "PCIe DMA", ["into the", "RK3399's ring"], role="mainline")
    d.block("fit", 2, 1, "Template fits", ["amplitude, time,", "shape, pile-up"], role="soft")
    d.block("spec", 1, 1, "Spectra", ["histograms,", "discrimination"], role="soft")
    d.iface("adc", "trig", I.SAMPLES)
    d.link("trig", "fifo", label="samples\nand start")
    d.link("fifo", "fmt", label="snippet\nand tag")
    d.iface("fmt", "dma", I.PACKETS, sa="b", sb="t", label_side="left")
    d.link("dma", "fit", sa="l", sb="r", label="snippets")
    d.link("fit", "spec", sa="l", sb="r", label="results")
    return d


def shape_engine():
    """Section 11: a triggered dot-product engine on a ring buffer, weights loaded by OOS (chosen)."""
    d = _labelled(4, 2, "Chosen: gates with their baseline, templates and the largest sample in one block; a few "
                        "numbers per pulse leave the FPGA", "good", legend_rows=2)
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("ring", 1, 0, "Ring buffer", ["last 512 clocks", "of raw samples"], role="memory")
    d.block("dot", 2, 0, "Dot products", ["four vectors, a", "DSP cascade each;", "largest sample"], role="own")
    d.block("fmt", 3, 0, "Stream formatter", ["two more words", "per pulse"], role="own")
    d.block("fast", 1, 1, "Fast filter", ["pulse starts", "into a queue"], role="own")
    d.block("w", 2, 1, "Weights", ["gates with baseline,", "template, slope"], role="memory")
    d.block("oos", 3, 1, "OOS", ["ratios, PSD maps,", "templates, pile-up"], role="soft")
    d.iface("adc", "ring", I.SAMPLES)
    d.link("ring", "dot", label="window, 8\nper clock")
    d.link("dot", "fmt", label="dot products,\nmaximum")
    d.link("adc", "fast", sa="b", sb="l", label="samples")
    d.link("fast", "ring", sa="t", sb="b", kind="control", label="start\naddress")
    d.link("w", "dot", sa="t", sb="b", label="weights")
    d.iface("oos", "w", I.REGS, sa="l", sb="r")
    d.iface("fmt", "oos", I.PACKETS, sa="b", sb="t", label_side="left")
    return d


def shape_risetime():
    """Section 11: the rise time of the integrated pulse, as the classic modules measured it, in a second pass over
    the engine's window (open)."""
    d = _labelled(4, 2, "Open: the classic modules' quantity, which a dot product cannot give; a second pass over the "
                        "window", "open", legend_rows=2, legend_ncol=3)
    d.block("ring", 0, 0, "Ring buffer", ["last 512 clocks", "of raw samples"], role="memory")
    d.block("eng", 1, 0, "Engine", ["total charge in", "the first pass"], role="own")
    d.block("sum", 2, 0, "Running sum", ["second pass, less", "the baseline"], role="own")
    d.block("cross", 3, 0, "Two crossings", ["first samples past", "two fractions"], role="own")
    d.block("oos", 3, 1, "OOS", ["interpolates; rise", "time against energy"], role="soft")
    d.link("ring", "eng", label="window")
    d.link("eng", "sum", label="total,\nbaseline")
    d.link("sum", "cross", label="8 sums\nper clock")
    d.link("cross", "oos", sa="b", sb="t", label="crossing\nsamples")
    d.link("ring", "sum", sa="b", sb="b", label="window again",
           via=[(d.blocks["ring"].x + d.blocks["ring"].w / 2, d.blocks["oos"].y + d.blocks["oos"].h / 2),
                (d.blocks["sum"].x + d.blocks["sum"].w / 2, d.blocks["oos"].y + d.blocks["oos"].h / 2)])
    return d


def shape_noise():
    """Section 11: a noise-weighted energy filter from Step 0's noise records, applied by the engine (open)."""
    d = _labelled(4, 2, "Open: pays only where leakage noise matters, by at most the cusp's 7.5 % of the electronic "
                        "line", "open", legend_rows=2, legend_ncol=2)
    d.block("rec", 0, 0, "Noise records", ["baselines between", "pulses"], role="soft")
    d.block("cov", 1, 0, "Covariance", ["of the noise", "samples"], role="soft")
    d.block("w", 2, 0, "Weights", ["least squares,", "noise-weighted"], role="soft")
    d.block("eng", 3, 0, "Engine", ["one long vector", "in block RAM"], role="own")
    d.block("h", 3, 1, "Height", ["for every pulse"], role="own")
    d.link("rec", "cov", label="noise\nsamples")
    d.link("cov", "w", label="covariance")
    d.iface("w", "eng", I.REGS)
    d.link("eng", "h", sa="b", sb="t", label="height")
    return d


def xrf_direct():
    """Section 12: the preamplifier straight into a DHO input on a sensitive range, DC coupled (limited)."""
    d = _labelled(4, 1, "Limited: the converter sees the staircase's absolute level, a window over 2 V for 21 mV steps; "
                        "right for resistive feedback", "limited", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["millivolt steps", "that stack up"], role="signal")
    d.block("in", 1, 0, "DHO input, DC", ["sees the absolute", "level, over 2 V"], role="problem")
    d.block("adc", 2, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("b", 3, 0, "Design B", ["trapezoid,", "8k histogram"], role="own")
    d.link("det", "in", label="steps,\nresets")
    d.link("in", "adc", label="offset sets\na level")
    d.iface("adc", "b", I.SAMPLES)
    return d


def xrf_ac():
    """Section 12: the same through the input's AC coupling (rejected)."""
    d = _labelled(4, 1, "Rejected: a coupling of hertz is slow against the resets and passes the whole 2 V swing",
                  "bad", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["millivolt steps", "that stack up"], role="signal")
    d.block("in", 1, 0, "DHO input, AC", ["removes only", "the mean"], role="problem")
    d.block("adc", 2, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("b", 3, 0, "Design B", ["with a reset", "lockout"], role="own")
    d.link("det", "in", label="steps,\nresets")
    d.link("in", "adc", label="the whole\nsawtooth")
    d.iface("adc", "b", I.SAMPLES)
    return d


def xrf_prefilter():
    """Section 12: an analog prefilter as in the DP5, a buffer, a CR high-pass and a clamp, ahead of a DHO input
    (chosen)."""
    d = _labelled(4, 2, "Chosen: as in the DP5, a high-pass of 3.2 µs takes the staircase's level away, so the steps "
                        "alone set the range", "good", legend_rows=2)
    d.block("det", 0, 0, "Detector, preamp", ["SDD, Si-PIN", "or CdTe"], role="signal")
    d.block("pf", 1, 0, "Prefilter", ["high-pass, clamp;", "gain if needed"], role="signal")
    d.block("in", 2, 0, "DHO input", ["range and offset", "by the autorange"], role="signal")
    d.block("adc", 3, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("psu", 0, 1, "Detector supply", ["bias, cooler,", "preamp rails"], role="signal")
    d.block("oos", 2, 1, "OOS", ["spectrum, ROIs,", "calibration"], role="soft")
    d.block("b", 3, 1, "Design B", ["pole-zero on the", "high-pass, lockout"], role="own")
    d.link("det", "pf", label="steps,\nresets")
    d.link("pf", "in", label="decaying\npulses")
    d.link("in", "adc", label="DC\ncoupled")
    d.iface("adc", "b", I.SAMPLES, sa="b", sb="t", label_side="left")
    d.link("b", "oos", sa="l", sb="r", label="records")
    d.link("psu", "det", sa="t", sb="b", label="external,\nnot the scope")
    return d


def pf_passive():
    """Section 12: the prefilter as a passive network on the scope's BNC (chosen)."""
    d = _labelled(4, 1, "Chosen: a capacitor, two resistors and a clamp on the BNC; the 1 MΩ input barely loads "
                        "them", "good", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["stacked steps;", "100 Ω output"], role="signal")
    d.block("net", 1, 0, "Passive network", ["series R and C,", "shunt R, clamp"], role="signal")
    d.block("in", 2, 0, "DHO input", ["1 MΩ, 15 pF;", "20 or 50 mV/div"], role="signal")
    d.block("b", 3, 0, "Design B", ["pole-zero on", "the high-pass"], role="own")
    d.link("det", "net", label="steps,\nresets")
    d.link("net", "in", label="pulses of\n1.5 or 3.3 µs")
    d.link("in", "b", label="samples")
    return d


def pf_gain():
    """Section 12: an active prefilter board with gain after the high-pass (open)."""
    d = _labelled(4, 2, "Open: gain after the high-pass divides the scope's input-stage noise at long peaking times",
                  "open", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["Si-PIN or CdTe,", "resets of 10 V"], role="signal")
    d.block("pf", 1, 0, "High-pass", ["follower, clamp;", "1.6, 3.2 or 20 µs"], role="signal")
    d.block("g", 2, 0, "Gain and limiter", ["×2.4, ×4.7", "or ×9.4"], role="signal")
    d.block("in", 3, 0, "DHO input", ["50 mV/div", "or more"], role="signal")
    d.block("psu", 1, 1, "Linear supplies", ["±5 V and ±8.5 V,", "on the board"], role="signal")
    d.block("b", 3, 1, "Design B", ["pole-zero on", "the high-pass"], role="own")
    d.link("det", "pf", label="steps,\nresets")
    d.link("pf", "g", label="decaying\npulses")
    d.link("g", "in", label="amplified\npulses")
    d.link("psu", "pf", sa="t", sb="b", label="rails")
    d.link("in", "b", sa="b", sb="t", label="samples")
    return d


def pf_servo():
    """Section 12: a DC-coupled amplifier whose level an integrator servo holds (limited)."""
    d = _labelled(4, 1, "Limited: holds a DC level for resistive-feedback preamplifiers; a staircase would need it "
                        "as fast as a high-pass", "limited", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["resistive", "feedback"], role="signal")
    d.block("amp", 1, 0, "DC amplifier", ["gain, servo on", "its output level"], role="problem")
    d.block("in", 2, 0, "DHO input", ["range for", "the pulses"], role="signal")
    d.block("b", 3, 0, "Design B", ["pole-zero on the", "preamp's tail"], role="own")
    d.link("det", "amp", label="decaying\nsteps")
    d.link("amp", "in", label="pulses on\na set level")
    d.link("in", "b", label="samples")
    return d


def pf_transformer():
    """Section 12: a step-up pulse transformer as a passive high-pass with gain (rejected)."""
    d = _labelled(4, 1, "Rejected: gain without supplies, but the core's inductance sets the high-pass and moves "
                        "with temperature and flux", "bad", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["stacked steps;", "100 Ω output"], role="signal")
    d.block("tx", 1, 0, "Transformer", ["1:N; inductance", "is the high-pass"], role="problem")
    d.block("in", 2, 0, "DHO input", ["1 MΩ load on", "the secondary"], role="signal")
    d.block("b", 3, 0, "Design B", ["pole-zero on a", "moving constant"], role="own")
    d.link("det", "tx", label="steps,\nresets")
    d.link("tx", "in", label="pulses × N,\nringing")
    d.link("in", "b", label="samples")
    return d


def xrf_image():
    """Section 12: the XRF image on one channel, design point X1."""
    d = _labelled(4, 2, "Fits: 56 % of the LUTs and 54 % of the block RAM with 8192 channels and the pulser, 60 % of "
                        "the LUTs with the SCA mode", "good", legend_rows=2)
    d.block("adc", 0, 0, "ADC capture", ["one channel,", "1.25 GSa/s"], role="mainline")
    d.block("front", 1, 0, "Front", ["one-clock boxcar,", "second boxcar"], role="own")
    d.block("b", 2, 0, "Design B", ["pole-zero,", "trapezoid up", "to 105 µs"], role="own")
    d.block("out", 3, 0, "Outputs", ["8192 channels,", "list mode"], role="memory")
    d.block("fast", 1, 1, "Raw fast filter", ["pairs from 4 ns,", "rise times"], role="own")
    d.block("sel", 2, 1, "Pulse selection", ["pile-up, rise time,", "reset lockout"], role="own")
    d.block("sca", 3, 1, "SCA mode", ["windows, MCS,", "counters, outputs"], role="own")
    d.iface("adc", "front", I.SAMPLES)
    d.link("front", "b", label="one sample\nper clock")
    d.link("b", "out", label="heights,\ntimes")
    d.link("adc", "fast", sa="b", sb="l", label="raw\nsamples")
    d.link("fast", "sel", label="times,\nrise times")
    d.link("sel", "b", sa="t", sb="b", kind="control", label="accept")
    d.link("out", "sca", sa="b", sb="t", label="each pulse")
    return d


def rise_host():
    """Section 12: rise-time discrimination by the ratio of the height to the fast peak, and rise histograms in OOS
    from the list-mode records (chosen)."""
    d = _labelled(4, 2, "Chosen: one DSP48E1 and about 300 LUTs with the peak's word; OOS histograms the ratio or the "
                        "rise, alone or against energy", "good", legend_rows=2, legend_ncol=2)
    d.block("adc", 0, 0, "ADC capture", ["8 samples", "per clock"], role="mainline")
    d.block("b", 1, 0, "Front, design B", ["height, late in", "the flat top"], role="own")
    d.block("test", 2, 0, "Ratio test", ["one DSP48E1:", "height against", "k × peak"], role="own")
    d.block("fmt", 3, 0, "Stream formatter", ["two words", "per pulse"], role="own")
    d.block("fast", 1, 1, "Raw fast filter", ["trigger, no", "flat top"], role="own")
    d.block("peak", 2, 1, "Peak register", ["maximum over", "the window"], role="own")
    d.block("oos", 3, 1, "OOS", ["ratio and rise,", "alone or against", "energy"], role="soft")
    d.iface("adc", "b", I.SAMPLES)
    d.link("adc", "fast", sa="b", sb="l", label="raw\nsamples")
    d.link("b", "test", label="height")
    d.link("fast", "peak", label="output,\ntrigger")
    d.link("peak", "test", sa="t", sb="b", label="peak")
    d.link("test", "fmt", label="height, peak,\nflag")
    d.iface("fmt", "oos", I.PACKETS, sa="b", sb="t", label_side="left")
    return d


def rise_fpga():
    """Section 12: a histogram of the ratio in the gateware, through a sequential divider into a second histogram
    memory (rejected)."""
    d = _labelled(4, 2, "Rejected: about 300 LUTs and a BRAM36 for a one-dimensional histogram that OOS builds from "
                        "list mode", "bad", legend_rows=2, legend_ncol=2)
    d.block("b", 0, 0, "Front, design B", ["height"], role="own")
    d.block("div", 1, 0, "Divider", ["sequential, one", "bit per clock"], role="own")
    d.block("win", 2, 0, "Bin window", ["offset and", "1,024 bins"], role="own")
    d.block("hist", 3, 0, "Second histogram", ["engine and", "one BRAM36"], role="problem")
    d.block("fast", 0, 1, "Fast filter", ["trigger, peak", "register"], role="own")
    d.block("oos", 3, 1, "OOS", ["reads one", "histogram"], role="soft")
    d.link("b", "div", label="height")
    d.link("fast", "div", sa="r", sb="b", label="peak")
    d.link("div", "win", label="ratio,\n10 bits")
    d.link("win", "hist", label="bin")
    d.link("hist", "oos", sa="b", sb="t", label="counts")
    return d


def sca_fpga():
    """Section 13: SCA windows, counters, MCS and coincidence in the FPGA, outputs at a fixed latency (chosen)."""
    d = _labelled(4, 3, "Chosen: eight windows with counters, and two logic outputs timed by each pulse's trigger; "
                        "1,950 LUTs, no block RAM", "good", legend_rows=2)
    d.block("b", 0, 0, "Design B", ["heights and", "trigger times"], role="own")
    d.block("win", 1, 0, "SCA windows", ["eight LLD and", "ULD pairs"], role="own")
    d.block("lat", 2, 0, "Output timing", ["trigger time plus", "a fixed delay"], role="own")
    d.block("aux", 3, 0, "AUX OUT", ["3.3 V logic,", "every model"], role="port")
    d.block("in", 0, 1, "Inputs", ["gate, external", "counts"], role="signal")
    d.block("cnt", 1, 1, "Counters, MCS", ["presets, time bins,", "coincidence"], role="own")
    d.block("afg", 2, 1, "AFG OUT", ["second output,", "S models"], role="port")
    d.block("oos", 1, 2, "OOS", ["counter/timer,", "ratemeter, MCS"], role="soft")
    d.link("b", "win", label="height,\ntime")
    d.link("win", "lat", label="hit mask,\ntime")
    d.link("lat", "aux", label="logic\npulse")
    d.link("lat", "afg", sa="b", sb="t", label="logic\npulse")
    d.link("win", "cnt", sa="b", sb="t", label="hits")
    d.link("in", "cnt", label="gate,\ncounts")
    d.iface("cnt", "oos", I.REGS, sa="b", sb="t")
    return d


def sca_host():
    """Section 13: SCAs, counters, MCS and coincidences on the host from list mode (limited)."""
    d = _labelled(4, 1, "Limited: any number of windows and no new gateware, but results come milliseconds late, so "
                        "no logic outputs", "limited", legend_rows=2, legend_ncol=2)
    d.block("b", 0, 0, "Design B", ["list-mode", "records"], role="own")
    d.block("fmt", 1, 0, "Stream formatter", ["packets of", "records"], role="own")
    d.block("dma", 2, 0, "PCIe DMA", ["into the", "RK3399's ring"], role="mainline")
    d.block("oos", 3, 0, "OOS", ["windows, counters,", "MCS, coincidences"], role="soft")
    d.link("b", "fmt", label="time,\nheight")
    d.iface("fmt", "dma", I.PACKETS)
    d.link("dma", "oos", label="records")
    return d


def sca_shaped():
    """Section 13: the shaped pulse on AFG OUT, the image as a digital spectroscopy amplifier (open)."""
    d = _labelled(4, 1, "Open: lets a lab's own SCAs and MCAs take the scope's shaping; S models only, behind the "
                        "generator's filter", "open", legend_rows=2, legend_ncol=2)
    d.block("b", 0, 0, "Design B", ["trapezoid or", "semi-Gaussian"], role="own")
    d.block("dac", 1, 0, "DAC stage", ["AD9744,", "S models"], role="port")
    d.block("afg", 2, 0, "AFG OUT", ["up to ±3.7 V", "into 50 Ω"], role="port")
    d.block("lab", 3, 0, "Lab modules", ["SCA, MCA,", "counter"], role="signal")
    d.link("b", "dac", label="shaped\npulse")
    d.iface("dac", "afg", I.DAC)
    d.link("afg", "lab", label="unipolar\npulses")
    return d


DIAGRAMS = {
    "mca_front_f1": front_f1,
    "mca_front_f2": front_f2,
    "mca_front_f3": front_f3,
    "mca_front_f4": front_f4,
    "mca_front_f5": front_f5,
    "mca_front_f6": front_f6,
    "mca_noise_records": noise_records,
    "mca_a": design_a,
    "mca_b": design_b,
    "mca_list": list_mode,
    "mca_pulser": pulser,
    "mca_clip": clipped,
    "mca_pv_basic": preview_basic,
    "mca_pv_raw": preview_raw,
    "mca_pv_snap": preview_snapshot,
    "mca_pv_none": preview_none,
    "mca_pr_armed": rate_armed,
    "mca_pr_stream": rate_stream,
    "mca_pr_fpgamap": rate_fpga_map,
    "mca_pr_gpu": rate_gpu,
    "mca_pr_stock": rate_stock,
    "mca_ar_host": autorange_host,
    "mca_ar_live": autorange_live,
    "mca_ar_fpga": autorange_fpga,
    "mca_m2": big_histograms,
    "mca_m4": beside_scope,
    "mca_m5": with_tagger,
    "mca_step0": step0,
    "mca_stock_pulser": stock_pulser,
    "mca_shape_fir": shape_fir,
    "mca_shape_snip": shape_snip,
    "mca_shape_engine": shape_engine,
    "mca_shape_risetime": shape_risetime,
    "mca_shape_noise": shape_noise,
    "mca_xrf_direct": xrf_direct,
    "mca_xrf_ac": xrf_ac,
    "mca_xrf_prefilter": xrf_prefilter,
    "mca_pf_passive": pf_passive,
    "mca_pf_gain": pf_gain,
    "mca_pf_servo": pf_servo,
    "mca_pf_transformer": pf_transformer,
    "mca_xrf_image": xrf_image,
    "mca_rise_host": rise_host,
    "mca_rise_fpga": rise_fpga,
    "mca_sca_fpga": sca_fpga,
    "mca_sca_host": sca_host,
    "mca_sca_shaped": sca_shaped,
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
