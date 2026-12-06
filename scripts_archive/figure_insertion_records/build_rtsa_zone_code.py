"""Build the code-change list that adds the flow diagram of the RTSA plan's MXR-style zone trigger (Section 14) to
flow_rtsa.py, in the format of trial_render.py and consistency_fix_records/common/apply_code_changes.py.

The diagram follows the plan's text of the zone-trigger block: eight zones in bin and level, "must intersect" or
"must not intersect", ANDed (Eq. 30 of the plan); per bin and zone two index and two level comparisons and a sticky
flag; a 12-bit copy of Eq. (6)'s level taken before it is clipped to the map's rows; the host converts the zones the
user draws into bin indices and level codes; the trigger fires the I/Q capture and can leave on AUX OUT, as the mask
trigger does (Section 10, Step 4); one decision per spectrum; costs 700-1,300 LUTs, no DSP48E1 or BRAM36.

Usage: python build_rtsa_zone_code.py <out.json>
"""
import json
import sys
from pathlib import Path

S = "scripts_archive/flow_rtsa.py"

DOC_OLD = ("options; the scattered-increment benchmark, the offline prototype and the POI test; the I/Q capture, the mask "
           "trigger\nand the traces; the MHO900. Drawn with flow_style.py; every figure passes its layout check before it "
           "is saved.\n")
DOC_NEW = ("options; the scattered-increment benchmark, the offline prototype and the POI test; the I/Q capture, the mask "
           "trigger\nand the traces; the MHO900; the MXR-style zone trigger of Section 14. Drawn with flow_style.py; every "
           "figure passes\nits layout check before it is saved. The zone trigger uses the labelled layout of "
           "flow_style.PRESETS, with the\ninterface of every connection on its arrow (the names of flow_interfaces.py "
           "where one applies).\n")

IMP_OLD = "from flow_style import FONT_SIZE, LINES, ROLES, Diagram, preview  # noqa: E402\n"
IMP_NEW = ("import flow_interfaces as I  # noqa: E402\n"
           "from flow_style import FONT_SIZE, LINES, PRESETS, ROLES, Diagram, preview  # noqa: E402\n")

FN_OLD = '    d.link("load", "cap", sa="t", sb="b", kind="control")\n    return d\n\n\nDIAGRAMS = {\n'
FN_NEW = '    d.link("load", "cap", sa="t", sb="b", kind="control")\n    return d\n\n\n' + r'''def _labelled(cols, rows, verdict, kind, **kw):
    """Diagram in the "labelled" layout of flow_style.PRESETS, which leaves room for a two-line interface label on
    every arrow; the same helper as in flow_main_a.py."""
    p = dict(PRESETS["labelled"])
    p.update(kw)
    return Diagram(cols, rows, verdict=verdict, verdict_kind=kind, **p)


def zone_trigger():
    """Section 14, the MXR-style zone trigger: eight zones in bin and level, each "must intersect" or "must not
    intersect", tested on every bin with a 12-bit copy of the level taken before the row is clipped, and ANDed once
    per spectrum. The host writes the zone edges as bin indices and level codes. Costs from rtsa_zone_trigger.py."""
    d = _labelled(4, 3, "Fits in every design point: eight zones for 700–1,300 LUTs, no DSP or BRAM; decides once per "
                        "spectrum", "good", legend_rows=2)
    d.block("fft", 0, 1, "FFT", ["one or two", "engines"], role="own")
    d.block("lev", 1, 1, "Level in dB", [r"$10\,\log_{10}|X|^2$", "per bin"], role="own")
    d.block("zt", 2, 1, "Zone tests", ["8 zones: bin and", "level in range,", "sticky hit flag"], role="own")
    d.block("trig", 3, 1, "Trigger", ["AND over the", "enabled zones"], role="own")
    d.block("map", 1, 2, "Density map", ["as in options", "F, H and P"], role="own")
    d.block("iq", 3, 2, "I/Q capture", ["pre- and post-", "trigger record"], role="own")
    d.block("reg", 2, 0, "Zone registers", ["bin and level", "edges, must or", "must not, enable"], role="own")
    d.block("oos", 1, 0, "OOS", ["converts drawn", "zones to bins", "and level codes"], role="soft")
    d.block("aux", 3, 0, "AUX OUT", ["FPGA output,", "3.3 V buffer"], role="port")
    d.link("fft", "lev", label="1 or 2 bins\nper clock")
    d.link("lev", "zt", label="12-bit copy\nper bin")
    d.link("zt", "trig", label="8 hit flags\nper spectrum")
    d.link("lev", "map", sa="b", sb="t", label="row, clipped\nper bin")
    d.iface("oos", "reg", I.REGS)
    d.link("reg", "zt", sa="b", sb="t", kind="control", label="edges, flags\nper zone")
    d.link("trig", "iq", sa="b", sb="t", kind="control", label="trigger\nper spectrum", label_side="left")
    d.link("trig", "aux", sa="t", sb="b", kind="optional", label="trigger\nper spectrum", label_side="left")
    return d


DIAGRAMS = {
'''

REG_OLD = '    "rt_mho": mho,\n}\n'
REG_NEW = '    "rt_mho": mho,\n    "rt_zone": zone_trigger,\n}\n'

changes = [
    {"script": S, "old": DOC_OLD, "new": DOC_NEW, "why": "docstring lists the new figure"},
    {"script": S, "old": IMP_OLD, "new": IMP_NEW, "why": "labelled preset and named interfaces"},
    {"script": S, "old": FN_OLD, "new": FN_NEW, "why": "zone-trigger diagram, RTSA plan Section 14"},
    {"script": S, "old": REG_OLD, "new": REG_NEW, "why": "register the figure as rt_zone"},
]
Path(sys.argv[1]).write_text(json.dumps(changes, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(changes), "changes")
