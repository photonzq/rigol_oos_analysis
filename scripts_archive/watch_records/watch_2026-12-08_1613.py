"""Main note: the watch check of 8 Dec 2026, read at 16:13 UTC.

- Section 7.1: the end of the MHO900 paragraph rewritten to the state of 8 December (issues #491, #248 and #4): the
  lanes that moved with every setting were the test pattern's counters; the samples' shift at 4 GSa/s is set at
  every start; neither the data lines' delays nor a second alignment end it; the alignment word 0x1020 lines the
  samples up, with words that change from start to start; and the phrase on the step test of 7 December is restored
  to "every record of a start";
- Section 6.1: the logic analyser's cost to the analog rate and two ideas (msg6421463 to msg6421617);
- Section 9: the entry "State of 2026-12-08, read at 16:13 UTC".
Paragraphs that change are re-wrapped at 118 characters (inline math and code spans unsplit). Hash guard; bytes in,
bytes out (LF).

Usage: python watch_2026-12-08_1613.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "b1b700e1a637"
WIDTH = 118
GLUE = "\x00"

P_MHO = "Pull request #575 proposes the acquisition for dekajoule `main` as a preview"
MHO_PAIRS = [
    ("with the same pattern in every record of one setting and another one at the next start,",
     "with the same pattern in every record of a start and another one after every start,"),
    ("Within a start, too, every new setting drew the lanes anew, with or without the ADC sync pulse that OOS gave after "
     "each setting. Leaving out parts of applying a setting (`mho-dev-81`) showed on an MHO934 that the lanes stayed "
     "only when the ADC registers were not written again; some registers always read back otherwise than the plan "
     "holds, so every setting rewrote them, and the cores came up at a new phase. `mho-dev-83` (8 December) writes an "
     "ADC register only when its value changes, by default (`/oos/mho-adc-always` restores the old way). On an MHO954 "
     "the lanes then stayed the same over six settings and came out nearly the same at every start, which would let "
     "one correction hold for every start. They are still not in step, since the two ADCs agree but their eight cores "
     "do not, and measuring where each of the sixteen positions sits in time with a real signal is the next step "
     "(issues #491, #248 and #4).",
     "Within a start the pattern's lanes also changed with every new setting, until `mho-dev-83` (8 December) wrote an "
     "ADC register only when its value changes, by default (`/oos/mho-adc-always` restores the old way). Writing an "
     "ADC's mode register, however, only restarts the pattern's counters, and on a real edge no register write, reset "
     "or sync pulse moved the samples: their shift is set when the board starts and stays until the next start (issue "
     "#4, an MHO954). Choosing every data line's delay at one reference line's window (`mho-dev-85`) did not end it, "
     "and neither did a second alignment after the cores' own calibrations (`mho-dev-86`), which a recording of the "
     "stock start on an MHO934 showed the stock system to make. Restarting only parts of the start (`mho-dev-87`) gave "
     "the first clean edges under OOS, after restarts of OOS's user-interface program and warm restarts, where the "
     "alignment read codes of 0x64 to 0x66 as under the stock system, against 0xa1 and 0xa2 after every full start; "
     "equal codes did not always give a clean edge, though. A sweep of the alignment word 0x1020 then showed its "
     "structure: each ADC's word has two fields, and each of the four fields moves one class of the sixteen positions, "
     "every fourth one, by whole samples, one value from 0 to 3 lining its four positions up. With the words the sweep "
     "found, every record showed one clean edge after a full start, a restart of the program and a warm restart, 60 of "
     "60 records on an MHO934 and on an MHO98. The right words differ from start to start: 0x1010 and 0x1110, 0x1110 "
     "and 0x1010, and 0x1411 and 0x1010 in three starts of the MHO98, and in a full start where OOS had written the "
     "measured 0x1414 and 0x1111, 0x1110 and 0x1011 would have been right. The codes that OOS reads at the start do not "
     "predict them, so the stock system must find them another way (issues #491, #248 and #4, 8 December); whether "
     "the scope can find them by itself, from the ADCs' test patterns, is the next step."),
]

P_LA = "**The logic analyser and the sample rate.**"
LA_END = "DSA37101-1110, 2023-07, p. 23, note [6])."
LA_ADD = (" ebastler then pointed out what the data sheet does not say: with the digital channels on, the total analog "
          "sample rate also drops from 1.25 GSa/s to 625 MSa/s, so that with three or four analog channels a channel "
          "gets $625\\ \\text{MSa/s}/4 = 156$ MSa/s, as Howard Long reported three years earlier (msg6421509, citing "
          "msg5119131 and msg5120976 of the DHO800 teardown thread). rdtsc suggested sending the digital channels as "
          "changes only, which would cut their bandwidth for all but the busiest captures (msg6421617), and W4R wrote "
          "that he is about to look at the logic analyser in his own fork (msg6421463).")

HEAD_PREV = "State of 2026-12-08, read at 02:21 UTC"
ENTRY_HEAD = ("State of 2026-12-08, read at 16:13 UTC (the commits listed with their pull requests; the comments on the MHO "
              "issues read in full):")
ENTRY = [
    (0, "dekajoule `main` was at `db5622cb` (14:54 UTC), 34 commits after `6e9e600f`."),
    (1, "*Defaults and start:* Dots Auto and live compression are on by default, as in the fork's release (#950); "
        "threads and the DMA interrupts sit on fixed cores by default (#954); a cold start can load the DMA driver with "
        "MSI completion, opt-in through `xdma.msi = on`, with polling as the default and after a start by kexec (#958; "
        "the MSI start not yet tested on a unit); the kexec install words are checked before the start-up is skipped "
        "(#951)."),
    (1, "*Card and update safety:* the host tools require complete writes of the boot selector (#837), an incomplete "
        "read of the data area writes nothing (#975), and a test covers the raw-write protection at the data boundary "
        "(#888); the host scripts hash with whatever tool a computer has (#903)."),
    (1, "*Other:* WPA3-only wireless networks (#902); the eye diagram keeps its results when an input is missing "
        "(#946); a Bandwidth fact of a long record waits for its fold, and page source changes keep pending folds "
        "(#942, #989); tests pin the stock batch's link budget (#985), retained DMA reads (#842), the drawing of Dots, "
        "lines and zoom from native codes (#935, #945, #947, #953, #956, #977 to #979, #992, #994, #997), roll "
        "snapshots (#995), identity across RUN and SINGLE (#996) and hostile HiSLIP input (#885); a document quantifies "
        "the drawing's costs (#886)."),
    (1, "Open pull requests continue the pipeline that draws and measures from a frame's codes (#952, #959, #961 to "
        "#965, #968, #970, #971, #973, #980, #981) and give the trigger one near rule (#963, #990); follow-up issues "
        "#1003 to #1009 hold their review points."),
    (0, "`oos-mho` moved to `a2cd3ba5`, released as `mho-dev-84` to `mho-dev-87` (03:07 to 14:42 UTC). The lanes of the "
        "ADCs' test pattern that changed with every setting were the pattern's own counters, restarted by the ADC's mode "
        "register; the samples' shift at 4 GSa/s is set at every start and moved by no register write. A sweep of the "
        "ADCs' alignment word found words that give one clean edge in every record after full, program and warm "
        "restarts on an MHO934 and an MHO98, but the right words change from start to start and the codes OOS reads do "
        "not predict them (Section 7.1). On the MHO954, OOS's 0 V for generator 1 lies 2.1 V low, because that unit's "
        "generator takes its offset word on another scale: the stock system leaves 0x3fff3fff, where the MHO98 used "
        "0x047e1000 (#4)."),
    (0, "Open issues and pull requests: 105. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged "
        "at `18d31638`."),
    (0, "The forum, read at about 16:15 UTC: three new posts in the OOS thread, replies #245 to #247 (msg6421463 to "
        "msg6421617), on the logic analyser: W4R is about to look at it in his own fork, ebastler adds that the digital "
        "channels also halve the analog rate, and rdtsc suggests sending the digital channels as changes only "
        "(Section 6.1). No new post in the hacking thread."),
]

UNITS = r"MiB|GiB|MB|GB|GSa/s|MSa/s|Mbit/s|bytes|kHz|MHz|dB|ms|µs/div|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? \d", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)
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


def replace_in(lines, prefix, pairs):
    a, b, text = paragraph(lines, prefix)
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"found {text.count(old)} times: {old[:60]!r}")
        text = text.replace(old, new)
    new_lines = wrap(text)
    lines[a:b] = new_lines
    print(f"{prefix.strip()[:44]!r}: {b - a} -> {len(new_lines)} lines")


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

    replace_in(lines, P_MHO, MHO_PAIRS)
    replace_in(lines, P_LA, [(LA_END, LA_END + LA_ADD)])

    print(f"lines: {n0} -> {len(lines)}")
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
