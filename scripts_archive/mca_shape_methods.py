"""Numbers behind the question whether pulse-shape methods beyond the trapezoid suit the DHO's MCA (one channel at
1.25 GSa/s allowed). Inputs are those of MCA_implementation_plan.md (Eq. 1: sigma_v = 0.977 mV per sample on a
0.874 V full scale; Section 7: block costs; design point M1) and Time_tagging_implementation_plan.md (Section 3).

Checks print value, reference, error and tolerance; the other lines print derived numbers.
Usage: python mca_shape_methods.py
"""
import math

import numpy as np

SIG_V, V_FS, FS = 0.977e-3, 0.874, 1.25e9


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:70s} value {value:10.4g}  reference {reference:10.4g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


# 1. A step in white noise: the generalized least-squares estimate of its height from L samples before and L after
#    (with a gap) is the difference of the two means, i.e. the trapezoid; variance 2 sigma^2 / L.
L, gap = 64, 8
n = 2 * L + gap
s = np.r_[np.zeros(L), np.full(gap, np.nan), np.ones(L)]          # step template; gap samples unused
keep = ~np.isnan(s)
X = np.c_[np.ones(keep.sum()), s[keep]]                            # baseline + height
w_gls = np.linalg.solve(X.T @ X, X.T)[1]                           # weights of the height estimate
w_trap = np.r_[-np.ones(L) / L, np.ones(L) / L]
check("GLS weights for a step in white noise equal the trapezoid's (max diff)", np.abs(w_gls - w_trap).max(), 0, 1e-12)
check("variance of the height, units sigma^2 (2/L)", float(w_gls @ w_gls), 2 / L, 1e-12)

# 2. An exponential pulse h*exp(-t/tau) (scintillator current, no preamplifier): matched filter against a gate of
#    k*tau for its area, white noise, same baseline treatment: variance ratio gate/matched = k / (2 * (1 - e^-2k)).
tau_samples, k = 25.0, 5                                            # 20 ns at 1.25 GSa/s, gate 5 tau
t = np.arange(int(20 * tau_samples))
p = np.exp(-t / tau_samples)
var_matched = 1 / (p @ p)                                           # var(h_hat)/sigma^2; area = h * sum(p)
var_area_matched = var_matched * p.sum() ** 2
g = int(k * tau_samples)
var_area_gate = g * (p.sum() / p[:g].sum()) ** 2                   # gate sum scaled to the full area
ratio = var_area_gate / var_area_matched
check("gate 5 tau vs matched filter, variance ratio (k/2 = 2.5)", ratio, k / 2, 0.05)
print(f"  -> the matched filter's noise is sqrt({ratio:.2f}) = {math.sqrt(ratio):.2f} x lower than a 5-tau gate's")

# 3. Pulse-shape discrimination: electronic noise of a tail integral against photon statistics.
peak_frac, tail_mean_frac, tail_ns = 0.5, 0.05, 100.0
n_tail = int(tail_ns * 1e-9 * FS)
q_tail = n_tail * tail_mean_frac * peak_frac * V_FS
sig_q = SIG_V * math.sqrt(n_tail)
print(f"PSD tail window {tail_ns:.0f} ns = {n_tail} samples: electronic sigma/Q_tail = {100 * sig_q / q_tail:.2f} % "
      f"(peak at {100 * peak_frac:.0f} % of full scale, tail mean {100 * tail_mean_frac:.0f} % of the peak)")
for pe in (300, 30):
    print(f"  photon statistics with {pe} photoelectrons in the tail: {100 / math.sqrt(pe):.1f} %")
print(f"  at a tenth of that height the electronic share is {10 * 100 * sig_q / q_tail:.1f} %")

# 4. Template correlation in the FPGA: an L-tap FIR needs one DSP48E1 per tap and output; at the full rate the
#    one-channel mode delivers 8 samples per clock, so 8 outputs per clock.
dsp_free = 136 - 7                                                  # 85 % of 160, less one channel's 7 (M1 - 3 x 2)
for name, outs, step_ns in (("full rate, 0.8 ns", 8, 0.8), ("behind the boxcar, 6.4 ns", 1, 6.4)):
    taps = dsp_free // outs
    print(f"template FIR {name}: {outs} DSP per tap -> {taps} taps = {taps * step_ns:.0f} ns with {dsp_free} DSP")

# 5. Snippets of raw samples per pulse, 16-bit samples plus an 8-byte tag (the tagging plan's format).
for ns_len in (64, 256, 1024):
    b = ns_len * 2 + 8
    rates = ", ".join(f"{b * r / 1e6:.1f} MB/s at {r:.0e}/s" for r in (1e4, 1e5, 1e6))
    print(f"snippet {ns_len} samples ({ns_len / FS * 1e9:.0f} ns): {b} B -> {rates}")
macs = 3 * 256
print(f"host fit of a 256-sample snippet (amplitude, time, baseline, linearised): about {macs} MACs per pulse")

# 6. One channel of design B in an image like M1 (MCA plan Section 7, M1 = 29,318 LUT, 13 DSP, 67.5 BRAM36 for four).
lut1 = 29318 - 3 * 1550 + 950 + 150     # three channels fewer; clip monitor; one channel's clipped-pulse detection
dsp1, bram1 = 13 - 3 * 2, 67.5 - 3 * 7
print(f"one channel: about {lut1} LUT ({100 * lut1 / 46200:.0f} %), {dsp1} DSP, {bram1} BRAM36 "
      f"({100 * bram1 / 95:.0f} %); room to 80 %: {int(0.8 * 46200) - lut1} LUT, {int(0.8 * 160) - dsp1} DSP, "
      f"{0.8 * 95 - bram1:.1f} BRAM36")

# 7. Core timing mismatch implied by the cores' worst spur at 50 MHz (main note Section 5.10), if all of it is timing.
spur = 10 ** (-55.2 / 20)
print(f"timing skew of the cores if the -55.2 dBc spur at 50 MHz were all timing: {spur / (2 * math.pi * 50e6) * 1e12:.1f} ps")
