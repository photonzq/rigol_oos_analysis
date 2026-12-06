# A multichannel pulse-height analyzer on the DHO800/DHO900: implementation plan

This note plans a multichannel analyzer (MCA) on the DHO800/DHO900. An MCA measures the height of every pulse that a
detector delivers, gamma rays in a scintillator or a germanium crystal, alpha particles in a silicon diode, photons in
a silicon photomultiplier, and builds the histogram of those heights, the spectrum. The starting point is Pavel
Demin's open-source multichannel pulse-height analyzer (MCPHA) for the Red Pitaya. The note reads its gateware, asks
first whether the DHO's noisier 12-bit converter is good enough, takes that noise apart and compares it with the Red
Pitaya's at standard count rates, compares MCPHA's way of finding pulse heights with the pole-zero corrected trapezoid
of the standard digital MCAs, chooses the first stage behind the converter, handles clipped pulses, sets out a
minimal preview with persistence and an autorange for scale and offset, counts the resources of the designs on the
XC7Z015, and plans a first step with the stock FPGA. No gateware exists; every number is a design estimate or a model
result unless a source says otherwise. Sections 11 to 13 add pulse-shape methods on one channel, an XRF processor
with Amptek's PX5 as the target, and a single-channel-analyser mode for teaching labs.

The hardware is described in the main note, `OOS_lockin_watch.md`: the converter's noise (Sections 5.10 and 5.13),
the segmented frames and their time stamps (Section 2.3), the read path (Section 3.6), the boxcar front of the
high-resolution mode (Section 5.14) and the wishlist row for pulse-height histograms (Section 5.12). The counting rules
come from `Time_tagging_implementation_plan.md` (its Eqs. 22–25), the own-image platform from
`Own_images_organisation_plan.md`. The model behind the numbers is `scripts_archive/mca_model.py`, the noise analysis
and the choice of the front `scripts_archive/mca_noise_front.py`, the resource count `scripts_archive/mca_budget.py`.
Equation and figure numbers are local to this note.

## 1. What an MCA does, and what the open-source one does

Why it matters: MCPHA is free, small and in use on teaching labs' Red Pitayas, so porting it is the obvious first
idea; what it assumes about its input decides whether that is enough.

**The task.** A detector delivers one pulse per absorbed quantum, with a height proportional to the deposited
energy. A charge-sensitive preamplifier, the usual first stage of germanium and silicon detectors, turns each charge
into a step of tens to hundreds of nanoseconds that decays with a time constant of tens of microseconds. A scintillator
read by a photomultiplier or a SiPM gives faster pulses. An MCA filters the signal to suppress noise, finds each
pulse, measures its height against the baseline, rejects pulses that overlap (pile-up), and adds one count to the
histogram channel of that height. It also keeps the real time and the live time, the part of the time in which it
could have accepted a pulse, so that rates can be corrected for the time it was busy.

**Demin's MCPHA.** The project page
([red-pitaya-notes/mcpha](https://pavel-demin.github.io/red-pitaya-notes/mcpha/), saved as
`sources/web_pages/Demin_red-pitaya-notes_mcpha_2026-11-27.html`) and the repository at commit 71c3402a of
20 September 2026 (MIT licence; snapshot `sources/code/red-pitaya-notes_71c3402a.zip`) give the design:
- *The chain.* Each of the Red Pitaya's two inputs (125 MSa/s, 14 bit) feeds two chains of a CIC decimator (6 stages,
  rate 4 to 8192) and a 33-tap FIR filter whose coefficients are a Blackman–Harris window normalised to unit sum
  (`projects/mcpha/block_design.tcl`; `projects/mcpha/filters/fir_0.r`). The page explains that the CIC's decimation
  factor sets the width of the pulse the analyzer sees, so the CIC and the FIR are the pulse shaper.
- *The pulse-height analyzer* (`cores/axis_pulse_height_analyzer.v`) takes the last local minimum before a rise as
  the baseline and the next local maximum as the peak, and outputs their difference if it lies between a lower and an
  upper threshold. A programmable hold-off follows each pulse. The page describes the baseline the same way, as the
  minimum just before the pulse's rising edge.
- *The histogram* (`cores/axis_histogram.v`) adds one to a 32-bit counter in block RAM by a read, an increment and a
  write in three clock cycles, and stops at the counter's maximum. Each of the two histograms has 4096 channels
  (`projects/mcpha/hst.tcl`).
- *A timer* of 64 bits with a preset sets the exposure, and a validator passes pulses only while it runs. There is no
  live-time counter.
- *List mode.* The second pair of chains writes each pulse's height with the 64-bit timer value into a FIFO that a
  separate server reads (`projects/mcpha/server/pha-server.c`).
- *A pulse generator* plays pairs of interval and amplitude from a FIFO as one-clock impulses, which two IIR filters
  turn into pulses with exponential rise and decay, to test the analyzer with any spectrum and timing
  (`projects/mcpha/gen.tcl`, `cores/axis_pulse_generator.v`).

What MCPHA expects is stated on its page: Gaussian-shaped pulses from a pulse-shaping amplifier, and, as known to
work, exponential pulses that do not overlap.

