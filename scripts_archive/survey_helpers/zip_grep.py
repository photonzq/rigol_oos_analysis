"""Search the text members of a zip archive for a regular expression, without extracting anything.

Usage: python -I zip_grep.py <archive.zip> <regex> [member-name regex] [context lines] [max hits]
Prints member name, line number and the matching line with the given number of lines around it. Case-insensitive.
"""
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
path, pattern = sys.argv[1], re.compile(sys.argv[2], re.I)
name_filter = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 and sys.argv[3] else None
ctx = int(sys.argv[4]) if len(sys.argv) > 4 else 0
max_hits = int(sys.argv[5]) if len(sys.argv) > 5 else 200
hits = 0
with zipfile.ZipFile(path) as z:
    for info in z.infolist():
        if info.is_dir() or info.file_size > 5_000_000:
            continue
        if name_filter and not name_filter.search(info.filename):
            continue
        raw = z.read(info)
        if b"\0" in raw[:4096]:
            continue
        lines = raw.decode("utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if pattern.search(line):
                hits += 1
                a, b = max(0, i - ctx), min(len(lines), i + ctx + 1)
                print(f"--- {info.filename}:{i + 1}")
                for k in range(a, b):
                    print(("> " if k == i else "  ") + lines[k][:300])
                if hits >= max_hits:
                    sys.exit(f"stopped after {max_hits} hits")
print("hits", hits)
