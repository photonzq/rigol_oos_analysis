"""The MCA plan's streaming snapshot (Section 6, design V2) against the RK3399's specified PCIe speed (1 Dec 2026).

The RK3399 is specified for 2.5 GT/s only (Linux commit 84d08ff902f1 forces it; main note Section 5.5), where two lanes
carry about 410-430 MB/s of data. The bullet cited the maintainer's 575-752 MiB/s, of which the two-lane figure was
measured at 5 GT/s. Only the four lines around that sentence are rewrapped.

Run from the folder that holds MCA_implementation_plan.md:
    python mca_pcie_gen1_2026-12-01.py <expected first 12 hex digits of the plan's SHA-256>
The plan is changed only when its hash matches and the four lines are found exactly once. LF line endings.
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
    "  is two windows, and 100 k/s gives 60,410. One channel needs 1,056 bytes per snapshot, 10 MB/s at 10 k/s and",
    "  80 MB/s at 100 k/s, well inside the 575–752 MiB/s that the maintainer measured on two and four lanes (main note",
    "  Section 5.3). The GPU's share does not grow with the rate: it uploads one map of $970 \\times 448 \\times 2$ B =",
    "  869 kB per frame, 26 MB/s at 30 frames a second, however many snapshots went into it. What can bind is the host's",
]
hits = [i for i in range(len(lines) - 3) if lines[i:i + 4] == old_block]
assert len(hits) == 1, f"block found {len(hits)} times"
i = hits[0]
text = " ".join(s.strip() for s in old_block)
old = "well inside the 575–752 MiB/s that the maintainer measured on two and four lanes (main note Section 5.3)."
new = ("well inside the 410–430 MB/s of data that two PCIe lanes carry at 2.5 GT/s, the only speed the RK3399 is "
       "specified for (Linux commit `84d08ff902f1`; main note Section 5.5).")
assert text.count(old) == 1
text = text.replace(old, new)
protected = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", "\x07"), text)
new_lines = [ln.replace("\x07", " ") for ln in textwrap.wrap(protected, width=118, initial_indent="  ",
                                                             subsequent_indent="  ", break_long_words=False,
                                                             break_on_hyphens=False)]
for ln in new_lines:
    assert not re.match(r"  ([-*+] |\d+[.)] )", ln), f"a wrapped line would start a list: {ln!r}"
lines[i:i + 4] = new_lines
out = "\n".join(lines).encode("utf-8")
open(PLAN, "wb").write(out)
print(PLAN, sha12(raw), "->", sha12(out), "| lines", i + 1, "to", i + len(new_lines))
print("\n".join(new_lines))

README = "scripts_archive/README.md"
rd = open(README, "rb").read().decode("utf-8")
rl = rd.split("\n")
k = [j for j, s in enumerate(rl) if s.startswith("| `figure_insertion_records/mca_pole_zero_figures_2026-11-28.py` |")]
assert len(k) == 1
row = ("| `figure_insertion_records/mca_pcie_gen1_2026-12-01.py` | Puts the MCA plan's streaming snapshot (Section 6) "
       "against the 410–430 MB/s that two PCIe lanes carry at the RK3399's specified 2.5 GT/s instead of the 575–752 "
       "MiB/s measured at 5 GT/s, with a hash guard, and this row (1 Dec 2026) | edited plan and index |")
assert row not in rl
rl.insert(k[0] + 1, row)
ro = "\n".join(rl).encode("utf-8")
open(README, "wb").write(ro)
print(README, sha12(rd.encode("utf-8")), "->", sha12(ro))
