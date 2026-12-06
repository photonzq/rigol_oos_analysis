"""One-off: index the wider clamp search's four vendor models in sources/MANIFEST.tsv and sources/README.md (rows
after the MMBT3904's), keeping each file's line endings.

Usage: python index_new_models.py <sources folder>
"""
import hashlib
import sys
from pathlib import Path

src = Path(sys.argv[1])
ROWS = [
    ("nexperia_BAS716.txt", "Nexperia SPICE model of the BAS716 (diode card, ends with a stray .ENDS)",
     "web.archive.org copy of `https://assets.nexperia.com/documents/spice-model/BAS716.txt`"),
    ("linearsystems_SSTPAD10_spice.pdf", "Linear Systems SSTPAD10 SOT-23 SPICE model, published as a PDF "
     "(March 2026, T_MEAS 21.11 °C)", "`https://www.linearsystems.com/_files/ugd/"
     "4be30b_17a77dd9e11946429f074496adbbabe9.pdf`"),
    ("nxp_BFU520A_SPICE_GP.PRM", "NXP BFU520A SPICE model, die BFU520D in its SOT23 package network (v1.0, "
     "November 2013)", "from `https://www.nxp.com/downloads/en/spice-model/BFU5XX_family_SPICE_GP_v2.zip` "
     "(web.archive.org copy)"),
    ("infineon_BFR181_spice_v2.txt", "Infineon BFR181 Gummel-Poon model with its package network (v3.0, August 2013)",
     "from `https://www.infineon.com/assets/row/public/documents/30/50/bfr181-spar6ghz-noise1.8ghz-spice-6ghz.zip`"),
]
USED = "MCA plan, Section 12 (wider clamp search, not yet applied)"

man = src / "MANIFEST.tsv"
m = man.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in m else "\n"
lines = m.replace("\r\n", "\n").rstrip("\n").split("\n")
anchor = [i for i, ln in enumerate(lines) if ln.startswith("spice_models/nexperia_MMBT3904.txt\t")]
assert len(anchor) == 1
new = []
for name, _, _ in ROWS:
    f = src / "spice_models" / name
    assert f.exists(), name
    assert not any(ln.startswith(f"spice_models/{name}\t") for ln in lines), name
    new.append(f"spice_models/{name}\t{f.stat().st_size}\t{hashlib.sha256(f.read_bytes()).hexdigest()}")
lines[anchor[0] + 1:anchor[0] + 1] = new
man.write_bytes((nl.join(lines) + nl).encode("utf-8"))

rd = src / "README.md"
r = rd.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in r else "\n"
rl = r.replace("\r\n", "\n").split("\n")
anchor = [i for i, ln in enumerate(rl) if ln.startswith("| `nexperia_MMBT3904.txt` |")]
assert len(anchor) == 1
rl[anchor[0] + 1:anchor[0] + 1] = [f"| `{n}` | {w} | {o} | {USED} |" for n, w, o in ROWS]
rd.write_bytes(nl.join(rl).encode("utf-8"))
for p in (man, rd):
    print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12])
