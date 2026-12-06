"""Warm-up tests, the memory at 14 conversions core by core, and the offsets, for the before/after-calibration
comparison of the DHO914S noise (main note Section 5.13), from the per-segment values of noise914_cal_stats.py
and the per-core offsets of noise914_cal_compare.py. Reads only their JSON files and the matrices that
noise914_cal_stats.py saves; it touches no record.

The DHO800/900 keep no time across a power-off (no battery-backed clock; the scope sets its clock only when it is on
a network), so the clock starts every power-up from the same default, and a record's clock reading minus that
default is the time since the last power-up. The default is not known. D = 08:50 fits the earliest reading,
08:51:42, saved a minute or two after a power-up; the earlier defaults D = 08:40 and 08:30 are tried as well.

1. Warm-up models. The pre-calibration record means y_i (eight records on three ranges) are fitted by
       y_i = c_g(i) + beta h(t_i),
   one intercept c_g per range, with h(t) = 1 - exp(-t/tau), the response of a first-order thermal system with time
   constant tau, for tau = 2, 5, 10, 20, 40, 80 and 160 min, and with h(t) = t (linear drift), by ordinary least
   squares (8 records, 4 parameters, 4 degrees of freedom). For each post-calibration record the prediction at its
   range and time, with the variance of a new record s^2 (1 + x0' (X'X)^-1 x0) plus the record's own SE^2, gives
   t = (y_obs - y_pred) / sqrt(variance) and a two-sided p (4 degrees of freedom). The largest p over the models and
   defaults is the most favourable case for a warm-up explanation.
2. The memory at 14 conversions core by core, from the whole-record correlation matrices that
   noise914_cal_stats.py saves (noise914_cal_cache.npz): each core's r_j(112) in the frame of its range's first
   record, the record's own correlation R(L) summed over L = 100..130, also for its sharp part (R less its
   running median over 17 lags, which removes the smooth baseline that the front end's residual low-frequency
   noise leaves after the 3 MHz high-pass on 100 mV/div) with the ripple's rms that this part implies,
   (10/ln 10) sqrt(2 sum_{L=60..400} R_sharp(L)^2), and the six strongest pair correlations at lags 104 to 124.
3. The cores' static offsets: the power of the offset pattern in dBFS, its spread in ADC steps and the noisiest core's
   offset, per record. Their error within a record is negligible (per-core means of 6.25 million samples), so the
   comparison uses the spread between records alone: t = (y - ybar_g) / sqrt(s_w^2 (1 + 1/n_g)), df 5. Also the
   noisiest core in the frame of each range's first record, (noisy_core - shift) mod 8.

Usage: python noise914_cal_warmup.py <out_dir>
Reads <out_dir>/noise914_cal_stats.json, noise914_cal_cache.npz and noise914_cal_compare.json, writes
<out_dir>/noise914_cal_warmup.json and prints the tables.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.ndimage import median_filter

TAUS = (2, 5, 10, 20, 40, 80, 160)
DEFAULTS = {"08:50": 530.0, "08:40": 520.0, "08:30": 510.0}
WARM_METRICS = ("r14", "ripple_rms_db", "band_dbfs", "median_core_dbfs", "sd_rel")


def ols_predict(y, groups, h, post_group, post_h, post_se):
    names = sorted(set(groups))
    X = np.column_stack([[1.0 if g == n else 0.0 for g in groups] for n in names] + [h])
    # a model column that is constant within every range is not identifiable from these records
    spread = max(np.ptp([hh for hh, g in zip(h, groups) if g == n]) for n in names)
    if spread < 1e-6:
        return None
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    dof = len(y) - X.shape[1]
    resid = y - X @ beta
    s2 = float(resid @ resid / dof)
    xtx_inv = np.linalg.inv(X.T @ X)
    x0 = np.array([1.0 if post_group == n else 0.0 for n in names] + [post_h])
    pred = float(x0 @ beta)
    var = s2 * (1 + float(x0 @ xtx_inv @ x0)) + post_se ** 2
    half = stats.t.ppf(0.975, dof) * np.sqrt(var)
    return dict(beta=float(beta[-1]), beta_se=float(np.sqrt(s2 * xtx_inv[-1, -1])), pred=pred, lo=pred - half,
                hi=pred + half, dof=dof)


def re_test(pre_vals, pre_se2, pre_groups, y, se, group):
    """One-way random-effects prediction test of a new record (as in noise914_cal_stats.py)."""
    names = sorted(set(pre_groups))
    ss, dfw, means, counts = 0.0, 0, {}, {}
    for n in names:
        v = np.array([p for p, g in zip(pre_vals, pre_groups) if g == n])
        means[n], counts[n] = float(v.mean()), v.size
        ss += float(np.sum((v - v.mean()) ** 2))
        dfw += v.size - 1
    s_w2 = ss / dfw
    mse2 = float(np.mean(pre_se2))
    sb2 = max(0.0, s_w2 - mse2)
    denom = np.sqrt(sb2 * (1 + 1 / counts[group]) + se ** 2 + mse2 / counts[group])
    t = (y - means[group]) / denom
    return dict(pre_mean=means[group], sb=float(np.sqrt(sb2)), t=float(t), p=float(2 * stats.t.sf(abs(t), dfw)),
                df=dfw)


def main():
    out_dir = Path(sys.argv[1])
    st = json.loads((out_dir / "noise914_cal_stats.json").read_text())
    comp = json.loads((out_dir / "noise914_cal_compare.json").read_text())
    recs = st["records"]
    pre = [n for n, r in recs.items() if not r["post"]]
    post = [n for n, r in recs.items() if r["post"]]
    out = {"warmup": {}, "memory": {}, "offsets": {}}

    # 1. warm-up models
    print("1. Warm-up models: post-calibration value against the prediction from the eight pre-calibration records")
    for m in WARM_METRICS:
        y = np.array([recs[n]["summary"][m]["mean"] for n in pre])
        g = [recs[n]["group"] for n in pre]
        out["warmup"][m] = {}
        for name in post:
            rp = recs[name]
            res_list = []
            for dname, d0 in DEFAULTS.items():
                t_pre = np.array([recs[n]["minutes"] - d0 for n in pre])
                t_post = rp["minutes"] - d0
                for tau in TAUS + ("linear",):
                    if tau == "linear":
                        h, h0 = t_pre, t_post
                    else:
                        h, h0 = 1 - np.exp(-t_pre / tau), 1 - np.exp(-t_post / tau)
                    r = ols_predict(y, g, h, rp["group"], h0, rp["summary"][m]["se"])
                    if r is None:
                        continue
                    yobs = rp["summary"][m]["mean"]
                    sd = (r["hi"] - r["pred"]) / stats.t.ppf(0.975, r["dof"])
                    tt = (yobs - r["pred"]) / sd
                    r.update(default=dname, tau=tau, t_post_min=float(t_post), t=float(tt),
                             p=float(2 * stats.t.sf(abs(tt), r["dof"])))
                    res_list.append(r)
            best = max(res_list, key=lambda r: r["p"])
            out["warmup"][m][name] = dict(models=res_list, most_favourable=best)
            print(f"  {m:9s} {name:20s} observed {rp['summary'][m]['mean']:+.4f}; most favourable model: default "
                  f"{best['default']}, tau {best['tau']}, predicts {best['pred']:+.4f} [{best['lo']:+.4f}, "
                  f"{best['hi']:+.4f}], t {best['t']:+.2f}, p {best['p']:.2g}")
            if m == "r14":
                for r in res_list:
                    if r["default"] == "08:50":
                        print(f"      tau {str(r['tau']):>6s}: beta {r['beta']:+.4f} +- {r['beta_se']:.4f}, predicts "
                              f"{r['pred']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}], t {r['t']:+.2f}, p {r['p']:.2g}")

    # 2. memory at 14 conversions per core, from the whole-record matrices of noise914_cal_stats.py
    cache = np.load(out_dir / "noise914_cal_cache.npz")
    print("\n2. Each core's correlation with its own conversion 14 earlier, r_j(112), in the frame of the range's first"
          " record (frame = (core - shift) mod 8), the record's R(L) summed over L = 100..130 (whole and sharp part),"
          " the ripple the sharp part implies, and the strongest pair correlations at 104 <= L <= 124")
    out["memory"] = {}
    for n in comp:
        r = cache[f"{n}_r"]
        s = comp[n]["shift_to_first"]
        frame_r112 = [float(r[(f + s) % 8, 112]) for f in range(8)]
        R = cache[f"{n}_R"]
        # the sharp structure of R(L): R less its running median over 17 lags, which removes the smooth baseline that
        # the front end's residual low-frequency noise leaves after the 3 MHz high-pass (large on 100 mV/div)
        Rs = R - median_filter(R, size=17, mode="nearest")
        rs_sum = float(np.sum(Rs[100:131]))
        rs_pred = float(10 / np.log(10) * np.sqrt(2 * max(np.sum(Rs[60:401] ** 2), 0.0)))
        top = sorted(((abs(r[j, L]), j, L) for j in range(8) for L in range(104, 125)), reverse=True)[:6]
        pairs = [dict(core_frame=(j - s) % 8, partner_frame=(j - L - s) % 8, lag=L, r=float(r[j, L])) for _, j, L in top]
        out["memory"][n] = dict(frame_r112=frame_r112, R_sum=float(np.sum(R[100:131])), R_sharp_sum=rs_sum,
                                ripple_from_sharp_R_db=rs_pred, top=pairs, noisy_frame=(comp[n]["noisy_core"] - s) % 8)
        print(f"  {n:20s} noisiest frame {(comp[n]['noisy_core'] - s) % 8}; r_j(112) by frame " +
              " ".join(f"{v:+.2f}" for v in frame_r112) + f"; R sum {np.sum(R[100:131]):+.3f}, sharp part {rs_sum:+.3f}, "
              f"ripple it implies {rs_pred:.2f} dB; pairs " +
              ", ".join(f"{p['core_frame']}<-{p['partner_frame']} L{p['lag']} {p['r']:+.2f}" for p in pairs))

    # 3. offsets
    print("\n3. Static offsets of the cores")
    names_all = list(comp)
    for q in ("pattern_dbfs", "offset_spread_steps", "noisy_core_offset_steps"):
        pre_n = [n for n in names_all if "aftcal" not in n]
        post_n = [n for n in names_all if "aftcal" in n]
        group = {n: recs[n]["group"] for n in names_all}
        pre_vals = [comp[n][q] for n in pre_n]
        out["offsets"][q] = {"records": {n: comp[n][q] for n in names_all}, "post": {}}
        print(f"  {q}: " + ", ".join(f"{n.replace('RigolDS', '')} {comp[n][q]:.2f}" for n in names_all))
        for name in post_n:
            res = re_test(pre_vals, [0.0] * len(pre_vals), [group[n] for n in pre_n], comp[name][q], 0.0, group[name])
            out["offsets"][q]["post"][name] = res
            print(f"     {name}: {comp[name][q]:.2f} vs pre-calibration {res['pre_mean']:.2f} (between-record sd "
                  f"{res['sb']:.2f}): t {res['t']:+.2f}, p {res['p']:.2g} (df {res['df']})")
    frame = {n: (comp[n]["noisy_core"] - comp[n]["shift_to_first"]) % 8 for n in names_all}
    out["offsets"]["noisy_core_in_first_record_frame"] = frame
    print("  noisiest core in the frame of each range's first record: " +
          ", ".join(f"{n.replace('RigolDS', '')} {frame[n]}" for n in names_all))
    for n in names_all:
        o = np.array(comp[n]["offsets_steps"])
        print(f"  {n:20s} largest |offset| {np.max(np.abs(o)):.1f} steps, cores beyond 1.5 steps: "
              f"{int(np.sum(np.abs(o) > 1.5))} of 8")
    (out_dir / "noise914_cal_warmup.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
