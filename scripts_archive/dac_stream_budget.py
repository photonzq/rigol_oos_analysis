"""Streaming analog output through the generator's DAC (S models): what a stream from the host costs on top of the
feature images, and what it can carry. Section 6.7 (Eq. 33) and Figure 69 of DDC_and_hires_implementation_plan.md.

The stream enters through the PCIe DMA's host-to-card channel, which the infrastructure's XDMA (one channel each way)
already contains, and reaches the DAC output stage's source selection:
- a host-stream block: clock-crossing FIFO in block RAM, packet header, unpacking, timed start against the 48-bit clock
  count, underrun count, status packet, host registers;
- for streams below the full rate, a narrowband up-converter (DUC), the narrowband DDC's decimator run backwards: an
  interpolating 48-tap FIR by 2 and a five-stage CIC interpolator by R_CIC for I and Q, so that the host sends
  f_clk / (2 R_CIC) = 19.1 kSa/s to 4.88 MSa/s complex; the DAC output stage's IF modulator (Eq. 14) shifts it up;
- for a 78.125 MSa/s complex stream, a wideband DUC: one half-band interpolator by 2 for I and Q;
- for full-rate streams that must survive long stalls of the host, the FPGA-side DDR3 as playback buffer.
Counting rules and allowance as in dhr_budget.py (Eqs. 16-19); lock-in variants from dhr_shared_front.py; the preview
scope from preview_scope_budget.py. Nothing here is a synthesis result.
"""

import sys
from math import ceil
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the sibling budget scripts of this archive
import dhr_budget as d  # noqa: E402
import dhr_shared_front as sf  # noqa: E402

DEVICE = sf.DEVICE
F_CLK = 156.25e6


def host_stream_items():
    return [
        ("Clock-crossing FIFO from the DMA's host-to-card stream, 4,096 x 64 bit (32 KiB)", d.bram(4096, 64)),
        ("FIFO pointers in Gray code and their synchronisers, 2 x 13 bit",
         d.add(d.times(2, d.adder(13)), d.reg(52), d.lump(30, 0))),
        ("Packet header: format, rate, start time, sequence number", d.add(d.reg(128), d.lump(100, 60))),
        ("Unpacking 64-bit words into 4 x 16-bit or 2 x (16+16)-bit samples", d.add(d.mux(4, 32), d.lump(30, 40))),
        ("Timed start: the 48-bit clock count against the requested start", d.add(d.comparator(48), d.reg(48))),
        ("Rate strobe for interpolated streams, 16-bit counter", d.adder(16)),
        ("Underruns: detection, 32-bit count, output held at zero", d.add(d.adder(32), d.mux(2, 32), d.lump(20, 10))),
        ("Sample counter of the stream, 48 bit", d.adder(48)),
        ("Status packet into the card-to-host stream (start, underruns)", d.lump(60, 100)),
        ("Host registers, 8 x 32 bit, with read-back", d.add(d.reg(256), d.mux(8, 32))),
    ]


def duc_narrow_items():
    return [
        ("Input selection: host stream or a DDC's output, 2:1 of 32 bit", d.mux(2, 32)),
        ("Interpolating FIR by 2, 48 taps, time-shared, symmetric pairs, I and Q", d.dsp(2)),
        ("FIR data and coefficients, 512 x 36 bit", d.bram(512, 36)),
        ("FIR control", d.lump(120, 120)),
        ("CIC combs at the low rate, one time-shared 24-bit subtractor each for I and Q, control",
         d.add(d.times(2, d.adder(24)), d.lump(40, 20))),
        ("CIC integrators at 156.25 MHz, widths 22/33/44/55/66 bit, I and Q", d.times(2, d.adder(220))),
        ("Programmable scaling, 18 of the bits in 4-bit steps, I and Q", d.times(2, d.mux(16, 18))),
        ("Rounding to 16 bit, I and Q", d.lump(30, 32)),
        ("Control", d.lump(30, 30)),
    ]


def duc_wide_items():
    return [
        ("Half-band interpolator by 2, 47 taps: 12 products per input sample with symmetric pairs, I and Q",
         d.dsp(12)),
        ("Delay lines, 2 x 36 bit x 24 taps", d.times(2, d.srl(36, 32))),
        ("Coefficients, 12 x 18 bit", d.reg(216)),
        ("Control", d.lump(100, 100)),
    ]


