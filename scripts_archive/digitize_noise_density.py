"""Digitize a log-log noise-density plot drawn by matplotlib into one curve per pixel column.

Usage:
  python digitize_noise_density.py <plot.png> <out_dir> --x-ref EXP --y-ref EXP
         [--curve NAME=#RRGGBB ...] [--window 11] [--check]

What it does, in order:
1. Frame. The black axes spines bound the data area; everything below works inside them.
2. Axes. Light-grey gridlines that run across most of the data area are found on both axes. On a log axis with minor
   gridlines at 2..9 the widest gap in every decade is the one from the decade line to the 2x line, which marks the
   decade lines. All gridlines are then fitted to  position = a + s * (m + log10 k)  by least squares, giving the
   pixels per decade s; the residuals are printed (they should be about a pixel). --x-ref is the exponent of the
   lowest decade line found on the x axis and --y-ref that of the lowest decade line found on the y axis; read both
   off the tick labels (the script prints the decade lines it found with the values they receive, and --check marks
   them on the image).
3. Legend. Black text inside the data area belongs to the legend. Its rows, widened by a margin, are masked from the
   left spine to just past the text, which covers the legend's line samples.
4. Curves. Pixels within a colour distance of a curve's colour belong to that curve. In every pixel column the rows a
   curve covers are converted to values: top (largest), bottom (smallest) and centre (the median of the covered rows,
   which is the geometric centre of the band the plotted line sweeps in that column), with the number of pixels.
5. Floor. A running median over --window columns of the column centres (in log) removes spurs narrower than about
   half the window; it is the curve to integrate for the noise, while top minus floor shows the spurs.
Each curve goes to <out_dir>/<image stem>_<name>.csv with the columns
  f_lo_Hz, f_Hz, f_hi_Hz (the column's edges and centre), centre, floor, top, bottom (V/rtHz), n_px.
--check also writes <out_dir>/<image stem>_check.png: the image with each floor drawn in black and the decade lines
marked in red on the frame, for comparison by eye.
The paths are arguments, so this archived copy holds no machine-specific paths.
"""
import argparse
import csv
import os

import numpy as np
from PIL import Image, ImageDraw


def load_rgb(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, im)
    return np.asarray(im.convert("RGB")).astype(int)


def frame(img):
    black = img.sum(axis=2) < 200
    h, w = black.shape
    cols = np.where(black.sum(axis=0) > 0.5 * h)[0]
    rows = np.where(black.sum(axis=1) > 0.5 * w)[0]
    left, right = cols[cols < w / 2].max() + 1, cols[cols > w / 2].min() - 1
    top, bottom = rows[rows < h / 2].max() + 1, rows[rows > h / 2].min() - 1
    return left, right, top, bottom


def merge(idx, weight):
    """Merge runs of adjacent indices into single lines at their weighted centres."""
    out, run = [], [idx[0]]
    for i in idx[1:]:
        if i == run[-1] + 1:
            run.append(i)
        else:
            out.append(run)
            run = [i]
    out.append(run)
    return [float(np.average(r, weights=[weight[i] for i in r])) for r in out]


def gridlines(img, box):
    left, right, top, bottom = box
    sub = img[top:bottom + 1, left:right + 1]
    r, g, b = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    grey = (abs(r - g) < 10) & (abs(g - b) < 10) & (r > 140) & (r < 236)
    darkness = 255 - r
    colw = (grey * darkness).sum(axis=0)
    roww = (grey * darkness).sum(axis=1)
    cols = np.where(grey.sum(axis=0) > 0.30 * sub.shape[0])[0]
    rows = np.where(grey.sum(axis=1) > 0.30 * sub.shape[1])[0]
    xs = [left + c for c in merge(list(cols), colw)]
    ys = [top + r for r in merge(list(rows), roww)]
    # the frame's own anti-aliased inner edge is not a gridline
    xs = [x for x in xs if left + 3 < x < right - 3]
    ys = [y for y in ys if top + 3 < y < bottom - 3]
    return xs, ys


def log_axis(positions):
    """positions ascending in value; returns (a, s, residual rms, decade positions, lines dropped).

    Lines that are not gridlines (a legend border, for instance) do not fit the log pattern; they are dropped one at
    a time, worst first, while their residual exceeds 2.5 px, and the fit is repeated."""
    p = np.asarray(positions, float)
    g = np.diff(p)
    big = np.where(g > 0.75 * g.max())[0]
    starts = p[big]
    s0 = float(np.median(np.diff(starts)))
    keep = np.ones(len(p), bool)
    dropped = []
    while True:
        u = (p - starts[0]) / s0
        m = np.floor(u + 0.02)
        k = np.round(10 ** (u - m))
        m = np.where(k >= 10, m + 1, m)
        k = np.where(k >= 10, 1, k)
        model = m + np.log10(k)
        A = np.vstack([np.ones_like(model), model]).T
        (a, s), *_ = np.linalg.lstsq(A[keep], p[keep], rcond=None)
        res = p - (a + s * model)
        worst = int(np.argmax(np.where(keep, abs(res), -1)))
        if abs(res[worst]) <= 2.5:
            break
        keep[worst] = False
        dropped.append(float(p[worst]))
        s0 = float(s)
    rms = float(np.sqrt(np.mean(res[keep] ** 2)))
    decades = [a + s * i for i in range(int(round((p[keep].max() - a) / s)) + 1)]
    return float(a), float(s), rms, np.array(decades), dropped


