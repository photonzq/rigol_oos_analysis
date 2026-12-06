"""The MCA plan's streaming snapshot (Section 6, design V2): OOS now requests 2.5 GT/s (3 Dec 2026).

OOS pull request #793 ("Kernel: request Gen1 PCIe training on DHO boards") was merged on 3 December 2026 at 17:46 UTC
and closed issue #769; the DHO device tree now requests Gen1 while keeping four lanes, and the maintainer's cold-boot
test in #793 found the stock FPGA's link at 2.5 GT/s on two lanes. The sentence states that instead of a proposal.

Run from the folder that holds MCA_implementation_plan.md:
    python mca_pcie_gen1_merged_2026-12-03.py <expected first 12 hex digits of the plan's SHA-256>
The plan is changed only when its hash matches; the block runs from the line that starts "  is two windows, and
100 k/s gives 60,410." to the line "  What can bind is the host's" (at most 12 lines) and must hold the old text once.
Rewrapped at 118 characters with math kept on one line. LF line endings.
"""
import hashlib
import re
import sys
import textwrap

sys.stdout.reconfigure(encoding="utf-8")
expect = sys.argv[1]
PLAN = "MCA_implementation_plan.md"


def sha12(b):
    return hashlib.sha256(b).hexdigest()[:12]


raw = open(PLAN, "rb").read()
if sha12(raw) != expect:
    sys.exit(f"plan hash {sha12(raw)} differs from {expect}; nothing changed")
lines = raw.decode("utf-8").split("\n")

starts = [i for i, s in enumerate(lines) if s.startswith("  is two windows, and 100 k/s gives 60,410.")]
assert len(starts) == 1, f"start found {len(starts)} times"
i = starts[0]
ends = [k for k in range(i, min(i + 12, len(lines))) if lines[k] == "  What can bind is the host's"]
assert len(ends) == 1, f"end found {len(ends)} times"
j = ends[0]
text = " ".join(s.strip() for s in lines[i:j + 1])
old = ("Today the DHO's link trains at 5.0 GT/s on its two lanes, twice that; OOS issue #769 and pull request #793 propose "
       "2.5 GT/s, and the maintainer's cold-boot test in #793 (2 December 2026) found 2.5 GT/s on two lanes with that "
       "request.")
new = ("OOS's device tree has requested that speed since pull request #793 (merged 3 December 2026), and the "
       "maintainer's cold-boot test there found the stock FPGA's link at 2.5 GT/s on two lanes.")
assert text.count(old) == 1, f"old text found {text.count(old)} times"
text = text.replace(old, new)
protected = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", "\x07"), text)
new_lines = [ln.replace("\x07", " ") for ln in textwrap.wrap(protected, width=118, initial_indent="  ",
                                                             subsequent_indent="  ", break_long_words=False,
                                                             break_on_hyphens=False)]
for ln in new_lines:
    assert not re.match(r"  ([-*+] |\d+[.)] |#)", ln), f"a wrapped line would change the structure: {ln!r}"
lines[i:j + 1] = new_lines
out = "\n".join(lines).encode("utf-8")
open(PLAN, "wb").write(out)
print(PLAN, sha12(raw), "->", sha12(out), "| lines", i + 1, "to", i + len(new_lines))
print("\n".join(new_lines))
