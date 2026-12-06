"""Copy the pages fetched for the consistency fixes of 26 Nov 2026 into sources/ under readable names, and rewrite
sources/MANIFEST.tsv so that it lists every file in sources/ with its size and SHA-256 sum.

Usage: python archive_fix_sources.py <forum_dir> <github_dir> <sources_dir>
  forum_dir    folder holding the saved EEVblog forum pages (msg6412633.html, oos_*.html, hack_*.html, td_*.html)
  github_dir   folder holding the saved GitHub pages and API answers (disc2.html, proj1.html, i532.json, i532_c.json)
  sources_dir  the notes' sources/ folder
The locations are arguments so that this archived copy holds no machine-specific paths.
"""

import hashlib
import os
import shutil
import sys

forum, github, dest = sys.argv[1:4]

MAP = [
    (forum, "msg6412633.html", "web_pages/EEVblog_OOS_thread_msg6412633_maintainer_FPGA_test_images.html"),
    (forum, "oos_6410127.html", "web_pages/EEVblog_OOS_thread_page7_msg6410127.html"),
    (forum, "oos_6410313.html", "web_pages/EEVblog_OOS_thread_page7_msg6410313_msg6410393.html"),
    (forum, "hack_5332838.html", "web_pages/EEVblog_hacking_thread_msg5332838_DHO914_DDR3_chips.html"),
    (forum, "hack_5413268.html", "web_pages/EEVblog_hacking_thread_msg5413268_DHO814_to_DHO924_parts.html"),
    (forum, "hack_5480500.html", "web_pages/EEVblog_hacking_thread_msg5480500_Zynq_banks_and_DRAM_sites.html"),
    (forum, "hack_5635515.html", "web_pages/EEVblog_hacking_thread_msg5635515_DIY_generator_module.html"),
    (forum, "td_4965292.html", "web_pages/EEVblog_DHO800_teardown_thread_msg4965292.html"),
    (github, "disc2.html", "web_pages/GitHub_yottabytesolutions_oos_discussion2_clean-room_FPGA.html"),
    (github, "proj1.html", "web_pages/GitHub_yottabytesolutions_oos_project_FPGA_firmware.html"),
    (github, "i532.json", "data/github_dekajoule_oos_issues/i532.json"),
    (github, "i532_c.json", "data/github_dekajoule_oos_issues/i532_comments.json"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


copied = 0
for root, src, out in MAP:
    s, d = os.path.join(root, src), os.path.join(dest, out)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copyfile(s, d)
    copied += 1

listed = []
for base, _dirs, files in os.walk(dest):
    for name in files:
        rel = os.path.relpath(os.path.join(base, name), dest).replace(os.sep, "/")
        if rel in ("README.md", "MANIFEST.tsv"):
            continue
        listed.append(rel)
with open(os.path.join(dest, "MANIFEST.tsv"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("file\tbytes\tsha256\n")
    for rel in sorted(listed):
        p = os.path.join(dest, rel)
        fh.write(f"{rel}\t{os.path.getsize(p)}\t{sha256(p)}\n")
print(f"copied {copied} files; manifest lists {len(listed)} files")
