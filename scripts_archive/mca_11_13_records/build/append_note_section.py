"""Append a prepared section (a Markdown file) to the end of a note, after a blank line, only if the note's SHA-256
starts with the given prefix; prints the new hash. Line endings of the note are kept (LF or CRLF).

Usage: python append_note_section.py <note.md> <section.md> <sha prefix>
"""
import hashlib
import sys
from pathlib import Path

note, section, prefix = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
data = note.read_bytes()
sha = hashlib.sha256(data).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"note changed: {sha[:12]}, expected {prefix}")
text = data.decode("utf-8")
crlf = "\r\n" in text
add = section.read_bytes().decode("utf-8").replace("\r\n", "\n")
if crlf:
    add = add.replace("\n", "\r\n")
nl = "\r\n" if crlf else "\n"
if not text.endswith(nl):
    text += nl
note.write_bytes((text + nl + add).encode("utf-8"))
print("appended; note now", hashlib.sha256(note.read_bytes()).hexdigest()[:12])
