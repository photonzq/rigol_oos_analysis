"""Build the change lists that add the clip bits to Own_images_organisation_plan.md (user, 2026-11-27: "Yes, propose it"
to "Should the clip monitor pass its per-lane clip bits to the feature cores for the MCA?"): the monitor passes one bit
per lane and clock beside the samples, and the MCA uses them to keep pulses that reach the rail out of its spectrum.
The MCA's per-pulse detection and its counts are those of the RTSA session's clip_monitor_budget.py (a window timer
per channel reloaded with the shaping span on each clipped clock; 550 LUTs and 450 flip-flops for four channels).

Writes clipbits_text.json (apply_text_fixes.py) for the note and clipbits_code.json (apply_code_changes.py) for
Figure 8 in flow_org.py. Paragraphs that grow are re-wrapped from the first changed line to their end at 117 columns
and stop where a list begins; only line breaks change besides the additions.

Usage: python build_org_clipbits.py <Own_images_organisation_plan.md> <out folder>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
out = Path(sys.argv[2])
NB = "⁠"
KEEP = (r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)"
        r"|\d[\d.,]*(?:–\d[\d.,]*)? (?:%|MB/s)|\d[\d,]* × \d[\d,]*(?: bit)?)")
WHY = 'clip bits to the feature cores for the MCA (user: "Yes, propose it")'


def wrap(text, first="", rest=""):
    protected = re.sub(KEEP, lambda m: m.group(0).replace(" ", NB), text)
    lines = [ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=117, initial_indent=first,
                                                          subsequent_indent=rest, break_on_hyphens=False,
                                                          break_long_words=False)]
    for ln in lines:
        assert len(ln) <= 117, (len(ln), ln)
        assert first or not re.match(r"^(?:[-*+] |#|>|\||\d+\. )", ln), ln
    return "\n".join(lines)


def para(fid, f, r):
    first = note.index(f)
    start = note.rindex("\n", 0, first) + 1
    end = min(i for i in (note.find("\n\n", first), note.find("\n- ", first)) if i >= 0)
    old = note[start:end]
    assert note.count(f) == 1 and old.count(f) == 1 and "\n- " not in old, (fid, f[:50])
    return {"id": fid, "find": old, "replace": wrap(" ".join(old.replace(f, r).split("\n"))), "why": WHY}


def fx(fid, find, replace):
    assert note.count(find) == 1, (fid, note.count(find), find[:60])
    return {"id": fid, "find": find, "replace": replace, "why": WHY}


T = []
T.append(fx("TABLE3",
            "| Clip monitor, in every image | ours | every sample against two thresholds per lane, sticky flags, counters "
            "and header bits per channel, peak hold |",
            "| Clip monitor, in every image | ours | every sample against two thresholds per lane, sticky flags, counters "
            "and header bits per channel, peak hold, a clip bit per lane to the feature core |"))
row_samples = next(ln for ln in note.split("\n") if ln.startswith("| Sample stream |"))
T.append(fx("ROW", row_samples + "\n",
            row_samples + "\n| Clip bits | one bit per lane and clock beside the sample stream, set when that sample lies "
            "beyond either of the clip monitor's thresholds | this sketch (proposal; clip monitor below) | — |\n"))
bullet = wrap(
    "*Clip bits to the feature core (proposal).* The monitor passes its comparisons on beside the samples: one bit per "
    "lane and clock, set when that sample lies beyond either threshold. A feature core that must know which of its "
    "own results a clipped sample touched reads them, and the others leave them unused. The MCA needs them most, since "
    "a pulse whose peak reaches the rail has a wrong height. It ORs the bits of each channel per clock, and in each "
    "channel a window timer that every clipped clock reloads with the shaping span marks the pulse sampled at its flat "
    "top if any sample of its span clipped; the mark keeps the pulse out of the histogram, sets a flag in its list-mode "
    "record and counts it apart, the role of an upper-level discriminator or an over-range count in other MCAs. The "
    "MCA plan's record already carries an overflow flag, whose meaning it does not state.", first="- ", rest="  ")
anchor = "frames of the main note's Section 5.7 can carry the bits in their status\n  pixels.\n"
T.append(fx("BULLET", anchor, anchor + bullet + "\n"))
cost = wrap(
    "Passing the clip bits on takes one OR of each lane's two comparisons and a register of 8 bits that keeps them in "
    "step with the samples, 8 LUTs and 8 flip-flops raw: $1.5 \\times (608 + 8) = 924$ LUTs, rounded up to 950 as "
    "before, or 700 without the peak hold, and $1.5 \\times (464 + 8) = 708$, i.e. 750 flip-flops. The MCA's "
    "detection of clipped pulses, the OR of each channel's lanes and per channel the window timer, its span register, "
    "the histogram gate and a 32-bit counter of clipped pulses, adds 550 LUTs and 500 flip-flops for four channels and "
    "300 LUTs and 300 flip-flops for two. With the monitor and the detection the MCA's design point M1 comes to "
    "66.7 % of the LUTs and M5 to 77.2 %, "
    "and no verdict changes (`scripts_archive/clip_monitor_budget.py`).")
nxt = "\n\nThe monitor can be checked with an overdriven sine."
T.append(fx("COST", nxt, "\n\n" + cost + nxt))
cap_old = ("takes the eight 12-bit samples of every clock straight from the mainline capture and passes them on unchanged "
           "to the feature core; it compares")
cap_new = ("takes the eight 12-bit samples of every clock straight from the mainline capture and passes them on unchanged "
           "to the feature core, with one clip bit per lane and clock beside them as a proposal, which the MCA would "
           "use to keep pulses that reach the rail out of its spectrum; it compares")
T.append(fx("CAPTION", cap_old, cap_new))

C = [
    {"script": "scripts_archive/flow_org.py",
     "old": '    d.block("feat", 2, 0, "Feature core", ["unchanged; adds", "its saturation", "flags"], role="own")\n',
     "new": '    d.block("feat", 2, 0, "Feature core", ["reads clip bits", "if needed; adds", "saturation flags"], '
            'role="own")\n',
     "why": WHY},
    {"script": "scripts_archive/flow_org.py",
     "old": '    d.iface("mon", "feat", I.SAMPLES)\n',
     "new": '    d.iface("mon", "feat", I.SAMPLES)\n'
            '    d.link("mon", "feat", fa=0.2, fb=0.2, kind="control", label="clip bits\\nper lane", '
            'label_side="below")\n',
     "why": WHY},
]
(out / "clipbits_text.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "clipbits_code.json").write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(T), "text fixes,", len(C), "code changes")
print(bullet)
print("----")
print(T[3]["replace"])
