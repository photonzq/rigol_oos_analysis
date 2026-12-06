import sys
import os
import pymupdf

# Usage: render_pages.py <pdf> <outdir> [dpi] [comma-separated 1-based pages] [clip x0,y0,x1,y1 in points]
pdf = sys.argv[1]
outdir = sys.argv[2]
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 160
pages = None
if len(sys.argv) > 4 and sys.argv[4] != 'all':
    pages = [int(x) for x in sys.argv[4].split(',')]
clip = None
if len(sys.argv) > 5:
    clip = pymupdf.Rect(*[float(v) for v in sys.argv[5].split(',')])

os.makedirs(outdir, exist_ok=True)
d = pymupdf.open(pdf)
print('page_count', d.page_count)
print('metadata', d.metadata)
rng = pages if pages else range(1, d.page_count + 1)
for p in rng:
    pg = d[p - 1]
    if clip is None:
        pix = pg.get_pixmap(dpi=dpi)
        fn = os.path.join(outdir, f'p{p:02d}_dpi{dpi}.png')
    else:
        pix = pg.get_pixmap(dpi=dpi, clip=clip)
        tag = '_'.join(str(int(v)) for v in (clip.x0, clip.y0, clip.x1, clip.y1))
        fn = os.path.join(outdir, f'p{p:02d}_dpi{dpi}_clip_{tag}.png')
    pix.save(fn)
    print(fn, pix.width, pix.height, 'page_rect', pg.rect)
