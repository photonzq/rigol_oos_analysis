# A lock-in amplifier with an external reference on a second channel: implementation plan for the DHO800/DHO900

This note plans FPGA gateware that turns a DHO800/DHO900 into a dual-phase lock-in amplifier whose reference arrives
on a second input channel, as a sine or a TTL square, in the way a commercial lock-in takes an external reference.
The signal is demodulated at the reference frequency or at one of its harmonics into the in-phase and quadrature
components $X$ and $Y$, filtered with a settable time constant, and delivered as analog voltages and as a gap-free
stream. The design point is a reference near 5 MHz, the upper limit of a Zurich Instruments MFLI with its 5 MHz
option, with $X$ and $Y$ available at up to 4.88 MSa/s. No gateware exists; every number is a design estimate or a
model result unless a source says otherwise.

The note builds on the DDC plan, `DDC_and_hires_implementation_plan.md`: its decimation chain (Section 2), the ways
out of the FPGA and their limits (Section 4), the counting rules behind the resource figures (Section 6.1), the moves
that save LUTs (Section 6.3) and the basic preview scope (Section 6.4). The hardware is described in the main note,
`OOS_lockin_watch.md`: the parts (Section 2.2), the first sketch of a lock-in with its reference (Section 5.8), the
generator's DAC (Sections 5.5, 5.9 and 5.11), the ADC's noise and distortion (Sections 5.10 and 5.13) and what
commercial lock-ins offer (Section 5.12). Equation numbers here are local to this note.

## 1. What the instrument should do

Why it matters: the targets come from what a commercial dual-phase lock-in with an external reference offers, so the
design can be judged against one.

- **The reference on a second input.** Any two of the four channels run together at 625 MSa/s each (OOS
  `docs/protocols/horizontal-config.md`, Section 1.1: channel masks 3, 5, 6, 9, A and C), so the reference can sit
  on CH2 while CH1 carries the signal. The scope has no reference input of its own (main note Section 5.12).
- **Around 5 MHz, and above.** The request's "5M" is read as a reference frequency near 5 MHz. The design works from
  a few hertz up to the front end's bandwidth, below and above the real front's window of about 28 MHz (Section 3),
  but calibration and noise get harder with frequency (Section 4).
- **Dual-phase outputs.** $X$ and $Y$, and from them the magnitude $R$ and the phase $\Theta$, at the reference
  frequency $f_r$ or at a harmonic $n f_r$, with a settable phase offset.
- **Time constants and slopes as on a commercial lock-in**: from below a microsecond to far beyond any practical
  measurement, with 6 to 48 dB per octave.
- **$X$ and $Y$ at up to about 5 MSa/s**, gap-free: 4.88 MSa/s with a band of 3.9 MHz, for fast records of phase
  and amplitude. This covers the other reading of "5M".
- **Analog outputs.** $X$ on the generator's DAC of the S models and $Y$ on AUX OUT; on an MHO900 with its generator,
  both on its two channels.
- **An image of its own with the basic preview scope** (DDC plan Section 6.4), sharing its shell with the other
  feature images.

"Dual-phase" describes what each demodulator gives, $X$ and $Y$ at once. A lock-in with two signal inputs, as the
HF2LI or an MFLI with its MF-MD option offer, needs a third channel here: the four-channel mode gives up to three
signals with one reference, at 312.5 MSa/s each (design point L5 of Section 6).

**What a commercial instrument offers.** The MFLI is the closest match in frequency, the Moku lock-ins in
architecture, since they also digitise at a high rate and demodulate in an FPGA.

| | Zurich Instruments MFLI with the MF-F5M option | Moku:Pro lock-in | Moku:Delta lock-in | This plan (estimates) |
|---|---|---|---|---|
| Demodulation frequency | DC to 5 MHz (500 kHz without the option) | 1 mHz to 600 MHz | 1 mHz to 2 GHz | about 6 Hz to the front end's bandwidth (Sections 2 and 3) |
| External reference | 1 Hz to 5 MHz through a PLL; lock time typically below max(100 cycles, 1.2 ms) | through a PLL, multiplied by 0.125 to 250 | the same | any second channel; from its phase directly, or through a PLL that locks in about 170 periods below 1 MHz and 0.12 ms above (Sections 2 and 9) |
| Harmonics | 1 to 1023 | up to the 250th, down to 1/8 | the same | 1 to 1023, and in the PLL mode any fraction $m/k$ with $m, k \le 1023$ (Section 10) |
| Time constants | 337 ns to 250 s, 6 to 48 dB/oct | 12.8 ns to 0.215 s, 6 to 24 dB/oct | the same | 0.41 µs and up, 6 to 48 dB/oct (Section 3) |
| Input noise | typically 2.5 nV/√Hz above 1 kHz, on the 1 and 3 mV ranges | 30 nV/√Hz at 100 Hz | below 10 nV/√Hz | 0.61 nV/√Hz per mV/div from the ADC side; the front end's own is not measured (Section 4) |
| Dynamic reserve | up to 120 dB | above 120 dB | above 120 dB | 134 dB in 1 Hz for white noise; spurs of −47 to −77 dBc (Section 4) |
| Analog outputs | 4 auxiliary outputs, 18 bit, 612 kSa/s, ±10 V, 200 kHz | (not in the lock-in data sheet) | (not in the lock-in data sheet) | the DAC, 14 bit at 156.25 MSa/s, on the S models; AUX OUT (Section 5) |
| Data to a computer | 200 kSa/s for all demodulators over 1 GbE | continuous acquisition up to 1 MSa/s | continuous up to 10 MSa/s | 4.88 MSa/s complex over USB, PCIe or DDR3; 2.9 MSa/s over Ethernet (Section 5) |

Sources: the MFLI user manual's specifications (Tables 2, 3, 8 and 14, saved as
`sources/zurich/pages/mfli_user_manual_spec.html`) and Zurich Instruments' MF-F5M page (`sources/zurich/pages/`),
which lists the option as a software key at USD 3,660, the US price as saved on 25 November 2026; Liquid
Instruments' lock-in data sheets for the Moku:Delta and Moku:Pro (pages 1 and 2 of
`sources/moku/DS_Lock-in_Amplifier.pdf`).

## 2. Taking the reference's phase from the second channel

Why it matters: a lock-in with an external reference must know the reference's phase at every signal sample. How it
gets that phase decides the accuracy, the time to lock and the cost.

**One oscillator, two identical chains** (Figure 1). Let the signal on CH1 carry a component at the $n$-th harmonic of the
reference on CH2,

$$
s(t) = A_s \cos(2\pi n f_r t + \varphi_s) ,\qquad r(t) = A_r \cos(2\pi f_r t + \varphi_r) + \ldots , \tag{1}
$$

where $A_s$ and $A_r$ are amplitudes, $\varphi_s$ and $\varphi_r$ phases, and the dots stand for the reference's
own harmonics, as in a square wave. One numerically controlled oscillator (NCO) runs at $f_0$, close to $f_r$, with
the phase $\theta_0(t) = 2\pi f_0 t$. The signal is mixed with $e^{-i n \theta_0}$ and the reference with
$e^{-i\theta_0}$, from oscillators that share or replicate one phase accumulator, and both pass through identical
decimation chains (Section 3 gives the two ways to build them). With the offset $\Delta f = f_r - f_0$ inside the
chains' flat band, they deliver at the output rate $f_\text{out}$

$$
S(t) = \frac{A_s}{2}\, e^{i(2\pi n \Delta f\, t + \varphi_s)} ,\qquad
R(t) = \frac{A_r}{2}\, e^{i(2\pi \Delta f\, t + \varphi_r + 2\pi f_r \Delta t_s)} , \tag{2}
$$

where $\Delta t_s$ is the time by which the reference channel samples later than the signal channel, and the chains'
common delay is absorbed in $t$. The stagger exists because, by OOS's reading of the calibration mapping, the even
ADC cores sample the lower channel of a pair and the odd cores the higher one (OOS `docs/protocols/adc-mode.md`,
Section 3.2), so the two channels' samples alternate at 0.8 ns. The reference's angle, with the stagger removed, and
the demodulated signal are then

$$
\hat\theta_r = \arg R - 2\pi f_0 \Delta t_s ,\qquad
Z = S\, e^{-i n \hat\theta_r} = \frac{A_s}{2}\, e^{i(\varphi_s - n\varphi_r)}\, e^{-i 2\pi n \Delta f \Delta t_s} . \tag{3}
$$

The NCO's offset and drift, the chains' delay and gain, and for $n = 1$ even the NCO's own table errors appear in
$S$ and $R$ alike and drop out. What remains is the last factor, which for $n = 1$ is
$2\pi \times 1\ \text{kHz} \times 0.8\ \text{ns} = 5.0\ \mu\text{rad}$ per kilohertz of offset; the frequency
tracking below either keeps it small or removes it with its measured $\Delta f$. Equivalently,
$Z = S\,(R^*/\lvert R\rvert)^n$ (Figure 2): the ratio of the main note's Eq. (6), used there for the stock I/Q unit with an
external reference and for the Bode plot. The outputs in volts rms, as commercial lock-ins give them, are

$$
X + iY = \sqrt{2}\, k_V\, Z\, e^{-i\varphi_\text{off}} ,\qquad
R_\text{out} = \sqrt{X^2 + Y^2} ,\qquad \Theta = \operatorname{atan2}(Y, X) , \tag{4}
$$

with $k_V$ the volts per code of the signal channel's range and $\varphi_\text{off}$ the user's phase offset plus the
calibration of Section 4. Figure 1 shows the blocks.

![Figure 1](figures/lockin_block_diagram.png)

*Figure 1. The external-reference lock-in with front A of Section 3, the default. Signal (blue) and reference (green)
are mixed by NCOs at $n f_0$ and $f_0$, started together (one for $n = 1$), and pass through identical decimators; the
reference's angle, with the 0.8 ns sampling stagger removed, rotates the signal; a time-constant filter makes $X$ and
$Y$. The frequency tracking (purple) keeps the NCOs near the reference. The results go to the stream formatter and to
the analog outputs (red). Front B replaces the mixers and decimators by a real front shared by both channels and one
back end per channel. Script: `scripts_archive/lockin_extref_block_diagram.py`.*

![Figure 2](figures/flow/lockin_ratio.png)

*Figure 2. The ratio form of the demodulation, $Z = S\,(R^*/\lvert R\rvert)^n$, which Section 2 gives as an equivalent of Eq. (3) and which the main note's Eq. (6) uses for the stock I/Q unit with an external reference and for the Bode plot. The signal and reference chains are those of Figure 1; the conjugated reference, divided by its magnitude and raised to the power $n$, multiplies the signal, and the gain to volts of Eq. (4) and the time-constant filter of Section 3 follow. The plan states the form as an equivalent without saying how it would be built or what it costs; Section 6 counts the two CORDICs instead. Script: `scripts_archive/flow_lockin.py`.*

**Why the reference must be clean before its phase is taken.** Eq. (2) holds only if the chains have removed
everything but the fundamental. Mixing a real reference with $e^{-i\theta_0}$ also produces its negative-frequency
image at $-(f_r + f_0) \approx -2 f_r$, and its harmonics land at $(k-1) f_r$ and $-(k+1) f_r$. If the image stays
inside the chain's band, then with $f_0 = f_r$

$$
R(t) = \frac{A_r}{2}\left[e^{i\varphi_r} + e^{-i\varphi_r} e^{-i 4\pi f_r t}\right]
= A_r \cos(2\pi f_r t + \varphi_r)\, e^{-i 2\pi f_r t} , \tag{5}
$$

whose magnitude passes through zero twice per period while its angle jumps by $\pi$. The rotation by $\hat\theta_r$
then multiplies the signal by the sign of the reference instead of demodulating it, and for $n = 1$ the time-averaged
result is real:

$$
\bar Z = \frac{2}{\pi}\, A_s \cos(\varphi_s - \varphi_r) . \tag{6}
$$

$Y$ is lost, as in a rectifying phase detector (Figure 3). The same happens to the product $S R^*$ (Figure 4) if both images remain,
because the product of the two images lands at zero frequency. So the chains must stop the image, which they do from
$0.6 f_\text{out}$ on with at least 63 dB (DDC plan Section 6.3, half-band stop band). That sets the rule

$$
2 f_r \ge 0.6\, f_\text{out}\ \Rightarrow\ f_\text{out} \le 3.3\, f_r\quad\text{(sine or symmetric square)} ,\qquad
f_r \ge 0.6\, f_\text{out}\quad\text{(a reference with even harmonics)} , \tag{7}
$$

the second because a second harmonic lands at $+f_r$. For $f_r$ = 5 MHz, any chain up to 16.7 MSa/s qualifies, and
the 4.88 MSa/s of $R_\text{CIC} = 16$ does with a factor of 3.4 to spare. Lower references need slower chains:

