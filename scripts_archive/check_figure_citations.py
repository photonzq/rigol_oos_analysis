"""Check a note's figures: numbered 1, 2, 3, ... in reading order, each cited in the text, and first cited in order.

Usage: python check_figure_citations.py <note.md> [...]

Image lines and whole captions (from a line starting with "*Figure" to the line where the caption's closing "*" stands)
do not count as text citations. Citations are found across line breaks ("(Figure" at a line end, "2a)" on the next
line). Numbers followed by "-" or "." and a digit ("Figure 3-1", "Figure 7.1") belong to outside documents and are
ignored; plain outside numbers (a primer's "Figure 6") have to be judged by hand. Prints the figures never cited in
the text, and every figure first cited before a lower-numbered one is.
"""

import bisect
import re
import sys

TOKEN = r"\d+[a-z]?(?![-.]\d)"
REF = re.compile(r"\bFigures?\s+(" + TOKEN + r"(?:(?:,\s+|\s+and\s+|\s*–\s*|\s+to\s+)" + TOKEN + r")*)")


def numbers(group):
    nums = [int(re.match(r"\d+", t).group(0)) for t in re.findall(TOKEN, group)]
    if re.search(r"–|\sto\s", group) and len(nums) == 2:
        return list(range(nums[0], nums[1] + 1))
    return nums


def check(path):
    lines = open(path, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
    defs = [int(m.group(1)) for ln in lines for m in [re.match(r"!\[Figure (\d+)\]", ln)] if m]
    kept, in_caption = [], False
    for i, ln in enumerate(lines, 1):
        if ln.startswith("![Figure"):
            continue
        if ln.startswith("*Figure"):
            in_caption = True
        if in_caption:
            if ln.rstrip().endswith("*"):
                in_caption = False
            kept.append((i, ""))
            continue
        kept.append((i, ln))
    text = "\n".join(t for _, t in kept)
    starts = [0]
    for _, t in kept:
        starts.append(starts[-1] + len(t) + 1)
    problems = []
    if defs != list(range(1, len(defs) + 1)):
        problems.append(f"figure numbers not 1..N in order: {defs}")
    first = {}
    for m in REF.finditer(text):
        line = kept[bisect.bisect_right(starts, m.start()) - 1][0]
        for n in numbers(m.group(1)):
            first.setdefault(n, line)
    for n in defs:
        if n not in first:
            problems.append(f"Figure {n} is never cited in the text")
    for n in [k for k in first if k not in defs]:
        problems.append(f"'Figure {n}' on line {first[n]} names no figure of this note (an outside document?)")
    order = sorted((first[n], n) for n in defs if n in first)
    highest = 0
    for line, n in order:
        if n > highest + 1:
            missing = [k for k in range(highest + 1, n) if k not in first or first[k] > line]
            if missing:
                problems.append(f"Figure {n} first cited on line {line}, before Figure(s) {missing}")
        highest = max(highest, n)
    print(f"{path}: {len(defs)} figures; " + ("no problems" if not problems else f"{len(problems)} problems"))
    for p in problems:
        print("   ", p)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        check(p)
