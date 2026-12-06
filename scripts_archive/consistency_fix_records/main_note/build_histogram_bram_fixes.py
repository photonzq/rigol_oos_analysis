"""Build the fix lists that count the block RAM of the main note's 16k x 32-bit histogram in primitives, 16 BRAM36,
on the user's "Yes, fix it" of 2026-11-27: Eq. (46) with the sentence before and after it, the Section 5.12 wishlist
row, Figure 98's caption, and the two scripts behind them (flow_main_b.py's diagram mn_w09, wishlist_numbers.py).

The count follows AMD UG473 v1.14 (7 Series FPGAs Memory Resources): a RAMB36E1 is 32K x 1, 16K x 2, 8K x 4, 4K x 9,
2K x 18, 1K x 36, or 512 x 72 in simple dual-port mode (p. 11; Tables 1-13 and 1-14, p. 30); only the 9-, 18-, 36-
and 72-bit widths have parity bits (p. 12), so the narrow shapes hold 32,768 bits and only the others 36,864. A
32-bit counter therefore fits at most 1,024 times into one BRAM36 in every shape, and a 64-bit sum 512 times.

Usage: python build_histogram_bram_fixes.py <notes folder> <out folder>
Writes histogram_bram_main.json for apply_text_fixes.py and histogram_bram_code.json for apply_code_changes.py.
"""
import json
import re
import sys
import textwrap
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2])
NB = "\u2060"
WIDTH = 117


def read(name):
    return (root / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def wrap(text):
    """Wrap at WIDTH without breaking an inline math span, a code span, a Markdown link or a shape such as 32K x 1."""
    keep = r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)|\b\d+K? × \d+\b)"
    protected = re.sub(keep, lambda m: m.group(0).replace(" ", NB), text)
    lines = textwrap.wrap(protected, width=WIDTH, break_on_hyphens=False, break_long_words=False)
    return "\n".join(ln.replace(NB, " ") for ln in lines)


def fx(text, fid, find, replace, why):
    assert text.count(find) == 1, (fid, text.count(find), find[:70])
    return {"id": fid, "find": find, "replace": replace, "why": why}


SOURCE = ("AMD UG473 v1.14: RAMB36E1 shapes p. 11 and Tables 1-13, 1-14 (p. 30); parity bits only at x9, x18, x36 "
          "(p. 12) and x72 (Table 1-14); 32-bit counters: at most 1,024 per BRAM36 in every shape")

main = read("OOS_lockin_watch.md")

OLD46 = (
    "*Histograms.* A pulse-height or time-interval histogram of $N_\\text{bins}$ counters of $w$ bits needs\n"
    "\n"
    "$$\n"
    "N_\\text{BRAM36} = \\frac{N_\\text{bins}\\,w}{36{,}864\\ \\text{bit}} = \\frac{16{,}384 \\times 32\\ \\text{bit}}"
    "{36{,}864\\ \\text{bit}} = 14.2 , \\tag{46}\n"
    "$$\n"
    "\n"
    "i.e. 15 of the 95 BRAM36, which fits even beside the scope image of Figure 68 with its 47.\n")

LEAD = wrap(
    "*Histograms.* A BRAM36 can be shaped as 32K × 1, 16K × 2, 8K × 4, 4K × 9, 2K × 18, 1K × 36 or, with one read "
    "and one write port, 512 × 72 ([UG473 v1.14](https://docs.amd.com/v/u/en-US/ug473_7Series_Memory_Resources), "
    "p. 11, and its Tables 1-13 and 1-14 on p. 30). Only the widths of 9, 18, 36 and 72 bits carry parity bits "
    "(p. 12 and Table 1-14), so only they use all 36,864 bits; the narrower shapes hold 32,768. A 32-bit counter "
    "leaves the 4 parity bits of a 36-bit word unused, and in every shape a BRAM36 holds at most 1,024 such "
    "counters, or 512 sums of 64 bits. A pulse-height or time-interval histogram of $N_\\text{bins}$ counters of "
    "$w$ = 32 or 64 bits in one shape therefore needs")
