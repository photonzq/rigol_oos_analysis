"""Build the code-change list that brings the tagging plan's flow diagrams (Figures 13, 16, 19, 21, 25-28) and the
DDC plan's Figure 32 to the numbers and wording of the tagging plan's fix of its four open gaps (26 Nov 2026):
CFD 650 LUTs / 1,000 flip-flops with a delay line per sample position and an 8:1 selection; merger 1,500 LUTs /
2,300 flip-flops with the AUX OUT test on 16-bit clock counts, W = 0-255 clocks; histograms 1,800 LUTs with two
start-stop units and one cross-correlation unit, bins 2^s tau0 (s = 0-15); snippets 450 LUTs, bit set only when both
FIFOs have room; T1 77 %, T3 LUTs 78 %, D1 57 %; D4 37,118 LUTs (80 %), tight.

Usage: python build_tagging_fig_changes.py <scripts_archive folder> <out.json>
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])
src = {name: (root / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
       for name in ("flow_tagging.py", "flow_ddc.py")}
changes = []


def ch(name, old, new):
    n = src[name].count(old)
    assert n == 1, (name, n, old[:90])
    changes.append({"script": f"scripts_archive/{name}", "old": old, "new": new})


T = "flow_tagging.py"

# Figure 28, tt_arch_own: the dedicated image D2 (and D1)
ch(T, '"scope, fits at 56 % and 68 %", verdict_kind="good")',
   '"scope, fits at 57 % and 68 %", verdict_kind="good")')
ch(T, 'd.block("cfd", 1, 0, "CFD", ["800 LUTs,", "8 DSP slices"])',
   'd.block("cfd", 1, 0, "CFD", ["650 LUTs,", "8 DSP slices"])')
ch(T, 'd.block("mrg", 4, 0, "Merger", ["and time base:", "1,350 LUTs,", "2 BRAM36"])',
   'd.block("mrg", 4, 0, "Merger", ["and time base:", "1,500 LUTs,", "2 BRAM36"])')
ch(T, 'd.block("p1", 2, 1, "Snippets", ["400 LUTs,", "2.5 BRAM36"])',
   'd.block("p1", 2, 1, "Snippets", ["450 LUTs,", "2.5 BRAM36"])')
ch(T, 'd.block("hist", 4, 1, "Histograms", ["1,600 LUTs,", "13 BRAM36"])',
   'd.block("hist", 4, 1, "Histograms", ["1,800 LUTs,", "13 BRAM36"])')

# Figures 25-27, the scope images T1-T3
ch(T, 'd.block("cfd", 1, 1, "CFD", ["added in T2:", "800 LUTs,", "8 DSP slices"])',
   'd.block("cfd", 1, 1, "CFD", ["added in T2:", "650 LUTs,", "8 DSP slices"])')
ch(T, 'd.block("mrg", 3 + c, 1, "Merger", ["and time base:", "1,350 LUTs,", "2 BRAM36"])',
   'd.block("mrg", 3 + c, 1, "Merger", ["and time base:", "1,500 LUTs,", "2 BRAM36"])')
ch(T, 'd.block("p1", 1 + c, 2, "Snippets", ["400 LUTs,", "2.5 BRAM36"])',
   'd.block("p1", 1 + c, 2, "Snippets", ["450 LUTs,", "2.5 BRAM36"])')
ch(T, 'd.block("hist", 3 + c, 2, "Histograms", ["1,600 LUTs,", "13 BRAM36"])',
   'd.block("hist", 3 + c, 2, "Histograms", ["1,800 LUTs,", "13 BRAM36"])')
ch(T, 'histograms and snippets, at 76 % of the LUTs and "',
   'histograms and snippets, at 77 % of the LUTs and "')
ch(T, 'block RAM binds at 79 BRAM36 (83 %), LUTs at 77 %"',
   'block RAM binds at 79 BRAM36 (83 %), LUTs at 78 %"')

# Figure 16, tt_merge_tb
ch(T, 'verdict="Adopted: 1,350 LUTs, 2,100 flip-flops and 2 BRAM36; one tag per clock, i.e. 156 M tags/s",',
   'verdict="Adopted: 1,500 LUTs, 2,300 flip-flops and 2 BRAM36; one tag per clock, i.e. 156 M tags/s",')
ch(T, 'd.block("aux", 2, 0, "AUX OUT logic", ["coincidence", "pulse"])',
   'd.block("aux", 2, 0, "AUX OUT logic", ["coincidence of", "16-bit counts,", r"$W$ = 0–255 clocks"])')

# Figure 19, tt_histograms: two start-stop units and one cross-correlation unit
m = re.search(r"def histograms\(\):\n.*?\n    return d\n", src[T], re.S)
old_hist = m.group(0)
assert old_hist.count("def ") == 1
new_hist = '''def histograms():
    d = Diagram(6, 4, cell_w=1.02, cell_h=0.70, gap_x=0.24, gap_y=0.30,
                verdict="Adopted: 1,800 LUTs and 13 BRAM36; they see every detected event up to 156 M events/s",
                verdict_kind="good")
    d.block("mo", 0, 0, "Merger output", ["every tag,", "before the", "elastic FIFO"], rowspan=4)
    d.block("ss", 1, 0, "Start–stop units", ["two: each stop with the latest", "start, held in a 58-bit register"],
            colspan=2)
    d.block("cc", 1, 1, "Cross-correlation unit", ["each stop with every start in range,",
                                                   "from a history of 64 starts; a pair",
                                                   "walker behind a FIFO of 16 stops"], colspan=2)
    d.block("df", 3, 0, "Difference", ["58 bit, in", "each unit"], rowspan=2)
    d.block("bi", 4, 0, "Binning", [r"bins $2^{s}\\tau_0$,", r"$s$ = 0–15;", "32-bit increment", "with forwarding"],
            rowspan=2)
    d.block("bins", 5, 0, "Bins", ["4,096 × 32 bit", "in each of", "three units"], role="memory", rowspan=2)
    d.block("rate", 1, 2, "Rate counters", [])
    d.block("host", 5, 2, "Host software", ["reads through", "the DMA"], role="soft")
    d.block("aux", 1, 3, "AUX OUT logic", [r"$W$ = 0–255 clocks", "counted with the", "merger block"])
    d.block("auxo", 2, 3, "AUX OUT", ["pulse"], role="port")
    for r, k in enumerate(("ss", "cc", "rate", "aux")):
        d.link("mo", k, fa=_fr(d, "mo", _cy(d, r)))
    d.link("ss", "df", fb=_fr(d, "df", _cy(d, 0)))
    d.link("cc", "df", fb=_fr(d, "df", _cy(d, 1)))
    d.link("df", "bi")
    d.link("bi", "bins", both=True)
    d.link("bins", "host", sa="b", sb="t")
    d.link("rate", "host")
    d.link("aux", "auxo")
    return d
'''
ch(T, old_hist, new_hist)

# Figure 21, tt_snippets
ch(T, 'verdict="Fits beside the scope (T1): 400 LUTs and 2.5 BRAM36, for selected events only",',
   'verdict="Fits beside the scope (T1): 450 LUTs and 2.5 BRAM36, for selected events only",')
ch(T, 'd.block("ro", 3, 0, "Read-out", ["16-bit samples:", "72 B or 264 B", "with the tag"])',
   'd.block("ro", 3, 0, "Read-out", ["16-bit samples:", "72, 136 or 264 B", "with the tag"])')
ch(T, '    d.block("tag", 1, 2, "Main tag", ["snippet bit set"])\n',
   '    d.block("tag", 1, 2, "Main tag", ["snippet bit set", "if both FIFOs", "have room"])\n'
   '    d.block("drop", 2, 2, "No room", ["dropped, bit left", "clear; counted in", "the heartbeats"])\n')
ch(T, '    d.link("sel", "tag", sa="b", sb="t", kind="control")\n    return d\n',
   '    d.link("sel", "tag", sa="b", sb="t", kind="control")\n'
   '    dr = d.blocks["drop"]\n'
   '    ym = sel.y - d.gy / 2\n'
   '    d.link("sel", "drop", sa="b", sb="t", fa=0.85, kind="control",\n'
   '           via=[(sel.x + 0.85 * sel.w, ym), (dr.x + dr.w / 2, ym)])\n'
   '    return d\n')

# Figure 13, tt_cfd
ch(T, 'cell_h=0.74, gap_x=0.24, gap_y=0.40, top_extra=0.26,\n'
      '                verdict="Optional: 800 LUTs, 600 flip-flops and 8 DSP slices, one multiplier per sample; T2 with it "\n'
      '                        "still fits", verdict_kind="good")',
   'cell_h=0.74, gap_x=0.24, gap_y=0.40, top_extra=0.26,\n'
   '                verdict="Optional: 650 LUTs, 1,000 flip-flops and 8 DSP slices, one multiplier per sample; T2 with it "\n'
   '                        "fits at 78 %", verdict_kind="good")')
ch(T, 'd.block("dly", 1, 0, "Delay select", ["eight of 16 : 1,", r"gives $v_{k-D}$"])',
   'd.block("dly", 1, 0, "Delay lines", ["one per position,", "host-set tap,", "8 : 1 selection:",\n'
   '                                        r"$D$ = 1–16"])')

# DDC plan Figure 32, ddc_point_d4
ch("flow_ddc.py",
   '"Fits: 79 % of the LUTs (36,718), at the edge; 43 DSP slices, 27 %; 72 BRAM36, 76 %", "good")',
   '"Tight: 80 % of the LUTs (37,118); 43 DSP slices, 27 %; 72 BRAM36, 76 %; fits at 73.5 % with the "\n'
   '                      "digitizer\'s adders in DSP slices", "limited")')

out.write_text(json.dumps(changes, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(changes), "changes")
