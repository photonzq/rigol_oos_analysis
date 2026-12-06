"""Render PDF pages to PNG with PyMuPDF.

Usage:
    python -P render_pages.py <pdf_path> <out_dir> <prefix> [dpi] [pages]

pages: optional comma-separated list of 1-based page numbers (default: all).
"""
import os
import sys

import pymupdf


def main():
    pdf_path = sys.argv[1]
    out_dir = sys.argv[2]
    prefix = sys.argv[3]
    dpi = int(sys.argv[4]) if len(sys.argv) > 4 else 160
    pages = None
    if len(sys.argv) > 5 and sys.argv[5].strip():
        pages = [int(x) for x in sys.argv[5].split(",")]
    os.makedirs(out_dir, exist_ok=True)
    doc = pymupdf.open(pdf_path)
    print("page_count", doc.page_count)
    meta = doc.metadata or {}
    for key in ("title", "creationDate", "modDate", "format"):
        print(key, meta.get(key))
    indices = range(doc.page_count) if pages is None else [p - 1 for p in pages]
    for i in indices:
        pix = doc[i].get_pixmap(dpi=dpi)
        fn = os.path.join(out_dir, f"{prefix}_p{i + 1:02d}_dpi{dpi}.png")
        pix.save(fn)
        print(fn, pix.width, pix.height)


if __name__ == "__main__":
    main()
