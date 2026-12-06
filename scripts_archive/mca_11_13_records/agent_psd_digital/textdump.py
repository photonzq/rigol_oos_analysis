import sys
import pymupdf
# usage: textdump.py <pdf> [maxchars_per_page] ; prints page index (1-based) + text, for locating pages only
pdf = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 400
d = pymupdf.open(pdf)
print("page_count", d.page_count)
for i in range(d.page_count):
    t = d[i].get_text()
    print(f"=== p{i+1} ===")
    print(t[:n].replace("\n", " | "))
