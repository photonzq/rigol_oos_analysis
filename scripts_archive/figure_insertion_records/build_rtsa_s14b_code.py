"""Build the code-change list for the RTSA plan's later Section 14 figures in flow_rtsa.py: Figure 52 with the MXR's
two IF-magnitude modes (the level mode is the comparison; the edge mode re-arms at a second threshold, a hysteresis
in dB, as an option), take badges for Figures 58 and 59 once the plan made their lessons targets, two new figures for
lessons 13 (every setting and result reachable over SCPI, with range queries) and 14 (the captured I/Q's magnitude in
dBm, from which the level trigger is set), and Figure 8's droop table written by OOS at every change, as the plan's
Section 3 now states.

Usage: python build_rtsa_s14b_code.py <out.json>
"""
import json
import sys
from pathlib import Path

S = "scripts_archive/flow_rtsa.py"
C = []


def ch(old, new, why):
    C.append({"script": S, "old": old, "new": new, "why": why})


ch("the waterfall of traces and saving results. Drawn with flow_style.py; every figure passes its layout check before\n"
   "it is saved. The Section 14 figures use the labelled layout of flow_style.PRESETS, with what each connection\n"
   "carries on its arrow (the names of flow_interfaces.py where one applies).\n",
   "the waterfall of traces, saving results, remote access over SCPI and the captured I/Q's magnitude in dBm. Drawn\n"
   "with flow_style.py; every figure passes its layout check before it is saved. The Section 14 figures use the\n"
   "labelled layout of flow_style.PRESETS, with what each connection carries on its arrow (the names of\n"
   "flow_interfaces.py where one applies).\n",
   "docstring lists the new figures")

ch(r'''    """Section 14: a level trigger on the I/Q samples, I^2 + Q^2 against a threshold at every sample; it starts the
    I/Q capture, drives AUX OUT or marks the time of an event in the waterfall. It does not select frequencies."""
    d = _labelled(4, 3, "Take: decides at every sample instead of once per spectrum, but cannot pick frequencies "
                        "within the span", "good", legend_rows=2)
''',
   r'''    """Section 14: a level trigger on the I/Q samples, I^2 + Q^2 against a threshold at every sample, in the MXR's two
    modes: a level mode, which is the comparison itself, and an edge mode that re-arms only at a second threshold
    (a hysteresis in dB, an option). It starts the I/Q capture, drives AUX OUT or marks the time of an event in the
    waterfall. It does not select frequencies."""
    d = _labelled(4, 3, "Take: decides at every sample, by level or by edge with hysteresis, but cannot pick "
                        "frequencies within the span", "good", legend_rows=2)
''', "Figure 52: both IF-magnitude modes")
ch('''    d.block("reg", 2, 0, "Registers", ["threshold and", "output choice"], role="own")
''', '''    d.block("reg", 2, 0, "Registers", ["two thresholds,", "mode, output"], role="own")
    d.block("edge", 2, 2, "Edge mode", ["re-arms at a", "second level,", "hysteresis in dB"], role="own")
''', "Figure 52: the edge mode's block")
ch('''    d.link("reg", "cmp", sa="b", sb="t", kind="control", label="threshold")
    d.link("cmp", "iq", fa=0.8, kind="control", label="start", label_at=2)
''', '''    d.link("reg", "cmp", sa="b", sb="t", kind="control", label="threshold")
    d.link("edge", "cmp", sa="t", sb="b", kind="optional", label="re-arm\\nthreshold")
    d.link("cmp", "iq", fa=0.8, kind="control", label="start", label_at=2)
''', "Figure 52: the re-arming threshold into the comparison")

ch('''    d = _labelled(4, 2, "Open: proposed as a new target, to decide; a history in host memory and markers on the line "
                        "shown", "open", legend_rows=2)
''', '''    d = _labelled(4, 2, "Take, as a target of the plan: a history in host memory and markers on the line shown",
                  "good", legend_rows=2)
''', "Figure 58: the lesson is a target of the plan")
ch('''    d = _labelled(4, 2, "Open: proposed as a new target, to decide; each file carries its settings and the frequency "
                        "the NCO realises", "open", legend_rows=2, legend_ncol=2)
''', '''    d = _labelled(4, 2, "Take, as a target of the plan: each file carries its settings and the frequency the NCO "
                        "realises", "good", legend_rows=2, legend_ncol=2)
''', "Figure 59: the lesson is a target of the plan")