**Users and results.** The KIT fork by Günter Quast for physics lab courses
([gitlab.kit.edu/guenter.quast/redpitaya-mcpha](https://gitlab.kit.edu/guenter.quast/redpitaya-mcpha), README at
commit 120c2c18, saved in `sources/web_pages/`) keeps Demin's FPGA image, adds a command-line interface and a
continuous oscilloscope mode at 50 MB/s over gigabit Ethernet (about 500 waveforms/s), and shows the limit that
matters below: with exponential pulses of 10 µs fall time at 10 kHz, overlapping pulses are given heights below their
true ones, and merged pulses appear above the largest true height of 500 mV. Carsi et al. used the same board
differently, recording waveforms and shaping them in software (the ABCD system), in a nuclear-physics lab course
([PoS (ICHEP2022) 1110](https://pos.sissa.it/414/1110/pdf), saved in `sources/papers/`). They report 4.8 % FWHM at
662 keV for a Ce:LaBr₃ crystal read by SiPMs, against 3.5 % with their VME system (p. 4), and their poster gives 5.4 %
for LaBr₃ with a photomultiplier, against 5.2 % for their standard system, and a germanium detector from 0.99 % at
238 keV to 0.21 % at 1460 keV, i.e. 2.35 to 3.13 keV FWHM (poster, panel 3, the table of energy resolutions).

## 2. Whether the DHO's noise allows it

Why it matters: the DHO's converter gives 7.6–7.9 effective bits per sample (main note Section 5.10), against the Red
Pitaya's 14-bit converter; if that ruled out useful spectra, nothing else in this note would matter.

**The noise per sample.** OOS measured −50 dBFS of noise per sample in the one-channel mode at 1.25 GSa/s, the same
with the input open and flat in dBFS from 0.1 to 1 V/div, so it arises after the range gain (main note Section 5.13).
dBFS refers to a full-scale sine, whose rms is $V_\text{FS}/(2\sqrt2)$ for a range of $V_\text{FS}$ peak to peak, so the
rms noise per sample is

$$
\sigma_v = \frac{V_\text{FS}}{2\sqrt2}\,10^{L_\text{FS}/20} = \frac{0.874\ \text{V}}{2.828} \times 10^{-50/20} = 0.977\ \text{mV} \tag{1}
$$

at 100 mV/div, where the range is $8.74 \times 0.1$ V (main note Section 5.13), against the 1.0 mV rms measured there
with the input open.

**What a shaper leaves of it.** A trapezoidal shaper subtracts the mean of $N_r = \tau_r f_s$ samples before a pulse
from the mean of as many samples after it, with a flat top of length $\tau_f$ between them that keeps the rise of the
pulse out of both. For white noise each mean has the variance $\sigma_v^{2}/N_r$, so the height carries

$$
\sigma_h = \sigma_v \sqrt{\frac{2}{\tau_r f_s}} , \tag{2}
$$

and a line of constant height is broadened to a full width at half maximum of $2.355\,\sigma_h$. Relative to the
full-scale range,

$$
\frac{\text{FWHM}}{V_\text{FS}} = \frac{2.355\,\sigma_h}{V_\text{FS}} = \frac{2.355 \times 10^{L_\text{FS}/20}}{2\sqrt{\tau_r f_s}} = \frac{2.355 \times 3.162\times10^{-3}}{2\sqrt{10^{-6}\ \text{s} \times 1.25\times10^{9}\ \text{s}^{-1}}} = 1.05\times10^{-4} \tag{3}
$$

for $\tau_r$ = 1 µs in the one-channel mode. A Monte Carlo of white noise through the one-clock boxcar of Section 5
and a trapezoid of 156 samples at 156.25 MSa/s gives Eq. (2) to within 1 %, and the pole-zero correction of Section 4
changes it by less than 0.01 % for that section's 50 µs tails. If the full scale holds $E_\text{max}$ in a fraction
$h_\text{max}$ of the range, the line width in energy is

$$
\text{FWHM}_E = \frac{\text{FWHM}}{V_\text{FS}}\cdot\frac{E_\text{max}}{h_\text{max}} = 1.05\times10^{-4} \times \frac{3000\ \text{keV}}{0.9} = 0.35\ \text{keV} . \tag{4}
$$

Figure 1 plots Eq. (4) against the rise time for the three channel modes: 1.11, 0.35 and 0.18 keV at 0.1, 1 and 4 µs
in the one-channel mode, and $\sqrt2$ and 2 times more in the two- and four-channel modes, whose sample rates are
625 and 312.5 MSa/s. The Red Pitaya chain with a germanium detector measured 2.35 to 3.13 keV in total
(Section 1). Added in quadrature to the 2.35 keV at 238 keV, 0.35 keV would make $\sqrt{2.35^{2} + 0.35^{2}} = 2.38$
keV, 1 % more. For a scintillator, whose lines are several per cent wide (4.8–5.4 % for LaBr₃ in Section 1), the
scope's contribution is negligible at any shaping time.

**What a measured density changes.** The noise is not white. The density measured on the user's unit (main note
Section 5.13) is white above about 20 MHz, but on 1 V/div it rises below about 10 MHz and has a hump of about 17
µV/√Hz near 10 kHz. Through the same trapezoid, with a flat top of a quarter of the rise, it leaves on 1 V/div
$\sigma_h$ = 1.28 mV at a rise of 1 µs (`scripts_archive/noise_density_estimates.py`), so
$\text{FWHM}/V_\text{FS} = 2.355 \times 1.28\ \text{mV}/8.74\ \text{V} = 3.4\times10^{-4}$, 3.3 times Eq. (3), and
1.15 keV instead of 0.35 keV for 3 MeV over 90 % of the range (Figure 1). That rise is near the best: the noise stays
within 10 % of its minimum from 0.4 to 2.2 µs, and longer rises are worse, 1.62 keV at 4.68 µs and 2.8 keV at 25.6 µs,
because the trapezoid's band then reaches the hump. These figures include the pole-zero correction of Section 4 for
its 50 µs tails, which multiplies the scope's noise by $|P(f)|^2 = 1 + 1/(2\pi f\tau_d)^2$: on 1 V/div it adds 0.1 %
at a rise of 1 µs, 1.2 % at 4.68 µs and 5.6 % at 25.6 µs. Behind a prefilter with a tail of a few microseconds it
weighs far more (Section 12). Added in quadrature to the 2.35 keV at 238 keV, 1.15 keV make 2.62 keV, 11 % more; a
scintillator's lines of several per cent still hide it. Records of a DHO914S on all
thirteen ranges (main note Section 5.13, Figures 124 and 125) give on 1 V/div, behind the same correction, 0.93 keV
at a rise of 1 µs, 1.16 keV at 4.68 µs and 2.10 keV at 25.6 µs, and show that the low-frequency part does not keep
its level in dBFS: it is fixed in volts at the input within each of the front end's input paths, absent on 1 to
50 mV/div and largest in dBFS on 100 mV/div, 500 mV/div and 5 V/div. At a rise of 1 µs the plain trapezoid then
leaves 0.39 keV on 20 mV/div and 0.29 keV on 50 mV/div, at or below the white 0.35 keV, 0.50 keV on 2 V/div and
0.66 keV on 10 V/div, but 3.38 keV on 100 mV/div, so pulses belong on the highest range of an input path.

![Figure 1](figures/mca_noise_floor.png)

*Figure 1. The line width that the scope's own noise leaves after a trapezoidal shaper (Eqs. 3 and 4), against the
rise time, for 3 MeV over 90 % of the range, in the three channel modes, with the −50 dBFS per sample of main note
Section 5.13 taken as white, and in the one-channel mode with the density measured on 1 V/div (main note Figure 120;
flat top a quarter of the rise), which has its minimum near 1 µs; that curve is taken behind the pole-zero correction
of Section 4 for 50 µs tails, which lifts it above the plain trapezoid by 1.2 % at 4.68 µs and 4 % at 20 µs (Section
2). The dashed lines are the total line widths that Carsi et al. measured with a Red Pitaya 125-14, a germanium
detector and software shaping (ICHEP 2022 poster). The curves scale with the full-scale energy; drift is not measured
(Section 3). Script: `scripts_archive/mca_model.py`.*

So the converter is not the dealbreaker: with shaping of a microsecond its noise is 0.35 keV if white and 1.15 keV
with the density measured on 1 V/div, against the 2.35 to 3.13 keV that the Red Pitaya measured in total with a
germanium detector. Section 3 takes the noise further, into its spectrum,
the share of the range that pulses can use, and a comparison with the Red Pitaya at standard count rates; Section 5
shows that the converter's interleaved cores leave no trace if the front is chosen right.

## 3. The noise in detail, and the comparison with the Red Pitaya

Why it matters: beyond the noise per sample, the line width that a digitizer adds depends on how that noise spreads
over frequency, on how much of the range the pulses can use, and on how short the count rate forces the shaping to
be. These three decide how the DHO compares with the Red Pitaya that MCPHA was written for.

**The noise as a density.** Eq. (2) reads more generally in the frequency domain. Noise that is white from 0 to
$f_s/2$ with the variance $\sigma_v^{2}$ per sample has the one-sided density $S_w = \sigma_v^{2}/(f_s/2)$. A trapezoid
scaled to a flat top of one answers an impulse with $+1/\tau_r$ for a time $\tau_r$ and, a time $\tau_r + \tau_f$
later, with $-1/\tau_r$ for another $\tau_r$, so the integral of its squared response is $2/\tau_r$. By Parseval's
theorem, with the two-sided density $S_w/2$, the height then carries

$$
S_w = \frac{2\,\sigma_v^{2}}{f_s} ,\qquad \sigma_h^{2} = \frac{S_w}{2}\int h^{2}(t)\,dt = \frac{S_w}{\tau_r} . \tag{5}
$$

At 100 mV/div in the one-channel mode, $\sqrt{S_w} = 0.977\ \text{mV} \times \sqrt{2/(1.25\times10^{9}\ \text{s}^{-1})} = 39.1\ \text{nV}/\sqrt{\text{Hz}}$,
and a rise time of 1 µs leaves $\sigma_h = 39.1\ \text{nV}/\sqrt{\text{Hz}}\,/\sqrt{1\ \mu\text{s}} = 39.1\ \mu\text{V}$,
the value of Eq. (2). Referred to the input at 100 mV/div, 39 nV/√Hz is about four times the 10 nV/√Hz that the main
note takes as an example of an input stage (Section 5.13). The noise arises after the range gain and scales with the
range, so it is best quoted per full scale, as Eq. (9) does below.

**Noise that rises at low frequencies.** The density has been measured on 1 mV/div and 1 V/div (main note
Section 5.13). On 1 V/div it rises below about 10 MHz, more than a single corner describes, and
the model here gives the conditions against which to read it. If the density rises below a corner $f_c$ as
$S(f) = S_w\,(1 + f_c/f)$, the trapezoid with a flat top $\tau_f = \rho\,\tau_r$,
whose squared transfer function $|H(f)|^{2} = [\sin^{2}(\pi f\tau_r)/(\pi f\tau_r)^{2}]\cdot 4\sin^{2}\big(\pi f\tau_r(1+\rho)\big)$
depends on $f$ only through $x = f\tau_r$, passes

$$
\sigma_h^{2} = \frac{S_w}{\tau_r}\big(1 + c(\rho)\,f_c\,\tau_r\big) ,\qquad c(\rho) = \int_0^\infty \frac{\sin^{2}(\pi x)}{(\pi x)^{2}}\cdot\frac{4\sin^{2}\big(\pi x\,(1+\rho)\big)}{x}\,dx . \tag{6}
$$

The first term is Eq. (5). The $1/f$ term, $S_w\,c\,f_c$, does not depend on $\tau_r$ at all, since $df/f = dx/x$. No
baseline correction removes it. A baseline restorer follows the trapezoid's level over times much longer than its
span, so it takes out drift and the slowest noise, which the trapezoid already rejects, since its $|H|^{2}$ falls as
$f^{2}$ below about $1/\tau_r$ (behind the pole-zero correction of Section 4 only down to $1/(2\pi\tau_d)$, 3.2 kHz
for 50 µs tails, below which the weight flattens at $((1+\rho)\tau_r/\tau_d)^2$ and the restorer has to take out the
rest); the $1/f$ term comes from frequencies near $1/\tau_r$, inside the trapezoid's own band (Section 11). Quadrature
gives $c(0.25) = 3.32$ and $c(0) = 4\ln 2 = 2.77$, twice the $2\ln 2$ of flicker noise in the Allan variance, which
halves the squared difference; that checks the integral. A Monte Carlo of noise with a 100 kHz corner through
trapezoids of 0.51, 2.05 and 8.19 µs matches Eq. (6) to 1.000, 1.004 and 0.986 in variance, with the $1/f$ term at 15,
40 and 73 % of the total. The two terms are equal at $\tau_r = 1/(c f_c)$, 3.0 µs for a corner of 100 kHz; at the 4.68
µs that Eq. (10) gives for 10 k/s, such a corner makes the line
$\sqrt{1 + 3.32 \times 10^{5}\ \text{s}^{-1} \times 4.68\ \mu\text{s}} = 1.60$ times wider. Figure 2 shows the line
width against the rise time for corners of 10 kHz, 100 kHz and 1 MHz: instead of falling further, it settles at
$2.355\sqrt{c\,f_c\,S_w}$, 0.064, 0.20 and 0.64 keV for 3 MeV over 90 % of the range in the one-channel mode. These
curves are conditions. The density measured on 1 V/div lies above all three: through the plain trapezoid it leaves
1.15 keV at a rise of 1 µs, where a corner of 1 MHz gives 0.73 keV, and 2.6 keV at 25.6 µs, where the corner curves
have settled (2.8 keV behind the pole-zero correction); its rise toward long rise times comes from the hump near 10
kHz. The Red Pitaya's documented spectrum (below) shows no rise toward low frequencies at its resolution of 7.6 kHz,
which leaves room for a corner of some tens of kilohertz or less; its corner is not known. On the DHO914S's other ranges
(main note Section 5.13) the hump sits only on the input paths from 100 mV/div up; 10 to 50 mV/div keep the input
stage's $1/f$ noise, with which the plain trapezoid's line keeps narrowing, to 0.45, 0.21 and 0.14 keV at 25.6 µs on
10, 20 and 50 mV/div.

![Figure 2](figures/mca_flicker.png)

*Figure 2. The line width that the scope's noise leaves after a trapezoid (Eq. 6), against the rise time, for white
noise alone and for $1/f$ corners of 10 kHz, 100 kHz and 1 MHz, in the one-channel mode with 3 MeV over 90 % of the
range and a flat top of a quarter of the rise ($c = 3.32$). With a corner the line stops narrowing at
$2.355\sqrt{c\,f_c\,S_w}$. The solid purple curve is the density measured on 1 V/div (main note Figure 120) through
the plain trapezoid, like the conditions; it lies above all three and grows again beyond a rise of about 1 µs. The
dashed purple curve is the same density behind the pole-zero correction of Section 4 for 50 µs tails, 1.2 % higher at
4.68 µs and 5.6 % at 25.6 µs (Section 2). Script: `scripts_archive/mca_noise_front.py`.*

**What has been measured on the most sensitive range.** On 1 mV/div, the DHO's most sensitive hardware range, forum
users have measured the input stage's own noise, and its corner is far higher than Figure 2's conditions. TheoB, on a
DHO804 upgraded to 250 MHz, took raw records at 1.25 GSa/s and at 1.25 MSa/s with the input terminated and wrote that
the floor is −170 dBV/√Hz "at 1mV/div all the way to about 250MHz", that "Below 4MHz noise is dominated by 1/f
(flicker) noise", that the scope measures 52.2 µV rms, and that settings below 1 mV/div are only display scaling
(EEVblog, "Hacking the Rigol DHO800/900 scope", reply #3405, msg5798891, 28 January 2025, with its two spectra; saved
in `sources/web_pages/`). −170 dBV/√Hz is $S_w^{1/2} = 3.16$ nV/√Hz, and
$3.16\ \text{nV}/\sqrt{\text{Hz}} \times \sqrt{268\ \text{MHz}} = 51.8\ \mu\text{V}$ agrees with his total. His
spectrum at 1.25 GSa/s lies near −164 dBV/√Hz from 0.6 to 1.5 MHz and reaches −170 dBV/√Hz at about 3.5 MHz.
Martin72's readings on a DHO804 at 1 mV/div, terminated with 50 Ω and with the 20 MHz limit, give the slow part: an AC
rms of 22.389 µV in a window of 10 µs and 23.540 µV in one of 100 ms (EEVblog, "Rigol DHO804 Test and Compare Thread",
replies #1099 and #1107, msg5241984 and msg5242371; saved there too). A window of length $T$ leaves out the noise
below about $1/T$, so the difference of the two holds the noise from about 10 Hz to 100 kHz, which for a $1/f$ density
$S_w f_c/f$ is $S_w f_c \ln 10^{4}$:
$f_c = (23.540^{2} - 22.389^{2})\ \mu\text{V}^{2} / (\ln 10^{4} \times 1.0\times10^{-17}\ \text{V}^{2}/\text{Hz}) = 52.9\times10^{-12}\ \text{V}^{2} / (9.21 \times 1.0\times10^{-17}\ \text{V}^{2}/\text{Hz}) = 0.57\ \text{MHz}$.
The same $1/f$ part predicts −122 dBV/√Hz at 10 Hz and −132 dBV/√Hz at 100 Hz, where TheoB's raw spectrum at 1.25
MSa/s with 50 Ω lies (about −120 and −130 to −135 dBV/√Hz). Two other readings do not fit and are left aside:
Martin72's 35.9 µV at 1 ms/div with 10 Mpts, which the thread suspected to be taken from data mapped to the screen,
and readings with the input open or over seconds, which spread far more widely. So on 1 mV/div the corner is about
0.57 MHz, with an excess at 1–3 MHz above it. For the MCA, by Eq. (6), the $1/f$ term then equals the white one at
$\tau_r = 1/(c f_c) = 0.52\ \mu\text{s}$, and longer shaping gains little: a rise of 1 µs leaves
$2.355\sqrt{(S_w/\tau_r)(1 + c f_c \tau_r)} = 12.7\ \mu\text{V}$ FWHM against 7.4 µV for the white noise alone, and no
rise time goes below $2.355\sqrt{c f_c S_w} = 10.3\ \mu\text{V}$, $1.2\times10^{-3}$ of the 8.74 mV range. The 52.2 µV
per sample are −35.4 dBFS on that range, against the −50 dBFS that the converter adds after the range gain. If the
input stage's noise stays the same on the next ranges, it equals the converter's
$\sigma_v = 9.77\times10^{-3} \times V_\text{div}$ of Eq. (1) at $52.2\ \mu\text{V}/9.77\times10^{-3} = 5.3$ mV/div,
and dominates below that. The density measured on the user's unit at 1 mV/div agrees (main note Section 5.13): about 3
nV/√Hz above 3 MHz with a $1/f$ rise below, and through the plain trapezoid 12.2 µV FWHM at a rise of 1 µs against the
12.7 µV above, 19.8 against 14.9 µV at 0.468 µs and 8.3 against 10.3 µV at 46.8 µs, so on this range the plain
trapezoid's line keeps narrowing toward long rises. Behind the pole-zero correction for 50 µs tails it does not: the
noise below about 3 kHz then passes, and the line narrows only to 8.9 µV near a rise of 9 µs, staying within 10 % of
that from 3 to 23 µs, and widens again to 11.7 µV at 46.8 µs. That last value is a lower bound, since below the plot's
first column, at 0.63 kHz, the density is held at its lowest plotted value
(`scripts_archive/noise_density_estimates.py`). The DHO914S recorded on every range (main note Section 5.13) has
2.83 nV/√Hz with a corner of 0.51 to 0.69 MHz and 42.0 µV per sample on 1 mV/div, and through the plain trapezoid
11.8 µV FWHM at a rise of 1 µs, 18.2 µV at 0.468 µs and 9.0 µV at 25.6 µs, 15.3 µV behind the pole-zero correction.
Its input stage's noise stays at 21 to 27 nV/√Hz at 10 kHz up to 20 mV/div and equals the converter's share per
sample at 4.2 mV/div.

**Noise held below the analog bandwidth.** Eq. (5) assumes that the noise per sample spreads up to $f_s/2$. If all of
it sat below a bandwidth $B$, its density in that band would be higher by $f_s/(2B)$, and the line wider by

$$
\sqrt{\frac{f_s}{2B}} = \sqrt{\frac{1250\ \text{MHz}}{2 \times 250\ \text{MHz}}} = 1.58 \tag{7}
$$

for the DHO924's 250 MHz. Since the noise arises after the range gain, in the converter or its driver, the white
case is the likelier one, and the density measured on 1 V/div confirms it: it stays white up to 625 MHz (main note
Section 5.13), so the factor of Eq. (7) does not arise there. On the DHO914S the floor stays white to 625 MHz on every
range from 10 mV/div up, while on 1 mV/div the input stage's noise falls off above about 177 MHz (main note Section
5.13), so the chip's 125 MHz filter acts on the input stage and not on the floor. Records with and without the
20 MHz bandwidth limit would still show whether that limit sits before the floor's source.

**How much of the range the pulses use.** Detector pulses are unipolar. The DHO's offset reaches ±8 V between 65 and
270 mV/div (DHO900 data sheet DSA37101-1110, p. 7), enough to put the baseline at the bottom of the screen and let the
pulses use the whole range; its inputs are 1 MΩ with 15 pF only (same page), so a detector output meant for 50 Ω
needs a feed-through terminator. The Red Pitaya STEMlab 125-14 has two fixed ranges, ±1 V and ±20 V, set by jumpers,
and its input stage is a divider, a unity-gain buffer and a fixed amplifier into the converter, with no offset
adjustment (its documentation page "Fast Analog Inputs", General Specifications and Figure 4.4;
[redpitaya.readthedocs.io](https://redpitaya.readthedocs.io/en/latest/developerGuide/hardware/ORIG_GEN/measurements/STEMlab-125-14/fast_analog_inputs.html),
saved with its noise figures in `sources/web_pages/`). Pulses on a baseline at 0 V therefore use the half from 0 to
+1 V, unless a circuit in front shifts the baseline down. With the largest pulse at 90 % of the usable share $u$ of
the range $V_\text{FS}$, the line width relative to that pulse is

$$
\frac{\text{FWHM}}{h_\text{max}} = \frac{2.355\,\sigma_v\sqrt{2/(\tau_r f_s)}}{0.9\,u\,V_\text{FS}} , \tag{8}
$$

with $u = 1$ for the DHO, $u = 1/2$ for a stock Red Pitaya and $u = 1$ for a Red Pitaya with an offset in front. For a
stock Red Pitaya at 10 k/s, with the rise time of Eq. (10), it is
$2.355 \times 0.45\ \text{mV} \times \sqrt{2/(4.68\ \mu\text{s} \times 125\ \text{MSa/s})}\,/\,(0.9 \times 0.5 \times 2\ \text{V}) = 0.69\times10^{-4}$.

**The noise densities per full scale.** What a shaper sees is the density relative to the range, not the noise per
sample:

$$
L_d = L_\text{FS} - 10\log_{10}\frac{f_s}{2} = -50 - 10\log_{10}\big(6.25\times10^{8}\big) = -138.0\ \text{dBFS/Hz} \tag{9}
$$

for the DHO in the one-channel mode, and −134.9 and −131.9 dBFS/Hz in the two- and four-channel modes, which sample
at 625 and 312.5 MSa/s. For the Red Pitaya, the page reports on the ±1 V range, with the inputs terminated, a
Gaussian noise of σ = 3.5 codes or 0.45 mV in 16,384 samples at 125 MSa/s (Figure 4.8 there), typically below
0.5 mV, and a spectrum flat from 0 to 62.5 MHz (Figure 4.9 there). Relative to a full-scale sine of 0.707 V rms
that is $20\log_{10}(0.45\ \text{mV}/0.707\ \text{V}) = -63.9$ dBFS per sample, and by Eq. (9)
$-63.9 - 10\log_{10}(6.25\times10^{7}) = -141.9$ dBFS/Hz. The DHO's noise per sample therefore lies
$-50 - (-63.9) = 13.9$ dB above the Red Pitaya's. Counted in codes the gap is
$20\log_{10}\big((4.6/4096)/(3.5/16{,}384)\big) = 14.4$ dB, two more bits (12.0 dB) and 4.6 against 3.5 LSB of noise
(2.4 dB); the 0.5 dB between the two readings lies in the Red Pitaya's figure, whose 3.5 codes and 0.45 mV imply
0.129 mV per code rather than the nominal $2\ \text{V}/16{,}384 = 0.122$ mV. The DHO's noise spreads over ten times
the bandwidth, $10\log_{10}(1250/125) = 10$ dB, so in a shaper's band it lies only 3.9 dB above: at equal use of the
range, a line $10^{3.9/20} = 1.57$ times wider in the one-channel mode, and 2.22 and 3.14 times wider in the two- and
four-channel modes. The −50 dBFS is the open-input value at 100 mV/div, −49.8 dBFS; with a signal, the scope's own
noise lay between −48.7 and −53.6 dBFS on the ranges measured (main note Section 5.13), which would move every DHO
entry below by a factor between 1.16 and 0.66. On the DHO914S the rms per sample is −48.7 to −50.2 dBFS on 10, 20
and 50 mV/div and on 1, 2 and 10 V/div, of which the cores' lines at multiples of 156.25 MHz, which no shaper
passes, carry −52.5 to −53.8 dBFS (main note Section 5.13). The 12 bits against 14 do not enter: quantisation adds 0.29 LSB rms against 4.6 LSB of
analog noise on the DHO (main note Eq. 51) and 3.5 codes on the Red Pitaya, so both converters are limited by noise,
not by their resolution. By Eq. (8), the half range of a stock Red Pitaya turns the three ratios into 0.79, 1.11 and
1.57. These ratios compare white floors. The DHO's density measured on 1 V/div sits at its white floor only above
about 20 MHz; at 1 MHz it is −131.8 dBFS/Hz and at 100 kHz −123.8 dBFS/Hz, 6 and 14 dB above −138.0 dBFS/Hz, so in
a shaper's band the comparison changes (the table below).

**Rise times for standard count rates.** The count rate sets how long the shaping may be. A pulse is analysed
cleanly if no other pulse falls in the trapezoid's support at its flat-top sample, a window of the span
$T_s = (2+\rho)\,\tau_r$ in all, which for a Poisson rate $n$ happens with the probability $e^{-nT_s}$ (Section 4,
Eq. 14). Letting 10 % of the pulses go to pile-up fixes the rise time for each rate:

$$
\tau_r = \frac{-\ln 0.9}{n\,(2+\rho)} = \frac{0.0468}{n} = \frac{0.0468}{10^{4}\ \text{s}^{-1}} = 4.68\ \mu\text{s} , \tag{10}
$$

with $\rho = 0.25$, and 46.8 µs, 468 ns and 46.8 ns at 1 k/s, 100 k/s and 1 M/s. These decade rates span germanium
spectroscopy at the low end and fast scintillators at the high end. The table gives Eq. (8) at these rise times with
white noise, and for the DHO's one-channel mode also with the density measured on 1 V/div at the quietest rise that
the rate allows, which is no longer than about 1 µs since longer rises are worse with that density. The entries are
the FWHM in units of $10^{-4}$ of the largest pulse and, in brackets, in keV for a largest pulse of 3 MeV; Figure 3
draws the same against the rate.

| Input rate | $\tau_r$ by Eq. (10) | DHO, one channel | DHO, one channel, measured density | DHO, two channels | DHO, four channels | Red Pitaya, half range | Red Pitaya, offset in front |
|---|---|---|---|---|---|---|---|
| 1 k/s | 46.8 µs | 0.17 (0.05) | 3.82 (1.15) at 1 µs | 0.24 (0.07) | 0.34 (0.10) | 0.22 (0.07) | 0.11 (0.03) |
| 10 k/s | 4.68 µs | 0.54 (0.16) | 3.82 (1.15) at 1 µs | 0.76 (0.23) | 1.08 (0.32) | 0.69 (0.21) | 0.34 (0.10) |
| 100 k/s | 468 ns | 1.71 (0.51) | 4.03 (1.21) | 2.42 (0.73) | 3.42 (1.03) | 2.18 (0.65) | 1.09 (0.33) |
| 1 M/s | 46.8 ns | 5.41 (1.62) | 7.35 (2.21) | 7.65 (2.29) | 10.8 (3.24) | 6.88 (2.06) | 3.44 (1.03) |

![Figure 3](figures/mca_rp_compare.png)

*Figure 3. The line width that the digitizer alone leaves (Eq. 8), against the input rate, with the rise time of
Eq. (10) that loses 10 % of the pulses to pile-up: the DHO in its three channel modes with the −50 dBFS per sample of
main note Section 5.13, and the Red Pitaya with the 0.45 mV of its documentation, with pulses on half its range and
with an offset in front. Points mark 1 k/s, 10 k/s, 100 k/s and 1 M/s; white noise, and for the DHO's one-channel
mode also the density measured on 1 V/div (main note Figure 120) at the quietest rise the rate allows, no longer than
about 1 µs. Script: `scripts_archive/mca_noise_front.py`.*

**What the comparison says.**
- *With white noise the ratios are the same at every rate:* the DHO's one-channel mode leaves 0.79 times the line of
  a stock Red Pitaya, its two-channel mode 1.11 times and its four-channel mode 1.57 times, and a Red Pitaya with an
  offset in front leaves 0.64 times the line of the DHO's one-channel mode. The measured density changes this at all
  but the highest rate: on 1 V/div the DHO's one-channel line is 1.07 times the stock Red Pitaya's at 1 M/s,
  1.85 times at 100 k/s, 5.5 times at 10 k/s and 17 times at 1 k/s, if the Red Pitaya's noise is as white as its
  documented spectrum shows.
- *Germanium, up to about 10 k/s.* The digitizer adds 0.03–0.32 keV at 3 MeV full scale on either instrument. In
  quadrature with the 2.35 keV that Carsi et al. measured in total at 238 keV with a Red Pitaya (Section 1), the DHO's
  0.16 keV at 10 k/s in the one-channel mode makes the line 0.24 % wider, its 0.32 keV in the four-channel mode
  0.95 %. A corner of 100 kHz would widen the 10 k/s entries by 60 % (Eq. 6), which is still small against the
  detector. With the measured density the one-channel entry at 10 k/s is 1.15 keV, which widens the 2.35 keV line by
  11 %.
- *The tails' share of the range.* The table puts the largest pulse at 90 % of the usable range. Preamplifier pulses
  also need room for the tails stacked under them (Section 6): with 50 µs tails and equal heights, the worst case, the
  span grows to 1.52 times the height at 1 k/s, 3.0 times at 10 k/s and $1 + 5 + 3\sqrt{2.5} = 10.7$ times at
  100 k/s, and the keV entries grow by the same factors on both instruments, so the ratios stay. At 10 k/s the DHO's
  0.16 keV in the one-channel mode then becomes 0.49 keV and widens the 2.35 keV germanium line by 2.1 %, and its
  0.32 keV in the four-channel mode becomes 0.97 keV and widens it by 8.2 %. With the measured density the
  one-channel mode's 1.15 keV become 3.45 keV and widen the line by 78 %, so on the DHO such tails then need a lower
  rate or shorter tails. At 100 k/s, 50 µs tails leave the largest pulse 8 % of the range, so such rates need shorter
  tails.
- *Scintillators, 10 to 100 k/s.* Lines of several per cent, 33 keV for 5 % at 662 keV, lie more than an order of
  magnitude above the 0.10–1.21 keV of the table, the measured density included; neither digitizer matters.
- *1 M/s.* The rule asks for a rise of 46.8 ns and a flat top of 11.7 ns: 7.3 samples of the DHO's 156.25 MSa/s or
  5.9 of the Red Pitaya's 125 MSa/s, and a flat top of under two samples. By Eq. (17) that flat top holds only pulses
  that rise within $11.7 - 6.4 = 5.3$ ns behind the DHO's boxcar, or $11.7 - 8 = 3.7$ ns on the Red Pitaya, fewer
  than most detectors give (Section 5), so this row shows how the noise scales; with a flat top set by the pulse's
  rise instead, fast pulses can be measured at this rate, and that is where the DHO's sampling rate helps beyond the
  density (next paragraph).
- *The analysis matters more than the converter.* MCPHA as published, on preamplifier pulses, widens to 3.5 % at
  10 k/s in the model of Section 4, two orders of magnitude above any digitizer's share in the table; the trapezoid
  of Section 4 removes that.

**Where the DHO's sampling rate helps.** The tenfold rate is already in the comparison: it is the 10 dB by which
13.9 dB of noise per sample become 3.9 dB of density (Eq. 9). It does not grow at high count rates. For white noise
the trapezoid's noise depends on the density and the rise time alone, $\sigma_h^{2} = S_w/\tau_r$ (Eq. 5), and the
count rate fixes the rise time for both instruments alike (Eq. 10). How many samples a window holds does not enter:
averaging $N$ samples divides the variance by $N$, so ten times the samples are worth exactly the 10 dB that they add
to the bandwidth. Beyond white noise, the rate helps in two ways, and both matter only for fast pulses at the
highest rates:
- *The flat top's margin.* Eq. (17) asks the flat top to exceed the pulse's rise by one sample: 8 ns on the Red
  Pitaya, 6.4 ns behind the one-clock boxcar, 0.8 ns on the raw samples. That margin costs rise time only when the
  whole span is about a hundred nanoseconds. At 1 M/s the pile-up budget of Eq. (10) allows
  $2\tau_r + \tau_f \le 105.4$ ns; for pulses that rise in 5 ns the Red Pitaya then keeps a rise of 40 ns (five
  samples, with a flat top of two), the DHO behind the boxcar 44.8 ns (seven samples, flat top two) and on the raw
  samples 48.8 ns (61 samples, flat top eight). The DHO's line becomes $0.786\sqrt{40/44.8} = 0.74$ or
  $0.786\sqrt{40/48.8} = 0.71$ times the stock Red Pitaya's instead of 0.79. At 100 k/s the margin is at most 0.8 % of
  the 1,054 ns span and changes nothing.
- *Pile-up that the fast filter cannot see.* Two pulses closer than the fast filter's pulse-pair resolution
  $t_\text{pp}$ are counted as one with the summed height, a fraction of about $n\,t_\text{pp}$ of the events. On the
  Red Pitaya $t_\text{pp}$ is about one 8 ns sample plus the 7 ns rise ($0.35/f_\text{3dB}$) of its 50 MHz input,
  15 ns, or 1.5 % at 1 M/s. A fast filter of two or three raw samples on the DHO924, whose 250 MHz input rises in
  1.4 ns, reaches about 4 ns, or 0.4 %. In design B the fast filter runs behind the boxcar at 6.4 ns; on the raw
  samples of the one-channel mode it would take about $8 \times (3 \times 16 + 16) \times 1.5 = 768$, i.e. 800 LUTs
  per channel by the counting rules of Section 7 (eight outputs per clock, each three 16-bit adders and a
  comparison), or the time tagger's crossings at the full rate (design point M5, Section 7) can flag such pairs.

Pulses from a charge-sensitive preamplifier rise in tens of nanoseconds, which sets both margins on either
instrument, so for them the rate gives nothing beyond the 10 dB.

**What the pulses are assumed to be.** The noise figures of this section hold for the pulses of a charge-sensitive
preamplifier, a fast rise and a long exponential tail, which the pole-zero correction of Section 4 turns into steps.
The trapezoid then measures a step, and its noise depends on its rise time alone, not on the pulse's width. The
width enters in three other places:
- *The flat top must hold the rise.* The step has to be complete before the later window starts, which Eq. (17)
  states as $\tau_f \ge t_\text{rise} + T_D$ for a sample period $T_D$; otherwise the height falls short by an amount
  that changes with the rise from pulse to pulse (ballistic deficit). The rule of Eq. (10) makes the flat top a
  quarter of the rise time, 1.17 µs at 10 k/s and 117 ns at 100 k/s, which covers pulse rises up to about 1.1 µs
  and 110 ns. Slower rises, such as the charge collection of a large germanium crystal, need a flat top set by the rise
  instead, which leaves less rise time at a given rate.
- *The span for pile-up* in Eq. (10) assumes that same flat top; a longer one lengthens the span and the rejection.
- *Pulses without a preamplifier,* the current pulses of a photomultiplier or a SiPM on a scintillator, have no step.
  The same block without the correction then integrates each pulse over a gate $G$ (Section 4), and the noise counts
  against the pulse's area, $h_\text{peak}\,\tau_s$ for an exponential pulse of decay $\tau_s$. With the baseline taken
  over an equal window before the pulse, as the trapezoid takes it, white noise gives
  $\text{FWHM}/\text{area} = 2.355\,\sigma_v\sqrt{2G/f_s}\,/\,(h_\text{peak}\,\tau_s)$; for a decay of 20 ns, a gate of
  $5\tau_s$ and a peak at 90 % of the range in the one-channel mode that is
  $2.355 \times (1.12\times10^{-3}/0.9) \times \sqrt{10/(20\ \text{ns} \times 1.25\ \text{GSa/s})} = 0.19\ \%$, far
  below the several per cent of a scintillator's line.

The models of this note use preamplifier pulses with a 50 µs tail and a rise of 30 ns (Section 4) or 44 ns from 10 to
90 % (Section 5), all well inside their flat tops.

**Other noise terms.**
- *Differential nonlinearity* of the codes is spread out by the 3–5 LSB of noise per sample and by the hundreds of
  samples in each window, so it should not show as structure in the spectrum; Step 0 checks it (Section 9, check c).
- *The converter's eight cores* differ in offset by up to ±90 codes and in gain by about 0.04 % rms (main note
  Section 2.3; OOS `docs/protocols/adc-mode.md`, Section 6). The front of Section 5 lets every window hold each core
  equally often, so the offsets cancel (Eq. 16) and the gains average to one.
- *Sampling jitter* acts on slopes. The trapezoid's windows hold only the baseline and the slow tail, while the
  pulse's fast rise falls in the gap between them (Eq. 17), so jitter does not reach the height.
- *Linearity.* The Red Pitaya's page gives harmonics of −45 dBc at −3 dBFS and −60 dBc at −20 dBFS on the ±1 V range;
  the DHO's measured −47 to −58 dBc may come in part from the source (main note Section 5.13). A quadratic term that
  makes a second harmonic of $aA/2$ on a sine of amplitude $A$ bends a ramp from 0 to $A$ by $aA^{2}/4$ at its middle,
  half the harmonic's relative level: $\tfrac12 \times 10^{-45/20} = 0.28\ \%$ of $A$. An energy calibration with
  several lines removes such a bend on either instrument, and it does not widen lines.
- *Small signals.* The −50 dBFS was measured from 0.1 to 1 V/div. A quiet input read 0.07 mV rms at 10 mV/div (main
  note Section 5.10), $20\log_{10}(0.07\ \text{mV}/30.9\ \text{mV}) = -52.9$ dBFS of that range, a coarse reading of
  unstated bandwidth that suggests the same level there. Below about 5 mV/div the input stage's own noise takes over:
  3.16 nV/√Hz with a $1/f$ corner near 0.57 MHz, measured on 1 mV/div (the paragraph on the most sensitive range
  above), which matters for detectors with small signals. With the densities measured on the user's unit, the input
  stage's 12.2 µV FWHM at a rise of 1 µs equal the $3.0\times10^{-3}\,V_\text{div}$ of the range-scaled part at about
  4 mV/div, if that part scales with the range.

## 4. How to find the pulse heights: MCPHA's analyzer against a trapezoid

Why it matters: the shaper decides how the resolution behaves with the count rate, and it is the part of MCPHA that
a port would or would not keep.

**The model.** Preamplifier pulses with a 50 µs tail and a 30 ns rise, all 30 % of the range high, arrive as a
Poisson train with the DHO's noise; the model runs at 15.625 MSa/s, the mean of 80 raw samples, which keeps the white
noise density of the 1.25 GSa/s stream. Two analyses run on the same samples: MCPHA's, with its FIR applied at a
64 ns step and its analyzer, and a pole-zero corrected trapezoid with a rise of 1.02 µs and a flat top of 0.51 µs.
Both reject pulses with a neighbour within the shaper's span, so that what remains is the effect of earlier pulses'
tails. Figure 4 shows the result. On isolated pulses both reach the noise floor: 0.037 % FWHM for MCPHA, 0.043 % for
the trapezoid, against 0.035 % by Eq. (3) for this trapezoid at this height. With rate, MCPHA's line widens to 0.93 %
at 1 k/s, 1.87 % at 3 k/s, 3.46 % at 10 k/s and 6.06 % at 30 k/s, and its mean height drops from 0.295 to 0.282; the
trapezoid's stays at 0.040–0.045 % and 0.2996.

![Figure 4](figures/mca_rate_test.png)

*Figure 4. Line width against the input rate for preamplifier pulses (50 µs tail, 30 % of the range), analysed by
MCPHA's analyzer with its 33-tap FIR at a 64 ns step and by a pole-zero corrected trapezoid of 1.02 µs rise and 0.51 µs
flat top, with the DHO's −50 dBFS of noise per sample. Pulses with a neighbour inside the span are rejected in both, so
the widening is due to earlier pulses' tails; the dotted lines are isolated pulses and the dashed line Eq. (3). The
trapezoid's 0.043 % on isolated pulses against 0.035 % comes from the pulses starting between the model's 64 ns
samples, an effect that falls ninety-fold at 156.25 MSa/s. Script: `scripts_archive/mca_model.py`.*

**Why MCPHA's line widens.** Earlier pulses leave their tails under each new pulse. By Campbell's theorem, a Poisson
train of rate $n$ of pulses $h\,e^{-t/\tau_d}$ sums to a level whose spread is $h\sqrt{n\tau_d/2}$. A baseline taken at
the minimum before the rise misses how much of that level decays during the time $\Delta t$ until the maximum, a
fraction $\Delta t/\tau_d$, so the line widens by

$$
\frac{\text{FWHM}_\text{tail}}{h} \approx 2.355\,\sqrt{\frac{n\tau_d}{2}}\;\frac{\Delta t}{\tau_d} = 2.355 \times \sqrt{\frac{10^{4}\ \text{s}^{-1} \times 50\ \mu\text{s}}{2}} \times \frac{1.53\ \mu\text{s}}{50\ \mu\text{s}} = 3.6\ \% \tag{11}
$$

at 10 k/s, with the 1.53 µs from minimum to maximum that the model finds; the simulation gives 3.46 %, and Eq. (11)
gives 1.14, 1.98 and 6.25 % at 1, 3 and 30 k/s against 0.93, 1.87 and 6.06 %. A shaping amplifier, which MCPHA
expects, removes the tail with its own pole-zero network before the signal reaches the scope. Direct preamplifier
pulses need the same correction in the gateware.

**The pole-zero corrected trapezoid.** For a tail with time constant $\tau_d$ at the sample rate $f$, the correction

$$
u[n] = x[n] - b\,x[n-1] ,\qquad b = e^{-1/(\tau_d f)} , \tag{12}
$$

turns each sampled pulse $h\,b^{\,n}$ into an impulse of height $h$, and its running sum $C[n] = \sum_{j \le n} u[j]$
into a step of height $h$, so that tails no longer pile up. The trapezoid is then the difference of two moving sums of
the step over $k$ samples, the second $k + m$ samples older, which a second running sum $A$ gives with one delay each:

$$
T[n] = \frac{S[n] - S[n-k-m]}{k} ,\qquad S[n] = A[n] - A[n-k] ,\qquad A[n] = \sum_{j \le n} C[j] , \tag{13}
$$

with $k = \tau_r f$ samples of rise and $m = \tau_f f$ of flat top; its flat top equals the step height. Two running
sums, two delays of $k$ and $k + m$ samples and three subtractions make it, which is the recursive form of the
trapezoidal shaping that Jordanov and Knoll introduced for real-time digital spectroscopy (Nucl. Instrum. Methods A
345 (1994) 337, [doi:10.1016/0168-9002(94)91011-1](https://doi.org/10.1016/0168-9002(94)91011-1); abstract). In
32-bit modular arithmetic the running sums may wrap; $S$ and $T$ stay exact as long as the true difference
$S[n] - S[n-k-m]$ fits in 31 bits, which it does with room to spare for $k \le 1024$. The coefficient $b$ must match
the preamplifier's decay: a mismatch leaves part of each tail and tilts the flat top, and that tilt, measured on the
pulses themselves, is how $b$ is set (Section 9, Step 1). With the correction switched off and $k$ longer than a
pulse, the same block integrates fast pulses, from a scintillator or a SiPM, over a gate.

**Pile-up.** Design B reads one sample of the trapezoid, at $t_0 + \tau_r + \tau_f$ for a pulse that starts at
$t_0$. The trapezoid's response to a step lasts exactly its span $T_s = 2\tau_r + \tau_f$, so another pulse at $t_1$
changes that sample only if $t_1$ lies between $t_0 - \tau_r$ and $t_0 + \tau_r + \tau_f$: a step more than $\tau_r$
earlier is complete before the earlier window begins and drops out of the difference, and a step after the sample
cannot reach it. The window is $T_s$ long in all, so for a Poisson rate $n$ a pulse is clean with the probability
$e^{-nT_s}$, and the accepted rate $n\,e^{-nT_s}$ peaks at $n = 1/T_s$:

$$
P = e^{-nT_s} ,\qquad n_\text{acc,max} = \frac{1}{e\,T_s} = \frac{1}{e \times 2.25\ \mu\text{s}} = 163.5\ \text{k/s} \tag{14}
$$

for $\tau_r$ = 1 µs and $\tau_f$ = 0.25 µs, at an input rate of 444 k/s; at 10 k/s 97.8 % of the pulses pass. A
shaper of 0.1 µs (span 0.25 µs) accepts up to 1.47 M/s, one of 4 µs (span 9 µs) up to 40.9 k/s. An analyzer that
needs the whole output pulse clean, as MCPHA's search for the last minimum and the next maximum does, needs the
window on both sides, $e^{-2nT_s}$, and accepts at most half as much. Amptek's PX5 processor works with the shorter
window: it rejects a pulse whose neighbour comes closer than 1.05 times the peaking time (PX5 data sheet, p. 2), a
window of 2.1 peaking times in all, about $T_s$ for a short flat top, and its curves of output against input rate
peak near 200 kcps at a peaking time of 0.8 µs and near 7 kcps at 25.6 µs (p. 4), where
$n\,e^{-2.1\,n\tau_p}$ peaks at $1/(2.1\,e\,\tau_p)$ = 219 and 6.8 kcps. Short shaping trades noise (Figure 1) for
rate, which Eq. (10) turned into the rise times of Section 3.

## 5. The front: a boxcar, or a FIR filter with downsampling

Why it matters: the front, the first stage behind the converter, handles every sample, so it decides what the shapers
see, what the cores' offsets do and how much logic runs at the converter's rate. The question is whether it should be
a boxcar, a FIR filter with downsampling, or nothing, and at which rate.

**What the converter delivers.** The ADC capture of the own-image platform delivers eight samples per 156.25 MHz
clock (main note Section 5.8): eight of one channel at 1.25 GSa/s, four of each of two channels at 625 MSa/s, or two
of each of four at 312.5 MSa/s. The converter's eight cores sample at 156.25 MSa/s each, so each clock brings one
sample from every core, and the samples a channel receives in one clock come from different cores. The cores'
offsets differ by up to ±90 codes; OOS stores one channel's pattern as +90, +14, +3, −18, −37, −20, −45 and +9 codes
(`docs/protocols/adc-mode.md`, Section 6). The maintainer's test images correct such offsets in the gateware, from a
spread of about 20 codes to about 1.3 (main note Section 5.3), which shrinks the pattern but leaves a remainder.

**A boxcar is transparent to the trapezoid.** A boxcar of $R$ samples replaces each block of $R$ samples by its mean,
$y[j] = \frac{1}{R}\sum_{i=0}^{R-1} x[jR+i]$. A moving sum of $k_D$ block means is $1/R$ times the moving sum of the
$R\,k_D$ samples those blocks hold, so a trapezoid of $k_D$ blocks of rise and $m_D$ of flat top on the means equals
the trapezoid of $k = R\,k_D$ and $m = R\,m_D$ samples on the raw stream, read at the last sample of each block:

$$
T_y[j] = T_x\big[(j+1)R - 1\big] ,\qquad k = R\,k_D ,\quad m = R\,m_D . \tag{15}
$$

The script confirms it to $5\times10^{-12}$, the rounding of the arithmetic, on 400,000 samples with $R = 8$. A boxcar
therefore costs the trapezoid nothing in noise or response. What it changes is that windows and flat top become
whole numbers of blocks, and that the result is read once per block, which matters for the flat-top sample (Eq. 17)
and for the time resolution of the fast filter.

**The cores' offsets.** With the offsets $o_c$ of the eight cores repeating every eight samples, a trapezoid whose
later window starts on core $\varphi$ carries the error

$$
\Delta T(\varphi) = \frac{1}{k}\sum_{i=0}^{k-1} o_{(\varphi+i) \bmod 8} - \frac{1}{k}\sum_{i=0}^{k-1} o_{(\varphi-k-m+i) \bmod 8} . \tag{16}
$$

If $k$ is a multiple of eight, each window holds every core $k/8$ times, both sums equal the mean offset, and
$\Delta T = 0$ for every $\varphi$. Otherwise $\Delta T$ depends on $\varphi$, which changes from pulse to pulse, and
widens the line. Figure 5 shows its rms over the eight phases for windows near 1 µs at 1.25 GSa/s with the stored
pattern: zero at every multiple of eight, and 0.037, 0.077 and 0.122 codes rms for windows one, two and four samples
past a multiple, against 0.18 codes rms of noise by Eq. (2), $4.6\ \text{LSB} \times \sqrt{2/1250}$. A boxcar of one
clock makes every window a whole number of clocks, so the pattern, or what a correction leaves of it, cancels for any
rise time; a boxcar of 5 or 10 samples, which would bring the rate to the Red Pitaya's 250 or 125 MSa/s, would not.
The cores' gain differences of about 0.04 % rms average in the same way to one gain.

![Figure 5](figures/mca_core_pattern.png)

*Figure 5. The error that the cores' offset pattern leaves in a trapezoid's height (Eq. 16), as rms over the eight
phases at which a pulse can fall, against the window $k$ near 1 µs at 1.25 GSa/s with a gap of $k/4$, for the stored
one-channel pattern of +90 to −45 codes (OOS `docs/protocols/adc-mode.md`, Section 6), and the noise of Eq. (2) for
comparison. The error vanishes at every multiple of eight samples, which a one-clock boxcar guarantees. Script:
`scripts_archive/mca_noise_front.py`.*

**The sampling grid and the flat top.** Behind a boxcar of $D$ clocks the trapezoid is read every
$T_D = D/f_\text{clk}$, with $f_\text{clk}$ = 156.25 MHz, and a pulse starts at a random point within a sample. The
pole-zero correction works on block means as well, since the mean of an exponential tail over each block decays by
the same factor $e^{-T_D/\tau_d}$ from block to block; the step is complete one block after the one in which the pulse
starts, once its rise is over. Timed from the sample that holds the start, the flat-top sample sees the whole step if

$$
\tau_f = m\,T_D \ge t_\text{rise} + T_D ,\qquad T_D = \frac{D}{f_\text{clk}} . \tag{17}
$$

Figure 6 tests this without noise for a trapezoid of 2 µs rise and 0.25 µs flat top on pulses with a rise of 44 ns
from 10 to 90 % and a 50 µs tail: the spread of the heights stays below $10^{-7}$ up to $D$ = 8 (51.2 ns), reaches
$1.3\times10^{-5}$ at $D$ = 16 (102.4 ns, a flat top of two samples), and jumps to $1.3\times10^{-3}$, above the noise
of $1.05\times10^{-4}$ for a pulse of 30 % of the range, once the flat top rounds to a single sample of 204.8 ns at
$D$ = 32. A finer grid is not needed: for any flat top that holds the rise plus one sample, 6.4 ns is ample.

![Figure 6](figures/mca_granularity.png)

*Figure 6. The spread of the flat-top heights that the sampling grid alone leaves (Eq. 17), against the sample period
after the front ($D$ × 6.4 ns), for a trapezoid of 2 µs rise and 0.25 µs flat top on pulses with a 44 ns rise and a
50 µs tail, with the flat-top sample timed from the sample that holds the pulse's start; the dashed line is the noise
of Eq. (2) for a pulse of 30 % of the range. In the shaded region the flat top, rounded to whole samples, is shorter
than the rise plus one sample. Script: `scripts_archive/mca_noise_front.py`.*

**The delay depth.** The trapezoid's delays hold $k$ and $k + m$ samples. At 156.25 MSa/s a delay of 1024 samples, one
BRAM36 at 32 bits, covers $\tau_r + \tau_f \le 6.55$ µs. Longer shaping, which germanium spectroscopy at low rates may
want, keeps the delays at 1024 samples if a second boxcar of $D$ clocks, a power of two, sits on the slow path:

$$
D = 2^{\lceil \log_2 [(\tau_r + \tau_f) f_\text{clk}/1024] \rceil} = 2^{\lceil \log_2 (7.5\ \mu\text{s} \times 156.25\ \text{MHz}/1024) \rceil} = 2^{\lceil 0.19 \rceil} = 2 \tag{18}
$$

for a rise of 6 µs with a flat top of 1.5 µs; $D$ = 1 for 1 µs and 4 for 20 µs, and $D$ = 16 reaches spans of 105 µs.
By Eq. (15) the second boxcar costs no noise either, and the coarser grid of $D$ × 6.4 ns meets Eq. (17) easily for
such long flat tops. The fast filter, which triggers and inspects pile-up, keeps the 6.4 ns grid.

**A FIR filter in front.** A FIR filter before downsampling keeps noise above the new Nyquist frequency from folding
into the band below it. For the trapezoid nothing needs that protection: by Eq. (15) the trapezoid on block means is
already the full-rate trapezoid, folding included. A FIR filter $g$ in front only convolves the trapezoid's response
$h$ with its own, and changes the noise by

$$
\frac{\sigma_{h*g}}{\sigma_h} = \sqrt{\frac{\sum_n \big((h*g)[n]\big)^{2}}{\sum_n h[n]^{2}}} = 0.9989 \tag{19}
$$

for the 47-tap half-band of the DDC plan (`DDC_and_hires_implementation_plan.md`, Section 6.3) in front of a trapezoid
of 156 samples of rise and 39 of flat top at 156.25 MSa/s: no gain. It lengthens the span by 46 samples, 0.29 µs,
which adds to the pile-up window, and a filter with 60 dB of alias rejection at the converter's rate takes about 55 DSP
slices whatever the decimation (main note Section 5.14, Eq. 57). A FIR filter belongs where the decimated waveform is
itself the product, as in the DDC plan's digitizer; the MCA's product is one number per pulse.

**The choice, design by design.**
- *F1, a one-clock boxcar (chosen; Figure 7).* The front sums the 8, 4 or 2 samples that a channel has in each clock,
  so every channel runs at 156.25 MSa/s, one sample per clock, in every mode. It leaves the trapezoid as it is
  (Eq. 15), cancels the offset pattern for any window (Eq. 16), gives the fast filter a 6.4 ns grid, and takes
  300 LUTs for all channels (Section 7). Its rate is set by the fabric clock, not by the noise, which no boxcar
  changes.
- *F2, a second boxcar on the slow path (chosen for long shaping; Figure 8).* $D$ = 1 to 16 by Eq. (18), behind F1,
  for the trapezoid only; the fast filter stays on F1's output.
- *F3, a FIR filter at the converter's rate with downsampling (rejected for the energy path; Figure 9).* No lower
  noise (Eq. 19), a longer span, and about 55 DSP slices.
- *F4, MCPHA's CIC and FIR (limited; Figure 10).* Needed only for design A, whose analyzer looks for the maximum of a
  smooth pulse; a trapezoid needs nothing but F1.
- *F5, no front, the trapezoid at 1.25 GSa/s (rejected; Figure 11).* The same heights as F1 for the same windows by
  Eq. (15), with sums eight samples wide in every clock and delays eight times deeper. Its finer grid shortens the
  flat top's margin of Eq. (17) from 6.4 to 0.8 ns, which matters only for pulses that rise in a few nanoseconds
  near 1 M/s (Section 3).
- *F6, a boxcar to the Red Pitaya's rates (rejected; Figure 12).* Blocks of 5 or 10 samples do not span whole turns
  of the cores, and the pattern error of Eq. (16) remains.

So the ideal first boxcar is one clock long, 156.25 MSa/s per channel; a slower rate belongs on the slow path only,
where Eq. (18) chooses it, and a FIR filter with downsampling buys the energy measurement nothing.

![Figure 7](figures/flow/mca_front_f1.png)

*Figure 7. The chosen front, F1 (Section 5): the ADC capture's eight samples per clock, a one-clock boxcar that sums
the channel's 8, 4 or 2 samples of each clock, and one sample per clock and channel at 156.25 MSa/s, holding one turn
of the channel's cores, for the trapezoid and the fast filter behind it. It leaves the trapezoid's noise and response
as they are (Eq. 15), cancels the cores' offset pattern for any window (Eq. 16), and takes 300 LUTs for all channels.
Script: `scripts_archive/flow_mca.py`.*

![Figure 8](figures/flow/mca_front_f2.png)

*Figure 8. F2, a second boxcar on the slow path for long shaping (Section 5): behind the one-clock boxcar, the fast
filter keeps the 6.4 ns grid for the trigger and the pile-up inspection, while the trapezoid runs on means of $D$ = 1
to 16 clocks, so that its delays stay at 1024 samples (Eq. 18): $D$ = 2 for a rise of 6 µs, 4 for 20 µs. The fast
filter times the flat-top sample (dashed). Script: `scripts_archive/flow_mca.py`.*

![Figure 9](figures/flow/mca_front_f3.png)

*Figure 9. F3, a FIR filter at the converter's rate with downsampling, rejected for the energy path (Section 5):
60 dB of alias rejection costs about 55 DSP slices (main note Eq. 57), and behind it the trapezoid's noise is 0.999
times what it is without (Eq. 19), while its span grows by 0.29 µs. Script: `scripts_archive/flow_mca.py`.*

![Figure 10](figures/flow/mca_front_f4.png)

*Figure 10. F4, MCPHA's CIC and FIR behind the one-clock boxcar (Section 5): needed only for design A, whose analyzer
looks for the maximum of a smooth pulse; the CIC with rates up to 8192 carries 94-bit registers. A trapezoid needs
nothing but the boxcar. Script: `scripts_archive/flow_mca.py`.*

![Figure 11](figures/flow/mca_front_f5.png)

*Figure 11. F5, no front, the trapezoid at 1.25 GSa/s, rejected (Section 5): by Eq. (15) it gives the same heights as
a one-clock boxcar for the same windows, but it needs running and moving sums eight samples wide in every clock and
delays eight times deeper, 8192 samples for 6.6 µs. Its finer grid helps only pulses that rise in a few nanoseconds
near 1 M/s (Section 3). Script: `scripts_archive/flow_mca.py`.*

![Figure 12](figures/flow/mca_front_f6.png)

*Figure 12. F6, a boxcar of 5 or 10 samples, which would bring the rate to the Red Pitaya's 250 or 125 MSa/s,
rejected (Section 5): its blocks do not span whole turns of the cores, so neither do the trapezoid's windows, and the
offset pattern leaves an error that changes with the pulse's phase, up to 0.12 codes rms against 0.18 of noise
(Eq. 16). Script: `scripts_archive/flow_mca.py`.*

## 6. The designs

Why it matters: each design takes a different part of MCPHA and adds what Sections 2 to 5 ask for. Sections 11 to 13
add designs that read each pulse's shape, serve an XRF detector and work as single-channel analysers.

All of them start from the front F1 of Section 5, which brings every channel to 156.25 MSa/s, one sample per clock,
the structure of MCPHA at 125 MHz.

**Design A: MCPHA's chain, ported (limited).** The front, a CIC of 6 stages with rates 4 to 8192, the 33-tap FIR, the
analyzer, a 4096-channel histogram and the timer, as in Demin's design (Figure 13). It works for what MCPHA expects,
shaped pulses and isolated exponential pulses, and its line widens with the rate on direct preamplifier pulses
(Figure 4). Its CIC needs 94-bit registers for rates up to 8192, which makes it the larger of the two shapers
(Section 7).

![Figure 13](figures/flow/mca_a.png)

*Figure 13. Design A, MCPHA's chain ported (Section 6): the front's one sample per clock and channel, a CIC of 6
stages with rates 4 to 8192, the 33-tap Blackman–Harris FIR, the analyzer that takes the last minimum before the rise
and the next maximum, and a 4096 × 32-bit histogram read by the host, with the 64-bit timer and validator setting the
exposure (dashed). It has no pole-zero correction, which is why its line widens with the rate on preamplifier tails
(Figure 4). Script: `scripts_archive/flow_mca.py`.*

**Design B: the pole-zero corrected trapezoid (chosen).** The front, the correction of Eq. (12), the trapezoid of
Eq. (13) with its delays in block RAM, and the analysis around it (Figure 14): a short trapezoid in delay lines as the
fast filter that finds each pulse and inspects pile-up, a counter that samples the slow trapezoid late in its flat
top, a baseline restorer that follows the trapezoid's level between pulses, a gain trim, and the outputs, a 4096-channel
histogram and a list-mode record per pulse. Real, live and dead time are counted. MCPHA's histogram and timer cores can
be reused as they are; its analyzer remains an option for shaped input pulses, at about 150 LUTs. Delays of 1024
samples cover spans up to 6.6 µs at 156.25 MSa/s, and the second boxcar of Eq. (18) longer ones. The fast filter
runs behind the boxcar at 6.4 ns; for fast pulses at the highest rates it could run on the raw samples of the
one-channel mode instead, at about 800 LUTs more per channel (Section 3).

![Figure 14](figures/flow/mca_b.png)

*Figure 14. Design B, the pole-zero corrected trapezoid (Section 6): the front, the correction $u = x - b\,x[n-1]$
summed to a step (Eq. 12), the trapezoid from a second running sum and two moving sums with their delays in block RAM
(Eq. 13), and the flat-top sample with a baseline restorer, timed by the fast filter's trigger and pile-up inspector,
which also counts the live time. Each pulse goes into a 4096-channel histogram and a list-mode record. Spans up to
6.6 µs fit the delays at 156.25 MSa/s, longer ones behind the second boxcar of Eq. (18); how the flat-top sample is
timed against the trigger is a design choice the note leaves to Step 1. Script: `scripts_archive/flow_mca.py`.*

**List mode with histograms on the host (chosen beside B).** Each analysed pulse leaves a 64-bit record with its time
on the 156.25 MHz clock count, its height and its flags (pile-up, clipped, overflow, channel; their meaning is set out
under "Clipped pulses" below), packed into the platform's
stream (Figure 15). At 8 bytes per pulse,

$$
\Gamma = 8\ \text{B} \times n = 8\ \text{B} \times 10^{6}\ \text{s}^{-1} = 8\ \text{MB/s} , \tag{20}
$$

well within the PCIe path, and within Ethernet's 11.7 MB/s (main note Section 5.7). The RK3399 or a computer then
builds histograms of any size, gates spectra by time, and finds coincidences between channels, none of which costs
block RAM.

![Figure 15](figures/flow/mca_list.png)

*Figure 15. List mode (Section 6): up to four design-B channels write 64-bit records of time, height and flags, the
formatter packs them into the stream, and the PCIe DMA brings them to the RK3399, where histograms of any size, gates
and coincidences are built in software. At a million pulses per second the stream is 8 MB/s (Eq. 20). Script:
`scripts_archive/flow_mca.py`.*

**A test pulser on the S models' DAC.** After MCPHA's generator: an LFSR with an exponential table draws Poisson
intervals, a 4096-entry table draws heights from any spectrum, a one-clock impulse of that height passes two
first-order IIR filters for the rise and the decay, and the DAC output stage plays it (Figure 16). Looped into a
channel, it tests the whole chain with known rates and spectra, and a constant height measures the electronic line
width.

![Figure 16](figures/flow/mca_pulser.png)

*Figure 16. A test pulser in an own image (Section 6), after MCPHA's generator: Poisson intervals from an LFSR and an
exponential table, an interval counter, a one-clock impulse whose height is drawn from a 4096-entry table of any
spectrum, two IIR filters for rise and decay, and the DAC output stage on the S models' AD9744; looped into CH1
through 50 Ω for a test (dotted). The generator's own noise and the loop's cabling enter what it measures. Script:
`scripts_archive/flow_mca.py`.*

**Clipped pulses (chosen beside B).** A pulse with a sample at the ADC's end code, or where the analog front end
saturates, is measured at a wrong height. A full-energy peak above the range then piles up as a false peak near the
top channels, and pulses that clip only because they ride on earlier tails widen every line. The spectrum alone does
not show this. Design B therefore marks every pulse that has a clipped sample anywhere in its span (Figure 17):
- *Where the clip bit comes from.* The platform's clip monitor compares every lane with the host's thresholds and
  passes one bit per lane and clock to the feature core (`Own_images_organisation_plan.md`, Section 4). The MCA ORs
  the lanes of each channel by the channel mode, which gives one bit per channel and clock, in step with the front's
  one sample per clock.
- *A window timer per channel.* The height sampled on the flat top depends on all samples of the span
  $T_s = 2\tau_r + \tau_f$ before it (Eq. 14). A 16-bit down-counter is reloaded with the span in clocks, plus the
  front's delay, whenever the channel's bit is set. If it is still running when the flat-top sample is taken, a
  clipped sample lay within the span. At $\tau_r$ = 1 µs and $\tau_f$ = 0.25 µs the span is
  $2.25\ \mu\text{s} \times 156.25\ \text{MHz} = 352$ clocks; 16 bits reach $2^{16}/156.25\ \text{MHz} = 419\ \mu\text{s}$.
  The longer spans of the lowest rates, behind the second boxcar of Eq. (18), let the timer count the boxcar's ticks
  instead of clocks.
- *What happens to a clipped pulse.* It goes neither into the histogram nor into the baseline restorer, which also
  holds its estimate while the timer runs, so that a clipped stretch between pulses does not move the baseline. It
  increments a clipped-pulse counter of the channel, which the host reads, and in list mode its record carries the
  flag "clipped". It still counts as an analysed pulse for the live time, so the input rate remains the histogram's
  counts plus the clipped and piled-up pulses over the live time.
- *The record's flags* therefore mean: pile-up, another pulse within the span (Eq. 14); clipped, the timer ran at the
  flat-top sample; overflow, a height above the histogram's top bin, an upper-level discriminator on the digital
  height whose pulses go to an overflow count instead of the last bin; and the channel.

![Figure 17](figures/flow/mca_clip.png)

*Figure 17. Clipped pulses (Section 6): the platform's clip monitor passes one bit per lane and clock, which the MCA ORs per channel; each clipped clock reloads a window timer with the shaping span, and a pulse whose flat-top sample comes while the timer runs is counted per channel and flagged in list mode instead of entering the histogram, while the baseline restorer holds. The host shows the clipped fraction beside the live time. Where the input actually clips, and so the monitor's thresholds, is open (Section 10). Script: `scripts_archive/flow_mca.py`.*

**How much of the range the tails take.** Each preamplifier pulse rides on the tails of the earlier ones
(Section 4). By Campbell's theorem, the stacked level at a Poisson rate $n$, with tails of time constant $\tau_d$, has
the mean $n\tau_d\bar h$ and the variance $n\tau_d\overline{h^2}/2$, where $\bar h$ and $\overline{h^2}$ are the mean
and the mean square of the heights. In the model of Section 4, $n = 10^{4}\ \text{s}^{-1}$, $\tau_d$ = 50 µs and
every height $0.3\,V_\text{FS}$, so $n\tau_d = 0.5$: the mean is $0.5 \times 0.3\,V_\text{FS} = 0.15\,V_\text{FS}$ and
the standard deviation $0.3\,V_\text{FS} \times \sqrt{0.5/2} = 0.15\,V_\text{FS}$. A pulse on the stack, with three
standard deviations of margin, then reaches $0.3 + 0.15 + 3 \times 0.15 = 0.9\,V_\text{FS}$. For equal heights $h$ the
span needed is $h\,(1 + n\tau_d + 3\sqrt{n\tau_d/2})$: $1.52\,h$ at 1 k/s and $3.0\,h$ at 10 k/s with 50 µs tails. Eq. (8)'s
largest pulse at 90 % of the range therefore holds only where $n\tau_d$ is small. At 10 k/s such pulses can use about
30 % of it, which makes the line three times wider, relative to the largest pulse, than Eq. (8) gives. AC coupling removes the mean but not the
fluctuation, and it moves the baseline down by the mean, so it needs the same span. Below $n\tau_d \approx 1$ the
stacked level is far from Gaussian, so the three standard deviations are a guide only; the clipped-pulse count
measures the actual loss at the chosen range and offset.

**A minimal preview for scale and offset.** An MCA image draws no waveform of its own, yet the range and the offset
have to be right before a spectrum is worth taking: the baseline near the bottom of the range for unipolar pulses,
and the largest excursion, a pulse on the stacked tails of the paragraph above, below the top. Four ways to see the
input were weighed:
- *P1, the basic preview scope (limited; Figure 18).* The DDC plan's preview (its Section 6.4), an edge
  trigger, a decimation by one sample in $N$ or the minimum and maximum of $N$, and a record read by the host, here
  with 512 clocks, 4,096 samples in all, instead of its 16 k: 1,750 LUTs, 1,600 flip-flops and 1.5 BRAM36. It works,
  but 528 of its 1,144 raw LUTs are the decimation by minimum and maximum (RTSA plan Section 3), which setting scale
  and offset does not need.
- *P2, the spectrum analyser's raw snapshot (limited; Figure 19).* 1,024 raw samples on request, without a
  trigger, for 300 LUTs and 1.5 BRAM36 (RTSA plan Section 3). It shows the baseline, but a window of 0.82 µs holds a
  pulse's rise with the probability $n \times 0.82\ \mu\text{s}$ per snapshot, $8.2\times10^{-4}$ at 1 k/s, i.e. once
  in about 40 s at 30 snapshots a second.
- *P3, a pulse snapshot stopped by the MCA's own trigger (chosen; Figure 20).* A ring of 512 clocks ×
  64 bits, one BRAM36 shaped 512 × 72, takes one 16-bit word per channel and clock: the front's output, the slow
  path's behind the second boxcar, or the 16 most significant bits of the trapezoid. The MCA's trigger on a chosen
  channel stops it a set number of clocks later, or a timeout does when no pulse comes, so that the baseline shows
  too, and the host reads the record as one more packet type. It spans 3.3 µs of the front's 6.4 ns samples, enough
  for a preamplifier pulse's rise, and up to 52 µs on the slow path with $D$ = 16, enough for its tail; on the
  trapezoid it shows the flat top, whose tilt sets $b$ (Section 4). Counted item by item it takes 185 LUTs,
  282 flip-flops and 1 BRAM36 raw, or 300 LUTs, 450 flip-flops and 1 BRAM36 with the allowance, which is 1,450 LUTs
  and 0.5 BRAM36 less than P1 (Section 7).
- *P4, no preview in the MCA image (limited; Figure 21).* No logic, but every look at the input means
  switching to the scope image and back, about 5–15 s each way (main note Section 5.3).

![Figure 18](figures/flow/mca_pv_basic.png)

*Figure 18. P1, the basic preview scope in the MCA image, limited (Section 6): the DDC plan's edge trigger, a decimation by one sample in $N$ or the minimum and maximum of $N$, and a record of 512 clocks × 96 bits, 1.5 BRAM36, which OOS draws. It takes 1,750 LUTs with the allowance, 528 of its 1,144 raw LUTs for the decimation by minimum and maximum, which setting scale and offset does not need. Script: `scripts_archive/flow_mca.py`.*

![Figure 19](figures/flow/mca_pv_raw.png)

*Figure 19. P2, the spectrum analyser's raw snapshot, limited (Section 6): 1,024 raw samples on request, without a trigger, into a record of 128 clocks × 96 bits, 1.5 BRAM36, for 300 LUTs (RTSA plan Section 3). It shows the baseline, but at 1 k/s a window of 0.82 µs holds a pulse's rise about once in 40 s at 30 snapshots a second. Script: `scripts_archive/flow_mca.py`.*

![Figure 20](figures/flow/mca_pv_snap.png)

*Figure 20. P3, the pulse snapshot, chosen (Section 6): one 16-bit word per channel and clock, from the front, the slow path or the trapezoid, goes into a ring of 512 clocks × 64 bits, one BRAM36, which the MCA's own trigger stops a set number of clocks later, or a timeout when no pulse comes (dashed); the host reads it by DMA as one more packet type. It spans 3.3 µs at 6.4 ns, or up to 52 µs on the slow path, and takes 300 LUTs, 450 flip-flops and 1 BRAM36 with the allowance. Script: `scripts_archive/flow_mca.py`.*

![Figure 21](figures/flow/mca_pv_none.png)

*Figure 21. P4, no preview in the MCA image, limited (Section 6): every look at the input means switching to the scope image, setting range and offset by eye and switching back, about 5–15 s each way (main note Section 5.3), with OOS keeping the settings. Script: `scripts_archive/flow_mca.py`.*

**Persistence in the preview.** A pulse snapshot that streams can show every pulse, drawn with persistence the way a
digital phosphor scope draws its waveforms: the brightness of each point counts how many pulses passed through it, so
pile-up, ballistic deficit, ringing and the spread of the baseline show at a glance. OOS already does that drawing
for its own waveforms, with "phosphor maps" of hit counts, 970 × 448 cells per channel, a decay pass, deposit workers
on the four A53 cores (`compress::deposit_pairs`), and its GPU helper `oos-gpu`, which uploads such 16-bit maps and
colours them on the Mali-T860 (RTSA plan Section 7; main note Section 5.15). OOS's ADR 0083 names the deposit into
the phosphor map as one of its kernels and lets the backend of an own image register a faster one for its own packets
(`Own_images_organisation_plan.md`, Section 7). What decides the waveform rate is how many snapshots a second each
part carries. With the window $W = 512/f_\text{clk} = 3.28\ \mu\text{s}$ of P3 and a Poisson input rate $n$:
- *V1, one snapshot per arming (limited; Figure 22).* P3 as described above: each snapshot waits for the
  host to read it and to write the arm register again, which takes 60–70 µs under OOS
  (`Own_images_organisation_plan.md`, Section 7). That caps it below 15 k/s before any time of the host's own, and in
  practice at the display's 30 frames a second.
- *V2, a snapshot that streams (chosen; Figure 23).* The record re-arms itself, a second buffer is
  written while the first is read, the formatter packs one channel at four samples to a 64-bit word with a sequence
  number, and the host's deposit kernel puts each snapshot into the channel's phosphor map, which OOS decays and
  `oos-gpu` colours. The dead time is one window, so the snapshots taken are $n/(1 + nW)$: 9,683 a second at 10 k/s
  (97 %), 27,315 at 30 k/s (91 %) and 75,319 at 100 k/s (75 %), up to $1/W$ = 305 k/s; with one buffer the dead time
  is two windows, and 100 k/s gives 60,410. One channel needs 1,056 bytes per snapshot, 10 MB/s at 10 k/s and 80 MB/s
  at 100 k/s, well inside what two PCIe lanes carry at 2.5 GT/s, the only speed the RK3399 is specified for (its
  datasheet, which Linux commit `84d08ff902f1` cites when it fixes that speed):
  $2 \times 2.5\ \text{GT/s} \times 8/10 \div 8\ \text{bit/byte} = 500\ \text{MB/s}$ with the 8b/10b line code, before
  packet headers and framing. OOS's device tree has requested that speed since pull request #793 (merged 3 December
  2026), and the maintainer's cold-boot test there found the link of the stock FPGA image, under OOS, at 2.5 GT/s on
  two lanes. The GPU's share does not grow with the rate: it uploads one map of $970 \times 448 \times 2$ B = 869 kB
  per frame, 26 MB/s at 30 frames a second, however many snapshots went into it. What can bind is the host's
  deposits. Drawn as connected lines, a snapshot touches each of the 970 columns once, and the rise and fall of a
  pulse of the full 403 rows add about 806 more, $u \approx 1{,}776$ increments; drawn as points, $u = 512$. At a
  fraction $\eta$ of $n_c$ cores that each make $r_s$ scattered increments a second, the host keeps up while
  $N u \le \eta\, n_c\, r_s$, with $N$ the snapshots a second: at 10 k/s, half of one core needs
  $r_s \ge 34$ million a second, and at 100 k/s, half of each of the four A53 cores needs 67 million (19 million as
  points). $r_s$ has not been measured on the RK3399; the RTSA plan measures it first (its measurement M3, Sections 9
  and 10). If it
  falls short, the host deposits only some of the snapshots, which the sequence numbers count, and the picture stays a
  fair sample. With a persistence of 0.5 s at 10 k/s, a cell on every pulse's path gathers 4,841 counts, within the
  16-bit cells. The snapshots are aligned on the sample that holds the trigger, so a rise shows a spread of up to one
  front sample, 6.4 ns, which the host can remove by interpolating each pulse's crossing before the deposit. V2 adds
  150 LUTs and one BRAM36 to P3: M1 then takes 60.6 % of the LUTs and 71.6 % of the block RAM, and M5 71.1 % and
  76.3 %, and both still fit (Section 7).
- *V3, the hit map in the FPGA (limited; Figure 24).* A small version of the map of option F of the
  RTSA plan (its Section 5): 512 columns by 128 rows of 9-bit cells, 16 BRAM36 in the 4K × 9 shape, one deposit a
  clock through a three-stage read-modify-write pipeline, read and cleared once a frame for the host, which adds the
  counts into its decaying phosphor map and colours them with `oos-gpu`. It takes up to 305 k/s of 512-sample
  snapshots, or 1.2 M/s of 128-sample ones, the order of the stock firmware's rated 1,000,000 waveforms a second
  (Section 8), whatever the host, for 400 LUTs, one DSP slice and 16 BRAM36. Beside four 4096-channel histograms it
  puts M1 at 84 BRAM36, 88 % and over; with the histograms built on the host from list mode, M1 with V2 and V3 takes
  61.5 % of the LUTs and 68 BRAM36, 71.6 %. A persistence map in the FPGA for the ordinary scope mode is more likely
  to come from upstream: it is the first feature of the yottabyte fork's plan for an open FPGA design (main note
  Section 6.3), and probably the way the stock firmware reaches its rated waveform rate. When such a map appears in
  the mainline image, V3 should reuse it rather than be written for the MCA alone, so it is not a priority of this
  plan; the main note watches for it (its Section 8).
- *V4, the deposits on the GPU (open; Figure 25).* `oos-gpu` could deposit the streamed snapshots itself, by
  atomic adds from GLES 3.1 compute shaders, which the T860 supports under Mesa once the helper's shaders move from
  `#version 300 es` to `310 es`, or by additive blending of line strips (main note Section 5.15). The GPU already
  spends 9–13 ms of each 33 ms frame drawing the panel, and OOS's CPU compositing draws up to 14 % more waveforms a
  second than its GPU path with four channels (OOS issue #618; RTSA plan Section 7), so this is worth measuring only
  if the CPU's $r_s$ falls short.
- *V5, the stock frames into OOS's maps (Step 0; Figure 26).* With no gateware, the segmented frames of
  Step 0 (Section 8) can go through the same deposit workers: 4,520 waveforms a second at 10 k/s with frames of
  12.8 µs, and 7,630 at 10 k/s or 24,353 at 100 k/s with frames of 3.2 µs (Eq. 22), under the same condition on the
  host's deposits.

![Figure 22](figures/flow/mca_pr_armed.png)

*Figure 22. V1, one snapshot per arming, limited (Section 6): OOS writes the arm register, the snapshot takes one record and waits, the DMA brings the record, and OOS draws it and arms again. At 60–70 µs per register write the rate stays below 15 k/s, and in practice at the display's 30 a second. Script: `scripts_archive/flow_mca.py`.*

![Figure 23](figures/flow/mca_pr_stream.png)

*Figure 23. V2, the streaming snapshot, chosen (Section 6): two buffers that re-arm by themselves, the formatter packing one channel with a sequence number, the PCIe DMA into OOS's 1 GiB ring, OOS's deposit workers with the kernel of ADR 0083, the channel's phosphor map of 970 × 448 cells with OOS's decay pass, and `oos-gpu`, which uploads and colours the map for the display. It takes $n/(1 + nW)$ snapshots a second, 97 % of the pulses at 10 k/s and 75 % at 100 k/s, if the host's deposits keep up, and adds 150 LUTs and one BRAM36 to P3. Script: `scripts_archive/flow_mca.py`.*

![Figure 24](figures/flow/mca_pr_fpgamap.png)

*Figure 24. V3, the hit map in the FPGA, limited (Section 6): the streamed snapshots deposit one point a clock into a map of 512 × 128 cells of 9 bits in 16 BRAM36, which a sweep reads and clears once a frame for OOS to add, decay and colour with `oos-gpu`. It takes up to 305 k/s whatever the host, for 400 LUTs, one DSP slice and 16 BRAM36, which fit only with the histograms built on the host from list mode. Script: `scripts_archive/flow_mca.py`.*

![Figure 25](figures/flow/mca_pr_gpu.png)

*Figure 25. V4, the deposits on the GPU, open (Section 6): `oos-gpu` would deposit the streamed snapshots into a map texture by atomic adds in GLES 3.1 compute shaders, with its shaders raised from `#version 300 es`, or by additive blending. Not measured; the GPU already spends 9–13 ms of each 33 ms frame on the panel (main note Section 5.15). Script: `scripts_archive/flow_mca.py`.*

![Figure 26](figures/flow/mca_pr_stock.png)

*Figure 26. V5, the stock frames into OOS's phosphor maps, for Step 0 (Section 6): the stock FPGA's segmented frames with their 0.8 ns stamps, read by OOS at about 300 MB/s and deposited frame by frame into the phosphor map that `oos-gpu` colours, 4,520 to 24,353 waveforms a second by Eq. (22), with no gateware, if the host's deposits keep up. Script: `scripts_archive/flow_mca.py`.*

So the preview can show every pulse with persistence up to some tens of thousands a second through OOS's own drawing,
if the host's increment rate holds, and the FPGA's hit map takes it to 305 k/s where the block RAM allows.

**A simple autorange.** The scope's noise sits after the range gain at a fixed level per full scale (Section 2), so
the line width in energy grows in proportion to the range that a given largest pulse occupies (Eq. 4): a largest
pulse at 36 % of the range instead of 90 % leaves a line 2.5 times wider. The range is therefore worth choosing well,
and what it takes is already in the image: the clip monitor's peak hold, the largest and smallest code of each lane
since the last read, on 8 bits, with its clip flags and counts (`Own_images_organisation_plan.md`, Section 4), and
the MCA's baseline mean from its baseline restorer and its clipped-pulse count. The host does the rest, when the user
asks for it before a spectrum (Figure 27):
1. Measure the baseline and set the offset so that the baseline sits at 5 % of the range above the bottom, for
   positive pulses. The offset is accurate only to ±(0.1 div + 2 mV + 1.5 % of the offset) up to 200 mV/div (DHO900
   data sheet DSA37101-1110, p. 7): for an offset of 0.3 V at 100 mV/div that is
   $\pm(10 + 2 + 4.5)\ \text{mV} = \pm16.5\ \text{mV}$, 0.17 div or 1.9 % of the 8.74-division range, so the baseline
   is measured again after the offset is set rather than computed.
2. Read the peak hold after a time $T$ that catches enough of the largest pulses. Ten pulses from the top 1 % of the
   heights take $T = 10/(0.01\,n)$: 1 s at 1 k/s, 0.1 s at 10 k/s. The peak's height $p$ above the baseline then
   includes the stacked tails, the span of the paragraph on the tails above.
3. Choose the smallest range that holds that excursion with the baseline at 5 % and 5 % left at the top,
   $8.74\,V_\text{div} \ge p/0.90$, within the offset limits of that range (±1 V up to 65 mV/div, ±8 V up to
   270 mV/div, ±20 V up to 2.75 V/div; data sheet p. 7), and start again at step 1 if the clip flags are set.

Two or three passes settle it. The range then stays fixed for the run. A range change during a run would shift the
lines under the spectrum, since each range's gain is only within ±1 % of nominal (data sheet p. 7; A2, rejected,
Figure 28), and a loop in the gateware would need OOS's range table and offset calibration for no gain in
speed (A3, rejected, Figure 29). That matches the clip monitor's rule of only warning and never changing a
range by itself (`Own_images_organisation_plan.md`, Section 7): the autorange runs when asked. With ranges in steps of
1, 2 and 5, the largest pulse lands between $0.9/2.5 = 36\ \%$ and 90 % of the range; whether OOS can set the gain in
finer steps is open (Section 10).

![Figure 27](figures/flow/mca_ar_host.png)

*Figure 27. A1, the autorange on the host, chosen (Section 6): the clip monitor's peak hold and clip flags and the MCA's baseline mean and clipped-pulse count go to OOS, which sets the offset for a baseline at 5 % of the range and the smallest range that keeps the largest excursion below 95 %, and then keeps the range fixed for the run. Two or three passes of about a second each at 1 k/s; no new gateware. Script: `scripts_archive/flow_mca.py`.*

![Figure 28](figures/flow/mca_ar_live.png)

*Figure 28. A2, a range change during the run, rejected (Section 6): each range's gain is only within ±1 % of nominal (DHO900 data sheet, p. 7), so a change under a running spectrum shifts its lines. Script: `scripts_archive/flow_mca.py`.*

![Figure 29](figures/flow/mca_ar_fpga.png)

*Figure 29. A3, an autorange loop in the gateware, rejected (Section 6): the loop would need OOS's range table and offset calibration, OOS would learn of the change only afterwards (dashed), and the host's loop is fast enough. Script: `scripts_archive/flow_mca.py`.*

## 7. Resources

Why it matters: the designs have to fit beside the own-image platform, and histograms of many channels are the block
RAM's largest consumer.

**Histogram memory.** A histogram of $N_\text{bins}$ 32-bit counters in one shape of block RAM fills one 1024 × 36
BRAM36 per 1024 channels:

$$
N_\text{BRAM36} = \frac{N_\text{bins}}{1024} = 4\ (4096\ \text{channels}),\quad 16\ (16{,}384\ \text{channels}) , \tag{21}
$$

the count of the main note's Eq. (46). Splitting each counter across shapes saves one BRAM36 at 16,384 channels, 15
instead of 16, the least possible (main note Section 5.12), at the price of spreading every counter over several
memories; the counts below keep one shape.

**The blocks,** counted item by item by the rules of the tagging plan (its Eqs. 22–25: an $n$-bit adder $n$ LUTs and
$n$ flip-flops, an $n$-bit comparison $n$ LUTs, a delay line up to 32 deep $w$ LUTs, one DSP slice per product, the
fewest RAMB36 per memory, LUTs and flip-flops times 1.5 and rounded up to 50):

| Block | LUTs | FFs | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Front, all channels: 7 adders of 16 bit, mode selection | 300 | 400 | 0 | 0 |
| Design B channel with a 4096-channel histogram | 1,550 | 1,500 | 2 | 7 |
| the same with 16,384 channels | 1,550 | 1,500 | 2 | 19 |
| the same in list mode only | 1,550 | 1,500 | 2 | 3 |
| Design A channel (MCPHA's chain, 4096 channels) | 2,600 | 3,300 | 5 | 4 |
| Test pulser | 400 | 400 | 2 | 4 |
| DAC output stage (DDC plan) | 850 | 900 | 3 | 1 |
| Stream formatter (DDC plan) | 1,000 | 1,700 | 0 | 2 |
| Basic preview scope (P1; DDC plan Section 6.4) with a record of 512 clocks, 4,096 samples in all | 1,750 | 1,600 | 0 | 1.5 |
| Pulse snapshot (P3, Section 6), in the design points instead of P1 | 300 | 450 | 0 | 1 |
| Snapshot streaming (V2, Section 6), added to P3 | 150 | 100 | 0 | 1 |
| Hit map in the FPGA (V3, Section 6), 512 × 128 cells of 9 bits | 400 | 500 | 1 | 16 |
| Clipped-pulse detection, four channels (two channels) | 550 (300) | 500 (300) | 0 | 0 |
| Platform clip monitor, in every image (`Own_images_organisation_plan.md`, Section 4) | 950 | 750 | 0 | 0 |

A design-B channel counts, raw: the correction with its product and subtractor (24 LUTs, 1 DSP), the two running
sums, the moving sum and the trapezoid (4 × 32 LUTs), the second boxcar of Eq. (18) (28 LUTs), two delays of
1024 × 32 bit (2 BRAM36) and their addresses (20 LUTs), the fast filter (120 LUTs), the flat-top timing and the
pile-up inspector (48 LUTs each), the baseline restorer (72), the gain trim and bin selection (38 LUTs, 1 DSP), the
histogram engine (94) and its memory (4 BRAM36), the three timers (192), the list-mode record with a 512 × 64-bit
FIFO (64 LUTs, 1 BRAM36) and the registers (150): 1,026 LUTs, times 1.5, 1,550. MCPHA's chain is larger because its
CIC carries 94-bit registers in 12 stages (1,128 LUTs raw).

**The design points** (Figure 30), on the dedicated image's infrastructure of 18,818 LUTs and 31 BRAM36 or on the scope
part of 29,382 LUTs and 45 BRAM36 (DDC plan Section 6, `dhr_budget.py`), with the verdicts of the other plans (fits
below 80 %, tight to 85 %, over above):

| Design point | LUTs | FFs | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| M1: four channels of design B, 4096 channels each, list mode, pulse snapshot, pulser and DAC stage | 27,868 (60 %) | 32,803 (36 %) | 13 (8 %) | 67 (71 %) | fits |
| M2: the same with 16,384 channels | 27,868 (60 %) | 32,803 (36 %) | 13 (8 %) | 115 (121 %) | over |
| M3: two channels with 16,384 channels | 24,768 (54 %) | 29,803 (32 %) | 9 (6 %) | 77 (81 %) | tight |
| M4: two channels of design B beside the scope part | 33,782 (73 %) | 39,190 (42 %) | 14 (9 %) | 61 (64 %) | fits |
| M5: four channels in list mode with the time tagger | 32,718 (71 %) | 39,203 (42 %) | 12 (8 %) | 71.5 (75 %) | fits |
| A1: MCPHA's chain on four channels, 4096 channels each | 30,818 (67 %) | 38,703 (42 %) | 20 (12 %) | 50 (53 %) | fits |

![Figure 30](figures/mca_budget.png)

*Figure 30. Shares of the XC7Z015 for the design points of Section 7, counted item by item
(`scripts_archive/mca_budget.py`, nothing synthesised); the dashed lines mark 80 % (tight) and 85 % (over the limit).
Large histograms in block RAM are what does not fit; list mode moves them to the host. Script:
`scripts_archive/mca_budget.py`.*

Four channels with 4096-channel histograms in block RAM fit (M1). Histograms of 16,384 channels do not fit on four
channels (M2, Figure 31) and are tight on two (M3); the spectra a germanium detector needs come from list mode
instead. An MCA of two channels also fits beside the full scope part (M4, Figure 32), so the scope keeps its triggers
and display while it counts. With the time tagger of the tagging plan, energy and arrival time share one clock (M5,
Figure 33), which is what coincidence measurements need. MCPHA's chain fits as well (A1); per channel it takes more
LUTs than design B (2,600 against 1,550) and fewer block RAMs (4 against 7), since it has no delay memories.
The design points count the pulse snapshot P3 alone. Streaming it with a second buffer (V2) adds 150 LUTs and one
BRAM36, which puts M1 at 60.6 % of the LUTs and 71.6 % of the block RAM and M5 at 71.1 % and 76.3 %; the FPGA's hit
map (V3) fits only with the histograms in list mode, where M1 with V2 and V3 takes 61.5 % and 71.6 % (Section 6).
The clipped-pulse detection counts, raw, the lanes' OR by channel mode (16 LUTs) and per channel a 16-bit window timer
with its reload and test (36 LUTs), the span register, the histogram gate and flag (8) and a 32-bit counter, with a
read-back of the counters: 352 LUTs for four channels, 550 with the allowance. With it and the platform's clip
monitor, which every image carries, M1 comes to 63.6 % of the LUTs, M3 to 56.3 %, M4 to 75.8 %, M5 to 74.1 % and A1
to 70.0 %. No verdict changes, and M2 stays over on block RAM (`scripts_archive/clip_monitor_budget.py`).

![Figure 31](figures/flow/mca_m2.png)

*Figure 31. Histograms of 16,384 channels in block RAM (Section 7): 16 BRAM36 each by Eq. (21) take four channels to
121 % of the block RAM and two to 81 %. List mode gives histograms of any size on the host instead. Script:
`scripts_archive/flow_mca.py`.*

![Figure 32](figures/flow/mca_m4.png)

*Figure 32. Design point M4 (Section 7): two design-B channels beside the full scope part, which keeps its triggers,
record and read path; the MCA's records leave through the formatter and the same PCIe DMA. It fits at 73 % of the
LUTs, counted on the scope part's figures. Script: `scripts_archive/flow_mca.py`.*

![Figure 33](figures/flow/mca_m5.png)

*Figure 33. Design point M5 (Section 7): four design-B channels in list mode beside the time tagger of
`Time_tagging_implementation_plan.md`, both writing into the formatter and the PCIe DMA, so that each pulse's energy
and arrival time stand on one clock and coincidences are found in software. It fits at 75 % of the block RAM. Script:
`scripts_archive/flow_mca.py`.*

## 8. Step 0: an MCA in software on the stock FPGA's frames

Why it matters: the open questions of Sections 2 and 3, the noise's spectrum and the converter's behaviour on real
pulses, can be measured before any gateware exists, and the result is a usable MCA at low rates.

**The method.** The stock FPGA records hardware frames at the full rate, each stamped on the free-running 0.8 ns
counter (main note Section 2.3, item 7; the yottabyte fork's segments work on a unit). An edge trigger on the pulses,
frames of 16,000 samples (12.8 µs at 1.25 GSa/s), the stock limit of 7,680 frames per acquisition (yottabyte
`docs/fork/specs/03-segmented-timestamps.md`, Section 1.5), and OOS reading them at 280–340 MB/s give one waveform per
pulse; a computer, or the RK3399, applies Eqs. (12) and (13) to each and builds the histogram (Figure 34). The stamps
give the live time: a trigger fires on the first pulse after the frame and the re-arm, so the gaps from each frame's
end to the next trigger are live. Rigol rates the stock firmware at up to 1,000,000 waveforms/s and 500,000 frames
(data sheet, p. 6); what OOS reaches is not reported.

![Figure 34](figures/flow/mca_step0.png)

*Figure 34. Step 0 (Section 8): the detector's preamplifier into CH1 through a 50 Ω feed-through, the stock FPGA's
edge trigger and hardware frames with 0.8 ns stamps, OOS reading the frames, and a computer that shapes each frame
with Eqs. (12) and (13), builds the histogram and takes the live time from the stamps. Untested; the re-arm time of
the frames is not known and a pulser measures it. Script: `scripts_archive/flow_mca.py`.*

**How many pulses it records.** With $F = M/S$ frames of $S$ samples per acquisition, $M = 7{,}680 \times 16{,}000$
samples, a re-arm time $t_\text{ra}$, a source rate $n$ that triggers each frame after a mean wait of $1/n$, the read
rate $\Gamma$ and the fixed cost $t_0$ of a read, an acquisition and its read take

$$
T_c = F\left(\frac{S}{f_s} + t_\text{ra} + \frac{1}{n}\right) + \frac{2SF}{\Gamma} + t_0 ,\qquad r = \frac{F}{T_c} , \tag{22}
$$

and $r$ pulses per second are recorded. With $t_\text{ra}$ = 1 µs (an assumption), $\Gamma$ = 300 MB/s and $t_0$ = 6 ms
(main note Section 3.6), frames of 16,000 samples record 892 pulses/s of a 1 k/s source (89 %), 4,520 of 10 k/s (45 %)
and 7,619 of 100 k/s, below the read limit of $\Gamma/(2S)$ = 9,375 frames/s; frames of 4,000 samples (3.2 µs, enough
for shaping of a few hundred nanoseconds) record 7,630 of 10 k/s and 24,353 of 100 k/s (Figure 35). A spectrum of a
million counts then takes 2–4 minutes at 10 k/s, and 17–19 minutes at 1 k/s.

![Figure 35](figures/mca_step0_rate.png)

*Figure 35. Pulses recorded against the source rate in Step 0, by Eq. (22): one channel at 1.25 GSa/s, 122.9 million
samples per acquisition, read at 300 MB/s plus 6 ms, for frames of 16,000 and 4,000 samples, with an assumed re-arm
time of 1 µs. Below about 1 k/s nearly every pulse is recorded; above, reading the frames limits the rate. Script:
`scripts_archive/mca_model.py`.*

**A pulser with the stock generator.** On an S model, a table holding one exponential pulse, or several of
different heights, uploaded through OOS's arbitrary-wave path (`docs/protocols/afg.md`, Section 16; host-tested only)
and played at a fixed period gives lines of known height into CH1 (Figure 36). Their width bounds the scope's own
electronic line width from above, with the generator's noise included, and the line width against the rise time shows
where $1/f$ noise sets in.

![Figure 36](figures/flow/mca_stock_pulser.png)

*Figure 36. The stock generator as a Step 0 pulser (Section 8): a computer writes a table with one or several
exponential pulses, OOS uploads it as an arbitrary wave, and the stock DDS plays it through the AD9744 and the output
chain into CH1. The pulses come at a fixed period, not as a Poisson train, and the generator's own noise is part of the
measured line. Script: `scripts_archive/flow_mca.py`.*

**The scope's own line without a pulser.** Records of the terminated input at the range to be used, taken at the full
rate, give the scope's contribution directly (Figure 37). Trapezoids with rise times from 0.1 to 30 µs run over the
records, their variances against $\tau_r$ follow Eq. (6), and a fit gives $S_w$ and the corner $f_c$; the spectrum of
the same records answers Eq. (7). This is the low-frequency measurement that the main note proposes for the lock-in
(Section 5.10), read through the MCA's filter. A record of $N$ samples holds about $N/((2+\rho)\,\tau_r f_s)$
independent trapezoids, so the variance is known to $\sqrt{2(2+\rho)\,\tau_r f_s/N}$: for $N$ = 25 million samples
(20 ms at 1.25 GSa/s) and $\tau_r$ = 10 µs, to 4.7 %, and the line width to 2.4 %.

![Figure 37](figures/flow/mca_noise_records.png)

*Figure 37. Measuring the scope's own line width without a pulser (Section 8): the input terminated with 50 Ω at the
range to be used, long records at the full rate from the stock FPGA, OOS transferring them, and a computer that runs
trapezoids of many rise times over the records and fits Eq. (6) to their variances, which gives the white density and
the $1/f$ corner. Script: `scripts_archive/flow_mca.py`.*

## 9. The work, in order, with a check for each step

**Step 0: a software MCA on the stock FPGA** (Section 8).
- *Check (a), the noise:* records of the terminated input at the ranges to be used, with and without the 20 MHz
  bandwidth limit (Figure 37); $\sigma_h$ against $\tau_r$ from 0.1 to 30 µs, fitted with Eq. (6), gives $S_w$ and the
  corner $f_c$. The white part should match Eq. (5), and the records' spectrum shows whether the noise spreads to
  $f_s/2$ (Eq. 7).
- *Check (b), the electronic line:* the stock-generator pulser (Figure 36) or a precision pulser into CH1 through a
  feed-through; the line width against $\tau_r$ from 0.1 to 10 µs against Figure 1 and check (a).
- *Check (c), linearity and channel widths:* pulses of slowly swept or random heights; the histogram should be smooth,
  and structure would show differential nonlinearity of the converter or the cores.
- *Check (d), a source:* a scintillator with a photomultiplier and a ¹³⁷Cs source, then a germanium detector if one is
  at hand, compared with the 4.8–5.4 % and 2.35–3.13 keV that the Red Pitaya reached (Section 1).
- *Check (e), live time:* two sources, or a source and a pulser at a known rate, at increasing rates; the
  live-time-corrected rates must stay constant.
- *Check (f), persistence and the host's deposits:* the frames of checks (b) and (d) deposited into OOS's phosphor
  map at the rates of Eq. (22) (V5, Figure 26), timing the deposit kernel's increments a second per A53 core under
  OOS's own load. That is the $r_s$ which decides whether V2 can show every pulse (Section 6).

**Step 1: the blocks in HDL, out of context.** The front with its second boxcar, the correction, the trapezoid, the
flat-top timing, the fast filter with its pile-up inspector and the histogram, simulated bit-exactly against Step 0's
software on the recorded frames, and synthesised alone; $b$ is set on recorded pulses from the tilt of the flat top.
*Check:* the counts against Section 7; if they exceed it by more than 30 %, the design points are recounted.

**Step 2: one channel in an image.** On the own-image platform, which waits for the maintainer's own image to become
public (`Own_images_organisation_plan.md`, Section 1), with the pulse snapshot, the autorange and list mode.
*Check:* the same spectra and line widths as Step 0 at low rates, and a constant line width up to the rates of
Eq. (14). The streamed snapshots arrive at $n/(1 + nW)$ a second by their sequence numbers, and the host deposits
all of them at 10 k/s. The snapshot shows the pulses of the stock scope's picture, and the autorange, started from the largest and
from the smallest range, settles in at most three passes on a range that leaves no clipped pulses and puts the peak
hold between 50 and 95 % of the range.

**Step 3: four channels, histograms and the pulser** (M1). *Check:* the pulser's Poisson train at known rates
reproduces Eq. (14)'s accepted rate and the live time. Pulser heights set above the range land in the clipped count
and not in the histogram, and at a high rate with long tails the clipped fraction rises with $n\tau_d$, as the tail
stack of Section 6 predicts.

**Step 4: with the time tagger** (M5), for coincidences.

## 10. Open questions

- Drift, and the noise of the other channels and units. The noise below 10 MHz is recorded on every range of a
  DHO914S's CH1 (main note Section 5.13): the hump near 10 kHz is fixed in volts at the input within each input
  path, absent on 1 to 50 mV/div and largest in dBFS on 100 mV/div, 500 mV/div and 5 V/div, and 1 mV/div follows
  the forum's corner near 0.57 MHz. Whether the other channels, which a forum user found quieter than CH1 at low
  frequencies, and other units match it, and how the offset drifts over seconds, are not measured (Step 0, check a).
- Whether the 20 MHz bandwidth limit lowers the noise per sample (Step 0, check a); on the DHO914S the floor spreads
  to $f_s/2$ on every range from 10 mV/div up (Eq. 7).
- Whether the converter's code structure shows in histograms (Step 0, check c).
- The re-arm time between hardware frames, and what OOS reaches in waveforms per second.
- Whether other units switch their input paths at the same ranges as the DHO914S, between 50 and 100 mV/div, 200 and
  500 mV/div, and 2 and 5 V/div (main note Section 5.13), which each unit's calibration record holds; up to 20 mV/div
  its input stage's noise stays at 21 to 27 nV/√Hz at 10 kHz.
- Whether the flat-top sample is timed from the fast filter's trigger or from a peak search, and how the baseline
  restorer weights recent pulses (Step 1).
- Where the input clips: whether the analog front end saturates before the ADC's end codes, which sets the clip
  monitor's thresholds and so what the MCA counts as clipped (`Own_images_organisation_plan.md`, Section 10).
- The rate $r_s$ at which OOS's deposit workers make scattered increments under its own load, which decides whether the
  streamed snapshots (V2) show every pulse with persistence or the FPGA's hit map (V3) is needed (Section 6; Step 0,
  check f).
- Whether OOS can set the gain in steps finer than 1, 2 and 5, which decides whether the autorange puts the largest
  pulse near 90 % of the range or anywhere from 36 % up (Section 6), and how long the front end takes to settle after
  a range or offset change.
- How much leakage noise a detector brings at long rise times, which decides whether the noise-weighted filter of
  Section 11 pays, and how many template fits a second the RK3399 manages on snippets.
- How fast the ranges of 10 to 50 mV/div recover from the 0.72 V that the prefilter's clamp lets through at a reset,
  and from 2 V without it; the input's noise from 1 kHz to 10 MHz on those ranges, which decides whether long peaking
  times need the prefilter board with gain (Section 12); how much current the detectors' preamplifiers can give at a
  reset; and the BAV199 clamp's conduction below 0.4 V, its capacitance against voltage and its recovery after a
  reset, which the vendor's model gives and its data sheet does not show.
- Whether an own image reaches the DHO900's logic-analyser pins, which would give the SCA mode its gate and count
  inputs (Section 13), and how fast the buffer of `AUX OUT` switches.

## 11. Pulse-shape methods on one channel at the full rate

Why it matters: the converter's 1.25 GSa/s invites fitting every pulse with a template and reading the particle type
from the pulse's shape, as digital pulse processors such as XIA's Pixie-500 Express do on board. With one channel the
whole rate of the one-channel mode and most of the device are free for it, and where the computation runs decides
what it costs.

**What a template fit changes in the height.** A fit of a pulse to a template is a weighted sum of its samples,
$\hat a = \mathbf w^\mathsf{T}\mathbf x$. For a template $\mathbf s$ in noise of covariance $\mathbf C$ the
least-squares weights and the estimate's variance are

$$
\mathbf w = \frac{\mathbf C^{-1}\mathbf s}{\mathbf s^\mathsf{T}\mathbf C^{-1}\mathbf s} ,\qquad
\sigma_{\hat a}^{2} = \frac{1}{\mathbf s^\mathsf{T}\mathbf C^{-1}\mathbf s} . \tag{23}
$$

For the step into which Eq. (12) turns a preamplifier pulse, white noise, $\mathbf C = \sigma_v^{2}\mathbf I$, and
$L$ samples on either side of the step, with the baseline as a second unknown, the weights are $-1/L$ before the step
and $+1/L$ after it: the trapezoid of Eq. (13), with $\sigma_{\hat a}^{2} = 2\sigma_v^{2}/L$
(`scripts_archive/mca_shape_methods.py` finds the two weight vectors equal to within $10^{-12}$). A template fit of a
preamplifier pulse therefore reproduces design B, and the converter's rate is already counted in the 10 dB of
Section 3.

**Taking the height more directly.** Every way of reading a height from the samples is such a weighted sum, so the
trapezoid is not a stage added to a direct reading. Its value at the flat top, the mean of the restored step over one
window less its mean over an earlier one, is the direct reading: two running sums, integrals of the kind that a gated
integrator forms. The gateware reads it once per pulse, at the flat top that the fast channel finds; evaluated at
every sample it traces the trapezoid, which also feeds the baseline restorer and the pile-up inspector. The more
direct readings that come to mind are other weights, compared here for white noise at the preamplifier's output,
sampled at 156.25 MSa/s behind a high-pass of 3.2 µs, against a trapezoid of 1 µs rise and 0.25 µs flat top
(`scripts_archive/mca_direct_estimators.py`). The footprint is the span of arrival times over which a second X-ray
moves the result by more than 1 % of its own height. The peak sample of the high-passed pulse, less 1 µs of baseline,
carries one sample's noise, 8.9 times the trapezoid's in rms if that noise is white to the Nyquist frequency of
78 MHz, and 3.2 times for a noise bandwidth of 10 MHz. A gated integral of the high-passed pulse, as a
charge-to-digital converter takes it, with a 1 µs gate and 1 µs of baseline, carries 1.15 times as much but has a
footprint of 12.9 µs, because the high-pass's tail of an earlier X-ray still moves it; a trapezoid as long carries
2.7 times less. A semi-Gaussian CR-(RC)$^4$ shaper read at its peak, the classic analog chain, carries 1.21 times the
noise of a trapezoid with the same footprint at every peaking time tried, 1 to 4 µs. A gated integral is the right
reading for a scintillator's current pulse, whose integral is its charge, as the next paragraph shows, not for a
preamplifier's step.

**Noise that is not white.** Eq. (23) departs from the trapezoid only for noise that is not white, and for the
scope's own $1/f$ noise only a little. A $1/f$ component, the form of Eq. (6), sits in the band that the trapezoid
itself measures: its two windows lie a rise time apart, and $1/f$ noise changes on every time scale, so the
difference of the two means keeps the term $c\,f_c S_w$ of Eq. (6) whatever the rise time. Shorter shaping does not
escape it: the trapezoid's band moves up as $1/\tau_r$ but keeps its width in octaves, and $1/f$ noise carries the
same power, $S_w f_c \ln 2$, in every octave, so the band collects the same $1/f$ power at any rise time, while the
white power that it collects grows as $1/\tau_r$. The $1/f$ share therefore falls with the rise time and the total
rises. For the input stage measured on 1 mV/div (Section 3), the $1/f$ part stays at $\sqrt{c\,f_c S_w}$ = 4.35 µV
rms, while the white part is 6.32 µV at a rise time of 0.25 µs and 0.62 µV at 25.6 µs, so that the $1/f$ part is 32 %
of the variance at 0.25 µs and 98 % at 25.6 µs (`scripts_archive/mca_prefilter_noise.py`). Without a flat top the
trapezoid is the two-sample difference of the Allan variance, and the term is the flicker floor that an Allan
deviation shows at every averaging time ($c(0) = 4\ln 2$, Section 3). A baseline correction cannot take it out,
because the trapezoid already is one, a baseline taken just before the step and subtracted from the level after it.
Offsets and drifts slower than the windows do cancel, which is the part that a baseline correction removes. Weights
fitted to the full covariance lower the variance by only 0.3 % at $f_c\tau_r = 0.1$, 1.6 % at 0.3 and 5.6 % at 1,
against the trapezoid on the same samples, and a baseline window three times longer helps less the stronger the $1/f$
part: a factor of 1.44 in variance with nearly white noise, 1.23 at $f_c\tau_r = 1$
(`scripts_archive/mca_flicker_weights.py`, which also reproduces $c(0.25) = 3.32$ and the discrete trapezoid's
variance of Eq. (6) to $10^{-5}$). Whether the scope's $1/f$ noise matters is therefore a question of its corner
alone, which Step 0 measures (Section 8): with a corner of 10 kHz it adds 3.3 % to the digitizer's variance at a rise
time of 1 µs and 33 % at 10 µs, on a digitizer share that is itself small against a detector's line (Section 3). At
the rise times of tens of microseconds that Si-PIN and CdTe detectors use, the $1/f$ term is nearly all of the
scope's share, and a prefilter's high-pass multiplies it (Section 12). Where the weights do change is the detector's
parallel noise, a leakage current that the charge-sensitive preamplifier integrates into a random walk. The
least-squares filter is then the cusp, which at the triangle's best rise time narrows the electronic line by 7.5 %,
or by 4.2 % within the triangle's own span; the same script reproduces the textbook ratio $2/\sqrt3$ of the two
variances. That bounds what the noise-weighted filter below can win, and it is the reason why XRF processors such as
the PX5 offer a cusp (Section 12).

**Current pulses.** For a scintillator's current pulse $h\,e^{-t/\tau_s}$, Eq. (23) with the pulse as its own
template is the matched filter, whose variance against a gate of $5\tau_s$ is lower by 2.53 on the sampled pulse
(`scripts_archive/mca_shape_methods.py`), so the electronic noise is $\sqrt{2.53} = 1.59$ times lower. That noise is
0.19 % of the area against several per cent of photon statistics (Section 3, "What the pulses are assumed to be"),
and the line does not change.

**What the rate does buy.** Section 3 ("Where the DHO's sampling rate helps") found that for the heights the rate
gives nothing beyond its 10 dB of density, except the flat top's margin and the pile-up that a fast filter on the raw
samples resolves from about 4 ns. The shape and the timing of each pulse give three more uses, which the Red Pitaya's
125 MSa/s behind a 50 MHz input resolves poorly:

- *Pulse-shape discrimination.* Neutrons and gammas in organic scintillators, alphas in LaBr₃, or alphas and betas in
  a liquid scintillator differ in the share of light in the slow tail, read as the ratio of a tail sum to a total sum
  or by which of two templates fits better. For a peak at half the range whose tail averages 5 % of the peak over
  100 ns, 125 samples, the tail sum's electronic spread is
  $\sigma_v\sqrt{125}/(125 \times 0.05 \times 0.5\,V_\text{FS}) = 0.40$ % with a noiseless baseline, against
  $1/\sqrt{300} = 5.8$ % of photon statistics with 300 photoelectrons in the tail, and 4.0 % against 18.3 % at a
  tenth of that height; the baseline's own noise adds to this (Eq. (24)). The analog bandwidth, 70–250 MHz by model
  (main note Section 5.8), matters more: 250 MHz keeps the prompt peak, 70 MHz smears it.
- *Timing.* Interpolated crossings reach 1.5–1.8 ps rms of electronic jitter on fast edges (tagging plan Section 3,
  Eqs. 5–6), and the cores' timing skew is at most 5.5 ps, the value that their −55.2 dBc spur at 50 MHz (main note
  Section 5.10) implies if it is all timing. The time then rests on the detector; a template's time derivative gives
  it from a fit as well.
- *Germanium pulse shapes.* The drift time and the ratio of the current's maximum to the height correct charge
  trapping in large crystals and reject events that deposit energy at several sites.

**Charge comparison as on the Pixie-500 Express.** XIA's manual extension for the module's pulse-shape analysis
("Pixie-500 Express Manual Extension: Pulse Shape Analysis Functions", XIA LLC, V3.21, September 2014, seven pages)
describes a digital charge comparison (its Section 3 and Figure 1). The first 8 samples of each recorded waveform
give a baseline $B$, the largest sample $M$ gives the amplitude $A = M - B$, and two sums QDC0 and QDC1, over $L_0$
and $L_1$ samples that start $S_0$ and $S_1$ samples after the trigger $T$, are corrected by $B$ scaled to their
lengths; their ratio $R$ = QDC1/QDC0 tells the pulse types apart. The time stamp and an energy $E$ from a trapezoidal
filter go into the same list-mode record (its Table 1, words 10–15 of the channel header). The FPGA forms $B$, $M$
and the raw sums, and the module's DSP subtracts, scales and divides (its Section 5). The lengths must lie between 4
and 120 samples in multiples of 4, each sum must end within 380 samples, $S_1 - S_0$ must be a multiple of 4 and QDC1
must end last; the defaults are $L_0$ = 8, $L_1$ = 40, $S_0$ = 0 and $S_1$ = 16 samples with a threshold of 40 (its
Section 3.1 and Figure 2), and an option, "compensate for 4-sample coarseness", finds the rising edge more finely
than that grid. At the module's 500 MSa/s (its User's Manual V3.30, December 2014, Section 1, p. 3: 14-bit ADCs at
500 MSPS) one sample is 2 ns, and the engine takes the gates over by their times, not their sample counts:

| Parameter | Pixie-500 Express default (limits) | On the DHO at 1.25 GSa/s |
|---|---|---|
| Baseline $B$ | first 8 samples, 16 ns | 20 samples, or any length before the pulse within the ring's 3.28 µs |
| QDC0 length $L_0$ | 8 samples, 16 ns (4 to 120, multiples of 4) | 20 samples, any length |
| QDC0 delay $S_0$ | 0 (sum ends within 380 samples) | 0, or negative: the gate may start before the trigger |
| QDC1 length $L_1$ | 40 samples, 80 ns | 100 samples |
| QDC1 delay $S_1$ | 16 samples, 32 ns ($S_1 - S_0$ a multiple of 4) | 40 samples |
| Reach of the sums | 380 samples, 760 ns | 950 samples, within the ring's 4,096 |
| Steps of the lengths and of $S_1 - S_0$ | 4 samples, 8 ns | 1 sample, 0.8 ns |

Three things differ on the DHO. The gates take any length and position on the 0.8 ns grid, and each window starts at
the pulse's own sample, since the engine aligns it at any of the eight samples of a clock, where the Pixie's sums
step in four samples. Gates may begin before the trigger, since the ring keeps 3.28 µs of history, so a total gate
can hold the whole rise. And the baseline can be long. For white noise a sum over $L$ samples, corrected by a
baseline of $N_B$ samples scaled to $L$, has the variance

$$
\sigma_Q^{2} = \sigma_v^{2}\,L\left(1 + \frac{L}{N_B}\right) , \tag{24}
$$

so the Pixie's default, a baseline of 8 samples under a tail sum of 40, gives the baseline five sixths of the
variance, $1 + 40/8 = 6$ times the sum's own, on the module as on the DHO with the same times, 20 and 100 samples. A
baseline of 256 samples makes the factor $1 + 100/256 = 1.39$ and the tail sum's electronic spread
$\sqrt{6/1.39} = 2.1$ times smaller. That matters near the threshold, where the tail holds few photoelectrons: the
4.0 % of the discrimination example above becomes $4.0\ \% \times \sqrt{1 + 125/256} = 4.9$ % with a baseline of 256
samples, against 18.3 % of photon statistics, but $4.0\ \% \times \sqrt{1 + 125/20} = 10.8$ % with 20. A long
baseline window holds the tail of an earlier pulse more often; the pile-up inspector flags such pulses, or the
baseline restorer's running mean (Section 6) takes the place of $B$. $R$ and any other ratio of the numbers, and the
two-dimensional histogram of $R$ against $E$ that the Pixie Viewer builds with 256 × 256 bins (manual extension,
Section 4), are a few operations per pulse on the host.

**The module against the scope.** The Pixie-500 Express digitizes at 500 MSa/s with 14 bits and de-serializes each
channel into four samples per 125 MHz clock for its FPGA (User's Manual V3.30, Sections 1 and 5.2, pp. 3 and 30); its
manual gives neither its noise nor its analog bandwidth. On paper it has two bits more than the DHO's converter,
whose noise holds it to about 8 effective bits (Section 2), and the DHO samples 2.5 times faster on one channel.
Three published results say which matters more for pulse-shape discrimination. On EJ-301 between 455 and 555 keVee, a
CAEN DT5751 (1 GS/s, 10 bit) reached a figure of merit of 2.50, a DT5725 (250 MS/s, 14 bit) 2.17 and a Red Pitaya
1.91 (C. L. Fontana et al., JINST 15 (2020) P06020, Table 2). On the Pixie-500 Express itself, triggering on every
sample instead of every fourth raised the figure of merit for EJ-309 from 0.38 to 0.65, and a trigger two or three
samples late lowered it again, which XIA attributes to the first few samples of the rising edge (S. J. Asztalos, W.
Hennig and W. K. Warburton, NIM A 806 (2016) 132, doi:10.1016/j.nima.2015.08.023, XIA's manuscript pp. 7–8 and
Figure 6); its best offline setting was $L_0/L_1/S_0/S_1$ = 8/40/0/16 with 1.14, and stilbene's alpha/gamma
separation reached 1.39 with 12/64/0/32 (pp. 8–9). Where the gates sit on the rising edge matters, and the DHO places
them on a 0.8 ns grid against the module's 2 ns. And for alpha/gamma discrimination in LaBr₃ a least-squares weight
vector over the samples reached 1.43 against 1.08 for the best charge comparison, and with an oscilloscope of 7.5
effective bits at 100 MSa/s 1.01 against 0.73 (J. Wen et al., JINST 15 (2020) P02004, Section 5.1, p. 14). Such a
weight vector is what the engine below applies, so on the DHO the discriminator need not be two gates at all; the
module's two more bits count only at the bottom of the range, where the example above shows electronic noise
competing with photon statistics.

**What the classic modules measured.** Two families of analog modules did pulse-shape discrimination. Charge
comparison integrated a total and a tail gate in two charge-to-digital converters: for BC501A, gates of 150 ns with
the tail gate delayed by 16 ns were optimal (P. Černý et al., NIM A 527 (2004) 512, arXiv:nucl-ex/0311022,
Section 2.3), and the same structure, with fast and slow gates, separates particles in CsI(Tl) and the two layers of
a phoswich. Each is one to three of the engine's vectors below, and gates of microseconds use its long vectors. The
other family measured a time. The Canberra 2160 stops a time-to-amplitude converter, started by a constant-fraction
trigger, at the zero crossing of the shaped pulse, and the Ortec 552, behind a delay-line amplifier, measures the
10–90 % rise time of the integrated light, about 130 ns for neutrons and 10 ns for gammas in NE-213 by Ortec's
estimate (Ortec, "Neutron-gamma discrimination with stilbene and liquid scintillators", p. 1). With a 2″ × 2″ BC501
the Canberra 2160A reached figures of merit of 1.19, 1.30, 1.45 and 1.65 at 50, 100, 300 and 600 keVee (R.
Aryaeinejad, J. K. Hartwell and D. F. Spencer, IEEE NSS 2005, doi:10.1109/NSSMIC.2005.1596302, Table II), and the
digital form of the integrated rise time did better than charge comparison and an analog unit on a BC-501 above about
100 keVee (P.-A. Söderström, J. Nyberg and R. Wolters, NIM A 594 (2008) 79, arXiv:0805.0692, Figure 12). A time is
not a dot product, so the rise time is a design of its own below.

**A template filter at every sample (rejected).** A filter of $L$ taps needs one DSP48E1 per tap and output, and the
one-channel mode delivers eight samples per clock, so $K$ templates take

$$
N_\text{DSP} = 8LK , \tag{25}
$$

128 slices for one template of 16 taps, 12.8 ns, against the device's 160, and 16,384 for four templates of 512 taps
(Figure 38). Behind the boxcar one slice per tap suffices, but on the 6.4 ns grid, where the height is design B's
again.

![Figure 38](figures/flow/mca_shape_fir.png)

*Figure 38. A template filter at every sample (Section 11), rejected: at the full rate each tap needs a DSP48E1 for each of the eight outputs of a clock (Eq. 25), so the device's 160 slices hold one template of 16 taps, 12.8 ns, and four templates of 512 taps would take 16,384; behind the boxcar a slice per tap suffices, on a 6.4 ns grid where the height is design B's. Script: `scripts_archive/flow_mca.py`.*

**Snippets to the host (limited).** The FPGA sends each pulse's raw samples with its tag, as the tagger's snippets do
for previews (tagging plan Section 5), and OOS fits them (Figure 39). With 16-bit samples and an 8-byte tag the link
carries

$$
\Gamma = (2L + 8)\ \text{B} \times n = 520\ \text{B} \times 10^{5}\ \text{s}^{-1} = 52\ \text{MB/s} \tag{26}
$$

for $L$ = 256 samples at $10^{5}$ pulses a second, and the host does $KLn = 1.0\times10^{8}$ multiply-adds a second
for $K$ = 4 templates; at $10^{6}$ pulses a second it is 520 MB/s and $10^{9}$ multiply-adds. The RK3399 is specified
for 2.5 GT/s only, which Linux commit 84d08ff902f1 enforces, and since OOS pull request #793 was merged on 3 December
2026 OOS's device tree for the DHO requests that speed while it still configures four lanes. The FPGA's PCIe endpoint
in the stock image advertises at most two lanes, so under OOS the stock image's link trains 2.5 GT/s on two lanes;
with OOS's earlier request it trained 5.0 GT/s on two (the OOS maintainer's cold-boot readings on a DHO924S in that
pull request, 2 December 2026). With 8b/10b coding, 2.5 GT/s is $2.5\ \text{GT/s} \times 8/10 / 8 = 250$ MB/s per
lane before the packets' headers and framing, so two lanes carry at most 500 MB/s, less than the 520 MB/s even before
that overhead, and four lanes at most 1000 MB/s. The rates measured so far were all at 5.0 GT/s: the maintainer's own
test images streamed up to 575 MiB/s, $575 \times 1.048576 = 602.9$ MB/s, to the RK3399 on two lanes, and 752 MiB/s,
788.5 MB/s, when they trained all four lanes that the board wires; from there the limit seemed to lie on the RK3399's
side (EEVblog OOS thread, post msg6412633, 25 November 2026). Snippets at $10^{6}$ pulses a second therefore need an
own image whose endpoint trains all four lanes, which the root port's four-lane configuration allows; at 2.5 GT/s
they would use $520/1000 = 52$ % of that link's raw rate, a throughput not yet measured at that speed. Our own OOS
fork will try 5 GT/s again, with the device tree requesting it and commit 84d08ff902f1 reverted where the kernel
carries it, and will run a soak test before that speed carries any measurement; if the trial passes, two lanes at 5
GT/s, on which the maintainer's test images streamed 602.9 MB/s, would also carry the snippets, at $520/602.9 = 86$ %
of that measured rate. At $10^{5}$ pulses a second the 52 MB/s fit the stock two lanes. Ethernet carries 11.7 MB/s,
measured over SSH on the scope's 100 Mbit link (EEVblog post msg6405947). This is the most flexible place, and the
right one for learning templates, for rare events and for Step 0, but at high rates it moves 32.5 times the data of
the next design and keeps a host core busy. XIA gives the same reason for computing its pulse-shape values on the
Pixie-500 Express itself: only a few values per pulse leave the module instead of full waveforms (manual extension,
Section 1).

![Figure 39](figures/flow/mca_shape_snip.png)

*Figure 39. Snippets to the host (Section 11), limited: the fast filter marks each pulse, its raw samples and tag go through the stream formatter and the PCIe DMA, and OOS fits amplitude, time, shape and pile-up in software. A 256-sample snippet is 520 B, 52 MB/s at $10^{5}$ pulses a second (Eq. 26), with $10^{8}$ multiply-adds a second on the host for four templates; the route suits learning templates, rare events and Step 0. Script: `scripts_archive/flow_mca.py`.*

**A triggered dot-product engine (chosen).** A ring buffer holds the last 512 clocks of raw samples, 3.28 µs in
1.5 BRAM36. When the fast filter finds a pulse, its start enters a queue, and the engine reads the window from the
ring, eight samples per clock aligned to the start, and forms $K$ dot products with weight vectors that OOS loads,
each in a cascade of eight DSP48E1 that sums a clock's products, with a 48-bit accumulator over the window
(Figure 40). A window of $L$ samples takes

$$
t_\text{p} = \frac{L/8 + 4}{f_\text{clk}} = \frac{512/8 + 4}{156.25\ \text{MHz}} = 0.435\ \mu\text{s} , \tag{27}
$$

up to 2.30 million pulses a second at $L$ = 512 and 4.34 million at 256. With four vectors each pulse gets four
numbers and a sum of squares for the residual, in two more 64-bit words of its list-mode record: 16 B against the
520 B of a 256-sample snippet. For pulse-shape discrimination the vectors are the gates of the charge comparison
above, each with its baseline folded in as negative weights over samples before the pulse, so that every dot product
leaves the engine baseline-subtracted, or a discriminant vector fitted on pulses of known type, the least-squares
weights that beat the gates above; for energy and time they are a template and its time derivative, whose ratio gives
the time. A tracker of the window's largest sample adds the maximum $M$. Counted with the rules of Section 7, the
engine takes 1,900 LUTs, 1,050 flip-flops, 40 DSP48E1 and 1.5 BRAM36, and the maximum 350 LUTs more
(`scripts_archive/mca_shape_engine.py`); Eq. (25) would ask 16,384 slices for four vectors of 512 taps. Gates of ones
need no multipliers, but three of them summed in adder trees instead of the DSP cascades take 1,800 LUTs, only 5 %
less than the engine, and give up the templates and the folded baseline, so the engine is also the cheapest general
way to the gate sums. For piled-up pulses it projects the window on the template at each of the fast filter's pulse
times, and OOS solves the small linear system with the template's autocorrelation, so both heights come back without
a snippet. OOS learns the templates from snippets taken at a low rate and loads them as weights. The cores' residual
offsets, about 1.3 codes after mainline's correction (main note Section 5.8), add to each dot product a constant that
depends on where the window starts within the clock; OOS subtracts it from a table of eight values per vector,
measured on the baseline.

![Figure 40](figures/flow/mca_shape_engine.png)

*Figure 40. The triggered dot-product engine (Section 11), chosen: a ring buffer keeps the last 512 clocks of raw samples (3.28 µs, 1.5 BRAM36); the fast filter queues each pulse's start; the engine reads the window eight samples per clock and forms four dot products with weight vectors that OOS loads, gates with their baselines folded in or a template and its slope, in cascades of eight DSP48E1, with a sum of squares and the window's largest sample. Four numbers per pulse leave as two more 64-bit words of the list-mode record, and a 512-sample window takes 0.435 µs (Eq. 27). It takes 2,250 LUTs with the maximum, 40 DSP48E1 and 1.5 BRAM36. Script: `scripts_archive/flow_mca.py`.*

**The rise time of the integrated pulse (open).** The classic modules' quantity needs the running integral of the
pulse and the times at which it passes two fractions of its total, 10 and 90 % as the Ortec 552 uses them, or 0.8 to
0.9 as the optimum that Ortec's note quotes from Kuchnir and Lynch (p. 1). It fits behind the engine as a second pass
over the same window (Figure 41): the engine's first pass gives the total charge and the baseline, and the second
re-reads the window from the ring, subtracts the baseline, forms the running sum within each clock and across clocks,
and finds the first sample past each fraction of the total, latching the two sums around each crossing for OOS to
interpolate on the 0.8 ns grid. Counted with the rules of Section 7 it takes 1,500 LUTs, 1,050 flip-flops and
2 DSP48E1, no block RAM, and the two passes over a 512-sample window take 136 clocks, up to 1.15 million pulses a
second (`scripts_archive/mca_shape_engine.py`). It stays open because the engine's gates and fitted vectors already
discriminate; it earns its LUTs where a lab wants the classic modules' numbers, or where the rise time discriminates
better, as Söderström et al. found above 100 keVee.

![Figure 41](figures/flow/mca_shape_risetime.png)

*Figure 41. The rise time of the integrated pulse (Section 11), open: the engine's first pass gives the total charge and the baseline; a second pass re-reads the window from the ring, forms the running sum less the baseline, and finds the first samples past two fractions of the total, which OOS interpolates into a rise time to plot against energy, the quantity of the Ortec 552 and the classic zero-crossing modules. 1,500 LUTs and 2 DSP48E1; 1.15 million pulses a second at 512 samples. Script: `scripts_archive/flow_mca.py`.*

**A noise-weighted energy filter (open).** With the noise covariance measured on the baselines between pulses, with
the detector connected, Eq. (23) gives weights that the engine applies as one long vector of 4,096 taps, 3.28 µs, in
block RAM: 4 BRAM36 more and 516 clocks per pulse, 0.30 million pulses a second (Figure 42). By the paragraph on
noise that is not white, it pays only where the detector's leakage noise matters, by at most the 7.5 % of the
electronic line that the cusp gains, and hardly against the scope's own $1/f$ noise of the form of Eq. (6). The
density measured on the user's unit on 1 V/div (main note Section 5.13) has another form, rising below about 10 MHz
to a hump near 10 kHz, which a trapezoid does not filter optimally. On the DHO914S the ranges from 100 mV/div up
carry it and those up to 50 mV/div do not (main note Section 5.13); on ranges that carry it, the
weights of Eq. (23) from Step 0's records on those ranges are the filter for it, and what they gain over the
trapezoid stays open until then. The long rise times of XRF and germanium need it behind the second boxcar of
Eq. (18) rather than on the raw samples (Section 12).

![Figure 42](figures/flow/mca_shape_noise.png)

*Figure 42. A noise-weighted energy filter (Section 11), open: baselines recorded between pulses, with the detector connected, give the noise covariance, Eq. (23) the weights, and the engine applies them as one long vector of 4,096 taps in block RAM (4 BRAM36 more, 0.30 million pulses a second). It pays only where the detector's leakage noise matters, by at most the cusp's 7.5 % of the electronic line. Script: `scripts_archive/flow_mca.py`.*

**One channel.** The MCA of design point M1 reduced to one channel, with design B and a 4096-channel histogram, list
mode, the pulse snapshot, the pulser, the DAC stage, the clip monitor and the clipped-pulse logic, takes 24,368 LUTs
(52.7 %), 7 DSP48E1 (4.4 %) and 46 BRAM36 (48.4 %). With the engine and the maximum it comes to 26,618 LUTs (57.6 %),
47 DSP48E1 (29.4 %) and 47.5 BRAM36 (50.0 %), with the rise time as well to 28,118 LUTs (60.9 %) and 49 DSP48E1
(30.6 %), and with one of the engine's vectors made long for the noise-weighted filter to 51.5 BRAM36 (54.2 %); every
variant fits (`scripts_archive/mca_shape_engine.py`). The one-channel mode is what gives 1.25 GSa/s; in the
two-channel mode each channel has 625 MSa/s, and the engine's eight lanes then hold four samples of each.

**What it adds to the work.** Step 0 (Section 8) can already run all of this in software on the stock FPGA's frames:
the Pixie's charge comparison with its default gates and with longer baselines, the rise time of the integrated
pulse, templates averaged from clean pulses, the discrimination by gate sums, by fitted vectors and by templates, and
the number of fits a second that the RK3399 manages. Step 1 then simulates the engine bit-exactly against that
software and synthesises it alone, as for the other blocks (Section 9).

## 12. An XRF processor, with Amptek's PX5 and DP5 as the target

Why it matters: X-ray fluorescence (XRF) with silicon drift detectors (SDD), Si-PIN or CdTe diodes is the commonest
use of a digital pulse processor outside nuclear physics, and Amptek's PX5, with the DP5 inside it, is the reference
that the image should match: everything the DP5 family does in its gateware. Whether the scope can serve as such a
processor is decided at its input, more than by its noise or its gateware: straight into the scope, the converter
would see the absolute level of a reset preamplifier's stacked steps, which on a FAST SDD can be anywhere between
−0.05 and 2 V, so the window must be over 2 V wide to measure steps of 21 mV. A high-pass before the scope takes that
level away, and the steps alone then set the range.

**What the PX5 and the DP5 offer, against the MCA image.** The PX5 digitizes the preamplifier's output behind an
analog prefilter, shapes it in an FPGA with a fast channel for pulse selection beside the shaping, and supplies the
detector's bias and cooler (PX5 data sheet, block diagram on p. 4, filed as
`sources/datasheets/Amptek_PX5_DataSheet.pdf`). Inside it is the DP5, which Amptek also sells as a board, with the
PC5 board for the detector's supplies, and as the DP5-X; Amptek's FAST SDD, Si-PIN and CdTe detectors run on any of
them (their user manuals, p. 6). The table sets the family's specifications against what the plan already has:

