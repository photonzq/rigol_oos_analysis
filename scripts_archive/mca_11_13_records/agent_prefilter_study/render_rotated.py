"""Render one PDF page rotated, optionally cropped, to PNG with PyMuPDF.

Usage:
    python -P render_rotated.py <pdf> <page_1based> <out_png> <rot_deg> <dpi> [x0 y0 x1 y1]

The optional clip rectangle is given as fractions (0..1) of the page width
and height in the page's unrotated coordinates.
"""
import sys
import pymupdf


def main():
    pdf, page, out_png, rot, dpi = sys.argv[1:6]
    doc = pymupdf.open(pdf)
    pg = doc[int(page) - 1]
    zoom = int(dpi) / 72.0
    mat = pymupdf.Matrix(zoom, zoom).prerotate(int(rot))
    clip = None
    if len(sys.argv) >= 10:
        fx0, fy0, fx1, fy1 = (float(v) for v in sys.argv[6:10])
        r = pg.rect
        clip = pymupdf.Rect(r.x0 + fx0 * r.width, r.y0 + fy0 * r.height,
                            r.x0 + fx1 * r.width, r.y0 + fy1 * r.height)
    pix = pg.get_pixmap(matrix=mat, clip=clip)
    pix.save(out_png)
    print(out_png, pix.width, pix.height)


if __name__ == "__main__":
    main()
