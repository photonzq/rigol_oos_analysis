"""Turn saved GitHub comment lists (issue comments and pull-request review comments) into one text file grouped by
issue or pull-request number, oldest first, for reading.

Usage: python -I gh_comments_dump.py <out_txt> <comments.json> [<comments.json> ...]
"""
import json
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
groups = defaultdict(list)
for path in sys.argv[2:]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    for c in data:
        url = c.get("issue_url") or c.get("pull_request_url") or ""
        m = re.search(r"/(\d+)$", url)
        num = int(m.group(1)) if m else -1
        kind = "review" if "pull_request_review_id" in c else "comment"
        where = f" {c.get('path')}:{c.get('line') or c.get('original_line')}" if kind == "review" else ""
        groups[num].append((c["created_at"], c["user"]["login"], kind + where, (c.get("body") or "").replace("\r", "")))
with open(out, "w", encoding="utf-8") as fh:
    for num in sorted(groups):
        fh.write("=" * 100 + f"\n#{num}: {len(groups[num])} comments\n")
        for when, who, kind, body in sorted(groups[num]):
            fh.write(f"--- {when} {who} ({kind})\n{body}\n\n")
for num in sorted(groups):
    print(f"#{num}: {len(groups[num])}")
