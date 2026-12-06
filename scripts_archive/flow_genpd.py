"""Flow diagrams of the designs in Generator_predistortion_plan.md: where the correction is applied (designs A to D) and
how the harmonics are measured (methods M0 to M4).

Designs: A, a predistorted full-period table played by the stock DDS (Step 0, no gateware); B, harmonic tones beside
an own DDS; C, a code lookup table after the DDS (limited); D, wideband digital predistortion with a memory
polynomial (rejected). Methods: M0, an external spectrum analyser; M1, the generator straight into a channel; M2,
two ranges; M3, behind a diplexer that takes the fundamental out (chosen); M4, online on a free channel. Drawn with
flow_style.py; every figure passes its layout check before it is saved.

Usage: python flow_genpd.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_style import Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"

GEN = ("Generator", ["design A or B,", r"corrections $c_k$"])  # a signal source here: A is stock


def _below(d, keys, dy=0.16):
    """Height just under the lowest of some blocks, for a return path."""
    return min(d.blocks[k].y for k in keys) - dy


# -- Section 2: where the correction is applied ----------------------------------------------------------------------

def design_a():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.30, gap_y=0.46,
                verdict="Chosen for Step 0: no gateware; the upload path is host-tested only, and each new table "
                        "costs a gap of about 0.9 s",
                verdict_kind="good")
    d.block("loop", 0, 0, "Loop software", ["computer or", "RK3399: new", r"table from $c_k$"], role="host")
    d.block("oos", 1, 0, "OOS", ["SCPI upload,", "arbitrary wave"], role="soft")
    d.block("ram", 2, 0, "Carrier RAM", ["8192 samples,", "16 bit,", "one period"], role="memory")
    d.block("dds", 3, 0, "Stock DDS", ["52-bit phase,", "top 13 bits", "address the RAM"], role="stock")
    d.block("chain", 4, 0, "AD9744 and chain", ["filter, AD8009,", "pads, THS3095"], role="signal")
    d.block("meas", 4, 1, "Measurement", ["diplexer, direct", "or two ranges", "(M1 to M3)"], role="signal")
    d.block("ch", 3, 1, "CH1 and CH2", ["harmonics and", "phase reference"], role="stock")
    d.block("rec", 2, 1, "OOS", ["records to", "the computer"], role="soft")
    d.block("fit", 1, 1, "Harmonic fit", [r"at $kf$, referred to", "the fundamental's", "phase"], role="host")
    d.link("loop", "oos")
    d.link("oos", "ram", label="table")
    d.link("ram", "dds")
    d.link("dds", "chain")
    d.link("chain", "meas", sa="b", sb="t")
    d.link("meas", "ch", sa="l", sb="r")
    d.link("ch", "rec", sa="l", sb="r")
    d.link("rec", "fit", sa="l", sb="r")
    d.link("fit", "loop", sa="l", sb="b", kind="feedback", label=r"$m_k$", label_side="left")
    return d


def design_b():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.30, gap_y=0.46,
                verdict="Chosen for an own image: corrections change without a gap and follow a sweep; about 150 LUTs "
                        "and one DSP slice per harmonic",
                verdict_kind="good")
    d.block("acc", 0, 0, "Phase accumulator", ["48 bit, phase", r"$\theta$ of the tone"], role="own")
    d.block("sin", 1, 0, "Sine table", ["quarter wave,", "one BRAM36"], role="own")
    d.block("sum", 2, 0, "Sum and round", ["TPDF dither,", "round to 14 bits"], role="own")
    d.block("dac", 3, 0, "AD9744 and chain", ["14 bit,", "156.25 MSa/s"], role="signal")
    d.block("out", 4, 0, "Output", ["BNC"], role="port")
    d.block("sw", 0, 1, "Loop software", [r"$c_k$ from M0 to M4,", "written as words"], role="soft")
    d.block("tones", 1, 1, "Harmonic tones", [r"phase $k\theta$, table,", r"times $c_k$; $k$ = 2 to $K$"],
            role="own")
    d.link("acc", "sin")
    d.link("sin", "sum")
    d.link("sum", "dac")
    d.link("dac", "out")
    d.link("acc", "tones", sa="b", sb="t", fa=0.5, fb=0.25)
    d.link("sw", "tones", kind="control")
    d.link("tones", "sum", sa="r", sb="b")
    return d


def design_c():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.30, gap_y=0.46,
                verdict="Limited: memoryless, so the filter caps the H2 cancellation at 40 dB at 5 MHz and 19 dB "
                        "at 20 MHz",
                verdict_kind="limited")
    d.block("dds", 0, 0, "DDS", ["any waveform,", "14-bit codes"], role="own")
    d.block("lut", 1, 0, "Code lookup", ["16384 × 14 bit,", "seven BRAM36,", "integer outputs"], role="problem")
    d.block("dac", 2, 0, "AD9744", ["14 bit"], role="signal")
    d.block("flt", 3, 0, "Filter", ["ninth-order", "elliptic: ripple", "and dispersion"], role="problem")
    d.block("amp", 4, 0, "Amplifiers", ["AD8009 and", "THS3095: the", "nonlinearity"], role="signal")
    d.block("cal", 1, 1, "Calibration", ["slow ramp or", "low frequency;", "inverse table"], role="soft")
    d.link("dds", "lut")
    d.link("lut", "dac")
    d.link("dac", "flt")
    d.link("flt", "amp")
    d.link("cal", "lut", sa="t", sb="b", kind="control")
    return d


def design_d():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.30, gap_y=0.46,
                verdict="Rejected: the observing channel is no cleaner than the generator, and for one tone the "
                        "design reduces to B",
                verdict_kind="bad")
    d.block("src", 0, 0, "DDS or data", ["any signal,", "broadband"], role="own")
    d.block("dpd", 1, 0, "Predistorter", ["memory", "polynomial,", "many DSP slices"], role="own")
    d.block("dac", 2, 0, "AD9744 and chain", ["14 bit,", "156.25 MSa/s"], role="signal")
    d.block("out", 3, 0, "Output", ["BNC"], role="port")
    d.block("obs", 2, 1, "Observing channel", ["CH1 at 1.25 GSa/s;", "its own harmonics", "enter the model"],
            role="problem")
    d.block("fitm", 1, 1, "Model fit", ["software on", "long records"], role="soft")
    d.link("src", "dpd")
    d.link("dpd", "dac")
    d.link("dac", "out")
    d.link("dac", "obs", sa="b", sb="t")
    d.link("obs", "fitm", sa="l", sb="r")
    d.link("fitm", "dpd", sa="t", sb="b", kind="feedback", label="coefficients", label_side="left")
    return d


# -- Section 4: how the harmonics are measured -----------------------------------------------------------------------

def _loop_back(d, src, dst="gen", label=r"$c_k$"):
    """Return path from a block on the right, under the row, back up into the generator."""
    a, b = d.blocks[src], d.blocks[dst]
    y = _below(d, [k for k in d.blocks], dy=0.20)
    d.link(src, dst, sa="b", sb="b", kind="feedback",
           via=[(a.x + a.w / 2, y), (b.x + b.w / 2, y)], label=label, label_at=1)


def method_m0():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, bottom_extra=0.30,
                verdict="Reference method, not self-contained: one calibration per setting, and no tracking of drift",
                verdict_kind="limited")
    d.block("gen", 0, 0, *GEN, role="signal")
    d.block("notch", 1, 0, "Notch", ["optional: keeps", "the analyser's", "mixer linear"], role="signal")
    d.block("sa", 2, 0, "Spectrum analyser", ["outside the scope;", "its own harmonics", "set the floor"],
            role="host")
    d.block("pc", 3, 0, "Computer", [r"reads $H_k$,", r"computes $c_k$"], role="host")
    d.link("gen", "notch")
    d.link("notch", "sa")
    d.link("sa", "pc")
    _loop_back(d, "pc")
    return d


def method_m1():
    d = Diagram(4, 1, cell_w=1.40, cell_h=0.74, gap_x=0.42, bottom_extra=0.30,
                verdict="Limited: converges to minus the scope's own harmonics (in the model, $-62.5$ dBc from "
                        "$-60$ dBc)",
                verdict_kind="limited")
    d.block("gen", 0, 0, *GEN, role="signal")
    d.block("term", 1, 0, "50 Ω load", ["feed-through", "at CH1"], role="signal")
    d.block("ch1", 2, 0, "CH1", ["front end and ADC", "add their own", "harmonics"], role="problem")
    d.block("fit", 3, 0, "Harmonic fit", [r"$m_k = g_k + s_k$,", "driven to zero"], role="soft")
    d.link("gen", "term")
    d.link("term", "ch1")
    d.link("ch1", "fit")
    _loop_back(d, "fit")
    return d


def method_m2():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.34, gap_y=0.40, bottom_extra=0.42,
                verdict="Open: removes only the scope's part after its range gain, and only if that part follows "
                        "the scaling law",
                verdict_kind="open")
    d.block("gen", 0, 0, *GEN, role="signal", rowspan=2)
    d.block("tee", 1, 0, "Tee", ["two equal", "branches"], role="signal", rowspan=2)
    d.block("ch1", 2, 0, "CH1", ["signal at", "−2.7 dBFS"], role="stock")
    d.block("ch2", 2, 1, "CH2 or a second", ["range: −8.7 dBFS"], role="stock")
    d.block("sep", 3, 0, "Separation", ["by the scaling", "law; keeps the", "stage before", "the range gain"],
            role="problem", rowspan=2)
    d.block("fit", 4, 0, "Loop", [r"$\hat g_k$ driven", "to zero"], role="soft", rowspan=2)
    d.link("gen", "tee")
    yc1 = d.blocks["ch1"].y + d.blocks["ch1"].h / 2
    yc2 = d.blocks["ch2"].y + d.blocks["ch2"].h / 2
    tee, sep = d.blocks["tee"], d.blocks["sep"]
    d.link("tee", "ch1", fa=(yc1 - tee.y) / tee.h)
    d.link("tee", "ch2", fa=(yc2 - tee.y) / tee.h)
    d.link("ch1", "sep", fb=(yc1 - sep.y) / sep.h)
    d.link("ch2", "sep", fb=(yc2 - sep.y) / sep.h)
    d.link("sep", "fit")
    _loop_back(d, "fit")
    return d


def method_m3():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.34, gap_y=0.40, bottom_extra=0.42,
                verdict="Chosen: one passive part; in the model the generator's harmonics end near $-118$ dBc",
                verdict_kind="good")
    d.block("gen", 0, 0, *GEN, role="signal", rowspan=2)
    d.block("tee", 1, 0, "Splitter", ["resistive,", "50 Ω"], role="signal", rowspan=2)
    d.block("dip", 2, 0, "Diplexer", ["fundamental into", "50 Ω, harmonics", "pass"], role="signal")
    d.block("ch2", 2, 1, "CH2", ["phase reference"], role="stock")
    d.block("ch1", 3, 0, "CH1", ["sensitive range:", "harmonics fill it"], role="stock")
    d.block("fit", 4, 0, "Harmonic fit", [r"on CH1, phase", "from CH2"], role="soft", rowspan=2)
    d.link("gen", "tee")
    tee, fit = d.blocks["tee"], d.blocks["fit"]
    yd = d.blocks["dip"].y + d.blocks["dip"].h / 2
    y2 = d.blocks["ch2"].y + d.blocks["ch2"].h / 2
    d.link("tee", "dip", fa=(yd - tee.y) / tee.h)
    d.link("tee", "ch2", fa=(y2 - tee.y) / tee.h)
    d.link("dip", "ch1")
    d.link("ch1", "fit", fb=(yd - fit.y) / fit.h)
    d.link("ch2", "fit", fb=(y2 - fit.y) / fit.h, kind="control")
    _loop_back(d, "fit")
    return d


def method_m4():
    d = Diagram(5, 2, cell_w=1.16, cell_h=0.70, gap_x=0.34, gap_y=0.40, bottom_extra=0.42,
                verdict="Optional: follows drift during a measurement; needs design B and a free channel",
                verdict_kind="good")
    d.block("gen", 0, 0, "Generator", ["design B in an", "own image"], role="own", rowspan=2)
    d.block("tap", 1, 0, "Tap", ["coupler or", "resistive tap"], role="signal", rowspan=2)
    d.block("dut", 2, 0, "Experiment", ["device under", "test"], role="signal")
    d.block("dip", 2, 1, "Diplexer", ["fundamental", "taken out"], role="signal")
    d.block("ch", 3, 1, "Free channel", ["CH2 to CH4"], role="stock")
    d.block("dem", 4, 1, "Demodulators", [r"at $kf$, in the", "own image"], role="own")
    tap = d.blocks["tap"]
    y0 = d.blocks["dut"].y + d.blocks["dut"].h / 2
    y1 = d.blocks["dip"].y + d.blocks["dip"].h / 2
    d.link("gen", "tap")
    d.link("tap", "dut", fa=(y0 - tap.y) / tap.h)
    d.link("tap", "dip", fa=(y1 - tap.y) / tap.h)
    d.link("dip", "ch")
    d.link("ch", "dem")
    _loop_back(d, "dem", label=r"slow update of $c_k$")
    return d


DIAGRAMS = {
    "genpd_a": design_a,
    "genpd_b": design_b,
    "genpd_c": design_c,
    "genpd_d": design_d,
    "genpd_m0": method_m0,
    "genpd_m1": method_m1,
    "genpd_m2": method_m2,
    "genpd_m3": method_m3,
    "genpd_m4": method_m4,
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
