"""Write the full bodies of chosen issues or pull requests from a saved issues list (gh_news.py's issues_since answer),
or every one in it when no numbers are given, to a text file for reading.

Usage: python -I gh_issue_bodies.py <issues_since.json> <out_txt> [<number> ...]
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
src, out = sys.argv[1:3]
want = {int(n) for n in sys.argv[3:]}
with open(src, encoding="utf-8") as fh:
    items = json.load(fh)
n = 0
with open(out, "w", encoding="utf-8") as fh:
    for i in sorted(items, key=lambda x: x["number"]):
        if want and i["number"] not in want:
            continue
        kind = "PR" if "pull_request" in i else "issue"
        fh.write("=" * 100 + f"\n#{i['number']} {kind} {i['state']} by {i['user']['login']} created {i['created_at']} "
                 f"updated {i['updated_at']}\n{i['title']}\n\n{(i.get('body') or '').replace(chr(13), '')}\n\n")
        n += 1
print(f"{n} bodies written to {out}")
