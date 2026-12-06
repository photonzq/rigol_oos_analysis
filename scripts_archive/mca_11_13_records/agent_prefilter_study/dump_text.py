"""Dump the extracted text of selected PDF pages to a UTF-8 text file.

Usage:
    python -P dump_text.py <pdf> <pages> <out_txt>

<pages> is a 1-based list such as "1-5,8".  Used only as a reading aid for
pages that have already been rendered and read as images.
"""
import sys
import pymupdf


def parse_pages(spec, n):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [p for p in out if 1 <= p <= n]


def main():
    pdf, spec, out_txt = sys.argv[1:4]
    doc = pymupdf.open(pdf)
    with open(out_txt, "w", encoding="utf-8") as fh:
        for p in parse_pages(spec, doc.page_count):
            fh.write(f"\n===== page {p} =====\n")
            fh.write(doc[p - 1].get_text())
    print(out_txt)


if __name__ == "__main__":
    main()
