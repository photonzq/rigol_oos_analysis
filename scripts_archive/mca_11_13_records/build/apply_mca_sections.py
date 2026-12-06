"""Apply Sections 11-13 to the MCA plan: only if the plan's SHA-256 starts with the given prefix, apply the reviewed
fixes (each found exactly once), append the sections after a blank line, keep the plan's line endings, and print the
new hash.

Usage: python apply_mca_sections.py <plan.md> <build dir> <sha prefix>
"""
import hashlib
import json
import sys
from pathlib import Path

plan, build, prefix = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
data = plan.read_bytes()
sha = hashlib.sha256(data).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"plan changed: {sha[:12]}, expected {prefix}")
raw = data.decode("utf-8")
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")
for fx in json.loads((build / "mca_sections_fixes.json").read_text(encoding="utf-8")):
    n = text.count(fx["find"])
    if n != 1:
        raise SystemExit(f"fix {fx['id']}: anchor found {n} times; nothing written")
    text = text.replace(fx["find"], fx["replace"])
sec = (build / "mca_sections.md").read_text(encoding="utf-8").replace("\r\n", "\n")
if not text.endswith("\n"):
    text += "\n"
text = text + "\n" + sec
if crlf:
    text = text.replace("\n", "\r\n")
plan.write_bytes(text.encode("utf-8"))
print("applied; plan now", hashlib.sha256(plan.read_bytes()).hexdigest()[:12])
