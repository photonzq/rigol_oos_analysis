"""Replace the applied Sections 11-13 of the MCA plan by a rebuilt version: only if the plan's SHA-256 starts with the
given prefix, swap the old sections block (found exactly once, at the end) for the new one and the old Section 10
bullets of the S10 fix for the new ones, keep the plan's line endings, and write to <out> (the plan itself to apply).

Usage: python update_mca_sections.py <plan.md> <old build dir> <new build dir> <sha prefix> <out.md>
"""
import hashlib
import json
import sys
from pathlib import Path

plan, old_dir, new_dir, prefix, out = (Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4],
                                       Path(sys.argv[5]))
data = plan.read_bytes()
sha = hashlib.sha256(data).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"plan changed: {sha[:12]}, expected {prefix}")
raw = data.decode("utf-8")
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")
old_sec = (old_dir / "mca_sections.md").read_text(encoding="utf-8").replace("\r\n", "\n")
new_sec = (new_dir / "mca_sections.md").read_text(encoding="utf-8").replace("\r\n", "\n")
if text.count(old_sec) != 1 or not text.endswith(old_sec):
    raise SystemExit("the applied sections are not the plan's tail; nothing written")
text = text[: len(text) - len(old_sec)] + new_sec
old_fx = {f["id"]: f for f in json.loads((old_dir / "mca_sections_fixes.json").read_text(encoding="utf-8"))}
new_fx = {f["id"]: f for f in json.loads((new_dir / "mca_sections_fixes.json").read_text(encoding="utf-8"))}
for fid in old_fx:
    a, b = old_fx[fid]["replace"], new_fx[fid]["replace"]
    if a == b:
        continue
    if text.count(a) != 1:
        raise SystemExit(f"fix {fid}: applied text found {text.count(a)} times; nothing written")
    text = text.replace(a, b)
    print("updated fix", fid)
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
