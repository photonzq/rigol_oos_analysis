"""Main note, Section 5.16: where a copy of the rescue set could live on the card (7 Dec 2026).

The note said that the card has "no room of OOS's own" for the stock recovery, which read as if the card had no room
at all. The card is 32 GB on the documented unit, but almost all of it belongs to the stock system; the stock /data
holds about 1.4 GB of its 26.8 GiB (docs/sdcard-backup.md, "A smaller second card"; docs/boot.md, "Card layout"), the
ADB route already keeps the rescue set in /data/local/tmp/OOS-rescue (docs/install-usb.md section 1, "Over ADB"), and
OOS already mounts and reads a stock ext4 partition, rigol (docs/boot.md, rcS step 5, oos-mount-rigol).

- the paragraph "The warning before the removal ..." ends after the warning; its last sentence becomes a paragraph of
  its own on a copy in the stock /data (written by the stock-side install script, read by OOS read-only) and on a
  compressed copy in /oos;
- the closing paragraph of open choices gains the copy in /data.
Paragraphs that change are re-wrapped at 118 characters. Hash guard; bytes in, bytes out (LF).

Usage: python rescue_copy_on_card_2026-12-07.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "bc0c5bad755a"
WIDTH = 118
GLUE = "\x00"

P_WARN = "The warning before the removal can name exactly what goes, since the card map is known:"
OLD = ("The rescue set has to come from the stick or a computer: `recovery.bin` holds the whole 64 MiB partition, four "
       "times the 16 MiB of `/oos`, so the card has no room of OOS's own for it unless the stock image inside, whose "
       "length its `KRNL` header gives, is far shorter; that length has not been read.")
NEW_PARAS = [
    "The removal needs the rescue set, which today lives on the stick or a computer, but a copy on the card is "
    "possible. The card is large, 32 GB on the documented unit, but almost all of it belongs to the stock system. OOS "
    "keeps to `recovery` and the 112 MiB of `backup`, whose three parts are taken, and `recovery.bin`, a copy of the "
    "whole 64 MiB partition, is four times the 16 MiB of `/oos`. The stock `/data` (`userdata`), on the other hand, "
    "holds about 1.4 GB of its 26.8 GiB on a stock card (`docs/sdcard-backup.md`, \"A smaller second card\"; "
    "`docs/boot.md`, \"Card layout\"), and the stick install already runs as root inside the stock system that owns "
    "it. The fork's install script could therefore leave a second copy of the rescue set in a folder of `/data`, as "
    "the ADB route already does with `/data/local/tmp/OOS-rescue`, 132 MiB (`docs/install-usb.md` §1, \"Over ADB\"). "
    "The removal would read it there: from the stock system directly, and from OOS through a read-only mount of "
    "`userdata`, just as OOS mounts the stock `rigol` partition at every start and only reads it (`docs/boot.md`, "
    "rcS step 5, `oos-mount-rigol`), so that OOS still writes nothing of the stock system's. That `userdata` is not "
    "encrypted as a whole partition follows from `tools/sdcard-clone.sh fit`, which checks and shrinks it on a "
    "computer as an ordinary ext4 file system (`docs/sdcard-backup.md`).",
    "Such a copy has three limits. It shares the card's fate, so the copy on the stick or a computer stays the one to "
    "keep. A reset of the stock system that wipes `/data` would take it along; whether Rigol's reset does so is not "
    "documented. And it adds a folder of the stock system's `/data` to what the install writes, which "
    "`docs/install-usb.md` §2 keeps to four bytes of `boot`, `recovery` and the first 32 MiB of `backup` today. A "
    "compressed copy in `/oos` is the other way: the stock image inside `recovery.bin` is `KRNL`, a 32-bit length and "
    "the gzip ramdisk, and that length, which has not been read, decides whether the copy fits beside the rest of "
    "`/oos`.",
]
P_CHOICES = "The choices this leaves open for our fork are"
OLD_CH = "whether the removal also clears `backup`;"
NEW_CH = ("whether the install leaves a second copy of the rescue set in the stock `/data`; whether the removal also "
          "clears `backup`;")

UNITS = r"MiB|GiB|MB|GB|Mbit/s|bytes|kHz|MHz|dB|ms|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)
    text = text.replace(" §", GLUE + "§")
    return text


def wrap(text):
    w = textwrap.TextWrapper(width=WIDTH, break_long_words=False, break_on_hyphens=False)
    out = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    bad = [ln for ln in out[1:] if re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln)]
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

    # the open choices first (it lies after the warning, so the warning's indices stay valid)
    a, b, text = paragraph(lines, P_CHOICES)
    if text.count(OLD_CH) != 1:
        raise SystemExit("choice sentence not found once")
    new = wrap(text.replace(OLD_CH, NEW_CH))
    lines[a:b] = new
    print(f"choices: {b - a} -> {len(new)} lines")

    a, b, text = paragraph(lines, P_WARN)
    if not text.endswith(OLD):
        raise SystemExit("the warning paragraph does not end with the rescue-set sentence")
    block = wrap(text[: -len(OLD)].rstrip())
    for p in NEW_PARAS:
        block += [""] + wrap(p)
    lines[a:b] = block
    print(f"warning paragraph: {b - a} -> {len(block)} lines (with two new paragraphs)")

    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