def ddr3_playback_items():
    """Playback ring beside the DDR3 capture logic, in images that already have the DDR3."""
    return [
        ("Read and write addresses of the playback ring, 2 x 32 bit", d.times(2, d.adder(32))),
        ("Burst FIFO, 512 x 128 bit", d.bram(512, 128)),
        ("Control", d.lump(60, 60)),
    ]


def print_items(title, items):
    print(f"\n{title}")
    print("| Item | LUTs | Flip-flops | DSP48E1 | BRAM36 |")
    print("|---|---|---|---|---|")
    for n, p in items:
        print(f"| {n} | {p[0]} | {p[1]} | {p[2]} | {p[3]:g} |")
    s = sf.total(items)
    print(f"| Sum of the items | {s[0]} | {s[1]} | {s[2]} | {s[3]:g} |")
    blk = d.allowed(s)
    print(f"Block by Eq. (19): {blk}")
    return blk


def main():
    hs = print_items("Host stream into the DAC", host_stream_items())
    dn = print_items("Narrowband DUC, I and Q", duc_narrow_items())
    dw = print_items("Wideband DUC: half-band by 2, I and Q", duc_wide_items())
    pb = print_items("DDR3 playback beside the capture logic", ddr3_playback_items())
    ddr3_new = d.add(d.DDR3_X16, d.B["DDR3 capture logic"])
    print(f"\nDDR3 controller and buffer logic where the image has none: {ddr3_new}")

    bl = sf.blocks()
    lock = sf.lockin_images(bl)
    base = sf.lockin_base()
    lock_a = d.add(base, lock["(a) 4 narrowband DDCs (plan)"])
    lock_h = d.add(base, lock["(h) 1 shared real front at 0 Hz, every channel mode + 4 back ends"])
    lock_i = d.add(base, lock["(i) the same, front adds in DSP slices"])
    d3 = d.add(d.INFRASTRUCTURE, d.DDR3_X16, d.B["wideband DDC"], d.B["stream formatter"], d.B["DDR3 capture logic"],
               sf.PREVIEW)
    stream = d.add(hs, dn)
    cases = [
        ("Lock-in (a), 4 narrowband DDCs", lock_a, stream, "stream + narrowband DUC"),
        ("Lock-in (h), shared real front", lock_h, stream, "stream + narrowband DUC"),
        ("Lock-in (h), full rate through the DDR3", lock_h, d.add(stream, ddr3_new), "stream + DUC + DDR3"),
        ("Lock-in (i), full rate through the DDR3", lock_i, d.add(stream, ddr3_new), "stream + DUC + DDR3"),
        ("DDC receiver as transceiver", d3, d.add(d.B["DAC output stage"], hs, dw, pb),
         "DAC output stage + stream + wideband DUC + DDR3 playback"),
        ("DDC receiver as transceiver, both DUCs", d3, d.add(d.B["DAC output stage"], hs, dw, dn, pb),
         "the same + narrowband DUC"),
    ]
    print("\n| Image | Without the stream | Added | With the stream | Verdict |")
    print("|---|---|---|---|---|")
    rows = []
    for name, b, extra, what in cases:
        t = d.add(b, extra)
        p0, p1 = sf.pct(b), sf.pct(t)
        print(f"| {name} | {b[0]:,.0f} LUT ({p0[0]:.0f} %), {b[2]:.0f} DSP, {ceil(b[3])} BRAM36 | {what}: "
              f"+{extra[0]:,.0f} LUT, +{extra[2]:.0f} DSP, +{extra[3]:g} BRAM36 | {t[0]:,.0f} LUT ({p1[0]:.0f} %), "
              f"{t[2]:.0f} DSP ({p1[2]:.0f} %), {ceil(t[3])} BRAM36 ({p1[3]:.0f} %) | {sf.verdict(p1)} |")
        rows.append((name, b, extra))
    # deeper FIFO with the block RAM that image (h) leaves free
    t = d.add(lock_h, stream)
    free = DEVICE["BRAM36"] * 0.80 - ceil(t[3])
    print(f"\nImage (h) with the stream: {ceil(t[3])} BRAM36; up to 80 % leaves {free:.0f} BRAM36 for a deeper FIFO")

    print("\nRates and buffers (16-bit samples; complex = 16+16 bit):")
    fifo = 4096 * 8
    for label, rate in (("full rate, real, 156.25 MSa/s", 2 * 156.25e6),
                        ("wideband, complex, 78.125 MSa/s", 4 * 78.125e6),
                        ("narrowband top, complex, 4.88 MSa/s", 4 * 4.883e6),
                        ("narrowband, complex, 1.22 MSa/s", 4 * 1.221e6),
                        ("narrowband bottom, complex, 19.1 kSa/s", 4 * 19.07e3)):
        print(f"  {label}: {rate / 1e6:8.3f} MB/s; FIFO of 32 KiB lasts {fifo / rate * 1e6:10.1f} us; "
              f"512 MiB of DDR3 last {512 * 2 ** 20 / rate:10.1f} s; 1 GiB ring in RAM {2 ** 30 / rate:10.1f} s")
    for label, rate in (("Ethernet, 11.7 MB/s", 11.7e6), ("rear USB, USBTMC today, 14.4 MB/s", 14.4e6),
                        ("rear USB, streaming, 27-40 MB/s", 27.4e6), ("rear USB, streaming, top", 40e6)):
        print(f"  {label}: {rate / 2e6:.2f} MSa/s real or {rate / 4e6:.2f} MSa/s complex "
              f"({0.8 * rate / 4e6:.2f} MHz of complex band, {0.4 * rate / 2e6:.2f} MHz real)")
    # the DUC's rates: f_clk / (2 R_CIC), the largest that a source carries
    for label, rate in (("Ethernet", 11.7e6), ("USBTMC", 14.4e6), ("USB 27.4", 27.4e6), ("USB 40", 40e6)):
        r = 16
        while 4 * F_CLK / (2 * r) > rate:
            r *= 2
        print(f"  {label}: DUC at R_CIC = {r}: {F_CLK / (2 * r) / 1e6:.3f} MSa/s complex, "
              f"{4 * F_CLK / (2 * r) / 1e6:.1f} MB/s, band {0.8 * F_CLK / (2 * r) / 1e6:.2f} MHz")
    print("  R_CIC = 8 would give 9.77 MSa/s complex (39.1 MB/s), band 7.8 MHz")

    print("\nTransceiver traffic: PCIe card-to-host 312.5 MB/s and host-to-card 312.5 MB/s, one per direction; "
          f"DDR3 with both elastic buffers {4 * 312.5:.0f} MB/s of writes and reads")
    for f in (25e6, 60e6):
        x = np.pi * f / F_CLK
        print(f"  zero-order hold at {f / 1e6:.0f} MHz: {20 * np.log10(np.sin(x) / x):.2f} dB")
    draw(rows)


