"""Stack downscaled flow diagrams into review sheets for the visual check (a few figures per sheet, each with its
file name above it).

Usage: python flow_contact_sheet.py <out folder> <per sheet> <png> [<png> ...]
Writes <out folder>/sheet_01.png, sheet_02.png, ... at about 150 dpi of the original size.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    out, per = Path(sys.argv[1]), int(sys.argv[2])
    files = [Path(p) for p in sys.argv[3:]]
    out.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for s in range(0, len(files), per):
        ims = []
        for f in files[s:s + per]:
            im = Image.open(f).convert("RGB")
            im = im.resize((im.width // 4, im.height // 4), Image.LANCZOS)
            ims.append((f.stem, im))
        w = max(im.width for _, im in ims)
        h = sum(im.height + 40 for _, im in ims)
        sheet = Image.new("RGB", (w, h), "white")
        draw = ImageDraw.Draw(sheet)
        y = 0
        for name, im in ims:
            draw.text((6, y + 8), name, fill=(158, 64, 61), font=font)
            sheet.paste(im, (0, y + 36))
            y += im.height + 40
        path = out / f"sheet_{s // per + 1:02d}.png"
        sheet.save(path)
        print(path)


if __name__ == "__main__":
    main()
