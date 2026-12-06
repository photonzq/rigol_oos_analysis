"""Make navigation contact sheets: several PDF pages tiled into one PNG at low dpi.

Used only to find which pages to render at full 160 dpi; numbers are never read off these.
Usage: python -P contact.py <pdf_path> <out_prefix> [first_1based] [last_1based] [cols] [rows] [dpi]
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
    last = min(int(sys.argv[4]) if len(sys.argv) > 4 else n, n)
    cols = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    rows = int(sys.argv[6]) if len(sys.argv) > 6 else 2
    dpi = int(sys.argv[7]) if len(sys.argv) > 7 else 60
    per = cols * rows
    pages = list(range(first - 1, last))
    sheet_no = 0
    for k in range(0, len(pages), per):
        chunk = pages[k:k + per]
        pixs = [d[i].get_pixmap(dpi=dpi) for i in chunk]
        w = max(p.width for p in pixs)
        h = max(p.height for p in pixs)
        out = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, cols * w, rows * h), False)
        out.clear_with(255)
        for j, p in enumerate(pixs):
            if p.n != 3 or p.alpha:
                p = pymupdf.Pixmap(pymupdf.csRGB, p, False) if p.colorspace and p.colorspace.n != 3 else pymupdf.Pixmap(p, 0) if p.alpha else p
            if p.colorspace is None or p.colorspace.n != 3:
                p = pymupdf.Pixmap(pymupdf.csRGB, p)
            r, c = divmod(j, cols)
            p.set_origin(c * w, r * h)
            out.copy(p, p.irect)
        sheet_no += 1
        fn = os.path.join(PNG_DIR, f"{prefix}_sheet{sheet_no:02d}_p{chunk[0]+1:03d}-{chunk[-1]+1:03d}.png")
        out.save(fn)
        print(fn)
    print(f"{n} pages in file")


if __name__ == "__main__":
    main()