| $R_\text{CIC}$ | $f_\text{out}$ | Lowest $f_r$, sine or symmetric square | Lowest $f_r$ with even harmonics |
|---|---|---|---|
| 16 | 4.88 MSa/s | 1.46 MHz | 2.93 MHz |
| 64 | 1.22 MSa/s | 366 kHz | 732 kHz |
| 256 | 305 kSa/s | 91.6 kHz | 183 kHz |
| 1024 | 76.3 kSa/s | 22.9 kHz | 45.8 kHz |
| 4096 | 19.1 kSa/s | 5.72 kHz | 11.4 kHz |
| 4096, then 32 | 596 Sa/s | 179 Hz | 358 Hz |
| 4096, then 1024 | 18.6 Sa/s | 5.6 Hz | 11.2 Hz |

The last two rows use a second decimator of the same kind after the first, time-shared over the four streams
(Section 3; Figure 5), which reaches the chopper frequencies of optical experiments. Because the chains remove the signal's
image as well, at $-2n f_r$, the time-constant filter never sees the $2f$ ripple of a simple lock-in (Figure 6), and it can be as
short as the chain allows even close to the reference period; the MFLI adds a sinc filter for that case (its user
manual, Lock-in tab). Other components of the signal at multiples of $f_r$ that stay inside the band are removed by
the time-constant filter, as in any lock-in.

![Figure 3](figures/flow/lockin_wide.png)

*Figure 3. A chain too wide for the reference, the case that Eq. (7) rules out: with $f_\text{out} > 3.3\, f_r$ for a sine or symmetric square, or $f_r < 0.6\, f_\text{out}$ for a reference with even harmonics, the reference's image at $-2 f_r$ stays in the band. $R$ then passes through zero twice per period and its angle jumps by $\pi$ (Eq. 5), so the rotation multiplies the signal by the sign of the reference, and for $n = 1$ the time average $\bar Z = (2/\pi)\, A_s \cos(\varphi_s - \varphi_r)$ is real (Eq. 6): $Y$ is lost, as in a rectifying phase detector. In the model a 100 kHz sine reference through the 4.88 MSa/s chain follows Eq. (6) to within $0.0084\,A_s$, with phase errors of up to 1.26 rad, while the 305 kSa/s chain gives 5 nrad (Section 2, Figure 7b). Script: `scripts_archive/flow_lockin.py`.*

![Figure 4](figures/flow/lockin_conj.png)

*Figure 4. The plain product $S R^*$ as the phase detector, drawn for chains that are too wide. When both the signal's image at $-2n f_r$ and the reference's at $-2 f_r$ stay in the band, the product of the two images lands at zero frequency, and the same happens as with the rotation of Eqs. (5) and (6): $Y$ is lost. The plan names the product only for this case (Section 2), from which it concludes that the chains must stop the images, from $0.6 f_\text{out}$ on with at least 63 dB, the rule of Eq. (7). Script: `scripts_archive/flow_lockin.py`.*

![Figure 5](figures/flow/lockin_lfx.png)

*Figure 5. The low-frequency extension for references below about 6 kHz: after the chain with $R_\text{CIC} = 4096$, at 19.1 kSa/s, a second decimator of the same kind, a CIC and a half-band time-shared over the four streams $S$ and $R$ in $I$ and $Q$, divides by up to 1024 more. Dividing by 32 gives 596 Sa/s and by 1024 gives 18.6 Sa/s, for references down to 179 Hz and 5.6 Hz as a sine or symmetric square, or 358 Hz and 11.2 Hz with even harmonics (Eq. 7 and the table of Section 2), which reaches the chopper frequencies of optical experiments. It takes 268 LUTs, 148 flip-flops, 1 DSP slice and 0.5 BRAM36 and is counted in the lock-in core of every design point (Sections 3 and 6). Script: `scripts_archive/flow_lockin.py`.*

![Figure 6](figures/flow/lockin_simple.png)

*Figure 6. A simple lock-in, which the plan names only for comparison, against this plan's demodulation; the plan gives no blocks for it, so it is drawn as the signal times the reference's oscillator followed directly by the time-constant filter. Its filter has to remove the $2f$ ripple and cannot be short near the reference period, for which the MFLI adds a sinc filter; here the chains remove the signal's image at $-2n f_r$, so the filter never sees the ripple and can be as short as the chain allows (Section 2). Script: `scripts_archive/flow_lockin.py`.*

**What the model shows.** `scripts_archive/lockin_extref_model.py` runs Eqs. (1)–(3) in floating point with the
two-channel mode's numbers: 625 MSa/s per channel, the 0.8 ns stagger, the four-sample boxcar, the five-stage CIC
and the 47-tap half-band. The boxcar is front A's first stage of Section 3; front B's differs, but it is the same
for both channels, so the checks hold for it as well. They are:
- A 5 MHz square reference 1.2345 kHz away from the NCO, without noise: the phase comes out within
  $1.4\times10^{-12}$ rad of Eq. (3), including the predicted 6.2 µrad of the stagger term, and the amplitude within
  $1.2\times10^{-7}$. The harmonic $n = 2$ comes out as exactly.
- White noise of −49.2 dBFS per sample on both channels: 73.4 µrad rms of phase noise behind a fourth-order filter
  with $\tau$ = 1 µs, against 72.9 µrad from Eq. (16) of Section 4, within the statistical uncertainty of 3.4 µrad.
- A 100 kHz sine reference: through the 4.88 MSa/s chain, which Eq. (7) rules out, the output follows Eq. (6) to
  within $0.0084\,A_s$, and its phase is off by up to 1.26 rad; through the 305 kSa/s chain the phase error is
  5 nrad at every phase difference (Figure 7).

![Figure 7](figures/lockin_model_check.png)

*Figure 7. The model of Eqs. (1)–(3). (a) Phase error of the output for a 5 MHz square reference and a full-scale
signal, both with −49.2 dBFS of white noise per sample, through the 4.88 MSa/s chain and a fourth-order filter with
$\tau$ = 1 µs, against the standard deviation predicted by Eq. (16). (b) Measured against true phase difference for a
100 kHz sine reference: the 305 kSa/s chain follows the truth, while through the 4.88 MSa/s chain the reference's
image rectifies the signal and the phase sticks to 0 or 180° (Eqs. 5 and 6). Script:
`scripts_archive/lockin_extref_model.py`.*

**Keeping the oscillator near the reference.** Eq. (3) needs $\Delta f$ only inside the band,
$\lvert n\Delta f\rvert < 0.4 f_\text{out}$, so the NCO has to be near the reference, not locked to it (Figure 8). Two pieces do
that.
- *Acquisition by counting crossings.* Comparators with hysteresis count the reference's crossings, $N_x$ of them in
  a gate of $2^g$ clocks. Since the NCO's step $K$ counts in units of $f_\text{ADC}/2^{48}$ with $f_\text{ADC}$ =
  1.25 GHz (DDC plan Eq. 1) and $f_\text{clk} = f_\text{ADC}/8$,

  $$
  K = 2^{48}\,\frac{\hat f_r}{f_\text{ADC}} = 2^{48}\,\frac{N_x f_\text{clk}}{2 \cdot 2^{g} f_\text{ADC}}
  = N_x\, 2^{44-g} , \tag{8}
  $$

  a shift without a division. A count wrong by one crossing misses by $f_\text{clk}/2^{g+1}$, so a gate of
  $2^{7}$ clocks, 0.82 µs, already lands within 0.61 MHz, inside the 4.88 MSa/s chain's ±1.95 MHz; slow
  references need gates of a few periods.
- *Tracking from the rotation of R.* Once inside the band, the change of $\hat\theta_r$ per output sample measures
  the remaining offset,

  $$
  \Delta\hat f = \frac{f_\text{out}}{2\pi}\,\big(\hat\theta_r[k] - \hat\theta_r[k-1]\big) , \tag{9}
  $$

  averaged over many samples and fed back into $K$ by a slow integrating loop, a frequency-locked loop (FLL). Its
  dynamics never enter $Z$: whatever $\Delta f$ is at a given moment, Eq. (3) removes it, so the loop only has to
  keep the reference in the band. With the angles held as 32-bit integers, the wrap-around at $2\pi$ costs nothing.

Locking therefore takes a gate of a few periods, the chain's settling of about $13/f_\text{out}$ (DDC plan Eq. 15)
and a few FLL updates: at 5 MHz, by estimate, tens of microseconds, against the MFLI's typical 1.2 ms at that
frequency. Slow references take of the order of 10 to 20 periods. A lock indicator reports lock while $\lvert R\rvert$
from the vectoring CORDIC of Section 3 stays above a host-set level and $\lvert n\Delta\hat f\rvert$ of Eq. (9) within
a host-set range inside the band, both for a host-set time.

![Figure 8](figures/flow/lockin_acq_fll.png)

*Figure 8. Acquisition and tracking of the reference frequency (Section 2). Comparators with hysteresis count the crossings of the raw CH2 samples, four per clock, in a gate of $2^g$ clocks, and the count sets the NCO's step without a division, $K = N_x\, 2^{44-g}$ (Eq. 8): a gate of $2^7$ clocks, 0.82 µs, lands within 0.61 MHz, inside the 4.88 MSa/s chain's ±1.95 MHz. From then on the frequency-locked loop measures the change of $\hat\theta_r$ per output sample (Eq. 9), averages it and corrects $K$ through a slow integrating loop whose dynamics never enter $Z$; locking takes, by estimate, tens of microseconds at 5 MHz against the MFLI's typical 1.2 ms, and of the order of 10 to 20 periods for slow references. Section 6 counts 276 LUTs for the acquisition, 228 LUTs and 2 DSP slices for the tracking and 84 LUTs for a lock indicator, which compares $\lvert R\rvert$ and $\Delta\hat f$ with host-set limits (Section 2). Script: `scripts_archive/flow_lockin.py`.*

**Harmonics.** The signal's NCO for $n f_0$ is a second phase accumulator with the step $nK$, started together
with the first, so that its phase stays exactly $n$ times the first one's in integer arithmetic. The angle
$\hat\theta_r$ is multiplied by $n$ modulo $2^{32}$ in a DSP slice. With front A any $n$ from 2 to 1023 costs that
accumulator with four lanes of folding and tables of its own (Sections 3 and 6); with front B it costs nothing, since
each back end has its own NCO, on which $n$ changes only the step. Fractions $m f_r/k$, such as the $f_r/8$ that the
Moku's PLL offers, need the unwrapped angle, i.e. counted turns, and with them the PLL mode; Section 10 plans them.

**A digital PLL instead.** The commercial instruments steer the oscillator onto the reference with a
phase-locked loop: the MFLI uses a second demodulator as its phase detector (MFLI user manual, Lock-in tab), and the
Moku lock-ins offer an external mode through a PLL with a frequency multiplier of 0.125 to 250 (their lock-in data
sheets). Here a PLL (Figure 9) is the same hardware plus a proportional-integral path from
$\hat\theta_r$ to $K$ (Section 6 counts it). It adds:
- an NCO that follows the reference's phase, which a phase-locked output needs (Section 5);
- reference noise filtered to the loop bandwidth instead of the chain's band, which matters only for a weak, noisy
  reference;
- fractions $m f_r/k$ of the reference (Section 10).

It costs a loop design that must hold from hertz to megahertz, a lock time, and a tracking error that, unlike the FLL,
does enter the result unless Eq. (3) is still applied on top. The loop's delay is the chain's
$13/f_\text{out}$ = 2.662 µs and its 0.26 µs of pipeline (Eq. 12) plus one angle of 32 clocks, 0.205 µs, together
3.13 µs at 4.88 MSa/s; the output filter's 14 ns in Eq. (12) lies outside the loop. By the main note's Eq. (43),
$f_c = 1/(8\tau)$, that allows about 40 kHz for a loop with one integrator; a proportional-integral loop with 45° of
margin crosses over at 27.5 kHz (Section 9). The plan therefore takes the reference's phase directly (Eq. 3) with the
FLL as the default, and keeps the PLL as a mode of the same hardware, which Section 9 works out.

![Figure 9](figures/flow/lockin_pll.png)

*Figure 9. The PLL mode: the same hardware plus a proportional-integral path from $\hat\theta_r$ to $K$, so that the NCOs follow the reference's phase. Variant (a) applies the rotation of Eq. (3) on top, which removes the loop's tracking error; variant (b) uses the loop alone, and its tracking error, unlike the FLL's, enters the result. The loop's delay, the chain's 2.662 µs + 0.26 µs plus one angle of 0.205 µs, is 3.13 µs at 4.88 MSa/s, which by the main note's Eq. (43) allows about 40 kHz with one integrator and 27.5 kHz for the proportional-integral loop of Section 9 with 45° of margin; the plan takes the reference's phase directly with the FLL as the default and keeps the PLL as a mode of the same hardware, for a phase-locked output, a weak and noisy reference or fractions of $f_r$ (Sections 9 and 10). Script: `scripts_archive/flow_lockin.py`.*

