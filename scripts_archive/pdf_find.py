"""Print, for each page of a PDF, which of the given search terms occur (case-insensitive), plus the page count.

Usage: python pdf_find.py <pdf> term1 [term2 ...]
Text extraction is used only to locate pages worth rendering.
"""
import sys

import pymupdf

d = pymupdf.open(sys.argv[1])
terms = sys.argv[2:]
print("pages:", d.page_count)
for i in range(d.page_count):
    t = d[i].get_text().lower()
    hits = [s for s in terms if s.lower() in t]
    if hits:
        print(f"p{i + 1}: " + ", ".join(hits))
