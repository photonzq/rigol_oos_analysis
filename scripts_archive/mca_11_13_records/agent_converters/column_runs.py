"""Print runs of dark/grey pixels along chosen columns (or rows) of a PNG.

Usage:
  python -P column_runs.py <png> col <x1,x2,...> [y0:y1] [thr]
  python -P column_runs.py <png> row <y1,y2,...> [x0:x1] [thr]
Each run is printed as start-end (length) mean grey value, so thin gridlines,
thick curves and grey dotted curves can be told apart.
"""
import sys
import numpy as np
import pymupdf

png, mode, idx = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(",")]
span = sys.argv[4] if len(sys.argv) > 4 and ":" in sys.argv[4] else None
thr = int(sys.argv[5]) if len(sys.argv) > 5 else 200

pix = pymupdf.Pixmap(png)
if pix.n >= 3:
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pix)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
print("image", pix.width, "x", pix.height)

for i in idx:
    line = img[:, i] if mode == "col" else img[i, :]
    lo, hi = (0, len(line)) if span is None else [int(v) for v in span.split(":")]
    seg = line[lo:hi]
    dark = seg < thr
    runs = []
    j = 0
    while j < len(seg):
        if dark[j]:
            k = j
            while k < len(seg) and dark[k]:
                k += 1
            runs.append((lo + j, lo + k - 1, k - j, int(seg[j:k].mean())))
            j = k
        else:
            j += 1
    txt = "; ".join(f"{a}-{b}({n}) g{g}" for a, b, n, g in runs)
    print(f"{mode} {i}: {txt}")