**A TTL reference on a logic channel, DHO900 only.** The logic analyser's inputs reach the FPGA and are sampled at up
to 625 MSa/s (OOS `docs/protocols/la.md`; Figure 10), which would leave all four analog channels for signals. Each
rising edge takes the NCO's phase at its sample, and the unit phasor $e^{-i\theta_0(t_e)}$ at the edge's time $t_e$
replaces the reference mixer's output, zero between edges. The reference's decimator averages these pulses, and
Eq. (3) takes their angle less $\pi/2$, since the edge marks the phase $-\pi/2$ of the reference's fundamental written
as a cosine; the pulses carry every harmonic of $f_r$, so the column of Eq. (7) for even harmonics applies. A 1-bit
edge, however, is only placed to within 1.6 ns, 2.9° at 5 MHz, and averaging helps only while the reference drifts
against the sample clock; a reference that is a simple fraction of 625 MHz, such as 5.000 MHz, keeps the same error.
It also needs the logic inputs' pins. It is an option for coarse phase, not a substitute for an analog channel.
Its own delay against CH1 is measured once with the same TTL on the logic input and on CH2, and goes into
$\varphi_\text{off}$.

![Figure 10](figures/flow/lockin_logic.png)

*Figure 10. A TTL reference on a logic channel of the DHO900, which would leave all four analog channels for signals: the logic analyser's inputs reach the FPGA and are sampled at up to 625 MSa/s. A 1-bit edge is placed only to within 1.6 ns, 2.9° at 5 MHz; averaging helps only while the reference drifts against the sample clock, and a reference that is a simple fraction of 625 MHz, such as 5.000 MHz, keeps the same error. The plan calls it an option for coarse phase, not a substitute for an analog channel, and notes that it needs the logic inputs' pins (Sections 2 and 8); each rising edge takes the NCO's phase at its sample, and the reference's decimator averages the unit phasors, whose angle less $\pi/2$ is the reference's phase (Section 2). Script: `scripts_archive/flow_lockin.py`.*

## 3. The signal chain and its numbers

Why it matters: the chain decides the output rates, the time constants and the latency, and it is shared with the
DDC plan, so its costs are known.

**Two ways to build the front.** In the two-channel mode each channel delivers four samples per clock, and the first
decimation has to run at that rate. The DDC plan offers two ways to do it, and both serve this lock-in.
- *Front A, the default: two narrowband chains.* Each channel's four samples are multiplied by the NCO's sine and
  cosine, eight products summed along the DSP cascade, sixteen DSP slices for both channels, the same as one channel
  in the one-channel mode (main note Eq. 20). For $n = 1$ one NCO with four lanes feeds both mixers; for $n \ge 2$ the
  signal's mixer takes the second accumulator of Section 2, at $n f_0$ with the step $nK$ and started with the first,
  with four lanes of folding and tables of its own (Section 6). The sum is a boxcar of four samples and costs nothing
  beyond the mixers.
- *Front B: the real front at 0 Hz* (DDC plan Section 6.6, variant h; Figure 11). The digitizer's polyphase five-stage CIC
  brings every channel, as real samples and without a mixer, to one sample per clock at 156.25 MSa/s; then a back end
  per channel mixes with its own NCO, two products per clock, and decimates with the CIC and the half-band filter. It
  takes 1,750 LUTs more than front A and 12 DSP slices fewer (Section 6), and adds about 0.05 µs of delay, common to
  both channels.

![Figure 11](figures/flow/lockin_front_b.png)

*Figure 11. Front B, the option to the default front A of Figure 1: the digitizer's polyphase five-stage CIC, shared by both channels, brings every channel as real samples and without a mixer to one sample per clock at 156.25 MSa/s, and a back end per channel then mixes with its own NCO and decimates with the CIC and the half-band. It takes 1,750 LUTs more than front A and 12 DSP slices fewer and adds about 0.05 µs of delay; because it decimates real samples first, its band folds about 78.125 MHz, and a line at $156.25\ \text{MHz} - f_r$, $156.25\ \text{MHz} + f_r$ or $312.5\ \text{MHz} - f_r$ lands exactly on $f_r$, rejected only by the front's response: 143.8 dB at 5 MHz, 63.2 dB at 28 MHz and 8.6 dB at 70 MHz in the two-channel mode. The plan therefore keeps front B as the option for wide records of $X$ and $Y$ below 28 MHz that must keep out lines near 150–160 MHz, where it gives 62 dB at the band edge against front A's 37.1 dB at 4.88 MSa/s (Sections 3 and 8). Script: `scripts_archive/flow_lockin.py`.*

**For a narrowband measurement the front matters little, within a window.** The two fronts differ in where their
aliases come from, and for a lock-in the band that counts is the time-constant filter's, $B_L$, not the chain's.
- *Front A* mixes first, so whatever lands near zero frequency after its decimation to 156.25 MSa/s came from
  $f_0 + k \times 156.25$ MHz, exactly at its boxcar's nulls. Within $B_L$ of a null, DDC plan Eq. (3) with
  $\delta = B_L$ gives $\pi \times 1\ \text{kHz}/(156.25\ \text{MHz} \times 4 \sin(\pi/4)) = 7.1\times10^{-6}$, i.e.
  103 dB of rejection for $B_L$ = 1 kHz, and 63 dB, the CIC's level, only at $B_L$ = 100 kHz. This holds at any
  reference frequency. Only a wide record of $X$ and $Y$ reaches the band edge, where the boxcar gives 37.1 dB at
  4.88 MSa/s, 49.2 dB at 1.22 MSa/s and 61.2 dB at 305 kSa/s.
- *Front B* decimates the real samples first, so its band folds about 78.125 MHz: a line at
  $156.25\ \text{MHz} - f_r$, or at $156.25\ \text{MHz} + f_r$ or $312.5\ \text{MHz} - f_r$, lands exactly on $f_r$,
  where no later filter can separate it, however narrow. It is rejected only by the ratio of the front's responses at
  the two frequencies, DDC plan Eq. (24) with $R = 4$ raised to the fifth power, whatever $B_L$.

| Rejection of a line that folds onto the measurement | 5 MHz | 20 MHz | 28 MHz | 40 MHz | 50 MHz | 70 MHz |
|---|---|---|---|---|---|---|
| Front B, two-channel mode, at the folding partners | 143.8 dB | 80.0 dB | 63.2 dB | 44.1 dB | 31.1 dB | 8.6 dB |
| Front B, four-channel mode | 129.8 dB | 69.1 dB | 53.9 dB | 37.1 dB | 26.0 dB | 7.1 dB |

| Rejection of a line within $B_L$ of a null | $B_L$ = 1 Hz | 100 Hz | 1 kHz | 10 kHz | 100 kHz |
|---|---|---|---|---|---|
| Front A, two-channel mode, at any $f_r$ | 163 dB | 123 dB | 103 dB | 83 dB | 63 dB |
| Front A, four-channel mode | 160 dB | 120 dB | 100 dB | 80 dB | 60 dB |

White noise costs nothing in either front: what folds in adds only the square of these factors to the noise already
in the band. A discrete line does cost: a harmonic of the signal or of a square reference, an interferer, a spur. So:
- *Below about 28 MHz the two fronts are equivalent for a narrowband measurement*, both far beyond the ADC's own spurs
  of −68 to −77 dBc (main note Section 5.13). Front B is better only at the band edge of a wide record of $X$ and $Y$,
  62 dB against 37.1 dB at 4.88 MSa/s.
- *Above about 28 MHz only front A works*, up to the front end's bandwidth. Front B would need the input to be free of
  lines at the folding partners.

Front A is therefore the default, and front B the option for wide records of $X$ and $Y$ below 28 MHz that must keep
out lines near 150–160 MHz. The analog front end matters little for a narrowband reference as well. In the
two-channel mode the front end's bandwidth stays below the channel's Nyquist frequency of 312.5 MHz, so the 20 MHz
limit is not needed against aliasing, and it would add a phase that the calibration then has to carry, 14° at 5 MHz
if it were a first-order filter (a condition, not a measurement). In the four-channel mode it keeps aliasing at the
ADC out (DDC plan Section 3), and the reference's channel needs that as much as the signals': all four channels take
the same analog setting, the limit while $f_r$ stays below about 20 MHz and above that an external filter that removes
the content above 156.25 MHz. The phase between the channels then stays one constant, which the calibration of
Eq. (18) takes in the same setting. Figure 12 shows both modes.
`scripts_archive/lockin_extref_numbers.py` computes both tables.

![Figure 12](figures/flow/lockin_bwl.png)

*Figure 12. The scope's 20 MHz limit in the two channel modes. In the two-channel mode the front end's bandwidth stays below the channel's Nyquist frequency of 312.5 MHz, so the limit is not needed against aliasing, and it would add a phase that the calibration has to carry, 14° at 5 MHz if it were a first-order filter (a condition, not a measurement). In the four-channel mode, at 312.5 MSa/s per channel, it keeps aliasing at the ADC out of all four channels, the reference's included, and Step 5 turns it on there while $f_r$ stays below about 20 MHz; above that an external filter on every channel removes the content above the channel's Nyquist frequency of 156.25 MHz, below which the reference has to stay, and the calibration of Eq. (18) is taken in the same setting (Sections 3, 4 and 7). Script: `scripts_archive/flow_lockin.py`.*

**The decimation.** In either front the chain ends with a five-stage CIC with rate change $R_\text{CIC}$ at
156.25 MHz and the half-band filter, giving $f_\text{out} = f_\text{clk}/(2R_\text{CIC})$ (DDC plan Eq. 4). The
compensation of the CIC's droop is not needed: the droop is common to both chains and drops out of Eq. (3), and the
time-constant filter is narrower than the band (DDC plan Section 6.3). For references below about 6 kHz, a second
decimator of the same kind, time-shared over the four streams $S$ and $R$ in $I$ and $Q$, divides by up to 1024 more
(Section 2, table).

| $R_\text{CIC}$ | $f_\text{out}$ | Flat band, $0.8 f_\text{out}$ | SNR of a full-scale sine in the band (Eq. 13) | Time constants, $2/f_\text{out}$ to $2^{24}/f_\text{out}$ | $X$ and $Y$, 16+16 bit |
|---|---|---|---|---|---|
| 16 | 4.88 MSa/s | 3.91 MHz | 68.2 dB | 0.41 µs to 3.4 s | 19.5 MB/s |
| 64 | 1.22 MSa/s | 977 kHz | 74.3 dB | 1.6 µs to 14 s | 4.9 MB/s |
| 256 | 305 kSa/s | 244 kHz | 80.3 dB | 6.6 µs to 55 s | 1.2 MB/s |
| 1024 | 76.3 kSa/s | 61.0 kHz | 86.3 dB | 26 µs to 220 s | 0.31 MB/s |
| 4096 | 19.1 kSa/s | 15.3 kHz | 92.3 dB | 0.10 ms to 880 s | 76 kB/s |

The upper limit of the time constant comes from keeping 24 bits of headroom in the filter's 48-bit state, i.e. a
coefficient no smaller than $2^{-24}$; longer time constants use a slower chain. The lock-in chooses the slowest chain
that still passes the band the user asks for and satisfies Eq. (7).

**The time-constant filter.** Like the commercial instruments, it is a cascade of $m$ identical first-order low-pass
stages of time constant $\tau$, $m$ = 1 to 8 for 6 to 48 dB per octave, run time-shared at $f_\text{out}$ on $X$ and
$Y$: 16 updates per output sample at $m = 8$, within the 32 clocks per sample at 4.88 MSa/s. Its −3 dB bandwidth and
its equivalent noise bandwidth (ENBW, the width of the rectangular filter that passes the same white-noise power) are

$$
f_\text{3dB} = \frac{\sqrt{2^{1/m} - 1}}{2\pi\tau} , \tag{10}
$$

$$
\text{ENBW}_m = \int_0^\infty \frac{\mathrm{d}f}{\big(1 + (2\pi f \tau)^2\big)^m}
= \frac{\Gamma(m - \tfrac12)}{4\sqrt{\pi}\,\Gamma(m)\,\tau} , \tag{11}
$$

which gives $1/(4\tau)$, $1/(8\tau)$, $3/(32\tau)$, $5/(64\tau)$ and $0.0524/\tau$ for $m$ = 1, 2, 3, 4 and 8; and
$f_\text{3dB}\tau$ = 0.159, 0.102, 0.081, 0.069 and 0.048. At $f_\text{out}$ = 4.88 MSa/s the discrete fourth-order
filter with $\tau$ = 1 µs has an ENBW of 78.3 kHz against 78.1 kHz from Eq. (11) (`lockin_extref_model.py`).

**The angle and the rotation.** Two iterative CORDICs (coordinate rotation by shifts and adds) do the work of
Eq. (3), one finding the angle and size of $R$, one rotating $S$. With 28 iterations in the 32 clocks of an output
sample at 4.88 MSa/s and 32-bit angles, the angle's residual is below $\arctan 2^{-27}$ = 7.5 nrad and its step
1.5 nrad, below the MFLI's stated phase resolution of 10 µdeg (0.17 µrad). For $n \ge 2$ the angle is multiplied by
$n$ before the rotation. Where LUTs are short, the rotation can instead use a quarter-wave sine table of 4,096 entries
with a first-order correction, which leaves an error below 20 nrad, and a time-shared complex product in three DSP
slices (Section 6; Figure 13).

![Figure 13](figures/flow/lockin_rottab.png)

