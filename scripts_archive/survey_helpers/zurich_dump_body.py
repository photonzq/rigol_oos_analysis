"""Dump the full visible text of a saved HTML page (including hidden tab
panels) with one block per line, tables row by row.
Usage: python -I dump_body.py <input.html> <output.txt>
"""
import sys
from bs4 import BeautifulSoup, NavigableString

src, dst = sys.argv[1], sys.argv[2]
with open(src, encoding="utf-8", errors="replace") as f:
    soup = BeautifulSoup(f.read(), "html.parser")
for t in soup(["script", "style", "noscript", "svg"]):
    t.decompose()

# tables: replace by row text
for tab in soup.find_all("table"):
    rows = []
    cap = tab.find("caption")
    if cap:
        rows.append("[TABLE] " + " ".join(cap.get_text(" ", strip=True).split()))
    else:
        rows.append("[TABLE]")
    for tr in tab.find_all("tr"):
        cells = [" ".join(c.get_text(" ", strip=True).split()) for c in tr.find_all(["th", "td"])]
        rows.append(" | ".join(cells))
    rows.append("[/TABLE]")
    tab.replace_with(NavigableString("\n" + "\n".join(rows) + "\n"))

for br in soup.find_all("br"):
    br.replace_with(NavigableString(" "))

block = ["p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div", "section", "dt", "dd", "tr", "button", "a"]
text = soup.body.get_text("\n") if soup.body else soup.get_text("\n")
lines = []
for ln in text.split("\n"):
    ln = " ".join(ln.split())
    if ln:
        lines.append(ln)
# collapse consecutive duplicates
out = []
for ln in lines:
    if not out or out[-1] != ln:
        out.append(ln)
with open(dst, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print(dst, len(out))
