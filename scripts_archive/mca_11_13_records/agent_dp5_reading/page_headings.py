"""Print the first lines of text on each PDF page, to locate content only.

Usage:
    python -P page_headings.py <pdf_path> [n_lines]
"""
import sys

import pymupdf


def main():
    pdf_path = sys.argv[1]
    n_lines = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    doc = pymupdf.open(pdf_path)
    for i in range(doc.page_count):
        text = doc[i].get_text()
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        print(f"=== PDF page {i + 1} ({len(lines)} non-empty lines) ===")
        for ln in lines[:n_lines]:
            print("   ", ln[:110])


if __name__ == "__main__":
    main()
