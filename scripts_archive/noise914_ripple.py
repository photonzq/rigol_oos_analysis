"""The ripple of the DHO914S noise density in linear frequency: its period, depth and phase per range, and the lag at
which the noise correlates with itself (main note Section 5.13).

A density that ripples as S(f) = S0(f) (1 + m cos(2 pi f tau + phi)) belongs to noise whose autocorrelation has a
peak at the lag tau (Wiener-Khinchin), so the script looks at both:

1. spectrum: a Welch density on a linear grid (Hann, segments of 2^16 samples, 50 % overlap, the whole record),
   with every bin above three times a running median replaced by that median (lines, among them the cores' offset
   pattern at multiples of 156.25 MHz), log-detrended over a running median of 20 MHz, and the detrended log density
   Fourier-transformed over frequency between 3 and 600 MHz (a cepstrum); its peak gives the period 1/tau.
2. time domain: the record minus its eight per-core means (the cores' static offset pattern), high-passed above
   3 MHz by subtracting a 417-sample moving average, and its normalised autocorrelation r(k) = R(k)/R(0) for lags up
   to 2048 samples, from averaged FFTs of 16,384-sample blocks zero-padded to 32,768; the same per core phase
   n mod 8, to see whether one core carries the correlation.

Usage: python noise914_ripple.py <data_dir> <noise_psd_dir> <out_dir>
Writes <out_dir>/noise914_ripple.json and prints the numbers quoted in the notes.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import welch

FS = 1.25e9
RANGES = ["RigolDS1mV0", "RigolDS10mV0", "RigolDS20mV0", "RigolDS50mV0", "RigolDS100mV0", "RigolDS500mV0",
          "RigolDS1V0", "RigolDS2V0", "RigolDS10V0"]


def spectrum(v):
    f, S = welch(v, fs=FS, window="hann", nperseg=1 << 16, noverlap=1 << 15, detrend="constant",
                 scaling="density")
    return f[1:], S[1:]


def cepstrum(f, S, f_lo=3e6, f_hi=600e6, detrend_hz=20e6):
    df = f[1] - f[0]
    med = median_filter(S, size=101, mode="nearest")
    clean = np.where(S > 3 * med, med, S)
    L = 10 * np.log10(clean)
    trend = median_filter(L, size=int(detrend_hz / df) | 1, mode="nearest")
    sel = (f >= f_lo) & (f <= f_hi)
    r = L[sel] - trend[sel]
    w = np.hanning(r.size)
    n = 1 << int(np.ceil(np.log2(r.size * 8)))
    C = np.abs(np.fft.rfft((r - r.mean()) * w, n))
    q = np.fft.rfftfreq(n, d=df)  # quefrency in seconds
    ok = (q > 20e-9) & (q < 2e-6)
    i = np.argmax(C * ok)
    tau = q[i]
    # depth and phase of the ripple at that period: fit r = a cos(2 pi f tau) + b sin(2 pi f tau)
    fs_ = f[sel]
    A = np.vstack([np.cos(2 * np.pi * fs_ * tau), np.sin(2 * np.pi * fs_ * tau)]).T
    (a, b), *_ = np.linalg.lstsq(A, r, rcond=None)
    amp_db = float(np.hypot(a, b))  # dB, half of peak-to-trough
    phase = float(np.degrees(np.arctan2(-b, a)))  # r ~ amp cos(2 pi f tau + phase)
    # the same fit in the bands 3-60, 60-200 and 200-600 MHz, to see whether the ripple holds across the band
    bands = {}
    for lo, hi in ((3e6, 60e6), (60e6, 200e6), (200e6, 600e6)):
        s2 = (fs_ >= lo) & (fs_ < hi)
        (a2, b2), *_ = np.linalg.lstsq(A[s2], r[s2], rcond=None)
        bands[f"{lo/1e6:.0f}-{hi/1e6:.0f} MHz"] = dict(amp_db=float(np.hypot(a2, b2)),
                                                       phase_deg=float(np.degrees(np.arctan2(-b2, a2))))
    return dict(tau_ns=float(tau * 1e9), period_mhz=float(1 / tau / 1e6), lag_samples=float(tau * FS),
                amp_db=amp_db, phase_deg=phase, bands=bands,
                peak_rel=float(C[i] / np.median(C[ok])))


def autocorr(v, block=1 << 14, maxlag=2048):
    x = v - v.mean()
    # remove the eight per-core means (static offset pattern)
    n = x.size - x.size % 8
    x = x[:n].reshape(-1, 8)
    x = (x - x.mean(axis=0)).ravel()
    # high-pass above about 3 MHz: subtract a moving average of 417 samples (first zero at 3.0 MHz)
    k = 417
    c = np.concatenate(([0.0], np.cumsum(x)))
    ma = (c[k:] - c[:-k]) / k
    x = x[k // 2: k // 2 + ma.size] - ma
    nb = x.size // block
    acc = np.zeros(block + 1)
    for i in range(nb):
        seg = x[i * block:(i + 1) * block]
        F = np.fft.rfft(seg, 2 * block)
        acc += (F.real ** 2 + F.imag ** 2)
    R = np.fft.irfft(acc)[:maxlag + 1]
    R /= (block - np.arange(maxlag + 1))  # unbiased per-lag normalisation
    r = R / R[0]
    return x, r


def per_phase(x, lag):
    """Correlation of x[n] with x[n-lag] for each core phase n mod 8."""
    out = []
    n0 = lag + (-lag) % 8
    for j in range(8):
        idx = np.arange(n0 + j, x.size, 8)
        a, b = x[idx], x[idx - lag]
        out.append(float(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b))))
    return out


def main():
    data_dir, npsd_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sys.path.insert(0, str(npsd_dir))
    import noise_psd as npsd  # noqa: E402
    out = {}
    for name in RANGES:
        rec = npsd.load_record(data_dir / f"{name}.bin")
        (ch,) = list(rec.counts)
        v = rec.counts[ch].astype(np.float64) * rec.volts_per_count(ch)
        f, S = spectrum(v)
        cep = cepstrum(f, S)
        x, r = autocorr(v)
        lags = np.arange(r.size)
        sel = lags >= 4
        top = np.argsort(-np.abs(r * sel))[:6]
        L = int(round(cep["lag_samples"]))
        near = range(max(4, L - 6), min(r.size, L + 7))
        kpk = max(near, key=lambda k: abs(r[k]))
        out[name] = dict(cepstrum=cep, r1=float(r[1]), r2=float(r[2]), r8=float(r[8]),
                         top=[(int(k), float(r[k])) for k in top],
                         peak_near_ripple=(int(kpk), float(r[kpk])),
                         per_phase_at_peak=per_phase(x, kpk))
        o = out[name]
        print(f"{name:14s} ripple period {cep['period_mhz']:6.3f} MHz (tau {cep['tau_ns']:6.2f} ns = "
              f"{cep['lag_samples']:6.1f} samples), amplitude +-{cep['amp_db']:.2f} dB, phase {cep['phase_deg']:7.1f} deg,"
              f" cepstral peak {cep['peak_rel']:.1f}x median")
        print("     bands: " + "; ".join(f"{k}: +-{b['amp_db']:.2f} dB at {b['phase_deg']:.0f} deg"
                                        for k, b in cep["bands"].items()))
        print(f"     r(1) {o['r1']:+.4f}  r(2) {o['r2']:+.4f}  r(8) {o['r8']:+.4f}  largest |r| at lags >= 4: " +
              ", ".join(f"{k}: {val:+.4f}" for k, val in o["top"]))
        print(f"     r at the ripple's lag: k = {kpk}: {r[kpk]:+.4f}; per core phase: " +
              " ".join(f"{p:+.3f}" for p in o["per_phase_at_peak"]))
        del v, x
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "noise914_ripple.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
