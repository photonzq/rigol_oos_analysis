"""One-off: print the body and comments of OOS pull request #793 and issue #769 from a saved watch snapshot.

Usage: python -I read_pr793.py <snapshot folder>
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
d = Path(sys.argv[1])
issues = json.loads((d / "dekajoule_oos_issues_since.json").read_text(encoding="utf-8"))
for it in issues:
    if it.get("number") in (793, 769):
        print("=" * 100)
        print(it["number"], it["title"], it["state"], it["created_at"], it.get("updated_at"), it["user"]["login"])
        print(it.get("body") or "")
for n in (793, 769):
    p = d / f"repos_dekajoule_oos_issues_{n}_comments_per_page_100.json"
    for c in json.loads(p.read_text(encoding="utf-8")):
        print("-" * 100)
        print(n, "comment", c["user"]["login"], c["created_at"])
        print(c.get("body") or "")
