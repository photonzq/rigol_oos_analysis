"""Main note, Section 5.16: the partition sizes are Rigol's table, kept by OOS's choice, and the bounds of an OOS
image (7 Dec 2026).

Adds two paragraphs after the paragraph "Such a copy has three limits." and one choice to the closing paragraph:
- the 64 MiB of recovery and the 112 MiB of backup are stock partitions; OOS never writes the table and checks its
  entries for parm, misc, boot, recovery and backup before every card write (docs/boot.md, docs/update.md, issues
  #288 and #324); growing a middle partition moves the stock system's data, room taken from the end does not;
- the loader's windows (kernel at most 0x3780000 bytes = 55.5 MiB, ramdisk and device tree below 48 MiB), the 64 MiB
  rollback slot, the 70 MiB web upload, the 90 MiB staged kexec ceiling, and the v0.2.3 image at 70 % of recovery
  (numbers from scripts_archive/card_sharing_numbers.py).
Paragraphs are wrapped at 118 characters. Hash guard; bytes in, bytes out (LF).

Usage: python partition_sizes_2026-12-07.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "4fa5000737cd"
WIDTH = 118
GLUE = "\x00"

AFTER = "Such a copy has three limits."
NEW_PARAS = [
    "**The sizes on the card are Rigol's partition table, which OOS keeps by choice.** The 64 MiB of `recovery` and the "
    "112 MiB of `backup` are partitions of the stock table, not limits of the card. OOS stays inside them because it "
    "never writes the table: the table stays as it is, no update changes it, and every OOS tool that writes the card "
    "first checks the table's entries for `parm`, `misc`, `boot`, `recovery` and `backup` (`docs/boot.md`, "
    "\"Consequences for OOS\"; `docs/update.md`, \"Not covered\"; issues #288 and #324). The developer assumes, without "
    "a test on hardware, that U-Boot checks a CRC over the first 942 bytes of the table's copy and drops into Rockusb "
    "when the table has changed (`docs/boot.md`). Growing `recovery` or `backup` would shift every partition behind "
    "it, among them `system`, `rigol` with the calibration and `userdata`, so it would move the stock system's data, "
    "the opposite of what the coexistence is for. Room taken from the end of the card moves nothing. `userdata` runs "
    "to the end and holds about 1.4 GB, the project's `tools/sdcard-clone.sh fit` already shrinks its ext4 file "
    "system on a computer for smaller cards (`docs/sdcard-backup.md`), and a new partition behind it would leave "
    "every entry that OOS checks unchanged. That still rewrites the table, all its copies and the CRC if the loader "
    "checks one; it belongs on a computer, after a backup of the whole card, and should be tried once on a spare "
    "card.",
    "For a larger OOS image, `recovery` is not the only bound. The stock loader places the kernel at 0x00280000 in a "
    "window that ends at 0x00200000 + 0x3800000 = 0x3A00000, which leaves at most 0x3A00000 − 0x280000 = 0x3780000 "
    "bytes, 55.5 MiB, for the kernel, and it takes the ramdisk and the device tree only when together they stay below "
    "0x3000000 bytes, 48 MiB (`docs/boot.md`, \"Image format the stock loader accepts in `recovery`\"); OOS never "
    "replaces the loader (`docs/update.md`, \"Not covered\"). The rollback slot holds 64 MiB as well, the web page "
    "takes at most 70 MiB per upload, and the staged kexec handoff refuses payloads above 90 MiB, a guard set by the "
    "watchdog's margin (`docs/update.md`, \"Web upload limits\" and \"Kexec payload and watchdog margin\"). The v0.2.3 "
    "image fills 70 % of `recovery`, 47.0 of 67.1 MB, which leaves 19.2 MiB "
    "(`scripts_archive/card_sharing_numbers.py`). Past the loader's windows the usual way out is a small first stage "
    "that the loader takes and that mounts a larger root file system from the card after the start, for instance "
    "from a partition at the end of the card.",
]
P_CHOICES = "The choices this leaves open for our fork are"
OLD_CH = "whether the removal also clears `backup`;"
NEW_CH = ("whether the removal also clears `backup`; whether the fork takes room at the end of the card by shrinking "
          "`userdata`;")

UNITS = r"MiB|GiB|MB|GB|Mbit/s|bytes|kHz|MHz|dB|ms|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)
    text = re.sub(r"0x[0-9A-Fa-f]+ [+−=] 0x[0-9A-Fa-f]+", lambda m: m.group(0).replace(" ", GLUE), text)
    text = text.replace(" §", GLUE + "§")
    return text


def wrap(text):
    w = textwrap.TextWrapper(width=WIDTH, break_long_words=False, break_on_hyphens=False)
    out = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    bad = [ln for ln in out[1:] if re.match(r"(?:[-+*>#|−=]|\d+[.)])(?:\s|$)", ln)]
    if bad:
        raise SystemExit(f"a wrapped line would start a list, quote or heading: {bad[0][:60]!r}")
    return out


def paragraph(lines, prefix):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit(f"line starting {prefix[:60]!r} found {len(hits)} times")
    a = b = hits[0]
    while lines[b].strip():
        b += 1
    return a, b, " ".join(ln.strip() for ln in lines[a:b])


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("note has CRLF line endings; this script expects LF")
    lines = raw.decode("utf-8").split("\n")

    a, b, text = paragraph(lines, P_CHOICES)
    if text.count(OLD_CH) != 1:
        raise SystemExit("choice sentence not found once")
    new = wrap(text.replace(OLD_CH, NEW_CH))
    lines[a:b] = new
    print(f"choices: {b - a} -> {len(new)} lines")

    a, b, _ = paragraph(lines, AFTER)
    block = []
    for p in NEW_PARAS:
        block += [""] + wrap(p)
    lines[b:b] = block
    print(f"{len(NEW_PARAS)} paragraphs, {len(block)} lines, after line {b}")

    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
