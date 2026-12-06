"""Before and after the stock self-calibration, and across the session: the DHO914S records on 50 mV/div, 100 mV/div
and 1 V/div taken with the USB-PD adapter, the alternative supply, the power bank and after the self-calibration
(main note Section 5.13).

For each record: the acquisition time from the file; the eight per-core offsets (record minus its mean, in ADC steps,
one step being the record's quantisation step, the smallest spacing of its sample values); the noise per core above
about 3 MHz (high-pass as in noise914_ripple_figure.py) relative to the median core; for the noisiest core its
correlation with its own conversions 14, 28 and 42 conversions earlier and the recursion's a and f_u; the strongest
cross-core correlation at 115 or 116 samples; the ripple (period, amplitude) from noise914_ripple.cepstrum; the floor
from 300 to 600 MHz; the power of the cores' static offset pattern in dBFS. The core phase of a record's first sample
is arbitrary, so cores are matched between records by the cyclic shift that best aligns their offset patterns, and
the script prints that shift and the correlation of the aligned patterns.

Usage: python noise914_cal_compare.py <data_dir> <noise_psd_dir> <out_dir>
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from noise914_ripple import cepstrum, spectrum  # noqa: E402
from noise914_ripple_figure import per_core_corr, prepare  # noqa: E402

FS = 1.25e9
DIV_FS = 8.74
GROUPS = {
    "50 mV/div": (0.05, ["RigolDS50mVPB0", "RigolDS50mVALTPSU0", "RigolDS50mV0", "RigolDS50mVaftcal0"]),
    "100 mV/div": (0.1, ["RigolDS100mVPB0", "RigolDS100mVALTPSU0", "RigolDS100mV0"]),
    "1 V/div": (1.0, ["RigolDS1VALTPSU0", "RigolDS1V0", "RigolDS1Vaftcal0"]),
}


def quant_step(v):
    u = np.unique(v[:2_000_000])
    d = np.diff(u)
    d = d[d > 0]
    return float(np.median(d[d < 3 * np.min(d)]))  # the elementary spacing


def main():
    data_dir, npsd_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402
    out = {}
    for group, (vdiv, names) in GROUPS.items():
        ref_pattern = None
        print(f"== {group}")
        for name in names:
            rec = npsd.load_record(data_dir / f"{name}.bin")
            (ch,) = list(rec.counts)
            v = rec.counts[ch].astype(np.float64) * rec.volts_per_count(ch)
            q = quant_step(v)
            n = v.size - v.size % 8
            offsets = v[:n].reshape(-1, 8).mean(axis=0)
            offsets = offsets - offsets.mean()
            off_steps = offsets / q
            ref = DIV_FS * vdiv / (2 * np.sqrt(2))
            pattern_dbfs = 10 * np.log10(np.mean(offsets ** 2) / ref ** 2)
            x = prepare(v)
            r, sd = per_core_corr(x)
            a_core = int(np.argmax(sd))
            r14, r28, r42 = r[a_core, 112], r[a_core, 224], r[a_core, 336]
            a = r28 / abs(r14) if r14 < 0 else float("nan")
            fu = abs(r14) / a if a == a and a > 0 else float("nan")
            cross = max(((j, L, r[j, L]) for j in range(8) for L in (115, 116) if j != a_core),
                        key=lambda t: abs(t[2]))
            f, S = spectrum(v)
            cep = cepstrum(f, S)
            Ld = 10 * np.log10(S) - 20 * np.log10(ref)
            floor = float(np.median(Ld[(f > 300e6) & (f < 600e6)]))
            # align cores to the group's first record by the cyclic shift that best matches the offset pattern
            if ref_pattern is None:
                ref_pattern = off_steps.copy()
                shift, align_corr = 0, 1.0
            else:
                cands = [(s, float(np.corrcoef(np.roll(off_steps, -s), ref_pattern)[0, 1])) for s in range(8)]
                shift, align_corr = max(cands, key=lambda t: t[1])
            res = dict(time=rec.attrs.get("acquired_at"), q_mV=q * 1e3, offsets_steps=off_steps.tolist(),
                       offset_spread_steps=float(off_steps.max() - off_steps.min()), pattern_dbfs=pattern_dbfs,
                       sd_rel=(sd / np.median(sd)).tolist(), noisy_core=a_core,
                       noisy_core_offset_steps=float(off_steps[a_core]), r14=float(r14), r28=float(r28),
                       r42=float(r42), a=float(a), f_u=float(fu), cross=(int(cross[0]), int(cross[1]), float(cross[2])),
                       ripple_period_mhz=cep["period_mhz"], ripple_amp_db=cep["amp_db"], floor_dbfs_hz=floor,
                       shift_to_first=int(shift), align_corr=align_corr)
            out[name] = res
            print(f"{name:20s} {res['time']:>18s}  step {q*1e3:.4f} mV  offsets (steps) " +
                  " ".join(f"{o:+5.1f}" for o in off_steps) +
                  f"  spread {res['offset_spread_steps']:.1f}  pattern {pattern_dbfs:6.1f} dBFS")
            print(f"{'':20s} noisy core {a_core} (sd {sd[a_core]/np.median(sd):.3f} x median, offset "
                  f"{off_steps[a_core]:+.1f} steps), r14 {r14:+.3f} r28 {r28:+.3f} r42 {r42:+.3f}, a {a:.2f}, "
                  f"f_u {fu:.2f}; cross j{cross[0]} L{cross[1]} {cross[2]:+.3f}; ripple {cep['period_mhz']:.2f} MHz "
                  f"+-{cep['amp_db']:.2f} dB; floor {floor:.1f} dBFS/Hz; shift to first {shift} (pattern corr "
                  f"{align_corr:+.2f})")
            del v, x
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "noise914_cal_compare.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
