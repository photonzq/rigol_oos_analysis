"""Render selected pages of one release-notes PDF to PNG, cropped to the union of
text and drawing content plus a small margin. Usage:
python -P render.py <key> <dpi> <pages, 1-based, comma/range list>
"""
import sys
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
OUT = r"<work folder>\relnotes"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
    "1151": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf",
}


def parse_pages(spec):
    pages = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    return pages


key, dpi, spec = sys.argv[1], int(sys.argv[2]), sys.argv[3]
d = pymupdf.open(SRC + "\\" + FILES[key])
for p in parse_pages(spec):
    page = d[p - 1]
    r = pymupdf.Rect()
    for b in page.get_text("blocks"):
        r |= pymupdf.Rect(b[:4])
    for dr in page.get_drawings():
        rr = dr["rect"]
        if rr.width < page.rect.width * 0.98:
            r |= rr
    for img in page.get_image_info():
        r |= pymupdf.Rect(img["bbox"])
    if r.is_empty:
        r = page.rect
    r = pymupdf.Rect(r.x0 - 8, r.y0 - 8, r.x1 + 8, r.y1 + 8) & page.rect
    pix = page.get_pixmap(dpi=dpi, clip=r)
    fn = OUT + "\\%s_p%02d.png" % (key, p)
    pix.save(fn)
    print(fn, pix.width, pix.height)
