"""Rewrite sources/MANIFEST.tsv over every file in the sources folder (path, size, SHA-256), the same format that
archive_watch.py writes, for sources filed by hand.

Usage: python -I rewrite_manifest.py <sources_dir>
"""

import hashlib
import os
import sys

dest = sys.argv[1]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


listed = []
for base, _dirs, files in os.walk(dest):
    for name in files:
        rel = os.path.relpath(os.path.join(base, name), dest).replace(os.sep, "/")
        if rel not in ("README.md", "MANIFEST.tsv"):
            listed.append(rel)
with open(os.path.join(dest, "MANIFEST.tsv"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("file\tbytes\tsha256\n")
    for rel in sorted(listed):
        p = os.path.join(dest, rel)
        fh.write(f"{rel}\t{os.path.getsize(p)}\t{sha256(p)}\n")
print(f"manifest lists {len(listed)} files")
