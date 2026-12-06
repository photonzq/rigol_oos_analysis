"""Build the find/replace list that names the MCA in the clipping paragraph of Own_images_organisation_plan.md
(Section 4, "An ADC clipping warning"), which lists for every image why a clipped input goes unseen and what it
corrupts; the MCA keeps only pulse heights, and a pulse whose peak reaches the rail enters its spectrum at a wrong
height. The paragraph is re-wrapped from the first changed line to its end at 117 columns; only line breaks change
besides the addition.

Usage: python build_org_mca_clip.py <Own_images_organisation_plan.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
NB = "⁠"
KEEP = (r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)"
        r"|\d[\d.,]*(?:–\d[\d.,]*)? (?:%|MB/s)|\d[\d,]* × \d[\d,]*(?: bit)?)")


def wrap(text):
    protected = re.sub(KEEP, lambda m: m.group(0).replace(" ", NB), text)
    lines = [ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=117, break_on_hyphens=False,
                                                          break_long_words=False)]
    for ln in lines:
        assert len(ln) <= 117 and not re.match(r"^(?:[-*+] |#|>|\||\d+\. )", ln), ln
    return "\n".join(lines)


frags = [("the spectrum analyser shows only its span, and the tagger keeps only timestamps.",
          "the spectrum analyser shows only its span, the tagger keeps only timestamps, and the MCA only pulse "
          "heights."),
         ("and a tagger misplaces the edges of clipped pulses.",
          "a tagger misplaces the edges of clipped pulses, and an MCA puts a pulse whose peak reaches the rail into its "
          "spectrum at a wrong height.")]
first = min(note.index(f) for f, _ in frags)
start = note.rindex("\n", 0, first) + 1
ends = [i for i in (note.find("\n\n", first), note.find("\n- ", first)) if i >= 0]
end = min(ends)  # the paragraph ends at a blank line or where a list begins right after it
old = note[start:end]
assert "\n- " not in old and "\n\n" not in old
new = old
for f, r in frags:
    assert note.count(f) == 1 and old.count(f) == 1, f[:50]
    new = new.replace(f, r)
fix = [{"id": "CLIPMCA", "find": old, "replace": wrap(" ".join(new.split("\n"))),
        "why": "the MCA added as a feature image: its case in the list of what clipping corrupts"}]
Path(sys.argv[2]).write_text(json.dumps(fix, ensure_ascii=False, indent=1), encoding="utf-8")
print(fix[0]["replace"])
