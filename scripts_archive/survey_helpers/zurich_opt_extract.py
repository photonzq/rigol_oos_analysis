"""Extract the main content of a zhinst.com option/product page dump
(produced by dump_body.py): from the 'Search' breadcrumb to the footer,
skipping publication lists; keep tables, key-feature bullets and prose.
Usage: python -I opt_extract.py <dump.txt> [<dump.txt> ...]
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")
SKIP_START = ("Related Publications", "Related Blog Posts", "Related Webinars",
              "Related Application Notes", "What Our Users Say")
for fn in sys.argv[1:]:
    lines = open(fn, encoding="utf-8").read().split("\n")
    try:
        s = lines.index("Search")
    except ValueError:
        s = 0
    # end at the footer block
    e = len(lines)
    for i in range(s + 1, len(lines) - 2):
        if lines[i] == "Products" and lines[i + 1] == "Applications" and lines[i + 2] == "Resources":
            e = i
            break
    print("=" * 20, fn.split("\\")[-1].split("/")[-1])
    skip = False
    for i in range(s, e):
        ln = lines[i]
        if ln.startswith(SKIP_START):
            skip = True
            continue
        if skip:
            # resume at a table or a long prose paragraph not looking like a reference
            if ln.startswith("[TABLE]") or ln in ("Introduction", "Specifications", "Functional Description",
                                                   "Applications", "Key Features") or ln.endswith("Q&A"):
                skip = False
            else:
                continue
        if ln in ("Open menu", "Learn more", "Get a quote", "View File", "Close menu", "®", "TM"):
            continue
        if ln.startswith("DOI"):
            continue
        print(ln)
