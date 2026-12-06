"""Print text snippets around keywords from saved HTML pages: python html_grep.py <file.html> <kw1> [kw2 ...]."""
import html
import re
import sys
from html.parser import HTMLParser

sys.stdout.reconfigure(encoding="utf-8")


class T(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if tag in ("td", "th", "li", "p", "br", "tr", "div", "h1", "h2", "h3", "h4"):
            self.parts.append(" | " if tag in ("td", "th") else "\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, d):
        if not self.skip:
            self.parts.append(d)


t = T()
with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
    t.feed(fh.read())
text = re.sub(r"[ \t\r]+", " ", html.unescape("".join(t.parts)))
text = re.sub(r"\n\s*\n+", "\n", text)
for kw in sys.argv[2:]:
    for m in list(re.finditer(re.escape(kw), text, re.I))[:4]:
        s = text[max(0, m.start() - 250): m.end() + 350].replace("\n", " / ")
        print(f"[{kw}] ...{s}...\n")
