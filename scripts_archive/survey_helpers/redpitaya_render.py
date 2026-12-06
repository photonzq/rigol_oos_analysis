import sys, pymupdf
src, outdir, first, last, dpi = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
d = pymupdf.open(src)
print("page_count", d.page_count)
last = min(last, d.page_count)
for i in range(first-1, last):
    d[i].get_pixmap(dpi=dpi).save(f"{outdir}/p{i+1}.png")
    print("saved", i+1)
