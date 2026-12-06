"""Print the full text of posts on a saved EEVblog thread page (from forum_fetch.py), with the quotes marked.

Usage: python -I forum_posts_text.py <page.html> <after_msg | msg1,msg2,...> [limit]
  A single number prints every post whose message number is above it; a comma-separated list prints those posts.
  Each post shows its message number, reply number, author, the date as the forum shows it (relative dates such as
  "Today" are in the forum's own time zone), the start of a "Last Edit" line if any, the text with
  [QUOTE START]/[QUOTE END] around quoted parts, and the attachment numbers. No network access.
"""

import html
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
path, which = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 9000
if "," in which:
    wanted, after = {int(x) for x in which.split(",")}, None
else:
    wanted, after = None, int(which)
with open(path, encoding="utf-8") as fh:
    page = fh.read()


def text_of(fragment):
    fragment = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment, flags=re.S | re.I)
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    fragment = re.sub(r"<blockquote[^>]*>", "\n[QUOTE START]\n", fragment)
    fragment = re.sub(r"</blockquote>", "\n[QUOTE END]\n", fragment)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"[ \t]+", " ", html.unescape(fragment)).strip()


starts = [(m.start(), int(m.group(1))) for m in re.finditer(r'<a id="msg(\d+)"', page)]
for k, (pos, msg) in enumerate(starts):
    if (wanted is not None and msg not in wanted) or (after is not None and msg <= after):
        continue
    end = starts[k + 1][0] if k + 1 < len(starts) else len(page)
    chunk = page[pos:end]
    author = re.search(r'title="View the profile of ([^"]+)"', chunk)
    header = re.search(r"Reply #(\d+) on:(.*?)(&#187;|»)", chunk, re.S)
    edited = re.search(r"Last Edit:(.*?)by", chunk, re.S)
    i = chunk.find('<div class="inner"')
    j = chunk.find('<div class="moderatorbar"')
    body = text_of(chunk[i:j if j > 0 else None]) if i >= 0 else "(no post body found)"
    attachments = sorted(set(a.split(";")[1] for a in re.findall(r'(dlattach;attach=\d+)', chunk)))
    print(f"\n######## msg{msg} reply #{header.group(1) if header else '?'} by {author.group(1) if author else '?'} | "
          f"{text_of(header.group(2)) if header else '?'} | edited: {text_of(edited.group(1)) if edited else '-'}")
    print(body[:limit] + (" …[cut]" if len(body) > limit else ""))
    if attachments:
        print("ATTACHMENTS:", attachments)