EQ = ("$$\n"
      "N_\\text{BRAM36} = \\left\\lceil \\frac{N_\\text{bins}}{1024} \\right\\rceil \\frac{w}{32\\ \\text{bit}} = "
      "\\frac{16{,}384}{1024} \\times 1 = 16 , \\tag{46}\n"
      "$$\n")
TAIL = wrap(
    "i.e. 16 of the 95 BRAM36, which fits even beside the scope image of Figure 68 with its 47. Splitting each "
    "counter across shapes reaches 15, the least possible (`scripts_archive/bram_histogram_count.py`): the lower "
    "27 bits in 4K × 9 primitives take "
    "$3 \\times 4 = 12$ BRAM36, and the upper 5 bits, too few to fill a 9-bit slice, take three narrow ones "
    "(two 16K × 2 and one 32K × 1). The bit count $16{,}384 \\times 32\\ \\text{bit}/36{,}864\\ \\text{bit} = 14.2$ "
    "is not reachable, because the narrow shapes that hold those 5 bits have no parity bits.")
NEW46 = LEAD + "\n\n" + EQ + "\n" + TAIL + "\n"
for ln in (LEAD + "\n" + TAIL).split("\n"):
    assert len(ln) <= WIDTH, (len(ln), ln)

M = [
    fx(main, "E46", OLD46, NEW46, SOURCE),
    fx(main, "ROW", "15 BRAM36 per 16k × 32-bit histogram (Eq. 46; Figure 98)",
       "16 BRAM36 per 16k × 32-bit histogram (Eq. 46; Figure 98)", "the count of Eq. (46) in primitives"),
    fx(main, "F98", "a 16k × 32-bit histogram takes 15 BRAM36 by Eq. (46)",
       "a 16k × 32-bit histogram takes 16 BRAM36 by Eq. (46)", "the count of Eq. (46) in primitives"),
]

fmb = read("scripts_archive/flow_main_b.py")
wn = read("scripts_archive/wishlist_numbers.py")
C = []
for script, text, old, new in (
        ("scripts_archive/flow_main_b.py", fmb,
         '("hist", 3, 0, "Histogram", ["16k × 32 bit:", "15 BRAM36"], "memory"),',
         '("hist", 3, 0, "Histogram", ["16k × 32 bit:", "16 BRAM36"], "memory"),'),
        ("scripts_archive/flow_main_b.py", fmb,
         "T* on the MHO900: 15 BRAM36 per 16k × 32-bit histogram\",",
         "T* on the MHO900: 16 BRAM36 per 16k × 32-bit histogram\","),
        ("scripts_archive/wishlist_numbers.py", wn,
         '    print(f"Eq. 46: 16,384 x 32 bit = {16384 * 32 / 36864:.1f} BRAM36")\n',
         "    # Eq. 46 in primitives: in every shape a BRAM36 holds at most 1,024 counters of 32 bits, or 512 sums of\n"
         "    # 64 bits (UG473 v1.14, p. 11, p. 12 and Tables 1-13 and 1-14)\n"
         '    print(f"Eq. 46: ceil(16,384 / 1024) x 32/32 = {math.ceil(16384 / 1024) * 32 // 32} BRAM36; "\n'
         '          f"bits alone {16384 * 32 / 36864:.1f}, not reachable")\n'
         "    # split across shapes: 27 bits in 4K x 9 (4 primitives per 9 bits at 16k bins), 5 bits in 16K x 2, 16K x 2\n"
         "    # and 32K x 1 (one primitive each); no mix does better, since only 9-bit slices use the parity bits\n"
         '    print(f"Eq. 46: split 27 + 5 bits -> {3 * math.ceil(16384 / 4096) + 3} BRAM36, the least possible")\n'
         '    print(f"Eq. 46: 1,024 sums of 64 bit -> {math.ceil(1024 / 1024) * 64 // 32} BRAM36 (Figure 99)")\n')):
    assert text.count(old) == 1, (script, text.count(old), old[:60])
    C.append({"script": script, "old": old, "new": new, "why": SOURCE})

(out / "histogram_bram_main.json").write_text(json.dumps(M, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "histogram_bram_code.json").write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(M), "note fixes,", len(C), "code changes")
print(NEW46)
