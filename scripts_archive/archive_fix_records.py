"""Copy the records of the consistency fixes of 26 Nov 2026 (the reviewed fix lists and the scripts that built,
reviewed and applied them) into scripts_archive/consistency_fix_records/, one folder per note, with the absolute
folder paths inside the scripts replaced by the placeholders <notes folder> and <work folder>.

Usage: python archive_fix_records.py <work_dir> <notes_dir>
  work_dir   the working folder that holds fixjson/ and the helper scripts
  notes_dir  the notes' folder (Rigol_OOS_watch); its absolute spelling is replaced in the copies
The folders are arguments so that this archived copy holds no machine-specific paths.
"""

import os
import re
import shutil
import sys

work, notes = sys.argv[1:3]
dest = os.path.join(notes, "scripts_archive", "consistency_fix_records")

GROUPS = {
    "common": ["apply_code_changes.py"],
    "main_note": ["fixjson/main.json", "fixjson/main_figures.json", "build_main_fixes.py", "build_main_figures.py",
                  "verify_main_json.py", "posttext.py", "dump_lines.py", "diff_note.py"],
    "ddc_plan": ["fixjson/ddc.json", "fixjson/ddc_reviewed.json", "fixjson/ddc_words.json", "fixjson/ddc_figures.json",
                 "review_ddc.py", "work_ddcfix/build_ddc_fixes.py", "work_ddcfix/build_ddc_figures.py",
                 "work_ddcfix/ddcfix_check_numbers.py"],
    "lockin_plan": ["fixjson/lockin.json", "fixjson/lockin_reviewed.json", "fixjson/lockin_figures.json",
                    "fixjson/lockin_scripts.json", "fixjson/lockin_docstrings.json", "review_lockin.py",
                    "lockin_check/build_fixes.py", "lockin_check/check_budget.py", "lockin_check/measure_labels.py"],
    "tagging_plan": ["fixjson/tagging.json", "fixjson/tagging_figures.json", "fixjson/tagging_figures_extra.json",
                     "fixjson/edits_a.py", "fixjson/edits_b.py", "fixjson/figs_a.py", "fixjson/figs_b.py",
                     "fixjson/run_text.py", "fixjson/run_figs.py"],
    "rtsa_plan": ["fixjson/rtsa.json", "fixjson/rtsa_reviewed.json", "fixjson/rtsa_figures.json",
                  "fixjson/rtsa_figures_reviewed.json", "fixjson/rtsa_scripts.json", "fixjson/rtsa_scripts_reviewed.json",
                  "review_rtsa.py", "work/build_rtsa_fixes.py", "work/build_script_fixes.py", "work/check_after.py",
                  "work/check_numbers.py", "work/wraptool.py"],
}


def spellings(path):
    p = os.path.abspath(path)
    forms = {p, p.replace("\\", "/"), p.replace("/", "\\")}
    return sorted(forms, key=len, reverse=True)


def sanitise(text):
    for form in spellings(work):
        text = text.replace(form, "<work folder>")
    for form in spellings(notes):
        text = text.replace(form, "<notes folder>")
    # a path split over two string literals keeps its user-specific head; replace any such head as well
    text = re.sub(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\"']+[\\/]+AppData[\\/][^\"']*", "<work folder>/", text)
    return text


count = 0
for group, files in GROUPS.items():
    os.makedirs(os.path.join(dest, group), exist_ok=True)
    for rel in files:
        src = os.path.join(work, rel)
        out = os.path.join(dest, group, os.path.basename(rel))
        if rel.endswith(".py"):
            with open(src, encoding="utf-8") as fh:
                text = sanitise(fh.read())
            with open(out, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
        else:
            shutil.copyfile(src, out)
        count += 1
print(f"copied {count} files into {len(GROUPS)} folders")