*Figure 13. The rotation by a table, which replaces the rotation CORDIC where LUTs are short: the angle $n\hat\theta_r$, after the stagger correction and the phase offset, addresses a quarter-wave sine table of 4,096 entries with a first-order correction, and a time-shared complex product in three DSP slices rotates $S$. The error stays below 20 nrad, against an angle residual below 7.5 nrad for the CORDIC of 28 iterations (Section 3). It is one of the DDC plan's moves that relieve the tight design points (Section 6), where its own cost is not itemised. Script: `scripts_archive/flow_lockin.py`.*

**Latency.** From the input to the DAC, the chain's delay (DDC plan Eq. 15) adds to the two CORDICs and the gain and
filter steps, 96 clocks:

$$
\tau_L \approx \frac{13}{f_\text{out}} + 0.26\ \mu\text{s} + \tau_\text{filter} + \frac{96}{f_\text{clk}} + m\tau
= 2.662 + 0.26 + 0.014 + 0.614\ \mu\text{s} + m\tau = 3.55\ \mu\text{s} + m\tau \tag{12}
$$

at 4.88 MSa/s with front A, where $\tau_\text{filter}$ = 14 ns is the output filter's group delay (main note Section
5.11) and $m\tau$ the time-constant filter's own delay near zero frequency; front B adds about 0.05 µs. The UHFLI's
specification gives at most 3 µs from the signal input to an auxiliary output (main note Section 5.12).

## 4. Noise, phase accuracy and dynamic reserve

Why it matters: these decide whether the DHO can stand in for a commercial lock-in at a given signal level, and they
are where its 12-bit converter and its oscilloscope front end show.

**Noise in the output bandwidth.** The measured noise is $N_\text{FS}$ = −49.2 dBFS per sample relative to a
full-scale sine (main note Eq. 33), assumed the same in the two-channel mode (DDC plan Section 2). Spread white over
the channel's Nyquist band, it leaves in an ENBW $B_L$

$$
\text{SNR}(B_L) = -N_\text{FS} + 10\log_{10}\frac{f_\text{ch}}{2 B_L}
= 49.2 + 10\log_{10}\frac{6.25\times10^{8}}{2 \times 1\ \text{Hz}} = 134.1\ \text{dB} \tag{13}
$$

for $B_L$ = 1 Hz in the two-channel mode, 3 dB less than the main note's 137 dB at 1.25 GSa/s. Referred to the input,
with full scale at 8.74 divisions (main note Section 5.10), that noise has the density

$$
e_\text{ADC} = \frac{8.74\, V_\text{div}}{2\sqrt{2}}\cdot\frac{10^{N_\text{FS}/20}}{\sqrt{f_\text{ch}/2}}
= \frac{3.09\ \text{mV} \times 3.47\times10^{-3}}{\sqrt{3.125\times10^{8}\ \text{Hz}}}
= 0.61\ \text{nV}/\sqrt{\text{Hz}}\ \ \text{per mV/div} , \tag{14}
$$

i.e. 0.61 nV/√Hz at 1 mV/div, 6.1 nV/√Hz at 10 mV/div and 61 nV/√Hz at 100 mV/div (Figure 14). On the sensitive
ranges the front end's own noise adds to it, and it is not measured: the one reading, 0.07 mV rms at 10 mV/div in the
one-channel mode, is 4.4 nV/√Hz if spread over 250 MHz and 15.7 nV/√Hz over 20 MHz (main note Section 5.10).
Quantisation is far below both, 0.035 nV/√Hz per mV/div. With $e_n$ the total input density, the noise on $X$ and on
$Y$, in volts rms, and the phase noise of a signal of $V_\text{rms}$ are

$$
\sigma_X = \sigma_Y = e_n \sqrt{\text{ENBW}_m} ,\qquad \sigma_\Theta = \frac{e_n\sqrt{\text{ENBW}_m}}{V_\text{rms}} . \tag{15}
$$

For example, 1 mV rms at 5 MHz on the 1 mV/div range sits at −9.8 dBFS. With $\tau$ = 1 ms and $m$ = 4,
$\text{ENBW}_4 = 5/(64 \times 1\ \text{ms}) = 78.1$ Hz, and the ADC side alone gives
$0.61\ \text{nV}/\sqrt{\text{Hz}} \times \sqrt{78.1\ \text{Hz}} = 5.4$ nV rms, an SNR of 105 dB and 5.4 µrad of phase
noise. The front end's contribution, unknown, comes on top.

![Figure 14](figures/lockin_noise_floor.png)

*Figure 14. Input-referred noise density against the vertical scale: the ADC side by Eq. (14) in the two- and
one-channel modes, quantisation, and the one reading of the total at 10 mV/div; for comparison, the best-range input
noise in the data sheets of the MFLI and two Moku lock-ins, which do not depend on this axis. Script:
`scripts_archive/lockin_extref_numbers.py`.*

**Phase noise from both channels.** In Eq. (3) the reference's noise enters the result as well as the signal's. For
a sine of amplitude $a$ in units of full scale, the one-sided phase noise density from white noise is
$10^{N_\text{FS}/10}/(a^2 f_\text{ch}/2)$ (main note Eq. 44), and the two channels add:

$$
\sqrt{S_\varphi} = \frac{10^{N_\text{FS}/20}}{\sqrt{f_\text{ch}/2}}\sqrt{\frac{1}{a_s^2} + \frac{1}{a_r^2}}
= 0.196\ \mu\text{rad}/\sqrt{\text{Hz}} \times \sqrt{\frac{1}{a_s^2} + \frac{1}{a_r^2}} , \tag{16}
$$

0.28 µrad/√Hz with both at full scale. A square reference's fundamental is $4/\pi$ times its peak, so a square at
0.9 of full scale gives $a_r$ = 1.15; with $a_s$ = 1, Eq. (16) gives 0.260 µrad/√Hz, and behind the fourth-order
filter with $\tau$ = 1 µs, $0.260 \times \sqrt{78.3\ \text{kHz}}$ = 72.9 µrad rms, which the model reproduces
(Figure 7a). For a weak signal the reference's term is negligible: at $a_s$ = 0.01 it adds 0.005 %. Commercial
phasemeters reach 0.1 µrad/√Hz at 10 Hz (Moku:Pro, main note Section 5.12); the DHO's $1/f$ region is not
measured.

**Dynamic reserve.** With a full-scale interferer setting the range, Eq. (13) puts the white floor 134 dB below it in
1 Hz, beyond the MFLI's "up to 120 dB". Spurs do not average away: the harmonics of a strong interferer, at −47 to
−58 dBc as measured, and the ADC cores' patterns at $k f_s/8 \pm f$, −68 to −77 dBc after matching, bias the result
when they land on $n f_r$ (main note Section 5.13). A reference at 5 MHz with an interferer whose harmonic falls there
is the case to avoid.

**Phase accuracy at 5 MHz.** The phase of Eq. (3) is the signal's relative to the reference as both arrive at the
ADC, so everything between the two input sockets and the ADC enters it.

| Source | Size at 5 MHz | What removes it |
|---|---|---|
| The stagger $\Delta t_s$ = 0.8 ns of the two channels' samples | $2\pi n f_r \Delta t_s$ = 1.44° for $n = 1$ (Eq. 17) | subtracted in Eq. (3); 5 µrad per kHz of offset remain, removed with the tracked $\Delta f$ |
| A difference in cable and front-end delay | 0.18° per 0.1 ns | calibration by splitting and swapping (Eq. 18) |
| A difference in front-end bandwidth, e.g. first-order responses at 100 and 105 MHz (a condition, not a measurement) | 2.86° against 2.73°, a difference of 0.14° | the same calibration, for each pair of ranges |
| The same with the 20 MHz limit, at 20 and 21 MHz | 14.0° against 13.4°, 0.64° | the same |
| The NCO's tables | for $n = 1$ common to both channels and cancelled; for $n \ge 2$ spurs of up to −68 dBc | the narrow output band |
| The CORDICs, 28 iterations, 32-bit angles | below 7.5 nrad | — |
| The reference's image, at least 63 dB down once Eq. (7) holds | at most 0.71 mrad of ripple at its alias frequency | the time-constant filter, unless the alias falls inside its band |
| Sample-clock jitter, 50 ps rms if white (main note Section 5.13) | 1.6 mrad per sample, 0.089 µrad/√Hz | below the floor of Eq. (16); jitter slow against 0.8 ns is common to both channels and cancels |

The stagger term of the first row is

$$
\varphi_\text{st} = 2\pi n f_r \Delta t_s = 2\pi \times 5\ \text{MHz} \times 0.8\ \text{ns} = 25.1\ \text{mrad} = 1.44^\circ . \tag{17}
$$

It rests on OOS's reading of the core mapping, not on a measurement with a signal; Step 0 of Section 7 measures it,
as a phase proportional to frequency between two channels fed from one source.

**Calibration.** One source split with a tee into both inputs through cables A and B gives the measured phase
difference $\Delta_1$; with the cables swapped, $\Delta_2$ (Figure 15). The channels' own difference and the cables' are

$$
\varphi_\text{ch} = \frac{\Delta_1 + \Delta_2}{2} ,\qquad \varphi_\text{cable} = \frac{\Delta_1 - \Delta_2}{2} , \tag{18}
$$

and $\varphi_\text{ch}$ goes into $\varphi_\text{off}$ of Eq. (4). Since each vertical range switches its own
attenuators and gains, the calibration holds for one pair of ranges at one frequency; a table over the ranges in
use, at the working frequency, is the practical form. How stable it stays with temperature is not known. The host runs
the two measurements, with the cables swapped by hand between them, forms the halves of Eq. (18) and keeps the table
in a file on the scope; it writes the entry for the ranges and the frequency in use into the core's phase-offset
register (Section 6), as part of $\varphi_\text{off}$, which the FPGA only adds. The amplitude needs the range's gain
and the front end's response at $f_r$; for ratio measurements (Figure 16), dividing $Z$ by the mean of
$\lvert R\rvert$ removes the reference's amplitude as well. The core's 48-bit accumulator sums the top 24 bits of
the CORDIC's 30-bit $\lvert R\rvert$ over $2^k$ output samples, so that $k$ reaches 24, the $2^{24}$ samples of the
longest time constant; the host sets $k$ so that the block spans at least the time constant, for example $2^{10}$
samples, 0.21 ms at 4.88 MSa/s, and the mean is then a shift; the host forms its reciprocal and writes it as
the gain, so the normalisation lags by one block. A division by $\lvert R\rvert$ at every sample would need a divider,
which Section 6 does not count.

![Figure 15](figures/flow/lockin_cal.png)

*Figure 15. Calibration of the phase between the two channels by splitting and swapping. One source at the working frequency is split with a tee into both inputs through cables A and B, giving the phase difference $\Delta_1$, and with the cables swapped, $\Delta_2$; the channels' own difference $\varphi_\text{ch} = (\Delta_1 + \Delta_2)/2$ goes into $\varphi_\text{off}$ of Eq. (4), and $\varphi_\text{cable} = (\Delta_1 - \Delta_2)/2$ is the cables' (Eq. 18). It removes delay differences of 0.18° per 0.1 ns and bandwidth differences such as 0.14°, or 0.64° with the 20 MHz limit, at 5 MHz; since each range switches its own attenuators and gains, the practical form is a table over the pairs of ranges in use at the working frequency, whose stability with temperature is not known (Sections 4 and 8). The host computes the two halves and keeps the table in a file on the scope, and writes the entry in use into the core's phase-offset register (Section 4). Script: `scripts_archive/flow_lockin.py`.*

![Figure 16](figures/flow/lockin_norm.png)

*Figure 16. The ratio output for ratio measurements: instead of the gain to volts $\sqrt{2}\, k_V$ of Eq. (4), $Z$ is divided by the mean of $\lvert R\rvert$ from the vectoring CORDIC, which removes the reference's amplitude as well (Section 4). The core counts this step together with the gain to volts, 78 LUTs, 78 flip-flops and 2 DSP slices (Section 6); the mean is summed over $2^k$ output samples, at least the time constant, so that it is a shift, and the host writes its reciprocal as the gain, which lags by one block (Section 4). Script: `scripts_archive/flow_lockin.py`.*

**References above about 28 MHz.** Front A takes the lock-in up to the front end's bandwidth (Section 3), and
Eq. (7) is no constraint there, but everything that scales with frequency grows. At 50 MHz:
- the stagger of Eq. (17) is $2\pi \times 50\ \text{MHz} \times 0.8\ \text{ns}$ = 14.4°, still known and removed;
- a delay difference of 0.1 ns is 1.8°;
- first-order front ends at 100 and 105 MHz give 26.6° and differ by 1.1°, and the 100 MHz one already takes
  0.97 dB of amplitude; at 250 and 262.5 MHz the difference is 0.53° (conditions, not measurements), all of which
  the calibration of Eq. (18) has to carry;
- the noise grows with frequency once a signal is present. OOS's error budget showed it rising from 10 to 50 MHz as
  jitter does, about 50 ps rms at 0.25 V/div, of unknown origin (main note Section 5.13). White jitter of 50 ps is
  $2\pi \times 50\ \text{MHz} \times 50\ \text{ps}$ = 15.7 mrad per sample, or 0.89 µrad/√Hz, 4.5 times the
  additive floor of a full-scale channel by Eq. (16). Jitter of the shared sample clock that is slow against the
  0.8 ns stagger cancels between the two channels in Eq. (3), the rest does not, and Step 0 has to tell which it is.
  A weak signal stays limited by the additive noise.

