"""Render selected PDF pages to PNG at a given dpi.

Usage: python -P render.py <pdf> <out_dir> <prefix> <pages> [dpi]
<pages> is a 1-based list such as "1-5,8,10-12" or "all".
Output files: <out_dir>/<prefix>_p<NNN>.png (NNN = 1-based PDF page index).
"""
import sys
import os
import pymupdf

pdf, out_dir, prefix, pages = sys.argv[1:5]
dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 160

doc = pymupdf.open(pdf)
n = doc.page_count
if pages == "all":
    idx = list(range(1, n + 1))
else:
    idx = []
    for part in pages.split(","):
        if "-" in part:
            a, b = part.split("-")
            idx.extend(range(int(a), int(b) + 1))
        else:
            idx.append(int(part))
os.makedirs(out_dir, exist_ok=True)
for i in idx:
    if 1 <= i <= n:
        pix = doc[i - 1].get_pixmap(dpi=dpi)
        fn = os.path.join(out_dir, f"{prefix}_p{i:03d}.png")
        pix.save(fn)
        print(fn, pix.width, pix.height)
print("page_count", n)
