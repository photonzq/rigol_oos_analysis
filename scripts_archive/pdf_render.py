"""Render the given 1-based pages of a PDF to PNG.

Usage: python pdf_render.py <pdf> <outdir> <prefix> <dpi> page [page ...]
"""
import sys
from pathlib import Path

import pymupdf

pdf, outdir, prefix, dpi = sys.argv[1], Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
outdir.mkdir(parents=True, exist_ok=True)
d = pymupdf.open(pdf)
for p in sys.argv[5:]:
    i = int(p) - 1
    pix = d[i].get_pixmap(dpi=dpi)
    out = outdir / f"{prefix}_p{i + 1}.png"
    pix.save(out)
    print(out.name, pix.width, "x", pix.height)
