"""Render new flow_mca.py figures from scratch copies, so their layout can be checked before the shared script or the
figures folder change. Copies flow_style.py, flow_interfaces.py and flow_mca.py from the archive, inserts the
functions below the MARKER line of <functions.py> before "DIAGRAMS = {", adds the import of flow_interfaces and
PRESETS, registers <key>=<function> pairs, and renders them into <work>/out with previews in <work>/preview.

Usage: python trial_mca.py <functions.py> <work dir> <key>=<function> [...]
"""
import importlib
import shutil
import sys
from pathlib import Path

SRC = Path(r"<notes folder>\scripts_archive")
funcs, work = Path(sys.argv[1]), Path(sys.argv[2])
pairs = [a.split("=") for a in sys.argv[3:]]
code, out, prev = work / "code", work / "out", work / "preview"
for p in (code, out, prev):
    p.mkdir(parents=True, exist_ok=True)
for name in ("flow_style.py", "flow_interfaces.py", "flow_mca.py"):
    shutil.copy2(SRC / name, code / name)
src = funcs.read_text(encoding="utf-8").split("# MARKER\n", 1)[1]
path = code / "flow_mca.py"
t = path.read_text(encoding="utf-8")
old_imp = "from flow_style import Diagram, preview  # noqa: E402\n"
assert t.count(old_imp) == 1
t = t.replace(old_imp, "import flow_interfaces as I  # noqa: E402\nfrom flow_style import PRESETS, Diagram, preview  "
                       "# noqa: E402\n")
assert t.count("DIAGRAMS = {\n") == 1
t = t.replace("DIAGRAMS = {\n", src + "DIAGRAMS = {\n")
reg = "".join(f'    "{k}": {f},\n' for k, f in pairs)
anchor = '    "mca_stock_pulser": stock_pulser,\n}\n'
assert t.count(anchor) == 1
t = t.replace(anchor, '    "mca_stock_pulser": stock_pulser,\n' + reg + "}\n")
path.write_text(t, encoding="utf-8")
sys.path.insert(0, str(code))
m = importlib.import_module("flow_mca")
m.OUT = out
failed = []
for k, _ in pairs:
    try:
        m.main([k], str(prev))
    except SystemExit as e:
        failed.append(f"{k}: {e}")
print("rendered into", out)
for f in failed:
    print("FAILED", f)
