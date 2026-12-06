"""Render a clipped region of a PDF page at high dpi and stretch its contrast.

Usage:
    python -P render_enhance.py <pdf> <page_1based> <out_png> <dpi> <x0> <y0> <x1> <y1> [invert]

Clip coordinates are fractions (0..1) of the page width and height.  The
grey levels are stretched so the dim schematic lines on dark backgrounds
become legible; with 'invert' the result is shown dark-on-white.
"""
import sys
import io
import pymupdf
from PIL import Image, ImageOps


def main():
    pdf, page, out_png, dpi = sys.argv[1:5]
    fx0, fy0, fx1, fy1 = (float(v) for v in sys.argv[5:9])
    invert = len(sys.argv) > 9 and sys.argv[9] == "invert"
    doc = pymupdf.open(pdf)
    pg = doc[int(page) - 1]
    r = pg.rect
    clip = pymupdf.Rect(r.x0 + fx0 * r.width, r.y0 + fy0 * r.height,
                        r.x0 + fx1 * r.width, r.y0 + fy1 * r.height)
    pix = pg.get_pixmap(dpi=int(dpi), clip=clip)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
    img = ImageOps.autocontrast(img, cutoff=1)
    if invert:
        img = ImageOps.invert(img)
    img.save(out_png)
    print(out_png, img.size)


if __name__ == "__main__":
    main()
