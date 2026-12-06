"""Locate pages of a large programmer's guide that hold given terms, to choose the pages worth rendering.

Usage: python -I pg_locate.py <guide.pdf> [<max hits per term>]
Prints the page count, the table-of-contents entries whose titles match the terms, and per term the pages (1-based)
on which it occurs in the text layer. The text layer only locates pages; the reading is done on rendered pages.
"""
import re
import sys

import pymupdf

TERMS = [
    r"RTSA", r"Real[- ]?Time Spectrum", r"Frequency Mask", r"\bFMT\b", r"\bDDC\b", r"Down[- ]?Conver",
    r"SPECtrum", r":SPEC", r"Resolution Bandwidth", r"\bRBW\b", r"Persistence", r"Color ?Grade", r"Density",
    r"Spectrogram", r"Waterfall", r"Zone", r"IF Magnitude", r"Center Frequency", r"CFRequency", r"SPAN",
]


def main():
    doc = pymupdf.open(sys.argv[1])
    cap = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    print("pages:", doc.page_count)
    toc = doc.get_toc(simple=True)
    print("toc entries:", len(toc))
    pat = re.compile("|".join(TERMS[:10]), re.I)
    for lvl, title, page in toc:
        if pat.search(title):
            print(f"  TOC L{lvl} p{page}: {title}")
    texts = [doc[i].get_text() for i in range(doc.page_count)]
    for term in TERMS:
        rx = re.compile(term, re.I if term not in (r"\bFMT\b", r"\bDDC\b", r"\bRBW\b", r"SPAN") else 0)
        pages = [i + 1 for i, t in enumerate(texts) if rx.search(t)]
        shown = pages[:cap]
        print(f"{term}: {len(pages)} pages: {shown}{' ...' if len(pages) > cap else ''}")


if __name__ == "__main__":
    main()
