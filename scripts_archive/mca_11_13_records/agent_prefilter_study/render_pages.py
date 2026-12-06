"""Render selected PDF pages to PNG with PyMuPDF.

Usage:
    python -P render_pages.py <pdf> <out_dir> <pages> [dpi]

<pages> is a 1-based list such as "1-5,8,10" or "all".  Default dpi is 160.
Each page is written as <out_dir>/<pdf stem>_p<N>.png (N is 1-based).
"""
import sys
import pathlib
import pymupdf


def parse_pages(spec, n):
    if spec == "all":
        return list(range(1, n + 1))
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [p for p in out if 1 <= p <= n]


def main():
    pdf = pathlib.Path(sys.argv[1])
    out_dir = pathlib.Path(sys.argv[2])
    spec = sys.argv[3]
    dpi = int(sys.argv[4]) if len(sys.argv) > 4 else 160
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    pages = parse_pages(spec, doc.page_count)
    for p in pages:
        pix = doc[p - 1].get_pixmap(dpi=dpi)
        fn = out_dir / f"{pdf.stem}_p{p}.png"
        pix.save(fn)
        print(f"{fn.name} {pix.width}x{pix.height}")
    print(f"page_count={doc.page_count}")


if __name__ == "__main__":
    main()
