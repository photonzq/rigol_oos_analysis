"""Crop a region of an image and upscale it for reading.

Usage: python -I crop_zoom.py <in> <out> x0 y0 x1 y1 [scale]
"""
import sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = [int(v) for v in sys.argv[3:7]]
sc = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
im = Image.open(src).convert('RGB')
c = im.crop((x0, y0, x1, y1))
c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
c.save(dst)
print(dst, c.size, 'from', im.size)