In the four-channel mode the reference passes through the same chain as each signal, a mixer at $f_0$ and a decimator
of its own with front A, or one of the four back ends with front B. It has to stay below 156.25 MHz, the channel's
Nyquist frequency, and every channel, the reference's included, takes the same filter against aliasing at the ADC: the
20 MHz limit for references below about 20 MHz and an external filter above (Section 3). The MHO900, which samples at
2 GSa/s per channel in its two-channel mode, and whose MHO98 is rated to 1 GHz (DDC plan Section 9), is the platform
for references of hundreds of megahertz.

## 5. Outputs and their limits

Why it matters: a lock-in is used through its outputs, and the scope's ports and its single DAC decide what reaches
the experiment and the computer.

**The data rate.** $X$ and $Y$ with $b$ bytes each at the rate $f_\text{out}$ make

$$
\Gamma = 2\, b\, f_\text{out} = 2 \times 2\ \text{B} \times 4.88\ \text{MSa/s} = 19.5\ \text{MB/s} \tag{19}
$$

at the full rate with 16-bit words, and 39.1 MB/s with 32-bit words. A 16-bit word holds 98.1 dB (DDC plan Eq. 8),
enough for the 68 dB of the 3.9 MHz band; by Eq. (13) the SNR passes 98.1 dB below a band of about 4 kHz in the
two-channel mode, and from there the output needs 32-bit words. The paths of the DDC plan's Section 4 then carry what
the table gives; Figure 17 draws them for this lock-in:

| Path | Rate | $X$ and $Y$ with 16+16 bit up to | with 32+32 bit up to |
|---|---|---|---|
| Ethernet, 100 Mbit | 11.7 MB/s, measured | 2.9 MSa/s | 1.5 MSa/s |
| Rear USB port, USBTMC with pyvisa's 20 KiB requests | 14.4 MB/s, measured | 3.6 MSa/s | 1.8 MSa/s |
| Rear USB port, USBTMC with 1 MiB requests | 27–39 MB/s, model (DDC plan Eq. 12) | 6.8–9.7 MSa/s | 3.4–4.8 MSa/s |
| Rear USB port, streaming bulk interface | 27–40 MB/s, estimate | 6.8–10 MSa/s | 3.4–5.0 MSa/s |
| PCIe ×2 into the RK3399's RAM | 603 MB/s, measured with a test image | 151 MSa/s | 75 MSa/s |
| DHO900 only: the processing system's DDR3 pair, 512 MiB as the stock boot loader sets it up, through the AXI HP ports | 2.5 GB/s, measured with a test image | 27.5 s at 4.88 MSa/s | 13.7 s at 4.88 MSa/s |
| Every model: the acquisition chip behind a ×16 fabric controller, 256 MiB reachable (512 MiB if its A14 is wired) | 2.4 GB/s peak at the stock clock | 13.7 s (27.5 s) at 4.88 MSa/s | 6.9 s (13.7 s) at 4.88 MSa/s |

So $X$ and $Y$ at 4.88 MSa/s reach a computer over the rear USB port once its requests are large or it streams, and
always into the RK3399's RAM or the DDR3; Ethernet carries up to 2.9 MSa/s. Slower outputs, after a longer time
constant, fit every path: the MFLI streams 200 kSa/s for all its demodulators together. Streaming $S$ and $R$ raw
instead, for a lock-in computed on the computer (Figure 18), doubles the rate: the two chains, whose decimators carry
the DDC plan's rounding, output FIFO and sample counter (its Section 6.1), become two more packet sources of the
stream formatter on the same paths, 39.1 MB/s at 4.88 MSa/s with 16-bit words, which hold their 68 dB, and Ethernet
carries 1.46 MSa/s of them.

![Figure 17](figures/flow/lockin_paths.png)

*Figure 17. The six ways out for $X$ and $Y$ after the output stage (rate divider, rounding, a FIFO of 512 × 64 bit and a sample counter) and the stream formatter, with the rate each carries for 16+16-bit words (Eq. 19 and the table of Section 5). PCIe ×2 into the RK3399's RAM (603 MB/s, measured with a test image, 151 MSa/s) and the FPGA-side DDR3 (on a DHO900 the processing system's pair of 512 MiB, written at 2.5 GB/s by a test image, 27.5 s at 4.88 MSa/s; on every model the acquisition chip's reachable 256 MiB, 13.7 s) always carry the full 4.88 MSa/s, and so does the rear USB port with 1 MiB USBTMC requests (27–39 MB/s, model, 6.8–9.7 MSa/s) or a streaming bulk interface (27–40 MB/s, estimate, 6.8–10 MSa/s), while USBTMC with pyvisa's 20 KiB requests (14.4 MB/s, measured, 3.6 MSa/s) and 100 Mbit Ethernet (11.7 MB/s, measured, 2.9 MSa/s) do not. With 32-bit words, which the output needs below a band of about 4 kHz, PCIe carries 75 MSa/s, USB with 1 MiB requests 3.4–4.8 MSa/s and with streaming 3.4–5.0 MSa/s, the 20 KiB requests 1.8 MSa/s and Ethernet 1.5 MSa/s, and the DDR3 holds 13.7 s in a DHO900's processing-system pair or 6.9 s in the acquisition chip's 256 MiB. The text names the paths only; that Ethernet and USB leave from the RK3399's RAM after the PCIe DMA follows Figure 1. Script: `scripts_archive/flow_lockin.py`.*

![Figure 18](figures/flow/lockin_rawsr.png)

*Figure 18. Raw $S$ and $R$ streamed instead of $X$ and $Y$, with the lock-in computed on the computer: the front and the decimation chains stay in the FPGA, and the computer takes the reference's angle, rotates the signal and filters it. The two chains, whose decimators carry their own rounding, output FIFO and sample counter, become two more packet sources of the stream formatter on the paths of Figure 17, within L1 as counted: twice the rate of $X$ and $Y$, 39.1 MB/s at 4.88 MSa/s with 16-bit words, which hold their 68 dB, and 1.46 MSa/s over Ethernet (Section 5). Script: `scripts_archive/flow_lockin.py`.*

**The analog outputs.**
- *$X$ on the DAC (S models).* The DDC plan's DAC output stage interpolates the output to 156.25 MSa/s for the
  14-bit AD9744, with full scale 0.73 or 7.45 Vpp into 50 Ω, flat to 25 MHz (DDC plan Section 4). The latency is
  Eq. (12). Against the MFLI's auxiliary outputs (18 bit, 612 kSa/s, ±10 V, 200 kHz of analog bandwidth, its Table
  14), the DAC is faster but coarser and smaller in swing.
- *$Y$ on AUX OUT.* AUX OUT is one FPGA output behind a 3.3 V buffer (main note Section 5.12). Driven by the
  second-order sigma-delta modulator of the DDC plan and an external RC filter, it gives a slow analog $Y$, or $R$
  for a chart recorder; its accuracy depends on the buffer's supply and edges and has not been characterised.
- *Both on the MHO900.* Its generator has two channels with 16 bits at 1 GSa/s and 100 MHz (DDC plan Section 9), so
  $X$ and $Y$ leave as two fast analog signals, as from a dual-phase lock-in's two output channels. It needs a
  JESD204B transmitter in the image (main note Section 5.9; Figure 19).
- *A phase-locked output instead (S models).* With the PLL mode and the generator's DDS (design point L3; Figure 20), the DAC can
  instead give a sine at $n f_r$ locked to the reference, for example to drive a modulator; then $X$ and $Y$ leave
  only as streams, since there is one DAC. The DDS takes the NCO's 48-bit phase every clock, from the accumulator at
  $n f_0$ for $n \ge 2$, adds a host-set offset that also takes up the output's fixed delay, and addresses its table.
  In the PLL mode the loop holds $\hat\theta_r$ near zero, so the sine follows the reference within the loop's
  bandwidth; in the FLL mode the reference's phase would have to enter as $n\hat\theta_r$, in steps at $f_\text{out}$
  that make spurs.

![Figure 19](figures/flow/lockin_mho.png)

*Figure 19. On an MHO900 with its generator, $X$ and $Y$ leave as two fast analog signals, as from a dual-phase lock-in's two output channels: the generator has two channels with 16 bits at 1 GSa/s and 100 MHz (DDC plan Section 9). It needs a JESD204B transmitter in the image (main note Section 5.9), and the plan gives it no resource count or design point (Section 5). Script: `scripts_archive/flow_lockin.py`.*

![Figure 20](figures/flow/lockin_plo.png)

*Figure 20. The phase-locked output of design point L3 on an S model: in the PLL mode the NCOs follow the reference's phase, and the generator's DDS gives a sine at $n f_r$ locked to the reference on the 14-bit AD9744 DAC, for example to drive a modulator. Since there is one DAC, $X$ and $Y$ then leave only as streams (Section 5); the signal's path into the lock-in core is that of Figure 1, and the DDS takes the NCO's phase every clock and adds a host-set offset (Section 5). L3 takes 33,018 LUTs (71 %) with front A for $n = 1$, 33,518 (73 %) with the second accumulator for $n \ge 2$, and 34,768 (75 %) with front B, and fits with any of them (Section 6). Script: `scripts_archive/flow_lockin.py`.*

## 6. What fits

Why it matters: LUTs bind in every image of these plans, so the lock-in has to be counted the same way to know
whether it fits with the preview scope, the DDR3 or beside the full scope.

**How it was counted.** With the DDC plan's rules (its Eqs. 16–19): an adder or accumulator of $n$ bits takes $n$
LUTs and $n$ flip-flops, a multiplexer of $m \le 16$ inputs and $w$ bits $w\lceil m/4\rceil$ LUTs (and
$w(\lceil m/4\rceil + \lceil m/16\rceil)$ above), a short delay line one LUT per bit, each product up to 25 × 18 bits
one DSP48E1, memories the fewest block RAMs; LUTs and flip-flops of each block are multiplied by 1.5 and rounded up
to 50. Front B's real front and back ends are the DDC plan's (its Section 6.6, `scripts_archive/dhr_shared_front.py`);
front A's NCO, mixers and decimators are the DDC plan's narrowband blocks adapted to four samples per clock; the DAC
output stage, AUX OUT, the stream formatter and the preview scope are the DDC plan's as well. The lock-in's own core,
item by item:

| Item | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Vectoring CORDIC on $R$, 28 iterations in 32 clocks: two 30-bit and one 32-bit adder, two 30-bit shifters by 0–27 places, angle table, pre-rotation, control | 764 | 314 | 0 | 0 |
| Stagger correction, phase offset, harmonic multiple $n\hat\theta_r$ | 64 | 128 | 2 | 0 |
| Rotation CORDIC on $S$, the same structure | 764 | 314 | 0 | 0 |
| Delay of $S$ while $R$'s angle is computed | 60 | 0 | 0 | 0 |
| Gain to volts or division by the mean $\lvert R\rvert$, mean of $\lvert R\rvert$ | 78 | 78 | 2 | 0 |
| Time-constant filter, 1 to 8 stages on $X$ and $Y$, time-shared | 172 | 140 | 4 | 0 |
| Output: rate divider, rounding, FIFO of 512 × 64 bit, sample counter | 132 | 156 | 0 | 1 |
| Low-frequency extension: a second CIC and half-band, time-shared over four streams | 268 | 148 | 1 | 0.5 |
| Acquisition: crossings with hysteresis on four samples, gate counter, step by Eq. (8) | 276 | 162 | 0 | 0 |
| Frequency tracking by Eq. (9), with the PLL's proportional and integral path | 228 | 228 | 2 | 0 |
| Lock indicator: two 32-bit comparators, on $\lvert R\rvert$ and on $\Delta\hat f$, and control | 84 | 22 | 0 | 0 |
| Host registers, 24 × 32 bit, with read-back | 256 | 800 | 0 | 0 |
| Control | 100 | 100 | 0 | 0 |
| Sum of the items | 3,246 | 2,590 | 11 | 1.5 |

| Block, after the allowance | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Lock-in core (the table above) | 4,900 | 3,900 | 11 | 1.5 |
| Front A: NCO for four samples per clock, two mixers, two narrowband decimators | 4,600 | 4,050 | 20 | 5 |
| Front A for the four-channel mode: NCO for two samples per clock, four mixers and decimators | 7,950 | 6,950 | 24 | 7 |
| Front A, a second harmonic: NCO at $n f_0$, mixer, decimator, rotation CORDIC | 3,700 | 2,900 | 10 | 3.5 |
| Front B: the real front at 0 Hz and two back ends | 6,350 | 5,950 | 8 | 4 |
| Front B for the four-channel mode: the real front and four back ends | 10,550 | 9,650 | 16 | 8 |
| Front B, a second harmonic: one more back end and a rotation CORDIC | 3,250 | 2,350 | 4 | 2 |
| Two more rotation CORDICs (four-channel mode) | 2,300 | 950 | 0 | 0 |
| Preview scope, 16 k samples (DDC plan Section 6.4) | 1,750 | 1,600 | 0 | 5.5 |

