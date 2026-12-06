"""Checks on the note copy with the fixes applied: line lengths of changed body lines, inline-math balance per line,
table column counts, words that read as revision history or first person in the new text, and attribution terms."""

import difflib
import json
import re
from pathlib import Path

WORK = Path(__file__).resolve().parent
before = Path(r"<notes folder>/RTSA_implementation_plan.md").read_text(encoding="utf-8")
after = (WORK / "RTSA_after.md").read_text(encoding="utf-8")
fixes = json.loads((WORK.parent / "fixjson" / "rtsa.json").read_text(encoding="utf-8"))

b_lines, a_lines = before.split("\n"), after.split("\n")
sm = difflib.SequenceMatcher(a=b_lines, b=a_lines, autojunk=False)
changed = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != "equal":
        changed += list(range(j1, j2))
print("changed lines in the copy:", len(changed))
for j in changed:
    ln = a_lines[j]
    kind = "caption" if ln.startswith("*Figure") else ("table" if ln.startswith("|") else "body")
    if kind == "body" and len(ln) > 118:
        print(f"  long body line {j + 1} ({len(ln)}): {ln[:80]}...")
    if ln.replace("\\$", "").count("$") % 2:
        print(f"  odd number of $ on line {j + 1}: {ln[:100]}")
    if kind == "table":
        print(f"  table line {j + 1}: {ln.count('|')} bars")

# table bar counts must match the original rows they replace
for k, e in enumerate(fixes, 1):
    if e["find"].startswith("|"):
        print(f"  entry {k}: bars {e['find'].count('|')} -> {e['replace'].count('|')}")

words = re.compile(r"\b(earlier|now|previously|corrected|revised|no longer|we|our|us|I)\b")
for k, e in enumerate(fixes, 1):
    new = e["replace"]
    old = e["find"]
    hits = [m.group(0) for m in words.finditer(new) if m.group(0) not in [x.group(0) for x in words.finditer(old)]]
    if hits:
        print(f"  entry {k} ({e['id']}): new text has {hits}")
    if "\\(" in new or "\\[" in new:
        print(f"  entry {k}: \\( or \\[ in the new text")
print("eq tags before/after:", len(re.findall(r"\\tag\{", before)), len(re.findall(r"\\tag\{", after)))
print("figures before/after:", len(re.findall(r"^!\[Figure", before, re.M)), len(re.findall(r"^!\[Figure", after, re.M)))
print("headings before/after:", len(re.findall(r"^#", before, re.M)), len(re.findall(r"^#", after, re.M)))
print("line endings LF only:", "\r" not in after)
