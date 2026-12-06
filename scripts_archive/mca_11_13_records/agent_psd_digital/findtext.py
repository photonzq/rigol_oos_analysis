import sys, re
import pymupdf
# usage: findtext.py <pdf> <regex> ; lists 1-based page numbers whose text matches (locating only)
pdf = sys.argv[1]; pat = re.compile(sys.argv[2], re.I)
d = pymupdf.open(pdf)
print("page_count", d.page_count)
for i in range(d.page_count):
    t = d[i].get_text()
    m = pat.findall(t)
    if m:
        print(i+1, len(m), "|", "; ".join(sorted(set(x if isinstance(x,str) else x[0] for x in m)))[:200])
