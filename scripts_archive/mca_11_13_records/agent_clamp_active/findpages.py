"""Locate pages in a PDF that contain given keywords (page finding only).

Usage: python -I findpages.py <pdf> <kw1> [<kw2> ...]
Prints page count, then for each keyword the 1-based page numbers whose
extracted text contains it (case-insensitive). Text is used only to find
pages; values are read from rendered images.
"""
import sys
import site
sys.path.append(site.getusersitepackages())  # -I drops the user site; add it back explicitly
import pymupdf

pdf = sys.argv[1]
kws = sys.argv[2:]
d = pymupdf.open(pdf)
print("pages:", d.page_count)
texts = [d[i].get_text().lower() for i in range(d.page_count)]
for kw in kws:
    hits = [i + 1 for i, t in enumerate(texts) if kw.lower() in t]
    print(f"{kw!r}: {hits}")
