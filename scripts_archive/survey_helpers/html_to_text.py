"""Turn a saved web page into plain text lines (scripts and styles dropped, tags removed, entities decoded).

Usage: python -I html_to_text.py <page.html> <out.txt>
Used for the ADALM-PLUTO performance page in ../../sources/usb_streaming/.
"""

import html
import re
import sys

src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8", errors="replace").read()
s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", s)
t = html.unescape(re.sub(r"<[^>]+>", " ", s))
t = re.sub(r"[ \t]+", " ", t)
lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
open(out, "w", encoding="utf-8").write("\n".join(lines))
print(len(lines), "lines")
