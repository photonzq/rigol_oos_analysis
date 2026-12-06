"""Statistics for the before/after-calibration comparison of the DHO914S noise (main note Section 5.13).

Inputs: the records of noise914_cal_compare.py and its JSON (which core is the noisiest, the cross-core pair, and the
alignment of cores between records).

1. Within a record (batch means): the record, prepared as in noise914_ripple_figure.py (per-core means removed,
   high-passed above about 3 MHz), is cut into K = 16 consecutive segments of equal length (about 3.1 million
   samples, 2.5 ms). Per segment:
   - r14, r28, r42: the noisiest core's correlation with its own conversions 14, 28 and 42 earlier (L = 112, 224,
     336 samples);
   - sd_rel: its noise relative to the median core; median_core_dbfs: the median core's noise above 3 MHz in dBFS;
   - cross: the cross-core correlation of the pair at 115 or 116 samples found in the whole record;
   - R_sum: the sum over L = 100..130 of the record's own correlation R(L), all cores together,
         R(L) = sum_j r_j(L) sd_j sd_(j-L mod 8) / sum_j sd_j^2,
     which is negative where the cores' noise anticorrelates near 14 conversions and positive where it correlates;
   - ripple_rms_db: the rms over 3-600 MHz of the segment's log density (Welch, Hann, 2^14-sample windows, 50 %
     overlap, lines removed as bins above three times a running median over 31 bins), less its running median over
     20 MHz and smoothed by a running mean over 1 MHz; it counts the ripple whatever its period, phase or shape;
   - ripple_pred_db: the ripple's rms that R(L) implies, (10/ln 10) sqrt(2 sum_{L=60..400} (R(L)^2 - 1/n)) with n
     the segment's length, since S(f) = S_0 (1 + 2 sum_L R(L) cos(2 pi f L/f_s)) and the cosines are orthogonal over
     the Nyquist band; lags below 60 (periods above 21 MHz) are left out as the 20 MHz detrending removes them;
   - band_dbfs: the band power from 3 to 600 MHz, lines removed, in dBFS; floor: the median density per full scale
     from 300 to 600 MHz.
   Mean, standard error s/sqrt(K) and the 95 % t interval (K - 1 degrees of freedom). Segments 2.5 ms long are far
   longer than any correlation of the noise (up to 400 samples, 0.32 us), so their values are treated as independent.
2. Between records: the pre-calibration records (50 mV/div: power bank, alternative supply, adapter; 100 mV/div: the
   same three; 1 V/div: alternative supply, adapter) estimate a between-record variance by a one-way random-effects
   model with one mean per range and a common between-record variance,
       sigma_b^2 = max(0, s_w^2 - mean(SE_i^2)),  s_w^2 = sum_r sum_i (y_ri - ybar_r)^2 / sum_r (n_r - 1),
   and a post-calibration record y is compared with the prediction for a new pre-calibration record of its range:
       t = (y - ybar_r) / sqrt(sigma_b^2 (1 + 1/n_r) + SE_y^2 + mean(SE_i^2)/n_r),
   with sum_r (n_r - 1) degrees of freedom (two-sided p).
3. Drift: the pre-calibration record means are regressed on the clock reading with one intercept per range
   (ordinary least squares, n - 4 degrees of freedom); the fitted slope, and the prediction at the post-calibration
   record's time with its 95 % prediction interval. (noise914_cal_warmup.py adds first-order warm-up models.)
Also a Welch t test between the adapter record and the post-calibration record of the same range (segment values).
4. Whole records, for the figures: the noisiest-core correlation matrix r_j(L) (8 x 401) and sd_j of each record, its
   R(L), and its density per full scale (noise914_ripple_figure.density), saved to noise914_cal_cache.npz.

Usage: python noise914_cal_stats.py <data_dir> <noise_psd_dir> <out_dir>
Reads <out_dir>/noise914_cal_compare.json, writes <out_dir>/noise914_cal_stats.json and noise914_cal_cache.npz and
prints the tables.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.ndimage import median_filter, uniform_filter1d
from scipy.signal import welch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from noise914_ripple_figure import density, per_core_corr, prepare  # noqa: E402

FS = 1.25e9
DIV_FS = 8.74
K = 16
PRE = {"50 mV/div": (0.05, ["RigolDS50mVPB0", "RigolDS50mVALTPSU0", "RigolDS50mV0"], "RigolDS50mVaftcal0"),
       "100 mV/div": (0.1, ["RigolDS100mVPB0", "RigolDS100mVALTPSU0", "RigolDS100mV0"], None),
       "1 V/div": (1.0, ["RigolDS1VALTPSU0", "RigolDS1V0"], "RigolDS1Vaftcal0")}
METRICS = ["r14", "r28", "r42", "sd_rel", "median_core_dbfs", "cross", "R_sum", "ripple_rms_db", "ripple_pred_db",
           "band_dbfs", "floor"]


def record_corr(r, sd):
    """R(L) of the whole sequence from the per-core correlations r[j, L] and the cores' sd."""
    L = np.arange(r.shape[1])
    num = np.zeros(r.shape[1])
    for j in range(8):
        num += r[j] * sd[j] * sd[(j - L) % 8]
    return num / np.sum(sd ** 2)


