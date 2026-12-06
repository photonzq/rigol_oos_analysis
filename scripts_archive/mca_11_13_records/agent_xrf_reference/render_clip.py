"""Render a clipped region of one PDF page at higher dpi, optionally rotated.

Usage: python -P render_clip.py <pdf> <page_1based> <x0f> <y0f> <x1f> <y1f> <dpi> <rot> <out_png>
x0f..y1f are fractions (0..1) of the page width/height (unrotated page coordinates).
rot is the rotation in degrees applied to the output (0, 90, 180, 270).
"""
import sys
import pymupdf

pdf, pg, x0f, y0f, x1f, y1f, dpi, rot, out = sys.argv[1:10]
doc = pymupdf.open(pdf)
page = doc[int(pg) - 1]
r = page.rect
clip = pymupdf.Rect(r.x0 + float(x0f) * r.width, r.y0 + float(y0f) * r.height,
                    r.x0 + float(x1f) * r.width, r.y0 + float(y1f) * r.height)
z = float(dpi) / 72.0
mat = pymupdf.Matrix(z, z).prerotate(float(rot))
pix = page.get_pixmap(matrix=mat, clip=clip)
pix.save(out)
print(out, pix.width, pix.height, "page rect", r)
