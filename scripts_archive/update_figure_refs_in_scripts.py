"""After a note's figures were renumbered, update the figure numbers that the archived scripts and the scripts index
give for that note.

Usage:
    python update_figure_refs_in_scripts.py <note file name> '<json old->new mapping>' [--apply]

It rewrites (1) "Figure N of <note>" and "Figures N and M of <note>" in the docstrings and comments of
scripts_archive/*.py, also across a line break between "of" and the note's name, and (2) "its Figure N" in the rows
of scripts_archive/README.md that name this note and no other note. Rows that name several notes are only printed,
to be checked by hand. Without --apply it prints what it would change.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTES = ["OOS_lockin_watch.md", "DDC_and_hires_implementation_plan.md", "Time_tagging_implementation_plan.md",
         "RTSA_implementation_plan.md", "Lockin_extref_implementation_plan.md"]


def remap(nums, mapping):
    return re.sub(r"\d+", lambda m: str(mapping.get(m.group(0), m.group(0))), nums)


def main():
    note, mapping = sys.argv[1], json.loads(sys.argv[2])
    mapping = {str(k): v for k, v in mapping.items()}
    apply = "--apply" in sys.argv
    pat = re.compile(r"(Figures?\s+)((?:\d+[a-z]?)(?:(?:,\s+|\s+and\s+|–)\d+[a-z]?)*)(\s+of\s+)" + re.escape(note))
    for py in sorted(HERE.glob("*.py")):
        if py.name == Path(__file__).name:
            continue
        text = py.read_text(encoding="utf-8")
        new = pat.sub(lambda m: m.group(1) + remap(m.group(2), mapping) + m.group(3) + note, text)
        if new != text:
            print(f"{py.name}: " + "; ".join(sorted(set(m.group(0).replace(chr(10), ' ') for m in pat.finditer(text)))))
            if apply:
                py.write_text(new, encoding="utf-8")
    readme = HERE / "README.md"
    raw = readme.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    changed = False
    its = re.compile(r"(its Figures?\s+)((?:\d+[a-z]?)(?:(?:,\s+|\s+and\s+|–)\d+[a-z]?)*)")
    for i, ln in enumerate(lines):
        if not ln.startswith("|") or note not in ln or "its Figure" not in ln:
            continue
        others = [n for n in NOTES if n != note and n in ln]
        if others:
            print(f"README row {i + 1} names {note} and {others}; check by hand: {ln[:120]}")
            continue
        new = its.sub(lambda m: m.group(1) + remap(m.group(2), mapping), ln)
        if new != ln:
            print(f"README row {i + 1}: {its.findall(ln)} -> {its.findall(new)}")
            lines[i] = new
            changed = True
    if changed and apply:
        readme.write_bytes(nl.join(lines).encode("utf-8"))


if __name__ == "__main__":
    main()
