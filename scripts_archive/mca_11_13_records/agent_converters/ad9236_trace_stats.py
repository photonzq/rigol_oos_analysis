"""Statistics of dense traces (FFT spectra, INL, DNL) in the AD9236 data sheet plots.

Usage: python -P ad9236_trace_stats.py <path-to-ad9236.pdf>

The traces are drawn as many short stroked chunks of the same line width. The
end point of every path item is taken as a plotted vertex; the axes are
calibrated on the plot frame (largest rectangle in the figure region).
"""
import sys
import numpy as np
import pymupdf

doc = pymupdf.open(sys.argv[1])


def frame_of(page, region):
    X0, Y0, X1, Y1 = region
    best, area = None, 0.0
    for dr in page.get_drawings():
        for it in dr["items"]:
            if it[0] == "re":
                r = it[1]
                if r.x0 >= X0 and r.x1 <= X1 and r.y0 >= Y0 and r.y1 <= Y1 and r.width * r.height > area:
                    best, area = pymupdf.Rect(r), r.width * r.height
    return best


def trace_vertices(page, frame, width, min_items=50):
    pts = []
    for dr in page.get_drawings():
        r = dr["rect"]
        if r.x1 < frame.x0 - 1 or r.x0 > frame.x1 + 1 or r.y1 < frame.y0 - 1 or r.y0 > frame.y1 + 1:
            continue
        if dr.get("type") != "s" or abs((dr.get("width") or 0) - width) > 0.01 or len(dr["items"]) < min_items:
            continue
        for it in dr["items"]:
            if it[0] in ("l", "c"):
                p = it[-1]
                pts.append((p.x, p.y))
    return np.array(pts)


def stats(name, page_no, region, xlim, ylim, width, exclude=(), windows=None):
    page = doc[page_no - 1]
    F = frame_of(page, region)
    P = trace_vertices(page, F, width)
    xv = xlim[0] + (P[:, 0] - F.x0) / F.width * (xlim[1] - xlim[0])
    yv = ylim[0] + (F.y1 - P[:, 1]) / F.height * (ylim[1] - ylim[0])
    print("=" * 78)
    print(f"{name}: PDF page {page_no}, frame=({F.x0:.2f},{F.y0:.2f},{F.x1:.2f},{F.y1:.2f}), vertices={len(P)}")
    print(f"  all vertices: min y={yv.min():.3f} at x={xv[yv.argmin()]:.3f}; max y={yv.max():.3f} at x={xv[yv.argmax()]:.3f}")
    keep = np.ones(len(xv), bool)
    for a, b in exclude:
        keep &= ~((xv >= a) & (xv <= b))
    y = yv[keep]
    pc = np.percentile(y, [5, 25, 50, 75, 95])
    print(f"  excluding {list(exclude)}: n={keep.sum()}, percentiles 5/25/50/75/95 = "
          + ", ".join(f"{v:.2f}" for v in pc) + f"; mean of dB values = {y.mean():.2f}")
    if windows:
        for a, b in windows:
            m = keep & (xv >= a) & (xv < b)
            if m.sum():
                print(f"    x in [{a},{b}): n={m.sum()}, median={np.median(yv[m]):.2f}, max={yv[m].max():.2f}, min={yv[m].min():.2f}")
    return xv, yv


if __name__ == "__main__":
    # Single-tone 8K FFTs at 80 MSPS, page 11 (0..40 MHz, -120..0 dBFS)
    stats("Figure 9 (2.5 MHz tone)", 11, (60, 130, 290, 315), (0, 40), (-120, 0), 0.5, exclude=((1.5, 3.5),),
          windows=[(0, 10), (10, 20), (20, 30), (30, 40)])
    stats("Figure 10 (39 MHz tone)", 11, (60, 330, 290, 515), (0, 40), (-120, 0), 0.5, exclude=((38.0, 40.0),),
          windows=[(0, 10), (10, 20), (20, 30), (30, 38)])
    stats("Figure 11 (70 MHz tone, aliased to 10 MHz)", 11, (60, 535, 290, 720), (0, 40), (-120, 0), 0.5,
          exclude=((9.0, 11.0),), windows=[(0, 9), (11, 20), (20, 30), (30, 40)])
    # Two-tone 8K FFTs, page 12
    stats("Figure 15 (30/31 MHz tones)", 12, (60, 75, 285, 245), (0, 40), (-120, 0), 0.5, exclude=((28.5, 32.5),),
          windows=[(0, 10), (10, 20), (20, 28.5), (32.5, 40)])
    stats("Figure 16 (69/70 MHz tones)", 12, (60, 280, 285, 450), (0, 40), (-120, 0), 0.5, exclude=((9.0, 12.5),),
          windows=[(0, 9), (12.5, 20), (20, 30), (30, 40)])
    # Figures 23 and 25 (32K FFTs at 61.44 MSPS, page 13) are embedded raster images
    # (about 375 x 180 px), not vector traces, so they are read by eye instead.
    # INL and DNL, page 12 (0..4096 codes, -1..+1 LSB)
    stats("Figure 17 (INL)", 12, (45, 485, 270, 670), (0, 4096), (-1, 1), 0.25)
    stats("Figure 20 (DNL)", 12, (325, 485, 550, 670), (0, 4096), (-1, 1), 0.25)
