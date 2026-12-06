import sys
import pymupdf
# usage: pagetext.py <pdf> <p1> [p2 ...]  (1-based pages) -- for locating content only
d = pymupdf.open(sys.argv[1])
for s in sys.argv[2:]:
    i = int(s) - 1
    print(f"=== p{i+1} ===")
    print(d[i].get_text())
