"""One-off: index the XR-100CR/PX2CR operating manual (the user's download) in sources/MANIFEST.tsv and
sources/README.md, after the XR-100CR Si-PIN user manual's rows, keeping each file's line endings.

Usage: python index_px2cr.py <sources folder>
"""
import hashlib
import sys
from pathlib import Path

src = Path(sys.argv[1])
NAME = "Amptek_XR100CR_PX2CR_Manual_2003.pdf"
WHAT = ("Amptek operating manual of the XR-100CR detector and the PX2CR power supply and analog shaper, revision of "
        "13 October 2003 (selection chart of July 2008): RTD and PU gate (p. 10), reset waveforms (p. 12), the "
        "PX2CR shaper's schematic (p. 30)")
ORIGIN = "the user's download (`XR100CR_PX2_rev080713.pdf`)"
USED = "MCA plan, Section 12 (prefilter's circuit, resets, rise-time discrimination)"

f = src / "datasheets" / NAME
man = src / "MANIFEST.tsv"
m = man.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in m else "\n"
lines = m.replace("\r\n", "\n").rstrip("\n").split("\n")
assert not any(ln.startswith(f"datasheets/{NAME}\t") for ln in lines)
k = [i for i, ln in enumerate(lines) if ln.startswith("datasheets/Amptek_XR100CR_SiPIN_UserManual_B2.pdf\t")]
assert len(k) == 1
lines.insert(k[0] + 1, f"datasheets/{NAME}\t{f.stat().st_size}\t{hashlib.sha256(f.read_bytes()).hexdigest()}")
man.write_bytes((nl.join(lines) + nl).encode("utf-8"))

rd = src / "README.md"
r = rd.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in r else "\n"
rl = r.replace("\r\n", "\n").split("\n")
k = [i for i, ln in enumerate(rl) if ln.startswith("| `Amptek_XR100CR_SiPIN_UserManual_B2.pdf` |")]
assert len(k) == 1
rl.insert(k[0] + 1, f"| `{NAME}` | {WHAT} | {ORIGIN} | {USED} |")
rd.write_bytes(nl.join(rl).encode("utf-8"))
for p in (man, rd):
    print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12])
