"""Flow diagrams of the designs in Lockin_extref_implementation_plan.md that its Figure 1 (the default design with
front A) does not show.

Designs: the ratio form of the demodulation; a chain too wide for the reference (ruled out) and the plain product
S R* in the same case; the low-frequency extension; a simple lock-in for comparison; acquisition by counting
crossings with frequency tracking; the PLL mode; a TTL reference on a logic channel; front B; the 20 MHz limit in
the two- and four-channel modes; the rotation by a table; the calibration by splitting and swapping; the ratio output;
the six ways out for the streams; raw S and R streamed to a computer; X and Y on the MHO900's generator; the
phase-locked output (L3); the design points L2, L4, L5 and S-L; Step 0 with the stock FPGA; the PLL mode as its own
section counts it; and the demodulation at fractions of the reference. Drawn with flow_style.py; every figure passes
its layout check before it is saved.

Usage: python flow_lockin.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_style import Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def _cy(d, row):
    """Height of the centre of a grid row, inches."""
    return d.cell_xy(0, row)[1] + d.ch / 2


def _f(d, key, row):
    """Fraction along a block's side that lies at the centre of a grid row (for straight arrows)."""
    b = d.blocks[key]
    return (_cy(d, row) - b.y) / b.h


# -- Section 2: the reference's phase --------------------------------------------------------------------------------

def ratio_form():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.62, gap_x=0.28, gap_y=0.42,
                verdict="Not budgeted: the same result as the rotation by the reference's angle, written as a ratio",
                verdict_kind="open")
    d.block("s_in", 0, 0, "CH1", ["signal,", "625 MSa/s"], role="signal")
    d.block("r_in", 0, 1, "CH2", ["reference,", "625 MSa/s"], role="signal")
    d.block("s_ch", 1, 0, "Signal chain", [r"mixer at $nf_0$,", "decimation"], role="own")
    d.block("r_ch", 1, 1, "Reference chain", [r"mixer at $f_0$,", "the same chain"], role="own")
    d.block("norm", 2, 1, "Normalise", [r"$R^*/|R|$, then", r"to the power $n$"], role="own")
    d.block("prod", 3, 0, "Product", [r"$Z = S\,(R^*/|R|)^n$"], role="own")
    d.block("out", 4, 0, "Volts and filter", ["gain to volts,", "time constant"], role="own")
    d.link("s_in", "s_ch")
    d.link("r_in", "r_ch")
    d.link("s_ch", "prod", label=r"$S$ at $f_\mathrm{out}$")
    d.link("r_ch", "norm")
    d.link("norm", "prod", sa="r", sb="b", kind="control")
    d.link("prod", "out")
    return d


def wide_chain():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.72, gap_x=0.28, gap_y=0.42,
                verdict="Ruled out: the reference's image stays in the band, and the result loses $Y$",
                verdict_kind="bad")
    d.block("s_in", 0, 0, "CH1", ["signal"], role="signal")
    d.block("r_in", 0, 1, "CH2", ["reference, sine", "or square"], role="signal")
    d.block("s_ch", 1, 0, "Signal chain", [r"mixer at $nf_0$,", "decimation"], role="own")
    d.block("r_ch", 1, 1, "Reference chain", [r"$f_\mathrm{out}$ above $3.3\,f_r$:", r"the image at $-2f_r$",
                                               "stays in the band"], role="problem")
    d.block("ang", 2, 1, r"Angle of $R$", [r"$|R|$ passes zero", "twice a period;", r"angle jumps by $\pi$"],
            role="own")
    d.block("rot", 3, 0, "Rotation", [r"by $-n\hat\theta_r$:", r"$S$ times the sign", "of the reference"],
            role="own")
    d.block("tc", 4, 0, "Time constant", ["the average is", r"real: $Y$ is lost"], role="own")
    d.link("s_in", "s_ch")
    d.link("r_in", "r_ch")
    d.link("r_ch", "ang")
    d.link("s_ch", "rot", label=r"$S$")
    d.link("ang", "rot", sa="r", sb="b", kind="control", label=r"$\hat\theta_r$", label_at=1)
    d.link("rot", "tc")
    return d


def plain_product():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.72, gap_x=0.28, gap_y=0.42,
                verdict="Ruled out when both images stay in the band: their product lands at zero frequency",
                verdict_kind="bad")
    d.block("s_in", 0, 0, "CH1", ["signal"], role="signal")
    d.block("r_in", 0, 1, "CH2", ["reference"], role="signal")
    d.block("s_ch", 1, 0, "Signal chain", ["too wide: the", r"image at $-2nf_r$", "stays in the band"],
            role="problem")
    d.block("r_ch", 1, 1, "Reference chain", ["too wide: the", r"image at $-2f_r$", "stays in the band"],
            role="problem")
    d.block("conj", 2, 1, "Conjugate", [r"$R^*$"], role="own")
    d.block("prod", 3, 0, "Product", [r"$S\,R^*$"], role="own")
    d.block("tc", 4, 0, "Time constant", ["the two images'", "product at zero", r"frequency: $Y$ lost"],
            role="own")
    d.link("s_in", "s_ch")
    d.link("r_in", "r_ch")
    d.link("r_ch", "conj")
    d.link("s_ch", "prod", label=r"$S$")
    d.link("conj", "prod", sa="r", sb="b", kind="control")
    d.link("prod", "tc")
    return d


