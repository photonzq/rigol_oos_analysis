"""Shift equation numbers and section numbers of a note after a section or equations are inserted.

Usage: python renumber_refs.py <note.md> <eq_first> <eq_shift> <sec_first> <sec_shift>
Equation tags \\tag{n} and references "Eq. n", "Eq. (n)", "Eqs. (a)–(b)", "Eqs. a, b and c" with n >= eq_first are
raised by eq_shift; headings "## n." and references "Section n" / "Sections n and m" (whole sections only, not
"Section 5.3") with n >= sec_first are raised by sec_shift. References preceded by "main note" or "main note's" point
to another document and are left alone. Prints every changed line before and after; line endings are kept.
"""

import re
import sys

path, eq_first, eq_shift, sec_first, sec_shift = sys.argv[1], *map(int, sys.argv[2:6])

EQ_REF = re.compile(r"(?P<pre>main note'?s? )?(?P<word>Eqs?\.) (?P<body>\(?\d+\)?(?:(?:–|, | and | to )\(?\d+\)?)*)")
SEC_REF = re.compile(r"(?P<pre>main note'?s? )?(?P<word>Sections?) (?P<body>\d+(?:\.\d+)?(?:(?: and | to |, )\d+(?:\.\d+)?)*)")
HEADING = re.compile(r"^(#{2,3} )(\d+)\.")
TAG = re.compile(r"\\tag\{(\d+)\}")


def shift_numbers(body, first, delta, whole_only=False):
    def one(m):
        if whole_only and m.group(2):
            return m.group(0)  # a subsection such as 5.3 belongs to another numbering
        n = int(m.group(1))
        return (str(n + delta) if n >= first else m.group(1)) + (m.group(2) or "")
    return re.sub(r"(\d+)(\.\d+)?", one, body)


def fix_line(line):
    line = TAG.sub(lambda m: "\\tag{%d}" % (int(m.group(1)) + (eq_shift if int(m.group(1)) >= eq_first else 0)), line)
    line = HEADING.sub(lambda m: m.group(1) + str(int(m.group(2)) + (sec_shift if int(m.group(2)) >= sec_first else 0))
                       + ".", line)

    def eq(m):
        if m.group("pre"):
            return m.group(0)
        return m.group("word") + " " + shift_numbers(m.group("body"), eq_first, eq_shift)

    def sec(m):
        if m.group("pre"):
            return m.group(0)
        return m.group("word") + " " + shift_numbers(m.group("body"), sec_first, sec_shift, whole_only=True)

    return SEC_REF.sub(sec, EQ_REF.sub(eq, line))


with open(path, "rb") as fh:
    raw = fh.read().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
out = []
for i, line in enumerate(raw.split(nl), 1):
    new = fix_line(line)
    if new != line:
        print(f"{i}: {line}\n{i}> {new}")
    out.append(new)
with open(path, "wb") as fh:
    fh.write(nl.join(out).encode("utf-8"))
