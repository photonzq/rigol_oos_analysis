import json
from pathlib import Path

sp = Path(__file__).parent
note = (Path(__file__).resolve().parents[2] / "Time_tagging_implementation_plan.md").read_text(encoding="utf-8")
cites = json.loads((sp / "cites_tt.json").read_text(encoding="utf-8"))
flows = json.loads((sp / "flowjson" / "tagging.json").read_text(encoding="utf-8"))
# the basic preview scope (PV-BPS) is drawn once, with the DDC plan's Section 6.4; the tagging plan reuses the image
# with a caption of its own
pvbps = {
    "key": "tt_pvbps",
    "anchor": "for 1,750 LUTs and 5.5 BRAM36 instead of the scope part's",
    "image": "figures/flow/ddc_preview_scope.png",
    "caption": (
        "The basic preview scope that takes P3's place in an image of its own (D2): an edge trigger on one channel, "
        "with level, slope and hysteresis, stops a record of 16 k samples in block RAM (2,048 words of 96 bits), "
        "written after decimation by one sample in $N$ or the minimum and maximum of $N$, and the read-out sends the "
        "record through the DMA with the 48-bit clock count at the trigger, which places it among the tags; OOS "
        "draws it. The preview scope takes 1,750 LUTs, no DSP slice and 5.5 BRAM36, against the scope part's 10,564 "
        "LUTs and 14 BRAM36 (Section 5). Its items are counted in `scripts_archive/preview_scope_budget.py`, and the "
        "same figure stands in `DDC_and_hires_implementation_plan.md`, Section 6.4, which also gives the read-out "
        "rate, about 1 MB/s at 30 records per second. Script: `scripts_archive/flow_ddc.py`."
    ),
    "cite": [["In an image of its own (D2), a basic preview scope takes P3's place",
              "In an image of its own (D2), a basic preview scope takes P3's place (Figure @tt_pvbps@)"]],
}
items = cites + flows + [pvbps]
for it in items:
    for find, _ in it.get("cite", []):
        n = note.count(find)
        if n != 1:
            print("cite not unique:", n, find[:80])
    if "anchor" in it and note.count(it["anchor"]) != 1:
        print("anchor not unique:", note.count(it["anchor"]), it["anchor"][:80])
(sp / "tt_merged.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(items), "items")