def low_frequency_extension():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.66, gap_x=0.36, gap_y=0.42,
                verdict="Fits: in the lock-in core of every design point, 268 LUTs, 1 DSP slice and 0.5 BRAM36",
                verdict_kind="good")
    d.block("s_ch", 0, 0, "Signal chain", [r"$R_\mathrm{CIC}$ = 4096:", r"$S$ at 19.1 kSa/s"], role="own")
    d.block("r_ch", 0, 1, "Reference chain", ["the same:", r"$R$ at 19.1 kSa/s"], role="own")
    d.block("dec", 1, 0, "Second decimator", ["CIC and half-band", "of the same kind,", "time-shared over the",
                                              r"four streams: $S$ and", r"$R$ in $I$ and $Q$"], role="own", rowspan=2)
    d.block("core", 2, 0, "Lock-in core", [r"angle of $R$,", r"rotation of $S$,", "time constant"], role="own",
            rowspan=2)
    d.block("out", 3, 0, r"$X$ and $Y$", ["596 Sa/s after", "dividing by 32,", "18.6 Sa/s after", "dividing by 1024"],
            role="own", rowspan=2)
    d.link("s_ch", "dec", fb=_f(d, "dec", 0))
    d.link("r_ch", "dec", fb=_f(d, "dec", 1))
    d.link("dec", "core")
    d.link("core", "out")
    return d


def simple_lockin():
    d = Diagram(3, 2, cell_w=1.9, cell_h=0.70, gap_x=0.5, gap_y=0.42,
                verdict="Comparison: a simple lock-in's filter sees the $2f$ ripple, which the chains here remove",
                verdict_kind="open")
    d.block("m0", 0, 0, "Simple lock-in", ["the signal times the", "reference's oscillator"], role="own")
    d.block("f0", 2, 0, "Time constant", [r"must remove the $2f$ ripple:", "not short near the",
                                          "reference period"], role="problem")
    d.block("m1", 0, 1, "This plan", [r"the signal mixed at $nf_0$"], role="own")
    d.block("c1", 1, 1, "Decimation chain", ["removes the image", r"at $-2nf_r$"], role="own")
    d.block("f1", 2, 1, "Time constant", ["as short as the", "chain allows"], role="own")
    d.link("m0", "f0", label=r"with the $2f$ ripple")
    d.link("m1", "c1")
    d.link("c1", "f1")
    return d


def acquisition_tracking():
    d = Diagram(5, 3, cell_w=1.16, cell_h=0.66, gap_x=0.28, gap_y=0.44,
                verdict="Default: lock at 5 MHz in tens of microseconds by estimate, against the MFLI's typical "
                        "1.2 ms",
                verdict_kind="good")
    d.block("ch2", 0, 0, "CH2", ["reference,", "625 MSa/s, four", "samples per clock"], role="signal", rowspan=2)
    d.block("cmp", 1, 0, "Comparators", ["with hysteresis,", "four samples", "per clock"], role="own")
    d.block("gate", 2, 0, "Gate counter", [r"$N_x$ crossings", r"in $2^g$ clocks"], role="own")
    d.block("step", 3, 0, "Step from count", [r"$K = N_x\,2^{44-g}$:", "a shift, no", "division"], role="own")
    d.block("rch", 1, 1, "Reference chain", [r"mixer at $f_0$,", "decimation"], role="own")
    d.block("ang", 2, 1, "Angle", [r"$\hat\theta_r$ of $R$, a", "32-bit integer"], role="own")
    d.block("fll", 3, 1, "FLL", ["change per sample,", "averaged, slow", "integrator"], role="own")
    d.block("lock", 4, 1, "Lock indicator", [r"$|R|$ and $\Delta\hat f$", "against host-set", "limits"], role="own")
    d.block("nco", 1, 2, "NCOs", [r"steps $K$ and $nK$,", "started together"], role="own")
    d.link("ch2", "cmp", fa=_f(d, "ch2", 0))
    d.link("ch2", "rch", fa=_f(d, "ch2", 1))
    d.link("cmp", "gate")
    d.link("gate", "step")
    d.link("rch", "ang")
    d.link("ang", "fll")
    d.link("fll", "lock")
    nco, step, fll = d.blocks["nco"], d.blocks["step"], d.blocks["fll"]
    x_r = step.x + step.w + d.gx / 2
    y_lo = nco.y + 0.3 * nco.h
    y_hi = nco.y + 0.7 * nco.h
    d.link("step", "nco", sa="r", sb="r", fb=0.3, kind="control",
           via=[(x_r, step.y + step.h / 2), (x_r, y_lo)], label=r"$K$ at the start", label_at=2,
           label_side="below")
    d.link("fll", "nco", sa="b", sb="r", fb=0.7, kind="feedback", via=[(fll.x + fll.w / 2, y_hi)],
           label=r"corrections of $K$", label_at=1)
    d.link("nco", "rch", sa="t", sb="b", kind="control", label=r"$f_0$")
    return d


