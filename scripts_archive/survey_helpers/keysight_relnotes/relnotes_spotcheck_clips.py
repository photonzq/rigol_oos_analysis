"""Spot-check of the release-notes reading: clip the region around chosen phrases in the newest Infiniium release
notes (11.51.00102, which contains all older sections word for word) and stack the clips, labelled with the PDF page,
into a few montage images at 160 dpi for reading by eye. The text layer only locates the phrase; the reading is done
on the rendered clips.

Usage: python -P relnotes_spotcheck_clips.py <release-notes.pdf> <output folder>
"""
import sys
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw

PHRASES = [
    "Real Time Spectrum",                  # 11.05.00514: RTSA, FMT, HW DDC, frequency extension added
    "RTSA color scheme",                   # 11.06.00401 fixes
    "DDC 2GHz span",
    "switching to RTSA",                   # 11.10.00202: mode switch error
    "RTSA bandwidth enabled",              # 11.15.00001: demoall 160 MHz
    "Frequency Mast Trigger",              # 11.15.00001: mask position vs horizontal reference
    "Zone Trigger",                        # 11.10.00105: software zone trigger on FFT magnitude
    "D9010WSAA",                           # 11.20.00001: UXR RTSA packages
    "IF Magnitude Trigger",                # 11.20.00001: MXR/EXR IF magnitude trigger
    "OK button",                           # 11.25.00202: FMT dialog in Touch mode
    "between Scope and RTSA",              # 11.30.00003 fixes
    "editing RTSA masks",
    "Start and Stop frequency controls",   # 11.30.00406 fixes
    "second channel in RTSA",
    "Invalid CF and Span",                 # 11.40.00002
    "instead of hertz",                    # 11.40.00401 (exact wording unknown; fallbacks below)
    "Spectrum Analysis (DDC)",             # 11.50.00401
    "Spectrum Control",                    # 11.51.00102
]
FALLBACK = {"instead of hertz": ["Hz", "hertz", "seconds"]}
DPI = 160
ABOVE, BELOW = 28, 44  # points of context above and below the phrase


def clips(doc, phrase):
    found = []
    for pno in range(doc.page_count):
        page = doc[pno]
        rects = page.search_for(phrase)
        if not rects and phrase in FALLBACK:
            continue
        for r in rects:
            found.append((pno, r))
    return found


def main():
    pdf, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    images = []
    for phrase in PHRASES:
        hits = clips(doc, phrase)
        if not hits and phrase in FALLBACK:
            for alt in FALLBACK[phrase]:
                hits = [(p, r) for p, r in clips(doc, alt) if "RTSA" in doc[p].get_text()]
                if hits:
                    break
        print(f"{phrase!r}: {[(p + 1, round(r.y0)) for p, r in hits]}")
        for pno, r in hits[:3]:
            page = doc[pno]
            box = pymupdf.Rect(page.rect.x0 + 30, max(page.rect.y0, r.y0 - ABOVE),
                               page.rect.x1 - 30, min(page.rect.y1, r.y1 + BELOW))
            pix = page.get_pixmap(dpi=DPI, clip=box)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            label = Image.new("RGB", (img.width, 26), "white")
            ImageDraw.Draw(label).text((6, 6), f"PDF page {pno + 1}  |  phrase: {phrase}", fill="red")
            both = Image.new("RGB", (img.width, img.height + 26), "white")
            both.paste(label, (0, 0))
            both.paste(img, (0, 26))
            images.append(both)
    # stack into montages of at most ~1800 px height
    sheet, height, n = [], 0, 0
    for img in images + [None]:
        if img is None or (height + img.height > 1800 and sheet):
            w = max(i.width for i in sheet)
            m = Image.new("RGB", (w, sum(i.height + 8 for i in sheet)), (200, 200, 200))
            y = 0
            for i in sheet:
                m.paste(i, (0, y))
                y += i.height + 8
            n += 1
            m.save(out / f"spotcheck_{n:02d}.png")
            sheet, height = [], 0
        if img is not None:
            sheet.append(img)
            height += img.height + 8
    print(f"{n} montage(s) written to {out}")


if __name__ == "__main__":
    main()
