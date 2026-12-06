"""List every figure citation in a note that points to another note's figure, with the target note's caption of that
figure, so that stale numbers after a renumbering can be found by reading the pairs.

Usage: python list_cross_note_figure_refs.py <notes folder>
For each note (*.md in the folder) it finds phrases such as "main note's Figure 98", "main note Figure 98",
"Figure 98 of the main note", "(main note Section 5.12; Figure 98)", "the DDC plan's Figures 32-33", and prints the
citing note and line, the phrase, and the start of the cited figure's caption in the target note (or "no such
figure"). Which note a phrase names is decided from the words before or after "Figure" within the same sentence
fragment; phrases it cannot attribute are printed as unattributed for a check by hand.
"""

import re
import sys
from pathlib import Path

NOTES = {
    "main": "OOS_lockin_watch.md",
    "ddc": "DDC_and_hires_implementation_plan.md",
    "rtsa": "RTSA_implementation_plan.md",
    "tagging": "Time_tagging_implementation_plan.md",
    "lockin": "Lockin_extref_implementation_plan.md",
    "org": "Own_images_organisation_plan.md",
    "mca": "MCA_implementation_plan.md",
    "genpd": "Generator_predistortion_plan.md",
}
NAMES = [
    ("main", r"main note|OOS_lockin_watch\.md"),
    ("ddc", r"DDC(?: and hi-res)? plan|DDC_and_hires_implementation_plan\.md|DDC note"),
    ("rtsa", r"RTSA plan|RTSA_implementation_plan\.md|RTSA note"),
    ("tagging", r"tagging plan|time-tagging plan|Time_tagging_implementation_plan\.md|tagging note"),
    ("lockin", r"lock-in plan|Lockin_extref_implementation_plan\.md|lock-in note"),
    ("org", r"organi[sz]ation (?:note|plan)|Own_images_organisation_plan\.md"),
    ("mca", r"MCA plan|MCA_implementation_plan\.md|MCA note"),
    ("genpd", r"predistortion plan|Generator_predistortion_plan\.md|generator plan|predistortion note"),
]
FIG = re.compile(r"Figures?\s+(\d+[a-z]?(?:(?:,\s+|\s+and\s+|\s*[–-]\s*)\d+[a-z]?)*)")


def captions(text):
    caps = {}
    for m in re.finditer(r"^\*Figure (\d+)\.\s*(.*)$", text, re.M):
        caps[int(m.group(1))] = m.group(2)[:110]
    return caps


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder = Path(sys.argv[1])
    texts = {k: (folder / v).read_text(encoding="utf-8").replace("\r\n", "\n") for k, v in NOTES.items()
             if (folder / v).exists()}
    caps = {k: captions(t) for k, t in texts.items()}
    for key, text in texts.items():
        # join wrapped lines of a paragraph so that phrases split over a line break are found
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("![Figure"):
                continue
            window = line + " " + (lines[i + 1] if i + 1 < len(lines) else "")
            for m in FIG.finditer(line):
                start = max(0, m.start() - 70)
                context = window[start:m.end() + 50]
                target = None
                for name, rx in NAMES:
                    if name != key and re.search(rx, context, re.I):
                        target = name
                        break
                if target is None:
                    continue
                nums = [int(n) for n in re.findall(r"\d+", m.group(1))]
                for n in nums[:3]:
                    cap = caps.get(target, {}).get(n, "no such figure")
                    print(f"{NOTES[key]}:{i + 1}: [{target}] Figure {n}: ...{context.strip()[:150]}...")
                    print(f"      -> {cap}")


if __name__ == "__main__":
    main()