def pll_mode():
    d = Diagram(5, 3, cell_w=1.16, cell_h=0.66, gap_x=0.28, gap_y=0.42, top_extra=0.32,
                verdict="Option: a mode of the same hardware, with the FLL kept as the default",
                verdict_kind="limited")
    d.block("s_in", 0, 0, "CH1", ["signal"], role="signal")
    d.block("r_in", 0, 2, "CH2", ["reference"], role="signal")
    d.block("s_ch", 1, 0, "Signal chain", [r"mixer at $nf_0$,", "decimation"], role="own")
    d.block("nco", 1, 1, "NCOs", ["follow the", "reference's phase"], role="own")
    d.block("r_ch", 1, 2, "Reference chain", [r"mixer at $f_0$,", "decimation"], role="own")
    d.block("pi", 2, 1, "PI path", ["proportional and", "integral: 27.5 kHz", "at 45° margin"], role="own")
    d.block("ang", 2, 2, "Angle", [r"$\hat\theta_r$, stagger", "removed"], role="own")
    d.block("rot", 3, 0, "Rotation (a)", [r"by $-n\hat\theta_r$, on", "top of the loop"], role="own")
    d.block("tc", 4, 0, "Time constant", [r"$X$ and $Y$"], role="own")
    d.link("s_in", "s_ch")
    d.link("r_in", "r_ch")
    d.link("nco", "s_ch", sa="t", sb="b", kind="control", label=r"$nf_0$")
    d.link("nco", "r_ch", sa="b", sb="t", kind="control", label=r"$f_0$")
    d.link("r_ch", "ang")
    d.link("ang", "pi", sa="t", sb="b")
    d.link("pi", "nco", sa="l", sb="r", kind="feedback")
    d.link("ang", "rot", sa="r", sb="b", kind="control", label=r"$\hat\theta_r$", label_at=1)
    d.link("s_ch", "rot", label=r"$S$")
    d.link("rot", "tc")
    s_ch, tc = d.blocks["s_ch"], d.blocks["tc"]
    y_top = s_ch.y + s_ch.h + 0.16
    d.link("s_ch", "tc", sa="t", sb="t", kind="optional",
           via=[(s_ch.x + s_ch.w / 2, y_top), (tc.x + tc.w / 2, y_top)],
           label="(b) the loop alone, without the rotation: its tracking error enters the result", label_at=1)
    return d


def logic_reference():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.66, gap_x=0.28, gap_y=0.42,
                verdict="Option: coarse phase only, not a substitute for an analog channel",
                verdict_kind="limited")
    d.block("ttl", 0, 0, "Reference", ["TTL square"], role="signal")
    d.block("la", 1, 0, "Logic input", ["DHO900 only;", "needs its pins"], role="signal")
    d.block("samp", 2, 0, "Sampling", ["1 bit, up to", "625 MSa/s"], role="own")
    d.block("edge", 3, 0, "Edge phasor", ["NCO's phase at the", "edge, to 1.6 ns:", "2.9° at 5 MHz"], role="problem")
    d.block("lockin", 4, 0, "Lock-in", ["signals with a", "coarse phase"], role="own", rowspan=2)
    d.block("ach", 0, 1, "CH1 to CH4", ["all four analog", "channels for", "signals"], role="signal")
    d.link("ttl", "la")
    d.link("la", "samp")
    d.link("samp", "edge")
    d.link("edge", "lockin", fb=_f(d, "lockin", 0), kind="control")
    d.link("ach", "lockin", fb=_f(d, "lockin", 1), label="signals")
    return d


# -- Section 3: the signal chain ---------------------------------------------------------------------------------------

