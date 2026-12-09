"""Main note: the watch check of 9 Dec 2026, read at 06:49 UTC (a quiet one: Section 9 only).

Writes the entry "State of 2026-12-09, read at 06:49 UTC" after the previous one. Wrapped at 118 characters (code
spans unsplit). Hash guard; bytes in, bytes out (LF).

Usage: python watch_2026-12-09_0649.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "b9ed877774bd"
WIDTH = 118
GLUE = "\x00"

HEAD_PREV = "State of 2026-12-08, read at 23:54 UTC"
ENTRY_HEAD = "State of 2026-12-09, read at 06:49 UTC (the commits listed with their pull requests):"
ENTRY = [
    (0, "dekajoule `main` was at `89c89e64` (06:44 UTC), 11 commits after `76420a9e`."),
    (1, "*Acquisition and drawing:* an opt-in `acq.play_window` lets a window under the FPGA's compression play its own "
        "points (#1030); the drawers fold and clear only the rows that a batch, a sparse frame or a record frame drew "
        "(#1027, #1045); the `PICTures?` query answers the records per picture at minimum persistence (#1036); "
        "`:MEASure:ITEM?` releases a held pair record only with a value of the current settings (#1037)."),
    (1, "*Update:* the documentation now says how the boot selection ends after a kexec install that stopped before "
        "arming: an ordinary start's reconciliation keeps the one-shot disarm, a confirmed start selects OOS again only "
        "in persist mode, and the rollback of an incomplete write selects stock before it writes and OOS after the "
        "verified read-back (#1034; documentation and host tests only)."),
    (1, "*Other:* the gate's wording for co-maintainers (#1039, #1041) and test fixes (#1035, #1042, #1047)."),
    (1, "Open pull requests finish on the next start a first format of `/oos` that a power loss cut (#1048), make the "
        "played window the default (#1043), and let a batch that plays only its crop compress where the raw read keeps "
        "pace (#1044)."),
    (0, "`oos-mho` stayed at `bf3b05c4` (`mho-dev-95`), with no new comment on the MHO issues."),
    (0, "Open issues and pull requests: 98. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged "
        "at `18d31638`."),
    (0, "The forum, read at about 06:50 UTC: no new post in either thread."),
]


def glue(text):
    return re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)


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
