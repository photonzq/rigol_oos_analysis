"""One-off: make build_r12.py from build_r11.py by dropping the unsourced 82-86 % packet efficiency from Section 11's PCIe
sentence; the raw rate from 2.5 GT/s and 8b/10b decides the two-lane case on its own.

Usage: python patch_builder_raw.py <build_r11.py> <build_r12.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text
old = (r'''"$2.5\\ \\text{GT/s} \\times 8/10 / 8 = 250$ MB/s per lane, of which 82 to 86 % carries data with 128-byte "
      "payloads, the rest going to the packets' headers and framing. Four lanes therefore carry 820 to 860 MB/s, "
      "which holds the measured rate, and two lanes 410 to 430 MB/s, less than the 520 MB/s, so snippets at "
      "$10^{6}$ pulses a second need all four lanes.''')
new = (r'''"$2.5\\ \\text{GT/s} \\times 8/10 / 8 = 250$ MB/s per lane before the packets' headers and framing. Four "
      "lanes therefore carry at most 1000 MB/s, which holds the measured rate, and two lanes at most 500 MB/s, less "
      "than the 520 MB/s even before that overhead, so snippets at $10^{6}$ pulses a second need all four lanes.''')
assert text.count(old) == 1
out.write_text(text.replace(old, new), encoding="utf-8")
print("written", out)