def front_b():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.66, gap_x=0.36, gap_y=0.30,
                verdict=r"Option: for wide records below 28 MHz; a line at 156.25 MHz $\pm f_r$ folds onto $f_r$",
                verdict_kind="limited")
    d.block("ch1", 0, 0, "CH1, signal", ["625 MSa/s, four", "samples per clock"], role="signal")
    d.block("line", 0, 1, "Line in the input", [r"at 156.25 MHz $\pm f_r$", r"or 312.5 MHz $- f_r$:",
                                                r"lands on $f_r$"], role="signal")
    d.block("ch2", 0, 2, "CH2, reference", ["625 MSa/s, four", "samples per clock"], role="signal")
    d.block("front", 1, 0, "Real front at 0 Hz", ["shared by both", "channels: a five-", "stage polyphase CIC,",
                                                  "no mixer, to one", "sample per clock,", "156.25 MSa/s;",
                                                  "folds about", "78.125 MHz"], role="problem", rowspan=3)
    d.block("be_s", 2, 0, "Back end", ["mixer, CIC,", r"half-band: $S$"], role="own")
    d.block("nco", 2, 1, "NCOs", [r"$nf_0$ and $f_0$,", "one per back end,", "started together"], role="own")
    d.block("be_r", 2, 2, "Back end", ["the same chain:", r"$R$"], role="own")
    d.block("core", 3, 0, "Lock-in core", [r"$S$ and $R$ at $f_\mathrm{out}$:", "angle, rotation,",
                                           "time constant"], role="own", rowspan=3)
    for key, row in (("ch1", 0), ("line", 1), ("ch2", 2)):
        d.link(key, "front", fb=_f(d, "front", row))
    d.link("front", "be_s", fa=_f(d, "front", 0))
    d.link("front", "be_r", fa=_f(d, "front", 2))
    d.link("nco", "be_s", sa="t", sb="b", kind="control")
    d.link("nco", "be_r", sa="b", sb="t", kind="control")
    d.link("be_s", "core", fb=_f(d, "core", 0))
    d.link("be_r", "core", fb=_f(d, "core", 2))
    return d


def limit_20mhz():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.62, gap_x=0.36, gap_y=0.34,
                verdict="Option: on in the four-channel mode against aliasing at the ADC; not needed in the "
                        "two-channel mode",
                verdict_kind="good")
    d.block("s2", 0, 0, "CH1 and CH2", ["two-channel mode"], role="signal")
    d.block("fe2", 1, 0, "Front end", ["full bandwidth, below", "the Nyquist frequency", "of 312.5 MHz"],
            role="signal")
    d.block("adc2", 2, 0, "ADC", ["625 MSa/s", "per channel"], role="stock")
    d.block("fa2", 3, 0, "Front A", ["two narrowband", "chains"], role="own")
    d.block("lim2", 1, 1, "20 MHz limit", ["not needed here;", "would add 14° of", "phase at 5 MHz"],
            role="problem")
    d.block("s4", 0, 2, "CH1 to CH4", ["four-channel mode:", "three signals and", "the reference"], role="signal")
    d.block("lim4", 1, 2, "20 MHz limit", ["on all four channels", "below 20 MHz; an", "external filter above"],
            role="signal")
    d.block("adc4", 2, 2, "ADC", ["312.5 MSa/s per", "channel; Nyquist", "156.25 MHz"], role="stock")
    d.block("fa4", 3, 2, "Front A", ["four channels: NCO", "for two samples", "per clock"], role="own")
    d.link("s2", "fe2")
    d.link("fe2", "adc2")
    d.link("adc2", "fa2")
    d.link("s2", "lim2", sa="b", sb="l", kind="optional")
    d.link("lim2", "adc2", sa="r", sb="b", kind="optional")
    d.link("s4", "lim4")
    d.link("lim4", "adc4")
    d.link("adc4", "fa4")
    return d


def rotation_table():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.74, gap_x=0.28, gap_y=0.42,
                verdict="Option: one of the moves where LUTs are short; the error stays below 20 nrad",
                verdict_kind="good")
    d.block("s_ch", 0, 0, "Signal chain", [r"$S$ at $f_\mathrm{out}$"], role="own")
    d.block("dly", 1, 0, r"Delay of $S$", ["while the angle", "is computed"], role="own")
    d.block("prod", 3, 0, "Complex product", ["time-shared,", "three DSP slices"], role="own")
    d.block("out", 4, 0, "Gain and filter", [r"$X$ and $Y$"], role="own")
    d.block("vc", 0, 1, "CORDIC", ["vectoring: angle", r"$\hat\theta_r$ of $R$"], role="own")
    d.block("adj", 1, 1, "Angle steps", ["stagger, offset,", r"times $n$"], role="own")
    d.block("tab", 2, 1, "Sine table", ["quarter-wave,", "4,096 entries,", "first-order", "correction"],
            role="own")
    d.link("s_ch", "dly")
    d.link("dly", "prod", label=r"$S$")
    d.link("vc", "adj")
    d.link("adj", "tab")
    d.link("tab", "prod", sa="r", sb="b", kind="control", label="sine, cosine")
    d.link("prod", "out")
    return d


# -- Section 4: calibration and ratio output -------------------------------------------------------------------------

