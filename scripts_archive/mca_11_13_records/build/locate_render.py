"""Locate pages that contain given terms in a PDF and render them to PNG at 160 dpi.

Usage: python locate_render.py <pdf> <out dir> <prefix> <term> [<term> ...]
Prints, for each term, the 1-based pages that contain it, then renders every such page.
"""
import sys
from pathlib import Path

import pymupdf

pdf, out, prefix = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
terms = sys.argv[4:]
out.mkdir(parents=True, exist_ok=True)
d = pymupdf.open(pdf)
print(pdf.name, "pages:", d.page_count)
hit = set()
for t in terms:
    pages = [i + 1 for i in range(d.page_count) if t.lower() in d[i].get_text().lower()]
    print(f"  {t!r}: {pages}")
    hit.update(pages)
for p in sorted(hit):
    d[p - 1].get_pixmap(dpi=160).save(str(out / f"{prefix}_p{p}.png"))
print("rendered:", sorted(hit))
