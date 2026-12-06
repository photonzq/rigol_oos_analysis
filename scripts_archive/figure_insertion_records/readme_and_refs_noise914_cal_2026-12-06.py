"""After the insertion of the main note's Figures 127 and 128 (6 Dec 2026): the figure numbers that the scripts and
the scripts index cite move by two (old 127-170 became 129-172), and the index gets rows for the new scripts.

- scripts_archive/README.md: the rows of hires_in_scope.py (Figure 128 -> 130), flow_hires.py (Figures 127 and
  129-133 -> 129 and 131-135), flow_main_c.py (Figures 134-138 and 140-143 -> 136-140 and 142-145) and
  scope_fft_budget.py (Figure 139 -> 141); the rows of noise914_analysis.py (which now leaves the folder's other
  records alone), plot_style.py (the blue-white-red map) and figure_insertion_records/ (this insertion); new rows for
  noise914_cal_compare.py, noise914_cal_stats.py, noise914_cal_warmup.py, noise914_cal_figure.py and
  noise914_supply_compare.py after the row of noise914_ripple_figure.py.
- scripts_archive/hires_in_scope.py and scope_fft_budget.py: the main note's figure numbers in their docstrings and
  comments.
Every replaced text must occur exactly once; bytes in, bytes out (LF files).

Usage: python readme_and_refs_noise914_cal_2026-12-06.py <scripts_archive folder> [--apply]
"""

import sys
from pathlib import Path

NEW_ROWS = [
    "| `noise914_cal_compare.py` | Before and after the stock self-calibration, and across the supplies (main note "
    "Section 5.13): per record on 50 mV/div, 100 mV/div and 1 V/div (adapter, power bank, alternative supply, after the "
    "self-calibration) the acquisition time, the quantisation step, the eight per-core offsets in steps and their "
    "pattern's power, the noisiest core with its correlations at 14, 28 and 42 conversions, the strongest pair "
    "correlation at 115 or 116 samples, the ripple's cepstral period and amplitude and the floor; cores are matched "
    "between records by the cyclic shift that best aligns their offset patterns. Arguments: the data folder, the folder "
    "of `noise_psd.py`, the results folder | `../runs/noise914_dho914s/noise914_cal_compare.json`, "
    "`cal_compare_output.txt` |",
    "| `noise914_cal_stats.py` | Batch-means statistics for the same records: each record in 16 segments of 2.5 ms; per "
    "segment the noisiest core's correlations at 14, 28 and 42 conversions, its noise relative to the median core, the "
    "median core's noise, the pair correlation, the record's correlation summed over lags 100–130, the ripple's rms "
    "from 3 to 600 MHz measured on the density and implied by the correlations, the band power from 3 to 600 MHz and "
    "the floor; a one-way random-effects prediction test of each record after the calibration against the eight "
    "before it, a linear drift test and Welch tests; also saves each record's whole correlation matrix and density "
    "for the figures. Arguments as above | `../runs/noise914_dho914s/noise914_cal_stats.json`, "
    "`noise914_cal_cache.npz`, `cal_stats_output.txt` |",
    "| `noise914_cal_warmup.py` | From those results only: first-order warm-up models (time constants 2–160 min, clock "
    "defaults 08:50, 08:40 and 08:30) and a linear drift fitted to the eight records before the calibration, with 95 % "
    "prediction intervals at the records after it; each core's correlation with its own conversion 14 earlier in a "
    "common slot order, the record's summed correlation and its sharp part with the ripple that part implies, and the "
    "strongest pair correlations at lags 104–124; the offset pattern's power and spread compared between records. "
    "Argument: the results folder | `../runs/noise914_dho914s/noise914_cal_warmup.json`, `cal_warmup_output.txt` |",
    "| `noise914_cal_figure.py` | The main note's Figures 127 and 128, from the saved results without reading a "
    "record: the densities before and after the self-calibration on 50 mV/div and 1 V/div and the correlation maps "
    "near 14 conversions; the noisiest core's correlation, the ripple's rms, the band power and the noisiest core's "
    "relative noise against the time since power-up, with the warm-up predictions. Arguments: the figure folder, the "
    "results folder | `../figures/noise914_calibration.png`, `noise914_calibration_stats.png` (and `.pdf`) |",
    "| `noise914_supply_compare.py` | The adapter, the power bank and the alternative supply compared band by band "
    "(1.8–100 kHz, 0.1–10 MHz, 10–125 MHz, 125–625 MHz, lines included) from 16 segments of 2.5 ms per record, with "
    "standard errors and Welch tests, and the densities at 10, 30 and 100 kHz with the excess of one supply over "
    "another (main note Section 5.13, power-supply plan Section 1). Arguments: the data folder, the folder of "
    "`noise_psd.py`, the results folder | `../runs/noise914_dho914s/noise914_supply_compare.json`, "
    "`supply_compare_output.txt` |",
]