Beyond their fronts, the further demodulators of L4 and L5 add only their rotations, each with the short delay of its
signal while $\hat\theta_r$ is computed: they share the core's vectoring CORDIC and, time-shared, its product
$n\hat\theta_r$. The tables count the rotations but not those delays, 60 LUTs each before the allowance, which add
100 LUTs to L4 and 200 to L5 in every column, inside the ±30 % and without changing a verdict (L4 with front A as
counted 35,818 LUTs, 78 %; L5 37,868, 82 %). The time-constant filter makes one update per clock, 32 per
output sample at 4.88 MSa/s. L4's two pairs of $X$ and $Y$ need $2 \times 2m \le 32$ updates, so every $m$ up to 8
fits. L5's three pairs need $3 \times 2m$, which allows $m \le 5$ at 4.88 MSa/s; $m = 8$, 48 updates, needs 48 clocks
per sample, i.e. $R_\text{CIC} \ge 24$ and $f_\text{out} \le 3.26$ MSa/s, or a second filter, the core's item of
172 LUTs and 4 DSP slices before the allowance, which the tables do not count. Each demodulator is a packet source of
its own in the stream formatter, so the rate of Eq. (19) multiplies: L4 makes 39.1 MB/s at 4.88 MSa/s with 16-bit
words, which PCIe and the DDR3 carry and the rear USB port only at the top of its streaming estimate, and L5
58.6 MB/s, which only PCIe and the DDR3 carry at the full rate; USB streaming carries 2.3–3.3 MSa/s and Ethernet
0.98 MSa/s per demodulator. The DAC output stage's source selection puts one demodulator's $X$ or $R$ on the DAC,
AUX OUT takes one slow signal, and the other pairs leave only as streams.

**The design points.** Every L point is a dedicated image with the infrastructure (18,818 LUTs, 31 BRAM36), the
preview scope, the stream formatter, the DAC output stage and AUX OUT; S-L keeps the full scope part instead.
Verdicts as in the DDC plan: "fits" below 80 % of every resource, "tight" from 80 to 85 %, "over the limit" above.
The table gives the LUTs, which bind, for both fronts, and the other resources for front A, the default. Figure 21 shows the shares with front A as counted.

| Design point | LUTs, front A | LUTs, front B | Flip-flops, front A | DSP48E1, front A | BRAM36, front A | Verdict, front A (front B) |
|---|---|---|---|---|---|---|
| L1: signal and reference, $X$ on the DAC, $Y$ on AUX OUT, streams | 32,018 (69 %) | 33,768 (73 %) | 35,203 (38 %) | 34 (21 %) | 46 (48 %) | fits (fits) |
| L2: L1 with DDR3 capture (Figure 22) | 37,032 (80 %) | 38,782 (84 %) | 38,590 (42 %) | 34 (21 %) | 52 (55 %) | tight (tight) |
| L3: L1 with the generator's DDS | 33,018 (71 %) | 34,768 (75 %) | 36,403 (39 %) | 36 (22 %) | 52 (55 %) | fits (fits) |
| L4: L1 with a second harmonic (Figure 23) | 35,718 (77 %) | 37,018 (80 %) | 38,103 (41 %) | 44 (28 %) | 50 (53 %) | fits (tight) |
| L5: four-channel mode, three signals and the reference (Figure 24) | 37,668 (82 %) | 40,268 (87 %) | 39,053 (42 %) | 38 (24 %) | 48 (51 %) | tight (over the limit) |
| S-L: L1 beside the full scope part (Figure 25) | 41,032 (89 %) | 42,782 (93 %) | 44,940 (49 %) | 44 (28 %) | 55 (58 %) | over the limit (over the limit) |

The DDC plan's moves (its Section 6.3) relieve the tight points: the CIC integrators of the decimators or back ends
into DSP slices, 20 each by its Eq. (22), the real front's additions into 25 DSP slices, and the rotation by a table
instead of the second CORDIC (Section 3).

| Design point, with the moves | LUTs, front A | DSP48E1, front A | LUTs, front B | DSP48E1, front B | Verdict, front A (front B) |
|---|---|---|---|---|---|
| L1 | 28,968 (63 %) | 77 (48 %) | 29,418 (64 %) | 90 (56 %) | fits (fits) |
| L2 | 33,982 (74 %) | 77 (48 %) | 34,432 (75 %) | 90 (56 %) | fits (fits) |
| L4 | 30,618 (66 %) | 110 (69 %) | 30,618 (66 %) | 117 (73 %) | fits (fits) |
| L5, every move | 30,568 (66 %) | 127 (79 %) | 31,818 (69 %) | 144 (90 %) | fits (over the limit in DSP slices) |
| L5, front B with two of the four back ends moved | | | 33,918 (73 %) | 104 (65 %) | (fits) |
| S-L | 37,982 (82 %) | 87 (54 %) | 38,432 (83 %) | 100 (62 %) | tight (tight) |

Front A's rows count one NCO, which serves both mixers for $n = 1$. For $n \ge 2$ the signal's accumulator at $n f_0$
with its four lanes adds 318 LUTs, 510 flip-flops and 2 BRAM36 before the allowance, so that front A takes 5,100 LUTs,
4,800 flip-flops and 7 BRAM36. L1 then takes 32,518 LUTs (70 %) and 48 BRAM36 (51 %) and still fits; L2, L3 and S-L
take the same 500 LUTs more, 81, 73 and 90 % as counted and, for L2 and S-L, 75 and 83 % after the moves, with their
verdicts unchanged. L4 as counted demodulates $n = 1$ beside one harmonic, whose row carries its own NCO at $n f_0$;
L5 needs one more NCO for two samples per clock, 300 LUTs and 1 BRAM36, when its three signals share one harmonic
$n \ge 2$. Front B needs nothing, since each back end has its own NCO.

![Figure 21](figures/lockin_budget.png)

*Figure 21. Share of the XC7Z015 used by the design points with front A, the default, as counted, before the moves.
L1–L5 are dedicated images with the preview scope; S-L keeps the full scope part. Dotted: 80 %; dashed: the 85 %
practical limit. Script: `scripts_archive/lockin_extref_budget.py`, which also prints every item, front B and the
points with the moves.*

What the tables say:
- **The external-reference lock-in fits comfortably as an image of its own** with either front: L1 takes 69 % of the
  LUTs with front A and 73 % with front B, with room for the generator's DDS (L3) or, with front A, a second
  harmonic (L4, 77 %). It is smaller than the DDC plan's lock-in image with four DDCs (79 %), because it needs two
  chains, not four.
- **L2's DDR3 is the acquisition chip**, which every model has: the count carries its ×16 fabric controller, and 256 MiB
  of it are reachable. On a DHO900 the processing system's pair of 512 MiB needs no controller in the fabric, only
  paths to its AXI ports, whose cost the main note has not estimated (its Section 5.8).
- **DDR3 capture and the four-channel mode are tight as counted** with front A, and fit after the moves: L2 at 74 %,
  L5 at 66 % of the LUTs and 79 % of the DSP slices. With front B the four-channel mode fits only if two of its four
  back ends move their integrators, since moving all of them overshoots on DSP slices; the moves are a dial, as in
  the DDC plan.
- **Beside the full scope part it does not fit as counted** (89 % and 93 %) and stays tight after the moves (82 % and
  83 %); the preview scope is what makes room.
- The figures carry the ±30 % of the DDC plan's Section 6.1; the infrastructure, mostly the PCIe DMA, is 41 % of the
  device before anything is added.

![Figure 22](figures/flow/lockin_l2.png)

*Figure 22. Design point L2, L1 with the DDR3 capture added: the inputs, front A, the lock-in core and the shared shell, which holds the infrastructure (18,818 LUTs, mostly the PCIe DMA), the preview scope (1,750 LUTs), the stream formatter, the DAC output stage and AUX OUT, with $X$ and $Y$ also written to the acquisition chip's DDR3, whose reachable 256 MiB hold 13.7 s at 4.88 MSa/s (27.5 s in a DHO900's processing-system pair of 512 MiB). As counted it takes 37,032 LUTs (80 %) with front A and 38,782 (84 %) with front B, tight with either, and fits after the DDC plan's moves at 74 % and 75 % (Section 6); the capture adds the acquisition chip's ×16 fabric controller, 4,564 LUTs from a user report, and the DDC plan's capture logic, 450 LUTs and 4 BRAM36. Script: `scripts_archive/flow_lockin.py`.*

![Figure 23](figures/flow/lockin_l4.png)

*Figure 23. Design point L4, L1 with a second harmonic: with front A a further NCO at $n f_0$, a mixer, a decimator and a rotation CORDIC (3,700 LUTs) demodulate the same signal at a second harmonic with the reference's angle from the core; with front B it is one more back end and a rotation CORDIC (3,250 LUTs). As counted L4 takes 35,718 LUTs (77 %) with front A, which fits, and 37,018 (80 %) with front B, which is tight; after the moves both take 30,618 LUTs (66 %) (Section 6). The second pair of $X$ and $Y$ takes the time-constant filter's other 16 updates per sample at $m = 8$ and leaves as a stream of its own, the two pairs making 39.1 MB/s at 4.88 MSa/s with 16-bit words (Section 6). Script: `scripts_archive/flow_lockin.py`.*

![Figure 24](figures/flow/lockin_l5.png)

*Figure 24. Design point L5, the four-channel mode with three signals and the reference at 312.5 MSa/s each, a lock-in with more than one signal input (Section 1): front A for this mode, an NCO for two samples per clock with four mixers and decimators (7,950 LUTs; front B, the real front and four back ends, 10,550), and two more rotation CORDICs (2,300 LUTs) that take the reference's angle from the core. As counted it takes 37,668 LUTs (82 %) with front A, tight, and 40,268 (87 %) with front B, over the limit; after the moves front A fits at 66 % of the LUTs and 79 % of the DSP slices, while front B fits only with two of its four back ends moved, at 73 % of the LUTs and 65 % of the DSP slices (Section 6). The three pairs of $X$ and $Y$ share the time-constant filter's 32 updates per sample at 4.88 MSa/s, enough for $m \le 5$, and leave as three streams, 58.6 MB/s with 16-bit words, which only PCIe and the DDR3 carry at the full rate (Section 6). Script: `scripts_archive/flow_lockin.py`.*

![Figure 25](figures/flow/lockin_sl.png)

*Figure 25. Design point S-L, L1 beside the full scope part, which takes the place of the preview scope in the shell. As counted it takes 41,032 LUTs (89 %) with front A and 42,782 (93 %) with front B, over the limit with either, and it stays tight after the moves at 82 % and 83 %; the preview scope is what makes room (Section 6). The full scope part's own cost is not itemised. Script: `scripts_archive/flow_lockin.py`.*

## 7. The work, in order, with a check for each step

**Step 0: the numbers with the stock FPGA.** Records of CH1 and CH2 together at 625 MSa/s, transferred under OOS and
demodulated on a computer with the model of `scripts_archive/lockin_extref_model.py` applied to the recorded samples (Figure 26).
*Checks:* the phase between the two channels fed from one split source against frequency, whose slope gives the
stagger of Eq. (17) and the delay difference; the calibration of Eq. (18) for a few range pairs, repeated after the
scope has warmed up; the noise on the sensitive ranges with the input terminated, which fixes the front end's share of
$e_n$ in Eq. (15); Eq. (7) shown on real data by demodulating a 100 kHz reference with too wide a chain; the phase
noise between the two channels from one split source at 5 and 50 MHz, which tells whether the sample clock's jitter
cancels between them (Section 4).

![Figure 26](figures/flow/lockin_step0.png)

*Figure 26. Step 0 of the work, the lock-in run offline before any gateware: records of CH1 and CH2 taken together at 625 MSa/s with the stock FPGA are transferred under OOS and demodulated on a computer with the model `scripts_archive/lockin_extref_model.py`. The checks are the stagger of Eq. (17) and the delay difference from the phase of one split source against frequency, the calibration of Eq. (18) for a few range pairs after warm-up, the front end's share of $e_n$ in Eq. (15) with the input terminated, Eq. (7) on real data with a 100 kHz reference through too wide a chain, and the phase noise between the two channels at 5 and 50 MHz, which tells whether the sample clock's jitter cancels (Sections 4 and 7). Script: `scripts_archive/flow_lockin.py`.*

**Step 1: the lock-in core in HDL, synthesised alone.** The CORDICs, the time-constant filter, the acquisition and
the frequency tracking, bit-exact against a fixed-point version of the model. *Check:* LUTs, flip-flops and DSP slices
against Section 6; timing closed at 156.25 MHz.

**Step 2: the image L1 with the preview scope and the stream formatter**, with front A: the two narrowband chains,
whose decimator is the DDC plan's (its Steps 1–3). *Checks:* the phase of a split source stays within the
calibration's uncertainty over hours; the phase noise against Eq. (16) and Figure 7a; a tone 50 Hz away from
$156.25\ \text{MHz} \pm f_r$ is rejected in a 100 Hz band by at least the 123 dB of Section 3's table; $X$ and $Y$
stream at 4.88 MSa/s without gaps into the RK3399's RAM. Front B follows where wide records need it (DDC plan Section
6.6).

