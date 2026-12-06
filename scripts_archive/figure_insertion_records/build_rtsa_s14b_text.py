"""Build the note changes for the RTSA plan's later Section 14 figures: Figure 52's caption gains the MXR's two
IF-magnitude modes (for apply_text_fixes.py), and Figures 60 and 61 for lessons 13 and 14 go in after Figure 59 (for
insert_and_renumber_figures.py). Figures 54-59 already follow the table of lessons, so the new figures are anchored on
Figure 59's caption, which keeps them after it; they are cited in the table's column "Where it lands in this plan".

Usage: python build_rtsa_s14b_text.py <RTSA_implementation_plan.md> <out folder>
Writes s14b_caption.json (archived as rtsa_s14b_caption.json) and ins_rtsa_s14b.json.
"""
import json
import sys
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
out = Path(sys.argv[2])
assert "\r\n" not in note

cap_old = ("It does not select frequencies within the span. Threshold, comparison, hold-off and selection take 100 LUTs. "
           "Script: `scripts_archive/flow_rtsa.py`.*")
cap_new = ("It does not select frequencies within the span. Threshold, comparison, hold-off and selection take 100 LUTs. "
           "The MXR's version has two modes, both set in dBm: the level mode is this comparison, and the edge mode "
           "(dotted) compares with a second, re-arming threshold while the trigger is disarmed, a hysteresis in dB, for "
           "100 LUTs and 100 flip-flops more with the allowance, which the cost table leaves out "
           "(`scripts_archive/rtsa_interface_costs.py`). Script: `scripts_archive/flow_rtsa.py`.*")
assert note.count(cap_old) == 1
fixes = [{"id": "F52", "find": cap_old, "replace": cap_new,
          "why": "the MXR's two IF-magnitude modes, as the level-trigger paragraph of Section 14 states them"}]

row13 = "| OOS's SCPI server (main note Section 5.7) |"
row14 = "| the host, after an I/Q capture of Step 4 (F2, H1) |"
for r in (row13, row14):
    assert note.count(r) == 1, r
anchor = "*Figure 59. Saving results"
assert note.count(anchor) == 1
SCRIPT = " Script: `scripts_archive/flow_rtsa.py`."
ins = [
    {"anchor": anchor, "key": "rem", "image": "figures/flow/rt_remote.png",
     "caption": "Remote access (Section 14, lesson 13): a computer reaches every setting and every result through "
                "OOS's SCPI server (main note Section 5.7), which sets and reads the settings, answers for each one a "
                "query of its valid range, and returns the results that the FPGA image streams through the PCIe DMA: "
                "the density map, the traces, I/Q records and counts. The MXR's analyser offers only its mode, span "
                "and centre frequencies remotely (programmer's guide pp. 504–507, 1534). Host only." + SCRIPT,
     "cite": [[row13, "| OOS's SCPI server (main note Section 5.7; Figure @rem@) |"]]},
    {"anchor": anchor, "key": "iqmag", "image": "figures/flow/rt_iqmag.png",
     "caption": "The captured I/Q's magnitude against time (Section 14, lesson 14): after an I/Q capture of Step 4 "
                "(design points F2 and H1), OOS reads the record through the PCIe DMA and draws $I^2 + Q^2$ in dBm "
                "against time, so that the level trigger's threshold (Figure 52) is set from what the instrument "
                "itself shows, and the trigger then starts the next record. The MXR leaves this view to the VSA "
                "software (programmer's guide p. 1599). Host only." + SCRIPT,
     "cite": [[row14, "| the host, after an I/Q capture of Step 4 (F2, H1; Figure @iqmag@) |"]]},
]
(out / "s14b_caption.json").write_text(json.dumps(fixes, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "ins_rtsa_s14b.json").write_text(json.dumps(ins, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(fixes), "caption fix,", len(ins), "figures")
