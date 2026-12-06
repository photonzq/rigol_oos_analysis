"""List the pages of a PDF whose text contains any of the given keywords (case-insensitive), to choose pages to render.
Usage: python -I pdf_locate.py <pdf> <keywords, comma-separated>"""
import os
import sys

sys.path.append(os.path.join(os.environ["APPDATA"], "Python", "Python313", "site-packages"))
import pymupdf  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
d = pymupdf.open(sys.argv[1])
keys = [k.strip().lower() for k in sys.argv[2].split(",") if k.strip()]
print("pages", d.page_count, "| title:", d.metadata.get("title"), "| created:", d.metadata.get("creationDate"),
      "| modified:", d.metadata.get("modDate"))
for i in range(d.page_count):
    t = d[i].get_text()
    low = t.lower()
    hits = [k for k in keys if k in low]
    if hits:
        first = t.strip().splitlines()[:2]
        print(i + 1, hits, "|", " / ".join(s.strip() for s in first)[:110])
