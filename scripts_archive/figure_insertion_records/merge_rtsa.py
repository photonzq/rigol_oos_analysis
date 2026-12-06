import json
from pathlib import Path

sp = Path(__file__).parent
cites = json.loads((sp / "cites_rtsa.json").read_text(encoding="utf-8"))
flows = json.loads((sp / "flowjson" / "rtsa.json").read_text(encoding="utf-8"))
# the scripts paragraph names a range of the note's own figures; after the insertion the old Figures 2, 3 and 4 are no
# longer consecutive, so the range is written out before renumbering
rng = [{"cite": [["It also draws Figures 2–4.", "It also draws Figures 2, 3 and 4."]]}]
merged = cites + rng + flows
(sp / "rtsa_merged.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(merged), "items")
