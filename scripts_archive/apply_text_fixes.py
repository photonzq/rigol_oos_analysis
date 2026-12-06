"""Apply a reviewed list of text fixes to a note: each fix replaces one exact passage that must occur exactly once.

Usage:
    python apply_text_fixes.py <note.md> <fixes.json> [--apply] [--only=ID,ID,...] [--skip=ID,ID,...] [--diff]

<fixes.json> is a list of objects {"id": ..., "find": ..., "replace": ..., "why": ...}, applied in order. Each `find`
must occur exactly once in the text as it stands when the fix is applied. In a note with CRLF line endings, line breaks
written as "\\n" in `find` and `replace` are read as CRLF. The script refuses fixes that change the number of figures
(image lines "![Figure") or of equation tags ("\\tag{"). It prints every fix with its line number, and with --diff the
changed lines before and after. Without --apply nothing is written; with --apply the note is written once, at the end,
and only if every selected fix applied.
"""

import difflib
import json
import sys
from pathlib import Path


def main():
    args = sys.argv[1:]
    flags = {a.split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in args if a.startswith("--")}
    pos = [a for a in args if not a.startswith("--")]
    note, fixes = Path(pos[0]), json.loads(Path(pos[1]).read_text(encoding="utf-8"))
    only = set(flags["--only"].split(",")) if "--only" in flags else None
    skip = set(flags["--skip"].split(",")) if "--skip" in flags else set()
    raw = note.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    if crlf and raw.replace("\r\n", "").count("\n"):
        raise SystemExit("mixed line endings; fix them first")
    text = raw
    failed = 0
    for fx in fixes:
        fid = str(fx.get("id", "?"))
        if (only is not None and fid not in only) or fid in skip:
            continue
        find, repl = fx["find"], fx["replace"]
        if crlf:
            find = find.replace("\r\n", "\n").replace("\n", "\r\n")
            repl = repl.replace("\r\n", "\n").replace("\n", "\r\n")
        n = text.count(find)
        if n != 1:
            print(f"[{fid}] NOT APPLIED: found {n} times: {find[:90]!r}")
            failed += 1
            continue
        if repl.count("![Figure") != find.count("![Figure") or repl.count("\\tag{") != find.count("\\tag{"):
            print(f"[{fid}] NOT APPLIED: it would add or remove a figure or an equation tag")
            failed += 1
            continue
        at = text.index(find)
        line = text.count("\n", 0, at) + 1
        new = text.replace(find, repl)
        print(f"[{fid}] line {line}: {find.strip()[:70]!r} -> {repl.strip()[:70]!r}")
        if "--diff" in flags:
            nl = "\r\n" if crlf else "\n"
            a = text.split(nl)
            b = new.split(nl)
            for d in difflib.unified_diff(a, b, lineterm="", n=0):
                if d.startswith(("---", "+++")):
                    continue
                print("    " + d)
        text = new
    print(f"{failed} fixes not applied")
    if "--apply" in flags:
        if failed:
            raise SystemExit("nothing written, because some fixes did not apply")
        note.write_bytes(text.encode("utf-8"))
        print("written")


if __name__ == "__main__":
    main()
