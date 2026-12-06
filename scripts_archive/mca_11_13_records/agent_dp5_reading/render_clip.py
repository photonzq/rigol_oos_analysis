"""Render a clipped region of one PDF page to PNG at a chosen dpi.

Usage:
    python -P render_clip.py <pdf_path> <out_png> <page_1based> <dpi> <x0> <y0> <x1> <y1>

Coordinates are PDF points (page is 612 x 792 pt for US Letter).
"""
import sys

import pymupdf


def main():
    pdf_path, out_png = sys.argv[1], sys.argv[2]
    page_no, dpi = int(sys.argv[3]), int(sys.argv[4])
    x0, y0, x1, y1 = (float(v) for v in sys.argv[5:9])
    doc = pymupdf.open(pdf_path)
    page = doc[page_no - 1]
    pix = page.get_pixmap(dpi=dpi, clip=pymupdf.Rect(x0, y0, x1, y1))
    pix.save(out_png)
    print(out_png, pix.width, pix.height)


if __name__ == "__main__":
    main()
