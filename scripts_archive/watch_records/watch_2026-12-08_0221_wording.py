"""Main note, Section 7.1: two phrases of the MHO900 paragraph made consistent after the check of 8 Dec 2026, 02:21 UTC.

The step test of 7 December kept one setting per start, so its pattern held "in every record of one setting"; the
lane test of the evening found that every new setting draws the lanes anew within a start as well. Re-wraps the
paragraph at 118 characters (inline math and code spans unsplit). Hash guard; bytes in, bytes out (LF).

Usage: python watch_2026-12-08_0221_wording.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "dfadca8d59f5"
WIDTH = 118
GLUE = "\x00"
P_MHO = "Pull request #575 proposes the acquisition for dekajoule `main` as a preview"
PAIRS = [
    ("with the same pattern in every record of a start and another one after every start, with or without the "
     "alignment,",
     "with the same pattern in every record of one setting and another one at the next start, with or without the "
     "alignment,"),
    ("Nor were the lanes fixed per start: every new setting drew them anew, with or without the ADC sync pulse that OOS "
     "gave after each setting.",
     "Within a start, too, every new setting drew the lanes anew, with or without the ADC sync pulse that OOS gave after "
     "each setting."),
]
UNITS = r"MiB|GiB|MB|GB|GSa/s|MSa/s|Mbit/s|bytes|kHz|MHz|dB|ms|µs/div|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? \d", lambda m: m.group(0).replace(" ", GLUE), text)
    return re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    lines = raw.decode("utf-8").split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(P_MHO)]
    if len(hits) != 1:
        raise SystemExit("paragraph not found once")
    a = b = hits[0]
    while lines[b].strip():
        b += 1
    text = " ".join(ln.strip() for ln in lines[a:b])
    for old, new in PAIRS:
        if text.count(old) != 1:
            raise SystemExit(f"found {text.count(old)} times: {old[:60]!r}")
        text = text.replace(old, new)
    w = textwrap.TextWrapper(width=WIDTH, break_long_words=False, break_on_hyphens=False)
    new_lines = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    if any(re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln) for ln in new_lines[1:]):
        raise SystemExit("a wrapped line would start a list, quote or heading")
    lines[a:b] = new_lines
    print(f"paragraph: {b - a} -> {len(new_lines)} lines")
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
