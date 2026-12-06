"""Explain in the main note's Section 2.2 why S2084's DHO814-to-DHO924 conversion used three memory chips (28 Nov 2026).

Run from the folder that holds OOS_lockin_watch.md:
    python dho900_memory_chips_2026-11-28.py <expected first 12 hex digits of the main note's SHA-256>
The note is changed only when its hash matches and the replaced lines occur exactly once. The new text is wrapped at
the note's line width (118 characters). The note uses LF. Prints the new hash and the new lines.
"""
import hashlib
import sys
import textwrap

sys.stdout.reconfigure(encoding="utf-8")
expect = sys.argv[1]
MAIN = "OOS_lockin_watch.md"

with open(MAIN, "rb") as fh:
    data = fh.read()
old_sha = hashlib.sha256(data).hexdigest()[:12]
if old_sha != expect:
    sys.exit(f"main note hash {old_sha} differs from {expect}; nothing changed")
text = data.decode("utf-8")

old_block = "\n".join([
    "26 March 2024); the DHO800's own sample-memory chip is a GigaDevice DDR3L on the FPGA fabric (msg5480500). By their",
    "data sheets the TP1282, rated to 36 V, suits the logic analyser's ±15 V thresholds and the 3 A MPM3630 the added",
    "memory's supply; that reading of their roles is not traced. Whether the DHO800's analog path matches the DHO900's at",
    "250 MHz is not settled either: OOS has not measured it, and AndyBig's frequency responses of several models from 10 to",
    "600 MHz (msg5765675) sit behind the forum's login.",
])
new_para = (
    "26 March 2024). The DHO800's own sample-memory chip is a GigaDevice DDR3L on the FPGA fabric (msg5480500), and a "
    "DHO900 carries three DDR3L chips in all, one there and two on the processor side (empeka's DHO914 has three "
    "K4B4G1646E, msg5332838). Three chips for two empty sites suggests that S2084 also replaced the GigaDevice chip, so "
    "that \"all three\" match; the post does not say so outright. By their data sheets the TP1282, rated to 36 V, suits "
    "the logic analyser's ±15 V thresholds and the 3 A MPM3630 the added memory's supply; that reading of their roles is "
    "not traced. Whether the DHO800's analog path matches the DHO900's at 250 MHz is not settled either: OOS has not "
    "measured it, and AndyBig's frequency responses of several models from 10 to 600 MHz (msg5765675) sit behind the "
    "forum's login."
)
new_block = "\n".join(textwrap.wrap(new_para, width=118, break_long_words=False, break_on_hyphens=False))

assert text.count(old_block) == 1, "old block not found exactly once"
text = text.replace(old_block, new_block)
out = text.encode("utf-8")
with open(MAIN, "wb") as fh:
    fh.write(out)
print(MAIN, old_sha, "->", hashlib.sha256(out).hexdigest()[:12])
print(new_block)
