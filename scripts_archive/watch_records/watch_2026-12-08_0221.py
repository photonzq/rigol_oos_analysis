"""Main note: the watch check of 8 Dec 2026, read at 02:21 UTC.

- Section 7.1: the MHO900's samples out of step at 4 GSa/s, traced with mho-dev-79 to mho-dev-83 to the ADC registers
  written again at every setting (issues #491, #248 and #4);
- Section 6.1: rdtsc's pointer to the data sheet's digital sample rate (msg6421241; DHO900 data sheet DSA37101-1110,
  2023-07, p. 23, note [6], checked on the rendered page);
- Section 9: the entry "State of 2026-12-08, read at 02:21 UTC".
Paragraphs that change are re-wrapped at 118 characters (inline math and code spans unsplit). Hash guard; bytes in,
bytes out (LF).

Usage: python watch_2026-12-08_0221.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "d87e69826475"
WIDTH = 118
GLUE = "\x00"

P_MHO = "Pull request #575 proposes the acquisition for dekajoule `main` as a preview"
MHO_OLD = ("`mho-dev-79` (`214e0cf5`) lets every ADC core run its own calibration after the alignment, which the stock start "
           "is assumed to do and OOS never did, opt-in through `/oos/mho-adc-core-cal`; it has not been reported on yet.")
MHO_NEW = (
    "Letting every ADC core run its own calibration after the alignment, opt-in in `mho-dev-79` (`214e0cf5`), changed "
    "nothing. Known patterns then located the fault (`mho-dev-80`, 7 December). The FPGA's own ramp, which takes the "
    "samples' place inside the FPGA, came out in step, all sixteen positions within half a sample of one straight "
    "line, while the ADCs' test pattern 9 came out shifted by whole samples of a core: groups of neighbouring cores of "
    "one ADC sat one to three of their samples apart, and since one core's sample spans 16 samples of the record, that "
    "is 16 to 48 samples, $16/(4\\ \\text{GSa/s}) = 4$ ns to $48/(4\\ \\text{GSa/s}) = 12$ ns; the even and the odd "
    "positions are the two ADCs. The positions therefore go out of step between the ADCs' cores and the FPGA's lanes, "
    "before the point where the ramp enters. Nor were the lanes fixed per start: every new setting drew them anew, "
    "with or without the ADC sync pulse that OOS gave after each setting. Leaving out parts of applying a setting "
    "(`mho-dev-81`) showed on an MHO934 that the lanes stayed only when the ADC registers were not written again; some "
    "registers always read back otherwise than the plan holds, so every setting rewrote them, and the cores came up at "
    "a new phase. `mho-dev-83` (8 December) writes an ADC register only when its value changes, by default "
    "(`/oos/mho-adc-always` restores the old way). On an MHO954 the lanes then stayed the same over six settings and "
    "came out nearly the same at every start, which would let one correction hold for every start. They are still not "
    "in step, since the two ADCs agree but their eight cores do not, and measuring where each of the sixteen positions "
    "sits in time with a real signal is the next step (issues #491, #248 and #4).")

P_LA = "**The logic analyser and the sample rate.**"
LA_END = "(OOS thread msg6420767 to msg6420847, 7 December)."
LA_ADD = (" rdtsc added that the data sheet's footnote on the digital channels' skew gives their sample rate as 625 MSa/s, "
          "a period of 1.6 ns, while one analog channel samples at up to 1.25 GSa/s (msg6421241; DHO900 data sheet "
          "DSA37101-1110, 2023-07, p. 23, note [6]).")

HEAD_PREV = "State of 2026-12-07, read at 16:53 UTC"
ENTRY_HEAD = ("State of 2026-12-08, read at 02:21 UTC (the commits listed with their pull requests; the comments on the MHO "
              "issues read in full):")
ENTRY = [
    (0, "dekajoule `main` was at `6e9e600f` (02:21 UTC), 17 commits after `92f5fdb0`."),
    (1, "*Averaging and statistics:* Average now point-samples a dense record on every route instead of folding it into "
        "min/max pairs (#930); the newest record a batch drew is counted once in the statistics (#948); a new trigger "
        "source chosen in the menu starts the statistics over, as over SCPI (#944); the rows that restart the "
        "statistics are pinned by a test (#936)."),
    (1, "*Display and pipeline:* the batch record and the delivery of a batch (#924 to #927), a scan-out buffer kept "
        "charged until its flip retires it (#932), a stopped capture redrawn in the mode it was taken in (#943), and a "
        "math job that shares the frame instead of copying it (#933)."),
    (1, "*Measurements, DSP and tools:* the Bandwidth page measures on a worker and checks for cancellation in batches "
        "(#940, #941); the fixed-point Lanczos dot products of the interpolation table become kernels, with a portable "
        "version for the DHO (#957); a portable packed-band difference fold (#856); a flicker meter compares the "
        "delivery of pictures between builds without a camera (#938); the boot card report compares modes by "
        "capability (#939)."),
    (1, "Open pull requests load the DMA driver with MSI completion at a cold start (#958) and put threads and the DMA "
        "interrupts on fixed cores by default (#954), switch on Dots Auto and live compression as in the fork's release "
        "(#950), check the kexec install words before the start-up is skipped (#951), and continue the pipeline (#952, "
        "#959, #961, #962)."),
    (0, "`oos-mho` moved to `7af87c9c`, released as `mho-dev-80` to `mho-dev-83` (18:12 to 01:00 UTC). The MHO900's "
        "samples out of step at 4 GSa/s come from the ADC registers written again at every setting, which draws the "
        "lanes between the ADCs' cores and the FPGA anew; `mho-dev-83` writes a register only when its value changes, "
        "and on an MHO954 the lanes then stay over settings and nearly the same at each start, though the cores are not "
        "yet in step (Section 7.1). OOS now runs on that MHO954, installed through the stock update with "
        "`MHO900_OOS_Install.GEL` and `oos-any-model.txt` (#4), and a new MHO934 owner reported `mho-dev-76` working "
        "(#248)."),
    (0, "Open issues and pull requests: 95. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged "
        "at `18d31638`."),
    (0, "The forum, read at about 02:25 UTC: one new post in the OOS thread, reply #244 by rdtsc (msg6421241), on the "
        "data sheet's digital sample rate (Section 6.1). No new post in the hacking thread."),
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


def replace_in(lines, prefix, old, new):
    a, b, text = paragraph(lines, prefix)
    if text.count(old) != 1:
        raise SystemExit(f"found {text.count(old)} times: {old[:60]!r}")
    new_lines = wrap(text.replace(old, new))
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

    a, b, _ = paragraph(lines, HEAD_PREV)  # the previous entry runs to the next blank line or the end
    block = [""] + wrap(ENTRY_HEAD)
    for level, text in ENTRY:
        block += wrap(text, "  " * level + "- ", "  " * level + "  ")
    lines[b:b] = block
    print(f"Section 9: {len(block)} lines after line {b}")

    replace_in(lines, P_MHO, MHO_OLD, MHO_NEW)
    replace_in(lines, P_LA, LA_END, LA_END + LA_ADD)

    print(f"lines: {n0} -> {len(lines)}")
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
