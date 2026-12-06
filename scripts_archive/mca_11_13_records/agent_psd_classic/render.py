"""Render PDF pages to PNG at a given dpi.

Usage: python -P render.py <pdf_path> <out_prefix> [first_page_1based] [last_page_1based] [dpi]
Writes <png_dir>/<out_prefix>_p<NNN>.png for each page (1-based index in file name).
Prints page count and the list of written files.
"""
import sys
import os
import pymupdf

PNG_DIR = r"<work dir>\psd_classic\png"


def main():
    pdf = sys.argv[1]
    prefix = sys.argv[2]
    d = pymupdf.open(pdf)
    n = d.page_count
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    last = int(sys.argv[4]) if len(sys.argv) > 4 else n
    dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 160
    last = min(last, n)
    print(f"{pdf}: {n} pages; rendering {first}-{last} at {dpi} dpi")
    for i in range(first - 1, last):
        out = os.path.join(PNG_DIR, f"{prefix}_p{i+1:03d}.png")
        d[i].get_pixmap(dpi=dpi).save(out)
    print(f"wrote {prefix}_p{first:03d}..p{last:03d}.png")


if __name__ == "__main__":
    main()
