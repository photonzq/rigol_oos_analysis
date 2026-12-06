"""Add one downloaded file to the note's sources/ folder and insert its row (size, SHA-256) into MANIFEST.tsv.

Usage: python add_source.py <downloaded file> <destination relative to sources/>
The other rows of the manifest are kept as they are and the rows stay sorted by path. The source location is an
argument, so this archived copy holds no machine-specific paths.
"""

import hashlib
import os
import shutil
import sys

src, rel = sys.argv[1], sys.argv[2].replace("\\", "/")
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sources")
dest = os.path.join(root, *rel.split("/"))
os.makedirs(os.path.dirname(dest), exist_ok=True)
shutil.copyfile(src, dest)

h = hashlib.sha256()
with open(dest, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""):
        h.update(chunk)
row = f"{rel}\t{os.path.getsize(dest)}\t{h.hexdigest()}"

manifest = os.path.join(root, "MANIFEST.tsv")
with open(manifest, encoding="utf-8") as fh:
    lines = fh.read().splitlines()
header, rows = lines[0], [r for r in lines[1:] if r and r.split("\t")[0] != rel]
rows.append(row)
with open(manifest, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join([header] + sorted(rows, key=lambda r: r.split("\t")[0])) + "\n")
print(row)
