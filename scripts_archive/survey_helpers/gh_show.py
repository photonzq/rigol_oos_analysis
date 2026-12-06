"""Print what a watch check needs from GitHub answers saved by gh_news.py and gh_get.py (no network access).

Usage: python -I gh_show.py <mode> <file> [arguments]
  issues <issues.json> <n1,n2,...> [limit]   body, state, author, dates and merge time of the given issues and pull
                                             requests, from an issue list (state=all, as gh_news.py saves it)
  comments <comments.json> [limit]           every comment of a comment list, with author and dates
  compare <compare.json>                     status, ahead/behind counts and the commits of a comparison
  branches <branches.json>                   each branch with its head commit
  events <events.json>                       the events of an issue or pull request (labels, references, reviews)
  release <releases.json> <tag> <regex>      the paragraphs of one release's notes that match a regular expression
  discussions <page.html> [<page.html> ...]  the discussions on a saved discussions page, with the comment-count
                                             labels GitHub writes into the page (to compare two checks)
The files are arguments so that this archived copy holds no machine-specific paths.
"""

import html
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
mode, path = sys.argv[1], sys.argv[2]


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


if mode == "issues":
    wanted = [int(x) for x in sys.argv[3].split(",")]
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 1800
    by_number = {i["number"]: i for i in load(path)}
    for n in wanted:
        i = by_number.get(n)
        if i is None:
            print(f"#{n}: not in this list")
            continue
        kind = "PR" if "pull_request" in i else "issue"
        merged = i["pull_request"].get("merged_at") if kind == "PR" else None
        print(f"===== #{n} {kind} {i['state']} by {i['user']['login']} created {i['created_at']} closed {i['closed_at']}"
              f" merged {merged} comments {i['comments']}")
        print(f"TITLE: {i['title']}")
        print((i.get("body") or "")[:limit])
elif mode == "comments":
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
    for c in load(path):
        print(f"--- {c['user']['login']} created {c['created_at']} updated {c['updated_at']}")
        print(c["body"][:limit])
elif mode == "compare":
    c = load(path)
    print(f"status {c['status']}, ahead {c['ahead_by']}, behind {c['behind_by']}, "
          f"merge base {c['merge_base_commit']['sha'][:8]}, files {len(c.get('files', []))}")
    for k in c["commits"]:
        print(f"   {k['sha'][:8]} {k['commit']['committer']['date'][:16]} {k['commit']['message'].splitlines()[0][:120]}")
elif mode == "branches":
    for b in load(path):
        print(f"   {b['name']} {b['commit']['sha'][:8]}")
elif mode == "events":
    for e in load(path):
        label = (e.get("label") or {}).get("name", "")
        commit = (e.get("commit_id") or "")[:8]
        print(f"   {e['created_at']} {e['event']} {(e.get('actor') or {}).get('login')} {commit} {label}")
elif mode == "release":
    tag, pattern = sys.argv[3], sys.argv[4]
    for r in load(path):
        if r["tag_name"] != tag:
            continue
        print(f"{tag}: {len(r['body'] or '')} characters")
        for para in re.split(r"\n\s*\n", r["body"] or ""):
            if re.search(pattern, para, re.I):
                print("---\n" + para[:1500])
elif mode == "discussions":
    for p in sys.argv[2:]:
        with open(p, encoding="utf-8", errors="replace") as fh:
            page = fh.read()
        rows = []
        for m in re.finditer(r'href="/[^/]+/[^/]+/discussions/(\d+)"[^>]*>(.*?)</a>', page, re.S):
            text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
            if text:
                rows.append((m.group(1), text[:100]))
        print(p)
        print("  links:", rows)
        print("  count labels:", sorted(set(re.findall(r'aria-label="([^"]*(?:comment|answer|repl)[^"]*)"', page, re.I))))
else:
    sys.exit(f"unknown mode {mode}")
