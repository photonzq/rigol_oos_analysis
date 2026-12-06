"""List the posts on saved EEVblog pages that contain any of the given keywords, with their message number, reply
number, author, date as the forum shows it, the thread's page title and the sentences around each hit.

Usage: python -I forum_keyword_posts.py <keywords, comma-separated, case-insensitive> <page.html> [<page.html> ...]
Pages come from forum_fetch.py or any saved copy of an EEVblog thread page. Quoted text inside a post is marked so
that a keyword found only in a quote can be told from the poster's own words. No network access.
"""
import html
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
keys = [k.strip().lower() for k in sys.argv[1].split(",") if k.strip()]


def text_of(fragment):
    fragment = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment, flags=re.S | re.I)
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    fragment = re.sub(r"<blockquote[^>]*>", " [QUOTE: ", fragment)
    fragment = re.sub(r"</blockquote>", " :QUOTE] ", fragment)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(fragment)).strip()


seen = set()
for path in sys.argv[2:]:
    page = open(path, encoding="utf-8", errors="replace").read()
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    title = html.unescape(title.group(1)).strip() if title else "?"
    starts = [(m.start(), int(m.group(1))) for m in re.finditer(r'<a id="msg(\d+)"', page)]
    for k, (pos, msg) in enumerate(starts):
        if msg in seen:
            continue
        end = starts[k + 1][0] if k + 1 < len(starts) else len(page)
        chunk = page[pos:end]
        i = chunk.find('<div class="inner"')
        j = chunk.find('<div class="moderatorbar"')
        body = text_of(chunk[i:j if j > 0 else None]) if i >= 0 else ""
        low = body.lower()
        hits = [kw for kw in keys if kw in low]
        if not hits:
            continue
        seen.add(msg)
        author = re.search(r'title="View the profile of ([^"]+)"', chunk)
        header = re.search(r"Reply #(\d+) on:(.*?)(&#187;|»)", chunk, re.S)
        when = text_of(header.group(2)) if header else "?"
        print(f"\n### msg{msg} reply #{header.group(1) if header else '?'} by {author.group(1) if author else '?'} | {when} | {title}")
        print(f"    keywords: {', '.join(hits)}")
        for kw in hits[:4]:
            for m in list(re.finditer(re.escape(kw), low))[:2]:
                a, b = max(0, m.start() - 220), min(len(body), m.end() + 260)
                print("    ..." + body[a:b] + "...")
