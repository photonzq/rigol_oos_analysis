"""Insert new figures into a note and renumber every figure of that note in reading order (one numbering per note).

Usage:
    python insert_and_renumber_figures.py <note.md> <insertions.json> [--apply] [--skip=LINE,LINE,...]

<insertions.json> is a list of objects {"anchor": text, "key": id, "image": path, "caption": text, "cite": [[find,
replace], ...]}. Each new figure goes after the paragraph (or list) that contains `anchor`, which must occur exactly
once in the note: an image line "![Figure @key@](image)", a blank line, and the caption "*Figure @key@. caption*".
Several figures after the same paragraph are placed in the order in which the text first cites them (figures not
cited in the text come last, in the order of the file). The optional "cite" pairs are applied first;
each `find` must occur exactly once, and its `replace` usually adds "(Figure @key@)" to the sentence that describes
the design. References to a new figure are written as "Figure @key@" and become numbers here.

Renumbering: every line that starts with "![Figure X](" defines the next figure number, X being an old number or a
placeholder. The caption that starts with "*Figure X." and every reference "Figure X", "Figures X and Y",
"Figures X–Y" or "Figure Xa" in the note is rewritten. A number followed by "-", "." and a digit (e.g. "Figure 3-1"
or "Figure 7.1" of an outside document) is never touched. Other references to outside documents with plain numbers
must be listed by line number in --skip (lines of the note after the insertion). Without --apply the script only
prints what it would change. Line endings (CRLF or LF) are kept.
"""

import bisect
import json
import re
import sys
from pathlib import Path

DEF = re.compile(r"^!\[Figure (\d+|@[A-Za-z0-9_]+@)\]\(")
CAP = re.compile(r"^\*Figure (\d+|@[A-Za-z0-9_]+@)\.")
TOKEN = r"(?:\d+[a-z]?|@[A-Za-z0-9_]+@)(?![-.]\d)"
REF = re.compile(r"\b(Figures?)(\s+)(" + TOKEN + r"(?:(?:,\s+|\s+and\s+|\s*–\s*|\s+to\s+)" + TOKEN + r")*)")
NUM = re.compile(r"(\d+)([a-z]?)(?![-.]\d)|@([A-Za-z0-9_]+)@")


def cite(text, items):
    for it in items:
        for find, repl in it.get("cite", []):
            n = text.count(find)
            if n != 1:
                raise SystemExit(f"cite text for {it.get('key', 'a citation')} found {n} times: {find[:70]!r}")
            text = text.replace(find, repl)
            print(f"cite: {repl[:150]}")
    return text


def insert(text, items, nl):
    """Items without "key" carry only citations (for figures that are already in the note)."""
    text = cite(text, items)
    lines = text.split(nl)
    plan = []
    for it in items:
        if "key" not in it:
            continue
        hits = [i for i, ln in enumerate(lines) if it["anchor"] in ln]
        if len(hits) != 1:
            raise SystemExit(f"anchor for {it['key']} found {len(hits)} times: {it['anchor'][:60]!r}")
        i = hits[0]
        while i < len(lines) and lines[i].strip() != "":
            i += 1
        first = text.find(f"@{it['key']}@")
        plan.append((i, first if first >= 0 else len(text), it))
    # insert from the bottom up so that earlier positions stay valid; figures at the same position go in the order
    # of their first citation in the text, then in file order
    order = sorted(range(len(plan)), key=lambda k: (plan[k][0], plan[k][1], k), reverse=True)
    for k in order:
        i, _, it = plan[k]
        block = ["", f"![Figure @{it['key']}@]({it['image']})", "", f"*Figure @{it['key']}@. {it['caption']}*"]
        lines[i:i] = block
    return nl.join(lines)


def renumber(text, nl, skip):
    lines = text.split(nl)
    mapping, n = {}, 0
    for ln in lines:
        m = DEF.match(ln)
        if m:
            n += 1
            mapping[m.group(1)] = n
    changes = []

    def sub_token(tok):
        m = NUM.fullmatch(tok)
        if not m:
            return tok
        if m.group(3):
            key = f"@{m.group(3)}@"
            if key not in mapping:
                raise SystemExit(f"reference to unknown placeholder {key}")
            return str(mapping[key])
        old, suffix = m.group(1), m.group(2)
        if old not in mapping:
            return tok
        return f"{mapping[old]}{suffix}"

    # match on the whole text, so that a citation broken over two lines ("(Figure" at a line end, "2a)" on the
    # next) is found too; the whitespace between "Figure" and the number is kept as it was
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln) + len(nl))

    def line_of(pos):
        return bisect.bisect_right(starts, pos)

    def repl(m):
        ln = line_of(m.start())
        if ln in skip:
            return m.group(0)
        new = m.group(1) + m.group(2) + re.sub(TOKEN, lambda t: sub_token(t.group(0)), m.group(3))
        if new != m.group(0):
            changes.append((ln, m.group(0).replace(nl, " / "), new.replace(nl, " / ")))
        return new

    return REF.sub(repl, text), mapping, changes


def main():
    args = sys.argv[1:]
    apply = "--apply" in args
    skip = set()
    for a in args:
        if a.startswith("--skip="):
            skip = {int(x) for x in a.split("=", 1)[1].split(",") if x}
    pos = [a for a in args if not a.startswith("--")]
    note = Path(pos[0])
    raw = note.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    if nl == "\r\n" and raw.replace("\r\n", "").count("\n"):
        raise SystemExit("mixed line endings; fix them first")
    items = json.loads(Path(pos[1]).read_text(encoding="utf-8")) if len(pos) > 1 and pos[1] != "-" else []
    text = insert(raw, items, nl) if items else raw
    text, mapping, changes = renumber(text, nl, skip)
    old = {k: v for k, v in mapping.items() if not k.startswith("@")}
    print("figure numbers, old -> new:", ", ".join(f"{k}->{v}" for k, v in old.items() if str(v) != k) or "none")
    print("new figures:", ", ".join(f"{k.strip('@')}={v}" for k, v in mapping.items() if k.startswith("@")) or "none")
    for ln_no, a, b in changes:
        print(f"line {ln_no}: {a.strip()[:80]}  ->  {b.strip()[:80]}")
    left = [i + 1 for i, ln in enumerate(text.split(nl)) if "@" in ln and re.search(r"@[A-Za-z0-9_]+@", ln)]
    if left:
        raise SystemExit(f"placeholders left on lines {left}")
    if apply:
        note.write_bytes(text.encode("utf-8"))
        print(f"written; old -> new numbers for the scripts and READMEs: {json.dumps(old)}")
    return mapping


if __name__ == "__main__":
    main()
