"""Main note: new Section 5.16 (sharing the SD card with the stock system), and the three paragraphs about the two
release files and the signature moved there from Section 5.6 (6 Dec 2026).

Step 1 (this script): checks the note's version, then
- ends Section 5.6's paragraph "Getting a build onto the scope needs the card only once" with a pointer to Section
  5.16 and removes the three paragraphs after it (the two envelopes, a .GEL in OOS's updater, the signature), whose
  content Section 5.16 now holds;
- inserts card_sharing_section_2026-12-06.md as Section 5.16, before "## 6. What the forum says";
and writes ins_card_sharing_2026-12-06.json for insert_and_renumber_figures.py (step 2), which places the five flow
diagrams of scripts_archive/flow_card.py in the new section and renumbers the note's figures (old 146-172 become
151-177). Prose paragraphs are wrapped at 118 characters; inline math, code spans, figure references and a number
with its unit are never split, and tables and display equations are kept as they are. Bytes in, bytes out (the note
has LF line endings).

Usage: python build_card_sharing_2026-12-06.py <note.md> [--apply]
"""

import hashlib
import json
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = "0217bf8170bc"
WIDTH = 118
GLUE = "\x00"

POINTER = (" How the two systems share the card, what each release file is for, and what our fork would change about "
           "them are set out in Section 5.16.")
FIRST_56 = "**Getting a build onto the scope needs the card only once.**"
MOVED_56 = ("The two files are one build in two envelopes, because two different programs receive them.",
            "OOS's own updater could take the `.GEL` as well, by taking `oos/oos.oosupd` out of it",
            "As shipped, the signature keeps nobody out, and the project says so.")
NEXT_56 = "### 5.7 Getting data off the scope: USB and the other ports"
SECTION_6 = "## 6. What the forum says"

SCRIPT = "Script: `scripts_archive/flow_card.py`."
FIGS = [
    {"anchor": "| FPGA flash, on the board, not on the card |", "key": "cardmap",
     "image": "figures/flow/mn_5_16_card_map.png",
     "caption": "What OOS and the stock system each own on the SD card (Section 5.16). OOS writes the first four bytes "
                "of `boot`, its switch, and owns `recovery` and the three parts of `backup`: the copy of the stock "
                "`boot` (32 MiB), the rollback slot (64 MiB) and `/oos` (16 MiB). It reads the calibration in "
                "`/rigol/data` and starts the stock image in the FPGA's flash, and writes neither; the loader and its "
                "tables, `resource`, `kernel`, the Android partitions and `userdata` stay as they were. The rescue set "
                "on the install stick keeps the stock `recovery` and `boot` as whole partitions, the first 36 MiB of "
                "the card and the calibration. " + SCRIPT},
    {"anchor": "which builds a boot counter with one try out of a loader that has none", "key": "poweron",
     "image": "figures/flow/mn_5_16_power_on.png",
     "caption": "How a power-on chooses between the two systems (Section 5.16). The stock loader checks the magic and "
                "the SHA-1 of `boot`: with `KRNL` the stock system starts; with `OOSK`, the four bytes that OOS "
                "writes, it refuses `boot` and tries `recovery`, where the OOS image starts if the loader accepts it, "
                "and the copy of the stock `boot` in `backup` if it does not (a refusal there as well ends in Rockusb, "
                "not drawn). In one-shot mode the first program of OOS writes `KRNL` back; in persist mode the "
                "start-up watcher sets `OOSK` again after each confirmed start. The switch and the refusal into "
                "Rockusb were verified on a unit; the start of the stock copy after a refusal is still on the "
                "project's list of checks. " + SCRIPT},
    {"anchor": "so a version number can follow the stem.", "key": "onepkg",
     "image": "figures/flow/mn_5_16_one_package.png",
     "caption": "The `.GEL` as the only release file, as proposed for our fork (Section 5.16). The stock update "
                "unpacks it and runs its script as root, which saves the calibration to the stick and makes the first "
                "install (model check, rescue set, fallback copy, image, switch). The fork's updater, behind the web "
                "page, the shell and the stick, unwraps only the signed package `oos/oos.oosupd`, under a size bound "
                "and without running the script, and updates as today (signature first, kexec trial, rollback slot); "
                "a card tool on a computer unwraps it the same way to write a second card. Only the image inside "
                "reaches the card, so the card's writes do not depend on the envelope (Eq. 69); on the wire the "
                "`.GEL` of v0.2.3 is 34 % smaller than its `.oosupd`, 30.8 against 47.0 MB. " + SCRIPT},
    {"anchor": "so the stick and the shell are its routes.", "key": "stockgel",
     "image": "figures/flow/mn_5_16_stock_gel_in_oos.png",
     "caption": "Running a Rigol firmware `.GEL` inside OOS, rejected (Section 5.16). Rigol's script installs its apps "
                "with Android's package manager, which does not run under OOS, and its other steps write the FPGA "
                "flash and files under `/rigol`, which OOS never writes; run under OOS, it could stop halfway and "
                "leave the stock firmware half updated. The fork recognises such a file instead and hands it to the "
                "stock system (Figure @waysback@). " + SCRIPT},
    {"anchor": "the fork's part is to hand over to it, as above.", "key": "waysback",
     "image": "figures/flow/mn_5_16_ways_back.png",
     "caption": "The ways back to the stock system, as proposed for our fork (Section 5.16). Starting the stock system "
                "once exists today: one-shot mode starts it after every OOS start, and persist mode needs System > "
                "Boot mode > One-shot first. Removing OOS for good writes the stock `recovery` back from the rescue "
                "set after a warning and, optionally, clears `backup` (the stock copy, the rollback slot and `/oos`); "
                "today this needs the card in a reader, and issue #612 proposes it as `oos-update uninstall`. A Rigol "
                "firmware `.GEL` that OOS recognises is installed by the stock system's Storage > Upgrade after OOS "
                "has selected the stock system; what the update does to OOS afterwards has not been tried. " + SCRIPT},
]

