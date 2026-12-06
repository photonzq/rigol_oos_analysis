"""Apply a reviewed list of code changes {"script", "old", "new"} to the scripts: each `old` must occur exactly once.

Usage: python apply_code_changes.py <changes.json> [<changes.json> ...] [--apply]
Paths in "script" are relative to the notes folder (the parent of scripts_archive). Line endings are kept.
"""
import json
import sys
from pathlib import Path

ROOT = Path(r"<notes folder>")
apply = "--apply" in sys.argv
texts = {}
bad = 0
for p in [a for a in sys.argv[1:] if not a.startswith("--")]:
    for ch in json.loads(Path(p).read_text(encoding="utf-8")):
        path = ROOT / ch["script"]
        if path not in texts:
            texts[path] = path.read_bytes().decode("utf-8")
        t = texts[path]
        crlf = "\r\n" in t
        old, new = ch["old"], ch["new"]
        if crlf:
            old, new = old.replace("\r\n", "\n").replace("\n", "\r\n"), new.replace("\r\n", "\n").replace("\n", "\r\n")
        n = t.count(old)
        if n != 1:
            print(f"{path.name}: found {n} times: {old[:80]!r}")
            bad += 1
            continue
        texts[path] = t.replace(old, new)
        print(f"{path.name}: {old.strip()[:60]!r} -> {new.strip()[:60]!r}")
print(f"{bad} changes not applied")
if apply:
    if bad:
        raise SystemExit("nothing written")
    for path, t in texts.items():
        path.write_bytes(t.encode("utf-8"))
    print("written:", ", ".join(sorted(p.name for p in texts)))
