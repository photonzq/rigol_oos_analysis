"""Flow diagrams of Power_supply_noise_test_plan.md (one figure per design or set-up), drawn with flow_style.py.

The power path of the DHO on its USB-PD adapter, the USB PD exchange, the cable designs considered for a bench
supply (chosen, rejected), the test bench, the ripple measurement and injection, the filter test and the decision
flow. The images carry no numbers; the captions give them.

Usage: python flow_power_test.py <output folder>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flow_style as fs  # noqa: E402
from flow_style import COLORS, Diagram  # noqa: E402

# roles and line kinds of this note (added to the shared tables at run time; flow_style.py itself is unchanged)
fs.ROLES["supply"] = ("Power source (adapter, power bank, bench supply)", COLORS["brown_accent"],
                      fs._tint(COLORS["brown_accent"], 0.86), "-")
fs.ROLES["scope"] = ("Inside the scope (stock hardware)", COLORS["grey_accent"], fs._tint(COLORS["grey_accent"], 0.86),
                     "-")
fs.ROLES["meas"] = ("Measurement or stimulus", COLORS["purple_accent"], fs._tint(COLORS["purple_accent"], 0.88), "-")
fs.ROLES["step"] = ("Step or outcome", COLORS["primary"], fs._tint(COLORS["primary"], 0.90), "-")
fs.ROLES["earth"] = ("Protective earth", COLORS["cool_accent"], fs._tint(COLORS["cool_accent"], 0.86), "-")
fs.LINES["power"] = ("Power: VBUS and its return", COLORS["warm_accent"], "-")
fs.LINES["cc"] = ("Configuration channel (CC)", COLORS["primary"], (0, (5, 2)))
fs.LINES["earth"] = ("Earth link, on or off", COLORS["cool_accent"], (0, (1.5, 1.5)))
fs.LINES["seq"] = ("Order of steps", COLORS["neutral"], "-")


def power_path():
    d = Diagram(5, 2, cell_w=1.18, cell_h=0.78, gap_x=0.30, gap_y=0.50, legend_rows=2,
                verdict="Existing: the DHO on its USB-PD adapter", verdict_kind="good")
    d.block("out", 0, 0, "Adapter output", ["mains-powered,", "switch-mode"], role="supply")
    d.block("spd", 0, 1, "Adapter PD", ["controller,", "Rp on CC"], role="supply")
    d.block("cab", 1, 0, "USB-C cable", ["VBUS and GND", "wires, CC wire,", "shield"], role="port", rowspan=2)
    d.block("buck", 2, 0, "Input step-down", ["modules, on", "VBUS directly"], role="scope")
    d.block("snk", 2, 1, "PD sink", ["controller,", "Rd on CC"], role="scope")
    d.block("rail", 3, 0, "Internal rails", ["further", "converters"], role="scope")
    d.block("afe", 4, 0, "Front end, ADC,", ["FPGA, RK3399"], role="scope")
    cab = d.blocks["cab"]
    for k in ("out", "buck"):
        b = d.blocks[k]
        y = b.y + b.h / 2
        if k == "out":
            d.link("out", "cab", fb=(y - cab.y) / cab.h, kind="power")
        else:
            d.link("cab", "buck", fa=(y - cab.y) / cab.h, kind="power")
    for k in ("spd", "snk"):
        b = d.blocks[k]
        y = b.y + b.h / 2
        if k == "spd":
            d.link("spd", "cab", fb=(y - cab.y) / cab.h, kind="cc", both=True)
        else:
            d.link("cab", "snk", fa=(y - cab.y) / cab.h, kind="cc", both=True)
    d.link("spd", "out", sa="t", sb="b", kind="control", label="sets the voltage", label_side="right")
    d.link("buck", "rail", kind="power")
    d.link("rail", "afe", kind="power")
    return d


def pd_exchange():
    d = Diagram(2, 6, cell_w=2.55, cell_h=0.50, gap_x=1.10, gap_y=0.30, legend_rows=3, legend_ncol=2,
                verdict="Existing: the exchange that the USB PD specification defines", verdict_kind="good")
    d.block("att", 0, 0, "Attach", ["the source sees Rd, the sink sees Rp on CC"], role="step", colspan=2)
    d.block("v5", 0, 1, "Source: VBUS on", ["at the default voltage"], role="supply")
    d.block("cap", 0, 2, "Source_Capabilities", ["the list of offered voltages"], role="supply")
    d.block("req", 1, 2, "Request", ["object position and current"], role="scope")
    d.block("acc", 0, 3, "Accept", ["then VBUS moves to the new voltage"], role="supply")
    d.block("rdy", 0, 4, "PS_RDY", ["the new voltage has settled"], role="supply")
    d.block("full", 1, 4, "Sink draws", ["up to the agreed current"], role="scope")
    d.block("keep", 0, 5, "Contract holds", ["until detach, hard reset or a new request"], role="step", colspan=2)
    att, v5 = d.blocks["att"], d.blocks["v5"]
    d.link("att", "v5", sa="b", sb="t", fa=(v5.x + v5.w / 2 - att.x) / att.w, kind="seq")
    d.link("v5", "cap", sa="b", sb="t", kind="seq")
    d.link("cap", "req", kind="cc", label="on CC")
    req, acc = d.blocks["req"], d.blocks["acc"]
    d.link("req", "acc", sa="b", sb="r", kind="cc", via=[(req.x + req.w / 2, acc.y + acc.h / 2)])
    d.link("acc", "rdy", sa="b", sb="t", kind="seq")
    d.link("rdy", "full", kind="cc", label="on CC")
    keep, rdy = d.blocks["keep"], d.blocks["rdy"]
    d.link("rdy", "keep", sa="b", sb="t", fb=(rdy.x + rdy.w / 2 - keep.x) / keep.w, kind="seq")
    return d


def cable_chosen():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.80, gap_x=0.42, gap_y=0.50, legend_rows=2,
                verdict="Chosen: a fixed supply at the voltage the scope requests, with a pull-up on CC",
                verdict_kind="good")
    d.block("ps", 0, 0, "Bench supply", ["linear, output", "off while plugging"], role="supply")
    d.block("lead", 1, 0, "Twisted pair", ["short, polarity", "checked first"], role="port")
    d.block("brk", 2, 0, "USB-C plug", ["breakout: VBUS", "and GND pins"], role="port")
    d.block("buck", 3, 0, "Input step-down", ["modules"], role="scope")
    d.block("div", 2, 1, "CC pull-up", ["divider from VBUS,", "switch on or off"], role="port")
    d.block("snk", 3, 1, "PD sink", ["controller"], role="scope")
    d.link("ps", "lead", kind="power")
    d.link("lead", "brk", kind="power")
    d.link("brk", "buck", kind="power")
    d.link("brk", "div", sa="b", sb="t", kind="power")
    d.link("div", "snk", kind="cc", label="CC")
    return d


def cable_20v():
    d = Diagram(4, 1, cell_w=1.45, cell_h=0.80, gap_x=0.42, gap_y=0.50, legend_rows=2,
                verdict="Rejected: the input modules would run above their operating range, at their absolute maximum",
                verdict_kind="bad")
    d.block("ps", 0, 0, "Bench supply", ["set to the highest", "PD voltage"], role="supply")
    d.block("brk", 1, 0, "USB-C plug", ["breakout"], role="port")
    d.block("buck", 2, 0, "Input step-down", ["modules: no margin", "for any overshoot"], role="problem")
    d.block("rail", 3, 0, "Internal rails", ["and the rest", "of the scope"], role="scope")
    d.link("ps", "brk", kind="power")
    d.link("brk", "buck", kind="power")
    d.link("buck", "rail", kind="power")
    return d


def cable_pd_module():
    d = Diagram(4, 1, cell_w=1.45, cell_h=0.80, gap_x=0.42, gap_y=0.50, legend_rows=2,
                verdict="Rejected for these tests: it puts a switching converter back between supply and scope",
                verdict_kind="bad")
    d.block("ps", 0, 0, "Bench supply", ["linear"], role="supply")
    d.block("mod", 1, 0, "PD source module", ["switch-mode,", "own ripple"], role="problem")
    d.block("cab", 2, 0, "USB-C cable", ["negotiates as", "usual"], role="port")
    d.block("scope", 3, 0, "Scope", ["sink requests", "its voltage"], role="scope")
    d.link("ps", "mod", kind="power")
    d.link("mod", "cab", kind="power")
    d.link("cab", "scope", kind="power")
    return d


def bench():
    d = Diagram(4, 3, cell_w=1.45, cell_h=0.66, gap_x=0.50, gap_y=0.34, legend_rows=3,
                verdict="Chosen: one bench, three supplies, the earth link on or off", verdict_kind="good")
    d.block("pd", 0, 0, "USB-PD adapter", ["the usual supply"], role="supply")
    d.block("pb", 0, 1, "Power bank", ["floating"], role="supply")
    d.block("ps", 0, 2, "Bench supply", ["with the chosen cable"], role="supply")
    d.block("scope", 1, 0, "DHO914S", ["CH1 terminated,", "same ranges and", "record settings"], role="scope",
            rowspan=3)
    d.block("term", 2, 0, "Terminator", ["on the CH1 BNC"], role="meas")
    d.block("gnd", 2, 1, "Rear ground", ["terminal"], role="port")
    d.block("pe", 3, 1, "Protective earth", ["of the bench"], role="earth")
    d.block("rec", 2, 2, "Records", ["one per supply,", "range and link"], role="meas")
    d.block("ana", 3, 2, "Analysis", ["density, band rms,", "line widths"], role="meas")
    sc = d.blocks["scope"]
    for k in ("pd", "pb", "ps"):
        b = d.blocks[k]
        d.link(k, "scope", fb=(b.y + b.h / 2 - sc.y) / sc.h, kind="power")
    for k, kind, lab in (("term", "data", None), ("gnd", "earth", None), ("rec", "data", None)):
        b = d.blocks[k]
        if k == "term":
            d.link("term", "scope", sa="l", sb="r", fb=(b.y + b.h / 2 - sc.y) / sc.h, kind=kind)
        elif k == "gnd":
            d.link("scope", "gnd", fa=(b.y + b.h / 2 - sc.y) / sc.h, kind="earth", arrow=False)
        else:
            d.link("scope", "rec", fa=(b.y + b.h / 2 - sc.y) / sc.h, kind="data")
    d.link("gnd", "pe", kind="earth", arrow=False, label="link")
    d.link("rec", "ana", kind="data")
    return d


def ripple_and_injection():
    d = Diagram(4, 2, cell_w=1.45, cell_h=0.74, gap_x=0.50, gap_y=0.50, legend_rows=3,
                verdict="Chosen: the ripple each supply delivers, and the scope's response to a known ripple",
                verdict_kind="good")
    d.block("ps", 0, 0, "Supply under test", ["any of the three"], role="supply")
    d.block("brk", 1, 0, "Pass-through", ["breakout: CC passed,", "VBUS test point"], role="port")
    d.block("scope", 2, 0, "Scope power input", ["unchanged"], role="scope")
    d.block("ch1", 3, 0, "CH1", ["terminated: what", "reaches the input"], role="meas")
    d.block("gen", 0, 1, "Built-in generator", ["sine, stepped", "in frequency"], role="meas")
    d.block("inj", 1, 1, "Injection network", ["coupling capacitor", "into VBUS"], role="port")
    d.block("ch2", 2, 1, "CH2", ["AC coupled at", "the test point"], role="meas")
    d.link("ps", "brk", kind="power")
    d.link("brk", "scope", kind="power")
    d.link("scope", "ch1", kind="data", label="couples")
    d.link("gen", "inj", kind="optional")
    d.link("inj", "brk", sa="t", sb="b", kind="optional", label="known ripple", label_side="left")
    brk, ch2 = d.blocks["brk"], d.blocks["ch2"]
    d.link("brk", "ch2", sa="b", sb="t", fa=0.80, fb=0.25, kind="data",
           via=[(brk.x + 0.80 * brk.w, brk.y - d.gy / 2), (ch2.x + 0.25 * ch2.w, brk.y - d.gy / 2)])
    return d


def filter_test():
    d = Diagram(3, 1, cell_w=1.75, cell_h=0.80, gap_x=0.55, gap_y=0.5, legend_rows=2, legend_ncol=2,
                verdict="Optional: removes ripple on VBUS but leaves the common-mode paths", verdict_kind="open")
    d.block("pb", 0, 0, "Power bank", ["negotiates as usual"], role="supply")
    d.block("lc", 1, 0, "LC filter on VBUS", ["CC and GND", "passed through"], role="port")
    d.block("scope", 2, 0, "Scope", ["CH1 terminated"], role="scope")
    d.link("pb", "lc", kind="power")
    d.link("lc", "scope", kind="power")
    return d


def decisions():
    d = Diagram(3, 4, cell_w=1.95, cell_h=0.62, gap_x=0.55, gap_y=0.30, legend_rows=2,
                verdict="Chosen: what each comparison decides", verdict_kind="good")
    d.block("q1", 0, 0, "Bench supply", ["against the adapter"], role="step")
    d.block("a1", 1, 0, "Lower on the", ["sensitive ranges?"], role="step")
    d.block("r1y", 2, 0, "Yes: the adapter", ["adds noise there"], role="step")
    d.block("r1n", 2, 1, "No: the adapter", ["adds nothing seen"], role="step")
    d.block("q2", 0, 2, "Power bank, earth", ["link on and off"], role="step")
    d.block("a2", 1, 2, "Excess gone", ["with the link?"], role="step")
    d.block("r2y", 2, 2, "Yes: a common-mode", ["or ground path"], role="step")
    d.block("r2n", 2, 3, "No: test the ripple", ["on VBUS by injection"], role="step")
    d.link("q1", "a1", kind="seq")
    d.link("a1", "r1y", kind="seq")
    a1, r1n = d.blocks["a1"], d.blocks["r1n"]
    d.link("a1", "r1n", sa="b", sb="l", kind="seq", via=[(a1.x + a1.w / 2, r1n.y + r1n.h / 2)])
    d.link("q2", "a2", kind="seq")
    d.link("a2", "r2y", kind="seq")
    a2, r2n = d.blocks["a2"], d.blocks["r2n"]
    d.link("a2", "r2n", sa="b", sb="l", kind="seq", via=[(a2.x + a2.w / 2, r2n.y + r2n.h / 2)])
    return d


FIGS = {
    "pw_power_path": power_path,
    "pw_pd_exchange": pd_exchange,
    "pw_cable_chosen": cable_chosen,
    "pw_cable_20v": cable_20v,
    "pw_cable_pd_module": cable_pd_module,
    "pw_bench": bench,
    "pw_ripple_injection": ripple_and_injection,
    "pw_filter": filter_test,
    "pw_decisions": decisions,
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
