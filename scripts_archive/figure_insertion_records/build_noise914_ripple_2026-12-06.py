"""Main note, Section 5.13: the ripple of the DHO914S's noise floor and its origin in one ADC core (6 Dec 2026).

Step 1 (this script): checks the note's version, adds noise914_ripple_bullet_2026-12-06.md as the last point of the
list "What the records show" (after the MCA point), and writes ins_noise914_ripple_2026-12-06.json for
insert_and_renumber_figures.py (step 2), which places the figure after Figure 125's caption and renumbers the note's
figures (old 126-169 become 127-170).

Usage: python build_noise914_ripple_2026-12-06.py <note.md> [--apply]
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = "c09c68fd5d43"
AFTER = "  2.0 µV/√Hz at 100 kHz and 0.68 against 0.79 µV/√Hz at 1 MHz."
FIG_ANCHOR = "On 10 mV/div the line keeps narrowing; on 100 mV/div, 1 V/div and 10 V/div it widens beyond 0.3 to"
CAPTION = ("The ripple of the DHO914S's noise floor (Section 5.13). (a) The density per full scale on a linear frequency "
           "axis on 20 mV/div and 1 V/div, from a Welch density with its lines removed and smoothed over 1 MHz: it rises "
           "and falls with a period of 10.9 to 11.0 MHz, with sharp peaks and broad troughs. (b) The correlation of the "
           "noise with itself L samples earlier on 1 V/div, with the cores' static offsets removed and the record "
           "high-passed above 3 MHz, for the noisiest of the eight ADC cores and for the mean of the other seven: the "
           "noisiest core correlates with its own conversions 14, 28 and 42 conversions earlier (dotted, 112, 224 and "
           "336 samples) with alternating signs, as a first-order recursion with a delay of 14 conversions would. "
           "Script: `scripts_archive/noise914_ripple_figure.py`.")


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    text = raw.decode("utf-8")
    lines = text.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln == AFTER]
    if len(hits) != 1:
        raise SystemExit(f"anchor line found {len(hits)} times")
    i = hits[0]
    if lines[i + 1] != "" or not lines[i + 2].startswith("So the input path, not the range"):
        raise SystemExit("unexpected text after the MCA point")
    block = (HERE / "noise914_ripple_bullet_2026-12-06.md").read_text(encoding="utf-8").rstrip("\n").split("\n")
    lines[i + 1:i + 1] = block
    text = "\n".join(lines)
    if text.count(FIG_ANCHOR) != 1:
        raise SystemExit("figure anchor not unique")
    items = [{"anchor": FIG_ANCHOR, "key": "n914rip", "image": "figures/noise914_ripple.png", "caption": CAPTION}]
    (HERE / "ins_noise914_ripple_2026-12-06.json").write_text(json.dumps(items, indent=1, ensure_ascii=False),
                                                             encoding="utf-8")
    if not (note.parent / "figures" / "noise914_ripple.png").exists():
        raise SystemExit("missing image")
    print(f"point of {len(block)} lines added after line {i + 1}")
    if "--apply" in sys.argv:
        note.write_bytes(text.encode("utf-8"))
        print("written; new sha", hashlib.sha256(text.encode("utf-8")).hexdigest()[:12])


if __name__ == "__main__":
    main()
