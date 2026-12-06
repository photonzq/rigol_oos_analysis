"""What changed in a GitHub repository since a known commit: new commits on a branch, tags, releases, issues and pull
requests updated since a time, and the newest forks. Unauthenticated GitHub REST API (60 requests per hour), a
generic user agent, no personal data in the requests.

Usage: python -I gh_news.py <owner/repo> <base_sha> <since_iso> <out_dir> [branch]
Prints a summary and saves every JSON answer in out_dir, named after the query, for the sources archive.
"""

import json
import os
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")  # titles may hold characters outside the console's code page
repo, base, since, out_dir = sys.argv[1:5]
branch = sys.argv[5] if len(sys.argv) > 5 else "main"
os.makedirs(out_dir, exist_ok=True)
tag = repo.replace("/", "_")


def get(path, name):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"User-Agent": "repo-watch-script", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
            left = r.headers.get("X-RateLimit-Remaining")
    except urllib.error.HTTPError as e:
        print(f"  {path}: HTTP {e.code}")
        return None
    with open(os.path.join(out_dir, f"{tag}_{name}.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    get.left = left
    return data


print(f"=== {repo}")
info = get(f"/repos/{repo}", "repo")
if info:
    print(f"  pushed {info['pushed_at']}, stars {info['stargazers_count']}, forks {info['forks_count']}, "
          f"open issues+PRs {info['open_issues_count']}")
head = get(f"/repos/{repo}/commits/{branch}", f"head_{branch}")
if head:
    print(f"  {branch} head {head['sha'][:8]} {head['commit']['committer']['date']} {head['commit']['message'].splitlines()[0][:100]}")
    cmp = get(f"/repos/{repo}/compare/{base}...{head['sha']}", "compare")
    if cmp:
        print(f"  {cmp['ahead_by']} commits after {base[:8]} (status {cmp['status']}), files changed {len(cmp.get('files', []))}")
        for c in cmp["commits"][-250:]:
            print(f"    {c['sha'][:8]} {c['commit']['committer']['date'][:16]} {c['commit']['message'].splitlines()[0][:110]}")
tags = get(f"/repos/{repo}/tags?per_page=15", "tags")
if tags:
    print("  tags: " + ", ".join(t["name"] for t in tags[:15]))
rel = get(f"/repos/{repo}/releases?per_page=5", "releases")
if rel:
    for r in rel:
        print(f"  release {r['tag_name']} {r['published_at']} {r['name'][:80] if r['name'] else ''}")
iss = get(f"/repos/{repo}/issues?state=all&since={since}&per_page=100&sort=updated", "issues_since")
if iss is not None:
    print(f"  issues and PRs updated since {since}: {len(iss)}")
    for i in iss:
        kind = "PR" if "pull_request" in i else "issue"
        print(f"    #{i['number']} {kind} {i['state']} upd {i['updated_at'][:16]} created {i['created_at'][:16]} "
              f"comments {i['comments']} | {i['title'][:100]}")
forks = get(f"/repos/{repo}/forks?sort=newest&per_page=30", "forks")
if forks is not None:
    print(f"  forks listed: {len(forks)}; newest: " + ", ".join(f"{f['full_name']} ({f['created_at'][:10]}, pushed "
                                                                 f"{f['pushed_at'][:10]})" for f in forks[:8]))
print(f"  rate limit left: {getattr(get, 'left', '?')}")
