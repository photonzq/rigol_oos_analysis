"""List a downloaded tar archive and, if asked, extract it with the standard library's 'data' filter, which refuses
absolute paths, paths leaving the target folder, links pointing outside it and device files. Nothing in the archive is
run.

Usage: python -I tar_safe_extract.py <archive.tar[.gz]> [<target_dir>]
Without a target it only lists the members (type, size, name).
"""
import sys
import tarfile

sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
target = sys.argv[2] if len(sys.argv) > 2 else None
with tarfile.open(path) as tf:
    members = tf.getmembers()
    for m in members:
        kind = "d" if m.isdir() else "f" if m.isfile() else "l" if m.issym() or m.islnk() else "?"
        print(f"{kind} {m.size:>9} {m.name}")
    print(f"{len(members)} members, {sum(m.size for m in members if m.isfile())} bytes in files")
    if target:
        tf.extractall(target, filter="data")
        print(f"extracted to {target}")
