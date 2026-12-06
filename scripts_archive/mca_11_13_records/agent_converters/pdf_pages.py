"""Locate and render pages of a PDF with PyMuPDF.

Text extraction is used only to locate pages; the located pages are then
rendered to PNG and read as images.

Usage (run with the interpreter in isolated mode, paths as arguments):
  python -I pdf_pages.py survey  <pdf>
  python -I pdf_pages.py find    <pdf> <term> [<term> ...]
  python -I pdf_pages.py context <pdf> <width> <term> [<term> ...]
  python -I pdf_pages.py render  <pdf> <out_dir> <dpi> <pages>
      <pages> is a 1-based list such as "1,3-5,12".
"""
import os
import sys

import pymupdf


def parse_pages(spec, n):
    pages = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    return [p for p in pages if 1 <= p <= n]


def page_text(doc, i):
    return " ".join(doc[i].get_text().split())


def survey(pdf):
    doc = pymupdf.open(pdf)
    print("page_count", doc.page_count)
    print("metadata", doc.metadata)
    for i in range(doc.page_count):
        lines = [s.strip() for s in doc[i].get_text().splitlines() if s.strip()]
        head = " | ".join(lines[:3])
        tail = " | ".join(lines[-4:])
        print(f"[pdf p{i + 1}] HEAD: {head[:160]}")
        print(f"            TAIL: {tail[:200]}")


def find(pdf, terms):
    doc = pymupdf.open(pdf)
    texts = [page_text(doc, i).lower() for i in range(doc.page_count)]
    for term in terms:
        t = term.lower()
        hits = [f"{i + 1}({txt.count(t)})" for i, txt in enumerate(texts) if t in txt]
        print(f"{term!r}: {', '.join(hits) if hits else 'no hits'}")


def context(pdf, width, terms):
    doc = pymupdf.open(pdf)
    for i in range(doc.page_count):
        txt = page_text(doc, i)
        low = txt.lower()
        for term in terms:
            t = term.lower()
            start = 0
            while True:
                k = low.find(t, start)
                if k < 0:
                    break
                a = max(0, k - width)
                b = min(len(txt), k + len(t) + width)
                print(f"[pdf p{i + 1}] {term!r}: ...{txt[a:b]}...")
                start = k + len(t)


def render(pdf, out_dir, dpi, spec):
    doc = pymupdf.open(pdf)
    os.makedirs(out_dir, exist_ok=True)
    for p in parse_pages(spec, doc.page_count):
        pix = doc[p - 1].get_pixmap(dpi=dpi)
        out = os.path.join(out_dir, f"ds001_p{p:03d}.png")
        pix.save(out)
        print(f"pdf page {p} -> {out} ({pix.width}x{pix.height})")


def render_clip(pdf, out_png, dpi, page, x0, y0, x1, y1):
    """Render a region of one page; coordinates in PDF points (1/72 in)."""
    doc = pymupdf.open(pdf)
    clip = pymupdf.Rect(x0, y0, x1, y1)
    pix = doc[page - 1].get_pixmap(dpi=dpi, clip=clip)
    pix.save(out_png)
    print(f"pdf page {page} clip {tuple(clip)} -> {out_png} ({pix.width}x{pix.height})")


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mode = argv[1]
    if mode == "clip":
        render_clip(argv[2], argv[3], int(argv[4]), int(argv[5]),
                    *[float(v) for v in argv[6:10]])
        return
    if mode == "survey":
        survey(argv[2])
    elif mode == "find":
        find(argv[2], argv[3:])
    elif mode == "context":
        context(argv[2], int(argv[3]), argv[4:])
    elif mode == "render":
        render(argv[2], argv[3], int(argv[4]), argv[5])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