README_EDITS = [
    ("for the main note's Section 5.14, where the same figure is Figure 128 and the equations are Eqs. 53–59",
     "for the main note's Section 5.14, where the same figure is Figure 130 and the equations are Eqs. 53–59"),
    ("and the main note's Figures 127 and 129–133;", "and the main note's Figures 129 and 131–135;"),
    ("for that note's Figures 134–138 and 140–143;", "for that note's Figures 136–140 and 142–145;"),
    ("draws its Figure 139:", "draws its Figure 141:"),
    ("and a figure with a notes panel to the right of or below the axes, legend first and notes under it; imported by "
     "`noise914_analysis.py` | none (module) |",
     "a figure with a notes panel to the right of or below the axes, legend first and notes under it, and the guide's "
     "blue-white-red map for signed data; imported by `noise914_analysis.py` and the other `noise914_*` scripts | none "
     "(module) |"),
    ("| `figure_insertion_records/` | The sentence on the adapter added to the power-bank point",
     "| `figure_insertion_records/` | The main note's Figures 127 and 128, the DHO914S's noise before and after the "
     "stock self-calibration, on 6 Dec 2026: the new point of Section 5.13 (`noise914_cal_bullet_2026-12-06.md`), the "
     "script that checks the note's version, names the new records in the introduction, ends the power-bank point with "
     "the alternative supply, adds the point and re-wraps the paragraphs it changes "
     "(`build_noise914_cal_2026-12-06.py`), the figure list (`ins_noise914_cal_2026-12-06.json`), the renumbering it "
     "caused (`renumber_noise914_cal_2026-12-06.txt`; old Figures 127–170 became 129–172) and the update of the scripts "
     "and this index (`readme_and_refs_noise914_cal_2026-12-06.py`); the alternative supply in "
     "`Power_supply_noise_test_plan.md`, Section 1 and Appendix 1 (`supply_plan_altpsu_2026-12-06.py`). "
     "The sentence on the adapter added to the power-bank point"),
]

SCRIPT_EDITS = {
    "hires_in_scope.py": [
        ("OOS_lockin_watch.md, Section 5.14, as Eqs. (53)-(59) and Figure 128.",
         "OOS_lockin_watch.md, Section 5.14, as Eqs. (53)-(59) and Figure 130."),
        ("# 4. Figure 50 of the DDC plan (Figure 128 of the main note)",
         "# 4. Figure 50 of the DDC plan (Figure 130 of the main note)"),
    ],
    "scope_fft_budget.py": [
        ("OOS_lockin_watch.md, Section 5.15 (Eqs. 60-65), and its Figure 139.",
         "OOS_lockin_watch.md, Section 5.15 (Eqs. 60-65), and its Figure 141."),
        ('"""Figure 139 of OOS_lockin_watch.md (Section 5.15):', '"""Figure 141 of OOS_lockin_watch.md (Section 5.15):'),
    ],
}


def edit(path, pairs, apply):
    """Single-line replacements, so a file keeps its line endings (scope_fft_budget.py has CRLF)."""
    raw = path.read_bytes()
    if any("\n" in old or "\n" in new for old, new in pairs):
        raise SystemExit("replacements must be single lines")
    text = raw.decode("utf-8")
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"{path.name}: text found {n} times: {old[:70]!r}")
        text = text.replace(old, new)
    return text


def main():
    folder = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    readme = folder / "README.md"
    text = edit(readme, README_EDITS, apply)
    anchor = "| `noise914_ripple_figure.py` |"
    lines = text.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(anchor)]
    if len(hits) != 1:
        raise SystemExit("noise914_ripple_figure.py row not found once")
    if any(ln.startswith("| `noise914_cal_stats.py` |") for ln in lines):
        raise SystemExit("rows already present")
    lines[hits[0] + 1:hits[0] + 1] = NEW_ROWS
    text = "\n".join(lines)
    row = [i for i, ln in enumerate(lines) if ln.startswith("| `noise914_analysis.py` |")][0]
    old_row = lines[row]
    marker = "Arguments are the data folder, the folder of `noise_psd.py`, and the results folder `../runs/noise914_dho914s/`"
    if old_row.count(marker) != 1:
        raise SystemExit("noise914_analysis.py row: arguments sentence not found once")
    text = text.replace(old_row, old_row.replace(
        marker, "It takes only the records RigolDS<range>0 and RigolDS<range>PB0 of the folder; the others belong to "
                "the calibration and supply scripts. " + marker))
    print("README: 6 rows edited, 5 rows added")
    outputs = {readme: text}
    for name, pairs in SCRIPT_EDITS.items():
        outputs[folder / name] = edit(folder / name, pairs, apply)
        print(f"{name}: {len(pairs)} edits")
    if apply:
        for path, t in outputs.items():
            path.write_bytes(t.encode("utf-8"))
        print("written")


if __name__ == "__main__":
    main()
