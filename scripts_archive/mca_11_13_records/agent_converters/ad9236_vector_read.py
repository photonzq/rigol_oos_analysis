"""Read curve values from the vector graphics of the AD9236 data sheet plots.

Usage: python -P ad9236_vector_read.py <path-to-ad9236.pdf>

For each figure, the plot frame (largest rectangle in the figure region) is
used to calibrate the axes; gridline positions are printed as a check of the
calibration. Stroked paths that span part of the frame are treated as curves;
cubic Bezier segments are sampled finely and the curve is interpolated at the
requested x values.
"""
import sys
import numpy as np
import pymupdf

PDF = sys.argv[1]
doc = pymupdf.open(PDF)


def bezier(p0, p1, p2, p3, n=80):
    t = np.linspace(0.0, 1.0, n)[:, None]
    P = [np.array([p.x, p.y]) for p in (p0, p1, p2, p3)]
    return ((1 - t) ** 3) * P[0] + 3 * ((1 - t) ** 2) * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def drawings_in(page, region):
    X0, Y0, X1, Y1 = region
    out = []
    for dr in page.get_drawings():
        r = dr["rect"]
        if r.x0 >= X0 - 0.5 and r.x1 <= X1 + 0.5 and r.y0 >= Y0 - 0.5 and r.y1 <= Y1 + 0.5:
            out.append(dr)
    return out


def segments(dr):
    segs = []
    for it in dr["items"]:
        if it[0] == "l":
            segs.append(np.array([[it[1].x, it[1].y], [it[2].x, it[2].y]]))
        elif it[0] == "c":
            segs.append(bezier(it[1], it[2], it[3], it[4]))
        elif it[0] == "re":
            r = it[1]
            segs.append(np.array([[r.x0, r.y0], [r.x1, r.y0], [r.x1, r.y1], [r.x0, r.y1], [r.x0, r.y0]]))
    return segs


def find_frame(drs):
    best, area = None, 0.0
    for dr in drs:
        for it in dr["items"]:
            if it[0] == "re":
                r = it[1]
                a = r.width * r.height
                if a > area:
                    best, area = pymupdf.Rect(r), a
    return best


def y_at(segs, x):
    ys = []
    for s in segs:
        xs, yy = s[:, 0], s[:, 1]
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]
            if xa == xb:
                continue
            if min(xa, xb) <= x <= max(xa, xb):
                f = (x - xa) / (xb - xa)
                ys.append(yy[i] + f * (yy[i + 1] - yy[i]))
    return ys


class Axes:
    def __init__(self, frame, xlim, ylim, xlog=False):
        self.F, self.xlim, self.ylim, self.xlog = frame, xlim, ylim, xlog

    def xv(self, x):
        f = (x - self.F.x0) / (self.F.x1 - self.F.x0)
        if self.xlog:
            a, b = np.log10(self.xlim[0]), np.log10(self.xlim[1])
            return 10 ** (a + f * (b - a))
        return self.xlim[0] + f * (self.xlim[1] - self.xlim[0])

    def xp(self, v):
        if self.xlog:
            a, b = np.log10(self.xlim[0]), np.log10(self.xlim[1])
            f = (np.log10(v) - a) / (b - a)
        else:
            f = (v - self.xlim[0]) / (self.xlim[1] - self.xlim[0])
        return self.F.x0 + f * (self.F.x1 - self.F.x0)

    def yv(self, y):
        # ylim = (value at bottom, value at top)
        f = (self.F.y1 - y) / (self.F.y1 - self.F.y0)
        return self.ylim[0] + f * (self.ylim[1] - self.ylim[0])


