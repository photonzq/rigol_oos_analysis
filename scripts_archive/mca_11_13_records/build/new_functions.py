# --- functions to insert into flow_mca.py before "DIAGRAMS = {" (text below the marker line is copied verbatim) ---
# MARKER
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
    d = _labelled(4, 2, "Fits: 55 % of the LUTs and 54 % of the block RAM with 8192 channels and the pulser, 59 % of "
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


