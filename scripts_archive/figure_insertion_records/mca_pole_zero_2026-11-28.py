"""The pole-zero correction's term in the MCA plan's Sections 2 and 3, and the matching index rows (28 Nov 2026).

Behind the pole-zero correction of the plan's Section 4 the scope's noise is multiplied by |P(f)|^2 = 1 + 1/(2 pi f
tau_d)^2. The figures come from noise_density_estimates.py (its block "The same trapezoid behind the pole-zero
correction", plot b, tails of 50 us) and, for white noise, from a Monte Carlo and the closed form.

Run from the folder that holds MCA_implementation_plan.md:
    python mca_pole_zero_2026-11-28.py <expected first 12 hex digits of the plan's SHA-256>
The plan is changed only when its hash matches. Each edited block is given by its first line's start and its exact
last line; the old text must occur exactly once in the joined block. Blocks are rewrapped at 118 characters without
breaking inside $...$ math. LF line endings throughout. Prints the new hashes and blocks.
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


def wrap(text, first="", rest=""):
    protected = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", "\x07"), text)
    lines = textwrap.wrap(protected, width=W, initial_indent=first, subsequent_indent=rest,
                          break_long_words=False, break_on_hyphens=False)
    lines = [ln.replace("\x07", " ") for ln in lines]
    for ln in lines[1:]:
        body = ln[len(rest):]
        assert not re.match(r"([-*+] |\d+[.)] |#|\||!\[|\$\$)", body), f"a wrapped line would change the structure: {ln!r}"
    return lines


raw = open(PLAN, "rb").read()
if sha12(raw) != expect:
    sys.exit(f"plan hash {sha12(raw)} differs from {expect}; nothing changed")
lines = raw.decode("utf-8").split("\n")


def edit_block(first_start, last_line, pairs):
    starts = [i for i, s in enumerate(lines) if s.startswith(first_start)]
    assert len(starts) == 1, f"start {first_start!r} found {len(starts)} times"
    i = starts[0]
    ends = [k for k in range(i, min(i + 40, len(lines))) if lines[k] == last_line]
    assert len(ends) == 1, f"end {last_line!r} found {len(ends)} times after line {i + 1}"
    j = ends[0]
    text = " ".join(s.strip() for s in lines[i:j + 1])
    for old, new in pairs:
        assert text.count(old) == 1, f"old text found {text.count(old)} times: {old[:80]!r}"
        text = text.replace(old, new)
    new_lines = wrap(text)
    lines[i:j + 1] = new_lines
    print(f"--- block at line {i + 1} ({j - i + 1} lines -> {len(new_lines)})")
    print("\n".join(new_lines))


# Section 2: white noise through the corrected trapezoid
edit_block(
    "for $\\tau_r$ = 1 µs in the one-channel mode. A Monte Carlo of white noise",
    "1 %. If the full scale holds $E_\\text{max}$ in a fraction $h_\\text{max}$ of the range, the line width in energy is",
    [("and the pole-zero correction of Section 4 adds 1 %.",
      "and the pole-zero correction of Section 4 changes it by less than 0.01 % for that section's 50 µs tails.")],
)

# Section 2: the measured density
edit_block(
    "**What a measured density changes.**",
    "third range (Section 3).",
    [("and longer rises are worse, 1.60 keV at 4.68 µs and 2.6 keV at 25.6 µs, because the trapezoid's band then reaches "
      "the hump.",
      "and longer rises are worse, 1.62 keV at 4.68 µs and 2.8 keV at 25.6 µs, because the trapezoid's band then reaches "
      "the hump. These figures include the pole-zero correction of Section 4 for its 50 µs tails, which multiplies the "
      "scope's noise by $|P(f)|^2 = 1 + 1/(2\\pi f\\tau_d)^2$: on 1 V/div it adds 0.1 % at a rise of 1 µs, 1.2 % at "
      "4.68 µs and 5.6 % at 25.6 µs. Behind a prefilter with a tail of a few microseconds it weighs far more "
      "(Section 12).")],
)

# Figure 1's caption
edit_block(
    "*Figure 1. The line width that the scope's own noise leaves after a trapezoidal shaper",
    "curves scale with the full-scale energy; drift is not measured (Section 3). Script: `scripts_archive/mca_model.py`.*",
    [("which has its minimum near 1 µs.",
      "which has its minimum near 1 µs; that curve is for the plain trapezoid, and behind the pole-zero correction for "
      "50 µs tails it lies 1.2 % higher at 4.68 µs and 4 % at 20 µs (Section 2).")],
)

# Section 3: the 1/f paragraph and the comparison with the measured density
edit_block(
    "The first term is Eq. (5).",
    "tens of kilohertz or less; its corner is not known. Step 0's noise records add the ranges between (Section 8).",
    [("which the trapezoid already rejects, since its $|H|^{2}$ falls as $f^{2}$ below about $1/\\tau_r$;",
      "which the trapezoid already rejects, since its $|H|^{2}$ falls as $f^{2}$ below about $1/\\tau_r$ (behind the "
      "pole-zero correction of Section 4 only down to $1/(2\\pi\\tau_d)$, 3.2 kHz for 50 µs tails, below which the "
      "weight flattens at $((1+\\rho)\\tau_r/\\tau_d)^2$ and the restorer has to take out the rest);"),
     ("through the trapezoid it leaves 1.15 keV at a rise of 1 µs, where a corner of 1 MHz gives 0.73 keV, and 2.6 keV "
      "at 25.6 µs, where the corner curves have settled;",
      "through the plain trapezoid it leaves 1.15 keV at a rise of 1 µs, where a corner of 1 MHz gives 0.73 keV, and "
      "2.6 keV at 25.6 µs, where the corner curves have settled (2.8 keV behind the pole-zero correction);")],
)

# Figure 2's caption
edit_block(
    "*Figure 2. The line width that the scope's noise leaves after a trapezoid (Eq. 6)",
    "`scripts_archive/mca_noise_front.py`.*",
    [("which lies above all three conditions and grows again beyond a rise of about 1 µs.",
      "which lies above all three conditions and grows again beyond a rise of about 1 µs. All curves are for the plain "
      "trapezoid; behind the pole-zero correction for 50 µs tails the measured curve lies 1.2 % higher at 4.68 µs and "
      "5.6 % at 25.6 µs (Section 2).")],
)

# Section 3: the most sensitive range
edit_block(
    "**What has been measured on the most sensitive range.**",
    "density on 1 V/div is measured too (the paragraph on noise that rises at low frequencies); 0.1 V/div is not.",
    [("through the trapezoid 12.2 µV FWHM at a rise of 1 µs against the 12.7 µV above, 19.8 against 14.9 µV at "
      "0.468 µs and 8.3 against 10.3 µV at 46.8 µs, so on this range the line keeps narrowing toward long rises.",
      "through the plain trapezoid 12.2 µV FWHM at a rise of 1 µs against the 12.7 µV above, 19.8 against 14.9 µV at "
      "0.468 µs and 8.3 against 10.3 µV at 46.8 µs, so on this range the plain trapezoid's line keeps narrowing toward "
      "long rises. Behind the pole-zero correction for 50 µs tails it does not: the noise below about 3 kHz then "
      "passes, and the line narrows only to 8.9 µV near a rise of 9 µs, staying within 10 % of that from 3 to 23 µs, "
      "and widens again to 11.7 µV at 46.8 µs. That last value is a lower bound, since below the plot's first column, "
      "at 0.63 kHz, the density is held at its lowest plotted value (`scripts_archive/noise_density_estimates.py`).")],
)

out = "\n".join(lines).encode("utf-8")
open(PLAN, "wb").write(out)
print(PLAN, sha12(raw), "->", sha12(out))

README = "scripts_archive/README.md"
rd = open(README, "rb").read().decode("utf-8")
rl = rd.split("\n")


def after(anchor, row):
    hits = [i for i, s in enumerate(rl) if s.startswith(anchor)]
    assert len(hits) == 1, f"anchor {anchor!r} found {len(hits)} times"
    assert row not in rl
    rl.insert(hits[0] + 1, row)


k = [i for i, s in enumerate(rl) if s.startswith("| `noise_density_estimates.py` |")]
assert len(k) == 1 and rl[k[0]].count("the best rise, ") == 1
rl[k[0]] = rl[k[0]].replace(
    "the best rise, ",
    "the best rise, the same trapezoid behind the pole-zero correction for the 50 µs tails of the MCA plan's Section 4 "
    "(with a check against the closed form for white noise), ")
after("| `density_ratio.py` |",
      "| `pz_trapezoid_factor.py` | The factor by which a pole-zero correction for chosen tails (50 and 3.34 µs) raises "
      "the trapezoid's noise on the digitized densities, integrated from the plot's first column without the extension "
      "below it; the quick check sent to the session that keeps the MCA plan's Sections 11-13 on 28 Nov 2026 (the "
      "block in `noise_density_estimates.py` gives the figures the plan uses) | printed table |")
after("| `figure_insertion_records/afe_uninitialised_noise_2026-11-28.py` |",
      "| `figure_insertion_records/mca_pole_zero_2026-11-28.py` | Writes the pole-zero correction's term into the MCA "
      "plan's Sections 2 and 3 (white noise below 0.01 %; on 1 V/div 1.62 keV at 4.68 µs and 2.8 keV at 25.6 µs; on "
      "1 mV/div a quietest rise near 9 µs; the restorer below 1/(2 pi tau_d); Figures 1 and 2's captions), with a hash "
      "guard, and these index rows (28 Nov 2026) | edited plan and index |")
ro = "\n".join(rl).encode("utf-8")
open(README, "wb").write(ro)
print(README, sha12(rd.encode("utf-8")), "->", sha12(ro))
