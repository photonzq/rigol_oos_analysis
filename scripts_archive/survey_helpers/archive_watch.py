"""File the answers of one watch check into sources/ and rewrite sources/MANIFEST.tsv over every file there.

Usage: python -I archive_watch.py <check_dir> <sources_dir> <label>
  check_dir    folder with the GitHub API answers (*.json, from gh_news.py and gh_get.py), any saved GitHub pages
               (github_*.html) and a forum/ subfolder with the forum pages (from forum_fetch.py)
  sources_dir  the notes' sources/ folder
  label        the check's name, e.g. 2026-11-26_2009; the JSON goes to data/github_watch_<label>/, the pages to
               web_pages/ with the label appended to their names
The folders are arguments so that this archived copy holds no machine-specific paths.
"""

import hashlib
import os
import shutil
import sys

check, dest, label = sys.argv[1:4]
copied = 0
jdir = os.path.join(dest, "data", f"github_watch_{label}")
os.makedirs(jdir, exist_ok=True)
for name in sorted(os.listdir(check)):
    src = os.path.join(check, name)
    if name.endswith(".json"):
        shutil.copyfile(src, os.path.join(jdir, name))
        copied += 1
    elif name.startswith("github_") and name.endswith(".html"):
        shutil.copyfile(src, os.path.join(dest, "web_pages", name[:-5] + f"_{label}.html"))
        copied += 1
forum = os.path.join(check, "forum")
if os.path.isdir(forum):
    for name in sorted(os.listdir(forum)):
        if name.endswith(".html"):
            shutil.copyfile(os.path.join(forum, name),
                            os.path.join(dest, "web_pages", "EEVblog_" + name[:-5] + f"_{label}.html"))
            copied += 1


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


listed = []
for base, _dirs, files in os.walk(dest):
    for name in files:
        rel = os.path.relpath(os.path.join(base, name), dest).replace(os.sep, "/")
        if rel not in ("README.md", "MANIFEST.tsv"):
            listed.append(rel)
with open(os.path.join(dest, "MANIFEST.tsv"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("file\tbytes\tsha256\n")
    for rel in sorted(listed):
        p = os.path.join(dest, rel)
        fh.write(f"{rel}\t{os.path.getsize(p)}\t{sha256(p)}\n")
print(f"copied {copied} files; manifest lists {len(listed)} files")
