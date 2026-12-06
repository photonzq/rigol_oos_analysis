"""Hard-wrap helper for the note's body text: greedy wrap at a width, never inside $...$, and a check that no
continuation line starts with a Markdown list or block marker."""

import re

WIDTH = 118


KEEP_WITH_NEXT = {"Eq.", "Eqs.", "Section", "Sections", "Figure", "Figures", "Step", "Steps", "(Eq.", "(Section",
                  "(Figure", "(Step"}


def tokens(text):
    """Words split at single spaces, with inline math spans kept whole, "Eq. (7)", "Section 3" and the like kept
    together, and "a = b" never broken at the equals sign."""
    out, cur, open_math = [], [], False
    for w in text.split(" "):
        cur.append(w)
        open_math ^= (w.count("$") % 2 == 1)
        if not open_math:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    merged = []
    i = 0
    while i < len(out):
        t = out[i]
        while i + 1 < len(out) and (t.split(" ")[-1] in KEEP_WITH_NEXT or out[i + 1] == "=" or t.endswith(" =")
                                    or t == "="):
            i += 1
            t = t + " " + out[i]
        merged.append(t)
        i += 1
    return merged


def wrap(text, first_prefix="", cont_prefix="", first_used=0, width=WIDTH):
    """Wrap `text` (one paragraph, no newlines). `first_used` is the number of characters already on the first line
    before the text starts (the part of the line the find leaves in place)."""
    lines, line, used = [], first_prefix, first_used + len(first_prefix)
    start = True
    for t in tokens(text):
        add = (t if start else " " + t)
        if not start and used + len(add) > width:
            lines.append(line)
            line, used = cont_prefix + t, len(cont_prefix) + len(t)
        else:
            line += add
            used += len(add)
        start = False
    lines.append(line)
    return "\n".join(lines)


BAD_START = re.compile(r"^\s*([-+*>#|]\s|\d+[.)]\s)")


def check_starts(block):
    """Continuation lines (all but the first) that would start a list, quote, heading or table."""
    return [ln for ln in block.split("\n")[1:] if BAD_START.match(ln)]
