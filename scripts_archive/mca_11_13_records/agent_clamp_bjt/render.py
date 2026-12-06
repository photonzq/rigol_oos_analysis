import sys, os, pymupdf
# usage: render.py <pdf> <outdir> <tag> [pages as 1-based list or ranges, e.g. 1-3,7]
pdf, outdir, tag = sys.argv[1], sys.argv[2], sys.argv[3]
d = pymupdf.open(pdf)
n = d.page_count
sel = []
if len(sys.argv) > 4:
    for part in sys.argv[4].split(','):
        if '-' in part:
            a, b = part.split('-'); sel += list(range(int(a), int(b) + 1))
        else:
            sel.append(int(part))
else:
    sel = list(range(1, n + 1))
os.makedirs(outdir, exist_ok=True)
dpi = int(os.environ.get('DPI', '160'))
for p in sel:
    if 1 <= p <= n:
        fn = os.path.join(outdir, f"{tag}_p{p:02d}.png")
        d[p - 1].get_pixmap(dpi=dpi).save(fn)
        print(fn)
print("page_count", n)
