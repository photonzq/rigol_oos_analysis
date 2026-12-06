"""One-off: the two edits made to build_r6.py by hand after patch_builder.py (the first citation of X1's figure moved
from the DP5 list's opening to X1's budget sentence), applied to another copy of the builder.

Usage: python patch_draft_extra.py <builder.py> <out.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")


def swap(t, old, new):
    assert t.count(old) == 1, (old[:80], t.count(old))
    return t.replace(old, new)


text = swap(text,
            '        "family does, on the blocks of Sections 6 and 13 and a few new ones (Figure @fig:xrf_image):"))',
            '        "family does, on the blocks of Sections 6 and 13 and a few new ones, which the image X1 below puts '
            'together:"))')
text = swap(text,
            '        "(59.8 %) with the SCA mode (`scripts_archive/mca_sca_xrf.py`)."))',
            '        "(59.8 %) with the SCA mode (Figure @fig:xrf_image; `scripts_archive/mca_sca_xrf.py`)."))')
out.write_text(text, encoding="utf-8")
print("written", out)
