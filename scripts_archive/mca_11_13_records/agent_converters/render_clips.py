"""Render selected figure regions of a PDF at high resolution.

Usage: python -P render_clips.py <pdf_path> <out_dir> <dpi>
Clip boxes are given in PDF points (1/72 in), derived from 160 dpi page renders
(points = pixels * 72 / 160).
"""
import sys
import pymupdf

pdf_path, out_dir, dpi = sys.argv[1], sys.argv[2], int(sys.argv[3])

PX = 72.0 / 160.0  # points per pixel of the 160 dpi renders

# name: (1-based page, x0_px, y0_px, x1_px, y1_px) in 160 dpi pixel coordinates
clips = {
    "p11_fig09": (11, 140, 295, 650, 680),
    "p11_fig12": (11, 760, 295, 1250, 680),
    "p11_fig13": (11, 760, 740, 1250, 1115),
    "p11_fig14": (11, 760, 1165, 1250, 1545),
    "p11_fig10": (11, 140, 740, 650, 1115),
    "p11_fig11": (11, 140, 1165, 650, 1545),
    "p12_fig15": (12, 100, 180, 610, 560),
    "p12_fig16": (12, 100, 630, 610, 1010),
    "p12_fig17": (12, 100, 1065, 610, 1445),
    "p12_fig18": (12, 720, 180, 1230, 560),
    "p12_fig19": (12, 720, 630, 1230, 1010),
    "p12_fig20": (12, 720, 1065, 1230, 1445),
    "p13_fig24": (13, 760, 180, 1250, 560),
    "p13_fig25": (13, 760, 610, 1250, 990),
    "p13_fig26": (13, 760, 1045, 1250, 1420),
    "p14_fig27": (14, 90, 180, 610, 560),
    "p14_fig28": (14, 100, 610, 610, 990),
    "p14_fig29": (14, 100, 1040, 610, 1420),
    "p14_fig30": (14, 720, 180, 1230, 560),
    "p14_fig31": (14, 720, 610, 1230, 990),
    "p14_fig32": (14, 720, 1040, 1230, 1420),
    "p15_fig34": (15, 730, 1125, 1290, 1505),
    "p17_fig38": (17, 740, 170, 1260, 550),
    "p04_table3": (4, 60, 1070, 1260, 1570),
    "p30_jumpers": (30, 830, 1090, 1170, 1310),
}

doc = pymupdf.open(pdf_path)
print("page_count", doc.page_count)
for name, (pg, x0, y0, x1, y1) in clips.items():
    page = doc[pg - 1]
    rect = pymupdf.Rect(x0 * PX, y0 * PX, x1 * PX, y1 * PX)
    pix = page.get_pixmap(dpi=dpi, clip=rect)
    out = f"{out_dir}\\{name}.png"
    pix.save(out)
    print(name, "page", pg, "size", pix.width, "x", pix.height)
