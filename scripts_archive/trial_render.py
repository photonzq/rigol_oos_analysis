"""Try a reviewed code-change list on scratch copies of the flow-diagram scripts before it touches this folder: copies
flow_style.py and every flow_*.py into <work dir>/code, applies the changes there (each `old` must occur exactly once,
line endings kept), renders the named figures into <work dir>/out with previews in <work dir>/preview, and runs each
script's own width and legend checks on the way. Nothing in this folder or in ../figures changes.

Usage: python trial_render.py <changes.json> <work dir> <module>:<figure> [<module>:<figure> ...]
       e.g. python trial_render.py changes.json <work folder> flow_main_a:mn_5_3_b flow_main_b:mn_7_1_f

<changes.json> is a list of {"script": "scripts_archive/<name>.py", "old": ..., "new": ...}, the format that
consistency_fix_records/common/apply_code_changes.py applies to the real scripts afterwards.
"""
import importlib
import json
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
changes, work = Path(sys.argv[1]), Path(sys.argv[2])
code = work / "code"
out = work / "out"
prev = work / "preview"
for p in (code, out, prev):
    p.mkdir(parents=True, exist_ok=True)
for path in sorted(SRC.glob("flow_*.py")):  # flow_style.py and every diagram script
    shutil.copy2(path, code / path.name)
bad = 0
for ch in json.loads(changes.read_text(encoding="utf-8")):
    path = code / Path(ch["script"]).name
    t = path.read_bytes().decode("utf-8")
    old, new = ch["old"], ch["new"]
    if "\r\n" in t:
        old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
    n = t.count(old)
    if n != 1:
        print(f"{path.name}: found {n} times: {old[:70]!r}")
        bad += 1
        continue
    path.write_bytes(t.replace(old, new).encode("utf-8"))
if bad:
    raise SystemExit(f"{bad} changes do not match")
sys.path.insert(0, str(code))
for spec in sys.argv[3:]:
    mod, fig = spec.split(":")
    m = importlib.import_module(mod)
    m.OUT = out
    m.main([fig], str(prev))
print("rendered into", out)
