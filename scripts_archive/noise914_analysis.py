"""Noise of a DHO914S on every vertical range, measured with the stock firmware, against the MCA plan's noise model.

Input: a folder of Rigol .bin records (one channel, 50 Mpts at 1.25 GSa/s), named RigolDS<range>0.bin, with the range
as 1mV ... 10V per division, and their <record>_PSD.h5 spectra written by the PSD viewer (noise_psd.py, multi-
resolution Welch, Hann, 1024 points per octave, 1.79 kHz to the 125 MHz bandwidth). Records with "PB" before the
final 0 were taken with a power bank instead of the USB-PD supply; they have no saved spectrum, so this script
computes theirs with the same estimator and default settings (noise_psd.estimate_psd), which the saved files used.

Usage:
  python noise914_analysis.py compute <data_dir> <noise_psd_dir> <cache_dir>
  python noise914_analysis.py highband <data_dir> <noise_psd_dir> <cache_dir>
  python noise914_analysis.py check <data_dir> <cache_dir>
  python noise914_analysis.py timedomain <data_dir> <noise_psd_dir> <cache_dir>
  python noise914_analysis.py figures <data_dir> <cache_dir> <figure_dir>

compute: per record, the time-domain mean, rms about the mean, minimum and maximum of the samples, and for the PB
records the spectrum; written to <cache_dir>/noise914_cache.npz and noise914_stats.json.
highband: the same estimator from 0.46 MHz up to the Nyquist frequency, 625 MHz, since the saved spectra stop at
the 125 MHz bandwidth; written to noise914_highband.npz. Above the last saved point it continues each spectrum.
check: band powers of the high-band estimate against the saved spectra in 1-10 and 10-125 MHz.
timedomain: the plain and the pole-zero corrected trapezoid run over each record itself, at five rise times;
written to noise914_timedomain.json (about 35 s per record).
figures: the five figures, the numbers quoted in the notes (printed) and noise914_table.json.

Definitions follow noise_psd.py: one-sided PSD S(f) in V^2/Hz. Full scale is taken as 8.74 divisions (65536 codes
at 7500 codes per division, OOS docs), so V_FS = 8.74 x V/div, and dBFS refers to a full-scale sine of rms
V_FS/(2 sqrt 2), as the MCA plan does (its Eq. 1). Per full scale, L_d(f) = 10 log10 S(f) - 20 log10(V_FS/(2 sqrt 2)).
The trapezoid of the MCA plan (Eq. 6) with flat top rho*tau_r passes sigma_h^2 = int S(f) |H(f)|^2 df with
|H|^2 = sinc^2(pi f tau_r) * 4 sin^2(pi f tau_r (1+rho)) for a one-sided S; white noise gives S_w/tau_r (its Eq. 5).
"""

import json
import re
import sys
from pathlib import Path

import numpy as np

FS = 1.25e9
DIV_FS = 8.74
RHO = 0.25
E_MAX_KEV, H_MAX = 3000.0, 0.9  # 3 MeV over 90 % of the range, as in the MCA plan


def volts_per_div(name: str) -> float:
    m = re.match(r"RigolDS(\d+)(mV|V)(PB)?0", name)
    value = float(m.group(1))
    return value * (1e-3 if m.group(2) == "mV" else 1.0)


def label(name: str) -> str:
    m = re.match(r"RigolDS(\d+)(mV|V)(PB)?0", name)
    return f"{m.group(1)} {m.group(2)}/div" + (", power bank" if m.group(3) else "")


def records(data_dir: Path):
    """The records this script covers, RigolDS<range>0.bin and RigolDS<range>PB0.bin. The folder's other records (the
    alternative supply, after the self-calibration) belong to noise914_cal_compare.py and its companions."""
    out = [p for p in data_dir.glob("RigolDS*0.bin") if re.fullmatch(r"RigolDS\d+(mV|V)(PB)?0", p.stem)]
    return sorted(out, key=lambda p: (volts_per_div(p.stem), "PB" in p.stem))


