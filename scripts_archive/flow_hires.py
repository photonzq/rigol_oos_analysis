"""Flow diagrams of the high-resolution designs: OOS_lockin_watch.md, Section 5.14, and
DDC_and_hires_implementation_plan.md, Section 6.5 (same designs, same image files).

Designs: the boxcar mode in front of the scope part's record writer, with the trigger on raw or filtered samples;
three boxcars in cascade; the digitizer chain of the DDC plan's Section 3 in the same place; a one-stage multiplier
FIR at the ADC rate (ruled out); a software boxcar on hardware segments with the stock FPGA; the stock FPGA's dormant
FIR. Drawn with flow_style.py; every figure passes its layout check before it is saved.

Usage: python flow_hires.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_style import Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def boxcar_mode():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.46,
                verdict="Fits: 1,300 LUTs and no DSP slice; the scope image takes 66–74 % of the LUTs (H1–H3)",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s,", "8 samples per", "6.4 ns clock"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["deserialiser,", "lane order for", "the channel mode"], role="own")
    d.block("box", 2, 0, "Boxcar", ["adder tree and", "4 accumulators,", r"$R$ = 2 to 65,536"], role="own")
    d.block("pack", 3, 0, "Packer", ["8 words of 16 bit", "per write,", "word strobe"], role="own")
    d.block("wr", 4, 0, "Record writer", ["pre-trigger ring,", "frames, header", r"with $R$ and $n_t$"],
            role="own")
    d.block("ddr", 5, 0, "DDR3", ["frames of", "16-bit words"], role="memory")
    d.block("trig", 2, 1, "Trigger", ["all types, on raw", "samples or, as an", "option, filtered"], role="own")
    d.block("dma", 4, 1, "DMA over PCIe", ["records to", "the RK3399"], role="port")
    d.block("oos", 5, 1, "OOS display", ["time axis", r"from $R$ and $n_t$"], role="soft")
    d.link("adc", "cap")
    d.link("cap", "box")
    d.link("box", "pack")
    d.link("pack", "wr")
    d.link("wr", "ddr")
    d.link("cap", "trig", sa="b", sb="l", fa=0.5, fb=0.65, label="raw")
    d.link("pack", "trig", sa="b", sb="r", fa=0.35, fb=0.65, label="filtered", kind="optional")
    wr, trig = d.blocks["wr"], d.blocks["trig"]
    d.link("trig", "wr", sa="r", sb="b", fa=0.3, fb=0.3, kind="control", label="trigger,\n" + r"$n_t$",
           via=[(wr.x - 0.12, trig.y + 0.3 * trig.h), (wr.x - 0.12, wr.y - 0.13), (wr.x + 0.3 * wr.w, wr.y - 0.13)],
           label_at=1, label_side="left")
    d.link("ddr", "dma", sa="b", sb="t", fa=0.5, fb=0.75)
    d.link("dma", "oos")
    return d


def three_boxcars():
    d = Diagram(6, 1, cell_w=1.02, cell_h=0.78, gap_x=0.24,
                verdict="Not counted: aliases fall three times as far in decibels as with one boxcar",
                verdict_kind="open")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("b1", 1, 0, "Boxcar", ["first stage,", r"$R$ samples"], role="own")
    d.block("b2", 2, 0, "Boxcar", ["second stage,", r"$R$ samples"], role="own")
    d.block("b3", 3, 0, "Boxcar", ["third stage,", r"$R$ samples"], role="own")
    d.block("dec", 4, 0, r"Keep one in $R$", ["output rate", r"$f_\mathrm{ch}/R$"], role="own")
    d.block("wr", 5, 0, "Record writer", ["as in the", "boxcar mode"], role="own")
    for a, b in (("cap", "b1"), ("b1", "b2"), ("b2", "b3"), ("b3", "dec"), ("dec", "wr")):
        d.link(a, b)
    return d


def full_chain():
    d = Diagram(6, 1, cell_w=1.02, cell_h=0.95, gap_x=0.24,
                verdict="Fits: 75 % of the LUTs (H4); 82 %, tight, with the stock features (H5); 75 % again with "
                        "its adders in DSP slices",
                verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("poly", 1, 0, "Polyphase CIC", ["5 stages, by 8,", "4 or 2 to one", "sample per clock"], role="own")
    d.block("cic", 2, 0, "CIC", ["5 stages,", "rate change", r"$R_\mathrm{CIC}$"], role="own")
    d.block("fir", 3, 0, "FIR by 2", ["48 taps, or", "a 47-tap", "half-band"], role="own")
    d.block("pack", 4, 0, "Packer", ["16-bit words,", "word strobe"], role="own")
    d.block("wr", 5, 0, "Record writer", ["trigger, frames,", "DDR3 and DMA", "as in the", "boxcar mode"],
            role="own")
    for a, b in (("cap", "poly"), ("poly", "cic"), ("cic", "fir"), ("fir", "pack"), ("pack", "wr")):
        d.link(a, b)
    return d


def fir_full_rate():
    d = Diagram(5, 1, cell_w=1.25, cell_h=1.05, gap_x=0.30,
                verdict="Ruled out: about 55 DSP slices for 60 dB whatever the decimation, and N samples per "
                        "channel",
                verdict_kind="bad")
    d.block("cap", 0, 0, "ADC capture", ["8 samples", "per clock"], role="own")
    d.block("fir", 1, 0, "One-stage FIR", [r"$N = 13.6\,R$ taps", "for 60 dB, edge 0.4,", "at the ADC rate"],
            role="problem")
    d.block("mem", 2, 0, "Sample store", [r"$N$ samples per", "channel: 6 BRAM36", r"at $R$ = 1,024"],
            role="problem")
    d.block("dec", 3, 0, r"Keep one in $R$", ["output rate", r"$f_\mathrm{ch}/R$"], role="own")
    d.block("wr", 4, 0, "Record writer", ["as in the", "boxcar mode"], role="own")
    d.link("cap", "fir")
    d.link("fir", "mem", both=True, label="taps")
    d.link("mem", "dec")
    d.link("dec", "wr")
    return d


def stock_software():
    d = Diagram(6, 1, cell_w=1.02, cell_h=0.95, gap_x=0.24,
                verdict="Works today, with limits: R times more raw samples per frame, and the full rate only",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("seg", 1, 0, "Stock FPGA", ["hardware frames,", "0.8 ns stamps,", "full rate"], role="stock")
    d.block("ddr", 2, 0, "DDR3", ["e.g. 7,680 frames", "of 16,000", "samples"], role="memory")
    d.block("rd", 3, 0, "PCIe read", ["280 to", "340 MB/s"], role="port")
    d.block("box", 4, 0, "Boxcar", [r"of $R$ per frame,", "in software"], role="soft")
    d.block("disp", 5, 0, "OOS display", ["high-resolution", "frames"], role="soft")
    for a, b in (("adc", "seg"), ("seg", "ddr"), ("ddr", "rd"), ("rd", "box"), ("box", "disp")):
        d.link(a, b)
    return d


def stock_fir():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.85, gap_x=0.30, gap_y=0.42,
                verdict="Untested: could protect a decimation of up to about 16, and only if it sits before the "
                        "divider",
                verdict_kind="open")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("fir", 1, 0, "Dormant FIR", ["16 taps, polyphase,", "4 lanes; its place", "is not measured"],
            role="problem")
    d.block("dec", 2, 0, "Divider", ["keeps one", r"sample in $N$"], role="stock")
    d.block("rec", 3, 0, "Stock record", ["16-bit words"], role="stock")
    d.block("read", 4, 0, "PCIe read", ["to OOS"], role="port")
    d.block("oos", 1, 1, "OOS", ["loads the 16", "coefficients"], role="soft")
    d.link("adc", "fir")
    d.link("fir", "dec")
    d.link("dec", "rec")
    d.link("rec", "read")
    d.link("oos", "fir", sa="t", sb="b", kind="control", label="coefficients")
    return d


DIAGRAMS = {
    "hires_boxcar_mode": boxcar_mode,
    "hires_three_boxcars": three_boxcars,
    "hires_full_chain": full_chain,
    "hires_fir_full_rate": fir_full_rate,
    "hires_stock_software": stock_software,
    "hires_stock_fir": stock_fir,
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
