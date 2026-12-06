"""Check insertion lists against a note: every cite find-string and anchor must occur exactly once (in order of use)."""
import json
import sys
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
items = []
for p in sys.argv[2:]:
    items += json.loads(Path(p).read_text(encoding="utf-8"))
text = note
problems = 0
for it in items:
    for find, repl in it.get("cite", []):
        n = text.count(find)
        if n != 1:
            problems += 1
            print(f"cite found {n} times ({it.get('key', 'cite-only')}): {find[:90]!r}")
        else:
            text = text.replace(find, repl)
for it in items:
    if "key" in it:
        n = sum(1 for ln in text.replace("\r\n", "\n").split("\n") if it["anchor"] in ln)
        if n != 1:
            problems += 1
            print(f"anchor on {n} lines ({it['key']}): {it['anchor'][:90]!r}")
        img = Path(__file__).resolve().parents[2] / it["image"]
        if not img.exists():
            problems += 1
            print(f"image missing ({it['key']}): {it['image']}")
print(f"{len(items)} items, {problems} problems")
