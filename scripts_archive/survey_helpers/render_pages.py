"""Render selected PDF pages (1-based) to PNG, optionally cropping a vertical band.

Usage: python render_pages.py <pdf> <out_dir> <dpi> <page>[,<page>...] [y0_frac y1_frac]
"""
import os
import sys
import pymupdf

pdf_path, out_dir, dpi = sys.argv[1], sys.argv[2], int(sys.argv[3])
pages = [int(p) for p in sys.argv[4].split(",")]
y0f = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
y1f = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
os.makedirs(out_dir, exist_ok=True)
doc = pymupdf.open(pdf_path)
stem = os.path.splitext(os.path.basename(pdf_path))[0]
for p in pages:
    page = doc[p - 1]
    r = page.rect
    clip = pymupdf.Rect(r.x0, r.y0 + y0f * r.height, r.x1, r.y0 + y1f * r.height)
    pix = page.get_pixmap(dpi=dpi, clip=clip)
    out = os.path.join(out_dir, f"{stem}_p{p}.png")
    pix.save(out)
    print(out, pix.width, pix.height)
