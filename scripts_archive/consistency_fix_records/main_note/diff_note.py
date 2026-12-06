"""Unified diff of the note against the preview with all fixes applied (read-only). Usage: python -I diff_note.py a b out"""
import difflib
import sys

a = open(sys.argv[1], encoding="utf-8").read().split("\n")
b = open(sys.argv[2], encoding="utf-8").read().split("\n")
with open(sys.argv[3], "w", encoding="utf-8") as fh:
    fh.write("\n".join(difflib.unified_diff(a, b, "OOS_lockin_watch.md", "after main.json", lineterm="", n=1)))
print("ok")
