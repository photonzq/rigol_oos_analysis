"""File the Red Pitaya input-noise sources of MCA_implementation_plan.md, Section 3, under sources/ and add their rows
to sources/MANIFEST.tsv.

Fetches the Red Pitaya documentation page "Fast Analog Inputs" of the original-generation STEMlab 125-14, its input
schematic (Figure 4.4: jumper-selected divider, unity-gain buffer and fixed amplifier, with no offset adjustment) and
its two noise figures (Figure 4.8, noise distribution with the Gaussian fit of 3.5 codes or 0.45 mV; Figure 4.9, the
noise spectrum from 16,384 samples at 125 MSa/s), with a generic user agent and nothing personal in the requests, and
adds a manifest row (path, bytes, SHA-256) for each. Rows already in the manifest are left alone.

Usage: python -I archive_mca_noise_sources.py <sources_dir>
"""

import hashlib
import os
import sys
import urllib.request

dest = sys.argv[1]

BASE = "https://redpitaya.readthedocs.io/en/latest/"
FETCHES = [
    (BASE + "developerGuide/hardware/ORIG_GEN/measurements/STEMlab-125-14/fast_analog_inputs.html",
     "web_pages/RedPitaya_docs_STEMlab-125-14_fast_analog_inputs_2026-11-27.html"),
    (BASE + "_images/Fast_analog_inputs_sch.png",
     "web_pages/RedPitaya_docs_STEMlab-125-14_input_schematic_Fig4.4_2026-11-27.png"),
    (BASE + "_images/Noise_distribution.png",
     "web_pages/RedPitaya_docs_STEMlab-125-14_Noise_distribution_Fig4.8_2026-11-27.png"),
    (BASE + "_images/Noise_level.png",
     "web_pages/RedPitaya_docs_STEMlab-125-14_Noise_level_Fig4.9_2026-11-27.png"),
]

added = []
for url, rel in FETCHES:
    out = os.path.join(dest, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "repo-watch-script"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with open(out, "wb") as fh:
        fh.write(data)
    added.append(rel)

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
