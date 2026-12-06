"""Append a prepared text to the end of a note, guarded by the note's hash and its last line.

Usage: python append_to_note.py <note.md> <addition.md> <sha256 prefix> <text of the note's last line, or a tail of it>
The note is changed only if its SHA-256 starts with the given prefix (so that no other edit came in between) and its
last non-empty line ends with the given text. The addition keeps the note's line endings: if the note uses CRLF, the
addition's LF endings are converted. Prints the old and new hash prefixes and the number of lines added. Used for the
interface part of RTSA_implementation_plan.md, Section 14 (27 Nov 2026).
"""

import hashlib
import sys


def main():
    note, addition, prefix, tail = sys.argv[1:5]
    with open(note, "rb") as fh:
        data = fh.read()
    old = hashlib.sha256(data).hexdigest()
    if not old.startswith(prefix):
        sys.exit(f"hash {old[:12]} does not start with {prefix}: the note changed, nothing written")
    text = data.decode("utf-8")
    crlf = "\r\n" in text
    last = [line for line in text.replace("\r\n", "\n").split("\n") if line.strip()][-1]
    if not last.endswith(tail):
        sys.exit(f"last line {last[-80:]!r} does not end with {tail!r}: nothing written")
    with open(addition, "rb") as fh:
        add = fh.read().decode("utf-8").replace("\r\n", "\n")
    if not text.endswith(("\n", "\r\n")):
        text += "\r\n" if crlf else "\n"
    if crlf:
        add = add.replace("\n", "\r\n")
    new_data = (text + add).encode("utf-8")
    with open(note, "wb") as fh:
        fh.write(new_data)
    new = hashlib.sha256(new_data).hexdigest()
    print(f"{note}: {old[:12]} -> {new[:12]}, {add.count(chr(10))} lines added, line endings {'CRLF' if crlf else 'LF'}")


if __name__ == "__main__":
    main()