| Function | PX5 and DP5 (Amptek) | DHO MCA image (this plan) |
|---|---|---|
| Converter | an AD9236 (board photograph, DP5 User Manual, p. 2), 12 bit at 20 or 80 MHz behind an analog prefilter (PX5 data sheet, p. 2) | 12 bit at 1.25 GSa/s on one channel, one sample per 6.4 ns behind the boxcar (Section 5) |
| Gain and range | ×0.75 to ×516, 1000 mV full scale at ×1 (PX5 data sheet, p. 2); the DP5's analog gains are switched in its prefilter (DP5 User Manual, p. 10) | 200 µV/div to 10 V/div, 8.74 divisions full scale (DHO900 data sheet, p. 7; main note Section 5.13), a digital gain trim (Section 6) |
| Peaking time and flat top | 0.05–25.6 µs at 80 MHz in steps from 25 ns, 0.8–102.4 µs at 20 MHz, flat tops from 12.5 ns (Programmer's Guide B3, p. 209); trapezoid or cusp | any multiple of 6.4 ns up to 6.6 µs, longer behind the second boxcar of Eq. (18) up to 105 µs; cusp open (Section 11) |
| Fast channel | 50–800 ns at 80 MHz (Programmer's Guide B3, p. 210); pulse pairs resolved from 120 ns (PX5 data sheet, p. 2), at a fast peaking time of 100 ns (dead-time paper below, Figure 3) | behind the boxcar at 6.4 ns, or on the raw samples at 0.8 ns (Section 3) |
| Pile-up | rejection over 1.05 peaking times; a secondary rejection by the rise of a four-clock average of the raw input (Programmer's Guide B3, p. 185) | the inspector over the span of Eq. (14); the rise from the raw fast filter (this section) |
| Baseline | asymmetric restoration with set slew rates, and a symmetric mode | baseline restorer (Section 6) |
| Rise-time discrimination | rejects a pulse whose slow peak exceeds its fast peak by a set ratio (Programmer's Guide B3, p. 190) | the same ratio from design B's height and the fast filter's peak, or the rise itself |
| Spectrum | 256 to 8192 channels of 24 bit | 4096 channels (16,384 in M3), 8192 in X1; list mode for any size (Section 6) |
| Presets, scaler, counters | time, counts, counts in a region or channel; MCS from 10 ms per channel | Section 13 |
| Logic I/O | 8 SCA outputs, 2 digital outputs, 2 digital inputs, LVCMOS 3.3 V | `AUX OUT`, and `AFG OUT` on the S models; inputs from the logic-analyser port (Section 13) |
| Viewing the pulses | DAC output of 0 to 1 V; oscilloscope traces on the computer | the pulse snapshot with persistence (Section 6), and the scope itself |
| Detector power | bias ±100 V to ±1.5 kV, cooler with feedback, ±8.5 V or ±5 V | none: an external supply |
| Links | USB 2.0 full speed, 10BASE-T Ethernet, RS-232 | 100 Mbit Ethernet, USB 2.0 (main note Section 5.7) |

The sources are the PX5 data sheet, Amptek's "Digital Products Programmer's Guide" Rev B3 (February 2020) and the DP5
User Manual (PDF of December 2016), all in `sources/datasheets/`. Nothing in the table needs more than the XC7Z015
offers; how each function maps onto the gateware follows below.

**The detectors, and the line the scope must not widen.** Amptek's three detector families use reset preamplifiers,
with steps of 0.8 to 3.6 mV per keV (their user manuals, p. 6 each). A reset preamplifier has no feedback resistor,
so each X-ray's step stays on its feedback capacitor and the next one stacks on top: the output climbs as a
staircase, at the count rate times the mean step plus the slope of the leakage current, through the reset range in
the table, until the preamplifier resets it. On the time scale of one pulse each X-ray is a clean step, rising in
less than 35 ns on the FAST SDD; over many steps the staircase is a ramp, a sawtooth with one tooth per reset, about
1 ms long at $10^{5}$ X-rays of 5.9 keV a second on a FAST SDD. A resistive-feedback preamplifier instead lets each
step decay with its own time constant, so its output stays near the baseline:

| Detector (Amptek) | Sensitivity | Polarity | Reset range | Rise time | Line | Input rate |
|---|---|---|---|---|---|---|
| FAST SDD, 25 mm² | 3.6 mV/keV | positive | −0.05 to 2 V | below 35 ns | 126 eV at 1 µs, 122–129 eV at 4 µs, 134 eV at 0.2 µs (5.9 keV) | above 1 Mcps |
| Si-PIN, 6–25 mm² | 1 mV/keV | negative | −5 to +5 V | not stated | 139–225 eV at 32 µs by area (5.9 keV) | above 50 kcps |
| CdTe, 25 mm² | 0.8 mV/keV | positive | −5 to +5 V | up to 300 ns | 1.2 keV at 122 keV, below 0.8 keV at 59.5 keV | about 50 kcps |

The narrowest line a silicon detector can give is the Fano limit, set by the statistics of the $E/\varepsilon$
electron–hole pairs that an X-ray of energy $E$ frees, $\varepsilon$ each, with the Fano factor $F$:

$$
\text{FWHM}_F = 2.355\sqrt{F\,\varepsilon\,E} = 2.355\sqrt{0.119 \times 3.749\ \text{eV} \times 5895\ \text{eV}} = 120.8\ \text{eV} \tag{28}
$$

at Mn Kα, with $F$ = 0.119 and $\varepsilon$ = 3.749 eV measured with a Skipper-CCD at 123 K (D. Rodrigues et al.,
"Absolute measurement of the Fano factor using a Skipper-CCD", arXiv:2004.11499v3, Table III), or 123.6 eV with $F$ =
0.128 and $\varepsilon$ = 3.650 eV measured at 185 K (I. V. Kotov, H. Neal and P. O'Connor, "Pair creation energy and
Fano factor of silicon measured at 185 K using ⁵⁵Fe X-rays", accepted manuscript BNL-205790-2018-JAAM, abstract). The
FAST SDD's 126 eV at 1 µs therefore holds 25 to 36 eV of electronic noise in quadrature. The scope's share follows
from Eq. (3), since its noise sits at a fixed level per full scale: with a sensitivity $S$ in mV/keV, a range of
$V_\text{div}$ and a rise time $\tau_r$,

$$
\text{FWHM}_\text{scope} = 1.05\times10^{-4}\,\frac{8.74\,V_\text{div}}{S}\,\sqrt{\frac{1\ \mu\text{s}}{\tau_r}} = 1.05\times10^{-4} \times \frac{437\ \text{mV}}{3.6\ \text{mV/keV}} = 12.7\ \text{eV} \tag{29}
$$

for the FAST SDD on 50 mV/div at 1 µs, with the white −50 dBFS per sample of Eq. (1). In quadrature with 126 eV that
is 0.5 % more. That is the white floor alone: the density measured on the user's unit on 1 V/div rises toward low
frequencies (main note Section 5.13), which the prefilter's pole-zero correction raises further, and the network's
table below gives the lines with it.

**Why the preamplifier cannot go straight in.** Straight into the scope, the converter sees the staircase's absolute
level, which on a FAST SDD can be anywhere between −0.05 and 2 V, so the window must be over 2 V wide to measure
steps of 21 mV, those of Mn Kα. The staircase does the processing no harm: a trapezoid answers a ramp of slope $s$
with the constant $s(\tau_r + \tau_f)$, which the baseline restorer removes, and the resets are locked out. It costs
range, and the range decides the share: the scope's noise is a fixed fraction of the full scale (Eq. 1), so by
Eq. (29) its share follows the energy that the full scale spans. The table gives the range that each way in needs
(`scripts_archive/mca_xrf_numbers.py`):

| Detector, way in | Range | Full scale | Scope's share at 1 µs | at 4 µs |
|---|---|---|---|---|
| FAST SDD, straight in | 500 mV/div | 1214 keV | 127 eV | 64 eV |
| FAST SDD, behind the prefilter | 50 mV/div | 121 keV | 12.7 eV | 6.4 eV |
| Si-PIN, straight in | 2 V/div | 17,480 keV | 1.8 keV | 0.9 keV |
| Si-PIN, behind the prefilter | 10 mV/div | 87 keV | 9.2 eV | 4.6 eV |
| CdTe, behind the prefilter | 50 mV/div | 546 keV | 57 eV | 29 eV |

Straight in, the FAST SDD's window of over 2 V needs 500 mV/div in the ranges' steps of 1, 2 and 5, a full scale of
1214 keV for X-rays below 40 keV, whose largest step, 0.14 V, uses 3 % of it, and the scope then adds as much as the
detector's whole line at 1 µs; a Si-PIN's or a CdTe's ±5 V cannot be used at all. Even a range set between the steps
of 1, 2 and 5, if the front end's gain allows it, would need 270 mV/div and leave 69 eV at 1 µs and 34 eV at 4 µs
(`scripts_archive/mca_prefilter_noise.py`). Behind a prefilter whose high-pass takes the staircase's level away, the
steps alone set the range, with the largest X-ray at half of it, as the DP5 places its largest steps at 1 V of its
converter's 0–2 V to leave room for pile-up (DP5 User Manual, Section 6.3, p. 14), and the white floor's share falls
below 1 % of every line. On the most sensitive range, 1 mV/div, measurements posted on the EEVblog forum give a white
floor of 3.2 nV/√Hz and a $1/f$ corner of 0.57 MHz, which Section 3 ("What has been measured on the most sensitive
range") derives and checks. On 50 mV/div the noise made after the range gain, 489 µV rms per sample by Eq. (1) or
19.5 nV/√Hz by Eq. (5), has 38 times the input stage's white density, and on 20 mV/div, at 7.8 nV/√Hz, 6 times. With
the input stage and its $1/f$ part added by Eq. (6), the FAST SDD's 12.7 eV at 1 µs becomes 13.2 eV on 50 mV/div, and
its 5.1 eV on 20 mV/div becomes 6.2 eV (`scripts_archive/mca_prefilter_noise.py`). On 1 V/div the user's measurement
shows the noise rising below about 10 MHz to a hump of about 17 µV/√Hz near 10 kHz (main note Section 5.13). The
DHO914S recorded on every range shows that this part is not made after the range gain: 10 to 50 mV/div carry no
hump, and their low-frequency noise is the input stage's $1/f$, 26 to 43 nV/√Hz at 10 kHz (main note Section 5.13).
The network's table below gives what the opposite would do here, an upper bound that the DHO914S does not reach.

**The DP5's converter against the scope's.** The DP5 digitizes with an AD9236BRUZ-80, a 12-bit converter for 80 MSPS:
the board photograph in the DP5 User Manual (p. 2; board DP5-Z01 Rev B0, dated 03/08 on its silkscreen) shows it
marked AD9236 BRUZ-80 and #0724, and the PX5 has the DP5's converter and FPGA (PX5 User Manual Rev B2, p. 8). It runs
at 80 MHz for the short peaking times, or at 20 MHz, the clock of the DP4 and the PX4 before it (the DP5 Product
Migration Guide Rev B4 (2009), pp. 5 and 23). The DP4 carries an AD9235BRU-20, the 20 MSPS grade of the same family,
and a Spartan-II XC2S150 marked 5C, the slower −5 speed grade in the commercial range of 0 to 85 °C junction
temperature (Xilinx DS001 v2.9, p. 5), with 3,888 logic cells and 48 kbit of block RAM (its Table 1, p. 2), as read
on a photograph of the DP4's board, which is not on file. The data sheets give the SNR at a −0.5 dBFS input: for the
AD9236, 70.9 dB typical at 2.4 MHz and 25 °C and 68.6 dB guaranteed over temperature (Rev. C, Table 2, p. 4); for the
AD9235-20, 70.8 dB typical and 70.0 dB guaranteed (Rev. D, Table 4, p. 5); both on the 2 V span that the DP5's 0–2 V
uses. Referred to a full-scale sine, as the plan's dBFS are (Eq. (1)), the AD9236's noise per sample is
$L_\text{FS} = -(70.9 + 0.5) = -71.4$ dBFS, 0.39 LSB rms, or 11.6 bits of noise alone. Its Figure 12 (p. 11) keeps
the SNR in dBFS flat from −30 to −0.5 dBFS, so the 0.5 dB carries over, and its input-referred noise of 0.28 LSB rms
(Table 1, p. 3) with the quantization's $1/\sqrt{12}$ LSB gives 71.1 dBFS, within 0.3 dB. Its Figure 14 keeps the SNR
within 0.4 dB from 1 to 80 MSPS, so the 20 MHz clock keeps the noise per sample and spreads it over a quarter of the
band. By Eq. (9) that is $-71.4 - 10\log_{10}(4\times10^{7}) = -147.4$ dBFS/Hz at 80 MHz and
$-71.4 - 10\log_{10}(10^{7}) = -141.4$ dBFS/Hz at 20 MHz, and the AD9235-20 gives −141.3 dBFS/Hz. The data sheets are
filed in `sources/datasheets/`.

By Eqs. (3) and (9) the line per full scale goes as $10^{L_d/20}$, so at equal use of the range two converters'
shares of the line stand in the ratio $10^{\Delta L_d/20}$. Against the DHO's −138.0 dBFS/Hz in the one-channel mode
that is $10^{-9.4/20} = 0.34$ for the DP5 at 80 MHz, 0.44 at its guaranteed minimum, 0.67 at 20 MHz and 0.68 for the
DP4, with the Red Pitaya's −141.9 dBFS/Hz at 0.64 (Figure 43). Per sample the DHO's channel is 21.4 dB noisier, 8.0
against 11.6 bits, and its 15.6 times faster sampling gives back $10\log_{10}(1250/80) = 11.9$ dB of that against
80 MHz and 18.0 dB against 20 MHz. The Red Pitaya's converter alone is quieter still. Red Pitaya names it as an
LTC2145-14 (the STEMlab 125-14 hardware page, filed in `sources/web_pages/`), whose data sheet gives 73.1 dBFS
typical at 5 MHz and 71.4 dBFS guaranteed at 70 MHz over temperature, at 125 MSa/s on the 2 V range (Rev. A, p. 5),
the value that its transition noise of 1.25 LSB rms of 14 bits gives with the quantization (p. 4). By Eq. (9) that is
$-73.1 - 10\log_{10}(6.25\times10^{7}) = -151.1$ dBFS/Hz, a line 0.22 times the DHO's and 0.66 times the DP5's at
80 MHz. The board measures 3.5 codes against the converter's 1.28, 8.7 dB more, or 9.2 dB by the 0.45 mV reading of
Section 3, so the Red Pitaya's input stage, not its converter, sets its −141.9 dBFS/Hz. The DP5 and the scope both
put the largest X-ray at half the range, so the table's shares scale by these ratios: the FAST SDD's 12.7 eV at 1 µs
on 50 mV/div would be 4.3 eV with the DP5's converter at 80 MHz, 0.06 % on the 126 eV line instead of 0.5 %, the
Si-PIN's 9.2 eV would be 3.1 eV and the CdTe's 57 eV 19 eV (`scripts_archive/mca_dp5_converter_noise.py`). Two things
flatter the DP5 here. The data sheets' figures are the converters' alone, and the DP5's prefilter, gain and offset
amplifiers add noise that Amptek does not state, while the DHO's −50 dBFS per sample is measured on the whole
channel, input stage included. And the ENOB of 11.5 bits that the AD9236's data sheet gives (Table 2, p. 4) counts
harmonic distortion too, which in a spectrometer bends the energy scale, a fixed error that a calibration with
several lines removes (Section 3), rather than widening the line. The dual AD9238, built on the AD9235's core (Rev.
D, p. 16), gives the same 70.3 to 70.4 dB at 20, 40 and 65 MSPS (Table 2, p. 5). The DP5's converter is thus 9.4 dB
quieter per hertz than the scope's channel, yet with the white floor the scope's share adds 0.5 % to the FAST SDD's
line at 1 µs and less to the others, so where the detector sets the line the better converter buys little. With the
density measured on 1 V/div, if its low-frequency part is made after the range gain, the scope's share behind the
prefilter at 1 µs is 59 eV on 50 mV/div, 10 % on the line (the network's table below), and that part, not the white
floor, sets what the scope adds; the data sheets give no low-frequency noise for the DP5's converter or the Red
Pitaya's to set beside it.

![Figure 43](figures/mca_dp5_converter.png)

*Figure 43. The noise density per full scale of the DHO in its three channel modes, the Red Pitaya as measured and its converter alone, and the converters of Amptek's DP4 and DP5 (Section 12), by Eq. (9), with the line each gives relative to the DHO's one-channel mode at equal use of the range on the top axis. The DHO and the Red Pitaya are measured (Section 3); the converters are the data sheets' typical SNR referred to full scale, with a bar to the minimum guaranteed over temperature (AD9236 Rev. C, Table 2, p. 4; AD9235 Rev. D, Table 4, p. 5; LTC2145-14 Rev. A, p. 5, whose minimum is given at 70 MHz); the noise of the DP4's and DP5's analog stages is not included. Script: `scripts_archive/mca_dp5_converter_figure.py`.*

**XR1, straight into an input, DC coupled (limited).** For a reset preamplifier, $b$ = 1 in Eq. (12): the steps need
no correction, but the range has to hold the staircase up to the reset level, since the offset, ±1 V up to 65 mV/div
and ±8 V up to 270 mV/div (DHO900 data sheet, p. 7), sets a level and cannot follow a ramp (Figure 44). It suits
resistive-feedback preamplifiers, whose tails the correction of Eq. (12) removes as for germanium (Section 4), at the
range that the autorange of Section 6 picks.

![Figure 44](figures/flow/mca_xrf_direct.png)

*Figure 44. XR1, the preamplifier straight into an input, DC coupled, limited (Section 12): the converter sees the staircase's absolute level, anywhere between −0.05 and 2 V on a FAST SDD, which the offset cannot follow, so the window must be over 2 V wide for steps of 21 mV, 500 mV/div, where the scope's share equals the detector's line at 1 µs. Right for resistive-feedback preamplifiers. Script: `scripts_archive/flow_mca.py`.*

**XR2, through the input's AC coupling (rejected).** The coupling is slow against the ramp. At $10^{5}$ X-rays of
5.9 keV a second a FAST SDD's ramp climbs
$s = 10^{5}\ \text{s}^{-1} \times 5.9\ \text{keV} \times 3.6\ \text{mV/keV} = 2.1$ kV/s and resets after
$T = 2.05\ \text{V}/s = 0.97$ ms, while a coupling corner of 10 Hz has a time constant of 16 ms. A high-pass that
slow removes only the sawtooth's mean: its exact periodic output runs from −1.04 V after each reset to +1.01 V before
the next, the whole 2.05 V, so the range must hold as much as in XR1 (`scripts_archive/mca_prefilter_noise.py`). A
high-pass takes the ramp away only with a time constant short against $T$, and then leaves the offset $s\tau$ of
Eq. (30) below; holding that under 0.5 V takes a time constant below 0.24 ms, a corner above 680 Hz. The DHO900 data
sheet does not specify its coupling's corner (it lists DC, AC and GND coupling only, p. 7); the fast high-pass is
XR3's (Figure 45).

![Figure 45](figures/flow/mca_xrf_ac.png)

*Figure 45. XR2, through the input's AC coupling, rejected (Section 12): a coupling corner of hertz is slow against the reset interval of about a millisecond, so it removes only the sawtooth's mean, and the range must still hold the whole 2 V swing, as in XR1. Script: `scripts_archive/flow_mca.py`.*

**XR3, behind a prefilter as in the DP5 (chosen).** The DP5's own front end shows what such a board needs (DP5 User
Manual, Section 5.1, p. 10): an ADA4841 as a unity-gain buffer for the preamplifier's output, a high-pass of C69 =
6.8 nF into R23 + R26 = 360 + 110 Ω that removes the preamplifier's offset, and an AD829 gain stage with switched
gains, 16 on the DP5, for an input range of ±4.5 V; board revision D adds a pole-zero network across the capacitor
for resistive-feedback preamplifiers. Its high-pass turns a step $h$ and a ramp of slope $s$ into

$$
v(t) = h\,e^{-t/\tau_d} ,\qquad v_\text{ramp} = s\,\tau_d ,\qquad \tau_d = 6.8\ \text{nF} \times 470\ \Omega = 3.2\ \mu\text{s} , \tag{30}
$$

a pulse that the correction of Eq. (12), with $b = e^{-1/(\tau_d f)} = 0.998$ at the front's 156.25 MSa/s, turns back
into a step, on an offset of $s\tau_d$ = 6.8 mV at the 2.1 kV/s above, which the baseline restorer follows. The
prefilter does no shaping: the high-pass only takes the staircase's level away, and the pole-zero correction and the
trapezoid run in the gateware, as in the DP5, whose manual has the digital logic zero the high-pass's time constant
(DP5 User Manual, Section 6.3, p. 14). A reset of 2 V decays through the same high-pass to 18 mV in 15 µs, the
lockout that Amptek recommends for the FAST SDD at high rates ("FAQ: High rate performance in Amptek FAST SDD
detectors", p. 4), and a clamp after the high-pass keeps it from overloading the scope's range. The FAST SDD's
3.6 mV/keV need no gain, as the table shows; the Si-PIN's 1 mV/keV fit 10 mV/div for X-rays up to 40 keV and the
CdTe's 0.8 mV/keV fit 20 mV/div up to about 137 keV and 50 mV/div up to 150 keV, without gain, and gain after the
high-pass helps them only at long peaking times, and only while the scope's low-frequency noise is not made after the
range gain, as the prefilter's designs below show (Figure 46).

![Figure 46](figures/flow/mca_xrf_prefilter.png)

*Figure 46. XR3, a prefilter as in the DP5, chosen (Section 12): a CR high-pass of about 3.2 µs that takes the staircase's level away, and a clamp, passive on the scope's BNC or on a board with gain, between the preamplifier and the scope; the autorange sets the range, and design B's pole-zero correction on the high-pass restores the steps. The detector's bias, cooler and preamplifier rails come from an external supply, which the PX5 and the PC5 board contain. Script: `scripts_archive/flow_mca.py`.*

**The signals along the chain.** Figure 47 follows one X-ray of Mn Kα on a FAST SDD through it. At the preamplifier's
output the step of 21.2 mV sits on whatever level the staircase has reached, here 1.234 V. Behind the high-pass that
level is gone, and the step is a pulse of the same height that decays with $\tau_d$, which a range of 50 mV/div
holds. In the gateware the pole-zero correction of Eq. (12) restores the step, and the trapezoid takes the mean of
the corrected signal over one window minus its mean over an earlier one, so that its flat top is the step's height.
The prefilter itself does no shaping.

![Figure 47](figures/mca_prefilter_signals.png)

*Figure 47. The signals along the prefilter chain for one X-ray, synthetic traces (Section 12): (a) the preamplifier's step of 21.2 mV for Mn Kα on a FAST SDD, on the staircase's level of 1.234 V; (b) the pulse behind the analog high-pass of 3.2 µs, which the scope samples at 156.25 MSa/s; (c) in the gateware, the pole-zero-corrected step and the trapezoid of 4 µs rise and 1 µs flat top, whose value at the dot is the mean over the right yellow window minus the mean over the left one. White noise of 0.17 mV rms per sample, the scope's on 50 mV/div behind the boxcar, is added at the preamplifier's output and at the scope's input. Script: `scripts_archive/mca_prefilter_signals.py`.*

**The amplitudes behind the network.** The network passes each step at its gain, 0.848 for the FAST SDD's network
with the clamp (below) and about 0.80 for the Si-PIN's and the CdTe's, and the autorange of Section 6 sets the range
with the largest X-ray of interest at about half of it, as the DP5 does. For the FAST SDD, Mn Kα gives
$21.2\ \text{mV} \times 0.848 = 18.0$ mV at the node and 40 keV gives 0.122 V, which 50 mV/div,
$8.74 \times 50\ \text{mV} = 437$ mV full scale, holds at 28 %; at $10^{6}$ X-rays of 5.9 keV a second the tails add
0.063 V on average (the clamp's paragraph below). 20 mV/div, 175 mV, holds FAST SDD lines up to
$0.5 \times 175\ \text{mV}/(3.6 \times 0.848\ \text{mV/keV}) = 29$ keV at half its range where the tails are small. A
Si-PIN's 40 keV gives $40 \times 1.0 \times 0.80 = 32$ mV, 37 % of 10 mV/div's 87 mV. A CdTe's 122 keV gives
$122 \times 0.8 \times 0.80 = 78$ mV, which 20 mV/div holds at 45 %, and 150 keV gives 96 mV, which takes 50 mV/div.
Resets leave every range far behind: the clamp holds a FAST SDD's at about −0.72 V instead of −1.7 V, about 14
divisions from the baseline on 50 mV/div and 72 on 10 mV/div.

**The high-pass's time constant.** Its choice is a trade that the count rate and the peaking time decide. At high
rates a short time constant keeps range and live time: the tails of Eq. (30) pile up to a mean of $n h \tau_d$ with
an rms of $h\sqrt{n\tau_d/2}$ (Campbell's theorem), 68 and 27 mV at $10^{6}\ \text{s}^{-1}$ of 5.9 keV on a FAST SDD
with 3.2 µs, 34 and 19 mV with 1.6 µs, and a reset of 2 V falls to 18 mV in 15.0 or 7.5 µs, 15.5 or 7.8 % of the time
at that rate (`scripts_archive/mca_prefilter_noise.py`). For that reason Amptek sets the DP5's high-pass to 1.6 µs at
rates where the peaking time is 1 µs or below, and has the FPGA's time constant recalibrated, since a mismatch leaves
an undershoot or overshoot after each trapezoid (DP5 User Manual, p. 16). A long peaking time wants the opposite. The
pole-zero correction is the inverse of the high-pass, $|P(f)|^{2} = 1 + 1/(2\pi f\tau_d)^{2}$, so noise of density
$S$ added after the high-pass, which includes all of the scope's, reaches the trapezoid multiplied by it. For white
noise the added part is $(S/2)\int g^{2}\,dt/\tau_d^{2}$, with $g(t)$ the trapezoid's step response, of height one,
for which $\int g^{2}\,dt = 2\tau_r/3 + \tau_f$:

$$
\sigma_h^{2} = \frac{S}{\tau_r}\left[1 + \frac{\tau_r\,(\tau_r/3 + \tau_f/2)}{\tau_d^{2}}\right] , \tag{31}
$$

a factor of 1.04 at $\tau_r$ = 1 µs, $\tau_f$ = 0.25 µs and $\tau_d$ = 3.2 µs and 1.18 with 1.6 µs, but 30.3 at
$\tau_r$ = 25.6 µs and $\tau_f$ = 6.4 µs with 3.2 µs, and 1.75 there with 20 µs; the discrete weights at 156.25 MSa/s
reproduce Eq. (31) to 0.6 %. For $1/f$ noise the added part grows without bound toward low frequencies, since the
trapezoid's $|H|^{2}$ falls there only as $f^{2}$, against the $f^{-3}$ of $1/f$ noise through $|P|^{2}$. The
baseline restorer's corner $f_B$ ends it, at about
$S_w f_c\,[(\tau_r + \tau_f)/\tau_d]^{2}\ln\big(1/(2\pi f_B(\tau_r + \tau_f))\big)$ beside the $c\,f_c S_w$ of
Eq. (6). At the rise times of tens of microseconds that Si-PIN and CdTe detectors use, this is the term that counts.
With the input stage's corner of 0.57 MHz from Section 3 and the converter's floor of Eq. (1), the full integral
gives, for a Si-PIN at a rise time of 25.6 µs, these shares in eV FWHM for a restorer's corner of 100 Hz and of
1 kHz, and in the last column for the densities measured on the user's unit, scaled as in the main note's
Section 5.14 on the condition that the 1 V/div part is made after the range gain
(`scripts_archive/mca_xrf_measured_noise.py`):

| Prefilter for a Si-PIN (1 mV/keV), rise 25.6 µs, flat top 6.4 µs | Range | Converter's floor | Input stage | Both | Both, if the floor had a 0.57 MHz corner | Measured densities, if made after the range gain |
|---|---|---|---|---|---|---|
| High-pass 3.3 µs, gain 0.89 | 10 mV/div | 10.7 / 10.1 | 130 / 93 | 131 / 93 | 207 / 148 | 409 / 396 |
| High-pass 20 µs, gain 0.89 | 10 mV/div | 2.7 / 2.6 | 25 / 19 | 25 / 19 | 39 / 31 | 103 / 101 |
| High-pass 3.2 µs, gain 4.7 | 50 mV/div | 10.6 / 10.0 | 26 / 18 | 28 / 21 | 161 / 115 | 395 / 385 |
| High-pass 20 µs, gain 4.7 | 50 mV/div | 2.6 / 2.5 | 4.7 / 3.6 | 5.3 / 4.4 | 29 / 23 | 96 / 95 |
| No high-pass, for comparison | 10 mV/div | 1.8 | 10.3 | 10.5 | – | 69 |

Against the Si-PIN's line of 139–225 eV at 32 µs, the short high-pass without gain adds as much as the line's own
electronic part, while a long one with gain after it keeps the scope near 5 eV, unless the converter's own noise has
a high corner, which Step 0 measures (Section 8). The density measured on 1 V/div would be such a case if its
low-frequency part were made after the range gain, which the DHO914S's records rule out (main note Section 5.13): the last column puts every variant near 100 eV or above, 96 eV with the gain and
103 eV without it behind 20 µs, since the gain lifts the pulses and the range together, and with the range the noise;
the long high-pass then does the work, and the gain stage no longer pays for its board. The input stage's $1/f$ noise
is fixed in volts, so gain between the high-pass and the scope divides it; the floor of Eq. (1) is a fixed fraction
of the range, which gain does not divide. The time constant should therefore follow the peaking time: about 1.6 µs at
high rates with rise times of 1 µs or less, 3.2 µs as the default, and 20 µs or longer for rise times of tens of
microseconds, with gain where the input stage's noise matters, since on the DHO914S the low-frequency noise of
10 to 50 mV/div is fixed in volts (main note Section 5.13), the correction's $b$
calibrated for each, as the DP5's is.

**The prefilter's circuit.** The prefilter has four jobs: take the staircase's level away with a high-pass, keep each
reset from driving the scope far out of its range, load the preamplifier no more than it allows, and add gain where
the signal is small. Amptek's boards put an op-amp follower ahead of the high-pass, an ADA4841-1 on the DP5 (DP5 User
Manual, Section 6.3, p. 14) and an ADA4898-1 on the PX5 (PX5 User Manual Rev B2, p. 7), because their converters sit
behind gain stages and a 0–2 V input. The DP5's prefilter is the whole chain that the scope replaces (DP5 User
Manual, Section 6.3, p. 14): the follower; a high-pass of 6.8 nF into 360 + 110 Ω, 3.2 µs, whose pole "is zeroed in
the digital logic" as design B's $b$ zeroes ours; two switched gain stages, 1.1 to 102 in all; and an offset
amplifier with a low-pass of 2.5 kΩ and 3 pF against aliasing, into a 0–2 V converter. The scope's ranges and
vertical offset take the gain and offset stages' places, and the passive network's own second pole of 19 ns (PF1
below) the low-pass's. Amptek's older analog shaper for the XR-100CR, the PX2CR, has no follower: 4.7 nF and 1.74 kΩ,
8.2 µs, sit straight on the preamplifier and feed an AD844 at up to ×20, with a pole-zero resistor and capacitor
drawn but marked "do not install" for the reset preamplifier (XR-100CR and PX2CR manual, revision of 13 October 2003,
p. 30). The scope's input of 1 MΩ in parallel with 15 pF ± 3 pF (DHO900 data sheet, p. 7) allows a simpler way: the
high-pass can be passive, a capacitor and resistors of a few kilohms that the input hardly loads, where a 50 Ω input
would need a shunt of 50 Ω or less that the preamplifier would have to drive. Four designs were considered.

**PF1, a passive network on the scope's input (chosen).** Figure 48 shows it with the FAST SDD's values. Each part
has one job. $R_1$, 1.0 kΩ in series, keeps the load that the preamplifier sees at 1 kΩ or more at every frequency,
which the FAST SDD's output requires ("1 kΩ max. load", FAST SDD specifications, p. 2), and limits the current at a
reset. $C_1$, 330 pF C0G, is the high-pass's capacitor and blocks the staircase's level. $R_2$, 9.09 kΩ thin film,
sets with $C_1$, the source and the scope's 1 MΩ the time constant and the attenuation $a$ of a step:

$$
\tau_d = \left(R_\text{out} + R_1 + R_2 \parallel R_\text{in}\right) C_1 = (0.1 + 1.0 + 9.01)\ \text{k}\Omega \times 330\ \text{pF} = 3.34\ \mu\text{s} ,\qquad a = \frac{R_2 \parallel R_\text{in}}{R_\text{out} + R_1 + R_2 \parallel R_\text{in}} = 0.891 , \tag{32}
$$

with $R_\text{out}$ = 100 Ω, the XR100's output resistor (DP5 User Manual, p. 16). A BAV199, a low-leakage double
diode whose two diodes serve one polarity each, holds the node within about ±0.72 V at a reset, so that the scope
recovers from a small overdrive instead of 1.7 V. It is there for the resets alone: normal pulses stay below 0.2 V at
the node and never reach it, and the paragraphs from "The clamp and the node's capacitance" below show what it still
does to them and argue the choice. At high frequencies $C_1$ is a short, and the node's resistance,
$(R_\text{out} + R_1) \parallel R_2$ = 0.98 kΩ, forms with the node's capacitance $C_n$, the scope's 15 pF, the
clamp's 3.8 pF and about 2 pF of the adapter's own, a second pole of 19 ns, 43 ns from 10 to 90 %: the network is a
CR-RC shaper whose RC is the scope's input capacitance. It belongs on the BNC itself, with the cable before it, where
the preamplifier's 100 Ω drives the cable's 100 pF per metre; a metre of cable after it would slow the node to a time
constant of about 0.12 µs (`scripts_archive/mca_passive_prefilter.py`).

![Figure 48](figures/mca_prefilter_passive.png)

*Figure 48. The passive prefilter on the scope's BNC, PF1 (Section 12), with the FAST SDD's default values: $R_1$ keeps the preamplifier's load at or above 1 kΩ and limits the current at a reset; $C_1$ and $R_2$, with the source and the scope's 1 MΩ, set $\tau_d$ = 3.34 µs, 3.50 µs with the node's capacitance; a BAV199, its two diodes one per polarity, holds the node within about ±0.72 V at a reset; the scope's 15 pF, the clamp's 3.8 pF and the node's 0.98 kΩ form a second pole of 19 ns. Grey: the cable's capacitance, which the preamplifier's 100 Ω drives before the network. The variants change $C_1$ to 150 pF, or $R_1$ to 2.2 kΩ with $C_1$ of 330 pF or 1.8 nF. Script: `scripts_archive/mca_prefilter_schematic.py`.*

**What the network adds.** Its resistors add little noise. $R_\text{out} + R_1$ is white noise in series with the
preamplifier, $4kT(R_\text{out} + R_1)$, which a trapezoid reads as $\sigma^{2} = 4kT(R_\text{out} + R_1)/\tau_r$.
$R_2$'s current noise, $4kT/R_2$, reaches the step as a random walk on $C_1$,
$\sigma^{2} = (4kT/R_2)(\tau_r/3 + \tau_f/2)/C_1^{2}$, through the same step response as Eq. (31). For the FAST SDD
at 1 µs they are 4.2 and 3.1 µV rms at 295 K, 3.4 eV FWHM together. With the scope's noise of Eqs. (1) and (6) added,
divided by $a$ and by the factor of Eq. (31), and the input stage's corner of 0.57 MHz taken as a condition on these
ranges, the variants give, with $R_2$ = 9.09 kΩ throughout and a restorer's corner of 100 Hz
(`scripts_archive/mca_passive_prefilter.py`); the last column takes instead the densities measured on the user's
unit, on the condition that the 1 V/div part is made after the range gain
(`scripts_archive/mca_xrf_measured_noise.py`):

| Network | $R_1$ | $C_1$ | $\tau_d$, Eq. (32) | Slow pole with the node | $a$ | Second pole | Network's noise | Line with the scope | Line, measured density, if made after the range gain |
|---|---|---|---|---|---|---|---|---|---|
| FAST SDD, default | 1.0 kΩ | 330 pF | 3.34 µs | 3.50 µs | 0.891 | 19 ns | 3.4 eV at 1 µs | 126 eV becomes 127.0 eV on 50 mV/div, 126.3 eV on 20 mV/div | 139.1 eV on 50 mV/div, 128.3 eV on 20 mV/div |
| FAST SDD, high rates | 1.0 kΩ | 150 pF | 1.52 µs | 1.69 µs | 0.891 | 18 ns | 4.9 eV at 1 µs | 127.2 eV on 50 mV/div, 126.4 eV on 20 mV/div | 155.4 eV on 50 mV/div, 131.3 eV on 20 mV/div |
| Si-PIN or CdTe | 2.2 kΩ | 330 pF | 3.73 µs | 3.88 µs | 0.797 | 37 ns | 32.9 eV at 25.6 µs | Si-PIN: 139 eV becomes 193.7 eV on 10 mV/div | Si-PIN: 434.5 eV on 10 mV/div |
| Si-PIN or CdTe, long peaking | 2.2 kΩ | 1.8 nF | 20.4 µs | 20.5 µs | 0.797 | 38 ns | 6.8 eV at 25.6 µs | Si-PIN: 141.8 eV on 10 mV/div | Si-PIN: 179.9 eV on 10 mV/div |

On the plan's model the network therefore serves the FAST SDD at every peaking time, within 1 % of its line, and the
Si-PIN and CdTe with the long time constant within 2 %, most of it the scope's input stage if its corner on 10 mV/div
is that of 1 mV/div. At a reset the clamp holds the node near 0.72 V and $C_1$ recharges through
$R_\text{out} + R_1$: 1.2 mA for the FAST SDD's 2.05 V within 0.36 µs, and 4.0 mA for a Si-PIN's reset of up to 10 V
through 2.2 kΩ, which is why $R_1$ is larger there; the DP5 manual loads an XR100 with 900 Ω to ground behind its 100
Ω when it attenuates its swing, 5 mA at 5 V (resistors R140 and R50, pp. 14 and 16), and the preamplifiers' own
current limits are not documented. After the clamp releases, the node returns from 0.72 V to 18 mV in
$\tau_s \ln(0.72/0.018) = 3.7\,\tau_s$ on the slow pole $\tau_s$ of the clamp's paragraph below, 12.9 µs with
3.50 µs, and the clamp's stored charge adds about 2 µs, 14.8 µs in the simulation below; that locks out 1.5 % of the
time at $10^{5}$ X-rays of 5.9 keV a second and 15.3 % at $10^{6}$, about Amptek's 15 µs, and the high-rate network's
6.2 µs, with the same stored charge, about half as much. C0G capacitors, within 30 ppm/K, and thin-film resistors,
within 25 ppm/K, move $\tau_d$ by 55 ppm/K at most; 10 K then moves a corrected height by 92 ppm at 1 µs, 0.5 eV at
5.9 keV, and by 283 ppm on the long network at 25.6 µs, until $b$ is recalibrated at the working temperature, as the
DP5's Firmware Manager does (DP5 User Manual, p. 16).

**What the measured density does behind the prefilter.** With the densities measured on the user's unit, if the part
measured on 1 V/div is made after the range gain, the scope's share grows severalfold, because the pole-zero
correction raises the low frequencies, where that density rises, by $|P|^{2} = 1 + 1/(2\pi f\tau_d)^{2}$ (Eq. (31)),
about 24 at 10 kHz with 3.34 µs. The FAST SDD's line at 1 µs then becomes 139 eV on 50 mV/div and 128 eV on
20 mV/div, 10 and 1.8 % more, and at 4 µs 193 and 139 eV; the Si-PIN's at 25.6 µs becomes 180 eV behind the long
network and 435 eV behind the short one (Figure 49). The share is least at short rises, near 0.5 µs for the FAST SDD,
53 eV on 50 mV/div, and near 1.2 µs for the Si-PIN, 41 eV, and three things lower it: the smallest range that holds
the pulses, a longer network, whose pole-zero factor boosts the hump less, and a shorter peaking time. Behind the
long network, 1.8 nF and 18.2 µs, the FAST SDD gives 135 eV at 1 µs and 142 eV at 4 µs on 50 mV/div, and 127.5 and
128.8 eV on 20 mV/div, but its tails' mean,
$10^{6}\ \text{s}^{-1} \times 21.2\ \text{mV} \times 18.2\ \mu\text{s} = 0.39$ V, keeps it to rates well below
$10^{6}\ \text{s}^{-1}$ on those ranges. CdTe, whose line is 1.2 keV at 122 keV, widens by 3.7 % at 4 µs and 16 % at
25.6 µs behind the long network on 50 mV/div, and by 0.6 and 2.7 % on 20 mV/div
(`scripts_archive/mca_xrf_measured_noise.py`). Which column applies is for a density recorded on 10 and 50 mV/div,
the ranges of this section, to decide (Section 10).

![Figure 49](figures/mca_xrf_measured_noise.png)

*Figure 49. The scope's share of an XRF line behind the passive prefilter and design B's pole-zero correction (Section 12), against the trapezoid's rise time, with a flat top of a quarter of the rise: dashed, the plan's model, the white floor of Eq. (1) after the range gain and the input stage with its corner of 0.57 MHz; solid, the densities measured on the user's unit (main note Section 5.13), on the condition that the 1 V/div part is made after the range gain. (a) FAST SDD behind the 3.3 µs network on 50 and 20 mV/div; (b) Si-PIN on 10 mV/div behind the 20 µs and the 3.7 µs networks. Grey dotted: the shares that widen the detector's line by 1 % and by 10 %. Script: `scripts_archive/mca_xrf_measured_noise_figure.py`.*

**The clamp and the node's capacitance.** The clamp is there for the resets alone. A FAST SDD's reset of 2.05 V would
drive the node to −1.7 V, far outside the ranges of 10 to 50 mV/div, and the clamp holds it at about −0.72 V, so that
the scope's input is overdriven by 0.72 V instead of 1.7 V. Normal pulses never reach the clamping level: a 40 keV
X-ray, the largest of interest, gives 0.12 V at the node, and at $10^{6}$ X-rays of 5.9 keV a second the tails lift
the node by 0.063 V on average, to 0.18 V at the top of such a pulse. The clamp's diodes nevertheless stay on the
node during every pulse, and two of their properties reach the pulses. Their capacitance adds to $C_n$, and $C_n$ is
part of the high-pass: the network has a second pole, and the slow pole that $b$ must match is
$\tau_s \approx \tau_d + a R_2' C_n$ to first order, with $R_2' = R_2 \parallel R_\text{in}$, 3.50 µs with the clamp
chosen below instead of the 3.34 µs of Eq. (32), while the gain falls from $a$ to $R_2' C_1/\tau_s$ = 0.848. Each
picofarad at the node moves $\tau_s$ by 0.23 %, so $b$ is calibrated with the adapter on the scope that it serves,
whose input capacitance varies by ±3 pF, and a capacitance that changes with the node's voltage moves $\tau_s$, and
with it the gain, with each pulse's height and with the rate. Their conduction below the clamping level competes with
$R_2$'s current during each pulse and bends the energy scale, and a junction's conduction grows with temperature. A
third property reaches only the resets: the diodes' stored charge after carrying a reset's current adds to the
lockout. ngspice with the vendor's models of six candidates (Nexperia's SPICE models, filed in
`sources/spice_models/`; `scripts_archive/mca_clamp_spice.py`) gives these, with $b$ and the gain calibrated on a
step of 1 mV at the working temperature, for a FAST SDD's steps and a trapezoid of 1 µs rise; the last two rows keep
only the diode that a reset turns on (the paragraph "One diode for the reset's polarity only" below), and Figure 50
draws the height errors and the recoveries:

| Clamp | Capacitance at 0 V and at +0.33 V, the pulses' side | Conduction against $R_2$'s current at +0.33 V, 25 / 55 °C | Height error at 40 keV, 25 / 55 °C | The same on the tails of $10^{6}$/s | Reset: lowest node, back to 18 mV |
|---|---|---|---|---|---|
| One BAV99, a diode per polarity | 1.20 pF, 1.20 pF | 7.7 % / 41 % | −276 / −1901 ppm | −1546 / −9702 ppm (−62 / −388 eV) | −0.61 V, 12.5 µs |
| Two BAV99, two diodes in series per polarity | 0.60 pF, 0.60 pF | 0.24 % / 1.7 % | −28 / −204 ppm | −119 / −833 ppm (−4.8 / −33 eV) | −1.15 V, 14.6 µs |
| Two MMBT3904, base tied to collector, one per polarity | 12.8 pF, 13.5 pF | 0.004 % / 0.09 % | −32 / −40 ppm | −139 / −175 ppm (−5.6 / −7.0 eV) | −0.69 V, 13.8 µs |
| One BAV199, a diode per polarity (chosen) | 3.80 pF, 3.87 pF | 0.0008 % / 0.011 % | −2.8 / −3.0 ppm | −13 / −14 ppm (−0.5 / −0.6 eV) | −0.72 V, 14.8 µs |
| One BAV99 diode, for the reset's polarity only | 0.60 pF, 0.60 pF | 0.008 % / 0.07 %, its reverse current | +75 / +617 ppm | +112 / +942 ppm (+4.5 / +38 eV) | −0.61 V, 12.5 µs |
| One BAV199 diode, for the reset's polarity only | 1.90 pF, 1.75 pF | below $10^{-5}$ % | +47 / +47 ppm | +107 / +107 ppm (+4.3 / +4.3 eV) | −0.72 V, 14.7 µs |

![Figure 50](figures/mca_clamp_results.png)

*Figure 50. The ngspice results of the table above (Section 12), with the vendors' models. (a) Each clamp's height error at 40 keV in eV, where 1 eV is 25 ppm, for the pulse alone (open circles) and on the tails of $10^{6}$ X-rays of 5.9 keV a second (filled squares), at 25 and 55 °C, with $b$ and the gain calibrated on a step of 1 mV at each temperature; the axis is linear within ±0.1 eV and logarithmic beyond. (b) The node after a FAST SDD's reset of 2.05 V falling in 50 ns, at 25 °C, as its distance from the level that it settles to, for no clamp and the four clamps with a diode per polarity; each curve starts near the node's lowest voltage, 1.7 V without a clamp and 0.72 V with the BAV199, whose short plateau is the 2 µs that its stored charge adds, and the grey lines at 18 mV and 1 mV mark the recovery. The single diodes for the reset's polarity reach 18 mV within 0.1 µs of their pairs. Script: `scripts_archive/mca_clamp_results_figure.py`.*

Copies of the models with their junction capacitances set to zero tell the causes apart, and Figure 51 shows the
clamps' conduction and capacitance at the voltages that the pulses reach. The BAV99s' errors do not change without
capacitance, so conduction makes them: a single BAV99 conducts 7.7 % of $R_2$'s current at 0.33 V at 25 °C and 41 %
at 55 °C, and bends a 40 keV line on the tails by 62 eV at 25 °C and by 388 eV at 55 °C; diodes in series share the
voltage and conduct far less, but still bend it by 33 eV at 55 °C. The transistors' errors vanish without
capacitance, so their capacitance makes them: 12.8 pF that rises by 0.7 pF at ±0.33 V moves $\tau_s$ with each pulse,
the same at both temperatures, and moves the slow pole by 3 % besides. The BAV199's errors also fall without
capacitance, to 2 ppm or less, near the 0.5 ppm that the same calculation gives with no clamp at all, so its
capacitance makes them too, but much less. It conducts almost nothing below 0.4 V, and its two junctions face
opposite ways, so that a pulse biases one forward, whose capacitance rises, and the other in reverse, whose
capacitance falls by as much to first order. The pair's capacitance therefore changes only with the square of the
voltage, from 3.80 to 3.87 pF at ±0.33 V, and it moves the line at 40 keV by 0.5 eV on the tails at either
temperature. Its stored charge, the model's transit time of 1 µs, adds about 2 µs to a reset's recovery, about three
times as much for a part at the data sheet's 3 µs at most (Nexperia BAV199 data sheet, Table 7).

![Figure 51](figures/mca_clamp_curves.png)

*Figure 51. What the candidate clamps of the passive prefilter do at the node's voltages (Section 12), at 25 °C with the vendors' models in ngspice: top, the clamp's current against the current in $R_2' = R_2 \parallel R_\text{in}$ at the same voltage; bottom, the change of the clamp's capacitance from its value at 0 V. Shaded: the voltages that the FAST SDD's pulses reach, up to 0.18 V at 40 keV on the tails of $10^{6}$ X-rays of 5.9 keV a second; dashed: the tails' mean, 0.063 V. The BAV199 conducts least, and its two junctions, facing opposite ways, cancel each other's change of capacitance to first order, which one junction alone does not; the BAV99s conduct, the single one through its reverse current. Script: `scripts_archive/mca_clamp_figure.py`.*

**One diode for the reset's polarity only.** Resets always go the other way from the pulses: the FAST SDD's steps are
positive and its resets drive the node negative, so only the diode with its anode on ground and its cathode on the
node ever clamps, and the other diode touches only the pulses. Leaving that one out, as the last two rows of the
table do, means that every pulse and the tails bias the remaining junction in reverse, so that it carries no forward
current during a pulse, and that the node loses half of the clamp's capacitance: 39 ns from 10 to 90 % instead of
43 ns with the BAV199. The reset is clamped as before, at −0.72 V and back to 18 mV in 14.7 µs. Both parts
nevertheless lose by it, each for its own reason. For the BAV199 the loss is its capacitance. A single junction's
capacitance falls with the reverse voltage at first order, as $C_{j0}/(1 + V/V_J)^{M}$ with the model's $C_{j0}$ =
1.90 pF, $V_J$ = 1.27 V and $M$ = 0.352, by 0.53 pF/V at 0 V, from 1.90 to 1.75 pF at 0.33 V, and no second junction
cancels it (Figure 51, bottom); the model follows the data sheet's typical curve, 1.91 pF at 0 V, 1.29 pF at 2.5 V
and 0.70 pF at 20 V against the model's 1.90, 1.30 and 0.71 pF (Nexperia BAV199 data sheet, Figure 5). Each pulse
then shortens $\tau_s$ while it lasts, the more the higher it is, and comes out +6.8 ppm high at 5.9 keV and +47 ppm
high at 40 keV alone, in proportion to its height, which puts a quadratic term into the energy scale. On the tails
the node sits 0.063 V up, where the junction has 0.032 pF less and $\tau_s$ is 75 ppm shorter; since a step's
amplitude at the node is $R_2' C_1 h/\tau_s$, every pulse comes out 75 ppm larger, less the 12 ppm that the
mismatched correction takes back: +70 ppm at 5.9 keV and +107 ppm, +4.3 eV, at 40 keV, eight times the pair's error
and a gain that moves with the rate. For the BAV99 the loss is its leakage. Its junction's 0.60 pF barely changes
with voltage, since the model's $M$ is 0.02, but its reverse current, 2.4 nA near 1 V at 25 °C and 26 nA at 55 °C in
the data sheet's typical curve (onsemi BAV99L, Figure 2), which the model reproduces with its saturation current of
3.2 nA at 27 °C, is reached in the model within about 0.1 V. Near 0 V it therefore acts as a conductance of 0.06 % of
$R_2$'s at 25 °C, which the pulses switch off: +75 ppm at 40 keV alone at 25 °C and +617 ppm at 55 °C, and +942 ppm,
+38 eV, on the tails at 55 °C. The data sheet does not show how the leakage grows below 1 V, so that shape is the
model's, while its size is the data sheet's. With one diode the adapter would also serve one polarity only, the
Si-PIN's negative pulses needing the diode the other way round, and overloads in the pulses' direction would go
unclamped.

**The clamp chosen, and what it does to normal pulses.** The design therefore takes one BAV199 with both of its
diodes, one per polarity in one package, and only resets make it conduct. What it does to normal pulses is small and
known. Its 3.8 pF slow the node's edge, 10 to 90 %, from 35 to 43 ns, against 36 ns with the series pairs, which the
fast channel and the pile-up inspector see and the trapezoid does not, and move the slow pole from 3.47 to 3.50 µs,
which $b$ takes up when it is calibrated with the adapter in place. The change of its capacitance with voltage, from
3.80 to 3.87 pF at 0.33 V, moves the line at 40 keV by −2.8 ppm alone and by −13 ppm, −0.5 eV, on the tails of
$10^{6}$/s, at 25 and 55 °C alike (Figure 50). Its conduction below the clamping level, 0.0008 % of $R_2$'s current
at 0.33 V at 25 °C and 0.011 % at 55 °C, moves no line by more than 2 ppm, and its noise is nothing beside $R_2$'s:
near 0 V the pair is a resistance of about $10^{11}$ Ω, against 9.09 kΩ. It clamps at 0.72 V against the series
pairs' 1.15 V. The vendor's BAV99 model reproduces the onsemi BAV99L curve at 0.1 mA, 0.110 mA at 0.50 V (Figure 1
there), and conducts about twice that curve's extrapolation at 0.15 V; its junction potential, 0.0001 V, is set to
0.7 V in the copy used, since ngspice's temperature adjustment turns it negative above 27 °C, which changes only its
capacitance. These are simulations with the vendor's models, which are least tied to measurement below 0.1 mA; Step 0
checks the clamp on the bench (Section 10).

**What an energy calibration removes.** The table's errors are what is left after the calibration that a pulser's
step gives, $b$ and the gain at the working temperature. Lines of known energy can take out more, but only the part
of an error that stays put, and each clamp's error has three parts (`scripts_archive/mca_clamp_calibration.py`). The
first is the error of a pulse alone, a fixed bend of the energy scale at one temperature, which a calibration with
several lines removes as it removes the converter's bend (Section 3): −0.11 eV at 40 keV with the BAV199 pair, a
cubic term since the error grows with the square of the height, and +1.9 eV with the single BAV199, a quadratic term.
The second is the shift that the tails add. They hold the node at a mean level of $\bar v = n h \tau_s$ by Campbell's
theorem (Section 6), with $n = 10^{6}\ \text{s}^{-1}$, the node's step $h$ = 18.0 mV for 5.9 keV and $\tau_s$ =
3.50 µs, so $\bar v$ = 63 mV, and that level follows the count rate and the energies in the spectrum. The trapezoid
subtracts the level itself; what it cannot subtract is the level's effect on the clamp, and so on the gain. A
calibration made at one rate therefore moves the lines when the sample or the rate changes, by the difference between
the table's two columns: from no tails to $10^{6}$/s the 40 keV line moves by −0.41 eV with the BAV199 pair, +2.4 eV
with the single BAV199, −3.6 eV with the series pairs, −4.3 eV with the transistors and −51 eV with one BAV99 per
polarity at 25 °C, −312 eV at 55 °C, against 315 eV, the narrowest line that silicon gives at 40 keV by Eq. (28). The
gateware could correct this part with a gain that follows the node's level before each pulse, read from the raw
samples, but only after that gain has been calibrated against the level for each clamp and temperature; applied pulse
by pulse, the same correction would also take out most of the third part.

The third part varies from pulse to pulse, and no calibration of the energy scale removes it. Each pulse lands on its
own sum of earlier tails, spread about the mean with an rms of $\sigma_V = h\sqrt{n\tau_s/2}$, 24 mV with the same
values, so each pulse's gain differs from the next one's by
$\sigma_G = \lvert \mathrm{d}G/\mathrm{d}V \rvert\, \sigma_V$, the slope of the gain against the node's level times
that spread. The slope at the mean follows from the table's shift with the shape of each mechanism: a parabola for a
symmetric pair's capacitance, so that for the BAV199 pair
$\mathrm{d}G/\mathrm{d}V = 2 \times 5.1\ \text{ppm}/63\ \text{mV} = 0.16\ \text{ppm/mV}$ and $\sigma_G$ = 3.9 ppm,
0.15 eV at 40 keV; a straight line for one junction's capacitance, 1.0 ppm/mV and 24 ppm, 0.96 eV, for the single
BAV199; and $\cosh\left(V/(mNV_T)\right) - 1$ for the conduction of a pair with $m$ junctions in series per polarity,
$N$ = 1.85 in the BAV99 model and $V_T = kT/q$, which gives 284 ppm for one BAV99 per polarity at 25 °C and about
1900 ppm, 76 eV, at 55 °C. Added in quadrature to the 315 eV line, as
$\sqrt{(315\ \text{eV})^{2} + (2.355\,\sigma_E)^{2}}$ with $\sigma_E$ the spread in eV, the BAV199s widen it by less
than 0.003 %, and one BAV99 per polarity by 0.4 % at 25 °C and about 15 % at 55 °C, where the exponential also makes
the line lopsided. Conduction grows with temperature besides, so a clamp that conducts needs its calibration redone
whenever the temperature moves: one BAV99 per polarity bends the 40 keV line by −11 eV alone at 25 °C and −76 eV at
55 °C, while the BAV199 pair's bend changes by less than 0.01 eV. The chosen clamp therefore needs nothing beyond the
pulser's step; the single BAV199 would also serve after a calibration with several lines; and no calibration makes
the BAV99s fit for changing rates or temperatures.

**Why the passive network stops at its high-pass.** A passive shaper of more RC stages is easy to add at the 1 MΩ
input, a low-pass of the same time constant behind the high-pass, and the gateware would then read the pulse's peak
as an analog multichannel analyser did. Read at its peak, a single CR-RC with equal time constants carries 1.77 times
the noise of a trapezoid with the same footprint, and the four-pole semi-Gaussian 1.21 times
(`scripts_archive/mca_direct_estimators.py`, and the paragraph "Taking the height more directly" in Section 11). An
RC before the scope would also not lower the scope's own noise, which enters after it, would fix the shaping time in
components and would slow the edge that the fast channel and the pile-up inspector use. The network's only RC is
therefore its second pole of 18 to 38 ns, and the shaping stays in the gateware (Figure 52).

![Figure 52](figures/flow/mca_pf_passive.png)

*Figure 52. PF1, a passive network on the scope's BNC, chosen (Section 12): a series resistor and capacitor, a shunt resistor and a clamp take the staircase's level away and pass the steps at 0.89, loading the preamplifier with 1 kΩ or more; the 1 MΩ input lets the shunt be 9.09 kΩ. Script: `scripts_archive/flow_mca.py`.*

**PF2, a board with gain after the high-pass (open).** Gain between the high-pass and the scope divides the scope's
input-stage noise, which is fixed in volts, so that it matters only where that noise does: at rise times of tens of
microseconds, and for detectors of less than about 0.5 mV/keV. A design study of such a board took Amptek's layout
with parts checked against their data sheets: a follower, an ADA4898-1 on ±8.5 V for preamplifiers that swing ±5 V,
as on the PX5, or an ADA4841-1 on ±5 V, as on the DP5; a high-pass of 6.8 nF with switched shunt resistors for 1.6,
3.2 and 20 µs and a pole-zero trimmer; a clamp; an ADA4897-1 at ×3, 1 nV/√Hz at 100 kHz and 81 ns to recover from an
overdriven output (ADA4896-2/ADA4897-1 data sheet Rev. B, p. 3); and an OPA698 at ×1, ×2 or ×4, an amplifier that
limits its output at set levels and recovers from the limit in 1 ns (TI SBOS258E, p. 5). With the high-pass's
attenuation the board's gain is 2.4, 4.7 or 9.4. It needs linear supplies of its own; the OPA698 alone draws 15.5 mA.
With the 20 µs high-pass and a gain of 4.7, the Si-PIN's line at 25.6 µs widens by 0.1 % instead of the passive
network's 2 % (the table of the time-constant paragraph above). With the densities measured on the user's unit, if
the 1 V/div part were made after the range gain, the gain would buy nothing, 96 eV against the passive network's
103 eV in the same table; the DHO914S's records rule that case out (main note Section 5.13), and its spectra on 10
and 50 mV/div, recorded there, decide whether the board is needed once they are run through this network (Figure 53).

![Figure 53](figures/flow/mca_pf_gain.png)

*Figure 53. PF2, a board with gain after the high-pass, open (Section 12): a follower, a high-pass of 1.6, 3.2 or 20 µs with a clamp, and a gain stage with a limiter, ×2.4 to ×9.4, on linear supplies of its own; it divides the scope's input-stage noise at long peaking times, if Step 0 finds that noise high on 10 mV/div. Script: `scripts_archive/flow_mca.py`.*

**PF3, a DC-coupled amplifier with an offset servo (limited).** An integrator can hold an amplifier's output level at
a set point instead of a high-pass. For a resistive-feedback preamplifier, whose steps decay and whose level stays
bounded, that gives gain without a second pole, and the gateware's correction removes the preamplifier's own tail.
For a reset preamplifier the servo would have to follow the staircase, which makes it a high-pass with the servo's
time constant: with 0.1 ms the FAST SDD's tails at $10^{5}$ X-rays of 5.9 keV a second would sit $n h \tau_s$ =
0.21 V above the set point (Figure 54).

![Figure 54](figures/flow/mca_pf_servo.png)

*Figure 54. PF3, a DC-coupled amplifier with an offset servo, limited (Section 12): it suits resistive-feedback preamplifiers, whose level stays bounded; for a reset preamplifier the servo becomes a slow high-pass. Script: `scripts_archive/flow_mca.py`.*

**PF4, a step-up transformer (rejected).** A pulse transformer would give gain without supplies, $N$ in voltage for a
winding of 1 to $N$, and its magnetizing inductance with the source's resistance would itself be the high-pass. That
time constant is the one that the gateware's correction must match, and it moves with the core's permeability, which
changes with temperature and with the flux that the staircase leaves, while the leakage inductance and the winding
capacitance ring on each edge. The FAST SDD needs no gain, and where gain helps, PF2 gives it with a time constant
set by a C0G capacitor (Figure 55).

![Figure 55](figures/flow/mca_pf_transformer.png)

*Figure 55. PF4, a step-up transformer, rejected (Section 12): gain without supplies, but its magnetizing inductance is the high-pass, and that time constant moves with the core's temperature and flux, while the edges ring. Script: `scripts_archive/flow_mca.py`.*

**Resets.** A FAST SDD fills its reset range of 2.05 V with
$N = 2.05\ \text{V}/(5.9\ \text{keV} \times 3.6\ \text{mV/keV})$ = 97 photons of 5.9 keV, so it resets every 0.97 ms
at $10^{5}\ \text{s}^{-1}$ and every 97 µs at $10^{6}\ \text{s}^{-1}$, neglecting its leakage current; a lockout of
15 µs then takes 1.6 % and 15.5 % of the time, which the live time counts. Neither of Amptek's prefilters clamps. The
DP5 lets a reset drive its converter below zero, where "only resets should go" (DP5 User Manual, p. 14), and locks it
out; the PX2CR lets its AD844 saturate, and the saturated output fires a one-shot of about 2 ms, 2.2 nF and 1 MΩ,
that gates the multichannel analyser and holds the baseline restorer (XR-100CR and PX2CR manual, pp. 10, 12 and 30).
That suits a Si-PIN, whose 10 V range at 1 mV/keV holds about 1,700 X-rays of 5.9 keV, a few resets a second at
$10^{4}\ \text{s}^{-1}$; a FAST SDD resets every 0.97 ms at $10^{5}\ \text{s}^{-1}$, inside such a gate, which would
then never open. Behind a scope, whose own recovery from an overdrive Step 0 still has to measure (Section 10), PF1's
clamp keeps that overdrive at 0.72 V.

**The gateware, function by function, against the DP5 family.** The image does in the gateware what the DP5 family
does, on the blocks of Sections 6 and 13 and a few new ones, which the image X1 below puts together:

- *Shaping.* Design B's trapezoid, with any multiple of 6.4 ns as its rise and flat top up to 6.6 µs and steps of
  6.4 ns times the second boxcar's factor up to 105 µs, against the DP5's 0.05–25.6 µs in steps from 25 ns at 80 MHz
  and 0.8–102.4 µs at 20 MHz (Programmer's Guide B3, p. 209). The DP5 switches its clock from 80 to 20 MHz at 5 µs
  for the long peaking times, the role that the second boxcar plays here.
- *Fast channel and pile-up.* The fast filter behind the boxcar or on the raw samples, and the inspector over the
  span of Eq. (14), for the DP5's fast channel of 50–800 ns with its pair resolution of 120 ns at 100 ns. Amptek
  recommends 100 ns for SDDs: shorter gains little, since the SDD's charge collection sets the rise, and raises the
  fast channel's noise (its FAQ, p. 4). The DP5's secondary rejection measures the rise of a four-clock average of
  the raw input and rejects pulses that rise slower than a set time, 0–393 ns at 80 MHz (Programmer's Guide B3,
  p. 185); the raw fast filter measures that rise on the 0.8 ns grid.
- *Rise-time discrimination.* A pulse that rises slowly is one whose charge arrives slowly or incompletely, from a
  CdTe crystal's slow holes or a diode's low-field edges, and it falls short in height, into a peak's tail or the
  background. The DP5 shapes each pulse twice and rejects it when its slow-channel peak exceeds its fast-channel peak
  by more than a set ratio, from 1.5 to 3187 %, since a slow rise lowers the fast peak more than the slow one. Pulses
  whose slow peak lies below a threshold, set in per cent of full scale, pass unchecked, because near the noise the
  fast peak is too uncertain for the ratio, and a one-shot window, which the user can delay and widen, brackets where
  the peak should fall (Programmer's Guide B3, pp. 188–192). The PX2CR had an analog discriminator on a board of its
  own, not drawn in its manual, which gates the shaped output and has an internal threshold of about 2 keV, below
  which the manual says not to use it (XR-100CR and PX2CR manual, p. 10). The image forms the same ratio from design
  B's height and the fast filter's peak (the paragraph "Rise-time discrimination in the image" below); CdTe, with
  rises up to 300 ns, is where it matters most.
- *Reset lockout,* as above, with the live time stopped.
- *Baseline restoration, gain, offset, polarity.* Design B's restorer; the scope's ranges and design B's gain trim
  for the DP5's analog and fine gains; the offset; a sign in the front.
- *Spectrum, presets, scaler, SCAs, gate, logic outputs:* Section 13, with 8192 channels in 8 BRAM36 (Eq. (21)).
- *A cusp,* the noise-weighted filter of Section 11 behind the second boxcar, which stays open: it gains at most the
  7.5 % of the electronic line that the cusp gains over the triangle.
- *The noise Gaussian and the spectrum's zero.* The DP5 can histogram the minima of the shaped stream as well as its
  maxima, which records the noise peak and the true zero of the spectrum, and it adds a spectrum offset in steps of
  1/32768 of full scale (the DP5 Product Migration Guide Rev B4 (2009), pp. 22, 31 and 36). Design B's restorer
  samples the trapezoid between pulses, so a histogram of those samples gives the noise peak, and its bin selection
  takes an offset.
- *One clock instead of two.* The DP5 runs at 20 or 80 MHz and every time setting scales by four with the choice (the
  DP5 Product Migration Guide Rev B4 (2009), pp. 9 and 23); the image keeps its clock and lengthens the shaping
  behind the second boxcar.
- *Readout without a pause.* The DP5 stops its MCA while a sequencer copies the spectrum to SRAM, 2.50 ms for 8192
  channels at 80 MHz (the DP5 Product Migration Guide Rev B4 (2009), pp. 20–21), and its list mode was still
  announced for a later firmware (pp. 2 and 9); the image's list mode builds spectra on the host with no pause at
  all.
- *The detector supply's interlock.* With the DP5, the PC5 board sets the bias and the cooler in software, and the
  DP5 refuses to power it when the bias polarity set on the PC5 does not match its own setting (the DP5 Product
  Migration Guide Rev B4 (2009), pp. 18, 22 and 36). An external supply beside the scope should keep such an
  interlock.

**Rise-time discrimination in the image.** The test needs two numbers per pulse that the image already forms: design
B's height $h_s$, read late in its flat top, and the fast filter's peak $h_f$. A maximum register takes $h_f$ over a
window that the fast filter's own trigger opens and that lasts the fast filter's span plus the slowest rise to be
judged, the role of the DP5's one-shot window. With a gain trim that makes $h_f = h_s$ for a sharp step, the two part
only when the charge arrives slowly. If it arrives at a steady rate over a time $T$, the fast filter's output is its
response to a sharp step averaged over a window $T$ long, and its peak is that average over the window centred on the
flat top. For a fast filter of rise $\tau_r'$ and flat top $\tau_f'$ that gives

$$
\begin{aligned} \frac{h_s}{h_f} &= \left[1 - \frac{(T - \tau_f')^{2}}{4\,\tau_r'\,T}\right]^{-1} && \text{for } \tau_f' \le T \le \tau_f' + 2\tau_r' , \\ \frac{h_s}{h_f} &= \frac{T}{\tau_r' + \tau_f'} && \text{for } T \ge \tau_f' + 2\tau_r' , \end{aligned} \tag{33}
$$

while design B, whose flat top of 0.25 µs outlasts such rises, keeps the whole step. A fast filter of 35 ns without a
flat top, the FAST SDD's own rise, gives $[1 - 30^{2}/(4 \times 35 \times 30)]^{-1}$ = 1.27 for a rise of 30 ns and
$300/35$ = 8.6 for a CdTe pulse whose holes arrive over 300 ns; Amptek's 100 ns gives 1.33 at 100 ns and 3.0 at
300 ns. The gateware compares $h_s$ with $k\,h_f$ in one DSP48E1, with the sensitivity $k$ in fixed point, so that no
division is needed. It does so only when $h_s$ exceeds a threshold a few times the fast filter's noise, below which
the fast peak is too uncertain, as with the DP5's. $k$ sits above the ratio of the detector's ordinary pulses, which
a histogram of $h_s/h_f$ from list mode shows. A pulse that fails stays out of the histogram but in the input count,
increments a counter, and carries a flag in its list-mode record (Figure 56). For the host to cut again with other
settings, a register adds $h_f$ in a second 64-bit word: 16 B a pulse, 16 MB/s at $10^{6}\ \text{s}^{-1}$, within the
PCIe path but above Ethernet's 11.7 MB/s (Eq. (20)). Counted by the rules of Section 7, the maximum register's
comparison (16 LUTs), the window counter and its comparison (16), the product's 24-bit comparison (24), the
threshold's comparison (16), a counter of the rejected pulses (32) and the registers' interface (20) come to 124 LUTs
and 90 flip-flops. Times 1.5 that is about 200 LUTs and 150 flip-flops, with one DSP48E1 and no block RAM, 0.4 % of
the XC7Z015's LUTs; the second word adds about 100 LUTs and 200 flip-flops, and X1 below counts both. Where the rise
itself discriminates better, the second pass of Section 11's engine measures it on the integrated pulse (Figure 41).

**Rise-time histograms.** A histogram of the rise, alone or against the energy, shows how a detector collects its
charge: the slow pulses that the discrimination rejects, from a CdTe crystal's holes or a diode's low-field edges,
are the ones that fall short, so a two-dimensional histogram of energy against rise shows them below each line, in
its tail, and shows where a cut belongs. The image already sends what it needs: each list-mode record carries $h_s$
and, in the second word of the paragraph above, $h_f$, and OOS on the RK3399 builds histograms of any size from the
records without block RAM (Section 6, Figure 15). It histograms the ratio, or the rise that Eq. (34) below reads from
it, alone, gated on a line, or against the energy, with any binning and with cuts chosen after the run. At $10^{6}$
pulses a second the two words are 16 MB/s, within the PCIe path to the RK3399 (Eq. (20)); a computer on Ethernet
takes them up to its 11.7 MB/s, about 730,000 pulses a second, far above a CdTe detector's input rate of about
50 kcps, or takes the RK3399's histograms instead. Rise histograms therefore cost no gateware beyond the second word
(Figure 56). The engine's rise of Figure 41, where the engine is fitted, reaches OOS in the same records and needs no
assumption about how the charge arrives.

![Figure 56](figures/flow/mca_rise_host.png)

*Figure 56. Rise-time discrimination and rise histograms (Section 12), chosen: the raw fast filter triggers and a maximum register takes its peak; one DSP48E1 compares design B's height with $k$ times that peak and flags the slow pulses; the stream formatter sends the height, the peak and the flag in two 64-bit words, from which OOS histograms the ratio or the rise of Eq. (34), alone, gated on a line or against the energy. About 300 LUTs and one DSP48E1, with the second word. Script: `scripts_archive/flow_mca.py`.*

For the fast filters of this section, which have no flat top ($\tau_f' = 0$), Eq. (33) inverts in closed form: its
first line becomes $h_s/h_f = [1 - T/(4\tau_r')]^{-1}$, which holds up to $T = 2\tau_r'$, where the ratio reaches 2,
and its second $h_s/h_f = T/\tau_r'$ beyond. Design B's height is far less noisy than the fast peak, since its filter
is tens to hundreds of times longer, so the rise's spread $\sigma_T$ is the fast peak's rms noise $\sigma_f$ times
the slope $|\partial T/\partial h_f|$. The slope is $4\tau_r'/h_s$ in the first region, and
$\tau_r' h_s/h_f^{2} = T^{2}/(\tau_r' h_s)$ in the second, where $h_f = \tau_r' h_s/T$. Together,

$$
\begin{aligned} T &= 4\tau_r'\left(1 - \frac{h_f}{h_s}\right) , & \sigma_T &= \frac{4\,\tau_r'\,\sigma_f}{h_s} && \text{for } \frac{h_s}{h_f} \le 2 , \\ T &= \tau_r'\,\frac{h_s}{h_f} , & \sigma_T &= \frac{T^{2}\,\sigma_f}{\tau_r'\,h_s} && \text{for } \frac{h_s}{h_f} \ge 2 . \end{aligned} \tag{34}
$$

Below $T = 2\tau_r'$ the spread does not depend on the rise; beyond, it grows as $T^{2}$, because the fast peak
itself falls as $1/T$. For a pulse whose sharp step would peak 30 times above the fast filter's noise,
$h_s = 30\,\sigma_f$, the FAST SDD's 35 ns filter gives $\sigma_T = 4 \times 35/30$ = 4.7 ns for rises up to 70 ns,
so a rise of 30 ns lies more than six spreads from a sharp step, and $300^{2}/(35 \times 30)$ = 86 ns at CdTe's
300 ns. Amptek's 100 ns gives 13 ns up to 200 ns and $300^{2}/(100 \times 30)$ = 30 ns at 300 ns at the same noise,
and its noise is lower besides (Figure 57). For a given rise the spread is least at $\tau_r' = T/2$, where
$\sigma_T = 2T\sigma_f/h_s$: a longer filter lowers the second line's $T^{2}\sigma_f/\tau_r'$ until the rise falls
into the first region, whose $\tau_r'\sigma_f$ grows again, for any noise whose $\sigma_f$ changes more slowly than
$\tau_r'$ and $1/\tau_r'$, as series, $1/f$ and parallel noise do. A CdTe crystal's rises of up to 300 ns are
therefore read best with a fast filter near 150 ns, and the FAST SDD's, below 35 ns, with one below 18 ns. Two
effects of the noise come on top: below the threshold of a few $\sigma_f$ a pulse carries no useful ratio, as for the
discrimination; and the maximum register, which takes the largest of the noisy samples near the peak, reads $h_f$
slightly high, so small pulses read slightly fast.

![Figure 57](figures/mca_rise_ratio.png)

*Figure 57. What the ratio of design B's height to the fast filter's peak says about the rise, for fast filters without a flat top (Section 12). (a) The ratio $h_s/h_f$ against the time $T$ over which the charge arrives at a steady rate, Eq. (33) with $\tau_f' = 0$, for the FAST SDD's 35 ns and Amptek's 100 ns. (b) The rms spread of the rise read back from the ratio, Eq. (34), for a pulse whose sharp step would peak 30 times above the fast filter's noise, for the same two filters and, dashed, for the best filter at each rise, $\tau_r' = T/2$, at the same noise. Open circles: the examples in the text. Script: `scripts_archive/mca_rise_histogram_figure.py`.*

**A rise histogram in the gateware.** It is possible, and would matter only for an image without list mode, which X1
is not (Figure 58). A sequential divider would form $h_s/h_f$ one quotient bit per clock, ten clocks for ten bits,
against the 156 clocks between pulses at $10^{6}\ \text{s}^{-1}$ on average; a window would pick 1,024 bins of it;
and a second histogram engine would fill a second memory, as the multichannel scaler of Section 13 fills the
histogram memory by time instead of height. Counted by the rules of Section 7, the divider's 24-bit adder with its
divisor, quotient and 4-bit counter (32 LUTs, 63 flip-flops), the window's 10-bit offset and range comparison
(20 LUTs), the second engine as in design B (94 LUTs), a 2:1 read-back of 32 bit (32) and the registers' interface
(20) come to 198 LUTs and 213 flip-flops; times 1.5 that is 300 LUTs and 350 flip-flops, with one BRAM36 by Eq. (21)
and no DSP48E1 (`scripts_archive/mca_sca_xrf.py`). It buys only the one-dimensional histogram that OOS builds from
the records at no cost, and a two-dimensional one of 256 energies by 64 rises would take 16 BRAM36, so it stays out
of X1.

![Figure 58](figures/flow/mca_rise_fpga.png)

*Figure 58. A rise histogram in the gateware (Section 12), rejected: a sequential divider forms the ratio of the height to the fast peak one bit per clock, a window selects 1,024 bins, and a second histogram engine fills a second BRAM36 that OOS reads. About 300 LUTs and one BRAM36 for a one-dimensional histogram that OOS builds from the list-mode records at no cost. Script: `scripts_archive/flow_mca.py`.*

**The DP5G, the family's processor for scintillators.** The DP5G takes a photomultiplier's anode current itself, not
a preamplifier's output (DP5G User Manual, Rev A1, March 2016, Sections 4.1 and 5.1, p. 6): its first stage is a
charge amplifier, C48 = 6800 pF in parallel with R24 = 453 Ω behind 100 Ω and a clamp diode, which integrates each
current pulse into a step of $Q/C_F$ that decays with 3.2 µs by the manual's text ($R_{24}C_{48}$ = 3.08 µs), or
1.6 µs as a build option, followed by coarse gains from 1.6 to 6.5, a narrower range than the DP5's since the
photomultiplier's voltage covers the rest. Its example gives 18 mV for 662 keV in NaI(Tl) at a photomultiplier gain
of $10^{5}$ (p. 7). The processing is the DP5's, with two additions for scintillators (p. 15): a correction of the
scintillator's own exponential decay, one time constant, 230 ns for NaI(Tl), which brings the slow output closer to a
trapezoid and narrows and raises the fast pulse; and a pile-up inspection interval that the user extends beyond
$T_P + T_\text{flat}$ to cover the scintillator's tail, about 2 µs longer for NaI(Tl)'s slow component. Both come
from blocks that design B already has. The anode current into 50 Ω through a feed-through, with the correction of
Eq. (12) set to the scintillator's decay instead of a preamplifier's, turns each current pulse into a step of its
charge, which the trapezoid measures; or the DP5G's integrator copied in front of the input, with Eq. (12) set to its
decay, measured on the pulses as Step 1 sets $b$ (Section 9). The pile-up inspector's span is a register that the
host sets. The DP5G's settings carry over in time, not in samples, since 1.25 GSa/s is 62.5 times its 20 MHz.

Counted with the rules of Section 7, the one-channel image with these blocks, the streaming pulse snapshot and the
pulser, X1, takes 25,668 LUTs (55.6 %), 8 DSP48E1 (5.0 %) and 51 BRAM36 (53.7 %), and 27,618 LUTs (59.8 %) with the
SCA mode (Figure 59; `scripts_archive/mca_sca_xrf.py`).

![Figure 59](figures/flow/mca_xrf_image.png)

*Figure 59. X1, the XRF image on one channel (Section 12): the front and design B with rises up to 105 µs into 8192 channels and list mode, the fast filter on the raw samples for pile-up and rise times, the pulse selection with the reset lockout, and the SCA mode on each analysed pulse. 56 % of the LUTs and 54 % of the block RAM with the pulser, 60 % of the LUTs with the SCA mode. Script: `scripts_archive/flow_mca.py`.*

**Dead time and live time, as in the DP5.** Amptek describes the DP5's dead time with the paralyzable model (R. H.
Redus, A. C. Huber and D. J. Sperry, "Dead time correction in the DP5 digital pulse processor", 2008 IEEE Nuclear
Science Symposium Conference Record, pp. 3416–3420,
[doi:10.1109/NSSMIC.2008.4775075](https://doi.org/10.1109/NSSMIC.2008.4775075), its Eq. 1)

$$
R_\text{out} = R_\text{in}\,e^{-R_\text{in}T_\text{dead}} ,\qquad T_\text{dead} = N\,(1 + F)\,(T_P + T_\text{flat}) , \tag{35}
$$

with $N$ = 1 without pile-up rejection and 2 with it, and $F$ the threshold over the mean pulse height, the time that
the peak detection needs: 0.05 in the slow channel and 0.1 in the fast one (p. 3418). With $F$ = 0.05 and $N$ = 2
that is the PX5's rejection of pulses closer than 1.05 peaking times (PX5 data sheet, p. 2), and the output rate
peaks at

$$
R_\text{out,max} = \frac{1}{e\,T_\text{dead}} = \frac{1}{2.1\,e\,T_P} = 219\ \text{kcps}\ (T_P = 0.8\ \mu\text{s}) ,\qquad 6.8\ \text{kcps}\ (T_P = 25.6\ \mu\text{s}) \tag{36}
$$

for short flat tops, which matches the peaks of the PX5's throughput chart, near 200 and 6 to 7 kcps (PX5 data sheet,
p. 4), and the paper's Figure 4. Design B's window, the span $T_s = 2\tau_r + \tau_f$ of Eq. (14), is the same within
the factor $1 + F$, so the two reach about the same output rates at the same peaking time. The paper compares four
ways of recovering the input rate against a reference detector (pp. 3419–3420, Figures 5 and 6): a live-time clock on
the slow channel is right to 1 % for losses below 40 %; the fast channel's raw count $R_\text{fast}$ to 1 % up to
100 kcps; $R_\text{fast}$ corrected with the non-paralyzable model to 1 % up to about 1 Mcps; and corrected with
Eq. (35) inverted numerically to 1 % up to 1.5 Mcps and 2 % at 2.2 Mcps, provided both channels count the same
events, with thresholds at about the same energy above the noise. Design B counts real, live and dead time and the
fast filter's triggers (Section 6), so all four are available, the corrections on the host. A fast channel of dead
time $t_f$ loses the fraction $1 - e^{-R_\text{in}t_f}$ of the pulses, 1 % at $R_\text{in} = 0.01/t_f$: 91 kcps for
the DP5's 110 ns, its 0.1 µs peaking time with $F$ = 0.1, which is the paper's limit of the raw count, and 286 kcps
for a fast filter of 35 ns, the FAST SDD's rise, where its noise allows. List mode keeps each event's time, height
and flags for the event-by-event analysis that the paper looks forward to (p. 3420).

**The detector's supply.** The PX5 also powers the detector: a bias from ±100 V to ±1.5 kV, the cooler with feedback
on the detector's temperature, and the preamplifier's ±8.5 V or ±5 V, through one 6-pin connector (PX5 data sheet,
pp. 1–2); with the DP5 board the PC5 board does the same. The scope cannot, so an XRF setup needs a detector supply
beside it.

**What it adds to the work.** Step 0 (Section 8) measures the input noise on the ranges of the table above, and
records the pulses of an ⁵⁵Fe source through the prefilter; their line width against the rise time, set against the
detector's own specification, shows the scope's share directly. The XRF image then follows Step 2 on one channel,
with the reset lockout and the rise-time window checked on recorded resets and slow pulses.

## 13. A single-channel-analyser mode for teaching labs and XRF

Why it matters: a counting lab is traditionally built from NIM modules: a single-channel analyser (SCA) that passes
the pulses whose height falls in a window, a counter and timer, a ratemeter, a coincidence unit and a multichannel
scaler. On the analysed pulses of the MCA image these functions cost little logic, so one scope can stand in for that
crate in a lab course; and the PX5 that Section 12 takes as the XRF target has eight SCA outputs, so the XRF image
asks for them as well.

**What the gateware adds to an SCA.** An SCA compares each pulse's height with a lower and an upper level, the
lower-level and upper-level discriminators (LLD and ULD), and emits a logic pulse when the height lies between them;
with the upper level open it is an integral discriminator. In the MCA image the heights are already numbers, so a
window is two comparisons on the bin of each analysed pulse, and it can be set on the spectrum, around a peak. What
the gateware has to add is the timing. A height is final only after its flat-top sample and the end of its pile-up
inspection (Section 4), so an output made at that moment would carry the shaping delay. Each window's hits are
therefore queued with the pulse's trigger time, and the logic pulse leaves at the trigger time plus a fixed delay
$D$, which the host sets longer than that analysis, a few microseconds at a rise time of 1 µs. Every output then
carries the trigger's timing, one clock of 6.4 ns behind the boxcar, or the finer times of the fast filter on the raw
samples (Section 3), and the same delay for every pulse, so a coincidence unit downstream sees them in step. The
PX5's own oscilloscope traces show its SCA pulses after the incoming-count pulses of the same events (data sheet,
p. 3).

**T1, SCAs in the FPGA (chosen).** Every function sits beside design B and takes its analysed pulses (Figure 60):

- *Windows.* Eight, as on the PX5 (data sheet, p. 2), each on any channel, with its LLD, its ULD and a 32-bit
  counter.
- *Outputs.* `AUX OUT` on every model, one FPGA output behind a 3.3 V buffer (main note Section 5.12), and on the S
  models `AFG OUT` through the DAC stage, whose high gear reaches 7.45 Vpp into 50 Ω (main note Eq. 38): enough for a
  TTL level into a high impedance or the −0.8 V of NIM fast logic into 50 Ω, with edges set by the generator's
  reconstruction filter, flat to 25 MHz (main note Section 5.11). Each output takes one source, an SCA, an OR of
  several, every incoming pulse, pile-up, the scaler's dwell tick, a coincidence or the gate, like the PX5's two
  digital outputs with settings such as INCOMING_COUNT, PILEUP and MCS_TIMEBASE (data sheet, p. 2), and a width that
  the host sets.
- *Counters and presets.* Incoming pulses (the fast trigger), accepted, piled-up and clipped pulses, each window's
  hits and an external input, with presets on real or live time and on the counts of a window, as the PX5 presets
  time, total counts and the counts in a region or a channel (data sheet, p. 2). OOS shows them as a counter and
  timer and as a ratemeter.
- *Multichannel scaling (MCS).* The counts of one source in successive dwell times go into the histogram memory,
  which then holds counts against time instead of height, for half-lives or a source's decay. A 40-bit dwell timer at
  156.25 MHz reaches $2^{40}/156.25\ \text{MHz} = 7{,}037$ s per dwell, against the PX5's 10 ms to 300 s (data sheet,
  p. 2).
- *Inputs.* An external gate and an external count input, as on the PX5 (MCA_GATE and EXTERNAL_COUNTER, data sheet,
  p. 2). On the DHO900 they can come from the logic-analyser port, whose 16 inputs D0–D15 the stock firmware offers
  as trigger sources (DHO900 data sheet DSA37101-1110, p. 10), if an own image reaches those pins (Section 10); on a
  model without that port, from a spare analog channel with a threshold.

**Coincidences.** In the two-channel mode, 625 MSa/s on each channel, a coincidence is counted when the trigger times
of two accepted pulses, each in its window, lie within a resolving time $\tau_c$ that the host sets from one clock
up. A pulse of channel 1 then meets an unrelated pulse of channel 2 within $\pm\tau_c$ with the probability
$2\tau_c n_2$ for $\tau_c n_2 \ll 1$, so chance coincidences come at the rate

$$
n_\text{acc} = 2\,\tau_c\,n_1 n_2 = 2 \times 100\ \text{ns} \times 10^{3}\ \text{s}^{-1} \times 10^{3}\ \text{s}^{-1} = 0.2\ \text{s}^{-1} \tag{37}
$$

for $\tau_c$ = 100 ns and $10^{3}$ pulses a second in each window. The same logic with one channel's times delayed by
much more than $\tau_c$ counts the chance coincidences alongside, as a delayed-coincidence unit does, so the true
rate is the difference. A flag in the list-mode record and a gate on the histogram give coincidence-gated spectra.

**What T1 costs.** By the rules of Section 7 it takes 1,950 LUTs and 1,550 flip-flops, no DSP slice and no block RAM,
since the scaler writes into the histogram memory (`scripts_archive/mca_sca_xrf.py`). M1 with the clip monitor, the
clipped-pulse logic and the streaming snapshot goes from 63.9 % to 68.1 % of the LUTs and still fits.

![Figure 60](figures/flow/mca_sca_fpga.png)

*Figure 60. T1, SCAs in the FPGA, chosen (Section 13): eight windows on design B's analysed heights, each with a counter; a queue that releases each hit at the pulse's trigger time plus a fixed delay, as a logic pulse on `AUX OUT` (every model) or `AFG OUT` (S models); counters with presets, multichannel scaling into the histogram memory, and the coincidence of two channels with its accidentals, read by OOS as a counter and timer, a ratemeter and a scaler plot. External gate and count inputs come from the DHO900's logic-analyser port or a spare channel. 1,950 LUTs, no DSP slice, no block RAM. Script: `scripts_archive/flow_mca.py`.*

**T2, the same on the host (limited).** Every analysed pulse already leaves as a list-mode record with its time and
height (Eq. (20)), so OOS can apply any number of windows, count, scale and find coincidences in software, with no
gateware beyond list mode (Figure 61). Its results arrive only after the stream's buffering and the DMA, though, so
they cannot drive a logic output in step with the pulses. It suits a lab that only counts, and it checks T1.

![Figure 61](figures/flow/mca_sca_host.png)

*Figure 61. T2, SCAs on the host, limited (Section 13): design B's list-mode records go through the stream formatter and the PCIe DMA to OOS, which applies any number of windows, counts, scales and finds coincidences in software. No new gateware, but no logic output in step with the pulses. Script: `scripts_archive/flow_mca.py`.*

**T3, the shaped pulse on an analog output (open).** On the S models the DAC stage can play the trapezoid, or a
semi-Gaussian computed from the same samples, on `AFG OUT`, so that a lab's own SCAs, MCAs and counters take the
scope's digital shaping as they would a spectroscopy amplifier's output (Figure 62). The PX5's DAC output, 0 to 1 V,
does the same for viewing its shaped pulses (data sheet, p. 2). The generator's filter, flat to 25 MHz (main note
Section 5.11), passes shaped pulses of a microsecond unchanged; the design stays open because it serves only labs
that keep their NIM modules, and only the S models.

![Figure 62](figures/flow/mca_sca_shaped.png)

*Figure 62. T3, the shaped pulse on `AFG OUT`, open (Section 13): design B's trapezoid, or a semi-Gaussian from the same samples, through the DAC stage of the S models to a lab's own SCAs, MCAs and counters, up to ±3.7 V into 50 Ω (main note Eq. 38). Script: `scripts_archive/flow_mca.py`.*

**What a lab course gets.** Ortec's classic laboratory manual, AN34 "Experiments in Nuclear Science", lists what such
a crate served (its table of contents): a single-channel analyser (Experiment 1.3); counting statistics, the
inverse-square law, absorption, half-lives and resolving-time corrections (2.2–2.6); gamma spectroscopy with a linear
gate, and sum peaks (3.8, 3.9); fast coincidences with a time-to-amplitude converter and absolute activity by
coincidences (9.1–9.3); Compton scattering by coincidence (10.3); X-ray fluorescence (12); the gamma-gamma
coincidences of ²²Na by overlap, by a linear gate and by a time-to-amplitude converter (13.1–13.3); and nuclear
lifetimes by delayed coincidence (14). T1 covers the counting experiments with its counters, timer and scaler, the
gated spectra with its coincidence flag and histogram gate, and the chance coincidences with Eq. (37); the
time-to-amplitude converter is the time tagger's histogram of time differences (tagging plan), and the X-ray
fluorescence is Section 12. The pulse-shape methods of Section 11 add experiments beyond these.

**What it adds to the work.** Step 0's pulser (Section 8) checks T2 at once: lines of known height land in the
windows that hold them. T1 then follows Step 3: the pulser's Poisson train at known heights must give the same window
counts on the counters as T2 on the host, an MCS of a pulser whose rate changes in steps must show the steps, and two
independent sources, one per channel, must give the accidental rate of Eq. (37).