**Step 3: frequency tracking.** *Checks:* acquisition from a cold start at 5 MHz in tens of microseconds and at
100 Hz in about 20 periods; the result unchanged while the reference is swept slowly over a few per cent; the PLL mode
locked over the same range, with its open loop measured by a small phase step on the NCO: crossover and margin against
the 28.4 kHz and 41.9° of Section 9, lock time against Figure 27b, the frequency step it takes without a slip against
82 kHz, and the locked NCO's phase noise against Eq. (24).

**Step 4: the analog outputs on an S model.** *Checks:* $X$ on the DAC against the streamed $X$, and the latency of
Eq. (12) measured with a phase step of the signal; $Y$ on AUX OUT through an RC filter, its offset and linearity
against the stream.

**Step 5: harmonics and the four-channel mode** as needed (L4, L5). *Checks:* $n = 2$ on a signal made by a
frequency doubler from the reference; three signals with one reference, with the 20 MHz limit on all four channels,
the reference's included, to keep aliasing at the ADC out (DDC plan Section 3), and the calibration of Eq. (18) taken
in that setting; fractions $m f_r/k$ in the PLL mode by the tests of Section 10.

**Step 6: the comparison.** The same signals into a commercial lock-in, if one is at hand. *Checks:* $X$, $Y$ and
their noise agree within the calibration's uncertainty.

## 8. Open questions and risks

- **The 0.8 ns stagger** is OOS's reading of the core mapping. If the ADC re-times the cores in the two-channel mode,
  the stagger is smaller or zero; Step 0 measures it, and Eq. (3) takes whatever it is.
- **The front end's noise on the sensitive ranges** is unmeasured. Below about 10 mV/div it, not the ADC, sets the
  lock-in's floor; a low-noise preamplifier in front removes the question for weak signals.
- **Range-dependent phase.** Each range has its own phase at 5 MHz, so the calibration of Eq. (18) is a table over
  range pairs; its stability with temperature is unknown.
- **Spurs at $n f_r$** from strong interferers' harmonics and the ADC cores' patterns bias the result and do not
  average (main note Section 5.13).
- **The DAC's pins and clock** are among the undocumented pin assignments (main note Section 5.5), and only the S
  models carry the DAC; AUX OUT's accuracy as a slow analog output is uncharacterised.
- **The resource figures** carry about ±30 %; L2 and L5 depend on the moves of the DDC plan's Section 6.3 with
  front A, and L4 as well with front B; the moves need the DSP48E1 primitives instantiated by hand.
- **Front B's window**: the real front folds lines at $156.25\ \text{MHz} \pm f_r$ onto the measurement with only
  the rejection of Section 3's table, 63 dB at 28 MHz in the two-channel mode, so a lock-in above that uses front A,
  the default, or the DDC plan's complex front.
- **Jitter at tens of megahertz.** Whether the sample clock's jitter cancels between the two channels decides the phase
  noise of a full-scale signal above about 10 MHz (Section 4); it is not measured.
- **A logic-channel reference** on the DHO900 needs the logic inputs' pins and gives only coarse phase (Section 2).

## 9. The PLL mode: what it takes

Why it matters: the default takes the reference's phase directly and needs no loop (Section 2), but three uses need
an oscillator that follows the reference's phase: a phase-locked output on the DAC (design point L3), demodulation at
a fraction $f_r/k$, and riding through a reference that drops out for a moment. Commercial instruments lock to an
external reference this way: the MFLI with a demodulator as phase detector (Section 2), and the HF2LI's PLL option
with two loops to 50 MHz and a loop bandwidth of up to 50 kHz (HF2 user manual, PLL tab, saved as
`sources/zurich/manual_pages/hf2_user_manual_functional_description_pll.html`). This section works out what the same
loop takes here.

**The loop.** The vectoring CORDIC's angle $\hat\theta_r$ is the phase detector, linear over ±π; a
proportional-integral filter turns it into a correction of the NCO's step $K$ once per output sample; the NCO
integrates frequency into phase. With $K_p$ the proportional gain in hertz of frequency correction per radian of phase
error, $f_z$ the zero of the integral path and $\tau_d$ the loop's delay, the open-loop gain is

$$
L(s) = \frac{2\pi K_p}{s}\left(1 + \frac{2\pi f_z}{s}\right) e^{-s\tau_d} , \tag{20}
$$

whose magnitude is 1 at $f \approx K_p$, so the crossover frequency is $f_c = K_p$. The delay is the chain's
$13/f_\text{out}$, the 0.26 µs pipeline and one angle of 32 clocks, 3.13 µs at 4.88 MSa/s (Section 2), 15.3 output
samples. Two integrators give −180°, the zero gives back $\arctan(f_c/f_z)$ and the delay takes
$360° f_c \tau_d$, so for 45° of phase margin, with $f_z = f_c/r$,

$$
f_c = \frac{\arctan r - 45°}{360°\,\tau_d} = \frac{75.96° - 45°}{360° \times 3.127\ \mu\text{s}} = 27.5\ \text{kHz}
\quad (r = 4) . \tag{21}
$$

With $r = 10$ the crossover rises to 34.9 kHz, and with one integrator only, i.e. a proportional loop whose integral
part the FLL supplies slowly, to $1/(8\tau_d) = 40.0$ kHz, the main note's Eq. (43). The plan takes $r = 4$, since the
loop then settles fastest. `scripts_archive/lockin_extref_pll.py` checks Eq. (21) in discrete time, with the delay
rounded up to 16 output samples and one more for the NCO's update:

| Proportional-integral loop at 4.88 MSa/s | $r = 4$ | $r = 10$ |
|---|---|---|
| Crossover, design and discrete | 27.5 kHz, 28.4 kHz | 34.9 kHz, 35.2 kHz |
| Phase margin and gain margin, discrete | 41.9°, 8.0 dB | 41.6°, 6.2 dB |
| Closed loop, reference phase to NCO phase: peaking, −3 dB, noise bandwidth | 2.9 dB, 67.0 kHz, 111 kHz | 3.5 dB, 83.0 kHz, 144 kHz |
| Settling to 1 % after a phase step | 68 µs | 104 µs |
| Largest frequency step without a cycle slip | 82 kHz | 89 kHz |

In the NCO's units, 1 Hz is $2^{48}/1.25\ \text{GHz} = 2.25\times10^{5}$ steps of the 48-bit accumulator (DDC plan
Eq. 1). The proportional product is then about 9 steps per least significant bit of the 32-bit angle, while the
integral path adds a fraction of a step per output sample, 0.08 at 27.5 kHz, falling as $f_c^2$. The integrator
therefore carries fractional bits below the NCO's step, about 10 at 27.5 kHz and about 28 at the lowest loop
bandwidth below; two cascaded DSP48 accumulators, the two slices that Section 6 counts for this path, hold 96 bits.
Every unmodelled microsecond of delay costs $360° \times 28.4\ \text{kHz} \times 1\ \mu\text{s} = 10°$ of margin, so
the 0.26 µs pipeline, an estimate, is worth measuring (Step 3).

**Bandwidth and lock time against the reference frequency.** Below about 1.5 MHz the chain follows Eq. (7),
$f_\text{out} \approx 3.3 f_r$, and the delay is mostly the chain's $13/f_\text{out}$, so Eq. (21) gives

$$
f_c \approx \frac{75.96° - 45°}{360°} \cdot \frac{3.3\, f_r}{13} = 0.0218\, f_r \approx \frac{f_r}{46} . \tag{22}
$$

The loop's update rate is then $f_\text{out}/f_c \approx 150$ times its bandwidth, inside the range of 100 to 500 times
that the HF2 manual recommends for numerical accuracy. Locking takes the crossing gate, four FLL updates over 64
output samples each, and the loop's settling to 1 %:

| $f_r$ | Chain | $f_c$ | Lock time | In periods | MFLI, typical |
|---|---|---|---|---|---|
| 6 Hz | 19.8 Sa/s | 0.13 Hz | 28 s | 167 | 17 s |
| 85 Hz | 281 Sa/s | 1.8 Hz | 2.0 s | 169 | 1.2 s |
| 870 Hz | 2.7 kSa/s | 16 Hz | 0.22 s | 189 | 0.12 s |
| 8.9 kHz | 29 kSa/s | 0.19 kHz | 19 ms | 167 | 11 ms |
| 91 kHz | 300 kSa/s | 2.0 kHz | 1.8 ms | 168 | 1.2 ms |
| 0.93 MHz | 3.0 MSa/s | 18 kHz | 0.19 ms | 180 | 1.2 ms |
| 4.9 MHz | 4.88 MSa/s | 27.5 kHz | 0.12 ms | 591 | 1.2 ms |
| 50 MHz | 4.88 MSa/s | 27.5 kHz | 0.12 ms | 6,000 | beyond its range |

So below about 1 MHz the loop locks in about 170 reference periods, against the MFLI's typical 100 cycles: the chain
that Eq. (7) needs delays the detector by about four periods, and the loop has to stay well below that. Above, where
the chain stays at 4.88 MSa/s, it locks in 0.12 ms, ten times faster than the MFLI's 1.2 ms at its 5 MHz limit. The
step near 6 kHz in Figure 27b is where the second decimator comes in and adds the first one's 0.68 ms. The lowest
reference stays at the 5.6 Hz of Eq. (7) (Section 2).

![Figure 27](figures/lockin_pll_loop.png)

*Figure 27. The PLL mode. (a) Closed-loop response of the proportional-integral loop at 4.88 MSa/s with $f_z = f_c/4$:
reference phase to NCO phase, $H$, and the phase error, $1 - H$; the dotted line marks the design crossover of
Eq. (21). (b) Lock time against the reference frequency, the chain chosen by Eq. (7): crossing gate, four FLL updates
and the loop's settling to 1 %; the step near 6 kHz is where the second decimator adds its delay. For comparison, the
MFLI's typical lock time, max(100 cycles, 1.2 ms), up to its 5 MHz limit, and $1/f_c$ of this loop. Script:
`scripts_archive/lockin_extref_pll.py`.*

**Acquisition, slips and hold-over.**
- *Acquisition* runs as in the FLL mode: the crossing counter presets $K$ by Eq. (8), the FLL of Eq. (9) brings the
  offset well below the 82 kHz that the loop takes without a slip, and the integrator then starts from the FLL's step,
  so the hand-over leaves only a phase error, which the loop removes in 68 µs at 4.88 MSa/s.
- *Cycle slips* do not matter to the lock-in result when Eq. (3) stays applied on top (variant a of Figure 9), since
  the rotation takes the reference's angle directly. They matter to anything that counts turns: a sub-harmonic and a
  phase-locked output. A 16-bit turn counter on the unwrapped angle flags every jump of more than π between samples.
- *Tracking.* For a frequency ramp of rate $\dot f$, the type-2 loop keeps a constant phase error,

  $$
  e_\text{ramp} = \frac{\dot f}{2\pi K_p f_z} = \frac{1\ \text{MHz/s}}{2\pi \times 27.5\ \text{kHz} \times 6.88\ \text{kHz}}
  = 0.84\ \text{mrad} , \tag{23}
  $$

  so sweeps of megahertz per millisecond stay locked.
- *Lock indicator.* In the PLL mode it adds the error's rms over a host-set window, as the HF2 does, which calls the
  loop locked below 5° rms sampled at 5 Sa/s.
- *Hold-over.* While $\lvert R\rvert$ is below the lock indicator's level, the integrator is frozen, so the NCO keeps
  the last frequency and an output keeps running; when the reference returns, the loop takes up its phase error
  without a new search.

**Noise of the locked oscillator.** The loop passes the reference's own phase within its bandwidth, which is what
locking means, and its additive noise as well. For a reference of $a_r$ times full scale, with the one-channel phase
noise of Eq. (16), the NCO's phase noise is

$$
\sigma_\text{NCO} = \frac{0.196\ \mu\text{rad}/\sqrt{\text{Hz}}}{a_r}\sqrt{B_n}
= 0.196\ \mu\text{rad}/\sqrt{\text{Hz}} \times \sqrt{111\ \text{kHz}} = 65\ \mu\text{rad rms} \tag{24}
$$

for a full-scale reference at the full loop bandwidth, $B_n$ being the closed loop's noise bandwidth. A narrower
loop, set by the host as on the HF2, lowers it as $\sqrt{f_c}$: 12 µrad at 1 kHz. The lock-in result does not carry
it when Eq. (3) stays on top; a phase-locked output does, together with the DDS's own noise.

**Fractions of the reference, and the phase-locked output.** Demodulation at fractions $m f_r/k$ needs this mode and
is planned in Section 10. The phase-locked output of L3 takes the NCO's phase each clock, or that of Section 10's
rational accumulator for an output at $m f_r/k$ (Section 5), so it follows the reference within the closed loop's
67 kHz and lags it by a constant that the host's offset removes.

**What it costs** (Figure 28). The proportional-integral path is already in the core (Section 6). What the mode adds, counted with
the same rules in `scripts_archive/lockin_extref_pll.py`:

