"""Dry run of Sections 11-13 on a copy of the MCA plan: apply the fixes (find/replace, each found exactly once),
append the sections, write the copy, and check figure numbering, citation order and equation tags.

Usage: python dry_run_mca.py <plan.md> <build dir> <out.md>
"""
import json
import re
import sys
from pathlib import Path

plan, build, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
raw = plan.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")
for fx in json.loads((build / "mca_sections_fixes.json").read_text(encoding="utf-8")):
    n = text.count(fx["find"])
    assert n == 1, (fx["id"], n)
    text = text.replace(fx["find"], fx["replace"])
    print("fix applied:", fx["id"])
sec = (build / "mca_sections.md").read_text(encoding="utf-8").replace("\r\n", "\n")
if not text.endswith("\n"):
    text += "\n"
text = text + "\n" + sec
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(text, encoding="utf-8")
print("dry-run note written:", out, len(text.split("\n")), "lines")

# figure definitions in order, and first citations in order
lines = text.split("\n")
defs = [(i, int(m.group(1))) for i, ln in enumerate(lines) for m in [re.match(r"!\[Figure (\d+)\]", ln)] if m]
nums = [n for _, n in defs]
print("figures defined:", len(nums), "from", min(nums), "to", max(nums),
      "in order" if nums == sorted(nums) and len(set(nums)) == len(nums) else "OUT OF ORDER", )
assert nums == list(range(1, len(nums) + 1)), "figure numbers not consecutive"
first = {}
in_code = False
for i, ln in enumerate(lines):
    if ln.startswith("```"):
        in_code = not in_code
    if in_code or ln.startswith("![Figure") or ln.startswith("*Figure"):
        continue
    for m in re.finditer(r"\bFigures? (\d+)(?:(?:,| and| to|–)\s*(\d+))*", ln):
        for g in re.findall(r"\d+", m.group(0)):
            first.setdefault(int(g), i)
missing = [n for n in nums if n not in first]
print("figures never cited in the text:", missing)
order = sorted(first, key=lambda n: first[n])
bad = [n for k, n in enumerate(order) if n in nums and any(m > n for m in order[:k] if m in nums)]
print("figures first cited out of order:", bad[:20])
late = [n for n, (i, _) in zip(nums, defs) if n in first and first[n] > i]
print("figures placed before their first citation:", late)
tags = [int(t) for t in re.findall(r"\\tag\{(\d+)\}", text)]
print("equation tags:", len(tags), "consecutive" if tags == list(range(1, len(tags) + 1)) else "NOT CONSECUTIVE",
      tags[-6:])
print("unresolved @ references:", re.findall(r"@(?:eq|fig):[a-z0-9_]+", text)[:5])
