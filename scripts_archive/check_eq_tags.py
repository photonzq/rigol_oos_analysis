"""Check that the note's equation tags run 1, 2, 3, ... in order, that every 'Eq. (n)' or 'Eqs. n-m' points to an
existing tag, and that every Markdown table row has the same number of cells as its header.

Usage: python check_eq_tags.py <note.md>
"""
import re
import sys

TAG = re.compile(r"\\tag\{(\d+)\}")
REF = re.compile(r"Eqs?\.\s*\(?(\d+)\)?(?:\s*(?:–|-|and|to)\s*\(?(\d+)\)?)?")


def cells(row):
    # split on unescaped pipes outside inline math
    out, cur, in_math = [], "", False
    for i, ch in enumerate(row):
        if ch == "$" and (i == 0 or row[i - 1] != "\\"):
            in_math = not in_math
        if ch == "|" and not in_math and (i == 0 or row[i - 1] != "\\"):
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return len(out)


def main(path):
    text = open(path, encoding="utf-8").read()
    tags = [int(x) for x in TAG.findall(text)]
    ok = tags == list(range(1, len(tags) + 1))
    print(f"{len(tags)} tags, in order 1..{len(tags)}: {ok}")
    if not ok:
        for a, b in zip(tags, tags[1:]):
            if b != a + 1:
                print("  break after", a, "->", b)
    bad_refs = []
    for m in REF.finditer(text):
        for g in m.groups():
            if g and int(g) not in tags:
                bad_refs.append(m.group(0))
    print("references to missing tags:", bad_refs or "none")
    lines = text.split("\n")
    bad_tables = 0
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-|: ]+\|$", lines[i + 1]):
            n = cells(lines[i])
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                if cells(lines[j]) != n:
                    bad_tables += 1
                    print(f"  line {j + 1}: {cells(lines[j])} cells, header has {n}")
                j += 1
            i = j
        else:
            i += 1
    print("table rows with a wrong cell count:", bad_tables)
    return (not ok) or bool(bad_refs) or bool(bad_tables)


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
