"""Fetch whole commits (message, files, patches) from the GitHub REST API and write them out as text for reading.

Usage: python -I gh_commits.py <owner/repo> <out_dir> <sha> [<sha> ...]
Saves each commit's JSON as commit_<sha8>.json and writes commits.txt with, per commit, the full message, the list of
files with their added and removed lines, and every file's patch. Unauthenticated, generic user agent, no personal
data in the requests; one request per commit (the API's limit is 60 an hour).
"""

import json
import os
import sys
import urllib.error
import urllib.request

repo, out = sys.argv[1], sys.argv[2]
shas = sys.argv[3:]
os.makedirs(out, exist_ok=True)


def get(sha):
    path = os.path.join(out, f"commit_{sha[:8]}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/commits/{sha}",
                                 headers={"User-Agent": "repo-watch-script", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
        print(f"{sha[:8]}: fetched, rate limit left {r.headers.get('X-RateLimit-Remaining')}")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return data


with open(os.path.join(out, "commits.txt"), "w", encoding="utf-8") as txt:
    for sha in shas:
        try:
            c = get(sha)
        except urllib.error.HTTPError as e:
            print(f"{sha}: HTTP {e.code}")
            continue
        files = c.get("files", [])
        txt.write("=" * 100 + "\n")
        txt.write(f"{c['sha'][:8]} {c['commit']['committer']['date']} parents "
                  f"{','.join(p['sha'][:8] for p in c['parents'])}\n{c['commit']['message']}\n")
        txt.write(f"--- {len(files)} files, +{c['stats']['additions']} -{c['stats']['deletions']}\n")
        for f in files:
            txt.write(f"    {f['status']:9s} +{f['additions']:<5d} -{f['deletions']:<5d} {f['filename']}\n")
        for f in files:
            txt.write(f"\n##### {f['filename']}\n{f.get('patch', '(no patch: binary or too large)')}\n")
print("written", os.path.join(out, "commits.txt"))
