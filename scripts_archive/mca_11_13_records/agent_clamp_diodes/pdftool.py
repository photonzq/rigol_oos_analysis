"""Locate pages by text and render PDF pages to PNG at 160 dpi.

Usage:
  python -I pdftool.py info   <pdf>
  python -I pdftool.py find   <pdf> <regex> [<regex> ...]
  python -I pdftool.py render <pdf> <outdir> <pages, 1-based, e.g. 1,2,5-7> [dpi]
Text extraction is used only to find pages; values are read from the renders.
"""
import os
import re
import site
import sys

# Run with -I; the user site (where PyMuPDF lives) is added back explicitly.
sys.path.append(site.getusersitepackages())
import pymupdf  # noqa: E402


def parse_pages(spec, n):
    out = []
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if part == 'all':
            return list(range(1, n + 1))
        if '-' in part:
            a, b = part.split('-')
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [p for p in out if 1 <= p <= n]


def main():
    cmd, pdf = sys.argv[1], sys.argv[2]
    d = pymupdf.open(pdf)
    n = d.page_count
    if cmd == 'info':
        print('pages', n, 'meta', d.metadata)
        for i in range(n):
            t = d[i].get_text()
            first = ' | '.join([s.strip() for s in t.splitlines() if s.strip()][:6])
            print(i + 1, first[:200])
    elif cmd == 'find':
        pats = [re.compile(p, re.I) for p in sys.argv[3:]]
        for i in range(n):
            t = d[i].get_text()
            hits = [p.pattern for p in pats if p.search(t)]
            if hits:
                print(i + 1, hits)
    elif cmd == 'render':
        outdir = sys.argv[3]
        pages = parse_pages(sys.argv[4], n)
        dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 160
        os.makedirs(outdir, exist_ok=True)
        for p in pages:
            fn = os.path.join(outdir, 'p%02d.png' % p)
            d[p - 1].get_pixmap(dpi=dpi).save(fn)
            print(fn)
    print('page_count', n)


if __name__ == '__main__':
    main()
