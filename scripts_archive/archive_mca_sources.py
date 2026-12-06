"""File the sources read for MCA_implementation_plan.md under sources/ and add their rows to sources/MANIFEST.tsv.

Copies the two ICHEP 2022 PDFs (Carsi et al.: the PoS proceedings 414/1110 and the poster) from a download folder,
fetches Demin's MCPHA page and the KIT fork's README (generic user agent, nothing personal in the requests), and adds
a manifest row (path, bytes, SHA-256) for each of them and for the repository snapshot red-pitaya-notes_71c3402a.zip
that was saved into sources/code/ directly. Rows already in the manifest are left alone.

Usage: python -I archive_mca_sources.py <download_dir> <sources_dir>
"""

import hashlib
import os
import shutil
import sys
import urllib.request

dl, dest = sys.argv[1], sys.argv[2]

COPIES = [
    ("PoS_ICHEP2022_1110.pdf", "papers/Carsi_2022_PoS_ICHEP2022_1110_nuclear_physics_lab.pdf"),
    ("Carsi_poster_ICHEP2022.pdf", "papers/Carsi_2022_ICHEP_poster_nuclear_physics_lab.pdf"),
]
FETCHES = [
    ("https://pavel-demin.github.io/red-pitaya-notes/mcpha/", "web_pages/Demin_red-pitaya-notes_mcpha_2026-11-27.html"),
    ("https://gitlab.kit.edu/guenter.quast/redpitaya-mcpha/-/raw/120c2c187aa6393d032a418061e6243bf6ea25e4/README.md",
     "web_pages/KIT_Quast_redpitaya-mcpha_README_120c2c18.md"),
]
ALREADY = ["code/red-pitaya-notes_71c3402a.zip"]

added = []
for src, rel in COPIES:
    out = os.path.join(dest, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(os.path.join(dl, src), out)
    added.append(rel)
for url, rel in FETCHES:
    out = os.path.join(dest, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "repo-watch-script"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with open(out, "wb") as fh:
        fh.write(data)
    added.append(rel)
added += ALREADY

manifest = os.path.join(dest, "MANIFEST.tsv")
with open(manifest, encoding="utf-8") as fh:
    have = {line.split("\t")[0] for line in fh if line.strip()}
rows = []
for rel in added:
    if rel in have:
        print(f"already listed: {rel}")
        continue
    with open(os.path.join(dest, rel), "rb") as fh:
        data = fh.read()
    rows.append(f"{rel}\t{len(data)}\t{hashlib.sha256(data).hexdigest()}\n")
    print(f"added: {rel} ({len(data)} bytes)")
with open(manifest, "a", encoding="utf-8", newline="\n") as fh:
    fh.writelines(rows)
print(f"{len(rows)} rows added to the manifest")
