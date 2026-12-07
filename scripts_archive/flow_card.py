"""Flow diagrams of the main note's Section 5.16 (sharing the SD card with the stock system), drawn with flow_style.py.

One figure per design: the card map (who owns which part of the card), how a power-on chooses between the two
systems, the proposed single release file (.GEL) with its three doors, the rejected installation of a Rigol firmware
.GEL inside OOS, and the proposed ways back to the stock system. The images carry no numbers; the captions give them.

Usage: python flow_card.py <output folder>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flow_style as fs  # noqa: E402
from flow_style import COLORS, Diagram  # noqa: E402

# roles and line kinds of this section (added to the shared tables at run time; flow_style.py itself is unchanged)
fs.ROLES["stockarea"] = ("Stock system's part, never written by OOS", COLORS["grey_accent"],
                         fs._tint(COLORS["grey_accent"], 0.86), "-")
fs.ROLES["switcharea"] = ("Stock part whose magic OOS sets: the switch", COLORS["warm_accent"],
                          fs._tint(COLORS["warm_accent"], 0.86), "-")
fs.ROLES["readarea"] = ("Stock part OOS reads, never writes", COLORS["teal_accent"],
                        fs._tint(COLORS["teal_accent"], 0.86), "-")
fs.ROLES["oosarea"] = ("OOS's part, or a step of OOS", COLORS["cool_accent"], fs._tint(COLORS["cool_accent"], 0.86),
                       "-")
fs.ROLES["step"] = ("Step or choice", COLORS["primary"], fs._tint(COLORS["primary"], 0.90), "-")
fs.ROLES["stockstep"] = ("Stock system: running, or one of its steps", COLORS["grey_accent"],
                         fs._tint(COLORS["grey_accent"], 0.86), "-")
fs.ROLES["outside"] = ("Outside the scope: a file, stick or computer", COLORS["purple_accent"],
                       fs._tint(COLORS["purple_accent"], 0.88), "-")
fs.LINES["seq"] = ("Order of steps", COLORS["neutral"], "-")
fs.LINES["fallback"] = ("Fallback when an image is refused", COLORS["warm_accent"], (0, (5, 2)))

GRID = dict(cell_w=1.56, gap_x=0.24)


def card_map():
    d = Diagram(4, 3, cell_h=0.86, gap_y=0.36, legend_rows=3, legend_ncol=2,
                verdict="Existing: what OOS and the stock system each own", verdict_kind="good", **GRID)
    d.block("ldr", 0, 0, "Loader and tables", ["SPL, partition table,", "U-Boot, TF-A, misc"], role="stockarea")
    d.block("krn", 1, 0, "resource, kernel", ["stock device tree,", "stock Linux kernel"], role="stockarea")
    d.block("boot", 2, 0, "boot", ["stock ramdisk; its", "magic is the switch"], role="switcharea")
    d.block("rec", 3, 0, "recovery", ["the OOS image: kernel,", "tree, initramfs"], role="oosarea")
    d.block("bk1", 0, 1, "backup, start", ["copy of the stock boot:", "the last fallback"], role="oosarea")
    d.block("bk2", 1, 1, "backup, middle", ["rollback slot: the", "previous OOS image"], role="oosarea")
    d.block("bk3", 2, 1, "backup, end", ["/oos: settings, setups,", "OOS calibration, keys"], role="oosarea")
    d.block("sys", 3, 1, "Android partitions", ["cache, system,", "metadata and others"], role="stockarea")
    d.block("rig", 0, 2, "rigol", ["Rigol apps, FPGA files,", "calibration, licences"], role="readarea")
    d.block("usr", 1, 2, "userdata", ["Android data"], role="stockarea")
    d.block("fpga", 2, 2, "FPGA flash", ["on the board: the stock", "image, which OOS starts"], role="readarea")
    d.block("res", 3, 2, "Rescue set", ["on the install stick:", "stock recovery, boot,", "card head, calibration"],
            role="outside")
    return d


def power_on():
    d = Diagram(4, 3, cell_w=1.24, cell_h=0.70, gap_x=0.62, gap_y=0.46, legend_rows=3, legend_ncol=2,
                verdict="Existing: how a power-on chooses between the two systems", verdict_kind="good")
    d.block("on", 0, 0, "Power on", ["stock loader runs"], role="step")
    d.block("chk", 1, 0, "Loader checks", ["boot: magic, hash"], role="step")
    d.block("stk", 2, 0, "Stock starts", ["Android as shipped"], role="stockstep")
    d.block("rec", 1, 1, "Loader tries", ["recovery: checks", "the OOS image"], role="step")
    d.block("oos", 2, 1, "OOS starts", ["first program sets", "the magic back"], role="oosarea")
    d.block("per", 3, 1, "Persist mode", ["confirmed start:", "switch set again"], role="oosarea")
    d.block("bak", 1, 2, "Loader tries", ["backup: the stock", "copy starts"], role="stockstep")
    d.link("on", "chk", kind="seq")
    d.link("chk", "stk", kind="seq", label="KRNL")
    d.link("chk", "rec", sa="b", sb="t", kind="seq", label="OOSK", label_side="right")
    d.link("rec", "oos", kind="seq", label="accepted")
    d.link("oos", "per", kind="seq", label="if chosen")
    d.link("rec", "bak", sa="b", sb="t", kind="fallback", label="refused", label_side="right")
    return d


def one_package():
    d = Diagram(4, 3, cell_h=0.70, gap_y=0.40, legend_rows=2, legend_ncol=2,
                verdict="Proposed for our fork: the .GEL as the only release file", verdict_kind="good", **GRID)
    d.block("gel", 0, 0, "Release: one .GEL", ["gzip tar: script,", "updater tool and", "signed package"],
            role="outside", rowspan=3)
    d.block("s1", 1, 0, "Stock update", ["Storage > Upgrade"], role="stockstep")
    d.block("s2", 2, 0, "Script as root", ["saves calibration,", "calls the updater"], role="oosarea")
    d.block("s3", 3, 0, "First install", ["model check, rescue", "set, fallback, switch"], role="oosarea")
    d.block("o1", 1, 1, "Fork's updater", ["web page, SSH, stick"], role="oosarea")
    d.block("o2", 2, 1, "Unwrap", ["signed package only,", "bounded; no script"], role="oosarea")
    d.block("o3", 3, 1, "Update as now", ["checks, kexec trial,", "rollback slot"], role="oosarea")
    d.block("h1", 1, 2, "Card tool", ["on a computer,", "unwraps the same way"], role="outside")
    d.block("h2", 2, 2, "Second card", ["image written in", "a card reader"], role="outside")
    g = d.blocks["gel"]
    for first in ("s1", "o1", "h1"):
        b = d.blocks[first]
        d.link("gel", first, fa=(b.y + b.h / 2 - g.y) / g.h, kind="seq")
    d.link("s1", "s2", kind="seq")
    d.link("s2", "s3", kind="seq")
    d.link("o1", "o2", kind="seq")
    d.link("o2", "o3", kind="seq")
    d.link("h1", "h2", kind="seq")
    return d


def stock_gel_in_oos():
    d = Diagram(4, 2, cell_h=0.72, gap_y=0.42, legend_rows=2, legend_ncol=2,
                verdict="Rejected: running a Rigol firmware .GEL inside OOS", verdict_kind="bad", **GRID)
    d.block("rg", 0, 0, "Rigol firmware .GEL", ["gzip tar: Rigol apps,", "update scripts"], role="outside",
            rowspan=2)
    d.block("un", 1, 0, "OOS unpacks it", ["and runs its script"], role="oosarea")
    d.block("sh", 2, 0, "Needs Android", ["its shell and package", "manager: not in OOS"], role="problem")
    d.block("ap", 3, 0, "Installs Rigol apps", ["into an Android", "that is not running"], role="problem")
    d.block("fl", 2, 1, "Writes stock parts", ["FPGA flash and /rigol,", "never written by OOS"], role="problem")
    d.block("hf", 3, 1, "May stop halfway", ["stock firmware left", "half updated"], role="problem")
    r = d.blocks["rg"]
    u = d.blocks["un"]
    d.link("rg", "un", fa=(u.y + u.h / 2 - r.y) / r.h, kind="seq")
    d.link("un", "sh", kind="seq")
    d.link("sh", "ap", kind="seq")
    f = d.blocks["fl"]
    d.link("un", "fl", sa="b", sb="l", kind="seq", via=[(u.x + u.w / 2, f.y + f.h / 2)])
    d.link("fl", "hf", kind="seq")
    return d


def ways_back():
    d = Diagram(4, 3, cell_h=0.70, gap_y=0.40, legend_rows=3, legend_ncol=2,
                verdict="Proposed for our fork: the ways back to the stock system", verdict_kind="good", **GRID)
    d.block("ch", 0, 0, "Owner chooses", ["in OOS; a warning", "before the removal"], role="step", rowspan=3)
    d.block("a1", 1, 0, "Start stock once", ["switch set to stock"], role="oosarea")
    d.block("a2", 2, 0, "Stock runs", ["OOS kept on the card"], role="stockstep")
    d.block("b1", 1, 1, "Remove OOS", ["stock recovery back", "from the rescue set"], role="oosarea")
    d.block("b2", 2, 1, "Clear backup", ["optional: stock copy,", "rollback slot, /oos"], role="oosarea")
    d.block("b3", 3, 1, "Stock as shipped", ["card as before; stock", "calibration untouched"], role="stockstep")
    d.block("c1", 1, 2, "Rigol .GEL in OOS", ["recognised; stock", "selected for next start"], role="oosarea")
    d.block("c2", 2, 2, "Storage > Upgrade", ["in the stock system"], role="stockstep")
    d.block("c3", 3, 2, "OOS afterwards", ["untried: depends on", "what the update writes"], role="problem")
    c = d.blocks["ch"]
    for first in ("a1", "b1", "c1"):
        b = d.blocks[first]
        d.link("ch", first, fa=(b.y + b.h / 2 - c.y) / c.h, kind="seq")
    d.link("a1", "a2", kind="seq")
    d.link("b1", "b2", kind="seq")
    d.link("b2", "b3", kind="seq")
    d.link("c1", "c2", kind="seq")
    d.link("c2", "c3", kind="seq")
    return d


FIGS = {
    "mn_5_16_card_map": card_map,
    "mn_5_16_power_on": power_on,
    "mn_5_16_one_package": one_package,
    "mn_5_16_stock_gel_in_oos": stock_gel_in_oos,
    "mn_5_16_ways_back": ways_back,
}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    bad = []
    for name, fn in FIGS.items():
        print(name)
        d = fn()
        d.legend()
        probs = d.save(out / name, strict=False)
        if probs:
            bad.append(name)
    if bad:
        raise SystemExit(f"layout problems in: {', '.join(bad)}")
