"""Index a PDF's pages by keywords and render chosen pages to PNG (PyMuPDF from the user site, loaded explicitly so the
interpreter can run isolated). Usage: python -I pdf_pages.py <pdf> <out_dir> [pages, 1-based, comma-separated] [dpi]"""
import os
import sys

sys.path.append(os.path.join(os.environ["APPDATA"], "Python", "Python313", "site-packages"))
import pymupdf  # noqa: E402

pdf, out = sys.argv[1], sys.argv[2]
pages = [int(p) for p in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else []
dpi = int(sys.argv[4]) if len(sys.argv) > 4 else 160
os.makedirs(out, exist_ok=True)
d = pymupdf.open(pdf)
print("pages", d.page_count, "| title:", d.metadata.get("title"), "| created:", d.metadata.get("creationDate"))
if not pages:
    keys = ("Memory Depth", "Logic Analyzer", "Arbitrary", "Bandwidth", "Model", "Interface", "Power", "Weight", "DSA",
            "Digital Channel", "Built-in")
    for i in range(d.page_count):
        t = d[i].get_text()
        print(i + 1, len(t), [k for k in keys if k in t])
for p in pages:
    pix = d[p - 1].get_pixmap(dpi=dpi)
    path = os.path.join(out, f"p{p}.png")
    pix.save(path)
    print("rendered", path)
