"""Build the insertion record for the flow diagram of the RTSA plan's MXR-style zone trigger (Section 14), for
insert_and_renumber_figures.py: the figure goes after the paragraph that ends "... drawn on the waveform.", and the
sentence that describes the design ("The MXR's form fits this FPGA as well: ... combined with AND") gains the citation.
The lines of the first paragraph from that sentence on are re-wrapped at the block's width (118 columns) without
breaking an inline math span; only line breaks change apart from the citation.

Usage: python build_rtsa_zone_figure.py <RTSA_implementation_plan.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
assert "\r\n" not in note, "the RTSA plan is LF"
NB = "⁠"


def wrap(text, width=118):
    protected = re.sub(r"(\$[^$]+\$|`[^`]+`|Figure @\w+@)", lambda m: m.group(0).replace(" ", NB), text)
    return "\n".join(ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=width, break_on_hyphens=False,
                                                                     break_long_words=False))


head = "rectangles in frequency and level, each marked"
tail = "and the spectrum triggers, when\n"
i = note.index(head)
j = note.index(tail, i) + len(tail)
assert note.count(head) == 1 and note.count(tail) == 1
old = note[i:j]
assert old.count("\n") == 5, old
flat = " ".join(old.split("\n")).strip()
sentence_end = "combined with AND. Tested on"
assert flat.count(sentence_end) == 1
new_flat = flat.replace(sentence_end, "combined with AND (Figure @zone@). Tested on")
new = wrap(new_flat) + "\n"
for ln in new.split("\n"):
    assert len(ln) <= 118, (len(ln), ln)

caption = (
    "The MXR-style zone trigger (Section 14): the level of every FFT bin, as a 12-bit copy taken before it is clipped "
    "to the map's rows, goes to the zone tests, which compare the bin index with each zone's two bin edges and the "
    "level with its two level edges and keep one hit flag per zone until the end of the spectrum. Once per spectrum "
    "the trigger forms the AND of Eq. (30) over the enabled zones, each hit for \"must intersect\" and not hit for "
    "\"must not intersect\", and fires the I/Q capture and, as an option, `AUX OUT`, as the mask trigger of Figure 41 "
    "does. The host, OOS on the RK3399, converts the zones the user draws on the density display into bin indices and "
    "level codes and writes them into the zone registers, 32-bit host registers like the snapshot's of Section 3. "
    "Eight zones cost 700 LUTs at the 62.5 MHz span with one bin per clock (750 at $N$ = 8192) and 1,250–1,300 LUTs "
    "at the 125 MHz span with two bins per clock, and no DSP slice or block RAM; the trigger fits in every design "
    "point of Section 3. Script: `scripts_archive/flow_rtsa.py`.")

ins = [{
    "anchor": "scope's own zone trigger is drawn on the waveform.",
    "key": "zone",
    "image": "figures/flow/rt_zone.png",
    "caption": caption,
    "cite": [[old, new]],
}]
Path(sys.argv[2]).write_text(json.dumps(ins, ensure_ascii=False, indent=1), encoding="utf-8")
print("old lines:")
print(old)
print("new lines:")
print(new)
