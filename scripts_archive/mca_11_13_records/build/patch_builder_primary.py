"""One-off: make build_r11.py from build_r10.py by citing primary sources, instead of the main note, in Section 11's
sentence on the PCIe ring and Ethernet (user's rule: notes cite primary sources, not the user's other notes), with the
link rates derived in place.

Usage: python patch_builder_primary.py <build_r10.py> <build_r11.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text
old = (r'''"ring carried 752 MiB/s, 788.5 MB/s, on four lanes (main note Section 6.3), within the 820 to 860 MB/s that "
      "four lanes carry at the RK3399's specified 2.5 GT/s; two lanes at that rate carry 410 to 430 MB/s, less than "
      "the 520 MB/s, so snippets at $10^{6}$ pulses a second need all four lanes (main note Section 5.5). Ethernet "
      "carries 11.7 MB/s (main note Section 5.7). This is the most "''')
new = (r'''"ring carried 752 MiB/s, 788.5 MB/s, on four lanes in the OOS maintainer's own test image (EEVblog OOS thread, "
      "post msg6412633, 25 November 2026). The RK3399 is specified for 2.5 GT/s, which Linux commit 84d08ff902f1 "
      "enforces and OOS issue #769 sets in the DHO's device tree; with 8b/10b coding that is "
      "$2.5\\ \\text{GT/s} \\times 8/10 / 8 = 250$ MB/s per lane, of which 82 to 86 % carries data with 128-byte "
      "payloads, the rest going to the packets' headers and framing. Four lanes therefore carry 820 to 860 MB/s, "
      "which holds the measured rate, and two lanes 410 to 430 MB/s, less than the 520 MB/s, so snippets at "
      "$10^{6}$ pulses a second need all four lanes. Ethernet carries 11.7 MB/s, measured over SSH on the scope's "
      "100 Mbit link (EEVblog post msg6405947). This is the most "''')
assert text.count(old) == 1
out.write_text(text.replace(old, new), encoding="utf-8")
print("written", out)
