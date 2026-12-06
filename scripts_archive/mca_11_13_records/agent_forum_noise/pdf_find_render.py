"""Locate pages in a PDF whose text matches a regex, and render pages to PNG.

Usage:
  python -I pdf_find_render.py find <pdf> <regex>
  python -I pdf_find_render.py render <pdf> <outdir> <prefix> <dpi> <page1> [<page2> ...]   (1-based page numbers)
"""
import sys, re, os
import pymupdf

mode = sys.argv[1]
pdf = sys.argv[2]
d = pymupdf.open(pdf)
if mode == 'find':
    rx = re.compile(sys.argv[3], re.I)
    print('pages:', d.page_count)
    for i in range(d.page_count):
        t = d[i].get_text()
        hits = [m.group(0) for m in rx.finditer(t)]
        if hits:
            print('page', i + 1, ':', len(hits), 'hits;', '; '.join(sorted(set(h.strip() for h in hits)))[:300])
elif mode == 'render':
    outdir, prefix, dpi = sys.argv[3], sys.argv[4], int(sys.argv[5])
    os.makedirs(outdir, exist_ok=True)
    for p in sys.argv[6:]:
        i = int(p) - 1
        fn = os.path.join(outdir, '%s_p%02d.png' % (prefix, i + 1))
        d[i].get_pixmap(dpi=dpi).save(fn)
        print(fn)
