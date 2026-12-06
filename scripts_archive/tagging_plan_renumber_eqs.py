"""Shift equation numbers of Time_tagging_implementation_plan.md to make room for equations inserted earlier in it.

Every local equation number from FIRST to LAST moves up by SHIFT: the tags (\\tag{N}) and the local references
("Eq. (N)", "Eq. N", "Eqs. (N)", "Equation (N)"). References to equations of other notes ("main note Eq. N", or a note
named by its file) are left alone. Every change is printed with its line number and its context, and the note is
written back with its line endings unchanged. Run it before the new equations are inserted.

Usage: python tagging_plan_renumber_eqs.py <note.md> [FIRST LAST SHIFT]   (default 18 23 2)
"""

import re
import sys
from pathlib import Path

TAG = re.compile(r"\\tag\{(\d+)\}")
REF = re.compile(r"(?<![A-Za-z])(Eqs?\.|Equations?)(\s*)(\(?)(\d+)(\)?)")
FOREIGN = ("main note", "_plan.md", "lockin_watch.md", "DDC plan", "RTSA plan", "lock-in plan")


def main(path, first=18, last=23, shift=2):
    note = Path(path)
    raw = note.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    out_lines = []
    changes = 0
    for number, line in enumerate(text.split("\n"), start=1):
        def tag(m):
            nonlocal changes
            n = int(m.group(1))
            if first <= n <= last:
                changes += 1
                print(f"line {number}: \\tag{{{n}}} -> \\tag{{{n + shift}}}")
                return f"\\tag{{{n + shift}}}"
            return m.group(0)

        def ref(m):
            nonlocal changes
            n = int(m.group(4))
            before = line[max(0, m.start() - 40):m.start()]
            if not first <= n <= last or any(f in before for f in FOREIGN):
                return m.group(0)
            changes += 1
            new = f"{m.group(1)}{m.group(2)}{m.group(3)}{n + shift}{m.group(5)}"
            print(f"line {number}: ...{before[-30:]}[{m.group(0)} -> {new}]")
            return new

        line = TAG.sub(tag, line)
        line = REF.sub(ref, line)
        out_lines.append(line)
    new_text = "\n".join(out_lines)
    if crlf:
        new_text = new_text.replace("\n", "\r\n")
    note.write_bytes(new_text.encode("utf-8"))
    print(f"{changes} changes; line endings {'CRLF' if crlf else 'LF'} kept")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 4:
        main(args[0], int(args[1]), int(args[2]), int(args[3]))
    else:
        main(args[0])
