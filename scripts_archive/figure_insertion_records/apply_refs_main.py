"""Update the figure numbers that scripts and the script index give for OOS_lockin_watch.md after its renumbering
(old 1->18, 2->64, 3->79, 4->81, 5->84, 6->115, 7->117). Every old string must occur exactly once in its file."""

import sys
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1]
CHANGES = [
    ("fpga_budget_xc7z015.py", "Section 5.8 of the note and draws Figure 2.", "Section 5.8 of the note and draws Figure 64."),
    ("afg_board_analysis.py", "Section 5.11 of the note and draws Figure 3:", "Section 5.11 of the note and draws Figure 79:"),
    ("afg_board_analysis.py", '"""Figure 4: each white-noise source', '"""Figure 81: each white-noise source'),
    ("wishlist_matrix.py", "(Section 5.12 of the note): draws Figure 5.", "(Section 5.12 of the note): draws Figure 84."),
    ("check_wishlist_sync.py", "rows of wishlist_matrix.py (Figure 5) agree.", "rows of wishlist_matrix.py (Figure 84) agree."),
    ("adc_noise_vs_range.py", "Draws Figure 6 and prints the numbers of Section 5.13.", "Draws Figure 115 and prints the numbers of Section 5.13."),
    ("hires_in_scope.py", "Section 5.14, as Eqs. (53)-(59) and Figure 7.", "Section 5.14, as Eqs. (53)-(59) and Figure 117."),
    ("hires_in_scope.py", "# 4. Figure 50 of the DDC plan (Figure 7 of the main note)", "# 4. Figure 50 of the DDC plan (Figure 117 of the main note)"),
    ("README.md", "`../figures/cpu_lockin_efficiency.png`, `.pdf` (Figure 1) |", "`../figures/cpu_lockin_efficiency.png`, `.pdf` (Figure 18) |"),
    ("README.md", "prints both tables and draws the two panels of Figure 2 |", "prints both tables and draws the two panels of Figure 64 |"),
    ("README.md", "`../figures/afg_filters.png`, `.pdf` (Figure 3);", "`../figures/afg_filters.png`, `.pdf` (Figure 79);"),
    ("README.md", "afg_noise_budget.png`, `.pdf` (Figure 4)", "afg_noise_budget.png`, `.pdf` (Figure 81)"),
    ("README.md", "(Section 5.13, Eqs. 49–52); draws Figure 6 |", "(Section 5.13, Eqs. 49–52); draws Figure 115 |"),
    ("README.md", "one row per function; draws Figure 5 |", "one row per function; draws Figure 84 |"),
    ("README.md", "where the same figure is Figure 7 and the equations are Eqs. 53–59", "where the same figure is Figure 117 and the equations are Eqs. 53–59"),
]

apply = "--apply" in sys.argv
texts = {}
for name, old, new in CHANGES:
    if name not in texts:
        texts[name] = (ARCHIVE / name).read_bytes().decode("utf-8")
    n = texts[name].count(old)
    if n != 1:
        raise SystemExit(f"{name}: found {n} times: {old!r}")
    texts[name] = texts[name].replace(old, new)
    print(f"{name}: {old[:55]!r} -> {new[:55]!r}")
if apply:
    for name, t in texts.items():
        (ARCHIVE / name).write_bytes(t.encode("utf-8"))
    print("written")
