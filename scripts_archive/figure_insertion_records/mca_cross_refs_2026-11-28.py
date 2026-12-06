"""In the MCA plan's running text, cite the main note's measured noise density by its section, not by its figure
number, so that the plan's figure check (which treats every unknown "Figure N" as a possible slip) stays clean;
captions keep "main note Figure 120". Each replacement must occur exactly once, or nothing is written.

Usage: python mca_cross_refs_2026-11-28.py <MCA_implementation_plan.md>
"""
import sys

path = sys.argv[1]
PAIRS = [
    ("(main note Figure 120, in its Section 5.13) is white above", "(main note Section 5.13) is white above"),
    ("(main note\nFigure 120, in its Section 5.13). On 1 V/div it rises", "(main note\nSection 5.13). On 1 V/div it rises"),
    ("the user's unit at 1 mV/div agrees (main note Figure 120): about", "the user's unit at 1 mV/div agrees (main note Section 5.13): about"),
    ("(main note\nFigure 120), so the factor of Eq. (7)", "(main note\nSection 5.13), so the factor of Eq. (7)"),
]
raw = open(path, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
text = raw.replace("\r\n", "\n")
for old, new in PAIRS:
    n = text.count(old)
    if n != 1:
        sys.exit(f"{old!r} found {n} times; nothing written")
    text = text.replace(old, new)
open(path, "wb").write(text.replace("\n", nl).encode("utf-8"))
print("written", path)
