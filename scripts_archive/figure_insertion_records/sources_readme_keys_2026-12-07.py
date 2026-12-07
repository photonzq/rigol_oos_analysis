"""Extends the entry of sources/data/oos_install_update_docs_2026-12-07/ in sources/README.md with the records added
on 7 Dec 2026: the listing of keys/ and keys/update.pub, boot/build-dev-image.sh, and the issue searches for
"64 MiB" and "partition table". Hash guard; the README's own line endings (CRLF) are kept.

Usage: python sources_readme_keys_2026-12-07.py <sources folder> [--apply]
"""

import hashlib
import sys
import textwrap
from pathlib import Path

HEAD = "## data/oos_install_update_docs_2026-12-07/"
OLD_END = "Used in Sections 5.6 and 5.16."
ADD = (" Added the same day: the listing of `keys/` and the file `keys/update.pub` (the public keys every build trusts), "
       "`boot/build-dev-image.sh` (which key signs a build), and the issue searches for \"64 MiB\" and \"partition "
       "table\", which hold issues #288 and #324 on the table entries that OOS checks before it writes the card.")


def main():
    path = Path(sys.argv[1]) / "README.md"
    raw = path.read_bytes()
    print("README sha", hashlib.sha256(raw).hexdigest()[:12])
    text = raw.decode("utf-8")
    crlf, lf = text.count("\r\n"), text.count("\n")
    if crlf not in (0, lf):
        raise SystemExit("mixed line endings: stop")
    nl = "\r\n" if crlf else "\n"
    lines = text.split(nl)
    hits = [i for i, ln in enumerate(lines) if ln == HEAD]
    if len(hits) != 1:
        raise SystemExit("entry heading not found once")
    a = hits[0] + 2  # the paragraph after the heading and its blank line
    b = a
    while lines[b].strip():
        b += 1
    para = " ".join(ln.strip() for ln in lines[a:b])
    if not para.endswith(OLD_END) or "keys/update.pub" in para:
        raise SystemExit("unexpected entry text")
    new = textwrap.wrap(para + ADD, width=118, break_long_words=False, break_on_hyphens=False)
    lines[a:b] = new
    print(nl.join(new))
    if "--apply" in sys.argv:
        data = nl.join(lines).encode("utf-8")
        path.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
