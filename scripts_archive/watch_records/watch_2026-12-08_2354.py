"""Main note: the watch check of 8 Dec 2026, read at 23:54 UTC.

- Section 7.1: the MHO900's alignment words found from the ADCs' test pattern at every start, by default since
  mho-dev-95, with the clean edge on two MHO934s and an MHO954 (issues #491, #248 and #4); the long paragraph is
  split where the search for the cause begins;
- Section 6.3: fumingcaps (ichnograph) a core maintainer of OOS (msg6421967; #1021);
- Section 9: the entry "State of 2026-12-08, read at 23:54 UTC".
Paragraphs that change are re-wrapped at 118 characters (inline math and code spans unsplit). Hash guard; bytes in,
bytes out (LF).

Usage: python watch_2026-12-08_2354.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "9bd205542bb0"
WIDTH = 118
GLUE = "\x00"

P_MHO = "Pull request #575 proposes the acquisition for dekajoule `main` as a preview"
MHO_OLD = ("The codes that OOS reads at the start do not predict them, so the stock system must find them another way "
           "(issues #491, #248 and #4, 8 December); whether the scope can find them by itself, from the ADCs' test "
           "patterns, is the next step.")
MHO_NEW = (
    "The codes that OOS reads at the start do not predict them, so the stock system must find them another way. The "
    "ADCs' test pattern 9 tells them apart: with the right words it showed the same lanes after every kind of restart, "
    "with every measured word other lanes, so a tool on a computer found the words from the pattern alone and got the "
    "clean edge in all 60 records, on an MHO98 and on an MHO934. Inside the scope the search first failed, because the "
    "pattern's counters start anew at every switch; it works when the scope waits after a setting, switches the pattern "
    "on and then pulses the ADC sync, which starts both ADCs' pattern counters in step. `mho-dev-95` (8 December, "
    "`02140c69`) searches the alignment words this way at every start of the acquisition, about two seconds before the "
    "first frame, by default. On two MHO934s and an MHO954 the step was one clean edge in all 40 records of two starts "
    "each, against 7 to 11 crossings without the search, and an owner's screenshot shows a clean edge at 4 GSa/s "
    "(issues #491, #248 and #4).")
SPLIT_AT = "Letting every ADC core run its own calibration after the alignment"

P_FORK = "**The yottabyte fork's author is merging back.**"
FORK_END = "opened most of upstream's new pull requests."
FORK_ADD = (" On 8 December the maintainer announced fumingcaps, ichnograph on GitHub, as a core maintainer of OOS, who can "
            "review, triage and merge pull requests directly and helps decide the CI, the gates and how the project "
            "works (OOS thread msg6421967); the repository's gate learnt co-maintainers the same evening (#1021).")

HEAD_PREV = "State of 2026-12-08, read at 16:13 UTC"
ENTRY_HEAD = ("State of 2026-12-08, read at 23:54 UTC (the commits listed with their pull requests; the comments on the MHO "
              "issues read in full):")
ENTRY = [
    (0, "dekajoule `main` was at `76420a9e` (23:50 UTC), 30 commits after `db5622cb`."),
    (1, "*Drawing and measuring from the codes:* the workers draw every channel of a frame in one walk over its codes, "
        "Dots and dense zoom pictures too, a batch into one picture in bands, and a frame drawn from its codes is "
        "measured from them (#952, #959, #961, #965, #970, #971, #973, #980, #981, #1010); measured on a unit, #973 and "
        "#980 cost 3 to 6 % at one channel and 3 to 4 % at four channels, at 1 µs/div (#1018). The software Average folds "
        "a deep frame from its read-out words (#962), a stopped replay is tied to its view (#968), the statistics count "
        "in the epoch their batch was fed in (#964, #966, #1014), and an edge trigger read at the full rate searches "
        "near the hardware's point only (#963, #990)."),
    (1, "*Acquisition:* a record with large raw frames uses the FPGA's compression from k = 7 instead of 12; on a "
        "DHO924S at four channels and 10 µs/div the fork's release reached 887 records a second that way, against 478 "
        "raw in this tree (#1024; not run on a unit). The ADC core correction can work in place on one lane of an "
        "interleaved record, a mechanism that no caller uses yet (#976, ichnograph). A batch's readings carry its stamp "
        "(#969)."),
    (1, "*Other:* restarts restore the earlier minimum clocks of the CPU and the GPU (#877); `:MEASure:ITEM?` answers "
        "from a capture of the current settings (#1026); a trace's lines are rounded once a column (#1031); tests of the "
        "card's write and identity limits (#1028) and of hostile HiSLIP input (#1029); the gate lets a co-maintainer "
        "pass the owner's check for their own pull requests and with their approval (#1021)."),
    (1, "Open: the boot selection after a kexec reconciliation documented (#1034), an opt-in `acq.play_window` that "
        "plays a compressed batch's screen instead of its whole record (#1030), and more pipeline steps (#1016, #1022, "
        "#1027). New issue: the modulation of the MHO900's generator does nothing under OOS (#1019)."),
    (0, "`oos-mho` moved to `bf3b05c4`, released as `mho-dev-88` to `mho-dev-95` (the last at 19:32 UTC). The burst of "
        "samples on fast edges at 4 GSa/s is fixed: `mho-dev-95` finds the ADCs' alignment words from their test "
        "pattern at every start, by default, and gave one clean edge in every record on two MHO934s and an MHO954 "
        "(Section 7.1)."),
    (0, "Open issues and pull requests: 99. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged "
        "at `18d31638`."),
    (0, "The forum, read at about 23:55 UTC: two new posts in the OOS thread. The maintainer announced fumingcaps "
        "(ichnograph on GitHub) as a core maintainer of OOS (reply #248, msg6421967; Section 6.3), and Forever Candle "
        "bought a DHO804 and an MHO934 for 1200 US dollars, delivered to the UK, to try OOS on them (reply #249, "
        "msg6422017). No new post in the hacking thread."),
]

UNITS = r"MiB|GiB|MB|GB|GSa/s|MSa/s|Mbit/s|bytes|kHz|MHz|dB|ms|µs/div|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? \d", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)
    text = text.replace("k = ", "k" + GLUE + "=" + GLUE)
    return text


def wrap(text, first="", rest=""):
    w = textwrap.TextWrapper(width=WIDTH, initial_indent=first, subsequent_indent=rest, break_long_words=False,
                             break_on_hyphens=False)
    out = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    bad = [ln for ln in out[1:] if re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln.lstrip())]
    if bad:
        raise SystemExit(f"a wrapped line would start a list, quote or heading: {bad[0][:60]!r}")
    return out


def paragraph(lines, prefix):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit(f"line starting {prefix[:60]!r} found {len(hits)} times")
    a = b = hits[0]
    while b < len(lines) and lines[b].strip():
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
    n0 = len(lines)

    a, b, _ = paragraph(lines, HEAD_PREV)
    block = [""] + wrap(ENTRY_HEAD)
    for level, text in ENTRY:
        block += wrap(text, "  " * level + "- ", "  " * level + "  ")
    lines[b:b] = block
    print(f"Section 9: {len(block)} lines after line {b}")

    a, b, text = paragraph(lines, P_MHO)
    if text.count(MHO_OLD) != 1 or text.count(SPLIT_AT) != 1:
        raise SystemExit("MHO paragraph: sentence or split point not found once")
    text = text.replace(MHO_OLD, MHO_NEW)
    first, second = text.split(" " + SPLIT_AT, 1)
    new = wrap(first) + [""] + wrap(SPLIT_AT + second)
    lines[a:b] = new
    print(f"Section 7.1: {b - a} -> {len(new)} lines, in two paragraphs")

    a, b, text = paragraph(lines, P_FORK)
    if not text.endswith(FORK_END):
        raise SystemExit("unexpected end of the paragraph on the yottabyte fork")
    new = wrap(text + FORK_ADD)
    lines[a:b] = new
    print(f"Section 6.3: {b - a} -> {len(new)} lines")

    print(f"lines: {n0} -> {len(lines)}")
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