def calibration():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.66, gap_x=0.28, gap_y=0.40, bottom_extra=0.34,
                verdict="Default: a table over pairs of ranges at the working frequency; its stability with "
                        "temperature is not known",
                verdict_kind="limited")
    d.block("src", 0, 0, "Source", ["at the working", "frequency"], role="signal", rowspan=2)
    d.block("tee", 1, 0, "Tee", ["splits it into", "both inputs"], role="signal", rowspan=2)
    d.block("ca", 2, 0, "Cable A", ["to CH1, then", "to CH2"], role="signal")
    d.block("cb", 2, 1, "Cable B", ["to CH2, then", "to CH1"], role="signal")
    d.block("li", 3, 0, "Lock-in", ["phase difference", r"$\Delta_1$, then $\Delta_2$", "with the cables",
                                    "swapped"], role="own", rowspan=2)
    d.block("tab", 4, 0, "Host's table", [r"$(\Delta_1 + \Delta_2)/2$", "for each pair of", "ranges and the",
                                          "working frequency,", "in a file on", "the scope"], role="soft", rowspan=2)
    d.link("src", "tee")
    d.link("tee", "ca", fa=_f(d, "tee", 0))
    d.link("tee", "cb", fa=_f(d, "tee", 1))
    d.link("ca", "li", fb=_f(d, "li", 0))
    d.link("cb", "li", fb=_f(d, "li", 1))
    d.link("li", "tab")
    li, tab = d.blocks["li"], d.blocks["tab"]
    y_b = li.y - 0.13
    d.link("tab", "li", sa="b", sb="b", kind="feedback",
           via=[(tab.x + tab.w / 2, y_b), (li.x + li.w / 2, y_b)],
           label=r"$\varphi_\mathrm{ch}$ into $\varphi_\mathrm{off}$", label_at=1, label_side="below")
    return d


def ratio_output():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.66, gap_x=0.36, gap_y=0.42,
                verdict="Option: for ratio measurements; it shares 78 LUTs and 2 DSP slices with the gain to volts",
                verdict_kind="good")
    d.block("s_ch", 0, 0, "Signal chain", [r"$S$ at $f_\mathrm{out}$"], role="own")
    d.block("rot", 1, 0, "Rotation", [r"$Z = S\,e^{-in\hat\theta_r}$"], role="own")
    d.block("div", 2, 0, "Division", [r"by the mean of $|R|$", r"instead of $\sqrt{2}\,k_V$"], role="own")
    d.block("tc", 3, 0, "Time constant", [r"$X$ and $Y$ relative", "to the reference"], role="own")
    d.block("r_ch", 0, 1, "Reference chain", [r"$R$ at $f_\mathrm{out}$"], role="own")
    d.block("vc", 1, 1, "Vectoring CORDIC", [r"angle $\hat\theta_r$ and", r"size $|R|$"], role="own")
    d.block("mean", 2, 1, r"Mean of $|R|$", [r"over $2^k$ output", "samples: a shift"], role="own")
    d.link("s_ch", "rot")
    d.link("rot", "div")
    d.link("div", "tc")
    d.link("r_ch", "vc")
    d.link("vc", "rot", sa="t", sb="b", kind="control", label=r"$\hat\theta_r$")
    d.link("vc", "mean", label=r"$|R|$")
    d.link("mean", "div", sa="t", sb="b", kind="control")
    return d


# -- Section 5: outputs ------------------------------------------------------------------------------------------------

def stream_paths():
    d = Diagram(5, 5, cell_w=1.16, cell_h=0.62, gap_x=0.28, gap_y=0.16,
                verdict="Fits at 4.88 MSa/s into the RK3399's RAM and the DDR3, and over USB with large requests "
                        "or streaming",
                verdict_kind="good")
    d.block("ddr", 1, 0, "FPGA-side DDR3",
            [r"$X$ and $Y$ at 4.88 MSa/s: the DHO900's pair, 512 MiB, holds 27.5 s;",
             "every model's acquisition chip, 256 MiB, 13.7 s"], role="memory", colspan=4)
    d.block("out", 0, 1, "Output stage", ["rate divider,", "rounding, FIFO", "of 512 × 64 bit;", "stream formatter"],
            role="own", rowspan=4)
    d.block("pcie", 1, 1, "PCIe ×2", ["603 MB/s,", "measured with", "a test image"], role="port", rowspan=4)
    d.block("ram", 2, 1, "RK3399 RAM", ["151 MSa/s"], role="memory", rowspan=4)
    paths = (("eth", "Ethernet", ["100 Mbit,", "11.7 MB/s:", "2.9 MSa/s"], "problem"),
             ("usb20", "USBTMC", ["20 KiB requests,", "14.4 MB/s:", "3.6 MSa/s"], "problem"),
             ("usb1m", "USBTMC", ["1 MiB requests,", "27–39 MB/s:", "6.8–9.7 MSa/s"], "port"),
             ("bulk", "USB bulk", ["streaming,", "27–40 MB/s:", "6.8–10 MSa/s"], "port"))
    for i, (key, title, lines, role) in enumerate(paths):
        d.block(key, 3, 1 + i, title, lines, role=role)
    d.block("pc", 4, 1, "Computer", ["over Ethernet", "or the rear", "USB port"], role="host", rowspan=4)
    d.link("out", "ddr", sa="t", sb="l")
    d.link("out", "pcie")
    d.link("pcie", "ram")
    for i, (key, *_rest) in enumerate(paths):
        d.link("ram", key, fa=_f(d, "ram", 1 + i))
        d.link(key, "pc", fb=_f(d, "pc", 1 + i))
    return d