def compute(data_dir: Path, npsd_dir: Path, cache_dir: Path) -> None:
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402

    cache_dir.mkdir(parents=True, exist_ok=True)
    stats, arrays = {}, {}
    settings = npsd.PsdSettings()
    for path in records(data_dir):
        rec = npsd.load_record(path)
        (channel,) = list(rec.counts)
        v = rec.counts[channel].astype(np.float64) * rec.volts_per_count(channel)
        stats[path.stem] = {
            "volts_per_div": volts_per_div(path.stem),
            "n": int(v.size),
            "fs": float(rec.sample_rate_hz),
            "mean_V": float(v.mean()),
            "rms_V": float(v.std()),
            "min_V": float(v.min()),
            "max_V": float(v.max()),
            "distinct_values": int(np.unique(v[:2_000_000]).size),
        }
        print(path.stem, {k: stats[path.stem][k] for k in ("mean_V", "rms_V", "min_V", "max_V")}, flush=True)
        if "PB" in path.stem:
            res = npsd.estimate_psd(rec.counts[channel], rec.volts_per_count(channel), rec.sample_rate_hz,
                                    settings, rec.bandwidth_hz)
            arrays[f"{path.stem}_f"] = res.frequency
            arrays[f"{path.stem}_S"] = res.psd
            print("  spectrum", len(res.frequency), res.f_start, res.f_stop, f"{res.seconds:.1f} s", flush=True)
        del v
    np.savez(cache_dir / "noise914_cache.npz", **arrays)
    (cache_dir / "noise914_stats.json").write_text(json.dumps(stats, indent=1))


HIGH_START = 4.6e5  # Hz; makes the longest segment 16,384 samples, so 156-625 MHz keep 1024 points per octave


def highband(data_dir: Path, npsd_dir: Path, cache_dir: Path) -> None:
    """The density from 0.46 MHz to the Nyquist frequency, 625 MHz, with the same estimator (the saved spectra stop
    at the 125 MHz bandwidth). Segments of 16,384, 8,192 and 4,096 samples, at most 2000 averages each."""
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402

    settings = npsd.PsdSettings(f_start=HIGH_START, f_stop=FS / 2)
    arrays, info = {}, {}
    for path in records(data_dir):
        rec = npsd.load_record(path)
        (channel,) = list(rec.counts)
        res = npsd.estimate_psd(rec.counts[channel], rec.volts_per_count(channel), rec.sample_rate_hz, settings,
                                None)
        arrays[f"{path.stem}_f"] = res.frequency
        arrays[f"{path.stem}_S"] = res.psd
        info[path.stem] = {"instrument": rec.attrs.get("instrument"), "channel": channel,
                           "fs": float(rec.sample_rate_hz), "f_start": res.f_start, "f_stop": res.f_stop,
                           "seconds": res.seconds}
        print(path.stem, info[path.stem], flush=True)
    np.savez(cache_dir / "noise914_highband.npz", **arrays)
    (cache_dir / "noise914_highband.json").write_text(json.dumps(info, indent=1))


def load_spectra(data_dir: Path, cache_dir: Path, merge_high=True):
    """Per record (f, S): the saved spectrum (or the computed one for PB records) up to 125 MHz, continued by the
    high-band estimate above its last point, up to 625 MHz."""
    import h5py

    cache = np.load(cache_dir / "noise914_cache.npz")
    high_file = cache_dir / "noise914_highband.npz"
    high = np.load(high_file) if (merge_high and high_file.exists()) else None
    spectra = {}
    for path in records(data_dir):
        name = path.stem
        psd_file = data_dir / f"{name}_PSD.h5"
        if psd_file.exists():
            with h5py.File(psd_file, "r") as f:
                (ch,) = list(f["channels"])
                g = f["channels"][ch]
                f0, S0 = g["frequency_Hz"][:], g["psd_V2_per_Hz"][:]
        elif f"{name}_f" in cache:
            f0, S0 = cache[f"{name}_f"], cache[f"{name}_S"]
        else:
            continue
        if high is not None and f"{name}_f" in high:
            fh, Sh = high[f"{name}_f"], high[f"{name}_S"]
            keep = fh > f0[-1]
            f0, S0 = np.concatenate([f0, fh[keep]]), np.concatenate([S0, Sh[keep]])
        spectra[name] = (f0, S0)
    return spectra


TD_TAUS = (0.1e-6, 0.468e-6, 1e-6, 4.68e-6, 25.6e-6)
TAU_DECAY = 50e-6  # preamplifier tail for the pole-zero corrected case, as in the MCA plan's Section 4


