"""One-off: make build_r16.py from build_r15.py (or rebase the pending draft builder) by stating, in Section 11's
snippets paragraph, that the 2.5 GT/s request and the link it trains are OOS's, since Rigol's own firmware requests
Gen2 (seen on a DHO1074 under the stock system, OOS issue #619). No numbers change.

Usage: python patch_builder_underoos.py <builder in> <builder out>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text
old = (r'''"was merged on 3 December 2026 the DHO's device tree requests that speed while it still configures four lanes. "
      "The FPGA's PCIe endpoint in the stock image advertises at most two lanes, so the stock link trains 2.5 GT/s on "
      "two lanes; with the earlier request it trained 5.0 GT/s on two (the OOS maintainer's cold-boot readings on a "''')
new = (r'''"was merged on 3 December 2026 OOS's device tree for the DHO requests that speed while it still configures four "
      "lanes. The FPGA's PCIe endpoint in the stock image advertises at most two lanes, so under OOS the stock image's "
      "link trains 2.5 GT/s on two lanes; with OOS's earlier request it trained 5.0 GT/s on two (the OOS maintainer's "
      "cold-boot readings on a "''')
assert text.count(old) == 1, text.count(old)
out.write_text(text.replace(old, new), encoding="utf-8")
print("written", out)
