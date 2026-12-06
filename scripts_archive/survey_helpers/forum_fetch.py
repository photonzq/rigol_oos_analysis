"""Fetch pages of an EEVblog forum thread and list the posts after a known message number.

Usage: python -I forum_fetch.py <out_dir> <after_msg> <page_url> [<page_url> ...]
Saves each page as HTML in out_dir (named after the last path part of the URL) and prints, for every post whose
message number is above after_msg, its number, reply number, author, date as the forum shows it and the start of its
text. Generic user agent, no personal data in the requests.
"""

import html
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
out_dir, after = sys.argv[1], int(sys.argv[2])
os.makedirs(out_dir, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) forum-watch-script"


def text_of(fragment):
    fragment = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment, flags=re.S | re.I)
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"[ \t]+", " ", html.unescape(fragment)).strip()


seen = set()
for url in sys.argv[3:]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        page = r.read().decode("utf-8", errors="replace")
    name = re.sub(r"[^A-Za-z0-9]+", "_", url.rstrip("/").split("/")[-2] + "_" + url.rstrip("/").split("/")[-1])
    with open(os.path.join(out_dir, name + ".html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    print(f"=== {url}\n    {html.unescape(title.group(1)).strip() if title else '?'}")
    # every post starts with an anchor <a id="msgNNNNNNN">
    starts = [(m.start(), int(m.group(1))) for m in re.finditer(r'<a id="msg(\d+)"', page)]
    for k, (pos, msg) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(page)
        if msg <= after or msg in seen:
            continue
        seen.add(msg)
        chunk = page[pos:end]
        author = re.search(r'title="View the profile of ([^"]+)"', chunk)
        reply = re.search(r"Reply #(\d+) on:\s*</?[^>]*>?\s*([^<»]+)", chunk)
        date = re.search(r"(?:Reply #\d+ )?on:\s*(?:</strong>)?\s*([^<»]+)", chunk)
        body = re.search(r'<div class="inner"[^>]*>(.*?)</div>\s*</div>', chunk, re.S)
        text = text_of(body.group(1)) if body else text_of(chunk)[:600]
        print(f"  msg{msg} | reply #{reply.group(1) if reply else '?'} | {author.group(1) if author else '?'} | "
              f"{(date.group(1).strip() if date else '?')[:40]}")
        print("    " + text[:700].replace("\n", " ") + ("…" if len(text) > 700 else ""))
print(f"posts after msg{after}: {len(seen)}")
