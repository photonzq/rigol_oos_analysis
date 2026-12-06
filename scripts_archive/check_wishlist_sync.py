"""Check that the wishlist table of Section 5.12 and the rows of wishlist_matrix.py (Figure 84) agree.

Usage: python check_wishlist_sync.py <note.md>
Compares, row by row and in order, the three class cells of the table with the figure script's classes. The function
names may differ (the figure uses short labels), so only the order and the classes are compared, and the names are
printed side by side for a visual check.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("wm", os.path.join(HERE, "wishlist_matrix.py"))
wm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wm)

lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
start = next(i for i, ln in enumerate(lines) if ln.startswith("| Function | Reference implementations"))
rows = []
for ln in lines[start + 2:]:
    if not ln.startswith("|"):
        break
    cells = [c.strip() for c in ln.strip("|").split("|")]
    rows.append((cells[0], [c.replace("\\*", "*") for c in cells[2:5]]))

bad = 0
if len(rows) != len(wm.ROWS):
    print(f"row count differs: table {len(rows)}, figure {len(wm.ROWS)}")
    bad += 1
for (tname, tcls), frow in zip(rows, wm.ROWS):
    same = tcls == list(frow[1:])
    bad += not same
    print(f"{'ok ' if same else 'XX '} {tname[:44]:<44s} | {frow[0][:40]:<40s} | {' '.join(tcls)} / {' '.join(frow[1:])}")
print("mismatches:", bad)
sys.exit(1 if bad else 0)
