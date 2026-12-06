"""Read plotted curves out of a vector plot in a PDF page.

Usage:
  python -P plot_paths.py <pdf> <page_1based> <x0> <y0> <x1> <y1>
         <xmin> <xmax> <ymin> <ymax> <xeval_comma_list> [min_width]

x0..y1 : bounding box around the plot frame, in pixel coordinates of a
         160-dpi full-page render (as read off the overview PNGs).
xmin..ymax : axis values at the left/right/bottom/top edges of the plot frame.
xeval  : comma-separated list of x values at which each curve is interpolated.
min_width : stroke width (pt) separating data curves from grid lines
            (default 0.9; grid lines in this data sheet are 0.5 pt).

The frame is the largest stroked rectangle inside the box. Every stroked path
of width >= min_width that is not that rectangle is reported as a data curve;
its points (segment end points, Bezier curves flattened at 16 samples) are
mapped to data units and interpolated linearly at the requested x values
(all crossings are listed when a curve is not single-valued in x).
"""
import sys
import pymupdf

pdf = sys.argv[1]
pno = int(sys.argv[2])
bx0, by0, bx1, by1 = (float(v) * 72.0 / 160.0 for v in sys.argv[3:7])
xmin, xmax, ymin, ymax = (float(v) for v in sys.argv[7:11])
xeval = [float(v) for v in sys.argv[11].split(",") if v]
min_width = float(sys.argv[12]) if len(sys.argv) > 12 else 0.9

box = pymupdf.Rect(bx0, by0, bx1, by1)
page = pymupdf.open(pdf)[pno - 1]
paths = []
for p in page.get_drawings(extended=True):
    if p.get("type") in ("clip", "group") or "items" not in p:
        continue
    r = p["rect"]
    if r.x1 < box.x0 or r.x0 > box.x1 or r.y1 < box.y0 or r.y0 > box.y1:
        continue
    paths.append(p)

# frame = largest rectangle inside the box
frames = []
for p in paths:
    for it in p["items"]:
        if it[0] == "re":
            r = it[1]
            if r.width > 0.6 * box.width and r.height > 0.6 * box.height:
                frames.append(r)
if not frames:
    sys.exit("frame not found")
fr = max(frames, key=lambda r: r.width * r.height)
left, right, top, bot = fr.x0, fr.x1, fr.y0, fr.y1
print(f"frame pt: left {left:.2f} right {right:.2f} top {top:.2f} bottom {bot:.2f}")


def to_data(x, y):
    return (xmin + (x - left) / (right - left) * (xmax - xmin),
            ymin + (bot - y) / (bot - top) * (ymax - ymin))


# grid lines (thin, long, axis-aligned) for a calibration check
gx, gy = set(), set()
for p in paths:
    if (p.get("width") or 0) >= min_width:
        continue
    for it in p["items"]:
        if it[0] == "l":
            a, b = it[1], it[2]
            if abs(a.y - b.y) < 0.05 and abs(a.x - b.x) > 0.6 * fr.width:
                gy.add(round(to_data(a.x, a.y)[1], 2))
            if abs(a.x - b.x) < 0.05 and abs(a.y - b.y) > 0.6 * fr.height:
                gx.add(round(to_data(a.x, a.y)[0], 2))
print("grid y (data units):", sorted(gy))
print("grid x (data units):", sorted(gx))


def bez(p0, p1, p2, p3, n=16):
    out = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        out.append((a * p0.x + b * p1.x + c * p2.x + d * p3.x,
                    a * p0.y + b * p1.y + c * p2.y + d * p3.y))
    return out


curves = []
for p in paths:
    if "s" not in (p.get("type") or "") or (p.get("width") or 0) < min_width:
        continue
    pts = []
    for it in p["items"]:
        if it[0] == "l":
            seg = [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        elif it[0] == "c":
            seg = bez(it[1], it[2], it[3], it[4])
        else:
            continue
        if pts and abs(pts[-1][0] - seg[0][0]) < 1e-6 and abs(pts[-1][1] - seg[0][1]) < 1e-6:
            seg = seg[1:]
        pts += seg
    pts = [q for q in pts if left - 0.5 <= q[0] <= right + 0.5 and top - 0.5 <= q[1] <= bot + 0.5]
    if len(pts) < 2:
        continue
    curves.append((p, [to_data(*q) for q in pts]))

tol = 0.015 * abs(xmax - xmin)
for k, (p, data) in enumerate(curves):
    xs = [q[0] for q in data]
    ys = [q[1] for q in data]
    print(f"\ncurve {k}: width {p.get('width'):.3f}, {len(data)} pts, "
          f"x {min(xs):.3f}..{max(xs):.3f}, y {min(ys):.3f}..{max(ys):.3f}")
    lo, hi = min(xs), max(xs)
    for xe in xeval:
        if xe < lo - tol or xe > hi + tol:
            print(f"   x={xe:g}: outside curve range")
            continue
        if xe < lo or xe > hi:
            near = min(data, key=lambda q: abs(q[0] - xe))
            print(f"   x={xe:g}: curve ends at x={near[0]:.3f}, y = {near[1]:.3f}")
            continue
        vals = []
        for (xa, ya), (xb, yb) in zip(data[:-1], data[1:]):
            if xa != xb and (xa - xe) * (xb - xe) <= 0:
                vals.append(ya + (yb - ya) * (xe - xa) / (xb - xa))
        if not vals:
            near = min(data, key=lambda q: abs(q[0] - xe))
            vals = [near[1]]
        print(f"   x={xe:g}: y = " + ", ".join(f"{v:.3f}" for v in sorted(set(round(v, 3) for v in vals))))
