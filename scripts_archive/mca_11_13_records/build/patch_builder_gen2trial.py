"""One-off: make build_r15.py from build_r14.py (or rebase the pending draft builder) by adding, to Section 11's
snippets paragraph, the decision to try 5 GT/s in our own OOS fork (device tree back to Gen2, Linux commit
84d08ff902f1 reverted where the kernel carries it, a soak test first) and what two lanes at 5 GT/s would give the
snippets if that trial passes.

Usage: python patch_builder_gen2trial.py <builder in> <builder out>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text
old = (r'''"would use $520/1000 = 52$ % of that link's raw rate, a throughput not yet measured at that speed. At $10^{5}$ "
      "pulses a second the 52 MB/s fit the stock two lanes. Ethernet''')
new = (r'''"would use $520/1000 = 52$ % of that link's raw rate, a throughput not yet measured at that speed. Our own OOS "
      "fork will try 5 GT/s again, with the device tree requesting it and commit 84d08ff902f1 reverted where the "
      "kernel carries it, and will run a soak test before that speed carries any measurement; if the trial passes, two "
      "lanes at 5 GT/s, on which the maintainer's test images streamed 602.9 MB/s, would also carry the snippets, at "
      "$520/602.9 = 86$ % of that measured rate. At $10^{5}$ "
      "pulses a second the 52 MB/s fit the stock two lanes. Ethernet''')
assert text.count(old) == 1, text.count(old)
out.write_text(text.replace(old, new), encoding="utf-8")
print("written", out)
