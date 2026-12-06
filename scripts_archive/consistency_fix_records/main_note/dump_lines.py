"""Dump chosen line ranges of the main note (read-only) with their lengths and repr, to a UTF-8 text file.
Usage: python -I dump_lines.py <note.md> <out.txt> a-b [a-b ...]"""
import sys

note, out = sys.argv[1], sys.argv[2]
L = open(note, encoding="utf-8").read().split("\n")
with open(out, "w", encoding="utf-8") as fh:
    for spec in sys.argv[3:]:
        a, b = (int(x) for x in spec.split("-"))
        for i in range(a, b + 1):
            fh.write(f"{i} {len(L[i-1])} {L[i-1]!r}\n")
        fh.write("\n")
print("ok")
