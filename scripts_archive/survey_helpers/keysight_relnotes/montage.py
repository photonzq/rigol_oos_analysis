"""For one release-notes file, clip the region of each RTSA/DDC item from its source
page and stack the clips on montage pages, each labelled with the source page index
(1-based) and the printed page number read from that page. Renders at 160 dpi.
Usage: python -P montage.py <key>
"""
import re
import sys
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
OUT = r"<work folder>\relnotes"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
}
# (snippet to locate, lines to include)
SNIPS = [
    ("Global Gating Function", 1),
    ("Invalid CF and Span controls", 1),
    ("Channel filters are not updated", 2),
    ("Track RF Marker", 1),
    ("Start and Stop frequency controls", 2),
    ("second channel in RTSA mode", 1),
    ("defect with gated functions", 2),
    ("FFT function rendering", 2),
    ("FFT math", 2),
    ("Hardware DDC mode", 1),
    ("square root of power spectral", 1),
    ("Adds Gating function enhancements", 6),
    ("switching between Scope and RTSA", 1),
    ("editing RTSA masks", 1),
    ("Get Image for RTSA", 1),
    ("FFT vertical marker units", 1),
    ("Frequency Mask Trigger", 2),
    ("y-marker defects in RTSA", 1),
    ("Default Setup for RTSA", 1),
    ("response correction filter cache causing bad", 2),
    ("New D9010WSAA", 8),
    ("Adds IF Magnitude Trigger", 2),
    ("Total Harmonic Distortion FFT", 3),
    (":FUNCtion<F>:ADEMod", 1),
    (":MEASure:FFT:THDistortion", 1),
    ("FFT channel power", 2),
    ("tracking RF markers", 2),
    ("streaming support for the", 2),
    ("RTSA bandwidth enabled", 1),
    ("Frequency Mast Trigger", 2),
    ("Center Frequencies", 2),
    ("Power Spectral Density measurement showing", 2),
    ("switching to RTSA", 3),
    ("variable length segmented mode", 2),
    ("IF magnitude trigger for use", 1),
    ("Zone Trigger support", 3),
    ("Color Grade", 2),
    ("delta Y markers", 1),
    ("Spectral center frequency resolution", 2),
    ("RTSA color scheme", 1),
    ("FMT does not appear", 1),
    ("DDC 2GHz span", 1),
    ("RTSA on channels 5-8", 1),
    ("segmented acquisitions with HW DDC", 1),
    ("Added Real Time Spectrum Analyzer", 4),
    ("mmWave Wideband Analsysis Acceleration and Extension", 12),
    ("Hardware Accelerated Digital Down Conversion", 11),
    ("spurs in the FFT", 2),
    ("mmWave Configurable Bandwidth Window", 3),
    ("FFT error that occurs", 1),
]


def printed_number(page):
    lines = [l.strip() for l in page.get_text().splitlines() if l.strip()]
    for j, l in enumerate(lines[:8]):
        if l.startswith("Infiniium") and "Release Notes" in l and j + 1 < len(lines) and re.fullmatch(r"\d+", lines[j + 1]):
            return lines[j + 1]
    for l in lines:
        m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", l)
        if m:
            return l
    return "none"


key = sys.argv[1]
d = pymupdf.open(SRC + "\\" + FILES[key])
strips = []
for snip, nlines in SNIPS:
    for i in range(d.page_count):
        pg = d[i]
        hits = pg.search_for(snip)
        for h in hits:
            y0 = h.y0 - 4
            y1 = h.y1 + 17.5 * (nlines - 1) + 6
            clip = pymupdf.Rect(36, y0, pg.rect.width - 30, min(y1, pg.rect.height - 20))
            strips.append((i, clip, snip))
# de-duplicate overlapping strips on the same page
strips.sort(key=lambda s: (s[0], s[1].y0))
merged = []
for s in strips:
    if merged and merged[-1][0] == s[0] and s[1].y0 <= merged[-1][1].y1:
        r = merged[-1][1] | s[1]
        merged[-1] = (s[0], r, merged[-1][2] + " | " + s[2])
    else:
        merged.append(s)

W = 612 + 90
H = 790
out = pymupdf.open()
page = out.new_page(width=W, height=H)
y = 10
for i, clip, label in merged:
    h = clip.height
    if y + h + 8 > H:
        page = out.new_page(width=W, height=H)
        y = 10
    tgt = pymupdf.Rect(90, y, 90 + clip.width, y + h)
    page.show_pdf_page(tgt, d, i, clip=clip)
    page.insert_text((4, y + 11), "idx p%d" % (i + 1), fontsize=9, color=(0.8, 0, 0))
    page.insert_text((4, y + 23), "print %s" % printed_number(d[i]), fontsize=8, color=(0, 0, 0.7))
    page.draw_line((0, y + h + 3), (W, y + h + 3), color=(0.6, 0.6, 0.6), width=0.5)
    y += h + 8
for n in range(out.page_count):
    fn = OUT + "\\montage_%s_%d.png" % (key, n + 1)
    out[n].get_pixmap(dpi=160).save(fn)
    print(fn)
print("strips:", len(merged))