ch('''    d.block("tab", 3, 1, "Droop table", [r"$C$ entries of 16 bits,", "about 200 LUTs, no", "DSP; may hold the",
                                         "analog response"], role="memory")
''', '''    d.block("tab", 3, 1, "Droop table", [r"$C$ entries of 16 bits,", "about 200 LUTs;", "OOS writes it on",
                                         "every change"], role="memory")
''', "Figure 8: OOS computes and writes the table at every change (plan Section 3)")

NEW = r'''

def s14_remote():
    """Section 14, lesson 13: every setting and every result reachable remotely through OOS's SCPI server, with a
    query for the valid range of each setting."""
    d = _labelled(4, 2, "Take: every setting and result reachable over SCPI, each setting with a query for its valid "
                        "range", "good", legend_rows=3, legend_ncol=2)
    d.block("pc", 0, 0, "Computer", ["scripts and", "programs"], role="host")
    d.block("scpi", 1, 0, "SCPI server", ["in OOS"], role="soft")
    d.block("set", 2, 0, "Settings", ["values and", "valid ranges"], role="soft")
    d.block("reg", 3, 0, "Registers", ["of the FPGA", "image"], role="own")
    d.block("res", 1, 1, "Results", ["map, traces,", "I/Q, counts"], role="soft")
    d.block("dma", 2, 1, "PCIe DMA", ["streams to", "the RK3399"], role="port")
    d.block("fpga", 3, 1, "FPGA image", ["map engines,", "traces, I/Q"], role="own")
    d.link("pc", "scpi", both=True, label="SCPI over\nthe network")
    d.link("scpi", "set", both=True, label="set, read,\nrange query")
    d.iface("set", "reg", I.REGS)
    d.link("reg", "fpga", sa="b", sb="t", kind="control", label="settings", label_side="left")
    d.iface("fpga", "dma", I.PACKETS, sa="l", sb="r")
    d.link("dma", "res", sa="l", sb="r", label="results")
    d.link("res", "scpi", sa="t", sb="b", label="results\non query", label_side="left")
    return d


def s14_iqmag():
    """Section 14, lesson 14: after an I/Q capture, OOS draws the record's magnitude in dBm against time, so that the
    level trigger's threshold is set from what the instrument itself shows."""
    d = _labelled(4, 2, "Take: the level trigger is set from the captured record's magnitude in dBm", "good",
                  legend_rows=2)
    d.block("cap", 0, 0, "I/Q capture", ["a record", "in DDR3"], role="own")
    d.block("dma", 1, 0, "PCIe DMA", ["record to", "the RK3399"], role="port")
    d.block("plot", 2, 0, "Magnitude", [r"$I^2 + Q^2$ in dBm", "against time"], role="soft")
    d.block("scr", 3, 0, "Screen", ["the user reads", "a level"], role="soft")
    d.block("lt", 3, 1, "Level trigger", ["threshold", "in dBm"], role="own")
    d.link("cap", "dma", label="I/Q\nrecord")
    d.link("dma", "plot", label="I/Q\nsamples")
    d.link("plot", "scr", label="plot")
    d.link("scr", "lt", sa="b", sb="t", kind="control", label="threshold", label_side="left")
    d.link("lt", "cap", sa="l", sb="b", kind="control", label="starts the next record")
    return d


DIAGRAMS = {
'''
ch("    return d\n\n\nDIAGRAMS = {\n", "    return d" + NEW, "Figures 60 and 61: lessons 13 and 14")
ch('    "rt_save": s14_save,\n}\n', '    "rt_save": s14_save,\n    "rt_remote": s14_remote,\n    "rt_iqmag": s14_iqmag,\n}\n',
   "register the two new figures")

Path(sys.argv[1]).write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(C), "changes")
