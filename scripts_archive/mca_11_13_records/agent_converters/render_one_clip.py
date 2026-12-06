"""Render one region of one PDF page at a chosen resolution.

Usage: python -P render_one_clip.py <pdf> <out_png> <dpi> <page_1based> <x0> <y0> <x1> <y1>
The box is given in pixel coordinates of a 160 dpi render of the page.
"""
import sys
import pymupdf

pdf, out, dpi, pg = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
x0, y0, x1, y1 = (float(v) * 72.0 / 160.0 for v in sys.argv[5:9])
doc = pymupdf.open(pdf)
pix = doc[pg - 1].get_pixmap(dpi=dpi, clip=pymupdf.Rect(x0, y0, x1, y1))
pix.save(out)
print(out, pix.width, "x", pix.height)
