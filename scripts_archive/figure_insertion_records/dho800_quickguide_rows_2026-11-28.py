"""Add the DHO800 quick guide to the main note's Section 2.2 table and to the two indexes (28 Nov 2026).

Run from the folder that holds OOS_lockin_watch.md:
    python dho800_quickguide_rows_2026-11-28.py <expected first 12 hex digits of the main note's SHA-256>
The main note is changed only when its hash matches (another session may be editing it). Each replaced or anchoring
line must occur exactly once. Line endings are kept: the main note and the scripts index use LF, sources/README.md
uses CRLF. Prints the new hashes and the changed lines.
"""
import hashlib
import sys

sys.stdout.reconfigure(encoding="utf-8")
expect = sys.argv[1]


def sha12(data):
    return hashlib.sha256(data).hexdigest()[:12]


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def write(path, data):
    with open(path, "wb") as fh:
        fh.write(data)


# 1. Main note, Section 2.2 table: the sources of the "Analog channels" row.
MAIN = "OOS_lockin_watch.md"
data = read(MAIN)
if sha12(data) != expect:
    sys.exit(f"main note hash {sha12(data)} differs from {expect}; nothing changed")
old_row = ("| Analog channels | 2 or 4; the two-channel models carry three front-end chips and an external trigger "
           "input | 4 | data sheets; norbert.kiszka, msg6151145; OOS `docs/models.md` |")
new_row = ("| Analog channels | 2 or 4; the two-channel models carry three front-end chips and an external trigger "
           "input | 4 | data sheets; DHO800 quick guide, p. 7 (\"2+EXT\") and p. 11, item 13 (the data sheet's feature "
           "list calls this connector an output); norbert.kiszka, msg6151145; OOS `docs/models.md` |")
text = data.decode("utf-8")
assert text.count(old_row) == 1, "main-note row not found exactly once"
text = text.replace(old_row, new_row)
write(MAIN, text.encode("utf-8"))
print(MAIN, sha12(data), "->", sha12(text.encode("utf-8")))
print("   ", new_row)


def insert_after(path, anchor_start, new_line, eol):
    raw = read(path).decode("utf-8")
    lines = raw.split(eol)
    hits = [i for i, s in enumerate(lines) if s.startswith(anchor_start)]
    assert len(hits) == 1, f"{path}: anchor found {len(hits)} times"
    assert new_line not in lines, f"{path}: row already present"
    lines.insert(hits[0] + 1, new_line)
    out = eol.join(lines).encode("utf-8")
    write(path, out)
    print(path, sha12(raw.encode("utf-8")), "->", sha12(out), "| inserted after line", hits[0] + 1)
    print("   ", new_line[:160] + ("..." if len(new_line) > 160 else ""))


# 2. sources/README.md (CRLF): the quick guide, after the data sheet excerpt.
insert_after(
    "sources/README.md",
    "| `Rigol_DHO800_DHO900_DataSheet_excerpt_2023-05.pdf` |",
    "| `Rigol_DHO800_QuickGuide_QGA36100-1110_2023-05.pdf` | Rigol DHO800 quick guide QGA36100-1110 (created 11 May "
    "2023): the models with their channel counts, \"2+EXT\" for the DHO802 and DHO812 (p. 7); the front panel, whose "
    "item 13 is the external trigger input of the two-channel models (p. 11); the rear panel (p. 12) | distributor "
    "copy, `https://akizukidenshi.com/goodsaffix/DHO800_QG.pdf` | Section 2.2 |",
    "\r\n",
)

# 3. scripts_archive/README.md (LF): the PDF page helpers, and this script.
insert_after(
    "scripts_archive/README.md",
    "| `survey_helpers/pdf_inventory.py`, `survey_helpers/render_pages.py` |",
    "| `survey_helpers/pdf_pages.py`, `survey_helpers/pdf_clip.py`, `survey_helpers/pdf_locate.py` | Page tools for "
    "reading PDFs as images, with PyMuPDF loaded from the user site so that Python can run isolated: a list of pages "
    "with keyword hits and renders of chosen pages; a high-resolution render of one clipped region; the pages whose "
    "text holds given keywords (used on 28 Nov 2026 for the DHO800 and DHO900 data sheet excerpt and the DHO800 quick "
    "guide behind Section 2.2) | printed lists, PNG files |",
    "\n",
)
insert_after(
    "scripts_archive/README.md",
    "| `figure_insertion_records/` |",
    "| `figure_insertion_records/dho800_quickguide_rows_2026-11-28.py` | Adds the DHO800 quick guide to the sources of "
    "the main note's Section 2.2 table (row \"Analog channels\"), with a hash guard on the main note, and its rows to "
    "the sources index and this index (28 Nov 2026) | edited notes and indexes |",
    "\n",
)