def trapezoid_time_sigma(x: np.ndarray, n_rise: int, n_gap: int, pz_samples: float | None = None,
                         chunk: int = 4_000_000) -> float:
    """Standard deviation of the plain trapezoid run over the record itself, y[n] = mean(x[n:n+N]) -
    mean(x[n-G-N:n-G]) with N = n_rise, G = n_gap (flat top), over every n with a full window. With pz_samples
    (tau_d f_s), the record is first pole-zero corrected, s[n] = x[n] + sum_{k<n} x[k] / pz_samples. Processed in
    chunks with the window's history carried, so memory stays near 10 x chunk x 8 bytes."""
    x = x - x.mean()
    hist = n_rise + n_gap  # samples needed before n
    total, total2, count = 0.0, 0.0, 0
    start = hist  # first output index
    a = start - hist  # first sample of the current segment
    prefix = 0.0  # sum of x[0:a], for the pole-zero term
    while start + n_rise <= x.size:
        stop = min(start + chunk, x.size - n_rise + 1)  # outputs y[start:stop]
        raw = x[a: stop + n_rise - 1]
        if pz_samples is not None:
            seg = raw + (prefix + np.concatenate(([0.0], np.cumsum(raw[:-1])))) / pz_samples
        else:
            seg = raw
        c = np.concatenate(([0.0], np.cumsum(seg)))
        idx = np.arange(stop - start) + hist  # position of n inside the segment
        y = (c[idx + n_rise] - c[idx]) / n_rise - (c[idx - n_gap] - c[idx - n_gap - n_rise]) / n_rise
        total += y.sum()
        total2 += (y * y).sum()
        count += y.size
        a_next = stop - hist
        prefix += float(x[a:a_next].sum())
        a, start = a_next, stop
    mean = total / count
    return float(np.sqrt(total2 / count - mean ** 2))


def timedomain(data_dir: Path, npsd_dir: Path, cache_dir: Path) -> None:
    """sigma_h of the plain and of the pole-zero corrected trapezoid (tau_d = 50 us) from the records themselves, at
    the rise times TD_TAUS, flat top RHO x rise."""
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402

    out = {}
    for path in records(data_dir):
        rec = npsd.load_record(path)
        (channel,) = list(rec.counts)
        v = rec.counts[channel].astype(np.float64) * rec.volts_per_count(channel)
        fs = float(rec.sample_rate_hz)
        row = {}
        for tau in TD_TAUS:
            n_rise = int(round(tau * fs))
            n_gap = int(round(RHO * tau * fs))
            row[f"{tau:.3g}"] = {"plain": trapezoid_time_sigma(v, n_rise, n_gap),
                                 "pz": trapezoid_time_sigma(v, n_rise, n_gap, pz_samples=TAU_DECAY * fs)}
        out[path.stem] = row
        vfs = DIV_FS * volts_per_div(path.stem)
        print(path.stem, " ".join(f"{k}: {2.355 * r['plain'] / vfs * E_MAX_KEV / H_MAX:.3f}/"
                                  f"{2.355 * r['pz'] / vfs * E_MAX_KEV / H_MAX:.3f}" for k, r in row.items()),
              flush=True)
        del v
    (cache_dir / "noise914_timedomain.json").write_text(json.dumps(out, indent=1))


def high_overlap_check(data_dir: Path, cache_dir: Path) -> None:
    """Ratio of the high-band estimate to the saved spectrum in 1-10 MHz and 10-125 MHz (band powers)."""
    low = load_spectra(data_dir, cache_dir, merge_high=False)
    high = np.load(cache_dir / "noise914_highband.npz")
    print("overlap check, high-band / saved band power:")
    for name, (f0, S0) in low.items():
        fh, Sh = high[f"{name}_f"], high[f"{name}_S"]
        out = []
        for lo, hi in ((1e6, 1e7), (1e7, 1.25e8)):
            a = np.trapezoid(S0[(f0 >= lo) & (f0 < hi)], f0[(f0 >= lo) & (f0 < hi)])
            b = np.trapezoid(Sh[(fh >= lo) & (fh < hi)], fh[(fh >= lo) & (fh < hi)])
            out.append(f"{10 * np.log10(b / a):+.3f} dB")
        print(f"  {name:16s} 1-10 MHz {out[0]}   10-125 MHz {out[1]}")


def ref_rms(vdiv: float) -> float:
    return DIV_FS * vdiv / (2 * np.sqrt(2))


