import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from edits_a import EDITS_A  # noqa: E402
from edits_b import EDITS_B  # noqa: E402

NOTE = Path(r"<notes folder>\Time_tagging_implementation_plan.md")
text = NOTE.read_bytes().decode("utf-8")
assert "\r" not in text
orig = text
out, ok = [], True
for i, (iid, find, repl, why) in enumerate(EDITS_A + EDITS_B, 1):
    n = text.count(find)
    if n != 1:
        print(f"[{i}] {iid}: find occurs {n} times: {find[:70]!r}")
        ok = False
        continue
    text = text.replace(find, repl)
    out.append({"id": iid, "find": find, "replace": repl, "why": why})
    # body lines of the replacement longer than 118 characters (captions and table rows excepted)
    for ln in repl.split("\n"):
        if len(ln) > 118 and not ln.startswith(("*Figure", "|")) and ln not in orig:
            print(f"[{i}] {iid}: long line ({len(ln)}): {ln[:60]}...")
print("edits applied:", len(out), "of", len(EDITS_A) + len(EDITS_B), "ok" if ok else "FAILED")
for bad in ("\\(", "\\)", "\\[", "\\]", "earlier", "previously", "corrected", "revised"):
    for e in out:
        if bad in e["replace"] and bad not in e["find"]:
            print("check term", repr(bad), "in", e["id"], e["replace"][:60])
(HERE / "tagging.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
(HERE / "Time_tagging_implementation_plan.fixed_copy.md").write_bytes(text.encode("utf-8"))
print("lines before/after:", orig.count("\n"), text.count("\n"))
