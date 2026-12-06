"""Locate pages in a PDF whose extracted text matches a regex (case-insensitive).

Used only to find pages worth rendering; never as the source of a number.
Usage: python -P findtext.py <pdf_path> <regex> [context_chars]
"""
import sys
import re
import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    pdf = sys.argv[1]
    pat = re.compile(sys.argv[2], re.I)
    ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 80
    d = pymupdf.open(pdf)
    print(f"{pdf}: {d.page_count} pages")
    for i in range(d.page_count):
        t = d[i].get_text()
        hits = list(pat.finditer(t))
        if hits:
            print(f"--- page index {i} (1-based {i+1}): {len(hits)} hits")
            for h in hits[:6]:
                s = max(0, h.start() - ctx)
                e = min(len(t), h.end() + ctx)
                print("   ..." + t[s:e].replace("\n", " ") + "...")


if __name__ == "__main__":
    main()