def trapezoid_h2(f, tau, rho=RHO):
    """|H(f)|^2 of the plain trapezoid (MCA plan Eq. 6). Where the grid is too coarse to follow an oscillating
    sin^2 factor (spacing above a quarter of its period), that factor is replaced by its mean, 1/2."""
    df = np.gradient(f)
    x = np.pi * f * tau
    s1 = np.where(df > 0.25 / tau, 0.5, np.sin(x) ** 2)  # sin^2(pi f tau), period 1/tau
    s2 = np.where(df > 0.25 / (tau * (1 + rho)), 0.5, np.sin(x * (1 + rho)) ** 2)
    return s1 / x ** 2 * 4 * s2


def trapezoid_sigma(f, S, tau, rho=RHO):
    """sigma_h of the plain trapezoid from a one-sided density S on the grid f (1.8 kHz to 625 MHz here)."""
    return np.sqrt(np.trapezoid(S * trapezoid_h2(f, tau, rho), f))


def fwhm_kev(sigma_h, vdiv):
    return 2.355 * sigma_h / (DIV_FS * vdiv) * E_MAX_KEV / H_MAX


def white_fwhm_kev(tau, l_fs=-50.0):
    """MCA plan Eqs. (3)-(4): white noise of l_fs dBFS per sample over 0 to fs/2."""
    return 2.355 * 10 ** (l_fs / 20) / (2 * np.sqrt(tau * FS)) * E_MAX_KEV / H_MAX


