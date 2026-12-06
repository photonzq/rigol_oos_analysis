"""Re-apply fixjson/main.json to a fresh in-memory copy of the note and compare with the preview (read-only check).
Usage: python -I verify_main_json.py <note.md> <main.json> <preview.md>"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
note = open(sys.argv[1], encoding="utf-8").read()
F = json.load(open(sys.argv[2], encoding="utf-8"))
t = note
for k, f in enumerate(F):
    n = t.count(f["find"])
    assert n == 1, (k, f["id"], n)
    t = t.replace(f["find"], f["replace"], 1)
print("re-applied", len(F), "entries; equals preview:", t == open(sys.argv[3], encoding="utf-8").read())
for f in F:
    if f["id"] == "M8" or "short answer item 2" in f["replace"]:
        print("----", f["id"])
        print(f["replace"][:1000])
