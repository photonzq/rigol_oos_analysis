import sys, os
import pymupdf
# usage: render.py <pdf> <outprefix> <first_page_1based> <last_page_1based> [dpi]
pdf = sys.argv[1]; pref = sys.argv[2]
a = int(sys.argv[3]); b = int(sys.argv[4])
dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 160
d = pymupdf.open(pdf)
print("page_count", d.page_count)
b = min(b, d.page_count)
outdir = r"<work dir>\psd_digital\png"
for i in range(a-1, b):
    p = d[i].get_pixmap(dpi=dpi)
    fn = os.path.join(outdir, f"{pref}_p{i+1:03d}.png")
    p.save(fn)
    print(fn, p.width, p.height)
