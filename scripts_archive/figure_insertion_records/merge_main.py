import json
from pathlib import Path

sp = Path(__file__).parent
items = []
for name in ("cites_main.json", "ins_main_hires.json", "flowjson/main_a.json", "flowjson/main_b.json"):
    items += json.loads((sp / name).read_text(encoding="utf-8"))

# existing figures first cited too early for reading order: the early pointer loses its number and the figure is
# cited where it stands
fix = [
    {"cite": [["drops to about 11 % (Section 5.1, Figure 1).", "drops to about 11 % (Section 5.1)."]]},
    {"cite": [["the time efficiency of an\nideal instrument.", "the time efficiency of an\nideal instrument (Figure 1)."]]},
    {"cite": [["These are not synthesis results. Figure 2 and its table are therefore budgets with",
               "These are not synthesis results. The totals below, in a table and a figure, are therefore budgets with"]]},
    {"cite": [["The scope image lands near 80 % of the LUTs.", "The scope image lands near 80 % of the LUTs (Figure 2a)."]]},
]
# new diagrams that the text cites only after an existing figure, or only in a later section, go there
REANCHOR = {
    "mn_5_1_d": "which alone would make a gap-free software lock-in possible",
    "mn_2_2_a": "Knowing which block does what",
    "mn_5_12_a": "*Figure 5. Feasibility of the wishlist functions on a DHO800/DHO900 without generator",
}
for it in items:
    if it.get("key") in REANCHOR:
        it["anchor"] = REANCHOR[it["key"]]
    # no gendered pronoun for a person whose pronouns the sources do not state
    # the hardware ratio of decimation chains stays exact for any offset inside the filters' band; the boxcar
    # condition of Section 4 is one case of it
    if it.get("key") == "mn_5_8_c2":
        old = "which stays exact while $|\\Delta| T \\lesssim 0.5$ (Section 4)."
        assert old in it["caption"]
        it["caption"] = it["caption"].replace(
            old, "which stays exact while the offset stays inside the filters' band ($|\\Delta| T \\lesssim 0.5$ for "
                 "a boxcar of length $T$, Section 4).")
    if it.get("key") == "mn_5_11_e":
        old = "which he blamed on his own switching regulators"
        assert old in it["caption"]
        it["caption"] = it["caption"].replace(old, "which its builder blamed on the module's own switching regulators")
merged = fix + items
(sp / "main_merged.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(merged), "items")
