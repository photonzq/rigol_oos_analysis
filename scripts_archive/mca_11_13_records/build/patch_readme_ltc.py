"""One-off: name the Red Pitaya's converter, the LTC2145-14, in the scripts README's rows of the converter comparison.
Writes to <out> only if README.md's SHA-256 starts with the given prefix.

Usage: python patch_readme_ltc.py <README.md> <sha prefix> <out>
"""
import hashlib
import sys
from pathlib import Path

src, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
raw = src.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"README.md changed: {sha[:12]}, expected {prefix}; nothing written")
text = raw.decode("utf-8")
crlf = "\r\n" in text
text = text.replace("\r\n", "\n")


def swap(t, old, new):
    assert t.count(old) == 1, (old[:70], t.count(old))
    return t.replace(old, new)


text = swap(text,
            "AD9235-20 in the DP4 and the AD9238 for reference, from the data sheets' SNR at -0.5 dBFS, against the DHO "
            "and the Red Pitaya;",
            "AD9235-20 in the DP4, the AD9238 for reference and the Red Pitaya's LTC2145-14, from the data sheets' SNR "
            "referred to full scale, against the DHO and the Red Pitaya as measured;")
text = swap(text,
            "its three channel modes, the Red Pitaya, and the converters of the DP4 and DP5 with a bar to each data "
            "sheet's minimum over temperature,",
            "its three channel modes, the Red Pitaya as measured and its LTC2145-14 alone, and the converters of the "
            "DP4 and DP5, with a bar to each data sheet's minimum over temperature,")
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
