"""Build the find/replace list that brings Own_images_organisation_plan.md up to the MCA plan's settled figures of
2026-11-27 (MCA plan ded0072219f0, mca_budget.py b1be59faa312): the pulse snapshot in place of the basic preview,
the design points M1 and M5 with and without the clip monitor and the clipped-pulse detection, the flags that the MCA
plan now defines, and its autorange, which OOS runs on request.

Usage: python build_org_mca_numbers.py <Own_images_organisation_plan.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
NB = "⁠"
KEEP = (r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)"
        r"|\d[\d.,]*(?:–\d[\d.,]*)? (?:%|(?:MiB/s|MB/s|BRAM36|LUTs|µs|ns|MHz)\b)|\d[\d,]* × \d[\d,]*(?: bit)?)")
WHY = "the MCA plan's settled figures (pulse snapshot; M1, M5; flags; autorange), lock-in session 2026-11-27"


def wrap(text, first="", rest=""):
    protected = re.sub(KEEP, lambda m: m.group(0).replace(" ", NB), text)
    lines = [ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=117, initial_indent=first,
                                                          subsequent_indent=rest, break_on_hyphens=False,
                                                          break_long_words=False)]
    for ln in lines:
        assert len(ln) <= 117, (len(ln), ln)
    return "\n".join(lines)


def fx(fid, find, replace):
    assert note.count(find) == 1, (fid, note.count(find), find[:60])
    return {"id": fid, "find": find, "replace": replace, "why": WHY}


def item(start_text):
    """The whole list item (from its '- ' line to the line before the next item or blank line) that contains text."""
    i = note.index(start_text)
    s = note.rindex("\n- ", 0, i) + 1
    e = min(j for j in (note.find("\n- ", i), note.find("\n\n", i)) if j >= 0) + 1
    return note[s:e]


def para_from(fid, f, r):
    first = note.index(f)
    start = note.rindex("\n", 0, first) + 1
    end = min(j for j in (note.find("\n\n", first), note.find("\n- ", first)) if j >= 0)
    old = note[start:end]
    assert note.count(f) == 1 and old.count(f) == 1, fid
    return {"id": fid, "find": old, "replace": wrap(" ".join(old.replace(f, r).split("\n"))), "why": WHY}


F = []
blocks_old = item("**Our own blocks recur from plan to plan.**")
blocks_new = wrap(
    "**Our own blocks recur from plan to plan.** The basic preview scope (1,750 LUTs, 5.5 BRAM36) serves the DDC "
    "receiver, the digitizer, the lock-in and the tagger; the MCA uses a pulse snapshot of 300 LUTs and 1 BRAM36 "
    "instead (MCA plan Section 6). The stream formatter (1,000 LUTs, 2 BRAM36) and the DAC output stage (850 LUTs) "
    "serve the DDC plan's images, the lock-in and the MCA, whose test pulser plays through the DAC stage, and the AUX "
    "OUT modulator (100 LUTs) serves the DDC plan's images and the lock-in. The NCO, the CIC and half-band chain, the "
    "rounding with its output FIFO and the sample counter appear in the DDC receiver, the digitizer, the lock-in and "
    "the spectrum analyser's front end, and the MCA's front is a boxcar of one clock per channel (DDC plan Sections "
    "6.1 and 6.4; lock-in plan Section 6; RTSA plan Section 3; MCA plan Sections 5 to 7).", first="- ", rest="  ") + "\n"
assert "1,024 samples per channel" in blocks_old
F.append({"id": "BLOCKS", "find": blocks_old, "replace": blocks_new, "why": WHY})
F.append(fx("M1FIT", "four channels with histograms of 4096 channels, at 63 % of the",
            "four channels with histograms of 4096 channels, at 60 % of the"))
F.append(fx("M5", "fit at 74 % of the LUTs and 76 % of", "fit at 71 % of the LUTs and 75 % of"))
F.append(fx("M1DED", "the MCA's M1 63 %.", "the MCA's M1 60 %."))
F.append(fx("COST", "M1 comes to 66.7 % of the LUTs and M5 to 77.2 %", "M1 comes to 63.6 % of the LUTs and M5 to 74.1 %"))
flags_old = item("*Clip bits to the feature core (proposal).*")
assert "whose meaning it does not state" in flags_old
flags_txt = " ".join(ln.strip() for ln in flags_old.strip().split("\n"))[2:]
flags_txt = flags_txt.replace(
    "The MCA plan's record already carries an overflow flag, whose meaning it does not state.",
    "The MCA plan adopts this in its Section 6 (\"Clipped pulses\"), where the record's flags are pile-up, "
    "clipped, overflow, an upper-level discriminator on the digital height with its own count, and the channel.")
F.append({"id": "FLAGS", "find": flags_old, "replace": wrap(flags_txt, first="- ", rest="  ") + "\n", "why": WHY})
F.append(para_from("AUTO", "It only warns and never changes a range by itself.",
                   "It only warns and never changes a range by itself. The MCA plan's autorange runs in OOS on "
                   "request before a spectrum, from the monitor's peak hold and flags and the MCA's baseline mean and "
                   "clipped count, and keeps the range fixed during the run (MCA plan Section 6)."))
Path(sys.argv[2]).write_text(json.dumps(F, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(F), "fixes")
for f in F:
    if f["id"] in ("BLOCKS", "FLAGS", "AUTO"):
        print(f"---- {f['id']}\n{f['replace']}")
