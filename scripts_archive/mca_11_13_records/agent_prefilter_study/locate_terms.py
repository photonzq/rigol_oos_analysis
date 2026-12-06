"""Locate pages in downloaded PDFs that mention given terms.

Usage:
    python -P locate_terms.py <pdf_dir> <term1> [<term2> ...]

Text extraction is used only to find candidate pages; the pages are then
rendered to PNG and read as images.  Prints page count, metadata and, for
each term, the 1-based page numbers with hits plus a short context.
"""
import sys
import pathlib
import re
import pymupdf


def main():
    pdf_dir = pathlib.Path(sys.argv[1])
    terms = sys.argv[2:]
    for pdf in sorted(pdf_dir.glob("*.pdf")):
        try:
            doc = pymupdf.open(pdf)
        except Exception as exc:  # noqa: BLE001
            print(f"== {pdf.name}: cannot open ({exc})")
            continue
        md = doc.metadata or {}
        print(f"== {pdf.name}: {doc.page_count} pages; title={md.get('title')!r}; "
              f"created={md.get('creationDate')!r}; modified={md.get('modDate')!r}")
        for term in terms:
            pat = re.compile(term, re.IGNORECASE)
            hits = []
            for i in range(doc.page_count):
                txt = doc[i].get_text()
                for m in pat.finditer(txt):
                    a = max(0, m.start() - 60)
                    b = min(len(txt), m.end() + 60)
                    ctx = txt[a:b].replace("\n", " ")
                    hits.append((i + 1, ctx))
            if hits:
                pages = sorted({h[0] for h in hits})
                print(f"   [{term}] pages {pages}")
                for p, ctx in hits[:6]:
                    print(f"      p{p}: ...{ctx}...")


if __name__ == "__main__":
    main()
