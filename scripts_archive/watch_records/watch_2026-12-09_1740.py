"""Main note: the watch check of 9 Dec 2026, read at 17:40 UTC (a quiet one: Section 9 only).

Writes the entry "State of 2026-12-09, read at 17:40 UTC" after the previous one. Wrapped at 118 characters (code
spans unsplit). Hash guard; bytes in, bytes out (LF).

Usage: python watch_2026-12-09_1740.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "3a65db7984fd"
WIDTH = 118
GLUE = "\x00"

HEAD_PREV = "State of 2026-12-09, read at 06:49 UTC"
ENTRY_HEAD = ("State of 2026-12-09, read at 17:40 UTC (the commits listed with their pull requests; the comments on the MHO "
              "issues read in full):")
ENTRY = [
    (0, "dekajoule `main` was at `e7d15ef6` (16:19 UTC), 7 commits after `89c89e64`: the Bus view counts each observed "
        "capture once (#821), MCP screenshots follow the submitted panel frame, with the sender waiting at most 5 s for "
        "its pixels (#852, #1056), `PICTures?` counts the pictures on time apart from the late ones (#1052), and "
        "corrections and tests (#1046, #1049, #1050)."),
    (1, "Open pull requests: a failed late save of the update state keeps the verified `recovery`, to be settled by the "
        "reconciliation (#1063, replacing #1053); host logic for a trial of the card's SDR104 mode, not yet wired "
        "(#1061); Peak batches capped at 48 records (#1055); device-bench records the pipeline's counters, the link "
        "payload and the blind time (#1058); the sparse Lanczos grid's inner points as a NEON kernel on the DHO (#1064); "
        "and tests (#1060, #1062, #1065 to #1067)."),
    (0, "`oos-mho` stayed at `bf3b05c4` (`mho-dev-95`). On the MHO954 (#4) the maintainer explained that OOS caps both "
        "generators at 10 MHz only as a placeholder, where the stock options reach 50 MHz for generator 1 and 100 MHz for "
        "generator 2: the DDS steps through its 16384-sample table at 250 MHz and clamps every value at 125 MHz, and "
        "`/oos/limits.conf` raises the caps by hand; measurements of each shape up to 100 MHz are to set the limits per "
        "shape and generator."),
    (0, "Open issues and pull requests: 107. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged "
        "at `18d31638`, where pull request #210 (lint and review rules for idiomatic Rust) was updated."),
    (0, "The forum, read at about 17:40 UTC: no new post in either thread."),
]
UNITS = r"MiB|GiB|MB|GB|GSa/s|MSa/s|kHz|MHz|ms|µs|ns|s|%"


def glue(text):
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    return re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)


def wrap(text, first="", rest=""):
    w = textwrap.TextWrapper(width=WIDTH, initial_indent=first, subsequent_indent=rest, break_long_words=False,
                             break_on_hyphens=False)
    out = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    bad = [ln for ln in out[1:] if re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln.lstrip())]
    if bad:
        raise SystemExit(f"a wrapped line would start a list, quote or heading: {bad[0][:60]!r}")
    return out


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("note has CRLF line endings; this script expects LF")
    lines = raw.decode("utf-8").split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(HEAD_PREV)]
    if len(hits) != 1:
        raise SystemExit("previous entry not found once")
    b = hits[0]
    while b < len(lines) and lines[b].strip():
        b += 1
    block = [""] + wrap(ENTRY_HEAD)
    for level, text in ENTRY:
        block += wrap(text, "  " * level + "- ", "  " * level + "  ")
    lines[b:b] = block
    print(f"Section 9: {len(block)} lines after line {b}")
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
