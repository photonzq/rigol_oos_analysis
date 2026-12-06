"""Render a clip of one PDF page at a chosen dpi.

Usage:
  python -P render_clip.py <pdf> <page_1based> <dpi> <x0> <y0> <x1> <y1> <out.png>

The clip rectangle is given in pixel coordinates of a 160-dpi full-page render,
so coordinates can be read directly off the overview images.
"""
import sys
import pymupdf

pdf, page_no, dpi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
x0, y0, x1, y1 = (float(v) for v in sys.argv[4:8])
out = sys.argv[8]

scale = 72.0 / 160.0  # 160-dpi pixel -> PDF point
clip = pymupdf.Rect(x0 * scale, y0 * scale, x1 * scale, y1 * scale)
doc = pymupdf.open(pdf)
pix = doc[page_no - 1].get_pixmap(dpi=dpi, clip=clip)
pix.save(out)
print(out, pix.width, pix.height)