def analyse(name, page_no, region, xlim, ylim, xs, xlog=False, min_span=0.25, show_all_curves=True,
            stat=False):
    page = doc[page_no - 1]
    drs = drawings_in(page, region)
    frame = find_frame(drs)
    ax = Axes(frame, xlim, ylim, xlog)
    print("=" * 78)
    print(f"{name}: PDF page {page_no}, frame pt = ({frame.x0:.2f}, {frame.y0:.2f}, {frame.x1:.2f}, {frame.y1:.2f})")
    # gridlines: single straight stroked line, horizontal or vertical, inside frame
    hg, vg = [], []
    for dr in drs:
        for it in dr["items"]:
            if it[0] != "l":
                continue
            p, q = it[1], it[2]
            if abs(p.y - q.y) < 0.05 and abs(p.x - q.x) > 0.3 * frame.width:
                hg.append(round(ax.yv(p.y), 3))
            if abs(p.x - q.x) < 0.05 and abs(p.y - q.y) > 0.15 * frame.height:
                vg.append(round(ax.xv(p.x), 3))
    print("  horizontal gridlines at y-values:", sorted(set(hg)))
    print("  vertical gridlines at x-values:", sorted(set(vg)))
    curves = []
    for dr in drs:
        if dr.get("type") not in ("s", "fs"):
            continue
        r = dr["rect"]
        if (r.x1 - r.x0) < min_span * frame.width:
            continue
        if any(it[0] == "re" for it in dr["items"]):
            continue
        segs = segments(dr)
        straight = all(it[0] == "l" for it in dr["items"]) and len(dr["items"]) == 1
        if straight and (abs(r.y1 - r.y0) < 0.05 or abs(r.x1 - r.x0) < 0.05):
            continue  # gridline
        curves.append((dr, segs))
    for k, (dr, segs) in enumerate(curves):
        r = dr["rect"]
        print(f"  curve {k}: width={dr.get('width')}, dashes={dr.get('dashes')}, items={len(dr['items'])}, "
              f"x-range={ax.xv(r.x0):.3g}..{ax.xv(r.x1):.3g}, y-range={ax.yv(r.y1):.4g}..{ax.yv(r.y0):.4g}")
        if stat:
            allpts = np.vstack(segs)
            yvals = ax.yv(allpts[:, 1])
            print(f"     vertex y-values: min={yvals.min():.3f}, max={yvals.max():.3f}, median={np.median(yvals):.3f}, "
                  f"n={len(yvals)}")
        for v in xs:
            ys = y_at(segs, ax.xp(v))
            if ys:
                vals = ", ".join(f"{ax.yv(y):.3f}" for y in sorted(set(np.round(ys, 4))))
                print(f"     at x={v:g}: y = {vals}")
    return ax, drs, curves


if __name__ == "__main__":
    # Figure 14: SNR/SFDR vs sample rate @ 10 MHz (page 11)
    analyse("Figure 14", 11, (340, 530, 565, 725), (0, 100), (50, 100),
            [1, 2, 5, 10, 20, 30, 40, 50, 60, 65, 70, 80, 90, 100])
    # Figure 12 and 13: single-tone SNR/SFDR vs AIN (page 11)
    for nm, reg in (("Figure 12", (340, 130, 565, 315)), ("Figure 13", (340, 330, 565, 515))):
        analyse(nm, 11, reg, (-30, 0), (40, 100), [-30, -25, -20, -15, -10, -6, -3, -1, -0.5])
    # Figure 9, 10, 11: single-tone 8K FFTs (page 11); statistics of trace vertices
    analyse("Figure 9", 11, (60, 130, 290, 315), (0, 40), (-120, 0), [], stat=True)
    analyse("Figure 10", 11, (60, 330, 290, 515), (0, 40), (-120, 0), [], stat=True)
    analyse("Figure 11", 11, (60, 535, 290, 720), (0, 40), (-120, 0), [], stat=True)
    # Figure 21: SNR vs input frequency (page 13)
    analyse("Figure 21", 13, (60, 75, 285, 260), (0, 125), (68, 72),
            [1, 2.4, 2.5, 5, 10, 20, 39, 40, 50, 70, 100, 125])
    # Figure 22: SNR/SFDR vs clock duty cycle (page 13)
    analyse("Figure 22", 13, (60, 280, 285, 460), (30, 70), (55, 95), [30, 35, 40, 45, 50, 55, 60, 65, 70])
    # Figure 24: SFDR vs input frequency (page 13)
    analyse("Figure 24", 13, (340, 75, 565, 260), (0, 125), (70, 100), [2.5, 10, 20, 40, 70, 100, 125])
    # Figure 26: SNR/SFDR vs common-mode level (page 14)
    analyse("Figure 26", 14, (45, 530, 270, 720), (0.5, 3.0), (50, 100), [0.7, 1.0, 1.5, 2.0, 2.3, 2.5, 2.6, 2.75])
    # Figure 31: SNR vs input frequency and jitter (page 16), log x
    analyse("Figure 31", 16, (50, 355, 260, 530), (1, 1000), (40, 75), [1, 2.5, 10, 40, 70, 100, 200], xlog=True)
    # Figure 32: power and current vs sample rate (page 16); left axis 300..425 mW
    ax, drs, curves = analyse("Figure 32", 16, (325, 105, 560, 280), (10, 100), (300, 425),
                              [10, 20, 40, 50, 65, 80, 100])
    # right axis: 0..140 mA over the same frame
    print("  (right-axis conversion for Figure 32: mA = (mW_axis - 300) * 140/125)")
    # Figures 17 and 20: INL and DNL (page 12), extremes of the trace
    analyse("Figure 17", 12, (45, 485, 270, 670), (0, 4096), (-1, 1), [], stat=True)
    analyse("Figure 20", 12, (325, 485, 550, 670), (0, 4096), (-1, 1), [], stat=True)
    # Figures 23 and 25: 32K FFTs at 61.44 MSPS (page 13)
    analyse("Figure 23", 13, (60, 495, 285, 670), (0, 30.72), (-120, 0), [], stat=True)
    analyse("Figure 25", 13, (340, 280, 565, 460), (0, 30.72), (-120, 0), [], stat=True)
