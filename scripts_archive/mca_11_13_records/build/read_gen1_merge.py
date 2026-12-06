"""One-off: print the state of OOS pull request #793 and issue #769 (merged/closed, dates) from a saved watch
snapshot, and whether the main branch's head commit list mentions the Gen1 change.

Usage: python -I read_gen1_merge.py <snapshot folder>
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
d = Path(sys.argv[1])
issues = json.loads((d / "dekajoule_oos_issues_since.json").read_text(encoding="utf-8"))
for it in issues:
    if it.get("number") in (793, 769):
        pr = it.get("pull_request") or {}
        print(it["number"], it["title"], "| state:", it["state"], "| closed:", it.get("closed_at"),
              "| merged:", pr.get("merged_at"), "| reason:", it.get("state_reason"))
head = json.loads((d / "dekajoule_oos_head_main.json").read_text(encoding="utf-8"))
items = head if isinstance(head, list) else [head]
for c in items:
    sha = c.get("sha", "")
    msg = (c.get("commit") or {}).get("message", "")
    date = ((c.get("commit") or {}).get("committer") or {}).get("date")
    print("head:", sha[:12], date)
    print(msg[:1500])
