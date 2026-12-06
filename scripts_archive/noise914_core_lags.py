"""Which ADC cores carry the noise correlation at lags near 112 samples in the DHO914S records (main note Section 5.13).

For each record: the record minus its eight per-core means, high-passed above about 3 MHz (as noise914_ripple.py),
then per core phase j = n mod 8 of the later sample: its standard deviation, and the correlation coefficient
corr(x[n], x[n - L]) for every lag L from 1 to 240 samples. Prints, per record, the per-core deviations and every
(phase, lag) entry with |corr| above a threshold, plus the overall r(L) at L = 112, 115, 224 for comparison with the
1 mV/div record, where the input stage's noise, not the converter's, dominates. The core phase of a record's first
sample is arbitrary, so phase labels are not comparable between records; the per-core offsets printed first serve to
match cores across records.

Usage: python noise914_core_lags.py <data_dir> <noise_psd_dir> <out_dir>
"""

import json
import sys
from pathlib import Path

import numpy as np

RANGES = ["RigolDS1mV0", "RigolDS10mV0", "RigolDS20mV0", "RigolDS50mV0", "RigolDS100mV0", "RigolDS1V0",
          "RigolDS2V0", "RigolDS10V0"]
THRESH = 0.08
MAXLAG = 240


def prepare(v, n_use=1 << 24):
    x = v[:n_use] - v[:n_use].mean()
    x = x.reshape(-1, 8)
    offsets = x.mean(axis=0)
    x = (x - offsets).ravel()
    k = 417
    c = np.concatenate(([0.0], np.cumsum(x)))
    ma = (c[k:] - c[:-k]) / k
    start = k // 2
    start += (-start) % 8  # keep the core phase of index 0 unchanged
    hp = x[start: start + ma.size - (start - k // 2)] - ma[start - k // 2:]
    return offsets, hp


def table(x):
    n = x.size - x.size % 8
    x = x[:n]
    tab = np.zeros((8, MAXLAG + 1))
    sd = np.zeros(8)
    for j in range(8):
        a_idx = np.arange(MAXLAG + j + (-(MAXLAG + j) % 8) + j, n, 8) if False else None
        idx = np.arange(j, n, 8)
        idx = idx[idx >= MAXLAG]
        a = x[idx]
        sd[j] = a.std()
        for L in range(1, MAXLAG + 1):
            b = x[idx - L]
            tab[j, L] = np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b))
    return sd, tab


def main():
    data_dir, npsd_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402
    out = {}
    for name in RANGES:
        rec = npsd.load_record(data_dir / f"{name}.bin")
        (ch,) = list(rec.counts)
        q = rec.volts_per_count(ch)
        v = rec.counts[ch].astype(np.float64)
        offsets, x = prepare(v)
        sd, tab = table(x)
        overall = {L: float(np.mean(tab[:, L] * sd ** 2) / np.mean(sd ** 2)) for L in (112, 115, 224)}
        strong = [(int(j), int(L), float(tab[j, L])) for j in range(8) for L in range(4, MAXLAG + 1)
                  if abs(tab[j, L]) > THRESH]
        strong.sort(key=lambda t: -abs(t[2]))
        out[name] = dict(offsets_counts=offsets.tolist(), sd_counts=sd.tolist(), overall=overall, strong=strong[:40])
        print(f"{name}: per-core offset (counts) " + " ".join(f"{o:+.1f}" for o in offsets))
        print(f"   per-core sd (counts, >3 MHz) " + " ".join(f"{s:.2f}" for s in sd) +
              f"   [1 count = {q*1e6:.3f} uV]")
        print("   overall r(112) {:+.4f}  r(115) {:+.4f}  r(224) {:+.4f}".format(overall[112], overall[115], overall[224]))
        print("   strongest (phase j of the later sample, lag L, corr): " +
              ", ".join(f"j{j} L{L} {c:+.3f}" for j, L, c in strong[:16]))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "noise914_core_lags.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
