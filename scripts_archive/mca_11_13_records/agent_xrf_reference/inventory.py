"""Inventory of downloaded PDFs: page count, metadata dates, first lines of page 1.

Usage: python -P inventory.py <downloads_dir>
Text is used only to identify documents and locate pages.
"""
import sys
import os
import pymupdf

d = sys.argv[1]
for fn in sorted(os.listdir(d)):
    if not fn.lower().endswith(".pdf"):
        continue
    p = os.path.join(d, fn)
    try:
        doc = pymupdf.open(p)
    except Exception as e:  # noqa: BLE001
        print(f"== {fn}: cannot open ({e})")
        continue
    md = doc.metadata or {}
    t = doc[0].get_text().strip().splitlines()
    head = " | ".join(x.strip() for x in t[:8] if x.strip())
    print(f"== {fn}: {doc.page_count} pp; created {md.get('creationDate','')}; mod {md.get('modDate','')}")
    print(f"   title meta: {md.get('title','')}")
    print(f"   p1: {head[:300]}")
    doc.close()
