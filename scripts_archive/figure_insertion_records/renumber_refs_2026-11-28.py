"""Follow the main note's renumbering of 28 Nov 2026 (new Figure 120, the measured noise density; old Figures 120-159
became 121-160) in the scripts index and the two scripts whose docstrings cite main-note figure numbers.

Usage: python renumber_refs_2026-11-28.py <scripts_archive folder>
Each replacement must occur exactly once in its file, or nothing is written. The historical records of 26 Nov 2026
(rows naming "Figures 20 and 145" as they were then) are left as they are. Line endings are kept.
"""
import os
import sys

root = sys.argv[1]
EDITS = {
    "README.md": [
        ("the same figure is Figure 121", "the same figure is Figure 122"),
        ("the main note's Figures 120 and 122–126", "the main note's Figures 121 and 123–127"),
        ("Figures 1–21, 23–57, 137 and 159", "Figures 1–21, 23–57, 138 and 160"),
        ("89–118, 133–136 and 138–158", "89–118, 134–137 and 139–159"),
        ("Figures 127–131", "Figures 128–132"),
        ("Figure 132: the data moved", "Figure 133: the data moved"),
    ],
    "hires_in_scope.py": [
        ("as Eqs. (53)-(59) and Figure 121.", "as Eqs. (53)-(59) and Figure 122."),
        ("(Figure 121 of the main note)", "(Figure 122 of the main note)"),
    ],
    "scope_fft_budget.py": [
        ("(Eqs. 60-65), and its Figure 132.", "(Eqs. 60-65), and its Figure 133."),
        ('"""Figure 132 of OOS_lockin_watch.md', '"""Figure 133 of OOS_lockin_watch.md'),
    ],
}
plan = {}
for name, pairs in EDITS.items():
    path = os.path.join(root, name)
    with open(path, "rb") as fh:
        raw = fh.read()
    text = raw.decode("utf-8")
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            sys.exit(f"{name}: {old!r} found {n} times; nothing written")
        text = text.replace(old, new)
    plan[path] = text
for path, text in plan.items():
    with open(path, "wb") as fh:
        fh.write(text.encode("utf-8"))
    print("written", path)
