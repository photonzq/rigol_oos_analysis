"""Captions of the MCA plan's Figures 1 and 2 after their curves were redrawn with the pole-zero term, and the index
rows of the three changed scripts (28 Nov 2026).

Figure 1's measured curve is now taken behind the pole-zero correction for the 50 us tails of Section 4; Figure 2 keeps
the plain curve and adds the corrected one dashed (noise_density_estimates.py writes both into trapezoid_measured.csv).

Run from the folder that holds MCA_implementation_plan.md:
    python mca_pole_zero_figures_2026-11-28.py <expected first 12 hex digits of the plan's SHA-256>
The plan is changed only when its hash matches; each caption block is given by its first line's start and its exact
last line, and the old text must occur once in the joined block. Rewrapped at 118 characters, math kept on one line.
"""
import hashlib
import re
import sys
import textwrap

sys.stdout.reconfigure(encoding="utf-8")
expect = sys.argv[1]
W = 118
PLAN = "MCA_implementation_plan.md"


def sha12(b):
    return hashlib.sha256(b).hexdigest()[:12]


def wrap(text):
    protected = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", "\x07"), text)
    lines = [ln.replace("\x07", " ") for ln in textwrap.wrap(protected, width=W, break_long_words=False,
                                                             break_on_hyphens=False)]
    for ln in lines[1:]:
        assert not re.match(r"([-*+] |\d+[.)] |#|\||!\[|\$\$)", ln), f"a wrapped line would change the structure: {ln!r}"
    return lines


raw = open(PLAN, "rb").read()
if sha12(raw) != expect:
    sys.exit(f"plan hash {sha12(raw)} differs from {expect}; nothing changed")
lines = raw.decode("utf-8").split("\n")


def edit_block(first_start, last_line, old, new):
    starts = [i for i, s in enumerate(lines) if s.startswith(first_start)]
    assert len(starts) == 1, f"start {first_start!r} found {len(starts)} times"
    i = starts[0]
    ends = [k for k in range(i, min(i + 20, len(lines))) if lines[k] == last_line]
    assert len(ends) == 1, f"end {last_line!r} found {len(ends)} times after line {i + 1}"
    j = ends[0]
    text = " ".join(s.strip() for s in lines[i:j + 1])
    assert text.count(old) == 1, f"old text found {text.count(old)} times"
    new_lines = wrap(text.replace(old, new))
    lines[i:j + 1] = new_lines
    print(f"--- caption at line {i + 1}")
    print("\n".join(new_lines))


edit_block(
    "*Figure 1. The line width that the scope's own noise leaves after a trapezoidal shaper",
    "`scripts_archive/mca_model.py`.*",
    "that curve is for the plain trapezoid, and behind the pole-zero correction for 50 µs tails it lies 1.2 % higher at "
    "4.68 µs and 4 % at 20 µs (Section 2).",
    "that curve is taken behind the pole-zero correction of Section 4 for 50 µs tails, which lifts it above the plain "
    "trapezoid by 1.2 % at 4.68 µs and 4 % at 20 µs (Section 2).",
)
edit_block(
    "*Figure 2. The line width that the scope's noise leaves after a trapezoid (Eq. 6)",
    "(Section 2). Script: `scripts_archive/mca_noise_front.py`.*",
    "The solid purple curve is the density measured on 1 V/div (main note Figure 120), which lies above all three "
    "conditions and grows again beyond a rise of about 1 µs. All curves are for the plain trapezoid; behind the "
    "pole-zero correction for 50 µs tails the measured curve lies 1.2 % higher at 4.68 µs and 5.6 % at 25.6 µs "
    "(Section 2).",
    "The solid purple curve is the density measured on 1 V/div (main note Figure 120) through the plain trapezoid, like "
    "the conditions; it lies above all three and grows again beyond a rise of about 1 µs. The dashed purple curve is the "
    "same density behind the pole-zero correction of Section 4 for 50 µs tails, 1.2 % higher at 4.68 µs and 5.6 % at "
    "25.6 µs (Section 2).",
)
out = "\n".join(lines).encode("utf-8")
open(PLAN, "wb").write(out)
print(PLAN, sha12(raw), "->", sha12(out))

README = "scripts_archive/README.md"
rd = open(README, "rb").read().decode("utf-8")
rl = rd.split("\n")


def row_replace(start, old, new):
    k = [i for i, s in enumerate(rl) if s.startswith(start)]
    assert len(k) == 1 and rl[k[0]].count(old) == 1, f"{start}: {old[:60]!r}"
    rl[k[0]] = rl[k[0]].replace(old, new)


row_replace("| `noise_density_estimates.py` |",
            "writes the trapezoid's noise against the rise for the MCA figures |",
            "writes the trapezoid's noise against the rise for the MCA figures, plain and, in two further columns, behind "
            "the pole-zero correction for 50 µs tails |")
row_replace("| `mca_model.py` |",
            "measured on 1 V/div from `../runs/noise_density_digitized/trapezoid_measured.csv`",
            "measured on 1 V/div, behind the pole-zero correction for 50 µs tails, from "
            "`../runs/noise_density_digitized/trapezoid_measured.csv` (`measured_trapezoid(pz=True)`)")
row_replace("| `mca_noise_front.py` |",
            "Figures 2 and 3 with the density measured on 1 V/div from the same table as `mca_model.py`",
            "Figures 2 and 3 with the density measured on 1 V/div from the same table as `mca_model.py` (Figure 2 with "
            "the plain trapezoid and, dashed, behind the pole-zero correction for 50 µs tails)")
k = [i for i, s in enumerate(rl) if s.startswith("| `figure_insertion_records/mca_pole_zero_2026-11-28.py` |")]
assert len(k) == 1
rl.insert(k[0] + 1,
          "| `figure_insertion_records/mca_pole_zero_figures_2026-11-28.py` | The captions of the MCA plan's Figures 1 "
          "and 2 after their measured curves were redrawn with the pole-zero term (Figure 1 corrected, Figure 2 plain and "
          "corrected), with a hash guard, and the rows of the three changed scripts in this index (28 Nov 2026) | "
          "edited plan and index |")
ro = "\n".join(rl).encode("utf-8")
open(README, "wb").write(ro)
print(README, sha12(rd.encode("utf-8")), "->", sha12(ro))
