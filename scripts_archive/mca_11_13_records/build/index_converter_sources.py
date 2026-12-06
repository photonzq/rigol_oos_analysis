"""One-off: index the converters' and the Spartan-II's data sheets in sources/MANIFEST.tsv and sources/README.md, after
the XR-100CR/PX2CR manual's rows, keeping each file's line endings. Writes only if both files' SHA-256 start with the
given prefixes.

Usage: python index_converter_sources.py <sources folder> <README sha prefix> <MANIFEST sha prefix>
"""
import hashlib
import sys
from pathlib import Path

src, readme_prefix, manifest_prefix = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
USED = "MCA plan, Section 12 (the DP5's converter against the scope's)"
ROWS = [
    ("ADI_AD9236_RevC.pdf",
     "AD9236 12-bit 80 MSPS 3 V ADC, Rev. C (2/13), the DP5's converter: SNR 70.9 dB typ and 68.6 dB min at 2.4 MHz "
     "(Table 2, p. 4), input-referred noise 0.28 LSB rms (Table 1, p. 3), SNR against amplitude and sample rate "
     "(Figures 12 and 14, p. 11)", "the user's download (`ad9236.pdf`)"),
    ("ADI_AD9235_RevD.pdf",
     "AD9235 12-bit 20/40/65 MSPS 3 V ADC, Rev. D (10/12), the DP4's converter in its -20 grade: SNR 70.8 dB typ and "
     "70.0 dB min (Table 4, p. 5), input-referred noise 0.27 LSB rms (Table 1, p. 3)", "the user's download (`ad9235.pdf`)"),
    ("ADI_AD9238_RevD.pdf",
     "AD9238 dual 12-bit 20/40/65 MSPS ADC, Rev. D (6/21), built on the AD9235's core (p. 16): SNR 70.3 to 70.4 dB "
     "typ (Table 2, p. 5)", "the user's download (`ad9238.pdf`)"),
    ("Xilinx_DS001_Spartan-II_v2.9.pdf",
     "Xilinx Spartan-II FPGA family data sheet DS001 v2.9 (12 March 2021): speed grades and part marking (p. 5), "
     "XC2S150 resources (Table 1, p. 2); the DP4's FPGA",
     "`https://docs.amd.com/api/khub/documents/UOAB20VKtExyleq1j4~Z_g/content` (AMD's portal page "
     "`https://docs.amd.com/v/u/en-US/ds001`)"),
]


def guarded(path, prefix):
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if not sha.startswith(prefix):
        raise SystemExit(f"{path.name} changed: {sha[:12]}, expected {prefix}; nothing written")
    return raw.decode("utf-8")


man = src / "MANIFEST.tsv"
rd = src / "README.md"
m = guarded(man, manifest_prefix)
r = guarded(rd, readme_prefix)

nl = "\r\n" if "\r\n" in m else "\n"
lines = m.replace("\r\n", "\n").rstrip("\n").split("\n")
k = [i for i, ln in enumerate(lines) if ln.startswith("datasheets/Amptek_XR100CR_PX2CR_Manual_2003.pdf\t")]
assert len(k) == 1
new = []
for name, _, _ in ROWS:
    f = src / "datasheets" / name
    assert f.is_file(), name
    assert not any(ln.startswith(f"datasheets/{name}\t") for ln in lines), name
    new.append(f"datasheets/{name}\t{f.stat().st_size}\t{hashlib.sha256(f.read_bytes()).hexdigest()}")
lines[k[0] + 1:k[0] + 1] = new
man.write_bytes((nl.join(lines) + nl).encode("utf-8"))

nl = "\r\n" if "\r\n" in r else "\n"
rl = r.replace("\r\n", "\n").split("\n")
k = [i for i, ln in enumerate(rl) if ln.startswith("| `Amptek_XR100CR_PX2CR_Manual_2003.pdf` |")]
assert len(k) == 1
rl[k[0] + 1:k[0] + 1] = [f"| `{name}` | {what} | {origin} | {USED} |" for name, what, origin in ROWS]
rd.write_bytes(nl.join(rl).encode("utf-8"))
for p in (man, rd):
    print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12])