def raw_streams():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.80, gap_x=0.28,
                verdict="Within L1 as counted: two more packet sources, at twice the data rate of $X$ and $Y$",
                verdict_kind="good")
    d.block("inp", 0, 0, "CH1 and CH2", ["signal and", "reference"], role="signal")
    d.block("ch", 1, 0, "Chains", ["mixers and", "decimators in", "the FPGA"], role="own")
    d.block("fmt", 2, 0, "Stream formatter", [r"raw $S$ and $R$:", "twice the rate", r"of $X$ and $Y$"], role="own")
    d.block("link", 3, 0, "Way out", ["to the computer"], role="port")
    d.block("pc", 4, 0, "Computer", ["angle, rotation", "and filter: the", "lock-in"], role="host")
    for a, b in (("inp", "ch"), ("ch", "fmt"), ("fmt", "link"), ("link", "pc")):
        d.link(a, b)
    return d


def mho_outputs():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.62, gap_x=0.36, gap_y=0.36,
                verdict="Not budgeted: it needs a JESD204B transmitter in the image", verdict_kind="open")
    d.block("core", 0, 0, "Lock-in core", [r"$X$ and $Y$"], role="own", rowspan=2)
    d.block("jesd", 1, 0, "JESD204B", ["transmitter", "in the image"], role="own", rowspan=2)
    d.block("gen", 2, 0, "MHO900 generator", ["two channels,", "16 bits, 1 GSa/s,", "100 MHz"], role="stock",
            rowspan=2)
    d.block("ox", 3, 0, "Output 1", [r"$X$, fast analog"], role="port")
    d.block("oy", 3, 1, "Output 2", [r"$Y$, fast analog"], role="port")
    d.link("core", "jesd")
    d.link("jesd", "gen")
    d.link("gen", "ox", fa=_f(d, "gen", 0))
    d.link("gen", "oy", fa=_f(d, "gen", 1))
    return d


def phase_locked_output():
    d = Diagram(5, 3, cell_w=1.16, cell_h=0.62, gap_x=0.28, gap_y=0.40, legend_rows=3,
                verdict="Fits as L3: 71 % of the LUTs with front A (75 % with front B); $X$ and $Y$ then leave only "
                        "as streams",
                verdict_kind="good")
    d.block("ch2", 0, 0, "CH2", ["reference"], role="signal")
    d.block("rch", 1, 0, "Reference chain", [r"mixer at $f_0$,", "decimation"], role="own")
    d.block("ang", 2, 0, "Angle", [r"$\hat\theta_r$ of $R$"], role="own")
    d.block("core", 3, 0, "Lock-in core", ["rotation, filter:", r"$X$ and $Y$"], role="own")
    d.block("strm", 4, 0, "Streams", [r"$X$ and $Y$ only;", "one DAC"], role="port")
    d.block("nco", 1, 1, "NCOs", ["follow the", "reference's phase"], role="own")
    d.block("pi", 2, 1, "PI path", ["proportional and", "integral"], role="own")
    d.block("dds", 1, 2, "Generator's DDS", ["the NCO's phase", "plus an offset:", r"sine at $nf_r$"], role="own")
    d.block("dac", 2, 2, "DAC", ["14-bit AD9744"], role="port")
    d.block("mod", 3, 2, "Modulator", ["for example"], role="signal")
    d.link("ch2", "rch")
    d.link("rch", "ang")
    d.link("ang", "core", kind="control")
    d.link("core", "strm")
    d.link("ang", "pi", sa="b", sb="t")
    d.link("pi", "nco", sa="l", sb="r", kind="feedback")
    d.link("nco", "rch", sa="t", sb="b", kind="control", label=r"$f_0$")
    d.link("nco", "dds", sa="b", sb="t", kind="control")
    d.link("dds", "dac")
    d.link("dac", "mod", kind="optional")
    return d


# -- Section 6: design points as images ------------------------------------------------------------------------------

SHELL = ["infrastructure,", "18,818 LUTs;", "preview scope,", "1,750 LUTs;", "stream formatter,",
         "DAC output stage,", "AUX OUT"]
INPUTS_2CH = ("CH1 and CH2", ["signal and", "reference,", "625 MSa/s each"])
FRONT_A = ("Front A", ["4,600 LUTs", "(front B 6,350)"])


