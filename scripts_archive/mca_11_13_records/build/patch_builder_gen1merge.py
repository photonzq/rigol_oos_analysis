"""One-off: make build_r14.py from build_r13.py (or rebase the pending draft builder) for Section 11's PCIe sentence on
the snippets, after OOS pull request #793 was merged on 3 December 2026: the DHO's device tree now requests 2.5 GT/s
and keeps four lanes, the stock endpoint offers two, so the stock link trains 2.5 GT/s on two lanes (500 MB/s raw),
and snippets at 10^6 pulses a second need an own image that trains all four lanes.

Usage: python patch_builder_gen1merge.py <builder in> <builder out>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text
old = (r'''"second for $K$ = 4 templates; at $10^{6}$ pulses a second it is 520 MB/s and $10^{9}$ multiply-adds. The PCIe "
      "link has been measured on a DHO924S. Under OOS, whose device tree requests 5.0 GT/s, the FPGA's PCIe endpoint "
      "in the stock image advertises at most two lanes at 5.0 GT/s, and the link trains 5.0 GT/s on those two lanes "
      "(cold-boot readings by the OOS maintainer in OOS pull request #793, 2 December 2026). The maintainer's own test "
      "images streamed up to 575 MiB/s, $575 \\times 1.048576 = 602.9$ MB/s, to the RK3399 on such a link, and "
      "752 MiB/s, 788.5 MB/s, when they trained all four lanes that the board wires, again at 5.0 GT/s; from there "
      "the limit seemed to lie on the RK3399's side (EEVblog OOS thread, post msg6412633, 25 November 2026). The "
      "snippets' 520 MB/s would use $520/602.9 = 86$ % of the first rate and $520/788.5 = 66$ % of the second. The "
      "RK3399, however, is specified for 2.5 GT/s only, which Linux commit 84d08ff902f1 enforces; OOS issue #769 and "
      "pull request #793 propose that speed for the DHO's device tree, and the maintainer had not decided by "
      "2 December. With 8b/10b coding, 2.5 GT/s is $2.5\\ \\text{GT/s} \\times 8/10 / 8 = 250$ MB/s per lane before "
      "the packets' headers and framing, so two lanes carry at most 500 MB/s, less than the 520 MB/s even before that "
      "overhead, and four lanes at most 1000 MB/s. Snippets at $10^{6}$ pulses a second therefore need either the "
      "5.0 GT/s at which the stock link runs today, above the processor's rating, or an own image that trains all "
      "four lanes at 2.5 GT/s, whose throughput has not been measured. Ethernet carries 11.7 MB/s, measured over SSH "
      "on the scope's "''')
new = (r'''"second for $K$ = 4 templates; at $10^{6}$ pulses a second it is 520 MB/s and $10^{9}$ multiply-adds. The "
      "RK3399 is specified for 2.5 GT/s only, which Linux commit 84d08ff902f1 enforces, and since OOS pull request #793 "
      "was merged on 3 December 2026 the DHO's device tree requests that speed while it still configures four lanes. "
      "The FPGA's PCIe endpoint in the stock image advertises at most two lanes, so the stock link trains 2.5 GT/s on "
      "two lanes; with the earlier request it trained 5.0 GT/s on two (the OOS maintainer's cold-boot readings on a "
      "DHO924S in that pull request, 2 December 2026). With 8b/10b coding, 2.5 GT/s is "
      "$2.5\\ \\text{GT/s} \\times 8/10 / 8 = 250$ MB/s per lane before the packets' headers and framing, so two lanes "
      "carry at most 500 MB/s, less than the 520 MB/s even before that overhead, and four lanes at most 1000 MB/s. "
      "The rates measured so far were all at 5.0 GT/s: the maintainer's own test images streamed up to 575 MiB/s, "
      "$575 \\times 1.048576 = 602.9$ MB/s, to the RK3399 on two lanes, and 752 MiB/s, 788.5 MB/s, when they trained "
      "all four lanes that the board wires; from there the limit seemed to lie on the RK3399's side (EEVblog OOS "
      "thread, post msg6412633, 25 November 2026). Snippets at $10^{6}$ pulses a second therefore need an own image "
      "whose endpoint trains all four lanes, which the root port's four-lane configuration allows; at 2.5 GT/s they "
      "would use $520/1000 = 52$ % of that link's raw rate, a throughput not yet measured at that speed. At $10^{5}$ "
      "pulses a second the 52 MB/s fit the stock two lanes. Ethernet carries 11.7 MB/s, measured over SSH "
      "on the scope's "''')
assert text.count(old) == 1, text.count(old)
out.write_text(text.replace(old, new), encoding="utf-8")
print("written", out)
