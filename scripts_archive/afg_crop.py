"""Render rectangular crops (PDF points) of the one-page AFG schematic.

Usage: python afg_crop.py <pdf> <outdir> name:x0,y0,x1,y1@dpi [...]
"""
import sys
from pathlib import Path

import pymupdf

pdf, outdir = sys.argv[1], Path(sys.argv[2])
outdir.mkdir(parents=True, exist_ok=True)
page = pymupdf.open(pdf)[0]
for spec in sys.argv[3:]:
    name, rest = spec.split(":")
    rect, dpi = rest.split("@")
    x0, y0, x1, y1 = (float(v) for v in rect.split(","))
    pix = page.get_pixmap(dpi=int(dpi), clip=pymupdf.Rect(x0, y0, x1, y1))
    out = outdir / f"{name}.png"
    pix.save(out)
    print(out.name, pix.width, "x", pix.height)
