"""The MCA plan's streaming snapshot (Section 6, design V2): the PCIe sentence cites primary sources (1 Dec 2026).

The sentence now names the RK3399 datasheet's 2.5 GT/s (as Linux commit 84d08ff902f1 cites it) and OOS issue #769, and
derives the two lanes' raw rate from the speed and the 8b/10b line code, instead of pointing to another note.

Run from the folder that holds MCA_implementation_plan.md:
    python mca_pcie_gen1_sources_2026-12-01.py <expected first 12 hex digits of the plan's SHA-256>
The plan is changed only when its hash matches and the five lines are found exactly once. Rewrapped at 118 characters
with math kept on one line. LF line endings. The plan only: the scripts index row is added separately.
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

old_block = [
    "  is two windows, and 100 k/s gives 60,410. One channel needs 1,056 bytes per snapshot, 10 MB/s at 10 k/s and 80 MB/s",
    "  at 100 k/s, well inside the 410–430 MB/s of data that two PCIe lanes carry at 2.5 GT/s, the only speed the RK3399 is",
    "  specified for (Linux commit `84d08ff902f1`; main note Section 5.5). The GPU's share does not grow with the rate: it",
    "  uploads one map of $970 \\times 448 \\times 2$ B = 869 kB per frame, 26 MB/s at 30 frames a second, however many",
    "  snapshots went into it. What can bind is the host's",
]
hits = [i for i in range(len(lines) - len(old_block) + 1) if lines[i:i + len(old_block)] == old_block]
assert len(hits) == 1, f"block found {len(hits)} times"
i = hits[0]
text = " ".join(s.strip() for s in old_block)
old = ("well inside the 410–430 MB/s of data that two PCIe lanes carry at 2.5 GT/s, the only speed the RK3399 is "
       "specified for (Linux commit `84d08ff902f1`; main note Section 5.5).")
new = ("well inside what two PCIe lanes carry at 2.5 GT/s, the only speed the RK3399 is specified for (its datasheet, "
       "which Linux commit `84d08ff902f1` cites when it fixes that speed; OOS issue #769 sets the DHO's device tree to "
       "it): $2 \\times 2.5\\ \\text{GT/s} \\times 8/10 \\div 8\\ \\text{bit/byte} = 500\\ \\text{MB/s}$ with the 8b/10b "
       "line code, before packet headers and framing.")
assert text.count(old) == 1
text = text.replace(old, new)
protected = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", "\x07"), text)
new_lines = [ln.replace("\x07", " ") for ln in textwrap.wrap(protected, width=118, initial_indent="  ",
                                                             subsequent_indent="  ", break_long_words=False,
                                                             break_on_hyphens=False)]
for ln in new_lines:
    assert not re.match(r"  ([-*+] |\d+[.)] )", ln), f"a wrapped line would start a list: {ln!r}"
lines[i:i + len(old_block)] = new_lines
out = "\n".join(lines).encode("utf-8")
open(PLAN, "wb").write(out)
print(PLAN, sha12(raw), "->", sha12(out), "| lines", i + 1, "to", i + len(new_lines))
print("\n".join(new_lines))
