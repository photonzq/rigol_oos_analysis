"""Fetch a few GitHub REST paths, save each JSON answer, and print a one-line summary of branches, pull requests,
branch lists and discussions-free objects. Unauthenticated, generic user agent, no personal data in the requests.

Usage: python -I gh_get.py <out_dir> <api_path> [<api_path> ...]
Example paths: /repos/owner/repo/branches/main, /repos/owner/repo/pulls/575, /repos/owner/repo/branches?per_page=100
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request

out_dir, paths = sys.argv[1], sys.argv[2:]
os.makedirs(out_dir, exist_ok=True)
for path in paths:
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"User-Agent": "repo-watch-script", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
            left = r.headers.get("X-RateLimit-Remaining")
    except urllib.error.HTTPError as e:
        print(f"{path}: HTTP {e.code}")
        continue
    name = re.sub(r"[^A-Za-z0-9]+", "_", path.strip("/"))[:120]
    with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    if isinstance(data, list):  # e.g. a branch list
        print(f"{path}: {len(data)} entries: " + ", ".join(d.get("name", "?") for d in data[:60]))
    elif "commit" in data and "name" in data:  # a branch
        c = data["commit"]
        print(f"{path}: {c['sha'][:8]} {c['commit']['committer']['date']} {c['commit']['message'].splitlines()[0][:100]}")
    elif "merged_at" in data:  # a pull request
        print(f"{path}: state {data['state']}, merged {data['merged_at']}, closed {data['closed_at']}, "
              f"head {data['head']['ref']} {data['head']['sha'][:8]}, commits {data['commits']}, comments "
              f"{data['comments']} | {data['title'][:90]}")
    else:
        print(f"{path}: saved ({', '.join(list(data)[:8])})")
print(f"rate limit left: {left if paths else '?'}")