UNITS = (r"MiB|GiB|MB|GB|Mbit/s|bytes|kHz|MHz|mV/div|V/div|mV|dB|ms|µs|ns|min|s|%")


def glue(text):
    """Join with GLUE the spaces that must not become line breaks."""
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? @", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Section 5\.16", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)  # a number stays with its unit
    text = text.replace(" §", GLUE + "§")  # a section sign stays with its document
    text = text.replace("$ = ", "$" + GLUE + "=" + GLUE)  # "$N W$ = 9.4" stays together
    for it in FIGS:  # a figure's anchor stays on one line, where insert_and_renumber_figures.py looks for it
        text = text.replace(it["anchor"], it["anchor"].replace(" ", GLUE))
    return text


def wrap(text):
    w = textwrap.TextWrapper(width=WIDTH, break_long_words=False, break_on_hyphens=False)
    return [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]


def paragraph_end(lines, start):
    end = start
    while end < len(lines) and lines[end].strip() != "":
        end += 1
    return end


def find_line(lines, prefix):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit(f"line starting {prefix[:60]!r} found {len(hits)} times")
    return hits[0]


def render_section(md):
    """Blocks separated by blank lines: headings, tables and display equations as they are, prose wrapped."""
    out = []
    for block in md.strip("\n").split("\n\n"):
        rows = block.split("\n")
        if rows[0].startswith(("#", "|", "$$")):
            new = rows
        else:
            new = wrap(" ".join(r.strip() for r in rows))
            bad = [ln for ln in new[1:] if re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln)]
            if bad:
                raise SystemExit(f"a wrapped line would start a list, quote or heading: {bad[0][:60]!r}")
        out += new + [""]
    return out[:-1]


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("note has CRLF line endings; this script expects LF")
    lines = raw.decode("utf-8").split("\n")
    n0 = len(lines)

    # 1. Section 5.6: pointer, and the three paragraphs out
    a = find_line(lines, FIRST_56)
    b = paragraph_end(lines, a)
    text = " ".join(ln.strip() for ln in lines[a:b])
    if not text.endswith("OOS never writes the FPGA flash."):
        raise SystemExit("unexpected end of the first paragraph of Section 5.6")
    first = wrap(text + POINTER)
    k = b
    for start in MOVED_56:
        if lines[k] != "" or not lines[k + 1].startswith(start):
            raise SystemExit(f"expected the paragraph {start[:50]!r} after line {k}")
        k = paragraph_end(lines, k + 1)
    if lines[k] != "" or lines[k + 1] != NEXT_56:
        raise SystemExit("expected Section 5.7 after the moved paragraphs")
    removed = k - b
    lines[a:k] = first
    print(f"Section 5.6: first paragraph {b - a} -> {len(first)} lines, {removed} lines removed")

    # 2. the new section before Section 6
    h = find_line(lines, SECTION_6)
    if lines[h - 1] != "":
        raise SystemExit("no blank line before Section 6")
    md = (HERE / "card_sharing_section_2026-12-06.md").read_text(encoding="utf-8")
    sec = render_section(md)
    lines[h:h] = sec + [""]
    print(f"Section 5.16: {len(sec)} lines inserted before line {h + 1}")

    out = "\n".join(lines)
    for it in FIGS:
        if f"@{it['key']}@" not in "\n".join(sec):
            raise SystemExit(f"@{it['key']}@ not cited in the section")
        if out.count(it["anchor"]) != 1:
            raise SystemExit(f"anchor of {it['key']} found {out.count(it['anchor'])} times")
        if not (note.parent / it["image"]).exists():
            raise SystemExit(f"missing image {it['image']}")
    s56 = "\n".join(lines[find_line(lines, "### 5.6 "):find_line(lines, NEXT_56)])
    for moved in MOVED_56:
        if moved in s56:
            raise SystemExit(f"moved paragraph still in Section 5.6: {moved[:50]!r}")
    long_lines = [ln[:50] for ln in sec + first if len(ln) > WIDTH and not ln.startswith(("|", "$$"))]
    if long_lines:
        print("lines over the width (a single long token):", long_lines)
    print(f"lines: {n0} -> {len(lines)}")
    (HERE / "ins_card_sharing_2026-12-06.json").write_text(json.dumps(FIGS, indent=1, ensure_ascii=False),
                                                         encoding="utf-8")
    if "--apply" in sys.argv:
        data = out.encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
