"""The DHO914S's noise with three supplies: the USB-PD adapter, the power bank (records ...PB0) and the alternative
supply (records ...ALTPSU0), compared band by band (main note Section 5.13, power-supply plan Section 1).

Each record is cut into K = 16 consecutive segments of equal length (3.1 million samples, 2.5 ms). Per segment and
band, the one-sided density from a Welch estimate (Hann, 50 % overlap; 2^20-sample windows for 1.8-100 kHz,
2^14 for 0.1-10 MHz, 2^12 for 10-125 and 125-625 MHz) is integrated over the band, lines included, since a supply's
lines are part of what is compared. The band power of a record is the mean over its segments, in dB, with the
standard error s/sqrt(K) of the segment values in dB; a pair of records is compared by the difference of these
means and a Welch t test on the segment values in dB. The density at 10, 30 and 100 kHz (median over +-10 %
of the frequency, 2^20-sample windows) is given at the BNC in nV/sqrt(Hz), with the excess sqrt(S_b - S_a) of the
second record over the first.

Usage: python noise914_supply_compare.py <data_dir> <noise_psd_dir> <out_dir>
Writes <out_dir>/noise914_supply_compare.json and prints the tables.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.signal import welch

FS = 1.25e9
K = 16
BANDS = ((1.8e3, 1e5, 1 << 20), (1e5, 1e7, 1 << 14), (1e7, 1.25e8, 1 << 12), (1.25e8, 6.25e8, 1 << 12))
POINTS = (1e4, 3e4, 1e5)  # 2^20-sample windows give 1.19 kHz bins, too coarse for a point at 3 kHz
PAIRS = [("RigolDS50mV0", "RigolDS50mVALTPSU0"), ("RigolDS100mV0", "RigolDS100mVALTPSU0"),
         ("RigolDS1V0", "RigolDS1VALTPSU0"),
         ("RigolDS1mV0", "RigolDS1mVPB0"), ("RigolDS50mV0", "RigolDS50mVPB0"), ("RigolDS100mV0", "RigolDS100mVPB0"),
         ("RigolDS50mVPB0", "RigolDS50mVALTPSU0"), ("RigolDS100mVPB0", "RigolDS100mVALTPSU0")]


def segment_values(v):
    n = v.size // K
    bands = np.zeros((K, len(BANDS)))
    dens = np.zeros((K, len(POINTS)))
    for k in range(K):
        seg = v[k * n:(k + 1) * n]
        seg = seg - seg.mean()
        for b, (lo, hi, nper) in enumerate(BANDS):
            f, S = welch(seg, fs=FS, window="hann", nperseg=nper, noverlap=nper // 2, scaling="density")
            sel = (f >= lo) & (f < hi)
            bands[k, b] = np.trapezoid(S[sel], f[sel])
            if b == 0:
                for p, fx in enumerate(POINTS):
                    dens[k, p] = np.median(S[(f > fx / 1.1) & (f < fx * 1.1)])
    return bands, dens


def main():
    data_dir, npsd_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402
    names = sorted({n for p in PAIRS for n in p})
    vals = {}
    for name in names:
        rec = npsd.load_record(data_dir / f"{name}.bin")
        (ch,) = list(rec.counts)
        v = rec.counts[ch].astype(np.float64) * rec.volts_per_count(ch)
        bands, dens = segment_values(v)
        vals[name] = dict(bands_db=(10 * np.log10(bands)).tolist(), dens=dens.tolist(), time=rec.attrs.get("acquired_at"))
        print(name, vals[name]["time"], " ".join(f"{np.mean(10*np.log10(bands[:, b])):.2f}" for b in range(len(BANDS))),
              flush=True)
        del v
    out = {"records": vals, "pairs": []}
    for a, b in PAIRS:
        A, B = np.array(vals[a]["bands_db"]), np.array(vals[b]["bands_db"])
        rows = []
        print(f"\n{b} against {a}")
        for i, (lo, hi, _) in enumerate(BANDS):
            d = B[:, i].mean() - A[:, i].mean()
            se = np.hypot(A[:, i].std(ddof=1), B[:, i].std(ddof=1)) / np.sqrt(K)
            w = stats.ttest_ind(B[:, i], A[:, i], equal_var=False)
            rows.append(dict(lo=lo, hi=hi, diff_db=float(d), se_db=float(se), t=float(w.statistic), p=float(w.pvalue)))
            print(f"  {lo:9.3g}-{hi:9.3g} Hz: {d:+.3f} +- {se:.3f} dB (t {w.statistic:+.2f}, p {w.pvalue:.2g})")
        Da, Db = np.array(vals[a]["dens"]), np.array(vals[b]["dens"])
        pts = []
        for p, fx in enumerate(POINTS):
            sa, sb = np.sqrt(Da[:, p].mean()), np.sqrt(Db[:, p].mean())
            exc = np.sqrt(max(Db[:, p].mean() - Da[:, p].mean(), 0.0))
            pts.append(dict(f=fx, a_nV=float(sa * 1e9), b_nV=float(sb * 1e9), excess_nV=float(exc * 1e9)))
            print(f"    at {fx:7.0f} Hz: {sa*1e9:9.1f} -> {sb*1e9:9.1f} nV/rtHz; excess {exc*1e9:8.1f}")
        out["pairs"].append(dict(a=a, b=b, bands=rows, points=pts))
    (out_dir / "noise914_supply_compare.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