def legend_mask(img, box, margin=14):
    left, right, top, bottom = box
    sub = img[top:bottom + 1, left:right + 1]
    black = sub.sum(axis=2) < 200
    ys, xs = np.where(black)
    mask = np.zeros(sub.shape[:2], bool)
    if len(ys):
        y0, y1 = max(0, ys.min() - margin), min(sub.shape[0] - 1, ys.max() + margin)
        x1 = min(sub.shape[1] - 1, xs.max() + margin)
        mask[y0:y1 + 1, 0:x1 + 1] = True
    return mask


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("out_dir")
    ap.add_argument("--x-ref", type=float, required=True)
    ap.add_argument("--y-ref", type=float, required=True)
    ap.add_argument("--curve", action="append", default=[])
    ap.add_argument("--window", type=int, default=11)
    ap.add_argument("--tol", type=float, default=70.0)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    curves = dict(c.split("=") for c in args.curve) or {"blue": "#1f77b4", "orange": "#ff7f0e"}

    img = load_rgb(args.image)
    box = frame(img)
    left, right, top, bottom = box
    xs, ys = gridlines(img, box)
    ax_, sx, rx, xdec, xdrop = log_axis(xs)
    ay_, sy, ry, ydec, ydrop = log_axis([-y for y in reversed(ys)])
    print(f"frame: x {left}..{right}, y {top}..{bottom}")
    print(f"x axis: {len(xs)} gridlines, {len(xdrop)} dropped {xdrop}, {sx:.2f} px per decade, residual {rx:.2f} px; "
          "decade lines at " + ", ".join(f"{x:.1f} (1e{args.x_ref + i:g})" for i, x in enumerate(xdec)))
    print(f"y axis: {len(ys)} gridlines, {len(ydrop)} dropped {[-v for v in ydrop]}, {sy:.2f} px per decade, residual "
          f"{ry:.2f} px; decade lines at " + ", ".join(f"{-y:.1f} (1e{args.y_ref + i:g})" for i, y in enumerate(ydec)))

    def x_to_log(x):
        return args.x_ref + (x - ax_) / sx

    def row_to_log(row):
        return args.y_ref + (-row - ay_) / sy

    lmask = legend_mask(img, box)
    stem = os.path.splitext(os.path.basename(args.image))[0]
    os.makedirs(args.out_dir, exist_ok=True)
    sub = img[top:bottom + 1, left:right + 1]
    floors = {}
    for name, hexc in curves.items():
        dist = np.sqrt(((sub - hex_rgb(hexc)) ** 2).sum(axis=2))
        on = (dist < args.tol) & ~lmask
        recs = []
        for c in range(sub.shape[1]):
            rws = np.where(on[:, c])[0]
            if len(rws) == 0:
                continue
            x = left + c
            lv = [row_to_log(top + rr) for rr in (rws.min(), np.median(rws), rws.max())]
            recs.append([x, lv[1], lv[0], lv[2], len(rws)])
        rec = np.array(recs, float)
        half = args.window // 2
        cen = rec[:, 1]
        flo = np.array([np.median(cen[max(0, i - half): i + half + 1]) for i in range(len(cen))])
        floors[name] = (rec[:, 0], flo)
        path = os.path.join(args.out_dir, f"{stem}_{name}.csv")
        with open(path, "w", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow(["f_lo_Hz", "f_Hz", "f_hi_Hz", "centre_V_rtHz", "floor_V_rtHz", "top_V_rtHz",
                         "bottom_V_rtHz", "n_px"])
            for (x, lc, lt, lb, n), lf in zip(rec, flo):
                wr.writerow([f"{10 ** x_to_log(x - 0.5):.6g}", f"{10 ** x_to_log(x):.6g}", f"{10 ** x_to_log(x + 0.5):.6g}",
                             f"{10 ** lc:.5g}", f"{10 ** lf:.5g}", f"{10 ** lt:.5g}", f"{10 ** lb:.5g}", int(n)])
        print(f"{name}: {len(rec)} columns, f {10 ** x_to_log(rec[0, 0]):.4g} to {10 ** x_to_log(rec[-1, 0]):.4g} Hz -> {path}")

    if args.check:
        im = Image.open(args.image).convert("RGB")
        dr = ImageDraw.Draw(im)
        for name, (x, flo) in floors.items():
            pts = [(float(xx), float(-(lf - args.y_ref) * sy - ay_)) for xx, lf in zip(x, flo)]
            dr.line(pts, fill=(0, 0, 0), width=2)
        for xd in list(xdec) + [ax_ + sx * len(xdec)]:
            dr.line([(xd, bottom - 12), (xd, bottom)], fill=(220, 0, 0), width=3)
        for yd in ydec:
            dr.line([(left, -yd), (left + 12, -yd)], fill=(220, 0, 0), width=3)
        dr.rectangle([left, top, right, bottom], outline=(0, 160, 0))
        out = os.path.join(args.out_dir, f"{stem}_check.png")
        im.save(out)
        print("check image:", out)


if __name__ == "__main__":
    main()
