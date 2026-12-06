"""Compare each wishlist flow figure's verdict badge with the class letters of the table row that cites it (trial copy
of the main note, after insertion and renumbering)."""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]).read_text(encoding="utf-8")
script = Path(sys.argv[2]).read_text(encoding="utf-8")
num_to_key = {m.group(1): m.group(2) for m in re.finditer(r"^!\[Figure (\d+)\]\(figures/flow/(mn_w\d+)\.png\)", note, re.M)}
for line in note.split("\n"):
    if not line.startswith("|"):
        continue
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) < 6:
        continue
    m = re.search(r"Figure (\d+)", cells[-1])
    if not m or m.group(1) not in num_to_key:
        continue
    key = num_to_key[m.group(1)]
    fn = re.search(r'"' + key + r'":\s*(\w+)', script)
    func = fn.group(1) if fn else None
    badge = ""
    if func:
        body = script[script.find(f"def {func}("):]
        body = body[: body.find("\ndef ", 10)]
        vm = re.search(r'verdict=\(?\s*((?:f?"[^"]*"\s*)+)', body)
        if vm:
            badge = "".join(re.findall(r'"([^"]*)"', vm.group(1)))
    print(f"{key}: row classes {cells[2]} | {cells[3]} | {cells[4]} -- {cells[0][:40]}")
    print(f"      badge: {badge[:110]}")
