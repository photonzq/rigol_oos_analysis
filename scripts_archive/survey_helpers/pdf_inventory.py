"""Inventory PDFs: page count, metadata, and dump per-page text to .txt files.

Usage: python -I pdf_inventory.py <pdf_dir> <txt_out_dir>
"""
import sys
import os
import pymupdf

pdf_dir = sys.argv[1]
out_dir = sys.argv[2]
os.makedirs(out_dir, exist_ok=True)

for name in sorted(os.listdir(pdf_dir)):
    if not name.lower().endswith(".pdf"):
        continue
    path = os.path.join(pdf_dir, name)
    try:
        doc = pymupdf.open(path)
    except Exception as exc:  # report and continue
        print(f"{name}: ERROR {exc}")
        continue
    meta = doc.metadata or {}
    print(f"{name}: pages={doc.page_count} title={meta.get('title')!r} "
          f"created={meta.get('creationDate')!r} modified={meta.get('modDate')!r}")
    with open(os.path.join(out_dir, name[:-4] + ".txt"), "w", encoding="utf-8") as fh:
        for i in range(doc.page_count):
            fh.write(f"\n===== PAGE {i + 1} =====\n")
            fh.write(doc[i].get_text())
    doc.close()
