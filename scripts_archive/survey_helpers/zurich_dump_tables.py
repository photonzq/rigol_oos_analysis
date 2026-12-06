"""Dump headings, tables and paragraphs of a docs.zhinst.com HTML page in
document order, so that tables can be read row by row from the HTML itself.
Usage: python -I dump_tables.py <input.html> <output.txt>
"""
import sys
from bs4 import BeautifulSoup

src, dst = sys.argv[1], sys.argv[2]
with open(src, encoding="utf-8", errors="replace") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

main = soup.find("article") or soup.find("main") or soup.body
out = []


def cell_text(c):
    t = c.get_text(" ", strip=True)
    return " ".join(t.split())


seen_tables = set()
for el in main.find_all(["h1", "h2", "h3", "h4", "h5", "table", "p", "li", "figcaption", "caption"]):
    # skip elements inside tables (handled with table)
    if el.name != "table" and el.find_parent("table") is not None:
        continue
    if el.name in ("h1", "h2", "h3", "h4", "h5"):
        out.append("")
        out.append("#" * int(el.name[1]) + " " + cell_text(el))
    elif el.name == "table":
        if id(el) in seen_tables:
            continue
        seen_tables.add(id(el))
        cap = el.find("caption")
        out.append("[TABLE] " + (cell_text(cap) if cap else ""))
        for tr in el.find_all("tr"):
            cells = [cell_text(c) for c in tr.find_all(["th", "td"])]
            out.append(" | ".join(cells))
        out.append("[/TABLE]")
    else:
        if el.name == "li" and el.find_parent("nav") is not None:
            continue
        t = cell_text(el)
        if t:
            out.append(("- " if el.name == "li" else "") + t)

with open(dst, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print(dst, len(out), "lines")
