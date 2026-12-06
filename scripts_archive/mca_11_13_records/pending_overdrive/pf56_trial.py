"""Trial renders of the two new prefilter diagrams for flow_mca.py (Section 12): a switch that restores the node after
each reset (open) and an op-amp precision clamp on the node (limited). Renders into the folder given as argument."""
import sys
from pathlib import Path

sys.path.insert(0, r"<notes folder>\scripts_archive")
from flow_style import PRESETS, Diagram, preview  # noqa: E402


def _labelled(cols, rows, verdict, kind, **kw):
    p = dict(PRESETS["labelled"])
    p.update(kw)
    return Diagram(cols, rows, verdict=verdict, verdict_kind=kind, **p)


# MARKER
def pf_reset_switch():
    """Section 12: the passive network with a switch that holds its node at ground after each reset (open)."""
    d = _labelled(4, 2, "Open, lower priority for its complexity: a switch grounds the node after each reset; a reset "
                        "costs 2 µs, not 15 µs", "open", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["stacked steps;", "100 Ω output"], role="signal")
    d.block("net", 1, 0, "Passive network", ["series R and C,", "shunt R, clamp"], role="signal")
    d.block("in", 2, 0, "DHO input", ["1 MΩ, 15 pF;", "20 or 50 mV/div"], role="signal")
    d.block("b", 3, 0, "Design B", ["pole-zero; short", "reset lockout"], role="own")
    d.block("psu", 0, 1, "Supply", ["for comparator", "and switch"], role="signal")
    d.block("cmp", 1, 1, "Comparator", ["reset threshold,", "one-shot"], role="signal")
    d.block("sw", 2, 1, "Switch to ground", ["low charge and", "capacitance"], role="signal")
    d.link("det", "net", label="steps,\nresets")
    d.link("net", "in", label="pulses")
    d.link("in", "b", label="samples")
    d.link("psu", "cmp", label="rails", kind="control")
    d.link("net", "cmp", sa="b", sb="t", label="node", kind="control")
    d.link("cmp", "sw", label="gate for\nabout 2 µs", kind="control")
    d.link("sw", "in", sa="t", sb="b", label="holds the\nnode at 0 V", kind="feedback")
    return d


def pf_precision_clamp():
    """Section 12: an op-amp precision clamp on the passive network's node (limited)."""
    d = _labelled(4, 2, "Limited: gain clamps at ±0.25 V, but the node still returns on the slow pole, 9 µs instead of "
                        "13 µs", "limited", legend_rows=2, legend_ncol=3)
    d.block("det", 0, 0, "Detector, preamp", ["stacked steps;", "100 Ω output"], role="signal")
    d.block("net", 1, 0, "Passive network", ["series R and C,", "shunt R, clamp"], role="signal")
    d.block("in", 2, 0, "DHO input", ["1 MΩ, 15 pF;", "20 or 50 mV/div"], role="signal")
    d.block("b", 3, 0, "Design B", ["pole-zero on", "the high-pass"], role="own")
    d.block("ref", 0, 1, "Clamp levels", ["references and", "a supply"], role="signal")
    d.block("oa", 1, 1, "Op-amp clamp", ["saturated between", "resets"], role="problem")
    d.link("det", "net", label="steps,\nresets")
    d.link("net", "in", label="pulses")
    d.link("in", "b", label="samples")
    d.link("ref", "oa", label="levels", kind="control")
    d.link("net", "oa", sa="b", sb="t", fa=0.35, fb=0.35, label="node", kind="control")
    d.link("oa", "net", sa="t", sb="b", fa=0.65, fb=0.65, label="sinks the\nreset", kind="feedback")
    return d


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in (("mca_pf_reset_switch", pf_reset_switch), ("mca_pf_precision_clamp", pf_precision_clamp)):
        d = fn()
        d.save(out / name)
        preview(out / f"{name}.png", out / f"{name}_preview.png")
        print("saved", name)
