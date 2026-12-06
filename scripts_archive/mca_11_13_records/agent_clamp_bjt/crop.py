import sys, os, pymupdf
# usage: crop.py <pdf> <page1based> <x0> <y0> <x1> <y1> (fractions of page) <out.png> [dpi]
pdf, p = sys.argv[1], int(sys.argv[2])
x0, y0, x1, y1 = map(float, sys.argv[3:7]); out = sys.argv[7]
dpi = int(sys.argv[8]) if len(sys.argv) > 8 else 300
d = pymupdf.open(pdf); pg = d[p - 1]; r = pg.rect
clip = pymupdf.Rect(r.x0 + x0 * r.width, r.y0 + y0 * r.height, r.x0 + x1 * r.width, r.y0 + y1 * r.height)
pg.get_pixmap(dpi=dpi, clip=clip).save(out); print(out)
