"""Checks the inline-math rules of the notes on a range of lines: an even number of dollar signs, no space just inside
a span, no digit right after a closing dollar, no letter or digit glued before an opening one, and no bar inside math
in a table row. Usage: python -I check_inline_math.py <note.md> <first line> <last line>"""
import re
import sys

path, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
lines = open(path, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
bad = 0
for n in range(lo, hi + 1):
    ln = lines[n - 1]
    if ln.strip() == "$$":
        continue
    pos = [m.start() for m in re.finditer(r"(?<!\\)\$", ln) if not (m.start() + 1 < len(ln) and ln[m.start() + 1] == "$")]
    if len(pos) % 2:
        print(n, "odd number of $:", ln[:100]); bad += 1; continue
    for a, b in zip(pos[0::2], pos[1::2]):
        inner = ln[a + 1:b]
        if inner[:1].isspace() or inner[-1:].isspace():
            print(n, "space inside $:", inner[:60]); bad += 1
        if b + 1 < len(ln) and ln[b + 1].isdigit():
            print(n, "digit after closing $:", ln[b - 10:b + 5]); bad += 1
        if a > 0 and ln[a - 1].isalnum():
            print(n, "alnum before opening $:", ln[a - 5:a + 5]); bad += 1
        if ln.lstrip().startswith("|") and "|" in inner:
            print(n, "| inside math in a table row"); bad += 1
print(f"lines {lo}-{hi}: {bad} problems")