def draw(rows):
    """Figure 69: LUTs and block RAM of images with and without the stream, the stream's share light."""
    import matplotlib.pyplot as plt

    colors = {"primary": "#385C9E", "light": "#C4CEDD", "warm": "#9E403D", "warm_light": "#E2C2BC",
              "annotation": "#767676", "text": "#272727"}
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF", "axes.facecolor": "#FFFFFF", "axes.edgecolor": "#000000",
        "axes.labelcolor": colors["text"], "text.color": colors["text"], "xtick.color": "#000000",
        "ytick.color": "#000000", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": 8.0, "axes.labelsize": 8.0, "xtick.labelsize": 8.0, "ytick.labelsize": 8.0, "legend.fontsize": 8.0,
        "axes.linewidth": 0.8, "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white",
        "savefig.bbox": "tight"})
    names = [r[0] for r in rows]
    lut0 = np.array([100 * r[1][0] / DEVICE["LUT"] for r in rows])
    lut1 = np.array([100 * r[2][0] / DEVICE["LUT"] for r in rows])
    br0 = np.array([100 * r[1][3] / DEVICE["BRAM36"] for r in rows])
    br1 = np.array([100 * r[2][3] / DEVICE["BRAM36"] for r in rows])
    width, height, panel = 4.4, 3.0, 2.2
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    y = np.arange(len(names))[::-1]
    h = 0.36
    ax.barh(y + h / 2, lut0, height=h, color=colors["primary"], label="LUTs, the image")
    ax.barh(y + h / 2, lut1, left=lut0, height=h, color=colors["light"], label="LUTs, the stream added")
    ax.barh(y - h / 2, br0, height=h, color=colors["warm"], label="BRAM36, the image")
    ax.barh(y - h / 2, br1, left=br0, height=h, color=colors["warm_light"], label="BRAM36, the stream added")
    for v, ls in ((80, ":"), (85, (0, (5, 2))), (100, "-")):
        ax.axvline(v, color=colors["annotation"] if v < 100 else colors["text"], linewidth=0.8, linestyle=ls)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Share of the XC7Z015 (%)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = ["All images with the basic", "preview scope", "Dotted: 80 %; dashed: 85 %,", "the practical limit"]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "dac_stream_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


if __name__ == "__main__":
    main()
