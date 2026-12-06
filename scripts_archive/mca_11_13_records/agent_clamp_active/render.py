"""Render selected PDF pages to PNG at a given dpi.

Usage: python -I render.py <pdf> <outdir> <prefix> <dpi> <p1> [<p2> ...]
Page numbers are 1-based (as in a PDF viewer). Ranges like 3-6 allowed.
"""
import os
import sys
import site
sys.path.append(site.getusersitepackages())  # -I drops the user site; add it back explicitly
import pymupdf

pdf, outdir, prefix, dpi = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
pages = []
for tok in sys.argv[5:]:
    if "-" in tok:
        a, b = tok.split("-")
        pages.extend(range(int(a), int(b) + 1))
    else:
        pages.append(int(tok))
os.makedirs(outdir, exist_ok=True)
d = pymupdf.open(pdf)
for p in pages:
    if 1 <= p <= d.page_count:
        fn = os.path.join(outdir, f"{prefix}_p{p:03d}.png")
        d[p - 1].get_pixmap(dpi=dpi).save(fn)
        print(fn)
    else:
        print("skip", p, "of", d.page_count)
