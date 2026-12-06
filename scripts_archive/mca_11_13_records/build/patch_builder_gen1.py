"""One-off: make build_r10.py from build_r9.py by stating, in Section 11's snippet design, that the 752 MiB/s of the
PCIe ring was measured on four lanes, which the RK3399's specified 2.5 GT/s still carries, while two lanes at that rate
fall below the snippets' 520 MB/s at 10^6 pulses a second (main note Section 5.5).

Usage: python patch_builder_gen1.py <build_r9.py> <build_r10.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text
old = (r'''"second for $K$ = 4 templates; at $10^{6}$ pulses a second it is 520 MB/s and $10^{9}$ multiply-adds. The PCIe "
      "ring takes 752 MiB/s (main note Section 6.3), Ethernet 11.7 MB/s (main note Section 5.7). This is the most "''')
new = (r'''"second for $K$ = 4 templates; at $10^{6}$ pulses a second it is 520 MB/s and $10^{9}$ multiply-adds. The PCIe "
      "ring carried 752 MiB/s, 788.5 MB/s, on four lanes (main note Section 6.3), within the 820 to 860 MB/s that "
      "four lanes carry at the RK3399's specified 2.5 GT/s; two lanes at that rate carry 410 to 430 MB/s, less than "
      "the 520 MB/s, so snippets at $10^{6}$ pulses a second need all four lanes (main note Section 5.5). Ethernet "
      "carries 11.7 MB/s (main note Section 5.7). This is the most "''')
assert text.count(old) == 1
out.write_text(text.replace(old, new), encoding="utf-8")
print("written", out)
