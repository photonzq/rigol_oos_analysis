- *The converter's floor ripples every 10.9 to 11.0 MHz, because the noise of one ADC core has a memory of 14
  conversions* (Figure @n914rip@). On the eight ranges examined from 10 mV/div up, the density per full scale rises
  and falls by ±0.3 to ±1.3 dB with a period of 10.9 to 11.0 MHz from 3 to 600 MHz, and by up to ±2.1 dB between 200
  and 600 MHz (a Fourier transform of the detrended log density over frequency, `scripts_archive/noise914_ripple.py`).
  A density that ripples with a period $\Delta f$ belongs to noise that correlates with itself at the lag
  $1/\Delta f$, here about 91 ns or 114 samples, and the samples show it directly. With the cores' static offsets
  removed and the record high-passed above 3 MHz, the noise correlates with itself 112 samples earlier by −0.07 to
  −0.19 (+0.07 on 10 mV/div) and 224 samples earlier by +0.03 to +0.14. 112 samples are 14 conversions of one core,
  and most of the correlation sits in one of the eight cores, the same core in all six records from 20 mV/div up that
  were examined core by core, recognised by the cores' offset pattern, which repeats from range to range
  (`scripts_archive/noise914_core_lags.py`). Its noise above 3 MHz is 1.18 to 1.45 times that of the median core, and
  it correlates with its own conversions 14, 28 and 42 conversions earlier by −0.48, +0.25 and −0.11 on 20 mV/div,
  −0.53, +0.32 and −0.18 on 1 V/div and −0.56, +0.36 and −0.23 on 10 V/div
  (`scripts_archive/noise914_ripple_figure.py`). These follow $r(14k) = f_u\,(-a)^{k}$, the pattern of a first-order
  recursion in which each conversion carries $-a$ times the recursive part of the conversion 14 earlier, with
  $a = r(28)/|r(14)|$ = 0.51, 0.60 and 0.64 and the recursive part carrying $f_u = |r(14)|/a$ = 0.95, 0.88 and 0.87 of
  that core's noise. The third lag checks the model: $f_u\,a^{3}$ = 0.12, 0.19 and 0.23 against the measured 0.11,
  0.18 and 0.23. Three other cores correlate by −0.28 to −0.44 with the samples 115 and 116 earlier, which belong to
  other cores. On 10 mV/div the correlations turn positive, and the strongest, +0.41 at 112 samples, sits in a second
  core.

  This is not aliasing. Folding a smooth density at the Nyquist frequency, or the images that a mismatch between the
  cores puts around multiples of 156.25 MHz, leaves the density smooth, and neither makes one core correlate with its
  own conversions 14 earlier. Nor is it an echo in the analog path, which would reach every core alike, or a digital
  filter on the samples, which would act on the input stage's noise too: on 1 mV/div, where that noise reaches the
  converter as a signal and dominates the record, no core correlates by more than 0.08 at any lag from 4 to 240
  samples. The recursion therefore acts on noise made inside that core, for example in a calibration or correction
  loop with a latency of 14 conversions; Rigol does not document the converter. It costs about 0.4 dB of noise power
  above 3 MHz: on 1 V/div the noisiest core's variance is 1.83 times the median core's, the mean over all eight cores
  is 1.122 times the median and would be 1.018 times with that core at the median, and
  $10\log_{10}(1.122/1.018) = 0.42$ dB. Near zero frequency that core is even quieter than the others. A recursion
  with negative feedback holds the density of its recursive part at $1/(1+a)^{2}$ of its innovation's; on 1 V/div, in
  units of the median core's variance, the recursive part's variance is $0.88 \times 1.83 = 1.61$, its innovation
  $1.61 \times (1 - 0.60^{2}) = 1.03$ and the rest $0.12 \times 1.83 = 0.22$, so the core's density near zero is
  $1.03/1.60^{2} + 0.22 = 0.62$ of the median core's. The ripple's troughs therefore fall near zero frequency and near
  multiples of $f_s/112 = 11.16$ MHz, shifted towards 10.9 MHz by the correlations between cores. Records taken under
  OOS, which sets up the converter itself, would show whether the stock set-up causes it.
