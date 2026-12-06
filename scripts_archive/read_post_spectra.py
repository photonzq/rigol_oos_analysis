"""Read line heights off the spectrum plots of the ENOB post ("To ENOB or not to ENOB") by pixel analysis.

Usage: python read_post_spectra.py <figure.png> [...] [--thd F0 NMAX]
The figures are log-log plots of a spectral amplitude, drawn in matplotlib's default blue. The script finds the
gridlines (decades on both axes; a gridline hidden behind the carrier does not stretch the scale), takes the top of
the plotted line in the pixel columns of chosen frequencies, and prints each in dB below the carrier, together with
the highest line away from the carrier. With --thd it also reads the harmonics 2..NMAX of the carrier F0 (Hz) that lie
inside the plot, prints each, and sums them as a THD, for the harmonics 2-5 and for all of them. Columns closer than
about 3 pixels to a neighbouring harmonic are read with a narrower window. Accuracy is about 0.5 dB, limited by the
line width. The paths are arguments, so this archived copy holds no machine-specific paths.
"""
import math
import sys

import numpy as np
from PIL import Image


def runs(v):
    out, cur = [], [v[0]]
    for a in v[1:]:
        if a == cur[-1] + 1:
            cur.append(a)
        else:
            out.append(sum(cur) / len(cur))
            cur = [a]
    out.append(sum(cur) / len(cur))
    return out


def read(path, thd=None):
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    h, w, _ = im.shape
    blue = (abs(im[:, :, 0] - 31) < 40) & (abs(im[:, :, 1] - 119) < 40) & (abs(im[:, :, 2] - 180) < 40)
    grey = ((abs(im[:, :, 0] - im[:, :, 1]) < 6) & (abs(im[:, :, 1] - im[:, :, 2]) < 6)
            & (im[:, :, 0] > 150) & (im[:, :, 0] < 215))
    gy = runs([y for y in range(h) if grey[y, :].sum() > 0.35 * w])
    gx = runs([x for x in range(w) if grey[:, x].sum() > 0.35 * h])
    x_per_dec = float(min(np.diff(gx)))          # the leftmost vertical gridline is 1e4 Hz
    y_per_dec = (gy[-1] - gy[0]) / (len(gy) - 1)

    def x_of(f):
        return gx[0] + (math.log10(f) - 4) * x_per_dec

    def top(f, half):
        x0 = int(round(x_of(f)))
        ys = [np.where(blue[:, x])[0] for x in range(x0 - half, x0 + half + 1) if 0 <= x < w]
        ys = [y.min() for y in ys if len(y)]
        return min(ys) if ys else None

    def db(y, ycar):
        return (y - ycar) / y_per_dec * 20

    name = path.replace("\\", "/").split("/")[-1]
    ycar = top(10e6 if thd is None else thd[0], 2)
    print(f"{name}: x per decade {x_per_dec:.1f} px, y per decade {y_per_dec:.2f} px, carrier top at y = {ycar}")
    mask = blue.copy()
    xc = int(round(x_of(10e6 if thd is None else thd[0])))
    mask[:, xc - 4: xc + 5] = False
    ys, xs = np.where(mask)
    ymin = ys.min()
    xm = xs[ys == ymin].mean()
    print(f"  highest line away from the carrier: {db(ymin, ycar):.1f} dB below it, near "
          f"{10 ** (4 + (xm - gx[0]) / x_per_dec) / 1e6:.3g} MHz")
    for f in (5e6, 20e6, 30e6, 50e6, 90e6, 110e6, 150e6, 200e6):
        y = top(f, 3 if f < 100e6 else 1)
        if y is not None:
            print(f"  {f / 1e6:6.1f} MHz: {db(y, ycar):6.1f} dB below the carrier")
    if thd is not None:
        f0, nmax = thd
        fmax = 10 ** (4 + (w - 1 - gx[0]) / x_per_dec)
        levels = {}
        for n in range(2, nmax + 1):
            f = n * f0
            if f > fmax:
                break
            gap = x_of(f) - x_of((n - 1) * f0)                       # pixels to the lower neighbour
            y = top(f, 3 if gap > 8 else 1 if gap > 3 else 0)
            if y is not None:
                levels[n] = db(y, ycar)
        print("  harmonics (dB below the carrier): " + ", ".join(f"H{n} {v:.1f}" for n, v in levels.items()))
        for label, ns in (("H2-H5", [n for n in levels if n <= 5]), (f"H2-H{max(levels)}", list(levels))):
            p = sum(10 ** (-levels[n] / 10) for n in ns)
            t = -10 * math.log10(p)
            print(f"  THD over {label}: {t:.1f} dB below the carrier, distortion-only ENOB {(t - 1.76) / 6.02:.2f} bits")


if __name__ == "__main__":
    args, thd = sys.argv[1:], None
    if "--thd" in args:
        i = args.index("--thd")
        thd = (float(args[i + 1]), int(args[i + 2]))
        args = args[:i] + args[i + 3:]
    for p in args:
        read(p, thd)
