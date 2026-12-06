"""One-off: the second round's small changes, each hash-guarded: the stale Prefilter line of flow_mca.py, the archive
index rows of the clamp simulation, and the source rows of the vendor SPICE models.

Usage: python round2_changes.py <notes folder> <flow sha> <index sha> <manifest sha> <sources readme sha>
"""
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
want = dict(zip(("flow", "index", "manifest", "readme"), sys.argv[2:6]))
paths = {"flow": root / "scripts_archive/flow_mca.py", "index": root / "scripts_archive/README.md",
         "manifest": root / "sources/MANIFEST.tsv", "readme": root / "sources/README.md"}
for k, p in paths.items():
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if not h.startswith(want[k]):
        raise SystemExit(f"{p.name} changed: {h[:12]}, expected {want[k]}; nothing written")


def edit(p, old, new, count=1):
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    t = raw.replace("\r\n", "\n")
    assert t.count(old) == count, (p.name, t.count(old))
    t = t.replace(old, new)
    p.write_bytes(t.replace("\n", nl).encode("utf-8"))


# 1. the stale block text of the chosen prefilter's diagram
edit(paths["flow"], '    d.block("pf", 1, 0, "Prefilter", ["buffer, high-pass,", "clamp, gain"], role="signal")\n',
     '    d.block("pf", 1, 0, "Prefilter", ["high-pass, clamp;", "gain if needed"], role="signal")\n')

# 2. archive index rows, after the row of mca_clamp_choice.py
anchor = "| `mca_clamp_choice.py` |"
t = paths["index"].read_text(encoding="utf-8")
i = t.index(anchor)
j = t.index("\n", i) + 1
rows = (
    "| `mca_clamp_spice.py` | ngspice simulation of the passive prefilter's clamp in Section 12 of "
    "`MCA_implementation_plan.md` with Nexperia's SPICE models of the BAV99, BAV199 and MMBT3904 "
    "(`../sources/spice_models/`): each clamp's current and capacitance against voltage, the recovery after a FAST "
    "SDD's reset of 2.05 V, and the height errors at 5.9 and 40 keV alone and on the tails of $10^{6}$/s at 25 and "
    "55 °C, with copies of the models without junction capacitance to tell conduction from capacitance; decks and "
    "outputs in `../runs/mca_clamp/` | printed table and checks |\n"
    "| `ngspice_shared.py` | Runs ngspice decks through the ngspice shared library that KiCad installs (copied from the "
    "TIA notes) | module |\n")
paths["index"].write_bytes((t[:j] + rows + t[j:]).encode("utf-8"))

# 3. the vendor models as sources
models = [
    ("spice_models/nexperia_BAV99.txt", "Nexperia SPICE model of the BAV99 (subcircuit, extracted week 22/2020)"),
    ("spice_models/nexperia_BAV199.txt", "Nexperia SPICE model of the BAV199 (diode card, ends with a stray .ENDS)"),
    ("spice_models/nexperia_MMBT3904.txt", "Nexperia SPICE model of the MMBT3904 (subcircuit, extracted week 11/2024)"),
]
m = paths["manifest"].read_text(encoding="utf-8")
if not m.endswith("\n"):
    m += "\n"
for dest, _ in models:
    f = root / "sources" / dest
    m += f"{dest}\t{f.stat().st_size}\t{hashlib.sha256(f.read_bytes()).hexdigest()}\n"
paths["manifest"].write_bytes(m.encode("utf-8"))
raw = paths["readme"].read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
section = ["## spice_models/", "",
           "| File | What it is | Origin | Used in |", "|---|---|---|---|"]
section += [f"| `{Path(d).name}` | {w} | web.archive.org copy of "
            f"`https://assets.nexperia.com/documents/spice-model/{Path(d).name.split('_', 1)[1]}` | MCA plan, "
            "Section 12 |" for d, w in models]
k = lines.index("## code/")
lines[k:k] = section + [""]
paths["readme"].write_bytes(nl.join(lines).encode("utf-8"))
for k, p in paths.items():
    print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12])