def _design_point(verdict, kind, inputs=INPUTS_2CH, front=FRONT_A, front_role="own", shell=SHELL):
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.74, gap_x=0.28, gap_y=0.40, verdict=verdict, verdict_kind=kind)
    d.block("inp", 0, 0, inputs[0], inputs[1], role="signal", rowspan=2)
    d.block("front", 1, 0, front[0], front[1], role=front_role)
    d.block("core", 2, 0, "Lock-in core", ["4,900 LUTs,", "11 DSP slices"], role="own")
    d.block("shell", 3, 0, "Shell", shell, role="own", rowspan=2)
    d.block("out", 4, 0, "Outputs", ["streams to the", "RK3399's RAM;", r"$X$ on the DAC,", r"$Y$ on AUX OUT"],
            role="port")
    d.link("inp", "front", fa=_f(d, "inp", 0))
    d.link("front", "core")
    d.link("core", "shell", fb=_f(d, "shell", 0))
    d.link("shell", "out", fa=_f(d, "shell", 0))
    return d


def point_l2():
    d = _design_point("Tight: 80 % of the LUTs with front A (84 %, tight, with front B); fits after the moves, "
                      "74 % (75 %)", "limited")
    d.block("ddr", 4, 1, "DDR3 capture", [r"$X$ and $Y$ into the", "acquisition chip:", "256 MiB, 13.7 s"],
            role="problem")
    d.link("shell", "ddr", fa=_f(d, "shell", 1))
    return d


def point_l4():
    d = _design_point("Fits: 77 % of the LUTs with front A (80 %, tight, with front B); 66 % (66 %) after the moves",
                      "good")
    d.block("harm", 1, 1, "Second harmonic", [r"NCO at $nf_0$, mixer, decimator,", "rotation CORDIC: 3,700 LUTs",
                                              "(front B 3,250)"], role="own", colspan=2)
    core, harm = d.blocks["core"], d.blocks["harm"]
    xa, xb = core.x + 0.3 * core.w, core.x + 0.7 * core.w
    d.link("inp", "harm", fa=_f(d, "inp", 1))
    d.link("core", "harm", sa="b", sb="t", fa=0.3, fb=(xa - harm.x) / harm.w, kind="control",
           label=r"$\hat\theta_r$", label_side="left")
    d.link("harm", "core", sa="t", sb="b", fa=(xb - harm.x) / harm.w, fb=0.7)
    return d


def point_l5():
    d = _design_point("Tight: 82 % of the LUTs with front A (87 %, over the limit, with front B); 66 % after the "
                      "moves", "limited",
                      inputs=("CH1 to CH4", ["three signals and", "the reference,", "312.5 MSa/s each"]),
                      front=("Front A", ["four channels:", "7,950 LUTs", "(front B 10,550)"]), front_role="problem")
    d.block("rot2", 2, 1, "Rotations", ["two more rotation", "CORDICs:", "2,300 LUTs"], role="problem")
    d.link("front", "rot2", sa="b", sb="l", label=r"two more $S$", label_at=0)
    d.link("core", "rot2", sa="b", sb="t", fa=0.3, fb=0.3, kind="control", label=r"$\hat\theta_r$",
           label_side="left")
    d.link("rot2", "core", sa="t", sb="b", fa=0.7, fb=0.7)
    return d


def point_sl():
    d = _design_point("Over the limit: 89 % of the LUTs with front A (93 % with front B); still tight after the "
                      "moves, 82 % (83 %)", "bad",
                      shell=["infrastructure,", "stream formatter,", "DAC output stage,", "AUX OUT"])
    d.block("full", 1, 1, "Full scope part", ["kept in place of", "the preview scope"], role="problem", colspan=2)
    d.link("inp", "full", fa=_f(d, "inp", 1))
    d.link("full", "shell", fb=_f(d, "shell", 1))
    return d


# -- Section 7: Step 0 -------------------------------------------------------------------------------------------------

def step_zero():
    d = Diagram(5, 1, cell_w=1.16, cell_h=0.92, gap_x=0.28,
                verdict="Untested: the first step, with the stock FPGA and the model run on a computer",
                verdict_kind="open")
    d.block("tests", 0, 0, "Test signals", ["split source,", "swapped cables,", "terminated input,",
                                            "100 kHz reference"], role="signal")
    d.block("fpga", 1, 0, "Stock FPGA", ["CH1 and CH2", "together at", "625 MSa/s"], role="stock")
    d.block("oos", 2, 0, "OOS", ["transfers the", "records"], role="soft")
    d.block("pc", 3, 0, "Computer", ["the model script", "on the recorded", "samples"], role="host")
    d.block("chk", 4, 0, "Checks", ["stagger and delay,", "calibration,", "front-end noise,", "too wide a chain,",
                                    "clock jitter"], role="host")
    for a, b in (("tests", "fpga"), ("fpga", "oos"), ("oos", "pc"), ("pc", "chk")):
        d.link(a, b)
    return d


# -- Sections 9 and 10: the PLL mode in full, and fractions of the reference -----------------------------------------