| Item | LUTs | Flip-flops | DSP48E1 |
|---|---|---|---|
| Lane offsets recomputed from $K$ at every update: $K/4$ and $K/2$ by wiring, $3K/4$ by one 16-bit add | 16 | 16 | 0 |
| Acquisition sequencer: counter, FLL, hand-over, integrator preset | 60 | 60 | 0 |
| Hold-over: the integrator frozen while the reference is lost | 20 | 10 | 0 |
| Lock indicator's rms: squared error and a 48-bit mean | 48 | 48 | 1 |
| Unwrapped phase: 16-bit turn counter with slip detection | 80 | 18 | 0 |
| Control | 40 | 40 | 0 |
| Sum of the items | 264 | 192 | 1 |

By the allowance that is 400 LUTs, 300 flip-flops and 1 DSP slice, no block RAM. L1 with the PLL mode takes
32,418 LUTs (70 %) and L3 with it 33,418 (72 %); both fit. Section 10 adds the fractions. The lane offsets are the one
item that the FLL mode can leave to the host: there $K$ changes rarely, while the PLL changes it at every output
sample.

![Figure 28](figures/flow/lockin_pll_full.png)

*Figure 28. The PLL mode as Section 9 counts it: the vectoring CORDIC's angle $\hat\theta_r$ is the phase detector, linear over ±π; a proportional-integral filter with $K_p = f_c$ and its zero at $f_c/4$, whose 96-bit integrator sits in two DSP48 accumulators, corrects the NCO's step $K$ once per output sample, and the four lanes' offsets are recomputed at every update. With the loop's delay of 3.13 µs the crossover for 45° of phase margin is 27.5 kHz (Eq. 21), and above about 1.5 MHz the loop locks in 0.12 ms. The crossing counter and the FLL acquire first and hand over with the integrator preset; while $\lvert R\rvert$ is below the lock level the integrator is frozen and the NCO holds its frequency; the lock indicator adds the error's rms, and a 16-bit turn counter flags slips. The mode adds 400 LUTs, 300 flip-flops and 1 DSP slice: L1 with it takes 70 % of the LUTs, and L3, whose DDS takes the NCO's phase, 72 %. Script: `scripts_archive/flow_lockin.py`.*

**What it does not change.** The lock-in result keeps Eq. (3) on top of the loop, so its accuracy and noise stay
those of Section 4 whatever the loop does; the PLL mode costs 400 LUTs and a loop to tune, buys the phase-locked
output and the hold-over, and is what the fractions of Section 10 build on. Without Eq. (3) on top (variant b of
Figure 9), a stable reference still gives the same result, since the loop's error falls off below $f_c$
(Figure 27a), but every frequency step and ramp then enters it, as Eq. (23) gives.

## 10. Demodulation at fractions of the reference

Why it matters: a signal at a fraction of the reference frequency is common where a fast reference is at hand and the
effect of interest is slower or divided. A mode-locked laser's repetition rate is the reference, while the signal
follows a pulse picker at $f_\text{rep}/k$. A degenerate parametric process or a parametrically driven resonator
responds at half the drive frequency. A chopper's blade reference runs at a multiple of a once-per-turn modulation.
The Moku lock-ins demodulate down to 1/8 of the reference, and the HF2's PLL can generate a sub-harmonic of its
external reference (its PLL tab, "Harmonic"). This section plans demodulation at any fraction $m f_r/k$ with
$m, k \le 1023$, integer harmonics included as $k = 1$.

**A rational oscillator** (Figure 29). The signal's mixer needs the phase $(m/k)$ times the reference's, continued over every
turn. The main NCO advances by its step $S$ per clock; a second accumulator $A$ advances by $q = \lfloor mS/k \rfloor$
per clock, plus one whenever a remainder accumulator $\rho$, which adds $r = mS - qk$ per clock, passes $k$ and drops
by $k$. Started together with the main NCO, whose unwrapped phase is $U$, it keeps

$$
k A + \rho = m\, U \tag{25}
$$

exactly, so $A$ is $(m/k)\,U$ to within one step, with no drift however long it runs. The 48-bit $A$ wraps like any
phase accumulator, which keeps Eq. (25) modulo whole turns. Only $q$ and $r$ need a division, and only when $S$
changes, once per output sample in the PLL mode: a radix-4 sequential divider takes the 58-bit product $mS$ two bits
per clock, 29 clocks for the 32 of an output sample at 4.88 MSa/s, and slower chains leave more time. Each new $q$ and
$r$ take effect at the clock at which the main NCO takes its new step. The four lanes' phase offsets come from $q$ as
in Section 9, and the rational accumulator replaces the second accumulator of Sections 2 and 3, since $k = 1$ makes it
the harmonic $n = m$. With front B, the signal's back end takes the rational step into its own NCO.

**The rotation, and why the PLL.** The result is

$$
Z_{m/k} = S_{m/k}\, e^{-i\,(m/k)\,(\hat\theta_r + 2\pi w)} , \tag{26}
$$

with $S_{m/k}$ the signal mixed with $e^{-iA}$ and decimated in the signal's chain, $\hat\theta_r$ the reference's
residual angle of Eq. (3), and $w$ the residual's whole turns. For a harmonic, $n\hat\theta_r$ needs no turns, since
$2\pi n$ is a whole turn; for a fraction, $2\pi m/k$ is not, so $\hat\theta_r$ has to be continued across its wraps.
The PLL keeps $\hat\theta_r$ within ±π, so $w$ changes only when the loop slips, and the turn counter of Section 9
counts those wraps. Each counted wrap adds $2\pi m/k$ to the rotation, $m \cdot 2^{32}/k$ in the 32-bit angle, a
constant the host loads. In the FLL mode the residual turns all the time, and $w$ would have to follow its whole
drift, so the fractions run in the PLL mode. The product $(m/k)\,\hat\theta_r$ takes the core's product by $m$ and one
more by the host's $1/k$.

**The $k$ branches.** A fraction of a phase is defined only up to multiples of $2\pi m/k$. With $\gcd(m, k) = 1$, the
result takes one of $k$ values,

$$
\arg Z_{m/k} = \varphi_s - \frac{m}{k}\,\varphi_r - \frac{2\pi m j}{k} ,\qquad j = 0, 1, \ldots, k - 1 , \tag{27}
$$

and the branch $j$ is fixed by the instant at which the accumulators start: the reference alone cannot tell which of
its $k$ cycles begins the slower one. The branch is a constant rotation of the result, so choosing it needs no change
to the oscillator, only a phase offset:
- *Relative measurements* keep the branch the lock started on; changes of the result are meaningful as they are.
- *A marker* at $f_r/k$ on any spare input fixes it absolutely: a pulse picker's sync or a frame trigger on CH3 or CH4
  in the four-channel mode, or on a logic input of the DHO900. Each marker edge latches the fraction's phase $A$ and
  the turn count, and the host chooses $j$ so that the fraction's phase at the marker takes a set value. A marker that
  keeps latching the same phase also proves that no slip went uncounted. The marker only chooses among $k$ values
  $2\pi m/k$ apart, so a coarse edge suffices, while the phase itself comes from the fast reference.
- *The signal itself* can choose it, by the branch nearest a set phase, where the experiment allows.

A slip that the turn counter sees is corrected by Eq. (26). An unseen one changes the branch: noise moving the
residual by more than π between two output samples, which takes a reference near its threshold, or a loss of lock
longer than the hold-over of Section 9 bridges. The lock indicator then marks the branch as lost in the stream, and
the marker or the host sets it again.

![Figure 29](figures/flow/lockin_fraction_osc.png)

*Figure 29. Demodulation at a fraction $m f_r/k$ (Section 10): whenever the main NCO's step $S$ changes, a radix-4 divider forms $q = \lfloor mS/k \rfloor$ and $r = mS - qk$ in 29 clocks, and a rational accumulator $A$, which grows by $q$ per clock and by one more whenever its remainder $\rho$ passes $k$, keeps $kA + \rho = mU$ exactly (Eq. 25). The signal is mixed with $e^{-iA}$, decimated in its chain and rotated by $(m/k)(\hat\theta_r + 2\pi w)$ (Eq. 26), where the PLL keeps $\hat\theta_r$ within ±π and its turn counter supplies the wraps $w$; the result lies on one of $k$ branches (Eq. 27), which a marker edge at $f_r/k$ fixes by latching $A$ and the turn count. The fractions run in the PLL mode, and with it L1 takes 72 % of the LUTs with front A and 75 % with front B. Script: `scripts_archive/flow_lockin.py`.*

**Noise and the signal side.** The reference's part of the phase noise scales with the fraction: with $(m/k)^2$ in
place of 1 in the reference's term of Eq. (16),

$$
\sqrt{S_\varphi} = \frac{10^{N_\text{FS}/20}}{\sqrt{f_\text{ch}/2}}
\sqrt{\frac{1}{a_s^2} + \left(\frac{m}{k}\right)^2 \frac{1}{a_r^2}} , \tag{28}
$$

and $n^2$ for a harmonic. A sub-harmonic therefore takes less of the reference's noise than the fundamental does, and
a fast reference divided down gives a cleaner phase than a slow one taken directly. The signal's chain is the
reference's, at the output rate that Eq. (7) sets for $f_r$. The signal's own image at $-2 m f_r/k$, and its other
lines at multiples of $f_r/k$, fall at least $f_r/k$ away from zero frequency. The time-constant filter removes them,
as in any lock-in, once its bandwidth is well below $f_r/k$. A wide record of $X$ and $Y$ at a fraction needs, in
addition, $f_\text{out} \le 3.3\, m f_r/k$, which keeps the signal's image out of the band. The fraction
$m f_r/k$ itself has to lie within the front end's bandwidth.

**What the model shows.** `scripts_archive/lockin_extref_fraction.py` runs the integer accumulator and the chains of
`scripts_archive/lockin_extref_model.py`. Its checks:
- Eq. (25) holds exactly over $10^5$ output samples of a random-walking step, for $m/k$ = 1/2, 1/3, 1/8, 3/2, 5/3,
  7/1023, 250/1 and 1/1023.
- The radix-4 divider agrees with an exact division in 20,000 random cases.
- With a 5 MHz square reference, the result's phase meets Eq. (27) for $j = 0$ to within $1.4\times10^{-11}$ rad at
  1/2, 1/3, 3/2, 1/8 and 5/3.
- At 1/3, starting on branches 1 and 2 moves the phase by exactly $\mp 2\pi/3$ (Figure 30a).
- At 1/2, a slip of the loop leaves the result in place with the turn counter, and turns it by exactly π without it
  (Figure 30b).

![Figure 30](figures/lockin_fraction.png)

*Figure 30. Demodulation at fractions of a 5 MHz square reference, through the chains at 4.88 MSa/s and a
fourth-order filter with $\tau$ = 10 µs. (a) At $m/k = 1/3$ the three starting branches of Eq. (27) give results 120°
apart. (b) At $m/k = 1/2$ the loop gains one turn over 10 µs at 0.8 ms: with the turn counter of Eq. (26) the phase
stays, without it the result turns by 180° once the filter has settled. Script:
`scripts_archive/lockin_extref_fraction.py`.*

**What it costs.** Counted with the same rules in `scripts_archive/lockin_extref_fraction.py`:

| Item | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Rational NCO with four lanes (front A): accumulator, lane offsets, folding, tables | 334 | 526 | 0 | 2 |
| Remainder accumulator: add, compare with $k$, subtract | 30 | 21 | 0 | 0 |
| $m \times S$ once per update | 0 | 0 | 2 | 0 |
| Radix-4 divider: $3k$, three comparisons, the subtraction, dividend and quotient | 102 | 165 | 0 | 0 |
| $(m/k)\,\hat\theta_r$: the core's product by $m$, then by the host's $1/k$ | 0 | 32 | 1 | 0 |
| Branch phase: $\pm m \cdot 2^{32}/k$ at every counted wrap | 32 | 64 | 0 | 0 |
| Marker: an edge latches the fraction's phase and the turn count | 20 | 58 | 0 | 0 |
| Control | 40 | 40 | 0 | 0 |
| Sum of the items | 558 | 906 | 3 | 2 |

After the allowance, per block: the rational NCO with front A, 700 LUTs, 1,100 flip-flops, 2 DSP slices and 2 BRAM36;
with front B, only the rational step, 200 LUTs and 2 DSP slices; and the rotation, branch and marker, 150 LUTs and
1 DSP slice. With the PLL mode of Section 9, the fractions take L1 to 33,268 LUTs (72 %), 38 DSP slices (24 %) and
48 BRAM36 (51 %) with front A, and 34,518 LUTs (75 %) with front B. The phase-locked output of L3 at $m f_r/k$ takes
34,268 LUTs (74 %). All of these fit.

**How to test it.** A two-channel generator, or a divider, gives a reference at $f_r$ and a signal at $f_r/2$ with a
known phase. *Checks:*
- the phase of $Z_{1/2}$ against the generator's setting, modulo π, for hours;
- frequency steps beyond the 82 kHz the loop takes without a slip, after which the phase must come back on the same
  branch;
- the marker's latched phase constant over the run;
- 1/3 and 3/2 the same way;
- the phase noise against Eq. (28), with the reference attenuated until its term shows.
