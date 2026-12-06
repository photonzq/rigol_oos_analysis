"""Render a clipped page region at high dpi and stretch contrast (for dark schematics).

Usage: python -P enhance_dark.py <pdf> <page_1based> <x0f> <y0f> <x1f> <y1f> <dpi> <out_png>
"""
import sys
import io
import pymupdf
from PIL import Image, ImageOps

pdf, pg, x0f, y0f, x1f, y1f, dpi, out = sys.argv[1:9]
doc = pymupdf.open(pdf)
page = doc[int(pg) - 1]
r = page.rect
clip = pymupdf.Rect(r.x0 + float(x0f) * r.width, r.y0 + float(y0f) * r.height,
                    r.x0 + float(x1f) * r.width, r.y0 + float(y1f) * r.height)
pix = page.get_pixmap(dpi=int(dpi), clip=clip)
img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
img = ImageOps.autocontrast(img, cutoff=0.5)
img = ImageOps.invert(img)
img.save(out)
print(out, img.size)
