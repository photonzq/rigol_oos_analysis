"""Swap two figures of a note (image line, blank line and caption), named by their image files.

Usage: python swap_figure_blocks.py <note.md> <imageA> <imageB> [--apply]

Each figure is the line "![Figure N](... imageX ...)" up to the end of its caption (the line where the caption's
closing "*" stands). The two blocks change places; the text between them stays. Afterwards run
insert_and_renumber_figures.py <note.md> - --apply, which numbers the figures in their new order and rewrites every
reference. Without --apply the script only prints the two blocks' first lines. Line endings (CRLF or LF) are kept.
"""

import sys
from pathlib import Path


def block(lines, image):
    hits = [i for i, ln in enumerate(lines) if ln.startswith("![Figure") and image in ln]
    if len(hits) != 1:
        raise SystemExit(f"image {image!r} found on {len(hits)} image lines")
    i = hits[0]
    j = i + 1
    while j < len(lines) and not lines[j].startswith("*Figure"):
        if lines[j].strip():
            raise SystemExit(f"no caption directly after the image line of {image!r}")
        j += 1
    while j < len(lines) and not lines[j].rstrip().endswith("*"):
        j += 1
    return i, j + 1


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    apply = "--apply" in sys.argv
    note = Path(args[0])
    raw = note.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    a, b = block(lines, args[1]), block(lines, args[2])
    if a[0] > b[0]:
        a, b = b, a
    if a[1] > b[0]:
        raise SystemExit("the two blocks overlap")
    print(f"block 1, lines {a[0] + 1}-{a[1]}: {lines[a[0]][:90]}")
    print(f"block 2, lines {b[0] + 1}-{b[1]}: {lines[b[0]][:90]}")
    new = lines[:a[0]] + lines[b[0]:b[1]] + lines[a[1]:b[0]] + lines[a[0]:a[1]] + lines[b[1]:]
    if apply:
        note.write_bytes(nl.join(new).encode("utf-8"))
        print("written")


if __name__ == "__main__":
    main()
