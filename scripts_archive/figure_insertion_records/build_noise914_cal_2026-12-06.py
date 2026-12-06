"""Main note, Section 5.13: the DHO914S's noise before and after the stock self-calibration, and the alternative
supply (6 Dec 2026).

Step 1 (this script): checks the note's version, then
- names the alternative-supply records and the records after the self-calibration in the paragraph that introduces
  the records ("Records on every range");
- ends the power-bank point with the comparison against the alternative supply (scripts_archive/
  noise914_supply_compare.py) in place of the sentence that drew the conclusion from the power bank alone;
- ends the ripple point with a pointer to the new point;
- adds noise914_cal_bullet_2026-12-06.md as a new point after the ripple point;
and writes ins_noise914_cal_2026-12-06.json for insert_and_renumber_figures.py (step 2), which places the two
figures after Figure 126's caption and renumbers the note's figures (old 127-170 become 129-172).
Paragraphs that change are re-wrapped at 118 characters; inline math, code spans, figure references and a
number with its unit are never split. Bytes in, bytes out (the note has LF line endings).

Usage: python build_noise914_cal_2026-12-06.py <note.md> [--apply]
"""

import hashlib
import json
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = "2dc22081b706"
WIDTH = 118
GLUE = ""

INTRO_OLD = "with the scope on its USB-PD supply, and 1, 50 and 100 mV/div again with a power bank as the supply."
INTRO_NEW = ("with the scope on its USB-PD supply, 1, 50 and 100 mV/div again with a power bank as the supply, 50 mV/div, "
             "100 mV/div and 1 V/div with an alternative supply, and 50 mV/div and 1 V/div once more after the stock "
             "self-calibration.")
PB_OLD = ("The comparison also speaks for the adapter: two supplies of different construction give the same density "
          "wherever the bank adds nothing of its own, so noise coupled from the adapter is probably not a dominant part "
          "of these records, unless both supplies happen to share the same ripple; a bench supply on a modified USB-C "
          "cable would settle it (`Power_supply_noise_test_plan.md`).")
PB_NEW = ("The alternative supply, which the user recorded for this comparison on 50 mV/div, 100 mV/div and 1 V/div, "
          "gives the adapter's density where the power bank does not (band powers over 16 segments of 2.5 ms per "
          "record, ± one standard error, `scripts_archive/noise914_supply_compare.py`). From 1.8 to 100 kHz it lies "
          "+0.39 ± 0.14 dB from the adapter on 50 mV/div, where the power bank adds +12.8 dB, and +0.04 ± 0.19 and "
          "+0.43 ± 0.24 dB on 100 mV/div and 1 V/div; at 10 kHz on 50 mV/div it gives 42.4 against 44.0 nV/√Hz. From "
          "0.1 to 125 MHz it agrees with the adapter to within 0.6 dB on all three ranges, differences that are "
          "significant within the records but of the size by which the converter's own noise differs from one power-up "
          "to the next (on 50 mV/div the noisiest core carries 1.62 times the median core's rms noise in the record "
          "with the alternative supply and 1.45 times with the adapter). Above 125 MHz the band power follows the "
          "cores' lines, whose offsets every power-up moves anew (see the point on the self-calibration below), so it "
          "differs by −0.38 to −1.24 dB, while the floor between the lines agrees to within 0.5 dB. The adapter, the "
          "power bank and the alternative supply thus give the same density wherever the power bank adds nothing of "
          "its own, so noise coupled from the adapter is probably not a dominant part of these records, unless the "
          "supplies share the same ripple; a bench supply on a modified USB-C cable would settle it "
          "(`Power_supply_noise_test_plan.md`).")
RIPPLE_OLD = "Records taken under OOS, which sets up the converter itself, would show whether the stock set-up causes it."
RIPPLE_NEW = RIPPLE_OLD + " The stock self-calibration already rearranges it (next point)."

FIG_ANCHOR = "as a first-order recursion with a delay of 14 conversions would. Script: `scripts_archive/noise914_ripple_figure.py`."
CAP_STRUCT = ("The DHO914S's noise before and after the stock self-calibration (Section 5.13). (a), (b) The density per "
              "full scale on 50 mV/div and 1 V/div, from the adapter records (before) and the records after the "
              "self-calibration, with the lines removed and smoothed over 1 MHz: the peaks move from odd multiples of "
              "about 5.5 MHz to multiples of about 11 MHz and shrink. (c), (d) The correlation $r_j(L)$ of core $j$'s "
              "noise with the noise $L$ samples earlier on 50 mV/div, before and after, with the record high-passed "
              "above 3 MHz and the cores in the slot order of the power-bank record; the columns 104, 112 and 120 hold "
              "each core's own conversions 13, 14 and 15 earlier, the others pair it with the core $L \\bmod 8$ slots "
              "before it. Before, the noisiest core and, more weakly, three others anticorrelate with their own "
              "conversion 14 earlier, and pairs at 115 and 116 samples anticorrelate too; after, the core two slots "
              "after the noisiest one correlates with its own conversion 14 earlier, and pairs at 110 to 113 samples "
              "correlate. Script: `scripts_archive/noise914_cal_figure.py`.")
