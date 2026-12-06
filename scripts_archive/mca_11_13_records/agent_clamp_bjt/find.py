import sys, re, pymupdf
# usage: find.py <pdf> <regex>  -> lists pages (1-based) whose text matches (locating only)
d = pymupdf.open(sys.argv[1]); rx = re.compile(sys.argv[2], re.I)
print("page_count", d.page_count)
for i in range(d.page_count):
    t = d[i].get_text()
    m = rx.findall(t)
    if m:
        print(i + 1, len(m), sorted(set(m))[:8])