def figures(data_dir: Path, cache_dir: Path, fig_dir: Path) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.ticker import LogFormatterMathtext

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from plot_style import COLORS, LINEWIDTH, configure_plot_style, create_figure_with_notes, add_notes  # noqa: E402

    configure_plot_style()
    fig_dir.mkdir(parents=True, exist_ok=True)
    stats = json.loads((cache_dir / "noise914_stats.json").read_text())
    spectra = load_spectra(data_dir, cache_dir)
    pd_names = [n for n in spectra if "PB" not in n]
    pb_names = [n for n in spectra if "PB" in n]
    palette = [COLORS[k] for k in ("primary", "warm_accent", "cool_accent", "purple_accent", "teal_accent",
                                   "brown_accent", "grey_accent")]
    dashed = (0, (5, 2))
    taus_q = (0.1e-6, 0.468e-6, 1e-6, 4.68e-6, 25.6e-6)
    taus = np.geomspace(20e-9, 60e-6, 80)

    # ---- numbers per range
    table = {}
    print("range: time rms uV (dBFS) | density 1.8k-625M uV (dBFS) | 1.8k-125M uV | share of power above 125 MHz |"
          " below 1.8 kHz (residual) uV | white 100-125 MHz and 300-600 MHz dBFS/Hz | L_d at 10k, 100k, 1M")
    for n in pd_names + pb_names:
        vdiv = stats[n]["volts_per_div"]
        f, S = spectra[n]
        r = ref_rms(vdiv)
        rms_t = stats[n]["rms_V"]
        p_all = np.trapezoid(S, f)
        lo = f <= 1.25e8
        p_lo = np.trapezoid(S[lo], f[lo])
        p_res = rms_t ** 2 - p_all
        Ld = 10 * np.log10(S) - 20 * np.log10(r)
        w1 = np.median(Ld[(f > 100e6) & (f < 125e6)])
        w2 = np.median(Ld[(f > 300e6) & (f < 600e6)])
        at = {fx: float(np.median(Ld[(f > fx / 1.1) & (f < fx * 1.1)])) for fx in (1e4, 1e5, 1e6, 1e7)}
        fw = [fwhm_kev(trapezoid_sigma(f, S, t), vdiv) for t in taus_q]
        curve = np.array([fwhm_kev(trapezoid_sigma(f, S, t), vdiv) for t in taus])
        ib = int(np.argmin(curve))
        # bound on what the density below 1.8 kHz (left out) could add: its power times |H|^2 at 1.8 kHz
        f_lo = f[0]
        bound = {t: max(p_res, 0.0) * float(trapezoid_h2(np.array([f_lo * 0.999, f_lo, f_lo * 1.001]), t)[1])
                 / trapezoid_sigma(f, S, t) ** 2 for t in (1e-6, 4.68e-6, 25.6e-6)}
        table[n] = dict(vdiv=vdiv, rms_t=rms_t, dbfs_t=20 * np.log10(rms_t / r), rms_all=np.sqrt(p_all),
                        dbfs_all=10 * np.log10(p_all / r ** 2), rms_lo=np.sqrt(p_lo), share_hi=1 - p_lo / p_all,
                        rms_res=np.sign(p_res) * np.sqrt(abs(p_res)), white_100_125=w1, white_300_600=w2, at=at,
                        fwhm=fw, best=(float(curve[ib]), float(taus[ib])), bound=bound,
                        asd_10k=float(np.sqrt(np.median(S[(f > 1e4 / 1.1) & (f < 1e4 * 1.1)]))),
                        asd_hi=float(np.sqrt(np.median(S[(f > 300e6) & (f < 600e6)]))),
                        asd_30M=float(np.sqrt(np.median(S[(f > 20e6) & (f < 40e6)]))))
        # spectral lines: points above three times a running median over 101 points, replaced by that median
        from scipy.ndimage import median_filter
        med = median_filter(S, size=101, mode="nearest")
        clean = np.where(S > 3 * med, med, S)
        p_clean = np.trapezoid(clean, f)
        hi = f > 1.25e8
        p_lines_hi = np.trapezoid((S - clean)[hi], f[hi])
        table[n].update(dbfs_clean=10 * np.log10(p_clean / r ** 2), dbfs_lines=10 * np.log10((p_all - p_clean) / r ** 2),
                        dbfs_lines_hi=10 * np.log10(p_lines_hi / r ** 2),
                        dbfs_white_floor=w2 + 10 * np.log10(FS / 2))
        t = table[n]
        print(f"   without lines {t['dbfs_clean']:6.2f} dBFS; lines {t['dbfs_lines']:6.2f} dBFS (above 125 MHz "
              f"{t['dbfs_lines_hi']:6.2f}); floor 300-600 MHz over 625 MHz {t['dbfs_white_floor']:6.2f} dBFS")
        print(f"{n:16s} {rms_t*1e6:9.2f} ({t['dbfs_t']:6.2f}) | {t['rms_all']*1e6:9.2f} ({t['dbfs_all']:6.2f}) |"
              f" {t['rms_lo']*1e6:9.2f} | {t['share_hi']*100:5.1f} % | {t['rms_res']*1e6:8.2f} |"
              f" {w1:7.1f} {w2:7.1f} | {at[1e4]:7.1f} {at[1e5]:7.1f} {at[1e6]:7.1f} {at[1e7]:7.1f}")
    print("line width (keV) at tau_r = 0.1, 0.468, 1, 4.68, 25.6 us | minimum over tau_r | bound of the <1.8 kHz part"
          " at 1, 4.68, 25.6 us (share of sigma_h^2)")
    for n in pd_names + pb_names:
        t = table[n]
        print(f"  {n:16s} " + " ".join(f"{v:7.3f}" for v in t["fwhm"]) +
              f" | {t['best'][0]:.3f} keV at {t['best'][1]*1e6:.2f} us | " +
              " ".join(f"{100*t['bound'][k]:.2g} %" for k in (1e-6, 4.68e-6, 25.6e-6)))
    print("  white model      " + " ".join(f"{white_fwhm_kev(x):7.3f}" for x in taus_q))
    print("ASD: 10 kHz, 20-40 MHz, 300-600 MHz (nV/rtHz):")
    for n in pd_names + pb_names:
        t = table[n]
        print(f"  {n:16s} {t['asd_10k']*1e9:9.2f} {t['asd_30M']*1e9:9.2f} {t['asd_hi']*1e9:9.2f}")
    (cache_dir / "noise914_table.json").write_text(json.dumps(table, indent=1, default=float))

    # ---- Figure: density per full scale on five ranges, against the white model
    show = ["RigolDS1mV0", "RigolDS10mV0", "RigolDS100mV0", "RigolDS1V0", "RigolDS10V0"]
    fig, ax, notes_ax = create_figure_with_notes(side="right", panel_size=2.0)
    for c, n in zip(palette, show):
        f, S = spectra[n]
        Ld = 10 * np.log10(S) - 20 * np.log10(ref_rms(stats[n]["volts_per_div"]))
        ax.semilogx(f, Ld, color=c, linewidth=LINEWIDTH["primary"], label=label(n))
    ax.axhline(-138.0, color=COLORS["neutral"], linestyle=dashed, linewidth=LINEWIDTH["reference"],
               label=r"white, $-50$ dBFS per sample")
    ax.axvline(125e6, color=COLORS["annotation"], linestyle=":", linewidth=1.0)
    ax.set_xlabel(r"Frequency, $f$ (Hz)")
    ax.set_ylabel(r"Noise density per full scale, $L_d$ (dBFS/Hz)")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.set_xlim(1.5e3, 6.5e8)
    add_notes(ax, notes_ax, ["DHO914S, CH1, 50 Mpts at", "1.25 GSa/s, USB-PD supply.",
                             r"Full scale $8.74\times$ V/div;", "0 dBFS: a full-scale sine.",
                             "Dotted: the 125 MHz bandwidth."])
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_density_dbfs.{ext}", dpi=600)
    plt.close(fig)

    # ---- Figure: noise per sample against the range
    vd = np.array([table[n]["vdiv"] for n in pd_names])
    fig, ax, notes_ax = create_figure_with_notes(side="right", panel_size=2.0)
    ax.loglog(vd, [table[n]["rms_t"] * 1e6 for n in pd_names], "o-", color=COLORS["primary"], markersize=3.5,
              linewidth=LINEWIDTH["primary"], label="rms of the samples")
    ax.loglog(vd, [table[n]["rms_all"] * 1e6 for n in pd_names], "s--", color=COLORS["warm_accent"], markersize=3,
              linewidth=1.0, label="density, 1.8 kHz–625 MHz")
    ax.loglog(vd, [table[n]["rms_lo"] * 1e6 for n in pd_names], "D-", color=COLORS["cool_accent"], markersize=3,
              linewidth=LINEWIDTH["primary"], label="density, 1.8 kHz–125 MHz")
    ax.loglog(vd, ref_rms(vd) * 10 ** (-50 / 20) * 1e6, color=COLORS["neutral"], linestyle=dashed,
              linewidth=LINEWIDTH["reference"], label=r"$-50$ dBFS")
    for i, n in enumerate(pb_names):
        ax.loglog(table[n]["vdiv"], table[n]["rms_t"] * 1e6, "^", color=COLORS["purple_accent"], markersize=5,
                  label="power bank, rms" if i == 0 else "_nolegend_")
    ax.set_xlabel(r"Vertical scale (V/div)")
    ax.set_ylabel(r"Noise per sample, $\sigma_v$ ($\mu$V rms)")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.yaxis.set_major_formatter(LogFormatterMathtext())
    add_notes(ax, notes_ax, ["rms about the record's mean.", r"$-50$ dBFS: $\sigma_v = 8.74\,V_\mathrm{div}\,/\,(2\sqrt{2})$",
                             r"$\times\,10^{-50/20}$."])
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_per_sample.{ext}", dpi=600)
    plt.close(fig)

    # ---- Figure: power bank against the USB-PD supply
    pairs = [("RigolDS1mV0", "RigolDS1mVPB0"), ("RigolDS50mV0", "RigolDS50mVPB0"), ("RigolDS100mV0", "RigolDS100mVPB0")]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), constrained_layout=True)
    for ax, (a, b) in zip(axes, pairs):
        for n, c, lab in ((a, COLORS["primary"], "USB-PD supply"), (b, COLORS["warm_accent"], "power bank")):
            f, S = spectra[n]
            ax.loglog(f, np.sqrt(S), color=c, linewidth=1.0, label=lab, alpha=0.9)
        ax.set_title(label(a))
        ax.set_xlabel(r"Frequency, $f$ (Hz)")
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.yaxis.set_major_formatter(LogFormatterMathtext())
        ax.set_xlim(1.5e3, 6.5e8)
    axes[0].set_ylabel(r"Noise density (V/$\sqrt{\mathrm{Hz}}$)")
    axes[0].legend(loc="upper right")
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_powerbank.{ext}", dpi=600)
    plt.close(fig)
    print("power bank / USB-PD band rms:")
    for a, b in pairs:
        fa, Sa = spectra[a]
        fb, Sb = spectra[b]
        Sbi = np.interp(fa, fb, Sb)
        for lo, hi in ((1.8e3, 1e5), (1e5, 1e7), (1e7, 1.25e8), (1.25e8, 6.25e8)):
            sel = (fa >= lo) & (fa < hi)
            pa, pb = np.trapezoid(Sa[sel], fa[sel]), np.trapezoid(Sbi[sel], fa[sel])
            print(f"  {a:16s} {lo:9.3g}-{hi:9.3g} Hz: {np.sqrt(pa)*1e6:9.3f} -> {np.sqrt(pb)*1e6:9.3f} uV"
                  f" ({10*np.log10(pb/pa):+.2f} dB)")
        print(f"  time rms {stats[a]['rms_V']*1e6:.3f} -> {stats[b]['rms_V']*1e6:.3f} uV;"
              f" 1 us line {table[a]['fwhm'][2]:.3f} -> {table[b]['fwhm'][2]:.3f} keV,"
              f" 4.68 us {table[a]['fwhm'][3]:.3f} -> {table[b]['fwhm'][3]:.3f} keV")
        for fx in (3e3, 1e4, 3e4, 1e5):
            sa = np.sqrt(np.median(Sa[(fa > fx / 1.1) & (fa < fx * 1.1)]))
            sb = np.sqrt(np.median(Sbi[(fa > fx / 1.1) & (fa < fx * 1.1)]))
            print(f"    at {fx:7.0f} Hz: {sa*1e9:8.1f} -> {sb*1e9:8.1f} nV/rtHz; excess {np.sqrt(max(sb**2-sa**2,0))*1e9:8.1f}")

    # ---- the trapezoid run over the records themselves (mode timedomain), against the density integral
    td = json.loads((cache_dir / "noise914_timedomain.json").read_text())

    def td_kev(n, tau, kind="plain"):
        return fwhm_kev(td[n][f"{tau:.3g}"][kind], stats[n]["volts_per_div"])

    ratios = [td_kev(n, t) / table[n]["fwhm"][k] for n in pd_names + pb_names for k, t in enumerate(TD_TAUS)]
    print(f"time-domain / density line width, all records and rise times: {min(ratios):.4f} to {max(ratios):.4f}")
    print("time domain, plain | pole-zero corrected (50 us tails), keV at 0.1, 0.468, 1, 4.68, 25.6 us:")
    for n in pd_names + pb_names:
        print(f"  {n:16s} " + " ".join(f"{td_kev(n, t):7.3f}" for t in TD_TAUS) + " | " +
              " ".join(f"{td_kev(n, t, 'pz'):7.3f}" for t in TD_TAUS))

    # ---- 1 mV/div: white level, its -3 dB point above 100 MHz (running median over 101 points), 1/f corner
    f, S = spectra["RigolDS1mV0"]
    from scipy.ndimage import median_filter
    sm = median_filter(S, size=101, mode="nearest")
    s_w = np.median(S[(f > 20e6) & (f < 40e6)])
    above = (f > 100e6) & (sm < s_w / 2)
    f3 = f[above][0] if above.any() else float("nan")
    print(f"1 mV/div: white {np.sqrt(s_w)*1e9:.2f} nV/rtHz (20-40 MHz); density half of it from {f3/1e6:.0f} MHz")
    for fx in (1e4, 3e4, 1e5, 3e5):
        s = np.median(S[(f > fx / 1.1) & (f < fx * 1.1)])
        print(f"  corner from S = S_w (1 + f_c/f) at {fx/1e3:.0f} kHz: {(s / s_w - 1) * fx / 1e6:.2f} MHz")

    # ---- the notes' table (markdown rows) and the pole-zero changes
    print("| Range | Noise per sample | Without lines | $L_d$ at 10 kHz | $L_d$ at 1 MHz | At the input, 10 kHz |"
          " FWHM at 0.468 µs | at 1 µs | at 4.68 µs | at 25.6 µs |")
    for n in pd_names:
        t = table[n]
        v = t["vdiv"]
        rng = f"{v*1e3:g} mV/div" if v < 1 else f"{v:g} V/div"
        sv = t["rms_t"]
        sv_txt = f"{sv*1e6:.1f} µV" if sv < 1e-3 else f"{sv*1e3:.2f} mV"
        a10 = t["asd_10k"]
        a_txt = f"{a10*1e9:.1f} nV/√Hz" if a10 < 1e-6 else f"{a10*1e6:.1f} µV/√Hz"
        print(f"| {rng} | {sv_txt}, {t['dbfs_t']:.1f} dBFS | {t['dbfs_clean']:.1f} dBFS | {t['at'][1e4]:.1f} |"
              f" {t['at'][1e6]:.1f} | {a_txt} | " + " | ".join(f"{td_kev(n, x):.2f}" for x in (0.468e-6, 1e-6, 4.68e-6, 25.6e-6)) + " |")
    print("| white model, −50 dBFS | | | −138.0 | −138.0 | | " +
          " | ".join(f"{white_fwhm_kev(x):.2f}" for x in (0.468e-6, 1e-6, 4.68e-6, 25.6e-6)) + " |")
    for x in TD_TAUS:
        ch = {n: td_kev(n, x, "pz") / td_kev(n, x) - 1 for n in pd_names}
        p0 = [ch[n] for n in pd_names if table[n]["vdiv"] <= 0.05]
        p13 = [ch[n] for n in pd_names if table[n]["vdiv"] >= 0.1]
        print(f"pole-zero change at {x*1e6:.3g} us: path-0 ranges {min(p0)*100:.2f} to {max(p0)*100:.2f} %,"
              f" 0.1-10 V/div {min(p13)*100:.2f} to {max(p13)*100:.2f} %")

    # ---- Figure: line width at three rise times against the range, from the records themselves
    fig, ax, notes_ax = create_figure_with_notes(side="right", panel_size=2.0)
    for c, t, lab in ((COLORS["primary"], 0.468e-6, r"$\tau_r = 0.468\ \mu$s"),
                      (COLORS["warm_accent"], 1e-6, r"$\tau_r = 1\ \mu$s"),
                      (COLORS["cool_accent"], 4.68e-6, r"$\tau_r = 4.68\ \mu$s")):
        ax.loglog(vd, [td_kev(n, t) for n in pd_names], "o-", color=c, markersize=3.5,
                  linewidth=LINEWIDTH["primary"], label=lab)
        ax.axhline(white_fwhm_kev(t), color=c, linestyle=dashed, linewidth=1.0)
    ax.set_ylim(0.1, 20)
    ax.set_xlabel(r"Vertical scale (V/div)")
    ax.set_ylabel(r"Line width, FWHM (keV)")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.yaxis.set_major_formatter(LogFormatterMathtext())
    add_notes(ax, notes_ax, [r"Dashed: white, $-50$ dBFS per", r"sample, at the same $\tau_r$.",
                             "3 MeV over 90 % of the range,", r"flat top $0.25\,\tau_r$, plain trapezoid,",
                             "USB-PD supply."])
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_linewidth_vs_range.{ext}", dpi=600)
    plt.close(fig)

    # ---- Figure: line width against the rise time on five ranges
    fig, ax, notes_ax = create_figure_with_notes(side="right", panel_size=2.0)
    for c, n in zip(palette, show):
        f, S = spectra[n]
        fw = np.array([fwhm_kev(trapezoid_sigma(f, S, t), stats[n]["volts_per_div"]) for t in taus])
        ax.loglog(taus * 1e6, fw, color=c, linewidth=LINEWIDTH["primary"], label=label(n))
        ax.loglog(np.array(TD_TAUS) * 1e6, [td_kev(n, t) for t in TD_TAUS], "o", color=c, markersize=3.5,
                  markerfacecolor="white", markeredgewidth=1.0, label="_nolegend_")
    ax.loglog(taus * 1e6, white_fwhm_kev(taus), color=COLORS["neutral"], linestyle=dashed,
              linewidth=LINEWIDTH["reference"], label=r"white, $-50$ dBFS")
    ax.set_xlabel(r"Rise time of the trapezoid, $\tau_r$ ($\mu$s)")
    ax.set_ylabel(r"Line width, FWHM (keV)")
    ax.xaxis.set_major_formatter(LogFormatterMathtext())
    ax.yaxis.set_major_formatter(LogFormatterMathtext())
    add_notes(ax, notes_ax, ["Lines: from the density;", "circles: the trapezoid run", "over the record itself.",
                             "3 MeV over 90 % of the range,", r"flat top $0.25\,\tau_r$, plain trapezoid,",
                             "USB-PD supply."])
    for ext in ("png", "pdf"):
        fig.savefig(fig_dir / f"noise914_mca_linewidth.{ext}", dpi=600)
    plt.close(fig)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1]
    if mode == "compute":
        compute(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    elif mode == "highband":
        highband(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    elif mode == "timedomain":
        timedomain(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    elif mode == "check":
        high_overlap_check(Path(sys.argv[2]), Path(sys.argv[3]))
    elif mode == "figures":
        figures(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        raise SystemExit(__doc__)
