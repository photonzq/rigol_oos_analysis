"""Render a clipped region of one PDF page at high resolution (PyMuPDF from the user site).
Usage: python -I pdf_clip.py <pdf> <page, 1-based> <x0> <y0> <x1> <y1> (points) <out.png> [dpi]"""
import os
import sys

sys.path.append(os.path.join(os.environ["APPDATA"], "Python", "Python313", "site-packages"))
import pymupdf  # noqa: E402

pdf, page = sys.argv[1], int(sys.argv[2])
x0, y0, x1, y1 = (float(v) for v in sys.argv[3:7])
out = sys.argv[7]
dpi = int(sys.argv[8]) if len(sys.argv) > 8 else 300
d = pymupdf.open(pdf)
p = d[page - 1]
print("page size (pt):", p.rect)
p.get_pixmap(dpi=dpi, clip=pymupdf.Rect(x0, y0, x1, y1)).save(out)
print("saved", out)