def spectrum_metrics(v, vdiv):
    f, S = welch(v, fs=FS, window="hann", nperseg=1 << 14, noverlap=1 << 13, scaling="density")
    f, S = f[1:], S[1:]
    med = median_filter(S, size=31, mode="nearest")
    S = np.where(S > 3 * med, med, S)
    Ld = 10 * np.log10(S)
    df = f[1] - f[0]
    trend = median_filter(Ld, size=int(20e6 / df) | 1, mode="nearest")
    smooth = uniform_filter1d(Ld - trend, size=max(int(1e6 / df), 1), mode="nearest")
    sel = (f >= 3e6) & (f <= 600e6)
    ripple_rms = float(np.sqrt(np.mean(smooth[sel] ** 2)))
    ref = DIV_FS * vdiv / (2 * np.sqrt(2))
    band = float(10 * np.log10(np.trapezoid(S[sel], f[sel]) / ref ** 2))
    floor = float(np.median(Ld[(f > 300e6) & (f < 600e6)] - 20 * np.log10(ref)))
    return ripple_rms, band, floor


def to_minutes(t):
    d, hms = t.split(" ")
    h, m, s = (int(x) for x in hms.split(":"))
    return 60 * h + m + s / 60


def segment_values(v, vdiv, core, pair):
    x = prepare(v)
    seg = (x.size // K) // (1 << 14) * (1 << 14)
    raw_seg = v.size // K
    ref = DIV_FS * vdiv / (2 * np.sqrt(2))
    vals = {m: [] for m in METRICS}
    for k in range(K):
        r, sd = per_core_corr(x[k * seg:(k + 1) * seg])
        R = record_corr(r, sd)
        vals["r14"].append(r[core, 112])
        vals["r28"].append(r[core, 224])
        vals["r42"].append(r[core, 336])
        vals["sd_rel"].append(sd[core] / np.median(sd))
        vals["median_core_dbfs"].append(20 * np.log10(np.median(sd) / ref))
        vals["cross"].append(r[pair[0], pair[1]])
        vals["R_sum"].append(np.sum(R[100:131]))
        q2 = np.sum(R[60:401] ** 2 - 1.0 / seg)
        vals["ripple_pred_db"].append(10 / np.log(10) * np.sqrt(2 * max(q2, 0.0)))
        rr, band, floor = spectrum_metrics(v[k * raw_seg:(k + 1) * raw_seg], vdiv)
        vals["ripple_rms_db"].append(rr)
        vals["band_dbfs"].append(band)
        vals["floor"].append(floor)
    return {m: np.array(a) for m, a in vals.items()}, x


def summary(a):
    m, s = float(np.mean(a)), float(np.std(a, ddof=1))
    se = s / np.sqrt(a.size)
    h = stats.t.ppf(0.975, a.size - 1) * se
    return dict(mean=m, se=se, lo=m - h, hi=m + h)


def main():
    data_dir, npsd_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402
    comp = json.loads((out_dir / "noise914_cal_compare.json").read_text())
    rec_stats, cache = {}, {}
    for group, (vdiv, pre, post) in PRE.items():
        for name in pre + ([post] if post else []):
            c = comp[name]
            rec = npsd.load_record(data_dir / f"{name}.bin")
            (ch,) = list(rec.counts)
            v = rec.counts[ch].astype(np.float64) * rec.volts_per_count(ch)
            vals, x = segment_values(v, vdiv, c["noisy_core"], (c["cross"][0], c["cross"][1]))
            r_all, sd_all = per_core_corr(x)
            f_d, L_d = density(v, vdiv)
            cache[f"{name}_r"], cache[f"{name}_sd"] = r_all, sd_all
            cache[f"{name}_R"] = record_corr(r_all, sd_all)
            cache[f"{name}_f"], cache[f"{name}_Ld"] = f_d, L_d
            rec_stats[name] = dict(group=group, time=c["time"], minutes=to_minutes(c["time"]),
                                   post=(name == post), values={m: vals[m].tolist() for m in METRICS},
                                   summary={m: summary(vals[m]) for m in METRICS})
            s = rec_stats[name]["summary"]
            print(f"{name:20s} {c['time']:>18s}  " + "  ".join(
                f"{m} {s[m]['mean']:+.3f} [{s[m]['lo']:+.3f}, {s[m]['hi']:+.3f}]" for m in METRICS), flush=True)
            del v, x
    np.savez(out_dir / "noise914_cal_cache.npz", **cache)

    # between-record model and drift regression, per metric
    tests = {}
    for m in METRICS:
        pre_names = [n for n, r in rec_stats.items() if not r["post"]]
        groups = sorted({rec_stats[n]["group"] for n in pre_names})
        y = np.array([rec_stats[n]["summary"][m]["mean"] for n in pre_names])
        se2 = np.array([rec_stats[n]["summary"][m]["se"] ** 2 for n in pre_names])
        g = [rec_stats[n]["group"] for n in pre_names]
        tmin = np.array([rec_stats[n]["minutes"] for n in pre_names])
        ss, dfw, means, counts = 0.0, 0, {}, {}
        for gr in groups:
            idx = [i for i, gg in enumerate(g) if gg == gr]
            means[gr] = float(np.mean(y[idx]))
            counts[gr] = len(idx)
            ss += float(np.sum((y[idx] - means[gr]) ** 2))
            dfw += len(idx) - 1
        s_w2 = ss / dfw
        sb2 = max(0.0, s_w2 - float(np.mean(se2)))
        X = np.column_stack([[1.0 if gg == gr else 0.0 for gg in g] for gr in groups] + [tmin - tmin.mean()])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        dof = len(y) - X.shape[1]
        resid = y - X @ beta
        s2 = float(resid @ resid / dof)
        cov = s2 * np.linalg.inv(X.T @ X)
        slope, slope_se = float(beta[-1]), float(np.sqrt(cov[-1, -1]))
        t_slope = slope / slope_se if slope_se > 0 else float("nan")
        out_m = dict(between_record_var=sb2, within_spread_var=s_w2, mean_se2=float(np.mean(se2)), df=dfw,
                     slope_per_min=slope, slope_se=slope_se, slope_t=t_slope,
                     slope_p=float(2 * stats.t.sf(abs(t_slope), dof)) if dof > 0 else float("nan"), drift_dof=dof,
                     post={})
        for name, r in rec_stats.items():
            if not r["post"]:
                continue
            gr = r["group"]
            yp, sep = r["summary"][m]["mean"], r["summary"][m]["se"]
            denom = np.sqrt(sb2 * (1 + 1 / counts[gr]) + sep ** 2 + float(np.mean(se2)) / counts[gr])
            t = (yp - means[gr]) / denom
            p = float(2 * stats.t.sf(abs(t), dfw))
            xrow = np.array([1.0 if gr == gg else 0.0 for gg in groups] + [r["minutes"] - tmin.mean()])
            pred = float(xrow @ beta)
            pred_se = float(np.sqrt(s2 + xrow @ cov @ xrow))
            h = stats.t.ppf(0.975, dof) * pred_se if dof > 0 else float("nan")
            adapter = [n for n in pre_names if rec_stats[n]["group"] == gr and not any(
                s in n for s in ("PB", "ALTPSU"))][0]
            wt = stats.ttest_ind(rec_stats[adapter]["values"][m], r["values"][m], equal_var=False)
            out_m["post"][name] = dict(value=yp, se=sep, pre_mean=means[gr], t=float(t), p=p,
                                       drift_pred=pred, drift_lo=pred - h, drift_hi=pred + h,
                                       welch_vs=adapter, welch_t=float(wt.statistic), welch_p=float(wt.pvalue))
        tests[m] = out_m
        print(f"\n{m}: between-record sd {np.sqrt(sb2):.4f} (spread sd {np.sqrt(s_w2):.4f}, mean within-record SE "
              f"{np.sqrt(np.mean(se2)):.4f}, df {dfw}); drift slope {slope:+.5f} +- {slope_se:.5f} per min "
              f"(t {t_slope:+.2f}, p {out_m['slope_p']:.3f}, df {dof})")
        for name, pr in out_m["post"].items():
            print(f"   {name}: {pr['value']:+.4f} +- {pr['se']:.4f} vs pre-calibration {pr['pre_mean']:+.4f}: "
                  f"t {pr['t']:+.1f}, p {pr['p']:.2g} (df {dfw}); linear drift predicts {pr['drift_pred']:+.4f} "
                  f"[{pr['drift_lo']:+.4f}, {pr['drift_hi']:+.4f}]; Welch vs {pr['welch_vs']}: t {pr['welch_t']:+.1f}, "
                  f"p {pr['welch_p']:.2g}")
    (out_dir / "noise914_cal_stats.json").write_text(json.dumps(dict(records=rec_stats, tests=tests), indent=1))


if __name__ == "__main__":
    main()
