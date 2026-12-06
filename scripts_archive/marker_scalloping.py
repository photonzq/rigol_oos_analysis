"""Level read by a spectrum marker for a tone between two FFT bins.

For the RTSA plan, Section 8 (markers on the traces). For a complex tone
offset by delta bins from bin k, the script computes the level of the
nearest bin relative to an on-bin tone (the scalloping loss) for:
  - the periodic Hann window of the plan's window table;
  - the five-term flat top whose coefficients MATLAB's flattopwin uses
    (D'Antona and Ferrero 2006, as cited in that function's help);
and the residual error of the two-bin correction for Hann,
  delta = (2*alpha - 1)/(alpha + 1),  alpha = |X[k+1]| / |X[k]|,
  A = |X[k]| / g(delta),  g(d) = sinc(d) / (1 - d^2),
which is exact for a continuous-frequency kernel and is checked here on
the discrete transform of length N.

Each check prints value, reference, error and tolerance.
"""
import numpy as np

N = 1024
n = np.arange(N)
HANN = 0.5 - 0.5 * np.cos(2 * np.pi * n / N)
FT_COEF = [0.21557895, -0.41663158, 0.277263158, -0.083578947, 0.006947368]
FLATTOP = sum(c * np.cos(2 * np.pi * i * n / N) for i, c in enumerate(FT_COEF))
DELTAS = np.linspace(0.0, 0.5, 501)


def enbw(w):
    return len(w) * np.sum(w ** 2) / np.sum(w) ** 2


def bins_of_tone(w, delta, k=100):
    """Magnitudes of bins k-1, k, k+1 for a unit complex tone at k + delta."""
    x = np.exp(2j * np.pi * (k + delta) * n / N) * w
    X = np.fft.fft(x)
    return np.abs(X[k - 1]), np.abs(X[k]), np.abs(X[k + 1])


def scalloping_db(w):
    ref = np.sum(w)
    out = []
    for d in DELTAS:
        _, xk, _ = bins_of_tone(w, d)
        out.append(20 * np.log10(xk / ref))
    return np.array(out)


def hann_corrected_error_db():
    ref = np.sum(HANN)
    errs = []
    for d in DELTAS:
        _, xk, xk1 = bins_of_tone(HANN, d)
        alpha = xk1 / xk
        dhat = (2 * alpha - 1) / (alpha + 1)
        g = 1.0 if dhat == 0 else np.sinc(dhat) / (1 - dhat ** 2)
        errs.append(20 * np.log10((xk / g) / ref))
    return np.array(errs)


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name}: value {value:.5f}, reference {reference:.5f}, "
          f"error {err:+.5f}, tolerance {tol}  ->  {'ok' if abs(err) <= tol else 'CHECK'}")


if __name__ == "__main__":
    # Hann: ENBW 1.5 bins; loss at half a bin, continuous-kernel value 20log10((2/pi)/0.75)
    check("Hann ENBW (bins)", enbw(HANN), 1.5, 1e-9)
    s_h = scalloping_db(HANN)
    check("Hann loss at half a bin (dB)", s_h[-1], 20 * np.log10((2 / np.pi) / 0.75), 0.001)
    # Flat top: ENBW and worst loss over 0..0.5 bin
    print(f"flat top ENBW (bins): {enbw(FLATTOP):.4f}")
    s_f = scalloping_db(FLATTOP)
    print(f"flat top level over 0..0.5 bin: min {s_f.min():+.4f} dB, max {s_f.max():+.4f} dB")
    # Hann with the two-bin correction
    e = hann_corrected_error_db()
    print(f"Hann corrected, error over 0..0.5 bin: min {e.min():+.5f} dB, max {e.max():+.5f} dB")
    check("Hann corrected, worst |error| (dB)", np.abs(e).max(), 0.0, 0.01)