def pll_full():
    d = Diagram(4, 3, cell_w=1.52, cell_h=0.80, gap_x=0.36, gap_y=0.40,
                verdict="Fits: 400 LUTs and 1 DSP slice more; a 27.5 kHz loop at 45° margin, locked in 0.12 ms above "
                        "1.5 MHz",
                verdict_kind="good")
    d.block("ref", 0, 0, "CH2", ["reference"], role="signal")
    d.block("r_ch", 1, 0, "Reference chain", [r"mixer at $f_0$,", "decimation; 3.13 µs", "with the angle"],
            role="own")
    d.block("ang", 2, 0, "Angle", [r"$\hat\theta_r$ by the vectoring", "CORDIC: the phase", "detector, ±π"],
            role="own")
    d.block("mon", 3, 0, "Lock and slips", ["error rms over a", "host-set window;", "16-bit turn counter"],
            role="own")
    d.block("out", 0, 1, "Locked output", ["the DDS takes the", "NCO's phase (L3)"], role="own")
    d.block("nco", 1, 1, "NCO", [r"step $K$; lane", "offsets recomputed", "at every update"], role="own")
    d.block("pi", 2, 1, "PI filter", [r"$K_p = f_c$, zero at", r"$f_c/4$; 96-bit", "integrator, 2 DSP"],
            role="own")
    d.block("acq", 1, 2, "Acquisition", [r"crossings preset $K$,", "the FLL follows,", "then the hand-over"],
            role="own")
    d.block("hold", 2, 2, "Hold-over", [r"$|R|$ below the lock", "level: integrator", "frozen"], role="own")
    d.link("ref", "r_ch")
    d.link("r_ch", "ang")
    d.link("ang", "mon")
    d.link("ang", "pi", sa="b", sb="t")
    d.link("pi", "nco", sa="l", sb="r", kind="feedback")
    d.link("nco", "r_ch", sa="t", sb="b", kind="control", label=r"$f_0$")
    d.link("nco", "out", sa="l", sb="r", kind="optional")
    d.link("acq", "nco", sa="t", sb="b", kind="control")
    d.link("hold", "pi", sa="t", sb="b", kind="control")
    return d


def fraction_osc():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40,
                verdict="Fits in the PLL mode: L1 at 72 % of the LUTs with front A, 75 % with front B; a marker fixes "
                        "the branch",
                verdict_kind="good")
    d.block("main", 0, 0, "Main NCO", [r"step $S$, its", "unwrapped", r"phase $U$"], role="own")
    d.block("div", 1, 0, "Divider", [r"$q$ and $r$ from", r"$mS/k$: radix-4,", "29 clocks"], role="own")
    d.block("rat", 2, 0, "Rational NCO", [r"$A$ grows by $q$,", r"and by 1 when $\rho$", r"passes $k$"],
            role="own")
    d.block("mix", 3, 0, "Signal mixer", [r"$e^{-iA}$, then", "the signal's", "chain"], role="own")
    d.block("rot", 4, 0, "Rotation", [r"by $m/k$ times", r"$\hat\theta_r + 2\pi w$"], role="own")
    d.block("tc", 5, 0, "Time constant", [r"$X$ and $Y$ at", r"$m f_r/k$"], role="own")
    d.block("pll", 0, 1, "PLL loop", [r"sets $S$ at every", "output sample"], role="own")
    d.block("sig", 2, 1, "CH1", ["signal at", r"$m f_r/k$"], role="signal")
    d.block("ra", 4, 1, "Reference angle", [r"$\hat\theta_r$; wraps $w$", "counted; branch", "offset by the host"],
            role="own")
    d.block("mark", 5, 1, "Marker", [r"edge at $f_r/k$", r"latches $A$ and $w$", "for the branch"], role="signal")
    for a, b in (("main", "div"), ("div", "rat"), ("rat", "mix"), ("mix", "rot"), ("rot", "tc")):
        d.link(a, b)
    d.link("pll", "main", sa="t", sb="b", kind="control")
    d.link("sig", "mix", sa="r", sb="b")
    d.link("ra", "rot", sa="t", sb="b", kind="control")
    d.link("mark", "ra", sa="l", sb="r", kind="control")
    return d


DIAGRAMS = {
    "lockin_ratio": ratio_form,
    "lockin_wide": wide_chain,
    "lockin_conj": plain_product,
    "lockin_lfx": low_frequency_extension,
    "lockin_simple": simple_lockin,
    "lockin_acq_fll": acquisition_tracking,
    "lockin_pll": pll_mode,
    "lockin_logic": logic_reference,
    "lockin_front_b": front_b,
    "lockin_bwl": limit_20mhz,
    "lockin_rottab": rotation_table,
    "lockin_cal": calibration,
    "lockin_norm": ratio_output,
    "lockin_paths": stream_paths,
    "lockin_rawsr": raw_streams,
    "lockin_mho": mho_outputs,
    "lockin_plo": phase_locked_output,
    "lockin_l2": point_l2,
    "lockin_l4": point_l4,
    "lockin_l5": point_l5,
    "lockin_sl": point_sl,
    "lockin_step0": step_zero,
    "lockin_pll_full": pll_full,
    "lockin_fraction_osc": fraction_osc,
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
