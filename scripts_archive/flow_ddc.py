"""Flow diagrams of the designs in DDC_and_hires_implementation_plan.md, one figure per design.

Covers the DDC and digitizer chains, the ways out of the FPGA, the design points and image compositions, the filter
options, the shared-front variants, the stream to the DAC, the many-frequency back ends, Step 0 and the MHO900.
Section 6.5 is drawn by flow_hires.py; the overview and the four many-frequency designs keep their own figures.
Drawn with flow_style.py; every figure passes its layout check before it is saved. The images carry no equation,
figure or section numbers; the captions in the note give them.

Usage: python flow_ddc.py [--preview=<folder>] [name ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_style import Diagram, preview  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "figures" / "flow"


def row_frac(d, row0, nrows, r):
    """Height fraction (from the bottom) of a block spanning rows row0 .. row0 + nrows - 1, at the centre of row r."""
    h = nrows * d.ch + (nrows - 1) * d.gy
    from_top = (r - row0) * (d.ch + d.gy) + d.ch / 2
    return 1 - from_top / h


def gap_y(d, row):
    """y of the middle of the gap under a row."""
    _, y = d.cell_xy(0, row)
    return y - d.gy / 2


def gap_x(d, col):
    """x of the middle of the gap right of a column."""
    x, _ = d.cell_xy(col, 0)
    return x + d.cw + d.gx / 2


# -- Section 2: the DDC receiver -------------------------------------------------------------------------------------
def nb_ddc():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.84, gap_x=0.24, gap_y=0.44,
                verdict="Baseline: 3,250 LUTs, 18 DSP slices, 5.5 BRAM36; aliases 63 dB down below 266 kSa/s, "
                        "38 dB at 4.88 MSa/s",
                verdict_kind="limited")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["fixed part,", "8 samples", "per clock"], role="own")
    d.block("mix", 2, 0, "Mixer", ["16 DSP slices,", "cascade sum of", r"$P$ products: a", "first-order null"],
            role="problem")
    d.block("cic", 3, 0, "CIC", ["5 stages,", r"$R_\mathrm{CIC}$ = 16–4096,", "84–52 bit"], role="own")
    d.block("scl", 4, 0, "Scaling", ["24 of the bits", "in 4-bit steps"], role="own")
    d.block("fir", 5, 0, "FIR by 2", ["48 taps,", "time-shared,", "2 DSP slices"], role="own")
    d.block("nco", 2, 1, "NCO", ["48-bit phase,", "8 phases per", "clock, 4 BRAM36"], role="own")
    d.block("dac", 3, 1, "DAC stage", ["direct, without", "the formatter"], role="own")
    d.block("out", 4, 1, "Output stage", ["rounding, FIFO", "512 × 64 bit,", "48-bit counter"], role="own")
    d.block("fmt", 5, 1, "Formatter", ["packets to", "every path"], role="own")
    for a, b in (("adc", "cap"), ("cap", "mix"), ("mix", "cic"), ("cic", "scl"), ("scl", "fir")):
        d.link(a, b)
    d.link("nco", "mix", sa="t", sb="b", label="sine, cosine")
    d.link("fir", "out", sa="b", sb="t", label=r"complex, $f_\mathrm{out}$ = 19.1 kSa/s–4.88 MSa/s",
           label_side="below")
    d.link("out", "fmt")
    d.link("out", "dac", sa="l", sb="r")
    return d


def wb_ddc():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.84, gap_x=0.24, gap_y=0.44,
                verdict="Fits: 5,050 LUTs, 46 DSP slices, 5 BRAM36; aliases 62 dB down at the band edge at "
                        "78.1 MSa/s",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["fixed part,", "8 samples", "per clock"], role="own")
    d.block("mix", 2, 0, "Mixer", ["16 DSP slices,", "16 products", "per clock"], role="own")
    d.block("poly", 3, 0, "Polyphase CIC", ["5 stages, by 8,", "98 adders of", "about 24 bit"], role="own")
    d.block("fir", 4, 0, "FIR by 2", ["48 taps at", "156.25 MSa/s,", "24 DSP slices"], role="own")
    d.block("hb", 5, 0, "Half-band", ["by 2, one", "budgeted,", "to 39 MSa/s"], role="own")
    d.block("nco", 2, 1, "NCO", ["48-bit phase,", "8 phases per", "clock"], role="own")
    d.block("fmt", 3, 1, "Formatter", ["312.5 MB/s at", "16+16 bit, to", "PCIe or DDR3"], role="own")
    d.block("out", 4, 1, "Output stage", ["rounding, FIFO,", "sample counter"], role="own")
    for a, b in (("adc", "cap"), ("cap", "mix"), ("mix", "poly"), ("poly", "fir")):
        d.link(a, b)
    d.link("nco", "mix", sa="t", sb="b", label="sine, cosine")
    d.link("fir", "out", sa="b", sb="t", label="78.1 MSa/s,\n62.5 MHz band", label_side="left")
    d.link("fir", "hb", kind="optional")
    d.link("hb", "out", sa="b", sb="r", kind="optional")
    d.link("out", "fmt", sa="l", sb="r")
    return d


def host_decimation():
    d = Diagram(5, 1, cell_w=1.25, cell_h=0.82, gap_x=0.30,
                verdict="Not counted: rates below 19.1 kSa/s come from further decimation on the RK3399, where the "
                        "samples are few",
                verdict_kind="open")
    d.block("ddc", 0, 0, "Narrowband DDC", ["lowest rate", "19.1 kSa/s"], role="own")
    d.block("fmt", 1, 0, "Formatter", ["numbered", "packets"], role="own")
    d.block("dma", 2, 0, "PCIe DMA", ["fixed part"], role="port")
    d.block("ring", 3, 0, "RAM ring", ["in the RK3399"], role="memory")
    d.block("dec", 4, 0, "Decimation", ["further, in", "software"], role="soft")
    for a, b in (("ddc", "fmt"), ("fmt", "dma"), ("dma", "ring"), ("ring", "dec")):
        d.link(a, b)
    return d


# -- Section 3: the high-resolution digitizer ------------------------------------------------------------------------
def hires_digitizer():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.84, gap_x=0.24, gap_y=0.44,
                verdict="Fits: 4,700 LUTs, 3 DSP slices, 2 BRAM36; 76 % of the LUTs beside the scope, 68 % in an "
                        "image of its own",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["fixed part,", "real samples of", "all channels"], role="own")
    d.block("poly", 2, 0, "Polyphase CIC", ["by 8, 4 or 2,", "49 adders", "of 17 bit"], role="own")
    d.block("cic", 3, 0, "CIC", ["5 stages,", r"$R_\mathrm{CIC}$, one", "per channel"], role="own")
    d.block("fir", 4, 0, "FIR by 2", ["48 taps, 3 DSP", "slices for all", "4 channels"], role="own")
    d.block("words", 5, 0, "Output words", ["16 bit from", "133 kSa/s; else", "24 bit"], role="own")
    d.block("ring", 3, 1, "RAM ring", ["1 GiB: 110 s of", "4 channels at", "1.22 MSa/s"], role="memory")
    d.block("dma", 4, 1, "PCIe DMA", ["fixed part"], role="port")
    d.block("fmt", 5, 1, "Formatter", ["numbered", "packets"], role="own")
    for a, b in (("adc", "cap"), ("cap", "poly"), ("poly", "cic"), ("cic", "fir"), ("fir", "words")):
        d.link(a, b)
    d.link("words", "fmt", sa="b", sb="t")
    d.link("fmt", "dma", sa="l", sb="r")
    d.link("dma", "ring", sa="l", sb="r")
    return d


def anti_alias():
    d = Diagram(5, 2, cell_w=1.25, cell_h=0.62, gap_x=0.30, gap_y=0.30,
                verdict="Recommended: the 20 MHz limit or an external filter is the anti-alias filter in the "
                        "four-channel mode",
                verdict_kind="good")
    d.block("inp", 0, 0, "Input", ["any signal the", "front end passes"], role="signal", rowspan=2)
    d.block("lim", 1, 0, "20 MHz limit", ["in the front end"], role="stock")
    d.block("ext", 1, 1, "External filter", ["low-pass ahead", "of the input"], role="signal")
    d.block("adc", 2, 0, "ADC", ["312.5 MSa/s per", "channel; input at", "156–250 MHz", "folds into", "the band"],
            role="problem", rowspan=2)
    d.block("cap", 3, 0, "ADC capture", ["fixed part"], role="own", rowspan=2)
    d.block("dig", 4, 0, "Digital filters", ["cannot undo", "what folded at", "the ADC"], role="own", rowspan=2)
    top, bot = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("inp", "lim", fa=top)
    d.link("inp", "ext", fa=bot, kind="optional")
    d.link("lim", "adc", fb=top)
    d.link("ext", "adc", fb=bot, kind="optional")
    d.link("adc", "cap")
    d.link("cap", "dig")
    return d


# -- Section 4: the ways out -----------------------------------------------------------------------------------------
def ddr3_capture():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.84, gap_x=0.28, gap_y=0.42,
                verdict="Measured on the DHO900's pair at 2.5 GB/s; the size is the limit: 512 MiB hold 1.7 s of a "
                        "wideband DDC, 256 MiB 0.86 s",
                verdict_kind="limited")
    d.block("dec", 0, 0, "Decimators", ["DDCs and", "digitizer"], role="own")
    d.block("fmt", 1, 0, "Formatter", ["numbered", "packets"], role="own")
    d.block("logic", 2, 0, "Capture logic", ["addresses, burst", "FIFOs, selector;", "450 LUTs, 4 BRAM36"],
            role="own")
    d.block("ctl", 3, 0, "DDR3 controller", ["×16, 4,564 LUTs;", "also held for the", "AXI paths"], role="own")
    d.block("mem", 4, 0, "DDR3", ["acquisition chip,", "256 MiB, or the", "DHO900's pair,", "512 MiB"],
            role="problem")
    d.block("ring", 2, 1, "RAM ring", ["in the RK3399"], role="memory")
    d.block("dma", 3, 1, "PCIe DMA", ["fixed part"], role="port")
    for a, b in (("dec", "fmt"), ("fmt", "logic"), ("logic", "ctl"), ("ctl", "mem")):
        d.link(a, b)
    d.link("mem", "dma", sa="b", sb="r", label="read out\nafterwards")
    d.link("dma", "ring", sa="l", sb="r")
    return d


def _buffer_chain(buffer_block, verdict, kind):
    d = Diagram(6, 1, cell_w=1.02, cell_h=0.84, gap_x=0.24, verdict=verdict, verdict_kind=kind)
    d.block("dec", 0, 0, "Decimators", ["DDCs and", "digitizer"], role="own")
    d.block("fmt", 1, 0, "Formatter", ["numbered", "packets"], role="own")
    buffer_block(d)
    d.block("dma", 3, 0, "PCIe DMA", ["fixed part"], role="port")
    d.block("ring", 4, 0, "RAM ring", ["in the RK3399"], role="memory")
    d.block("host", 5, 0, "Host program", ["may stall"], role="soft")
    for a, b in (("dec", "fmt"), ("fmt", "buf"), ("buf", "dma"), ("dma", "ring"), ("ring", "host")):
        d.link(a, b)
    return d


def ddr3_elastic():
    return _buffer_chain(
        lambda d: d.block("buf", 2, 0, "DDR3 buffer", ["elastic, in either", "DDR3, controller", "and 450 LUTs"],
                          role="memory"),
        "Recommended: the DDR3 as elastic buffer rides out stalls of the host, which the block RAM cannot",
        "good")


def bram_buffer():
    return _buffer_chain(
        lambda d: d.block("buf", 2, 0, "Block RAM", ["all 95: 427.5 kB,", "about 1 ms at", "312.5 MB/s"],
                          role="problem"),
        "Ruled out: all 95 block RAMs hold 427.5 kB, about 1 ms at 312.5 MB/s, too short for the host's stalls",
        "bad")


def pcie():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.62, gap_x=0.24, gap_y=0.24,
                verdict="Measured: one wideband DDC at 312.5 MB/s streams gap-free on ×2; two need ×4",
                verdict_kind="good")
    d.block("dec", 0, 0, "Decimators", ["DDCs and", "digitizer"], role="own", rowspan=2)
    d.block("fmt", 1, 0, "Formatter", ["numbered", "packets"], role="own", rowspan=2)
    d.block("dma", 2, 0, "PCIe DMA", ["fixed part:", "XDMA,", "14,318 LUTs"], role="port", rowspan=2)
    d.block("x2", 3, 0, "(a) Gen2 ×2", ["stock width,", "602.9 MB/s"], role="port")
    d.block("x4", 3, 1, "(b) Gen2 ×4", ["788.5 MB/s"], role="port")
    d.block("ring", 4, 0, "RAM ring", ["1 GiB: 3.4 s", "of a wideband", "DDC"], role="memory", rowspan=2)
    d.block("soft", 5, 0, "RK3399", ["files, network,", "processing on", "the A72 cores"], role="soft",
            rowspan=2)
    top, bot = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("dec", "fmt")
    d.link("fmt", "dma")
    d.link("dma", "x2", fa=top)
    d.link("dma", "x4", fa=bot)
    d.link("x2", "ring", fb=top)
    d.link("x4", "ring", fb=bot)
    d.link("ring", "soft")
    return d


def _usbtmc(oos, pc, request, verdict, kind):
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.86, gap_x=0.28, bottom_extra=0.42, verdict=verdict, verdict_kind=kind)
    d.block("ring", 0, 0, "RAM ring", ["record in the", "RK3399"], role="memory")
    d.block("oos", 1, 0, *oos)
    d.block("ctl", 2, 0, "USB controller", ["DWC3, rear", "device port"], role="stock")
    d.block("link", 3, 0, "USB 2.0", ["High Speed,", "53.2 MB/s", "ceiling"], role="port")
    d.block("pc", 4, 0, *pc)
    for a, b in (("ring", "oos"), ("oos", "ctl"), ("ctl", "link"), ("link", "pc")):
        d.link(a, b)
    pcb, oosb = d.blocks["pc"], d.blocks["oos"]
    y = pcb.y - 0.14
    d.link("pc", "oos", sa="b", sb="b", kind="control", via=[(pcb.x + pcb.w / 2, y), (oosb.x + oosb.w / 2, y)],
           label=request, label_side="below")
    return d


def usbtmc_today():
    return _usbtmc(("OOS USBTMC", ["on FunctionFS:", "16 KiB blocking", "writes, 1 MiB cap"], "soft"),
                   ("pyvisa", ["20 KiB per", "request: 183", "round trips for", "3.75 MB"], "problem"),
                   "one request per 20 KiB",
                   "Measured: 14.4 MB/s; the gap to 53.2 MB/s lies in how the data were asked for, not in the bus",
                   "limited")


def usbtmc_large():
    return _usbtmc(("OOS USBTMC", ["16 KiB writes", r"with gaps $t_w$,", "1 MiB cap"], "problem"),
                   ("Computer", ["1 MiB requests:", "pyvisa, NI-VISA", "or /dev/usbtmcN"], "host"),
                   "one request per 1 MiB",
                   r"Estimate: about 27–39 MB/s with no change on the scope; it also measures $\Gamma_w$ and $t_0$",
                   "open")


def usbtmc_oos():
    return _usbtmc(("OOS USBTMC", ["one write per", "transfer, no", "1 MiB cap"], "soft"),
                   ("Computer", ["1 MiB requests"], "host"),
                   "one request per 1 MiB",
                   r"Estimate: removes the gaps $t_w$ and the round trips inside a long reply, reaching the upper "
                   "ends of the ranges",
                   "open")


def usb_bulk():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.62, gap_x=0.28, gap_y=0.24, legend_rows=3,
                verdict="Estimate: about 27 MB/s with plain large writes, up to about 40 MB/s with writes queued on "
                        "the scope",
                verdict_kind="open")
    d.block("ring", 0, 0, "Packets in RAM", ["from the formatter,", "via the PCIe DMA"], role="memory",
            rowspan=2)
    d.block("a", 1, 0, "(a) Plain writes", ["bulk function on", "FunctionFS: 27 MB/s"], role="soft")
    d.block("b", 1, 1, "(b) Queued writes", ["asynchronous I/O:", "up to 40 MB/s"], role="soft")
    d.block("ctl", 2, 0, "USB controller", ["DWC3, rear", "device port"], role="stock", rowspan=2)
    d.block("link", 3, 0, "USB 2.0", ["High Speed,", "53.2 MB/s", "ceiling"], role="port", rowspan=2)
    d.block("pc", 4, 0, "Computer", ["libusb: 8–16", "transfers of", "256 KiB queued;", "WinUSB"], role="host",
            rowspan=2)
    top, bot = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("ring", "a", fa=top)
    d.link("ring", "b", fa=bot, kind="optional")
    d.link("a", "ctl", fb=top)
    d.link("b", "ctl", fb=bot, kind="optional")
    d.link("ctl", "link")
    d.link("link", "pc")
    return d


def usb_network():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.62, gap_x=0.28, gap_y=0.24,
                verdict="Untested: CDC-NCM should do better than RNDIS, which carried 21.4 MB/s on the Pluto",
                verdict_kind="open")
    d.block("ring", 0, 0, "RAM ring", ["in the RK3399"], role="memory", rowspan=2)
    d.block("stack", 1, 0, "Network stack", ["sockets on", "the scope"], role="soft", rowspan=2)
    d.block("rndis", 2, 0, "RNDIS and ECM", ["today"], role="soft")
    d.block("ncm", 2, 1, "CDC-NCM", ["proposed: many", "frames per transfer"], role="soft")
    d.block("link", 3, 0, "USB 2.0", ["rear cable"], role="port", rowspan=2)
    d.block("pc", 4, 0, "Computer", ["sockets for", "any program"], role="host", rowspan=2)
    top, bot = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("ring", "stack")
    d.link("stack", "rndis", fa=top)
    d.link("stack", "ncm", fa=bot, kind="optional")
    d.link("rndis", "link", fb=top)
    d.link("ncm", "link", fb=bot, kind="optional")
    d.link("link", "pc")
    return d


def packing():
    d = Diagram(4, 3, cell_w=1.55, cell_h=0.56, gap_x=0.30, gap_y=0.18,
                verdict="Not counted: fewer bytes per sample help as much on Ethernet as on USB",
                verdict_kind="open")
    d.block("dec", 0, 0, "Decimator", ["complex output"], role="own", rowspan=3)
    d.block("pack", 1, 0, "Packing", ["words sized to", "the band's SNR,", "in the formatter"], role="own",
            rowspan=3)
    d.block("f16", 2, 0, "16+16 bit", ["Ethernet 2.9 MSa/s,", "USB 3.6–10.0 MSa/s"], role="own")
    d.block("f12", 2, 1, "12+12 bit, packed", ["Ethernet 3.9 MSa/s,", "USB 4.8–13.3 MSa/s"], role="own")
    d.block("f8", 2, 2, "8+8 bit", ["Ethernet 5.85 MSa/s,", "USB 7.2–20.0 MSa/s"], role="own")
    d.block("link", 3, 0, "USB or Ethernet", ["Ethernet 11.7 MB/s,", "USB 14.4–40 MB/s"], role="port",
            rowspan=3)
    d.link("dec", "pack")
    for r, k in enumerate(("f16", "f12", "f8")):
        f = row_frac(d, 0, 3, r)
        d.link("pack", k, fa=f)
        d.link(k, "link", fb=f)
    return d


def front_port():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.56, gap_x=0.30, gap_y=0.18, legend_rows=2, legend_ncol=2,
                verdict="Measured: 28.5–35.2 MB/s through the adapter on an MHO900, about 10.5 MB/s through Wi-Fi; "
                        "stick 35–40 MB/s typical",
                verdict_kind="limited")
    d.block("ring", 0, 0, "RAM ring", ["in the RK3399"], role="memory", rowspan=3)
    d.block("port", 1, 0, "Front USB-A", ["port"], role="port", rowspan=3)
    d.block("stick", 2, 0, "USB stick", ["35–40 MB/s if the", "port is USB 2"], role="port")
    d.block("gbe", 2, 1, "Gigabit adapter", ["USB 2; needs the", "r8152 driver"], role="port")
    d.block("wifi", 2, 2, "Wi-Fi 6 stick", ["RTL8851BU,", "540 Mbit/s link"], role="port")
    d.block("pc1", 3, 1, "Computer", ["28.5–35.2 MB/s,", "on an MHO900"], role="host")
    d.block("pc2", 3, 2, "Computer", ["about 10.5 MB/s"], role="host")
    d.link("ring", "port")
    for r, k in enumerate(("stick", "gbe", "wifi")):
        d.link("port", k, fa=row_frac(d, 0, 3, r))
    d.link("gbe", "pc1")
    d.link("wifi", "pc2")
    return d


def eth_tcp():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.84, gap_x=0.24, gap_y=0.44, legend_rows=3,
                verdict="Chosen: TCP at 11.7 MB/s, measured, 99.4 % of what TCP with timestamps can carry; the wire "
                        "sets the rate",
                verdict_kind="good")
    d.block("fmt", 0, 0, "Formatter", ["packets name", "their source"], role="own")
    d.block("dma", 1, 0, "PCIe DMA", ["fixed part"], role="port")
    d.block("ring", 2, 0, "RAM ring", ["1 GiB, about", "92 s at", "11.7 MB/s"], role="memory")
    d.block("srv", 3, 0, "Server thread", ["plain send() on", "one TCP", "connection"], role="soft")
    d.block("sock", 4, 0, "Socket buffer", ["a few MB:", "100 ms is 1.2 MB"], role="memory")
    d.block("phy", 5, 0, "10/100 PHY", ["YT8512 over", "RMII: the wire", "sets the rate"], role="problem")
    d.block("chk", 3, 1, "Start check", ["rate against", "11.7 MB/s; link", "speed: refuses", "at 10 Mbit/s"],
            role="soft")
    d.block("scpi", 4, 1, "SCPI", ["port 5555,", "control channel"], role="soft")
    d.block("pc", 5, 1, "Computer", ["recv_into,", "checks the", "sample counters"], role="host")
    for a, b in (("fmt", "dma"), ("dma", "ring"), ("ring", "srv"), ("srv", "sock"), ("sock", "phy")):
        d.link(a, b)
    d.link("phy", "pc", sa="b", sb="t", label="100 Mbit/s")
    d.link("chk", "srv", sa="t", sb="b", kind="control")
    d.link("pc", "scpi", sa="l", sb="r", kind="control")
    return d


def eth_alternatives():
    d = Diagram(4, 4, cell_w=1.55, cell_h=0.50, gap_x=0.34, gap_y=0.14,
                verdict="Not adopted: a leaner protocol gains at most 4–6 %, 0.4–0.7 MB/s, over TCP's measured "
                        "11.7 MB/s",
                verdict_kind="bad")
    d.block("ring", 0, 0, "RAM ring", ["packets in", "the RK3399"], role="memory", rowspan=4)
    rows = (("a", "(a) TCP, no timestamps", ["1460 of 1538 B,", "94.9 %: 11.87 MB/s"], "Standard TCP",
             ["keeps retransmission"]),
            ("b", "(b) UDP", ["1472 of 1538 B,", "95.7 %: 11.96 MB/s"], "No retransmission", ["losses only counted"]),
            ("c", "(c) Own EtherType", ["1500 of 1538 B,", "97.5 %: 12.19 MB/s"], "Own protocol",
             ["no standard stack"]),
            ("d", "(d) Jumbo frames", ["UDP, 8972 of 9038 B,", "99.3 %: 12.41 MB/s"], "Both ends",
             ["take 9000 B frames"]))
    d.block("wire", 2, 0, "100 Mbit/s wire", ["the PHY of the", "RK3399's board"], role="port", rowspan=4)
    for r, (k, title, lines, ptitle, plines) in enumerate(rows):
        d.block(k, 1, r, title, lines, role="soft")
        d.block(k + "pc", 3, r, ptitle, plines, role="host" if k == "a" else "problem")
        f = row_frac(d, 0, 4, r)
        d.link("ring", k, fa=f)
        d.link(k, "wire", fb=f)
        d.link("wire", k + "pc", fa=f)
    return d


def dac_output():
    d = Diagram(5, 6, cell_w=1.2, cell_h=0.46, gap_x=0.28, gap_y=0.10,
                verdict="Fits in the images that carry it: 850 LUTs, 3 DSP slices, 1 BRAM36; one output, on the "
                        "S models only",
                verdict_kind="good")
    srcs = (("demod", "Demodulator", [r"$X$, $Y$, magnitude", "or phase"], "data"),
            ("ifb", "Band to an IF", ["I and Q, from an", "interpolator"], "data"),
            ("hr", "Digitizer", ["filtered signal"], "data"),
            ("pid", "PID servo", ["not counted here"], "optional"),
            ("fast", "Short CIC", ["without the FIR,", "not counted"], "optional"),
            ("host", "Stream entry", ["waveform from", "the host"], "data"))
    d.block("sel", 1, 0, "Source selector", ["8 sources"], role="own", rowspan=6)
    d.block("stage", 2, 0, "DAC stage", ["interpolator,", "CORDIC, scaling,", "IF modulator;", "850 LUTs,",
                                         "3 DSP slices"], role="own", rowspan=6)
    d.block("dac", 3, 0, "AD9744 DAC", ["14 bit,", "156.25 MSa/s,", "S models only"], role="port", rowspan=6)
    d.block("out", 4, 0, "Output", ["flat to 25 MHz,", "60 MHz within", "0.5 dB; 0.73 or", "7.45 Vpp"],
            role="port", rowspan=6)
    for r, (k, title, lines, kind) in enumerate(srcs):
        d.block(k, 0, r, title, lines, role="own")
        d.link(k, "sel", fb=row_frac(d, 0, 6, r), kind=kind)
    d.link("sel", "stage")
    d.link("stage", "dac")
    d.link("dac", "out")
    return d


def aux_out():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.84, gap_x=0.28,
                verdict="Untested: the accuracy depends on the output's supply and edges and has not been "
                        "characterised",
                verdict_kind="open")
    d.block("src", 0, 0, "Lock-in output", ["e.g. its", "magnitude"], role="own")
    d.block("sd", 1, 0, "Sigma-delta", ["second order at", "156.25 MHz,", "100 LUTs"], role="own")
    d.block("pin", 2, 0, "AUX OUT", ["FPGA output, also", "on models without", "the generator"], role="problem")
    d.block("rc", 3, 0, "RC filter", ["external"], role="signal")
    d.block("rec", 4, 0, "Chart recorder", ["slow analog", "signal"], role="signal")
    for a, b in (("src", "sd"), ("sd", "pin"), ("pin", "rc"), ("rc", "rec")):
        d.link(a, b)
    return d


# -- Section 5: both at the same time --------------------------------------------------------------------------------
def both_at_once():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.62, gap_x=0.30, gap_y=0.26,
                verdict="Tight: both together fit in a dedicated image at 82 % of the LUTs; beside the scope only one "
                        "of the two fits",
                verdict_kind="limited")
    d.block("adc", 0, 1, "ADC", ["8 samples per", "clock, one clock"], role="stock", rowspan=2)
    d.block("dacst", 1, 0, "DAC stage", ["one signal, e.g.", r"$X$ for a servo"], role="own")
    d.block("dac", 2, 0, "DAC", ["S models"], role="port")
    d.block("ddc", 1, 1, "DDCs", ["narrowband or", "wideband"], role="own")
    d.block("dig", 1, 2, "Digitizer", ["4 channels"], role="own")
    d.block("fmt", 2, 1, "Formatter", ["rates add up"], role="own", rowspan=2)
    d.block("eth", 3, 0, "Ethernet", ["4.9 MB/s: 2 DDCs and", "4 channels, 305 kSa/s"], role="port")
    d.block("usb", 3, 1, "USB stick or USB", ["19.5 MB/s: the", "same at 1.22 MSa/s"], role="port")
    d.block("pcie", 3, 2, "PCIe or DDR3", ["322 MB/s: wideband", "DDC and 4 channels"], role="port")
    t, b = row_frac(d, 1, 2, 1), row_frac(d, 1, 2, 2)
    d.link("adc", "ddc", fa=t)
    d.link("adc", "dig", fa=b)
    d.link("ddc", "fmt", fb=t)
    d.link("dig", "fmt", fb=b)
    d.link("ddc", "dacst", sa="t", sb="b")
    d.link("dacst", "dac")
    d.link("fmt", "eth", fa=0.93)
    d.link("fmt", "usb", fa=t)
    d.link("fmt", "pcie", fa=b)
    return d


# -- Section 6.2: the design points, as image compositions -----------------------------------------------------------
def _down(d, a, b, label=None):
    """Vertical arrow from the bottom of block a into the top of the wider block b below it."""
    ba, bb = d.blocks[a], d.blocks[b]
    xc = ba.x + ba.w / 2
    d.link(a, b, sa="b", sb="t", fb=(xc - bb.x) / bb.w, label=label)


def _scope_image(ddc, dig, dac, verdict, kind):
    """Scope part kept in the image. ddc, dig: (title, lines, role) or None; dac: whether the DAC stage is in."""
    top = 1 if dac else 0
    rows = top + (ddc is not None) + (dig is not None) + 1
    d = Diagram(5, rows, cell_w=1.2, cell_h=0.62, gap_x=0.28, gap_y=0.28, verdict=verdict, verdict_kind=kind)
    r0 = top
    feat = []
    if ddc:
        d.block("ddc", 1, r0, ddc[0], ddc[1], role=ddc[2])
        feat.append(("ddc", r0))
        r0 += 1
    if dig:
        d.block("dig", 1, r0, dig[0], dig[1], role=dig[2])
        feat.append(("dig", r0))
        r0 += 1
    srow = r0
    n = len(feat)
    d.block("adc", 0, top, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock", rowspan=n + 1)
    d.block("fmt", 2, top, "Formatter", ["1,000 LUTs"], role="own", rowspan=n)
    d.block("sel", 3, top, "Selector", ["2:1, 128 bit,", "200 LUTs"], role="own", rowspan=n)
    d.block("scope", 1, srow, "Scope part",
            ["fixed part, 29,382 LUTs: trigger, record writer,", "×16 DDR3 controller, DDS, PCIe DMA"],
            role="own", colspan=3)
    d.block("rk", 4, top, "RK3399", ["OOS"], role="soft", rowspan=n + 1)
    for k, r in feat:
        d.link("adc", k, fa=row_frac(d, top, n + 1, r))
        d.link(k, "fmt", fb=row_frac(d, top, n, r))
    d.link("adc", "scope", fa=row_frac(d, top, n + 1, srow), label="raw")
    d.link("fmt", "sel")
    _down(d, "fmt", "scope", label="to the DMA")
    _down(d, "sel", "scope", label="capture")
    d.link("scope", "rk", fb=row_frac(d, top, n + 1, srow))
    if dac:
        d.block("dacst", 2, 0, "DAC stage", ["850 LUTs"], role="own")
        d.block("dac", 3, 0, "AD9744 DAC", ["S models"], role="port")
        d.link(feat[0][0], "dacst", sa="t", sb="l")
        d.link("dacst", "dac")
    return d


def point_s1():
    return _scope_image(("Narrowband DDCs", ["2 × 3,250 LUTs"], "own"), None, True,
                        "Tight: 82 % of the LUTs (37,932); 49 DSP slices, 31 %; 59 BRAM36, 62 %", "limited")


def point_s2():
    return _scope_image(None, ("Digitizer", ["4 channels,", "4,700 LUTs"], "own"), False,
                        "Fits: 76 % of the LUTs (35,282); 13 DSP slices, 8 %; 49 BRAM36, 52 %", "good")


def point_s3():
    return _scope_image(("Narrowband DDC", ["3,250 LUTs"], "own"),
                        ("Digitizer", ["4,700 LUTs,", "adders in LUTs"], "problem"), True,
                        "Over the limit: 85 % of the LUTs (39,382); 34 DSP slices, 21 %; 56 BRAM36, 59 %", "bad")


def _dedicated(feats, dds_dac, ddr3, verdict, kind, preview_scope=False):
    """Dedicated image: feats = [(key, title, lines, role)], one row each; the DDS and DAC row on top if dds_dac;
    the DDR3 and the basic preview scope below the features."""
    n = len(feats)
    t = 1 if dds_dac else 0
    rows = t + n + (1 if preview_scope or (ddr3 and n == 1) else 0)
    d = Diagram(6 if dds_dac else 5, rows, cell_w=1.02 if dds_dac else 1.2, cell_h=0.62,
                gap_x=0.24 if dds_dac else 0.28, gap_y=0.30, verdict=verdict, verdict_kind=kind,
                top_extra=0.24 if dds_dac else 0.0, bottom_extra=0.30 if preview_scope else 0.0,
                legend_rows=3 if (preview_scope and dds_dac and ddr3) else None)
    d.block("adc", 0, t, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock", rowspan=n)
    for i, (k, title, lines, role) in enumerate(feats):
        d.block(k, 1, t + i, title, lines, role=role)
        d.link("adc", k, fa=row_frac(d, t, n, t + i))
    d.block("fmt", 2, t, "Formatter", ["1,000 LUTs"], role="own", rowspan=n)
    for i, (k, *_r) in enumerate(feats):
        d.link(k, "fmt", fb=row_frac(d, t, n, t + i))
    d.block("dma", 3, t, "PCIe DMA", ["infrastructure,", "fixed part:", "18,818 LUTs"], role="port")
    d.block("rk", 4, t, "RK3399", ["OOS"], role="soft")
    d.link("fmt", "dma", fa=row_frac(d, t, n, t))
    d.link("dma", "rk")
    ddr3_lines = ["controller, fixed", "part, 4,564 LUTs;", "logic 450 LUTs"]
    if ddr3 and not preview_scope:
        d.block("ctl", 3, t + 1, "DDR3 logic", ddr3_lines, role="own")
        d.block("mem", 4, t + 1, "DDR3", ["512 MiB"], role="memory")
        d.link("fmt", "ctl", fa=row_frac(d, t, n, t + 1))
        d.link("ctl", "mem", both=True)
        d.link("ctl", "dma", sa="t", sb="b")
    if preview_scope:
        r = t + n
        d.block("prev", 0, r, "Preview scope", ["1,750 LUTs"], role="own")
        d.link("adc", "prev", sa="b", sb="t")
        if ddr3:
            d.block("mem", 1, r, "DDR3", ["512 MiB"], role="memory")
            d.block("ctl", 2, r, "DDR3 logic", ddr3_lines, role="own")
            d.link("fmt", "ctl", sa="b", sb="t")
            d.link("ctl", "mem", sa="l", sb="r", both=True)
            d.link("ctl", "dma", sa="r", sb="b", fb=0.35)
        p, m = d.blocks["prev"], d.blocks["dma"]
        y = p.y - 0.14
        d.link("prev", "dma", sa="b", sb="b", fb=0.8, via=[(p.x + p.w / 2, y), (m.x + 0.8 * m.w, y)])
    if dds_dac:
        src = feats[0][0]
        d.block("dds", 1, 0, "DDS", ["fixed part,", "1,000 LUTs"], role="own")
        d.block("dacst", 2, 0, "DAC stage", ["850 LUTs"], role="own")
        d.block("dac", 3, 0, "AD9744 DAC", ["S models"], role="port")
        d.block("aux", 4, 0, "AUX modulator", ["100 LUTs"], role="own")
        d.block("auxo", 5, 0, "AUX OUT", ["slow analog", "output"], role="port")
        d.link("dds", "dacst")
        s, t = d.blocks[src], d.blocks["dacst"]
        x1 = s.x + s.w + d.gx / 2
        y1 = s.y + 0.85 * s.h
        yg = gap_y(d, 0)
        d.link(src, "dacst", sa="r", sb="b", fa=0.85, fb=0.3, via=[(x1, y1), (x1, yg), (t.x + 0.3 * t.w, yg)])
        d.link("dacst", "dac")
        a = d.blocks["aux"]
        ytop = t.y + t.h + 0.13
        d.link("dacst", "aux", sa="t", sb="t", via=[(t.x + t.w / 2, ytop), (a.x + a.w / 2, ytop)])
        d.link("aux", "auxo")
    return d


def point_d1():
    return _dedicated([("ddc", "DDCs", ["2 narrowband,", "2 × 3,250 LUTs"], "own"),
                       ("dig", "Digitizer", ["4,700 LUTs"], "own")], True, True,
                      "Tight: 82 % of the LUTs (37,982); 44 DSP slices, 28 %; 59 BRAM36, 62 %", "limited")


def point_d2():
    return _dedicated([("ddc", "DDCs", ["4 narrowband,", "4 × 3,250 LUTs"], "own")], True, False,
                      "Fits: 75 % of the LUTs (34,768); 77 DSP slices, 48 %; 62 BRAM36, 65 %", "good")


def point_d3():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.66, gap_x=0.28, gap_y=0.30,
                verdict="Fits: 65 % of the LUTs (29,882); 46 DSP slices, 29 %; 44 BRAM36, 46 %",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("wb", 1, 0, "Wideband DDC", ["5,050 LUTs,", "46 DSP slices"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["1,000 LUTs"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["infrastructure,", "fixed part:", "18,818 LUTs"], role="port")
    d.block("rk", 4, 0, "RK3399", ["OOS"], role="soft")
    d.block("mem", 1, 1, "DDR3", ["512 MiB"], role="memory")
    d.block("ctl", 2, 1, "DDR3 logic", ["controller, fixed", "part, 4,564 LUTs;", "logic 450 LUTs"], role="own")
    for a, b in (("adc", "wb"), ("wb", "fmt"), ("fmt", "dma"), ("dma", "rk")):
        d.link(a, b)
    d.link("fmt", "ctl", sa="b", sb="t")
    d.link("ctl", "mem", sa="l", sb="r", both=True)
    d.link("ctl", "dma", sa="r", sb="b")
    return d


def point_d4():
    return _dedicated([("tt", "Time tagger", ["blocks of the", "tagging plan"], "own"),
                       ("ddc", "DDCs", ["2 narrowband,", "2 × 3,250 LUTs"], "own"),
                       ("dig", "Digitizer", ["4,700 LUTs"], "own")], False, False,
                      "Tight: 80 % of the LUTs (37,118); 43 DSP slices, 27 %; 72 BRAM36, 76 %; fits at 73.5 % with the "
                      "digitizer's adders in DSP slices", "limited")


# -- Section 6.3: saving LUTs in the filters -------------------------------------------------------------------------
def droop_downstream():
    d = Diagram(3, 3, cell_w=2.04, cell_h=0.56, gap_x=0.42, gap_y=0.18,
                verdict="Recommended: the droop correction can move to wherever the data go next",
                verdict_kind="good")
    d.block("cic", 0, 0, "CIC", ["5 stages; its droop", "is 2.9 dB at", "the band edge"], role="own", rowspan=3)
    d.block("hb", 1, 0, "Half-band by 2", ["decimates only,", "no flattening"], role="own", rowspan=3)
    d.block("lock", 2, 0, "Lock-in filter", ["time constant far narrower", "than the band: no correction"],
            role="own")
    d.block("rx", 2, 1, "Receiver software", ["on the computer:", "a fixed correction"], role="host")
    d.block("sa", 2, 2, "Spectrum analyser", ["a fixed dB offset per column", "in its level stage"], role="own")
    d.link("cic", "hb")
    for r, k in enumerate(("lock", "rx", "sa")):
        d.link("hb", k, fa=row_frac(d, 0, 3, r))
    return d


def no_dec_filter():
    d = Diagram(3, 1, cell_w=1.9, cell_h=0.92, gap_x=0.40,
                verdict="Rejected: the filtering before the decimation by 2 cannot move; the CIC alone leaves "
                        "29.7 dB at the band edge",
                verdict_kind="bad")
    d.block("cic", 0, 0, "CIC", ["5 stages,", r"rate change $R_\mathrm{CIC}$"], role="own")
    d.block("dec", 1, 0, "Keep one in 2", ["no filter: aliases 29.7 dB", "down at a band edge of 0.4,",
                                           "52.3 dB at 0.25, 63.1 dB", "only at 0.2"], role="problem")
    d.block("out", 2, 0, "Output", ["half the band thrown", "away for 63.1 dB"], role="own")
    d.link("cic", "dec")
    d.link("dec", "out")
    return d


def halfband():
    d = Diagram(3, 1, cell_w=1.9, cell_h=0.86, gap_x=0.40,
                verdict="Recommended: 12 multiplications per output instead of 24; the wideband DDC's filter takes "
                        "12 DSP slices",
                verdict_kind="good")
    d.block("cic", 0, 0, "CIC", ["5 stages"], role="own")
    d.block("hb", 1, 0, "Half-band by 2", ["passes to 0.2, stops", "from 0.3 of its input", "rate; 47 taps, 64 dB"],
            role="own")
    d.block("out", 2, 0, "Output", ["droop not flattened;", "corrected where the", "data go next, if at all"],
            role="own")
    for a, b in (("cic", "hb"), ("hb", "out")):
        d.link(a, b)
    return d


def adders_in_dsp():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.70, gap_x=0.30, gap_y=0.46,
                verdict="Recommended until the DSP slices reach about 60–75 %: a dial, not a switch; placement is "
                        "open",
                verdict_kind="limited")
    d.block("poly", 0, 0, "Polyphase CIC", ["additions in DSP48E1", "SIMD: two 24-bit", "adds per slice"],
            role="own")
    d.block("integ", 1, 0, "CIC integrators", ["48-bit DSP", "accumulators, two", "above 48 bit"], role="own")
    d.block("rest", 2, 0, "Combs and FIR", ["stay as they are"], role="own")
    for a, b in (("poly", "integ"), ("integ", "rest")):
        d.link(a, b)
    d.block("nb", 0, 1, "Narrowband DDC", ["3,250 → 2,200 LUTs,", "18 → 38 DSP slices"], role="own")
    d.block("dig", 1, 1, "Digitizer", ["4,700 → 1,550 LUTs,", "3 → 64 DSP slices"], role="own")
    d.block("wb", 2, 1, "Wideband front", ["with the half-band:", "4,800 → 1,250 LUTs,", "28 → 77 DSP slices"],
            role="own")
    d.block("lk", 3, 1, "Lock-in DDC", ["without the FIR:", "3,250 → 2,050 LUTs,", "18 → 36 DSP slices"],
            role="own")
    x0, _ = d.cell_xy(0, 0)
    d.note(x0, gap_y(d, 0), "What moves, block by block (as counted → after the move):", va="center")
    return d


def lockin_ddc():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.40,
                verdict="Estimate: 2,050 LUTs and 36 DSP slices per DDC, with the integrators in DSP slices and no "
                        "compensation FIR",
                verdict_kind="open")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["fixed part"], role="own")
    d.block("mix", 2, 0, "Mixer", ["16 DSP slices,", "cascade sum"], role="own")
    d.block("cic", 3, 0, "CIC", ["integrators in", "DSP slices"], role="own")
    d.block("lp", 4, 0, "Lock-in filter", ["time constant;", "no droop", "correction"], role="own")
    d.block("out", 5, 0, "Output", [r"$X$ and $Y$"], role="own")
    d.block("nco", 2, 1, "NCO", ["8 phases", "per clock"], role="own")
    for a, b in (("adc", "cap"), ("cap", "mix"), ("mix", "cic"), ("cic", "lp"), ("lp", "out")):
        d.link(a, b)
    d.link("nco", "mix", sa="t", sb="b")
    return d


def point_s4():
    return _scope_image(("Narrowband DDCs", ["2 × 3,250 LUTs"], "problem"),
                        ("Digitizer", ["adders in DSP:", "1,550 LUTs,", "64 DSP slices"], "own"), True,
                        "Over the limit: 85.5 % of the LUTs with the digitizer's adders in DSP slices; 71 % of the "
                        "DSP slices", "bad")


# -- Section 6.4: one image per feature, with a basic preview scope --------------------------------------------------
def preview_scope():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40,
                verdict="Fits: 1,750 LUTs, no DSP slice, 5.5 BRAM36 (3 with 8 k samples); about 950 LUTs without "
                        "minimum and maximum",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["fixed part,", "all channels"], role="own")
    d.block("dec", 2, 0, "Decimation", [r"one sample in $N$,", "or minimum and", r"maximum of $N$;",
                                        "588 LUTs"], role="own")
    d.block("rec", 3, 0, "Record", ["16 k samples,", "2,048 × 96 bit;", "5.5 BRAM36"], role="memory")
    d.block("ro", 4, 0, "Read-out", ["packets through", "the DMA;", "135 LUTs"], role="own")
    d.block("oos", 5, 0, "OOS draws it", ["about 1 MB/s at", "30 records per", "second"], role="soft")
    d.block("trig", 2, 1, "Edge trigger", ["one channel:", "level, slope,", "hysteresis;", "370 LUTs"],
            role="own")
    for a, b in (("adc", "cap"), ("cap", "dec"), ("dec", "rec"), ("rec", "ro"), ("ro", "oos")):
        d.link(a, b)
    d.link("cap", "trig", sa="b", sb="l")
    d.link("trig", "rec", sa="r", sb="b", fa=0.62, kind="control", label="stop")
    d.link("trig", "ro", sa="r", sb="b", fa=0.3, kind="control", label="48-bit clock count")
    return d


def shell():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.78, gap_x=0.24, gap_y=0.40,
                verdict="Recommended: one shell for every image keeps the work small; the cost is the switch",
                verdict_kind="good")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["shell,", "fixed part"], role="own")
    d.block("feat", 2, 0, "Feature", ["the only part", "that differs"], role="own")
    d.block("fmt", 3, 0, "Formatter", ["shell"], role="own")
    d.block("dma", 4, 0, "PCIe DMA", ["shell,", "fixed part"], role="port")
    d.block("rk", 5, 0, "RK3399", ["OOS"], role="soft")
    d.block("prev", 2, 1, "Preview scope", ["shell,", "1,750 LUTs"], role="own")
    d.block("sw", 5, 1, "Switching", ["5–15 s and a", "full restart; JTAG", "or a flash write", "on a DHO"],
            role="problem")
    for a, b in (("adc", "cap"), ("cap", "feat"), ("feat", "fmt"), ("fmt", "dma"), ("dma", "rk")):
        d.link(a, b)
    d.link("cap", "prev", sa="b", sb="l")
    d.link("prev", "dma", sa="r", sb="b")
    return d


def rx_routes():
    d = Diagram(5, 2, cell_w=1.2, cell_h=0.70, gap_x=0.28, gap_y=0.40,
                verdict="Fits: the DDC receiver image takes 68 % of the LUTs; gap-free into the RK3399 while the "
                        "host keeps up",
                verdict_kind="good")
    d.block("wb", 0, 0, "Wideband DDC", ["62.5 MHz band,", "78.1 MSa/s,", "312.5 MB/s"], role="own")
    d.block("hb", 0, 1, "Half-bands", ["each halves the", "rate; one budgeted:", "39 MSa/s"], role="own")
    d.block("fmt", 1, 0, "Formatter", ["numbered", "packets"], role="own", rowspan=2)
    d.block("dma", 2, 0, "PCIe DMA", ["×2 link:", "603 MB/s"], role="port")
    d.block("mem", 2, 1, "DDR3", ["acquisition chip:", "0.86 s; DHO900", "pair: 1.7 s"], role="memory")
    d.block("ring", 3, 0, "RAM ring", ["1 GiB: 3.4 s"], role="memory")
    d.block("stick", 4, 0, "USB stick", ["35–40 MB/s: keeps", "up below about", "9 MSa/s complex"], role="port")
    top, bot = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("wb", "fmt", fb=top)
    d.link("wb", "hb", sa="b", sb="t", kind="optional", label="(d)")
    d.link("hb", "fmt", fb=bot, kind="optional")
    d.link("fmt", "dma", fa=top, label="(a)")
    d.link("fmt", "mem", fa=bot)
    d.link("mem", "dma", sa="t", sb="b", label="(b) afterwards, (c) as a buffer")
    d.link("dma", "ring")
    d.link("ring", "stick", kind="optional")
    return d


def lockin_image():
    return _dedicated([("ddc", "DDCs", ["4 narrowband,", "4 × 3,250 LUTs"], "own")], True, False,
                      "Fits: 79 % of the LUTs (36,518); 77 DSP slices, 48 %; 68 BRAM36, 72 %", "good",
                      preview_scope=True)


def hires_image():
    return _dedicated([("dig", "Digitizer", ["4 channels,", "4,700 LUTs"], "own")], False, True,
                      "Fits: 68 % of the LUTs (31,282); 3 DSP slices, 2 %; 47 BRAM36, 49 %", "good",
                      preview_scope=True)


def receiver_image():
    return _dedicated([("wb", "Wideband DDC", ["5,050 LUTs,", "46 DSP slices"], "own")], False, True,
                      "Fits: 68 % of the LUTs (31,632); 46 DSP slices, 29 %; 50 BRAM36, 53 %", "good",
                      preview_scope=True)


def ddc_hires_image():
    return _dedicated([("ddc", "DDCs", ["2 narrowband,", "2 × 3,250 LUTs"], "own"),
                       ("dig", "Digitizer", ["4,700 LUTs"], "problem")], True, True,
                      "Over the limit: 86 % of the LUTs (39,732); 79 % with the digitizer's adders in DSP slices, "
                      "which fits", "bad", preview_scope=True)


# -- Section 6.6: one wideband front for several DDCs ----------------------------------------------------------------
COMMON = ["infrastructure,", "DDS, DAC stage,", "AUX, formatter,", "preview: 23,518", "LUTs in all"]


def _front_in_ddc(title, lines, role, verdict, kind, note, selectors=False):
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.94, gap_x=0.24, gap_y=0.44, verdict=verdict, verdict_kind=kind)
    d.block("cap", 0, 0, "ADC capture", ["fixed part"], role="own")
    d.block("mix", 1, 0, "Mixer", ["16 DSP slices,", "16 products"], role="own")
    d.block("front", 2, 0, title, lines, role=role)
    d.block("cic", 3, 0, "CIC", [r"$R_\mathrm{CIC}$"], role="own")
    d.block("fir", 4, 0, "FIR by 2", ["48 taps"], role="own")
    d.block("com", 5, 0, "Common part", COMMON, role="own")
    d.block("nco", 1, 1, "NCO", ["8 phases", "per clock"], role="own")
    for a, b in (("cap", "mix"), ("mix", "front"), ("front", "cic"), ("cic", "fir"), ("fir", "com")):
        d.link(a, b)
    d.link("nco", "mix", sa="t", sb="b")
    if selectors:
        d.block("sel", 2, 1, "Selectors", ["for every mode:", "36 × 24 bit"], role="problem")
        d.link("sel", "front", sa="t", sb="b", kind="optional")
        x, _ = d.cell_xy(3, 1)
    else:
        x, _ = d.cell_xy(2, 1)
    _, yb = d.cell_xy(0, 1)
    d.note(x, yb + d.ch / 2, note, va="center")
    return d


def front_fifth():
    return _front_in_ddc("Front, order 5", ["three stages of", r"$(1+z^{-1})^5$, each", "by 2: 98 adders"],
                         "problem",
                         "Over the limit: 105 % of the LUTs (48,718) with a fifth-order first stage in each of four "
                         "DDCs", "bad",
                         "One of four DDCs: 6,300 LUTs each\ninstead of 3,250; as counted,\none-channel mode only")


def front_second():
    return _front_in_ddc("Front, order 2", ["three stages of", r"$(1+z^{-1})^2$, each", "by 2: 28 adders"], "own",
                         "Tight: 83 % of the LUTs (38,518), one-channel mode only; with selectors for every mode "
                         "95 %, over the limit", "limited",
                         "One of four DDCs: 3,750 LUTs;\n5,050 with the selectors", selectors=True)


def _shared_front(front, be_lines, verdict, kind):
    d = Diagram(4, 4, cell_w=1.55, cell_h=0.50, gap_x=0.34, gap_y=0.14, verdict=verdict, verdict_kind=kind)
    d.block("cap", 0, 0, "ADC capture", ["fixed part;", "1, 2 or 4", "channels"], role="own", rowspan=4)
    d.block("front", 1, 0, front[0], front[1], role=front[2], rowspan=4)
    d.block("com", 3, 0, "Common part", COMMON, role="own", rowspan=4)
    d.link("cap", "front")
    for r in range(4):
        k = f"be{r}"
        d.block(k, 2, r, f"Back end {r + 1}", be_lines, role="own")
        f = row_frac(d, 0, 4, r)
        d.link("front", k, fa=f)
        d.link(k, "com", fb=f)
    return d


def front_all_modes():
    return _shared_front(("Shared front", [r"oscillator at $f_c$,", "16 products; 98", "adders as 1 × 8,",
                                           "2 × 4 or 4 × 2", "lanes; selectors", "at 36 taps;", "7,250 LUTs"],
                          "problem"),
                         ["156.25 MSa/s in,", "mixer on 4 DSP"],
                         "Over the limit: 86 % of the LUTs (39,568); with the front's additions in DSP slices 78 %, "
                         "which fits", "bad")


def front_real():
    return _shared_front(("Real front at 0 Hz", ["no oscillator, no", "multipliers: the", "digitizer's",
                                                 "polyphase CIC,", "49 additions of", "17 bit; 2,150 LUTs"], "own"),
                         ["own oscillator, 2", "products per clock"],
                         "Fits: 74 % of the LUTs (34,068) in every channel mode; 71 % with the front's additions in "
                         "DSP slices", "good")


def front_mixed():
    d = Diagram(4, 4, cell_w=1.55, cell_h=0.50, gap_x=0.34, gap_y=0.14,
                verdict="Fits: 76 % of the LUTs (35,218), with 35 DSP slices and 57 BRAM36",
                verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["fixed part"], role="own", rowspan=4)
    d.block("front", 1, 0, "Real front at 0 Hz", ["2,150 LUTs"], role="own", rowspan=3)
    d.block("nb", 1, 3, "Narrowband DDC", ["above 29 MHz; 3,250 LUTs"], role="own", colspan=2)
    d.block("com", 3, 0, "Common part", COMMON, role="own", rowspan=4)
    d.link("cap", "front", fb=0.5, fa=row_frac(d, 0, 4, 1))
    d.link("cap", "nb", fa=row_frac(d, 0, 4, 3))
    d.link("nb", "com", fb=row_frac(d, 0, 4, 3))
    for r in range(3):
        k = f"be{r}"
        d.block(k, 2, r, f"Back end {r + 1}", ["2,100 LUTs"], role="own")
        d.link("front", k, fa=row_frac(d, 0, 3, r))
        d.link(k, "com", fb=row_frac(d, 0, 4, r))
    return d


def front_ddc_hires():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.62, gap_x=0.28, gap_y=0.22,
                verdict="Tight: 81 % of the LUTs (37,432) instead of 86 %; 74 % with the digitizer's adders in DSP "
                        "slices",
                verdict_kind="limited")
    d.block("cap", 0, 0, "ADC capture", ["fixed part"], role="own", rowspan=3)
    d.block("poly", 1, 0, "Polyphase CIC", ["the digitizer's,", "used as the", "real front"], role="own", rowspan=3)
    d.block("dig", 2, 0, "Digitizer", ["CICs per channel,", "FIR"], role="own")
    d.block("be1", 2, 1, "Back end 1", ["oscillator, mixer,", "CIC, FIR"], role="own")
    d.block("be2", 2, 2, "Back end 2", ["oscillator, mixer,", "CIC, FIR"], role="own")
    d.block("fmt", 3, 0, "Formatter", ["1,000 LUTs"], role="own", rowspan=3)
    d.block("rest", 4, 0, "Common part", ["DMA, DDR3, DAC", "stage, DDS, AUX,", "preview"], role="own",
            rowspan=3)
    d.link("cap", "poly")
    for r, k in enumerate(("dig", "be1", "be2")):
        f = row_frac(d, 0, 3, r)
        d.link("poly", k, fa=f)
        d.link(k, "fmt", fb=f)
    d.link("fmt", "rest")
    return d


# -- Section 6.7: streaming analog output through the generator ------------------------------------------------------
def host_stream():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40, top_extra=0.26,
                verdict="Fits: about 2,200 LUTs, 2 DSP slices and 8.5 BRAM36 in a lock-in image, with the "
                        "narrowband up-converter",
                verdict_kind="good")
    d.block("ram", 0, 0, "RK3399 RAM", ["waveform from", "the host"], role="memory")
    d.block("dma", 1, 0, "PCIe DMA", ["host-to-card,", "fixed part,", "unused today"], role="port")
    d.block("entry", 2, 0, "Stream entry", ["32 KiB FIFO,", "start at a", "clock count;", "850 LUTs"], role="own")
    d.block("up", 3, 0, "Up-converter", ["narrowband or", "wideband, or", "none at the", "full rate"], role="own")
    d.block("dacst", 4, 0, "DAC stage", ["selector,", "IF modulator"], role="own")
    d.block("dac", 5, 0, "AD9744 DAC", ["S models"], role="port")
    d.block("ring", 1, 1, "DDR3 ring", ["for full-rate", "streams"], role="memory")
    for a, b in (("ram", "dma"), ("dma", "entry"), ("entry", "up"), ("up", "dacst"), ("dacst", "dac")):
        d.link(a, b)
    d.link("dma", "ring", sa="b", sb="t", kind="optional")
    d.link("ring", "entry", sa="r", sb="b", kind="optional")
    e, r = d.blocks["entry"], d.blocks["ram"]
    ytop = e.y + e.h + 0.14
    d.link("entry", "ram", sa="t", sb="t", kind="feedback", label="status packet: underruns",
           via=[(e.x + e.w / 2, ytop), (r.x + r.w / 2, ytop)])
    return d


def nb_duc():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40,
                verdict="Fits: 1,350 LUTs, 2 DSP slices, 0.5 BRAM36; the images at the band edge are 63 dB down",
                verdict_kind="good")
    d.block("host", 0, 0, "Stream entry", ["host samples", r"at $f_\mathrm{clk}/(2R_\mathrm{CIC})$"],
            role="own")
    d.block("ddc", 0, 1, "DDC output", ["for a band", "at an IF"], role="own")
    d.block("sel", 1, 0, "Input select", ["2:1 of 32 bit"], role="own", rowspan=2)
    d.block("fir", 2, 0, "FIR by 2", ["interpolating,", "48 taps,", "2 DSP slices"], role="own")
    d.block("comb", 3, 0, "CIC combs", ["at the low rate,", "one 24-bit", "subtractor each"], role="own")
    d.block("integ", 4, 0, "Integrators", ["at 156.25 MHz,", "22–66 bit,", r"by $R_\mathrm{CIC}$"], role="own")
    d.block("scl", 5, 0, "Scaling", ["rounding to", "16 bit"], role="own")
    d.block("ifm", 5, 1, "IF modulator", ["in the DAC stage;", "a real stream", "uses I alone"], role="own")
    d.block("dac", 4, 1, "AD9744 DAC", ["S models"], role="port")
    t, b = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("host", "sel", fb=t)
    d.link("ddc", "sel", fb=b)
    d.link("sel", "fir", fa=t)
    for a, c in (("fir", "comb"), ("comb", "integ"), ("integ", "scl")):
        d.link(a, c)
    d.link("scl", "ifm", sa="b", sb="t")
    d.link("ifm", "dac", sa="l", sb="r")
    return d


def wb_duc():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.86, gap_x=0.28,
                verdict="Fits: 12 DSP slices and 300 LUTs; the transceiver image takes 73 % of the LUTs",
                verdict_kind="good")
    d.block("entry", 0, 0, "Stream entry", ["78.125 MSa/s", "complex"], role="own")
    d.block("hb", 1, 0, "Half-band by 2", ["interpolating, I", "and Q, 64 dB;", "12 DSP, 300 LUTs"], role="own")
    d.block("ifm", 2, 0, "IF modulator", ["156.25 MSa/s"], role="own")
    d.block("dac", 3, 0, "AD9744 DAC", ["S models"], role="port")
    d.block("out", 4, 0, "Output", ["62.5 MHz band", r"around $f_\mathrm{IF}$"], role="port")
    for a, b in (("entry", "hb"), ("hb", "ifm"), ("ifm", "dac"), ("dac", "out")):
        d.link(a, b)
    return d


def full_rate():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.86, gap_x=0.28,
                verdict="Untested: 156.25 MSa/s of real samples need 312.5 MB/s; the 32 KiB FIFO covers only 105 µs",
                verdict_kind="open")
    d.block("ram", 0, 0, "RK3399 RAM", ["312.5 MB/s", "needed"], role="memory")
    d.block("dma", 1, 0, "PCIe DMA", ["host-to-card:", "rate unmeasured"], role="port")
    d.block("fifo", 2, 0, "Stream entry", ["32 KiB FIFO:", "105 µs at the", "full rate"], role="problem")
    d.block("dacst", 3, 0, "DAC stage", ["no interpolator"], role="own")
    d.block("dac", 4, 0, "AD9744 DAC", ["real 16-bit", "samples, analog", "to 60 MHz"], role="port")
    for a, b in (("ram", "dma"), ("dma", "fifo"), ("fifo", "dacst"), ("dacst", "dac")):
        d.link(a, b)
    return d


def playback_ring():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.30,
                verdict="Recommended where the image has the DDR3; else 5,014 LUTs and 6 BRAM36 more, a placeholder "
                        "for the AXI paths",
                verdict_kind="good")
    d.block("ram", 0, 0, "RK3399 RAM", ["waveform"], role="memory")
    d.block("dma", 1, 0, "PCIe DMA", ["host-to-card"], role="port")
    d.block("logic", 2, 0, "Ring logic", ["200 LUTs and", "2 BRAM36 beside", "the capture logic"], role="own")
    d.block("entry", 3, 0, "Stream entry", ["32 KiB FIFO"], role="own")
    d.block("dacst", 4, 0, "DAC stage", ["selector,", "IF modulator"], role="own")
    d.block("dac", 5, 0, "AD9744 DAC", ["S models"], role="port")
    d.block("mem", 2, 1, "DDR3", ["DHO900 pair:", "1.7 s; acquisition", "chip: 0.86 s, at", "312.5 MB/s"],
            role="memory")
    for a, b in (("ram", "dma"), ("dma", "logic"), ("logic", "entry"), ("entry", "dacst"), ("dacst", "dac")):
        d.link(a, b)
    d.link("logic", "mem", sa="b", sb="t", both=True)
    return d


def stream_sources():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.62, gap_x=0.28, gap_y=0.22,
                verdict="Estimate: the host-to-card rate is unmeasured; USB streaming carries 4.88 MSa/s complex, "
                        "Ethernet 2.44 MSa/s",
                verdict_kind="open")
    d.block("usb", 0, 0, "Computer, USB", ["27–40 MB/s:", "4.88 MSa/s with", r"$R_\mathrm{CIC}$ = 16"], role="host")
    d.block("eth", 0, 1, "Computer, LAN", ["11.7 MB/s:", "2.44 MSa/s with", r"$R_\mathrm{CIC}$ = 32"], role="host")
    d.block("syn", 0, 2, "A72 cores", ["simple waveforms", "in real time"], role="soft")
    d.block("ram", 1, 0, "RK3399 RAM", ["312.5 MB/s are", "easy to read"], role="memory", rowspan=3)
    d.block("dma", 2, 0, "PCIe DMA", ["host-to-card:", "rate unmeasured"], role="port", rowspan=2)
    d.block("ddr", 2, 2, "DDR3", ["loaded", "beforehand"], role="memory")
    d.block("entry", 3, 0, "Stream entry", ["with its", "up-converter"], role="own", rowspan=3)
    d.block("dac", 4, 0, "DAC", ["156.25 MSa/s;", "to 60 MHz, or", "62.5 MHz around", r"$f_\mathrm{IF}$"],
            role="port", rowspan=3)
    for r, k in enumerate(("usb", "eth", "syn")):
        d.link(k, "ram", fb=row_frac(d, 0, 3, r))
    ram, dma = d.blocks["ram"], d.blocks["dma"]
    yc = dma.y + dma.h / 2
    d.link("ram", "dma", fa=(yc - ram.y) / ram.h)
    ent = d.blocks["entry"]
    d.link("dma", "entry", fb=(yc - ent.y) / ent.h)
    d.link("ddr", "entry", fb=row_frac(d, 0, 3, 2))
    d.link("entry", "dac")
    return d


def lockin_h_stream():
    d = Diagram(5, 3, cell_w=1.25, cell_h=0.62, gap_x=0.26, gap_y=0.30,
                verdict="Fits: 79 % of the LUTs (36,268); 23 DSP slices, 14 %; 62 BRAM36, 65 %",
                verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["fixed part"], role="own", rowspan=2)
    d.block("front", 1, 0, "Real front", ["2,150 LUTs"], role="own", rowspan=2)
    d.block("be", 2, 0, "4 back ends", ["2,100 LUTs and", "4 DSP slices", "each"], role="own", rowspan=2)
    d.block("rest", 3, 0, "Common part", COMMON, role="own", rowspan=2)
    d.block("rk", 4, 0, "RK3399", ["OOS"], role="soft")
    d.block("dac", 4, 1, "AD9744 DAC", ["S models"], role="port")
    d.block("ram", 1, 2, "RK3399 RAM", ["via the DMA"], role="memory")
    d.block("entry", 2, 2, "Stream entry", ["850 LUTs,", "8 BRAM36"], role="own")
    d.block("duc", 3, 2, "Narrowband DUC", ["1,350 LUTs,", "2 DSP slices"], role="own")
    for a, b in (("cap", "front"), ("front", "be"), ("be", "rest"), ("ram", "entry"), ("entry", "duc")):
        d.link(a, b)
    d.link("rest", "rk", fa=row_frac(d, 0, 2, 0))
    d.link("rest", "dac", fa=row_frac(d, 0, 2, 1))
    d.link("duc", "rest", sa="t", sb="b")
    return d


def transceiver():
    d = Diagram(5, 3, cell_w=1.2, cell_h=0.62, gap_x=0.28, gap_y=0.30,
                verdict="Fits: 73 % of the LUTs (33,832); 61 DSP slices, 38 %; 76 % with the narrowband up-converter "
                        "as well",
                verdict_kind="good")
    d.block("cap", 0, 0, "ADC capture", ["fixed part"], role="own")
    d.block("wb", 1, 0, "Wideband DDC", ["5,050 LUTs"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["1,000 LUTs"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["both directions,", "312.5 MB/s each"], role="port")
    d.block("rk", 4, 0, "RK3399", ["RAM"], role="soft")
    d.block("mem", 1, 1, "DDR3", ["512 MiB; sees", "1.25 GB/s"], role="memory")
    d.block("ctl", 2, 1, "DDR3 logic", ["elastic buffers", "and ring:", "+200 LUTs"], role="own")
    d.block("entry", 3, 1, "Stream entry", ["850 LUTs,", "8 BRAM36"], role="own")
    d.block("dac", 1, 2, "AD9744 DAC", ["62.5 MHz band"], role="port")
    d.block("dacst", 2, 2, "DAC stage", ["850 LUTs"], role="own")
    d.block("duc", 3, 2, "Wideband DUC", ["300 LUTs,", "12 DSP slices"], role="own")
    for a, b in (("cap", "wb"), ("wb", "fmt"), ("fmt", "dma")):
        d.link(a, b)
    d.link("dma", "rk", both=True)
    d.link("fmt", "ctl", sa="b", sb="t", both=True)
    d.link("ctl", "mem", sa="l", sb="r", both=True)
    d.link("dma", "entry", sa="b", sb="t")
    d.link("entry", "ctl", sa="l", sb="r", both=True)
    d.link("entry", "duc", sa="b", sb="t")
    d.link("duc", "dacst", sa="l", sb="r")
    d.link("dacst", "dac", sa="l", sb="r")
    return d


# -- Section 6.8: many demodulation frequencies on one input ---------------------------------------------------------
def bram_states():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40,
                verdict="Fits up to 512 frequencies: 63 % of the LUTs, 71 % of the block RAM; 1,024 take 91 %, over "
                        "the limit",
                verdict_kind="limited")
    d.block("cap", 0, 0, "ADC capture", ["fixed part"], role="own")
    d.block("front", 1, 0, "Real front", ["or a complex", "front: +2,650", "LUTs, +28 DSP"], role="own")
    d.block("hb", 2, 0, "Half-bands", ["down to", r"$f_s = f_\mathrm{clk}/M$"], role="own")
    d.block("be", 3, 0, "Back end", ["adder, table,", "2 mixer slices,", "CIC adders;", "2,150 LUTs"],
            role="own")
    d.block("lp", 4, 0, "Low-pass", ["first order per", "frequency, in", "place of the FIR"], role="own")
    d.block("out", 5, 0, "Outputs", [r"$M$ frequencies,", r"$f_\mathrm{clk}/(5M)$ each"], role="own")
    d.block("st", 3, 1, "State memory", ["1,360 bit per", "frequency: 21", "BRAM36 to 512,", "40 for 1,024"],
            role="problem")
    for a, b in (("cap", "front"), ("front", "hb"), ("hb", "be"), ("be", "lp"), ("lp", "out")):
        d.link(a, b)
    d.link("be", "st", sa="b", sb="t", both=True, label="every clock")
    return d


def software_demod():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40, legend_rows=3,
                verdict="Untested: 64 frequencies on 1.22 MSa/s, or 256 on 305 kSa/s, need 1.6 GFLOP/s of "
                        "unmeasured A72 capacity",
                verdict_kind="open")
    d.block("adc", 0, 0, "ADC", ["12 bit,", "1.25 GSa/s"], role="stock")
    d.block("dig", 1, 0, "Digitizer", ["beside the", "scope: 76 %"], role="own")
    d.block("fmt", 2, 0, "Formatter", ["numbered", "packets"], role="own")
    d.block("dma", 3, 0, "PCIe DMA", ["2.4 MB/s per", "channel at", "1.22 MSa/s"], role="port")
    d.block("ring", 4, 0, "RAM ring", ["in the RK3399"], role="memory")
    d.block("a72", 5, 0, "A72 cores", ["about 20", "operations per", "frequency and", "sample"], role="problem")
    d.block("dac", 5, 1, "DAC", [r"$X$ or a servo", "signal, late by", "milliseconds"], role="port")
    for a, b in (("adc", "dig"), ("dig", "fmt"), ("fmt", "dma"), ("dma", "ring"), ("ring", "a72")):
        d.link(a, b)
    d.link("a72", "dac", sa="b", sb="t", kind="optional")
    return d


def excitation():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.70, gap_x=0.30, gap_y=0.26,
                verdict="Estimate: a multi-tone DDS costs about 150 LUTs and one DSP slice per tone, or the host "
                        "streams the excitation",
                verdict_kind="open")
    d.block("dds", 0, 0, "Multi-tone DDS", ["about 150 LUTs and", "one DSP slice", "per tone"], role="own")
    d.block("ram", 0, 1, "RK3399 RAM", ["waveform from", "the host"], role="memory")
    d.block("entry", 1, 1, "Stream entry", ["with its", "up-converter"], role="own")
    d.block("dacst", 2, 0, "DAC stage", ["selector"], role="own", rowspan=2)
    d.block("dac", 3, 0, "AD9744 DAC", ["excitation of", "the frequencies", "on one input"], role="port",
            rowspan=2)
    t, b = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("dds", "dacst", fb=t)
    d.link("ram", "entry")
    d.link("entry", "dacst", fb=b, kind="optional")
    d.link("dacst", "dac")
    return d


# -- Sections 7 and 9: Step 0 with the stock FPGA, and the MHO900 ----------------------------------------------------
def step0_stock():
    d = Diagram(6, 2, cell_w=1.02, cell_h=0.86, gap_x=0.24, gap_y=0.40,
                verdict="Recommended first: the numbers with the stock FPGA, down to the 1/f corner and the drift, "
                        "which nobody has measured",
                verdict_kind="open")
    d.block("adc", 0, 0, "ADC", ["input", "terminated"], role="stock")
    d.block("fpga", 1, 0, "Stock FPGA", ["long records at", "1.25 GSa/s,", "gapped"], role="stock")
    d.block("rd", 2, 0, "PCIe reads", ["stock driver,", "280–340 MB/s"], role="port")
    d.block("sw", 3, 0, "Software", ["on the RK3399", "or a computer"], role="soft")
    d.block("model", 4, 0, "NumPy models", ["bit-true, of", "every filter"], role="host")
    d.block("chk", 5, 0, "Noise check", ["against", "bandwidth, in", "all three modes"], role="host")
    d.block("fir", 1, 1, "Dormant FIR", ["before or after", "the decimator?"], role="stock")
    d.block("usb", 3, 1, "Rear USB", ["same record,", "1 MiB requests:", r"$\Gamma_w$ and $t_0$"], role="port")
    d.block("box", 4, 1, "Software boxcar", ["over hardware", "segments"], role="soft")
    for a, b in (("adc", "fpga"), ("fpga", "rd"), ("rd", "sw"), ("sw", "model"), ("model", "chk")):
        d.link(a, b)
    d.link("fpga", "fir", sa="b", sb="t", kind="control", label="check its place")
    d.link("sw", "usb", sa="b", sb="t", fa=0.4, fb=0.4)
    s, bx = d.blocks["sw"], d.blocks["box"]
    gy = gap_y(d, 0)
    d.link("sw", "box", sa="b", sb="t", fa=0.85, fb=0.3,
           via=[(s.x + 0.85 * s.w, gy), (bx.x + 0.3 * bx.w, gy)])
    return d


def mho900():
    d = Diagram(5, 1, cell_w=1.2, cell_h=0.86, gap_x=0.28,
                verdict="Not counted: on the XC7K160T boards several DDCs and the digitizer fit together; FMK230T "
                        "boards need Fudan's tools",
                verdict_kind="open")
    d.block("adc", 0, 0, "Two RT8847IQ", ["4, 2 or 1 GSa/s", "with 1, 2 or", "3–4 channels"], role="stock")
    d.block("cap", 1, 0, "ADC capture", ["16 samples per", "250 MHz clock"], role="own")
    d.block("mix", 2, 0, "Mixer", ["32 DSP slices", "per DDC; tuning", "to about 1 GHz"], role="own")
    d.block("dec", 3, 0, "Decimators", ["DDCs and the", "digitizer"], role="own")
    d.block("io", 4, 0, "LAN and USB", ["same main board:", "the DHO's limits"], role="port")
    for a, b in (("adc", "cap"), ("cap", "mix"), ("mix", "dec"), ("dec", "io")):
        d.link(a, b)
    return d


def mho900_dac():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.70, gap_x=0.30, gap_y=0.26,
                verdict="Not counted: I and Q, or X and Y, leave as two analog signals; an own image needs a JESD204B "
                        "transmitter for the DAC38J82",
                verdict_kind="open")
    d.block("ddc", 0, 0, "DDC output", [r"$I$ and $Q$, or", r"$X$ and $Y$"], role="own")
    d.block("host", 0, 1, "Host stream", ["from the RK3399"], role="soft")
    d.block("jesd", 1, 0, "JESD204B", ["transmitter in the", "own image, for", "whatever goes", "to the DAC"],
            role="problem", rowspan=2)
    d.block("dac", 2, 0, "DAC38J82", ["2 channels at", "1 GSa/s, 16 bit"], role="port", rowspan=2)
    d.block("o1", 3, 0, "Output 1", [r"$I$ or $X$, 100 MHz"], role="port")
    d.block("o2", 3, 1, "Output 2", [r"$Q$ or $Y$, 100 MHz"], role="port")
    t, b = row_frac(d, 0, 2, 0), row_frac(d, 0, 2, 1)
    d.link("ddc", "jesd", fb=t)
    d.link("host", "jesd", fb=b)
    d.link("jesd", "dac")
    d.link("dac", "o1", fa=t)
    d.link("dac", "o2", fa=b)
    return d


DIAGRAMS = {
    "ddc_nb_ddc": nb_ddc,
    "ddc_wb_ddc": wb_ddc,
    "ddc_host_decimation": host_decimation,
    "ddc_hires_digitizer": hires_digitizer,
    "ddc_anti_alias": anti_alias,
    "ddc_ddr3_capture": ddr3_capture,
    "ddc_ddr3_elastic": ddr3_elastic,
    "ddc_bram_buffer": bram_buffer,
    "ddc_pcie": pcie,
    "ddc_usbtmc_today": usbtmc_today,
    "ddc_usbtmc_large": usbtmc_large,
    "ddc_usbtmc_oos": usbtmc_oos,
    "ddc_usb_bulk": usb_bulk,
    "ddc_usb_network": usb_network,
    "ddc_packing": packing,
    "ddc_front_port": front_port,
    "ddc_eth_tcp": eth_tcp,
    "ddc_eth_alternatives": eth_alternatives,
    "ddc_dac_output": dac_output,
    "ddc_aux_out": aux_out,
    "ddc_both_at_once": both_at_once,
    "ddc_point_s1": point_s1,
    "ddc_point_s2": point_s2,
    "ddc_point_s3": point_s3,
    "ddc_point_d1": point_d1,
    "ddc_point_d2": point_d2,
    "ddc_point_d3": point_d3,
    "ddc_point_d4": point_d4,
    "ddc_droop_downstream": droop_downstream,
    "ddc_no_decimating_filter": no_dec_filter,
    "ddc_halfband": halfband,
    "ddc_adders_in_dsp": adders_in_dsp,
    "ddc_lockin_ddc": lockin_ddc,
    "ddc_point_s4": point_s4,
    "ddc_preview_scope": preview_scope,
    "ddc_shell": shell,
    "ddc_rx_routes": rx_routes,
    "ddc_lockin_image": lockin_image,
    "ddc_hires_image": hires_image,
    "ddc_receiver_image": receiver_image,
    "ddc_ddc_hires_image": ddc_hires_image,
    "ddc_front_fifth_order": front_fifth,
    "ddc_front_second_order": front_second,
    "ddc_front_all_modes": front_all_modes,
    "ddc_front_real": front_real,
    "ddc_front_mixed": front_mixed,
    "ddc_front_ddc_hires": front_ddc_hires,
    "ddc_host_stream": host_stream,
    "ddc_nb_duc": nb_duc,
    "ddc_wb_duc": wb_duc,
    "ddc_full_rate": full_rate,
    "ddc_playback_ring": playback_ring,
    "ddc_stream_sources": stream_sources,
    "ddc_lockin_h_stream": lockin_h_stream,
    "ddc_transceiver": transceiver,
    "ddc_bram_states": bram_states,
    "ddc_software_demod": software_demod,
    "ddc_excitation": excitation,
    "ddc_step0_stock": step0_stock,
    "ddc_mho900": mho900,
    "ddc_mho900_dac": mho900_dac,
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
