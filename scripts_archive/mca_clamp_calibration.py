"""What an energy calibration removes of the clamp's height errors, for the paragraph "What an energy calibration
removes" in Section 12 of MCA_implementation_plan.md. Reads runs/mca_clamp/heights.tsv (mca_clamp_spice.py: errors at
5.9 and 40 keV, alone and on the tails of 10^6 X-rays of 5.9 keV a second, at 25 and 55 C, after b and the gain are
calibrated on a step of 1 mV; each clamp's slow pole tau_s and gain) and splits each clamp's error into:
- the fixed curve, the error of a pulse alone: a static bend of the energy scale at one temperature, which a
  calibration with several lines removes;
- the rate's part, the 40 keV line's move from no tails to 10^6/s: the tails hold the node at a mean level of
  n h tau_s (Campbell's theorem, h the node's step), which follows the count rate and the spectrum, so a calibration at
  one rate does not hold at another;
- the random part: each pulse lands on its own sum of earlier tails, with an rms of h sqrt(n tau_s / 2) about that
  mean, so the gain varies from pulse to pulse by |dG/dV| times that spread, which widens the lines and no calibration
  removes. dG/dV at the mean is linearised from the 5.9 keV shift G(V0) - G(0) with the shape of each clamp's
  mechanism: a straight line for one junction's capacitance, a parabola for a symmetric pair's capacitance,
  cosh(V / (m N V_T)) - 1 for the conduction of a pair (m junctions in series per polarity, N = 1.85 of the BAV99
  model), and 1 - exp(-V / (N V_T)) for the saturating reverse current of a single BAV99. The widening is given
  against the Fano limit of the plan's Eq. (28) at 40 keV (F = 0.119, epsilon = 3.749 eV).
Checks print value, reference, error and tolerance.

Usage: python mca_clamp_calibration.py [run folder]   (default: the notes folder's runs/mca_clamp)
"""
import math
import sys
from pathlib import Path

NOTES = Path(__file__).resolve().parent.parent
N_RATE, STEP = 1e6, 21.24e-3          # X-rays a second; a 5.9 keV step at the preamplifier, V
E1, E2 = 5.9e3, 40e3                  # eV
F_FANO, EPS = 0.119, 3.749            # Eq. (28)
N_BAV99 = 1.85
SHAPES = {"one BAV199 per polarity": ("parabola", None), "two MMBT3904, base tied to collector": ("parabola", None),
          "one BAV199 diode, reset polarity only": ("line", None), "one BAV99 per polarity": ("cosh", 1),
          "two BAV99 in series per polarity": ("cosh", 2), "one BAV99 diode, reset polarity only": ("saturating", 1)}
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:78s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def fwhm_fano(e_ev):
    return 2.355 * math.sqrt(F_FANO * EPS * e_ev)


def slope(shape, m, delta, v0, temp):
    """dG/dV at the tails' mean v0 (ppm per volt) from the shift delta = G(v0) - G(0) (ppm)."""
    if shape == "line":
        return delta / v0
    if shape == "parabola":
        return 2 * delta / v0
    nvt = m * N_BAV99 * 1.380649e-23 * (temp + 273.15) / 1.602176634e-19
    x = v0 / nvt
    if shape == "cosh":
        return delta * math.sinh(x) / ((math.cosh(x) - 1) * nvt)
    return delta * math.exp(-x) / ((1 - math.exp(-x)) * nvt)          # saturating reverse current


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else NOTES / "runs" / "mca_clamp"
    rows = (run / "heights.tsv").read_text(encoding="utf-8").strip().split("\n")
    head = rows[0].split("\t")
    data = {}
    for r in rows[1:]:
        f = dict(zip(head, r.split("\t")))
        data[(f["clamp"], int(f["temp_C"]))] = {k: float(v) for k, v in f.items() if k not in ("clamp", "temp_C")}
    w40 = fwhm_fano(E2)
    print(f"Fano limit of Eq. (28): {fwhm_fano(5895):.1f} eV at 5895 eV, {w40:.1f} eV at 40 keV\n")
    out = {}
    for name, (shape, m) in SHAPES.items():
        for temp in (25, 55):
            d = data[(name, temp)]
            tau, gain = d["tau_us"] * 1e-6, d["gain"]
            h = gain * STEP
            v0 = N_RATE * h * tau
            sig_v = h * math.sqrt(N_RATE * tau / 2)
            fixed40 = d["ppm_40keV_alone"]
            rate40 = d["ppm_40keV_tails"] - d["ppm_40keV_alone"]
            delta = d["ppm_5.9keV_tails"] - d["ppm_5.9keV_alone"]
            sig_g = abs(slope(shape, m, delta, v0, temp)) * sig_v
            sig_e = sig_g * 1e-6 * E2
            widen = math.sqrt(w40 ** 2 + (2.355 * sig_e) ** 2) / w40 - 1
            out[(name, temp)] = (v0, sig_v, fixed40, rate40, sig_g, sig_e, widen)
            print(f"  {name:40s} {temp} C: tails' mean {v0 * 1e3:5.1f} mV, rms {sig_v * 1e3:4.1f} mV; fixed curve "
                  f"{fixed40:+8.1f} ppm ({fixed40 * 1e-6 * E2:+7.2f} eV at 40 keV); rate's part {rate40:+8.1f} ppm "
                  f"({rate40 * 1e-6 * E2:+7.2f} eV); random part ({shape}) {sig_g:7.1f} ppm rms, {sig_e:6.2f} eV rms at "
                  f"40 keV, widening the Fano-limited line by {widen * 100:.3g} %")
    print()
    check("Eq. (28): Fano limit at 5895 eV (eV)", fwhm_fano(5895), 120.8, 0.05)
    v0, sig_v = out[("one BAV199 per polarity", 25)][:2]
    check("BAV199 pair: tails' mean at the node (mV), n R2' C1 times the 5.9 keV step", v0 * 1e3,
          N_RATE * 9.09e3 * 1e6 / (9.09e3 + 1e6) * 330e-12 * STEP * 1e3, 0.2)
    check("BAV199 pair: tails' rms at the node (mV), the plan's 27 mV x 0.848 x sqrt(3.50/3.2)", sig_v * 1e3,
          27 * 0.848 * math.sqrt(3.504 / 3.2), 0.3)
    v0s, _, _, _, sig_s = out[("one BAV199 diode, reset polarity only", 25)][:5]
    check("single BAV199: gain slope (ppm/mV), the 63 ppm rate shift over the 63 mV mean",
          sig_s / (out[("one BAV199 diode, reset polarity only", 25)][1] * 1e3), 63.1 / (v0s * 1e3), 0.02)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
