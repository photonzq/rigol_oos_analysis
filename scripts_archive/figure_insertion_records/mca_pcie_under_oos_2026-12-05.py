"""The MCA plan's streaming snapshot (Section 6, design V2): the 2.5 GT/s link is OOS's (5 Dec 2026).

Rigol's own firmware requests Gen2 (a DHO1074, OOS issue #619), so the link the maintainer measured at 2.5 GT/s on two
lanes in pull request #793 is marked as the stock FPGA image's link under OOS. Wording only.

Run from the folder that holds MCA_implementation_plan.md:
    python mca_pcie_under_oos_2026-12-05.py <expected first 12 hex digits of the plan's SHA-256>
The plan is changed only when its hash matches; the block runs from the line that starts "  is two windows, and
100 k/s gives 60,410." to the line that ends "What can bind is the host's" (at most 12 lines) and must hold the old
text once.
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
ends = [k for k in range(i, min(i + 12, len(lines))) if lines[k].endswith("What can bind is the host's")]
assert len(ends) == 1, f"end found {len(ends)} times"
j = ends[0]
text = " ".join(s.strip() for s in lines[i:j + 1])
old = "the maintainer's cold-boot test there found the stock FPGA's link at 2.5 GT/s on two lanes."
new = "the maintainer's cold-boot test there found the link of the stock FPGA image, under OOS, at 2.5 GT/s on two lanes."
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
