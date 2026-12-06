import sys, os
import pymupdf
# usage: cropzoom.py <pdf> <page1based> <x0> <y0> <x1> <y1> <dpi> <outname>  (coords in points, 72/inch)
pdf, pg = sys.argv[1], int(sys.argv[2])
x0, y0, x1, y1 = map(float, sys.argv[3:7]); dpi = int(sys.argv[7]); out = sys.argv[8]
d = pymupdf.open(pdf)
page = d[pg-1]
clip = pymupdf.Rect(x0, y0, x1, y1)
pix = page.get_pixmap(dpi=dpi, clip=clip)
outdir = r"<work dir>\psd_digital\png"
fn = os.path.join(outdir, out)
pix.save(fn); print(fn, pix.width, pix.height)
# report embedded image resolution
for img in page.get_images(full=True):
    xref = img[0]
    print("embedded image", xref, img[2], img[3])
