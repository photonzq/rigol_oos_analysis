import sys, os
import pymupdf
# usage: cropblocks.py <pdf> <page1based> <outname> <dpi> <regex>  -> crops union of text blocks matching regex (plus margin)
import re
pdf, pg, out, dpi, pat = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), re.compile(sys.argv[5], re.I|re.S)
d = pymupdf.open(pdf); page = d[pg-1]
rects = [pymupdf.Rect(b[:4]) for b in page.get_text("blocks") if pat.search(b[4])]
if not rects:
    print("no match"); sys.exit()
r = rects[0]
for x in rects[1:]: r |= x
r = pymupdf.Rect(max(0,r.x0-6), max(0,r.y0-6), min(page.rect.x1,r.x1+6), min(page.rect.y1,r.y1+6))
pix = page.get_pixmap(dpi=dpi, clip=r)
outdir = r"<work dir>\psd_digital\png"
fn = os.path.join(outdir, out); pix.save(fn); print(fn, pix.width, pix.height, r)
