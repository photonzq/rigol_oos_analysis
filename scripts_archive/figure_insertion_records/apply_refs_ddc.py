"""Update the figure numbers that scripts and the script index give for DDC_and_hires_implementation_plan.md after its
renumbering (old 1->4, 2->6, 3->8, 4->15, 5->33, 6->39, 7->42, 8->50, 9->60, 10->69, 11->72, 12->73), and one stale
range of the RTSA plan's budget row. Every old string must occur exactly once in its file. Line endings are kept."""

import sys
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1]
CHANGES = [
    ("dhr_block_diagram.py", "output paths (Figure 1 of", "output paths (Figure 4 of"),
    ("dhr_budget.py", "on the DHO's XC7Z015; Figure 5 of", "on the DHO's XC7Z015; Figure 33 of"),
    ("dhr_merge_options.py", '"""Figure 6 of DDC_and_hires_implementation_plan.md', '"""Figure 39 of DDC_and_hires_implementation_plan.md'),
    ("dhr_multifreq.py", "(Eqs. 35-38) and Figure 12 of", "(Eqs. 35-38) and Figure 73 of"),
    ("dhr_multifreq.py", '"""Figure 12: frequencies per back end', '"""Figure 73: frequencies per back end'),
    ("dhr_multifreq_diagram.py", '"""Figure 11 of DDC_and_hires_implementation_plan.md', '"""Figure 72 of DDC_and_hires_implementation_plan.md'),
    ("dhr_output_paths.py", "lengths; Figure 3 of DDC_and_hires_implementation_plan.md", "lengths; Figure 8 of DDC_and_hires_implementation_plan.md"),
    ("dhr_shared_front.py", "its Section 6.6 (Eqs. 30-32) and Figure 9.", "its Section 6.6 (Eqs. 30-32) and Figure 60."),
    ("dhr_shared_front.py", '"""Figure 9 of DDC_and_hires_implementation_plan.md', '"""Figure 60 of DDC_and_hires_implementation_plan.md'),
    ("dhr_signal_chain.py", "high-resolution digitizer, and Figure 2 of", "high-resolution digitizer, and Figure 6 of"),
    ("dac_stream_budget.py", "Section 6.7 (Eq. 33) and Figure 10 of", "Section 6.7 (Eq. 33) and Figure 69 of"),
    ("dac_stream_budget.py", '"""Figure 10: LUTs and block RAM', '"""Figure 69: LUTs and block RAM'),
    ("hires_in_scope.py", "Eqs. (23)-(29) and Figure 8, and the same text", "Eqs. (23)-(29) and Figure 50, and the same text"),
    ("hires_in_scope.py", "# 4. Figure 8\n", "# 4. Figure 50 of the DDC plan (Figure 7 of the main note)\n"),
    ("preview_scope_budget.py", '"""Figure 7 of DDC_and_hires_implementation_plan.md', '"""Figure 42 of DDC_and_hires_implementation_plan.md'),
    ("usb_throughput_model.py", "Numbers and Figure 4 of DDC_and_hires_implementation_plan.md", "Numbers and Figure 15 of DDC_and_hires_implementation_plan.md"),
    ("usb_throughput_model.py", '"""Figure 4 of DDC_and_hires_implementation_plan.md', '"""Figure 15 of DDC_and_hires_implementation_plan.md'),
    ("README.md", "(Eqs. 6–8), alias rejection", None),  # placeholder, replaced below
]
README = [
    ("loop crossover (Eq. 15); draws its Figure 2 |", "loop crossover (Eq. 15); draws its Figure 6 |"),
    ("Wi-Fi stick OOS measured; draws its Figure 3 |", "Wi-Fi stick OOS measured; draws its Figure 8 |"),
    ("design points S1–S3 and D1–D4 with verdicts; draws its Figure 5 |", "design points S1–S3 and D1–D4 with verdicts; draws its Figure 33 |"),
    ("output paths (its Figure 1) |", "output paths (its Figure 4) |"),
    ("Section 6.4, draws its Figure 7, and the main note's Section 5.8", "Section 6.4, draws its Figure 42, and the main note's Section 5.8"),
    ("Section 6.5, draws its Figure 8 (equation numbers", "Section 6.5, draws its Figure 50 (equation numbers"),
    ("Section 6.3 (Eqs. 20–22), draws its Figure 6;", "Section 6.3 (Eqs. 20–22), draws its Figure 39;"),
    ("(Eqs. 30–32), draws its Figure 9, and the main note's Section 5.8", "(Eqs. 30–32), draws its Figure 60, and the main note's Section 5.8"),
    ("(Eq. 33), draws its Figure 10, and the main note's Sections 5.5 and 5.8", "(Eq. 33), draws its Figure 69, and the main note's Sections 5.5 and 5.8"),
    ("(Eqs. 35–38), draws its Figure 12, and the main note's Section 5.8", "(Eqs. 35–38), draws its Figure 73, and the main note's Section 5.8"),
    ("Section 6.8, its Figure 11", "Section 6.8, its Figure 72"),
    ("(Eqs. 11 and 12), draws its Figure 4", "(Eqs. 11 and 12), draws its Figure 15"),
    ("`.pdf` (Figures 2–4 of the plan) |", "`.pdf` (Figures 6, 34 and 35 of the plan) |"),
]
CHANGES = [c for c in CHANGES if c[0] != "README.md"] + [("README.md", a, b) for a, b in README]

apply = "--apply" in sys.argv
texts = {}
for name, old, new in CHANGES:
    p = ARCHIVE / name
    if name not in texts:
        texts[name] = p.read_bytes().decode("utf-8")
    t = texts[name]
    probe = old.replace("\n", "\r\n") if "\r\n" in t and "\n" in old else old
    n = t.count(probe)
    if n != 1:
        raise SystemExit(f"{name}: found {n} times: {old!r}")
    texts[name] = t.replace(probe, new.replace("\n", "\r\n") if probe != old else new)
    print(f"{name}: {old.strip()[:60]!r} -> {new.strip()[:60]!r}")
if apply:
    for name, t in texts.items():
        (ARCHIVE / name).write_bytes(t.encode("utf-8"))
    print("written")
