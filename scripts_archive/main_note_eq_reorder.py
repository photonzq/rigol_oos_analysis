"""Put equations of OOS_lockin_watch.md (the main note) into reading order by a permutation of their numbers.

The main note's Eqs. 10-11 (Section 4.1) stood before its Eqs. 7-9 (Section 5.1). The permutation MAP renumbers them
into reading order and is applied to
- the tags (\\tag{N}) and the local references of the main note ("Eq. (N)", "Eqs. N-M", "Eqs. (N) and (M)",
  "Equation (N)"), except references that name another note just before them;
- references to the main note's equations in the other notes and in text files given as arguments, recognised by
  "main note" (or the main note's file name) within the 60 characters before the reference.
A reference is a run of numbers joined by "–", "-", "to", "and" or commas after "Eq."/"Eqs."/"Equation(s)". A range
is expanded, mapped and written back as a range if the result is contiguous; otherwise the reference is reported and
left alone for a hand edit. With --dry-run nothing is written and every change is printed with its context; without
it the files are rewritten with their line endings unchanged and the changes are printed again.

Usage: python main_note_eq_reorder.py [--dry-run] <main note> [<other file> ...]
"""

import re
import sys
from pathlib import Path

MAP = {10: 7, 11: 8, 7: 9, 8: 10, 9: 11}
NUM = r"\(?\d+\)?"
SEP = r"\s*(?:–|-|to|and|,\s*and|,)\s*"
REF = re.compile(r"(?<![A-Za-z])(Eqs?\.|Equations?)(\s*)(" + NUM + r"(?:" + SEP + NUM + r")*)")
OTHER_NOTE = ("_plan.md", "DDC plan", "RTSA plan", "tagging plan", "lock-in plan", "that note", "this plan",
              "plan's", "note's", "its ")
MAIN_NAMES = ("main note", "OOS_lockin_watch.md")


def parse(group):
    """Numbers and separators of a reference group such as '(7)–(9)' or '10 and 11'."""
    tokens = re.split(r"(" + SEP + r")", group)
    nums = [tokens[i] for i in range(0, len(tokens), 2)]
    seps = [tokens[i] for i in range(1, len(tokens), 2)]
    return nums, seps


def remap(group):
    """Return (new group, status); status is 'same', 'changed' or 'hand' (cannot be written back safely)."""
    nums, seps = parse(group)
    values = [int(re.sub(r"[()]", "", n)) for n in nums]
    if not any(v in MAP for v in values) and not any(
            seps[i].strip() in ("–", "-", "to") and values[i] < 7 and values[i + 1] > 11 for i in range(len(seps))):
        # no number of the block, and no range across it
        pass
    out_values = []
    for i, v in enumerate(values):
        out_values.append(MAP.get(v, v))
    # ranges: check that the mapped set is still the contiguous range between the mapped ends
    for i, s in enumerate(seps):
        if s.strip() in ("–", "-", "to"):
            a, b = values[i], values[i + 1]
            span = set(range(a, b + 1))
            mapped = {MAP.get(v, v) for v in span}
            lo, hi = min(mapped), max(mapped)
            if mapped != set(range(lo, hi + 1)):
                return group, "hand"
            out_values[i], out_values[i + 1] = lo, hi
    if out_values == values:
        return group, "same"
    new = []
    for i, (n, v) in enumerate(zip(nums, out_values)):
        new.append(n.replace(str(values[i]), str(v)) if "(" not in n else f"({v})")
        if i < len(seps):
            new.append(seps[i])
    return "".join(new), "changed"


def process(path, is_main, dry):
    p = Path(path)
    raw = p.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    report = []
    for ln, line in enumerate(lines, start=1):
        if is_main:
            line = re.sub(r"\\tag\{(\d+)\}",
                          lambda m: (report.append((ln, f"\\tag{{{m.group(1)}}}", f"\\tag{{{MAP[int(m.group(1))]}}}",
                                                    "tag")) or f"\\tag{{{MAP[int(m.group(1))]}}}")
                          if int(m.group(1)) in MAP else m.group(0), line)

        def ref(m):
            before = line[max(0, m.start() - 60):m.start()]
            names_main = any(n in before for n in MAIN_NAMES)
            names_other = any(n in before[-30:] for n in OTHER_NOTE)
            if is_main and names_other and not names_main:
                applies = False
            elif is_main:
                applies = True
            else:
                applies = names_main and not any(n in before[before.rfind("main note") if "main note" in before
                                                             else 0:] for n in OTHER_NOTE)
            if not applies:
                return m.group(0)
            new_group, status = remap(m.group(3))
            if status == "same":
                return m.group(0)
            if status == "hand":
                report.append((ln, m.group(0), "(left alone)", "HAND: " + before[-45:]))
                return m.group(0)
            new = f"{m.group(1)}{m.group(2)}{new_group}"
            report.append((ln, m.group(0), new, before[-45:]))
            return new

        lines[ln - 1] = REF.sub(ref, line)
    for ln, old, new, ctx in report:
        print(f"  {p.name}:{ln}: {old!r} -> {new!r}   [{ctx}]")
    if not dry and report:
        out = "\n".join(lines)
        if crlf:
            out = out.replace("\n", "\r\n")
        p.write_bytes(out.encode("utf-8"))
    return len([r for r in report if r[2] != "(left alone)"]), len([r for r in report if r[2] == "(left alone)"])


def main(args):
    dry = "--dry-run" in args
    files = [a for a in args if a != "--dry-run"]
    total = hand = 0
    for i, f in enumerate(files):
        print(f"{f}{' (main note)' if i == 0 else ''}:")
        c, h = process(f, i == 0, dry)
        total += c
        hand += h
    print(f"{'would change' if dry else 'changed'} {total} items; {hand} left for a hand edit")


if __name__ == "__main__":
    main(sys.argv[1:])
