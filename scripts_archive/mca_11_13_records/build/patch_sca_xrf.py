"""One-off: bring mca_sca_xrf.py's rise-time item in line with the plan's Section 12 (the ratio test in one DSP48E1,
and the fast peak in a second list-mode word for rise histograms), keeping CRLF.

Usage: python patch_sca_xrf.py <mca_sca_xrf.py> <sha prefix> <out>
"""
import hashlib
import sys
from pathlib import Path

src, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
raw = src.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"mca_sca_xrf.py changed: {sha[:12]}, expected {prefix}; nothing written")
text = raw.decode("utf-8")
crlf = "\r\n" in text
text = text.replace("\r\n", "\n")


def swap(t, old, new):
    assert t.count(old) == 1, (old[:70], t.count(old))
    return t.replace(old, new)


text = swap(text, '"""Resources of two additions to the MCA of', '"""Resources of three additions to the MCA of')
text = swap(text,
            "  rise-time discrimination, a reset lockout for reset-type preamplifiers, and 8192 histogram channels;\n",
            "  rise-time discrimination by the ratio of the height to the fast peak, with the peak in a second list-mode word\n"
            "  for rise histograms on the host (Section 12), a reset lockout for reset-type preamplifiers, and 8192 histogram\n"
            "  channels;\n"
            "- a histogram of that ratio in the gateware, which Section 12 rejects because OOS builds it from list mode;\n")
text = swap(text,
            "\n\ndef block(items):\n",
            '\n\ndef rise_fpga_items():\n'
            '    """Rejected in Section 12: a histogram of h_s/h_f in the gateware, beside the height histogram."""\n'
            '    return [\n'
            '        ("Sequential divider: one 24-bit add/subtract iterated, the divisor (24 bit), the quotient (10 bit), "\n'
            '         "the iteration counter (4 bit) and its comparison",\n'
            '         dhr.add(dhr.adder(24), dhr.reg(24), dhr.reg(10), dhr.adder(4), dhr.comparator(4))),\n'
            '        ("Bin window: the offset\'s subtraction (10 bit) and the range\'s comparison (10 bit)",\n'
            '         dhr.add(dhr.adder(10), dhr.comparator(10))),\n'
            '        ("Second histogram engine, as design B\'s: address (14 bit), increment (32 bit), saturation test, state",\n'
            '         dhr.add(dhr.reg(14), dhr.adder(32), dhr.comparator(32), dhr.lump(30, 40))),\n'
            '        ("Second histogram memory, 1024 x 32 bit (Eq. 21)", dhr.bram(1024, 32)),\n'
            '        ("Read-back: 2:1 of 32 bit between the two memories", dhr.mux(2, 32)),\n'
            '        ("Registers\' interface: the window\'s offset and scale", dhr.lump(20, 20)),\n'
            '    ]\n'
            '\n\ndef block(items):\n')
text = swap(text,
            '        ("Rise-time discrimination: counter from the fast trigger (10 bit), the fast filter\'s 10 % and 90 % "\n'
            '         "crossings (2 x 16 bit), a window on the rise time (2 x 10 bit), registers, flag",\n'
            '         dhr.add(dhr.adder(10), dhr.times(2, dhr.comparator(16)), dhr.times(2, dhr.comparator(10)), dhr.reg(20),\n'
            '                 dhr.lump(4, 2))),\n',
            '        ("Rise-time discrimination by the ratio of the height to the fast peak (plan Section 12): the maximum "\n'
            '         "register\'s comparison (16), the window counter and its comparison (16), the product\'s 24-bit comparison "\n'
            '         "(24), the threshold\'s comparison (16), a counter of the rejected pulses (32) and the registers\' interface "\n'
            '         "(20), 90 flip-flops, one DSP48E1 for k times the peak",\n'
            '         dhr.add(dhr.lump(124, 90), dhr.dsp(1))),\n'
            '        ("The fast peak in a second 64-bit list-mode word, for rise histograms on the host: its register and its "\n'
            '         "2:1 selection into the FIFO", dhr.add(dhr.reg(64), dhr.mux(2, 64))),\n')
text = swap(text,
            '          dhr.allowed(xrf_items()[0][1])[0], 800, 50)\n',
            '          dhr.allowed(xrf_items()[0][1])[0], 800, 50)\n'
            '    check("rise-time discrimination alone, LUTs with the allowance (plan Section 12: about 200)",\n'
            '          dhr.allowed(xrf_items()[1][1])[0], 200, 0)\n'
            '    check("the second list-mode word alone, LUTs with the allowance (plan Section 12: about 100)",\n'
            '          dhr.allowed(xrf_items()[2][1])[0], 100, 0)\n'
            '    rh = show("\\nA rise histogram in the gateware, rejected in Section 12 (raw LUT, FF, DSP, BRAM36):",\n'
            '              rise_fpga_items())\n'
            '    check("rise histogram in the gateware, LUTs with the allowance (plan Section 12: 300)", rh[0], 300, 0)\n'
            '    check("rise histogram in the gateware, flip-flops with the allowance (plan Section 12: 350)", rh[1], 350,\n'
            '          0)\n'
            '    check("rise histogram in the gateware, BRAM36 (plan Section 12: 1)", rh[3], 1, 0)\n')
for ln in text.split("\n"):
    assert len(ln) <= 120, ln
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
