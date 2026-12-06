"""Print the bodies and comments of the saved GitHub answers of this check, shortened, for reading."""
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
sys.stdout.reconfigure(encoding="utf-8")
n = int(sys.argv[2]) if len(sys.argv) > 2 else 1200


def short(t, k=n):
    t = (t or "").replace("\r", "")
    return t if len(t) <= k else t[:k] + " [...]"


for f in sorted(d.glob("*.json")):
    name = f.name
    if not any(s in name for s in ("issues_", "compare_2af", "compare_4a2", "releases")):
        continue
    data = json.loads(f.read_text(encoding="utf-8"))
    print("=" * 10, name)
    if "compare" in name:
        print("status", data.get("status"), "ahead", data.get("ahead_by"))
        for c in data.get("commits", []):
            print("  ", c["sha"][:8], c["commit"]["committer"]["date"], c["commit"]["message"].splitlines()[0][:120])
    elif "releases" in name:
        for r in data[:6]:
            print("--", r["tag_name"], r["published_at"])
            print(short(r.get("body"), 900))
    elif isinstance(data, list):
        for c in data:
            print("--", c["user"]["login"], c["created_at"])
            print(short(c.get("body")))
    else:
        print(data.get("title"), "|", data["user"]["login"], data["created_at"], data.get("state"))
        print(short(data.get("body"), 2000))
