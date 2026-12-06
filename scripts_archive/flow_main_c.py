"""Flow diagrams of the designs in OOS_lockin_watch.md, Section 5.15 (an FFT for the scope mode): OOS's spectrum
analyser as it is, the software improvements with the stock FPGA, the GPU route, and the two FPGA designs beside the
scope part, A (a record co-processor) and B (a live zoom FFT); and for the Welch PSD: the PSD mode on the RK3399, the
logarithmic axis joined from OOS's halving steps, the ladder of averaging ratios in a custom image, and the
cross-spectrum of two channels.

One function per design returns a Diagram drawn with flow_style.py. Every figure passes its layout check before it
is saved; the images carry no equation, figure or section numbers, which the captions in the note give.

Usage: python flow_main_c.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_style import Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def chain(d, keys, kind="data"):
    for a, b in zip(keys[:-1], keys[1:]):
        d.link(a, b, kind=kind)


def oos_spectrum():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40, legend_rows=3,
                verdict="Existing: every step in software on the RK3399; record time, reading and transform set the "
                        "update rate",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("rec", 1, 0, "Record", ["stock writer,", r"up to $2^{23}$", "samples read"], role="memory")
    d.block("pcie", 2, 0, "PCIe read", ["after the", "record: 280–", "340 MB/s"], role="port")
    d.block("half", 3, 0, "Halving", ["binomial", "1-4-6-4-1 steps;", "droop divided out"], role="soft")
    d.block("seg", 4, 0, "Welch segments", ["windows up to", r"$2^{17}$, padded", "up to eight times"],
            role="soft")
    d.block("fft", 5, 0, "FFT", ["radix-2, double,", "scalar; at most", r"$2^{19}$ points"], role="soft")
    d.block("alias", 1, 1, "Aliases", ["the divider keeps", r"one sample in $N$,", "unfiltered"], role="problem")
    d.block("disp", 5, 1, "Analysis", ["detectors, holds,", "lines, markers,", "waterfall"], role="soft")
    chain(d, ["adc", "rec", "pcie", "half", "seg", "fft"])
    d.link("fft", "disp", sa="b", sb="t")
    d.link("alias", "rec", sa="t", sb="b", kind="control")
    return d


def software_steps():
    d = Diagram(6, 1, cell_w=1.02, cell_h=1.06, gap_x=0.24,
                verdict="Recommended first: no gateware and every DHO gains; none of the gains is measured on the A72 "
                        "yet",
                verdict_kind="good")
    d.block("rec", 0, 0, "Record", ["stock writer"], role="memory")
    d.block("pcie", 1, 0, "PCIe read", ["280–340 MB/s"], role="port")
    d.block("seg", 2, 0, "Segments", ["all of a long", "record; RBW", "matched to the", "display"], role="soft")
    d.block("fft", 3, 0, "FFT", ["NEON, real", "input, single", "precision:", "−132 dB rounding"], role="soft")
    d.block("cores", 4, 0, "Both A72 cores", ["segments in", "parallel while", "the next record", "is read"],
            role="soft")
    d.block("disp", 5, 0, "Analysis", ["as in OOS", "today"], role="soft")
    chain(d, ["rec", "pcie", "seg", "fft", "cores", "disp"])
    return d


def gpu_route():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.90, gap_x=0.28, gap_y=0.40,
                verdict="Possible with GLES 3.1 compute shaders, but no large gain over NEON on the A72; the GPU "
                        "suits the colouring",
                verdict_kind="limited")
    d.block("rec", 0, 0, "Record", ["read over PCIe"], role="memory")
    d.block("cpu", 1, 0, "A72 cores", ["segments and", "windows"], role="soft")
    d.block("gpu", 2, 0, "Mali-T860 MP4", ["FFT as compute", "shaders in the", "oos-gpu helper"], role="soft")
    d.block("mem", 3, 0, "LPDDR4", ["each pass reads", "and writes all", "N points"], role="problem")
    d.block("disp", 4, 0, "Display", ["waterfall colour", "on the GPU: the", "better use"], role="soft")
    d.block("busy", 2, 1, "GPU time", ["9–13 ms of each", "33 ms frame on", "the panel already"], role="problem")
    d.block("cl", 3, 1, "Other routes", ["OpenCL only with", "Rusticl built in;", "no Vulkan"], role="problem")
    chain(d, ["rec", "cpu", "gpu"])
    d.link("gpu", "mem", both=True)
    d.link("mem", "disp")
    d.link("busy", "gpu", sa="t", sb="b", kind="control")
    return d


def coprocessor_a():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40, legend_rows=3,
                verdict=r"Fits beside the scope part: 75–76 % of the LUTs up to $N$ = 4,096; tight at 8,192 on block "
                        "RAM",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("scope", 1, 0, "Scope part", ["trigger, frames,", "record writer"], role="own")
    d.block("ddr", 2, 0, "Record", ["in the DDR3,", "read path of", "the scope part"], role="memory")
    d.block("rd", 3, 0, "Record reader", ["segment hop,", "selectors;", "500 LUTs"], role="own")
    d.block("fft", 4, 0, "FFT engine", ["radix-2², one", "sample a clock;", r"window, $|X|^2$"], role="own")
    d.block("acc", 5, 0, "Accumulator", ["power and max", "per bin; 350", "LUTs, 1–8", "BRAM36"], role="own")
    d.block("hr", 1, 1, "High resolution", ["optional, in front", "of the writer:", "no aliases"], role="own")
    d.block("oos", 4, 1, "OOS", ["detectors, lines,", "markers, display"], role="soft")
    d.block("dma", 5, 1, "PCIe DMA", [r"$N/2$ bins a", "record, not the", "record itself"], role="port")
    chain(d, ["adc", "scope", "ddr", "rd", "fft", "acc"])
    d.link("acc", "dma", sa="b", sb="t")
    d.link("dma", "oos", sa="l", sb="r")
    d.link("hr", "scope", sa="t", sb="b", kind="optional")
    return d


def zoom_fft_b():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40, legend_rows=3,
                verdict="Limited: beside the scope only with the front's adders in DSP slices, 78–79 %; an analyser "
                        "image does more",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("front", 1, 0, "Wideband front", [r"oscillator at $f_c$,", "CIC, half-band:", "78.125 MSa/s"],
            role="own")
    d.block("fft", 2, 0, "FFT engine", ["no gaps, a span", "of 62.5 MHz", "anywhere"], role="own")
    d.block("avg", 3, 0, "Average or hold", ["38,147 spectra", "a second at", r"$N$ = 4,096"], role="own")
    d.block("dma", 4, 0, "PCIe DMA", ["a few tens of", "traces a second"], role="port")
    d.block("oos", 5, 0, "OOS", ["traces and", "markers"], role="soft")
    d.block("scope", 0, 1, "Scope part", ["kept beside it,", "29,382 LUTs"], role="own")
    d.block("lut", 1, 1, "Adders in LUTs", ["with them in LUTs", "the image takes", "86 %: over"], role="problem")
    chain(d, ["adc", "front", "fft", "avg", "dma", "oos"])
    d.link("adc", "scope", sa="b", sb="t")
    d.link("lut", "front", sa="t", sb="b", kind="control")
    return d


def psd_mode():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40, legend_rows=2,
                verdict="Take: a density unit, every segment and the average across records, all in software",
                verdict_kind="good")
    d.block("rec", 0, 0, "Record", ["stock writer,", "read after it", "is complete"], role="memory")
    d.block("pcie", 1, 0, "PCIe read", ["the whole", "record"], role="port")
    d.block("seg", 2, 0, "Segments", ["every one,", "half-overlapping,", "no padding"], role="soft")
    d.block("fft", 3, 0, "FFT", ["window and", r"$|X|^2$ per", "segment"], role="soft")
    d.block("dens", 4, 0, "Density", ["power divided", "by the RBW:", r"V$^2$/Hz"], role="soft")
    d.block("avg", 5, 0, "Average", ["across records,", "as the trace", "averaging does"], role="soft")
    d.block("disp", 5, 1, "Display", [r"V/$\sqrt{\mathrm{Hz}}$ or", r"dBV/$\sqrt{\mathrm{Hz}}$;", "SCPI"],
            role="soft")
    chain(d, ["rec", "pcie", "seg", "fft", "dens", "avg"])
    d.link("avg", "disp", sa="b", sb="t")
    return d


def log_axis():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40, legend_rows=2,
                verdict="Limited with stock records: the density is true only where the record's rate covers the "
                        "bandwidth",
                verdict_kind="limited")
    d.block("rec", 0, 0, "Record", ["stock writer,", "read over PCIe"], role="memory")
    d.block("s0", 1, 0, "Full rate", ["short segments", "for the top", "decades"], role="soft")
    d.block("s1", 2, 0, "Halving steps", ["each a record at", "half the rate for", "the next octave"], role="soft")
    d.block("w", 3, 0, "Welch per band", ["segments that", "resolve each", "octave"], role="soft")
    d.block("join", 4, 0, "Join", ["each band from", "the stage with", "most segments"], role="soft")
    d.block("disp", 5, 0, "Display", ["density on a", "logarithmic", "axis"], role="soft")
    d.block("fold", 0, 1, "Stock divider", ["one sample in N,", "unfiltered: the", "white floor folds"],
            role="problem")
    chain(d, ["rec", "s0", "s1", "w", "join", "disp"])
    d.link("fold", "rec", sa="t", sb="b", kind="control")
    return d


def rate_ladder():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.92, gap_x=0.24, gap_y=0.40, legend_rows=3,
                verdict="Take in a custom image: true density from the lowest band up to the analog bandwidth",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["one channel", "at the full rate"], role="stock")
    d.block("box", 1, 0, "Boxcar", ["averages R", "samples before", "the writer"], role="own")
    d.block("rec", 2, 0, "Record", ["one per ratio,", "a band each"], role="memory")
    d.block("dma", 3, 0, "PCIe DMA", ["records to", "the RK3399"], role="port")
    d.block("w", 4, 0, "Welch per band", ["each band up", "to a tenth of", "its output rate"], role="soft")
    d.block("join", 5, 0, "Join", ["bands on a", "logarithmic", "axis"], role="soft")
    d.block("oos", 1, 1, "OOS sets R", ["large for the", "lowest band,", "smaller upward"], role="soft")
    d.block("disp", 5, 1, "Display", ["the true", "density"], role="soft")
    chain(d, ["adc", "box", "rec", "dma", "w", "join"])
    d.link("oos", "box", sa="t", sb="b", kind="control", label="ratio")
    d.link("join", "disp", sa="b", sb="t")
    return d


def cross_spectrum():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40, legend_rows=1,
                verdict="Take, optional: two channels on one input average the scope's own noise away, band by band",
                verdict_kind="good")
    d.block("in", 0, 0, "Input", ["on both", "channels"], role="signal", rowspan=2)
    d.block("b1", 1, 0, "Boxcar", ["same ratio on", "both channels;", "1 when stock"], role="own")
    d.block("b2", 1, 1, "Boxcar", ["same ratio on", "both channels;", "1 when stock"], role="own")
    d.block("c1", 2, 0, "Channel 1", ["record,", "segments, FFT"], role="soft")
    d.block("c2", 2, 1, "Channel 2", ["record,", "segments, FFT"], role="soft")
    d.block("x", 3, 0, "Cross-spectrum", [r"$X_1 X_2^{*}$ per", "segment"], role="soft", rowspan=2)
    d.block("avg", 4, 0, "Average, join", ["uncorrelated", "noise falls;", "bands joined on", "a log axis"],
            role="soft", rowspan=2)
    d.block("disp", 5, 0, "Density", ["below one", "channel's floor"], role="soft", rowspan=2)
    # the channel blocks' centres as fractions of the two-row blocks' height, so that the arrows run straight
    full = 2 * d.ch + d.gy
    hi, lo = (1.5 * d.ch + d.gy) / full, (0.5 * d.ch) / full
    d.link("in", "b1", fa=hi)
    d.link("in", "b2", fa=lo)
    d.link("b1", "c1")
    d.link("b2", "c2")
    d.link("c1", "x", fb=hi)
    d.link("c2", "x", fb=lo)
    chain(d, ["x", "avg", "disp"])
    return d


def legend_room(d):
    """Problem text if the space reserved for the legend holds fewer rows than the legend needs."""
    n = len(d.used_roles) + len(d.used_lines)
    ncol = d.legend_columns or (3 if n > 4 else max(1, n))
    rows = -(-n // ncol)
    if d.legend_h < 0.06 + 0.17 * rows - 1e-6:
        return f"legend needs {rows} rows, legend_rows is too small"
    return None


DIAGRAMS = {
    "mn_5_15_oos": oos_spectrum,
    "mn_5_15_sw": software_steps,
    "mn_5_15_gpu": gpu_route,
    "mn_5_15_a": coprocessor_a,
    "mn_5_15_b": zoom_fft_b,
    "mn_5_15_psd": psd_mode,
    "mn_5_15_logaxis": log_axis,
    "mn_5_15_ladder": rate_ladder,
    "mn_5_15_xspec": cross_spectrum,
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
