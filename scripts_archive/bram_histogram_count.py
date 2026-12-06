"""Block RAM of a histogram in 7-series BRAM36 primitives, for the main note's Eq. (46) (Section 5.12).

The shapes of a RAMB36E1 are those of AMD UG473 v1.14 (7 Series FPGAs Memory Resources): Table 1-13, true dual
port, 32K x 1, 16K x 2, 8K x 4, 4K x 9, 2K x 18 and 1K x 36; Table 1-14, simple dual port, 512 x 72. Only the 9-,
18-, 36- and 72-bit widths carry parity bits (p. 12 and Table 1-14), so the narrow shapes hold 32,768 bits and the
others 36,864. Each check prints its value, the reference, the error and the tolerance:
- the most counters of w bits that one BRAM36 holds in one shape, 1,024 for w = 32 and 512 for w = 64;
- the BRAM36 of N counters when every primitive has the same shape, which Eq. (46) writes as ceil(N/1024) * w/32:
  16 for 16,384 counters of 32 bits and 2 for 1,024 sums of 64 bits (Figure 99);
- the fewest BRAM36 when each counter is cut into slices that may differ in shape, 15 for 16,384 x 32 bit, and the
  bound behind it, 27 bits at 36,864 bits per BRAM36 plus 5 bits at 32,768, i.e. 12 + 2.5;
- the bit count 16,384 x 32 / 36,864 = 14.2, below that bound.

Usage: python bram_histogram_count.py
"""

import math

SHAPES = [(1, 32768), (2, 16384), (4, 8192), (9, 4096), (18, 2048), (36, 1024), (72, 512)]  # (width, depth)


def per_bram_one_shape(w, width, depth):
    """Counters of w bits per BRAM36 in one shape: several per word if the word is wide enough, else one counter
    spread over ceil(w / width) primitives side by side."""
    if width >= w:
        return depth * (width // w)
    return depth / math.ceil(w / width)


def one_shape(n, w):
    """Fewest BRAM36 for n counters of w bits when every primitive has the same shape."""
    costs = []
    for width, depth in SHAPES:
        if width >= w:
            costs.append(math.ceil(n / (depth * (width // w))))
        else:
            costs.append(math.ceil(w / width) * math.ceil(n / depth))
    return min(costs)


def split(n, w):
    """Fewest BRAM36 for n counters of w bits when each counter is cut into slices and each slice has its own shape:
    a slice `width` bits wide over n counters takes ceil(n / depth) primitives. Unbounded knapsack over the bits."""
    cost = [0] + [math.inf] * w
    for b in range(1, w + 1):
        for width, depth in SHAPES:
            cost[b] = min(cost[b], cost[max(0, b - width)] + math.ceil(n / depth))
    return cost[w]


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:66s} value {value:8.2f}  reference {reference:8.2f}  error {err:+6.2f}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def main():
    check("most 32-bit counters per BRAM36, one shape",
          max(per_bram_one_shape(32, *s) for s in SHAPES), 1024, 0)
    check("most 64-bit sums per BRAM36, one shape", max(per_bram_one_shape(64, *s) for s in SHAPES), 512, 0)
    check("16,384 x 32 bit, one shape (BRAM36)", one_shape(16384, 32), 16, 0)
    check("16,384 x 32 bit, Eq. (46): ceil(N/1024) * w/32", math.ceil(16384 / 1024) * 32 / 32, 16, 0)
    check("1,024 x 64 bit, one shape (BRAM36, Figure 99)", one_shape(1024, 64), 2, 0)
    check("1,024 x 64 bit, Eq. (46): ceil(N/1024) * w/32", math.ceil(1024 / 1024) * 64 / 32, 2, 0)
    check("16,384 x 32 bit, slices of different shapes (BRAM36)", split(16384, 32), 15, 0)
    check("bound: 27 bits at 36,864 + 5 bits at 32,768 per BRAM36",
          27 * 16384 / 36864 + 5 * 16384 / 32768, 14.5, 0.001)
    check("bit count 16,384 x 32 / 36,864", 16384 * 32 / 36864, 14.2, 0.05)


if __name__ == "__main__":
    main()