CAP_STATS = ("Tests of the change after the stock self-calibration (Section 5.13), for every record on 50 mV/div "
             "(circles), 100 mV/div (squares) and 1 V/div (triangles), before (blue) and after (red) the calibration, "
             "against the clock reading minus 08:50, the time since the last power-up if the scope's clock, which "
             "restarts at every power-up, starts at 08:50. (a) The noisiest core's correlation with its own conversion "
             "14 earlier; (b) the ripple's rms from 3 to 600 MHz; (c) the band power from 3 to 600 MHz without lines; "
             "(d) the noisiest core's rms noise relative to the median core's. Error bars, the 95 % intervals of the "
             "batch means of 16 segments per record, mostly smaller than the markers; open grey markers, the "
             "prediction of the warm-up model most favourable to the records after the calibration, fitted to the "
             "eight records before it, with its 95 % prediction interval. Only (a) is precise enough to test a "
             "warm-up, and it rejects it with $p$ = 0.010 and 0.006. Scripts: `scripts_archive/noise914_cal_stats.py`, "
             "`noise914_cal_warmup.py` and `noise914_cal_figure.py`.")


def glue(text):
    """Join with GLUE the spaces that must not become line breaks: inside $...$ and `...`, and in figure references."""
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? @", lambda m: m.group(0).replace(" ", GLUE), text)
    text = text.replace("@ and @", f"@{GLUE}and{GLUE}@")
    # a number stays with its unit, and p with its value
    text = re.sub(r"(?<=\d) (?=(?:mV/div|V/div|mV|kHz|MHz|dBFS/Hz|dBFS|dB|nV/√Hz|µV/√Hz|µV|ms|µs|ns|ps|min|s|%)(?![\w/]))",
                  GLUE, text)
    text = text.replace("$p$ = ", f"$p${GLUE}={GLUE}")
    return text


def wrap(text, first, rest):
    w = textwrap.TextWrapper(width=WIDTH, initial_indent=first, subsequent_indent=rest, break_long_words=False,
                             break_on_hyphens=False)
    return [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]


def paragraph(lines, start):
    """Indices [start, end) of the paragraph that begins at `start` (up to the next blank line)."""
    end = start
    while end < len(lines) and lines[end].strip() != "":
        end += 1
    return start, end


def joined(lines, a, b):
    return " ".join(ln.strip() for ln in lines[a:b])


def find_line(lines, prefix):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit(f"line starting {prefix[:60]!r} found {len(hits)} times")
    return hits[0]


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("note has CRLF line endings; this script expects LF")
    lines = raw.decode("utf-8").split("\n")

    # 1. the introduction of the records
    a, b = paragraph(lines, find_line(lines, "**Records on every range.**"))
    text = joined(lines, a, b)
    if text.count(INTRO_OLD) != 1:
        raise SystemExit("introduction sentence not found once")
    lines[a:b] = wrap(text.replace(INTRO_OLD, INTRO_NEW), "", "")
    print(f"introduction re-wrapped ({b - a} lines before)")

    # 2. the power-bank point: from its first line to the line before the next point
    a = find_line(lines, "- *A power bank adds low-frequency noise at the input*")
    b = a + 1
    while not lines[b].startswith("- *"):
        b += 1
    text = joined(lines, a, b)[2:]
    if text.count(PB_OLD) != 1:
        raise SystemExit("power-bank sentence not found once")
    lines[a:b] = wrap(text.replace(PB_OLD, PB_NEW), "- ", "  ")
    print(f"power-bank point re-wrapped ({b - a} lines before)")

    # 3. the ripple point's second paragraph, and the new point after it
    a, b = paragraph(lines, find_line(lines, "  This is not aliasing."))
    text = joined(lines, a, b)
    if text.count(RIPPLE_OLD) != 1:
        raise SystemExit("ripple sentence not found once")
    new = wrap(text.replace(RIPPLE_OLD, RIPPLE_NEW), "  ", "  ")
    if lines[b] != "" or not lines[b + 1].startswith("So the input path, not the range"):
        raise SystemExit("unexpected text after the ripple point")
    paras = (HERE / "noise914_cal_bullet_2026-12-06.md").read_text(encoding="utf-8").strip().split("\n\n")
    block = []
    for k, p in enumerate(paras):
        block += [""] + wrap(" ".join(p.split("\n")), "- " if k == 0 else "  ", "  ")
    lines[a:b] = new + block
    print(f"ripple paragraph re-wrapped; new point of {len(paras)} paragraphs, {len(block)} lines")

    out = "\n".join(lines)
    for check in ("@n914cal@", "@n914calst@"):
        if check not in out:
            raise SystemExit(f"{check} not cited")
    if out.count(FIG_ANCHOR) != 1:
        raise SystemExit("figure anchor not unique")
    long_lines = [i + 1 for i, ln in enumerate(lines) if len(ln) > WIDTH and not ln.startswith(("*Figure", "!["))
                  and "|" not in ln and ("@n914cal" in ln or "alternative supply" in ln)]
    if long_lines:
        print("lines over the width (a single long token):", long_lines)
    items = [{"anchor": FIG_ANCHOR, "key": "n914cal", "image": "figures/noise914_calibration.png", "caption": CAP_STRUCT},
             {"anchor": FIG_ANCHOR, "key": "n914calst", "image": "figures/noise914_calibration_stats.png",
              "caption": CAP_STATS}]
    for it in items:
        if not (note.parent / it["image"]).exists():
            raise SystemExit(f"missing image {it['image']}")
    (HERE / "ins_noise914_cal_2026-12-06.json").write_text(json.dumps(items, indent=1, ensure_ascii=False),
                                                         encoding="utf-8")
    if "--apply" in sys.argv:
        data = out.encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
