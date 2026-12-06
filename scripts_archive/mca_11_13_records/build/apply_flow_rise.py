"""One-off: add the flow diagrams of Section 12's rise-time histograms to flow_mca.py (in OOS from list mode, chosen;
in the gateware, rejected), register them after the XRF image, list them in the docstring, and give the XRF image's
badge X1's new shares (the ratio test and the peak's list-mode word counted). Writes to <out> only if flow_mca.py's
SHA-256 starts with the given prefix; keeps its line endings.

Usage: python apply_flow_rise.py <flow_mca.py> <sha prefix> <out>
"""
import hashlib
import sys
from pathlib import Path

src, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
raw = src.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"flow_mca.py changed: {sha[:12]}, expected {prefix}; nothing written")
text = raw.decode("utf-8")
crlf = "\r\n" in text
text = text.replace("\r\n", "\n")

FUNCS = '''def rise_host():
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
    d.link("adc", "fast", sa="b", sb="l", label="raw\\nsamples")
    d.link("b", "test", label="height")
    d.link("fast", "peak", label="output,\\ntrigger")
    d.link("peak", "test", sa="t", sb="b", label="peak")
    d.link("test", "fmt", label="height, peak,\\nflag")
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
    d.link("div", "win", label="ratio,\\n10 bits")
    d.link("win", "hist", label="bin")
    d.link("hist", "oos", sa="b", sb="t", label="counts")
    return d


'''


def swap(t, old, new):
    assert t.count(old) == 1, (old[:70], t.count(old))
    return t.replace(old, new)


text = swap(text, "def sca_fpga():\n", FUNCS + "def sca_fpga():\n")
text = swap(text, '    "mca_xrf_image": xrf_image,\n',
            '    "mca_xrf_image": xrf_image,\n    "mca_rise_host": rise_host,\n    "mca_rise_fpga": rise_fpga,\n')
text = swap(text,
            "rejected) and the one-channel XRF image, and Section 13's single-channel analysers (in the FPGA, chosen; on\n"
            "the host, limited; the shaped pulse on an analog output, open).",
            "rejected) and the one-channel XRF image, with its rise-time discrimination and rise histograms in OOS (chosen)\n"
            "and a rise histogram in the gateware (rejected), and Section 13's single-channel analysers (in the FPGA,\n"
            "chosen; on the host, limited; the shaped pulse on an analog output, open).")
text = swap(text,
            '    d = _labelled(4, 2, "Fits: 55 % of the LUTs and 54 % of the block RAM with 8192 channels and the pulser, 59 % of "\n'
            '                        "the LUTs with the SCA mode", "good", legend_rows=2)\n',
            '    d = _labelled(4, 2, "Fits: 56 % of the LUTs and 54 % of the block RAM with 8192 channels and the pulser, 60 % of "\n'
            '                        "the LUTs with the SCA mode", "good", legend_rows=2)\n')
NEW_DOC = ("rejected) and the one-channel XRF image, with its rise-time discrimination and rise histograms in OOS (chosen)\n"
           "and a rise histogram in the gateware (rejected), and Section 13's single-channel analysers (in the FPGA,\n"
           "chosen; on the host, limited; the shaped pulse on an analog output, open).")
for ln in FUNCS.split("\n"):                      # only the lines added here; older lines are left as they are
    assert len(ln) <= 120, ln
for ln in NEW_DOC.split("\n"):
    assert len(ln) <= 117, ln
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
