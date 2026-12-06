import sys, os, re
import pymupdf
# usage: stack_crops.py <pdf> <out> <dpi> <page:regex> [<page:regex> ...]  -> vertically stacked crops of matching blocks
pdf, out, dpi = sys.argv[1], sys.argv[2], int(sys.argv[3])
d = pymupdf.open(pdf)
pix_list = []
for spec in sys.argv[4:]:
    pg, pat = spec.split(":", 1); pg = int(pg); pat = re.compile(pat, re.I | re.S)
    page = d[pg-1]
    rects = [pymupdf.Rect(b[:4]) for b in page.get_text("blocks") if pat.search(b[4])]
    if not rects: print("no match", spec); continue
    r = rects[0]
    for x in rects[1:]: r |= x
    r = pymupdf.Rect(max(0, r.x0-4), max(0, r.y0-4), min(page.rect.x1, r.x1+4), min(page.rect.y1, r.y1+4))
    pix_list.append(page.get_pixmap(dpi=dpi, clip=r))
W = max(p.width for p in pix_list); H = sum(p.height for p in pix_list) + 6*len(pix_list)
canvas = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, W, H), False); canvas.set_rect(canvas.irect, (255, 255, 255))
y = 0
for p in pix_list:
    if p.alpha: p = pymupdf.Pixmap(p, 0)
    if p.colorspace.n != 3: p = pymupdf.Pixmap(pymupdf.csRGB, p)
    p.set_origin(0, y); canvas.copy(p, p.irect); y += p.height + 6
fn = os.path.join(r"<work dir>\psd_digital\png", out)
canvas.save(fn); print(fn, W, H)
