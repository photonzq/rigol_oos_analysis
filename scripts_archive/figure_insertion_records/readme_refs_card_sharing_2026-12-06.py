"""After the insertion of the main note's Section 5.16 and its Figures 146-150 (6 Dec 2026): the scripts index.

- the rows of flow_main_a.py and flow_main_b.py get the figure numbers that their images carry in the note now
  (computed from the note's image lines: mn_3_1_b and mn_5_1_d are Figures 155 and 177; the images of Sections 6
  and 7 are Figures 151-154 and 156-176), which also corrects lists that earlier insertions had left behind;
- new rows for flow_card.py (after flow_main_c.py) and card_sharing_numbers.py (after gain_mismatch_numbers.py);
- the row of figure_insertion_records/ starts with this insertion.
Every replaced text must occur exactly once; a hash guard on the index; bytes in, bytes out (LF).

Usage: python readme_refs_card_sharing_2026-12-06.py <scripts_archive folder> [--apply]
"""

import hashlib
import sys
from pathlib import Path

EXPECTED = "b07836933f29"

ROW_CARD = (
    "| `flow_card.py` | Flow diagrams of the main note's Section 5.16 (sharing the SD card with the stock system), one "
    "figure each, drawn with `flow_style.py` (roles for the stock system's parts and steps, the switch, the parts OOS "
    "reads, OOS's parts and what lies outside the scope, and a fallback line, added at run time): the card map, how a "
    "power-on chooses between the two systems, the `.GEL` as the only release file (proposed), a Rigol firmware "
    "`.GEL` run inside OOS (rejected) and the ways back to the stock system (proposed); for that note's Figures "
    "146–150; layout checks before saving | `../figures/flow/mn_5_16_*.png`, `.pdf` |")
ROW_NUMBERS = (
    "| `card_sharing_numbers.py` | The numbers of the main note's Section 5.16: the `.oosupd` header of release v0.2.3 "
    "(the `.oosupd` minus the `.img`, 345 bytes) against the documented header lines with and without the signed line "
    "`trial kexec`, the `.GEL`'s size against the `.oosupd`'s, the card regions from `docs/boot.md` (the three parts "
    "of `backup`, the start sectors), the rescue set without the calibration, the card writes per update "
    "$W = k\\,S_\\mathrm{img}$ (Eq. 69) for $k$ = 2 and 3 and for 100 updates against a 32 GB card, the memory "
    "while a `.GEL` is unwrapped, and the transfer times at 100 Mbit/s | printed numbers |")
RECORDS_NEW = (
    "| `figure_insertion_records/` | The main note's Section 5.16 with its Figures 146–150, sharing the SD card with "
    "the stock system, on 6 Dec 2026: the section's text (`card_sharing_section_2026-12-06.md`), the script that "
    "checks the note's version, ends Section 5.6's paragraph on getting a build onto the scope with a pointer, moves "
    "the three paragraphs on the release files and the signature from Section 5.6 into the new section and inserts "
    "it before Section 6 (`build_card_sharing_2026-12-06.py`), the figure list (`ins_card_sharing_2026-12-06.json`), "
    "the renumbering it caused (`renumber_card_sharing_2026-12-06.txt`; old Figures 146–172 became 151–177) and the "
    "update of this index, which also gives the rows of `flow_main_a.py` and `flow_main_b.py` the figure numbers "
    "their images carry now (`readme_refs_card_sharing_2026-12-06.py`). The main note's Figures 127 and 128,")
RECORDS_OLD = "| `figure_insertion_records/` | The main note's Figures 127 and 128,"

EDITS = [
    ("for that note's Figures 1–21, 23–57, 138 and 160;", "for that note's Figures 1–21, 23–57, 155 and 177;"),
    ("for that note's Figures 58–67, 69–82, 84, 86, 87, 89–118, 134–137 and 139–159;",
     "for that note's Figures 58–67, 69–82, 84, 86, 87, 89–118, 151–154 and 156–176;"),
    (RECORDS_OLD, RECORDS_NEW),
]


def main():
    folder = Path(sys.argv[1])
    path = folder / "README.md"
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"README is {digest}, expected {EXPECTED}: stop")
    text = raw.decode("utf-8")
    if "\r" in text:
        raise SystemExit("README has CR characters; this script expects LF")
    for old, new in EDITS:
        if text.count(old) != 1:
            raise SystemExit(f"found {text.count(old)} times: {old[:70]!r}")
        text = text.replace(old, new)
    lines = text.split("\n")
    for prefix, row in (("| `flow_main_c.py` |", ROW_CARD), ("| `gain_mismatch_numbers.py` |", ROW_NUMBERS)):
        hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
        if len(hits) != 1:
            raise SystemExit(f"row {prefix} found {len(hits)} times")
        if any(ln.startswith(row[:25]) for ln in lines):
            raise SystemExit(f"row {row[:25]} exists already")
        lines.insert(hits[0] + 1, row)
    out = "\n".join(lines)
    print(f"README: {len(raw.decode('utf-8').split(chr(10)))} -> {len(lines)} lines")
    if "--apply" in sys.argv:
        data = out.encode("utf-8")
        path.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
