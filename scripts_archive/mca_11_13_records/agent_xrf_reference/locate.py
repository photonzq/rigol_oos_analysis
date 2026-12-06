"""Locate pages containing keywords (case-insensitive) in a PDF.

Usage: python -P locate.py <pdf> <kw1> [<kw2> ...]
Prints, for each keyword, the 1-based PDF page indices where it occurs,
plus a short snippet. Used only to find pages to render, never as a data source.
"""
import sys
import re
import pymupdf

pdf = sys.argv[1]
kws = sys.argv[2:]
doc = pymupdf.open(pdf)
texts = [doc[i].get_text() for i in range(doc.page_count)]
for kw in kws:
    hits = []
    for i, t in enumerate(texts):
        for m in re.finditer(re.escape(kw), t, flags=re.IGNORECASE):
            s = t[max(0, m.start() - 60): m.end() + 60].replace("\n", " ")
            hits.append((i + 1, s))
    pages = sorted({h[0] for h in hits})
    print(f"## {kw}: pages {pages}")
    for p, s in hits[:6]:
        print(f"   p{p}: ...{s}...")
