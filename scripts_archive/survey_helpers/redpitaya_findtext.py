import sys, pymupdf
d = pymupdf.open(sys.argv[1])
terms = sys.argv[2:]
for i in range(d.page_count):
    t = d[i].get_text()
    for term in terms:
        idx = t.lower().find(term.lower())
        while idx != -1:
            s = t[max(0, idx-150): idx+250].replace("\n", " ")
            print(f"p{i+1} [{term}]: ...{s}...")
            idx = t.lower().find(term.lower(), idx+1)
            break
