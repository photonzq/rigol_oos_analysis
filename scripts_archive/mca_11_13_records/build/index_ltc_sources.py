"""One-off: index the Red Pitaya's converter data sheet (LTC2145-14) and Red Pitaya's STEMlab 125-14 hardware page in
sources/MANIFEST.tsv and sources/README.md, keeping each file's line endings. Writes only if both files' SHA-256
start with the given prefixes.

Usage: python index_ltc_sources.py <sources folder> <README sha prefix> <MANIFEST sha prefix>
"""
import hashlib
import sys
from pathlib import Path

src, readme_prefix, manifest_prefix = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
USED = "MCA plan, Section 12 (the DP5's converter against the scope's)"
DS = ("datasheets", "LinearTech_LTC2145-14_LTC2144-14_LTC2143-14_RevA.pdf",
      "LTC2145-14/LTC2144-14/LTC2143-14 dual 14-bit 125/105/80 Msps ADCs, Rev. A (07/12), the Red Pitaya STEMlab "
      "125-14's converter: SNR 73.1 dBFS typ at 5 MHz and 71.4 dBFS min at 70 MHz (Dynamic Accuracy, p. 5; conditions "
      "in Note 5, p. 8), transition noise 1.25 LSB rms (p. 4), shorted-input histogram (p. 9)",
      "the user's download (`21454314fa.pdf`)")
WP = ("web_pages", "RedPitaya_docs_STEMlab-125-14_hardware_2026-11-28.html",
      "Red Pitaya documentation, STEMlab 125-14 hardware page (read 28 Nov 2026): the signal chain's components, with "
      "the ADC an \"Analog Devices LTC2145-14 Dual 14-bit, 125 MS/s ADC\"",
      "`https://redpitaya.readthedocs.io/en/latest/developerGuide/hardware/ORIG_GEN/125-14/top.html`")


def guarded(path, prefix):
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if not sha.startswith(prefix):
        raise SystemExit(f"{path.name} changed: {sha[:12]}, expected {prefix}; nothing written")
    return raw.decode("utf-8")


man, rd = src / "MANIFEST.tsv", src / "README.md"
m, r = guarded(man, manifest_prefix), guarded(rd, readme_prefix)


def manifest_line(folder, name):
    f = src / folder / name
    assert f.is_file(), name
    return f"{folder}/{name}\t{f.stat().st_size}\t{hashlib.sha256(f.read_bytes()).hexdigest()}"


nl = "\r\n" if "\r\n" in m else "\n"
lines = m.replace("\r\n", "\n").rstrip("\n").split("\n")
for folder, name, after in ((DS[0], DS[1], "datasheets/Xilinx_DS001_Spartan-II_v2.9.pdf\t"),
                            (WP[0], WP[1], "web_pages/RedPitaya_docs_STEMlab-125-14_fast_analog_inputs_2026-11-27.html\t")):
    assert not any(ln.startswith(f"{folder}/{name}\t") for ln in lines), name
    k = [i for i, ln in enumerate(lines) if ln.startswith(after)]
    assert len(k) == 1, after
    lines.insert(k[0] + 1, manifest_line(folder, name))
man.write_bytes((nl.join(lines) + nl).encode("utf-8"))

nl = "\r\n" if "\r\n" in r else "\n"
rl = r.replace("\r\n", "\n").split("\n")
k = [i for i, ln in enumerate(rl) if ln.startswith("| `Xilinx_DS001_Spartan-II_v2.9.pdf` |")]
assert len(k) == 1
rl.insert(k[0] + 1, f"| `{DS[1]}` | {DS[2]} | {DS[3]} | {USED} |")
h = rl.index("## usb_streaming/")
j = h - 1
while rl[j].strip() == "":
    j -= 1
assert rl[j].startswith("| `"), rl[j][:60]
rl.insert(j + 1, f"| `{WP[1]}` | {WP[2]} | {WP[3]} | {USED} |")
rd.write_bytes(nl.join(rl).encode("utf-8"))
for p in (man, rd):
    print(p.name, hashlib.sha256(p.read_bytes()).hexdigest()[:12])
