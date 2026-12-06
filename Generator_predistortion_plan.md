# Lowering the generator's harmonics by predistortion, calibrated with the scope's own inputs: plan for the DHO900 S models

This note asks whether the built-in generator of the DHO900 S models can be made cleaner by predistorting what its
DDS plays: adding to the sine small harmonics of the opposite sign to those that the DAC and the analog chain add, and
finding them by measuring the output with the scope itself. It works out what the 14-bit DAC limits and what it does
not, where the correction can sit, how the scope can measure the harmonics without mistaking its own for the
generator's, and what a first test with the stock FPGA needs. No such test has been made; every number is a design
estimate or a model result unless a source says otherwise.

The hardware is described in the main note, `OOS_lockin_watch.md`: the stock generator and its table (Section 5.4),
the generator as a stimulus (Section 3.6), a DDS of one's own on the AD9744 (Section 5.9), the generator board as
traced from a DHO914S (Section 5.11) and the ADC's noise and distortion (Sections 5.10 and 5.13). The register-level
facts come from OOS's `docs/protocols/afg.md` and `docs/protocols/adc-mode.md` (dekajoule tree, saved under
`sources/code/`). The model behind the numbers is `scripts_archive/gen_predistortion.py`. Equation and figure numbers
are local to this note.

## 1. Why the generator's harmonics matter, and what there is to beat

Why it matters: predistortion is worth building only where the generator's harmonics reach the result, and only if
they are larger than what the correction itself leaves behind.

**Where the harmonics count.** In a ratio measurement of a linear device they do not count: a fit over whole periods
rejects them, and the main note's Section 3.6 finds the generator adequate for frequency-response work as it is. They
count wherever the result is itself a harmonic:
- the harmonic distortion of a device under test, such as an amplifier, an electro-optic modulator at quadrature or a
  mixer, measured with the scope as the analyser, where the stimulus's harmonics add to the device's own;
- detection at $2f$ or $3f$ with the generator as the drive, as in harmonic Hall measurements of spin–orbit torques,
  the 3ω method of thermal conductivity or wavelength-modulation spectroscopy, where any linear path from the drive to
  the detector carries the drive's own harmonic onto the signal;
- a clean source for the scope's own linearity, which the main note's Section 5.13 leaves open because only a source
  with known harmonics can settle it.

**How large they are.** No spectrum-analyser measurement of an S model's output is known (main note Section 8). What
is known bounds the harmonics from both sides.
- *The parts.* The AD9744's data sheet gives an SFDR of 85 dBc for 1 MHz at 65 MSa/s and of 73 dBc for 21 MHz at
  165 MSa/s, and a THD of −77 dBc for 2 MHz at 125 MSa/s (Rev. C, Table 2). Its INL is ±0.8 LSB typical (Table 1),
  with the shape of the data sheet's typical INL plot (Rev. C, Figure 15). The AD8009 and THS3095 stages are rated at −60 to −77 dBc near this
  board's operating points (main note Section 5.11).
- *Rigol's figure* is −40 dBc for harmonics, as a typical value (DHO900 data sheet DSA37101-1110, p. 17).
- *The loopback.* OOS's error budget put a 1.6 Vpp sine from the generator into CH1 and found harmonics of −49.1 dBc
  at 1 MHz and −49.5 dBc at 10 MHz in the one-channel mode, and −59.1 and −53.5 dBc in the four-channel mode, with
  the same source (`adc-mode.md`, Section 6.1). At 1.6 Vpp into 1 MΩ the generator runs in its gear 7, with no pad and
  with the ×10 stage, the THS3095, bypassed (`afg.md`, Section 4.2), so these readings cover the DAC, the filter and the
  AD8009 stage. Unless the generator's and the scope's harmonics happen to cancel, the generator's own are no larger
  than the smaller readings, −59.1 dBc at 1 MHz and −53.5 dBc at 10 MHz.

**The stock table is not the source.** The stock sine table holds $\operatorname{trunc}(32767\,\sin(2\pi i/8192))$,
computed in single precision (`afg.md`, Section 3). Truncation towards zero adds an error of half a 16-bit step on
average, positive where the sine is negative and negative where it is positive: a square wave of amplitude 0.5 in
phase with the sine. Its third harmonic is $4/(3\pi)$ of that amplitude, so relative to the carrier

$$
H_3 = \frac{4}{3\pi}\cdot\frac{0.5}{32767} = 6.5\times10^{-6} \;\widehat{=}\; -103.8\ \text{dBc} . \tag{1}
$$

The model computes −103.4 dBc for the table as it is, and −102.3 dBc as the largest harmonic once the two low bits
are dropped for the DAC; all other harmonics lie below −105 dBc. The stock DDS's spurs from its table address are a
separate matter (Section 4).

**What there is to beat.** If the generator's own harmonics lie between the parts' −60 to −77 dBc and the loopback's
bound of −53.5 to −59.1 dBc, a correction that reaches −80 dBc gains 20 to 30 dB, and more at low frequencies, where
the DAC itself is at about −85 dBc.

## 2. How a correction cancels a harmonic

Why it matters: the method decides what has to be measured, and how many steps a calibration takes.

**The corrected drive.** Instead of a sine, the DDS plays

$$
x(\theta) = \frac{A}{N_c}\left[\cos\theta + \sum_{k=2}^{K}\operatorname{Re}\left(c_k\,e^{ik\theta}\right)\right] , \tag{2}
$$

where $\theta$ is the DDS phase, $A$ the full-scale amplitude, $c_k$ a complex correction at the $k$-th harmonic
relative to the fundamental, and $N_c$ the peak of the bracket, which keeps the codes in range. $N_c$ is at most
$1 + \sum_k |c_k|$, so four corrections at −50 dBc cost the fundamental at most 0.11 dB.

**The response.** At the socket, the $k$-th harmonic relative to the fundamental, with its phase referred to $k$ times
the fundamental's phase, is

$$
m_k(\mathbf{c}) = m_k(\mathbf{0}) + G_k\,c_k + O(a\,|c|) , \tag{3}
$$

where $G_k$ is the complex gain from a correction at $kf$ to the measured harmonic, and $a$ stands for the size of the
chain's own nonlinearity. The last term collects the cross-products of the corrections with that nonlinearity. A
quadratic term $a_2 v^2$, for example, acting on $v = \cos\theta + c_k\cos k\theta$, produces
$2 a_2 c_k \cos\theta\cos k\theta = a_2 c_k[\cos(k-1)\theta + \cos(k+1)\theta]$. For a second harmonic at −60 dBc,
$a_2 = 2\times10^{-3}$, and these terms lie $20\log_{10}(2\times10^{-3}) = -54$ dB below the correction. Each harmonic
can therefore be treated on its own.

**The update.** A Newton step sets the measured harmonic to zero:

$$
c_k^{(n+1)} = c_k^{(n)} - \frac{m_k^{(n)}}{\hat G_k} ,\qquad \hat G_k = \frac{m_k^{(1)} - m_k^{(0)}}{c_k^{(1)} - c_k^{(0)}} , \tag{4}
$$

where $\hat G_k$ comes from one probe step, so that no model of the chain or of the measuring path is needed. After
each step the measured harmonic is

$$
m_k^{(n+1)} = \left(1 - \frac{G_k}{\hat G_k}\right) m_k^{(n)} . \tag{5}
$$

A gain known to within 10 % therefore lowers the harmonic by $-20\log_{10} 0.1 = 20$ dB per step, and a few steps
reach whatever floor the measurement and the generator leave. The loop converges as long as
$|1 - G_k/\hat G_k| < 1$, which for a correct amplitude holds for any phase error below 60°, since
$|1 - e^{i\phi}| = 2|\sin(\phi/2)| < 1$ for $|\phi| < 60°$.

**How deep a correction can be.** A correction that is exact for one state of the generator leaves a residual as soon
as the harmonic it cancels changes. If the harmonic changes by a relative amplitude $\varepsilon_a$ and a phase
$\varepsilon_\varphi$ in radians, the remaining fraction is $|(1+\varepsilon_a)e^{i\varepsilon_\varphi} - 1|$, and
the cancellation depth is

$$
D = -20\log_{10}\left|(1+\varepsilon_a)\,e^{i\varepsilon_\varphi} - 1\right| \approx -20\log_{10}\sqrt{\varepsilon_a^{2} + \varepsilon_\varphi^{2}} . \tag{6}
$$

A change of 1 % alone leaves 40.0 dB. With 1 % and 0.57° (0.0099 rad) the depth is
$-20\log_{10}\sqrt{0.01^{2} + 0.0099^{2}} = -20\log_{10} 0.0141 = 37.0$ dB, with 2 % and 1.4° it is 30.0 dB, and a
change of 5 % or 10 % leaves 26.0 or 20.0 dB. How much the generator's harmonics drift between calibrations therefore
sets the useful depth of a calibration done once (Section 6).

**Which harmonics can be corrected.** A correction is a tone at $kf$ that the DAC itself must play. It has to stay
below the DAC's Nyquist frequency of 78.125 MHz, and its image at $f_\text{clk} - kf$ has to stay well below it. With
the traced reconstruction and output filters and the DAC's hold (main note Section 5.11), the image of a tone at
60 MHz, at 96.25 MHz, lies 45 dB below the tone; at 65 MHz the image, at 91.25 MHz, lies only 10 dB below it, and at
70 MHz 3 dB. The corrections therefore reach

$$
k f \le f_\text{max} = 60\ \text{MHz} ,\qquad K(f) = \left\lfloor \frac{60\ \text{MHz}}{f} \right\rfloor , \tag{7}
$$

that is $H_2$ to $H_{60}$ at 1 MHz, $H_2$ to $H_{12}$ at 5 MHz, $H_2$ to $H_6$ at 10 MHz, $H_2$ and $H_3$ at 20 MHz,
$H_2$ alone up to 30 MHz, and none above 30 MHz. Harmonics above 60 MHz keep the chain's own level. An own image that
clocks the DAC at its rated 210 MSa/s, if the clock line on the generator's connector allows it, would make tones up
to about 75 MHz usable (main note Section 5.11) and move the limit with them.

## 3. Where the correction is applied

Why it matters: the place decides whether the stock FPGA suffices, and what the correction can follow, such as memory
in the chain, a change of frequency or a drift during use.

**Design A: a predistorted full-period table (chosen for Step 0).** The stock DDS plays one RAM of 8192 signed 16-bit
samples as one period, addressed by the top 13 bits of a 52-bit phase, as OOS reads it (`afg.md`, Sections 2.3 and
3). Nothing in the FPGA path depends on what the table holds. OOS uploads arbitrary tables through
`:SOURce:ARB:DATA` and scales them to ±32767, so that the set amplitude is the output's peak-to-peak value (`afg.md`,
Section 16). A table computed from Eq. (2) therefore needs no gateware at all (Figure 1). Since the table holds a whole
period, it can carry any harmonic up to the 4095th, and the number of corrections costs nothing. Three things limit
it. The arbitrary-wave path is host-tested only, not yet verified on the unit. OOS caps arbitrary waves at 10 MHz in
its `limits.conf` (`afg.arb_max_hz`), a software limit. And every new table is a full start with a gap of about 0.9 s
(`afg.md`, Section 14), so the loop steps in seconds and cannot correct the output while it is in use.

![Figure 1](figures/flow/genpd_a.png)

*Figure 1. Design A, a predistorted full-period table (Section 3): software on a computer or the RK3399 computes the
table of Eq. (2) from the corrections $c_k$, OOS uploads it through its arbitrary-wave path into the stock carrier RAM
of 8192 16-bit samples, and the stock DDS plays it into the AD9744 and the analog chain. The measurement (M1 to M3 of
Section 5) goes through CH1 and CH2, OOS hands the records to the harmonic fit, and the fit's $m_k$ close the loop
through Eq. (4). It needs no gateware. The upload path is host-tested only, OOS caps arbitrary waves at 10 MHz in
software, and every new table restarts the output with a gap of about 0.9 s. Script:
`scripts_archive/flow_genpd.py`.*

**Design B: harmonic tones beside an own DDS (chosen for an own image).** An own image (main note Section 5.9) adds to
its sine $K-1$ tones at $k\theta$, each with its complex coefficient $c_k$ as an amplitude and a phase offset, sums
them, adds triangular (TPDF) dither and rounds to 14 bits (Figure 2). The coefficients are register words, so they
change without a gap, can follow a sweep from a table of $c_k(f)$, and can be updated while the output is in use
(method M4 of Section 5). Each tone costs what the main note counts for a further tone of a multi-tone excitation,
about 150 LUTs, 200 flip-flops, one DSP slice and half a BRAM36 (main note Section 5.9). The second to fifth harmonics
therefore take about 600 LUTs, 800 flip-flops, 4 DSP slices and 2 BRAM36, plus about 100 LUTs for the sum, the dither
and the rounding (my estimate). That is small against the XC7Z015's 46,200 LUTs and 160 DSP slices; whether it fits a
particular image follows from that image's budget.

![Figure 2](figures/flow/genpd_b.png)

*Figure 2. Design B, harmonic tones beside an own DDS (Section 3): the 48-bit phase accumulator drives the sine table
and $K-1$ tones at $k\theta$, each scaled by its complex $c_k$; the sum gets TPDF dither and is rounded to 14 bits for
the AD9744. The coefficients are register words written by the loop software, so they change without a gap and can
follow a sweep. A tone costs about 150 LUTs, one DSP slice and half a BRAM36 by the main note's count for a further
tone; the cost of the dither and the rounding is my estimate. Script: `scripts_archive/flow_genpd.py`.*

**Design C: a code lookup table (limited).** A table of 16384 entries maps each 14-bit code to a corrected one, the
classic static predistortion of a converter (Figure 3). One calibration serves all frequencies, which is its appeal,
but it assumes that the nonlinearity acts on the code without memory. On this board the amplifiers sit behind the
ninth-order reconstruction filter (main note Section 5.11). A correction made before the filter reaches them with the
filter's response at $kf$, while the harmonic they make follows its response at $f$, raised to the $k$-th power. With
$H$ the response of the DAC's hold and the filter, normalised to $H(0) = 1$, the fraction of the harmonic that a
perfect table leaves is

$$
\delta_k(f) = 1 - \frac{H(kf)}{H(f)^{k}} . \tag{8}
$$

A pure delay leaves $\delta_k = 0$; the filter's ripple and dispersion and the hold's droop do not. For the traced
filter, the depth $-20\log_{10}|\delta_k|$ is 66.8 and 57.3 dB at 1 MHz for $k = 2$ and 3, 40.1 and 31.9 dB at 5 MHz,
33.0 and 33.3 dB at 10 MHz, and 19.3 and 5.9 dB at 20 MHz. The table's integer outputs add a floor of their own: in
the model, a chain with harmonics of −60 and −66 dBc, corrected through such a table, keeps harmonics up to
−98.5 dBc, against −126.5 dBc for the same table with fractional outputs (Section 4). Design C is therefore limited
to a few megahertz, and to errors made before the filter. The largest of these, the DAC's static INL of ±0.8 LSB
typical, is at most $0.8/8191.5$ of the amplitude, −80 dBc, and its harmonics are smaller still.

![Figure 3](figures/flow/genpd_c.png)

*Figure 3. Design C, a code lookup table (Section 3): a table of 16384 × 14 bit, calibrated with a slow ramp or at a
low frequency, maps each code to a corrected one before the AD9744. Its outputs are whole codes, which leaves about
−99 dBc in the model, and it has no memory, while the amplifiers that distort sit behind the reconstruction filter:
by Eq. (8) the traced filter and the DAC's hold allow 66.8 dB of cancellation of $H_2$ at 1 MHz, 40.1 dB at 5 MHz and
19.3 dB at 20 MHz. Script: `scripts_archive/flow_genpd.py`.*

**Design D: wideband predistortion (rejected).** The predistorters of radio power amplifiers fit a memory polynomial
to the input and the observed output and then correct any signal, not just a tone (Figure 4). Here the only observing
path is the scope's own channel, whose harmonics are of the same order as the generator's (Section 1), so the model
would learn the scope's errors along with the generator's. For the single tones and harmonics that matter here, the
memory polynomial reduces to the per-harmonic coefficients of design B, and it costs many DSP slices. It is not
pursued.

![Figure 4](figures/flow/genpd_d.png)

*Figure 4. Design D, wideband predistortion (Section 3): a memory polynomial between the source and the DAC, fitted in
software to long records of the output as CH1 observes it. The observing channel adds harmonics of the same order as
the generator's, which the model would learn, and for single tones the design reduces to B. Its DSP cost was not
counted. Script: `scripts_archive/flow_genpd.py`.*

## 4. What the 14 bits limit, and what they do not

Why it matters: a correction of −80 dBc is less than one step of the DAC, which suggests that 14 bits cannot carry it.
They can, with exceptions that this section counts.

**The size of a step.** The codes of a 14-bit DAC run from −8192 to 8191, so a full-scale sine has an amplitude of
8191.5 steps (LSB), and one step is

$$
20\log_{10}\frac{1}{8191.5} = -78.3\ \text{dB} \tag{9}
$$

relative to it. A correction at −60 dBc is $8191.5 \times 10^{-3} = 8.19$ LSB in amplitude, one at −80 dBc 0.82 LSB
and one at −100 dBc 0.082 LSB.

**Why corrections below one step still come out right.** The correction is added to the full-scale sine before
rounding, and the sine sweeps through all codes in every period. Each sample is rounded at a different point of its
step, so the rounding error does not follow the correction, and the correction appears in the output at its set size
on average. What is left is the rounding error itself. For a sequence that repeats every $p$ samples, the rounding
error, of power $\Delta^{2}/12$ for steps of $\Delta$, spreads over the $p/2$ frequencies of the repeat, and each
harmonic carries on average

$$
L_q(p) = -\text{SQNR} - 10\log_{10}\frac{p}{2} ,\qquad \text{SQNR} = 10\log_{10}\frac{8191^{2}/2}{1/12} = 86.05\ \text{dB} , \tag{10}
$$

for the amplitude of 8191 steps that the model uses. For the stock table played at a frequency that visits all of its
8192 entries, $p = 8192$ and $L_q = -86.05 - 10\log_{10} 4096 = -122.2$ dBc. In the model, corrections of −60, −66, −75
and −80 dBc came out of such a 14-bit table with errors of −121 to −126 dBc. A single harmonic scatters around
Eq. (10), and the largest of $H_2$ to $H_{10}$ lies 5–6 dB above it (Figure 5). For repeats longer than about 4000
samples the errors near the sine's peaks are correlated, and the low harmonics scatter by ±3 dB around Eq. (10).

![Figure 5](figures/genpd_quantisation_floor.png)

*Figure 5. Rounding to 14 bits as a source of harmonics, against the number of samples $p$ after which the DAC
sequence repeats (Section 4). The dashed grey line is the average per harmonic of Eq. (10); the blue line is the
median, over 48 random starting phases, of the largest of $H_2$ to $H_{10}$, counting only harmonics below the Nyquist
frequency (at $p = 5$ only $H_2$). The dot marks the stock table played on the grid of Eq. (14), $p = 8192$. The green
dashed line is TPDF dither in 1 Hz, Eq. (11); the dotted red line is the floor that a code lookup with integer outputs
leaves in the model's test case (design C), at a frequency that visits all codes. The DAC's own distortion and noise
are not included; for comparison, the AD9744's SFDR is 85 dBc at 1 MHz and 65 MSa/s and 73 dBc at 21 MHz and
165 MSa/s (Rev. C, Table 2). Script: `scripts_archive/gen_predistortion.py`.*

**Where the 14 bits do bite.**
- *Short repeats.* A tone at a simple fraction of the clock repeats after few samples. Eq. (10) gives −92.1 dBc per
  harmonic at $p = 8$, a tone at 19.53 MHz, and −95.1 dBc at $p = 16$, at 9.77 MHz, where the largest harmonic in band
  reaches about −90 dBc (Figure 5). Triangular (TPDF) dither of ±1 step, added before the rounding in an own image
  (design B), makes the rounding error independent of the signal at a cost of

  $$
  \text{SQNR}_\text{d} = \text{SQNR} - 10\log_{10}3 = 81.3\ \text{dB} ,\qquad L_\text{d} = -81.3\ \text{dB} - 10\log_{10}\frac{f_\text{clk}}{2} = -81.3 - 78.9 = -160.2\ \text{dBc/Hz} , \tag{11}
  $$

  with the error spread evenly up to half the 156.25 MHz clock. The DAC's own floor follows from its SNR, integrated
  up to half the clock at which it was specified (main note Section 5.11):

  $$
  L_\text{DAC} = -\text{SNR} - 10\log_{10}\frac{f_\text{spec}}{2} = -77 - 10\log_{10}\left(6.25\times10^{7}\right) = -155.0\ \text{dBc/Hz} \tag{12}
  $$

  for 77 dB at 125 MSa/s, and $-70 - 10\log_{10}(8.25\times10^{7}) = -149.2$ dBc/Hz for 70 dB at 165 MSa/s (AD9744
  Rev. C, Table 2). Dither raises the total by $10\log_{10}(1 + 10^{(-160.2+155.0)/10}) = 1.1$ dB in the first case
  and by $10\log_{10}(1 + 10^{(-160.2+149.2)/10}) = 0.3$ dB in the second. In the stock table the rounding is fixed
  once per entry, so dither cannot help there; a frequency that visits all entries does.
- *A code lookup table (design C).* Its outputs are whole codes, so the correction of each code is rounded once and for
  all. In the model this leaves harmonics up to −98.5 dBc (Section 3 and Figure 5).
- *The stock table's address.* The 13-bit address rounds the phase, not the amplitude, and its spurs are not
  harmonics, so predistortion does not touch them. The worst increment lies half an address step above a whole one.
  With $P$ address bits a step is $2\pi/2^{P}$, so the phase error then alternates between 0 and $\pi/2^{P}$, and its
  fluctuating part is $\pm\pi/2^{P+1}$ at $f_\text{clk}/2$. Multiplied by the sine's slope, it makes two tones at
  $f_\text{clk}/2 \pm f$ of amplitude $\pi/2^{P+2}$ each, and in the sampled output both fall on $f_\text{clk}/2 - f$
  with the same phase. Relative to the carrier the spur is therefore

  $$
  L_\text{pt} = 20\log_{10}\frac{\pi}{2^{P+1}} = -6.02\,P + 20\log_{10}\frac{\pi}{2} = -6.02\,P + 3.92\ \text{dB} , \tag{13}
  $$

  which is $-78.27 + 3.92 = -74.35$ dBc for $P = 13$ and $-84.29 + 3.92 = -80.37$ dBc for $P = 14$, the 4096-entry
  quarter-wave table of an own DDS. The model finds −74.3 dBc for the stock table at this increment, −76.2 and
  −77.4 dBc for a third and a quarter of a step, −84.7 dBc at 1 MHz and −96.6 dBc at 10 MHz. The rule of thumb of
  $6.02\,P$ dB thus holds for typical increments; the worst case lies 3.92 dB higher, and the main note's Section 5.9
  uses it. A
  frequency on the grid

  $$
  f_m = m\,\frac{f_\text{clk}}{8192} = m \times 19{,}073.486\ \text{Hz} ,\qquad m\ \text{odd} , \tag{14}
  $$

  sets the increment to $m \cdot 2^{39}$, has no phase error at all, and visits every entry once in every $m$ periods,
  so that Eq. (10) applies with $p = 8192$. The main note's Section 3.6 uses the same grid for its multisine. Near
  1 MHz, $m = 53$ gives 1.0109 MHz. If OOS holds the frequency as a whole number of microhertz, which `afg.md` does not
  say, one microhertz is $2^{52}/(1.5625\times10^{14}) = 28.8$ steps of the increment, so the grid is met only to
  within about 14 steps; the table index then slips by one entry every $2^{39}/14$ clocks, about four minutes, too
  slowly to matter in a measurement of seconds.

**What 14 bits mean for the result.** For design A on the grid of Eq. (14), the rounding floor of −122 dBc per
harmonic lies about 40 dB below the best data-sheet figure of the DAC; for design B with dither it disappears into the
DAC's own noise. Neither is the limit. The limits are the measurement and the stability of the generator, the
subjects of the next two sections.

## 5. Measuring the harmonics with the scope itself

Why it matters: the loop of Eq. (4) drives the measured harmonic to zero, so whatever the measurement adds of its own
ends up in the generator with the opposite sign.

**What the scope reports.** A record gives complex amplitudes $X_k$ at $kf$. Referred to the fundamental's phase, the
$k$-th harmonic is

$$
m_k = \frac{X_k\left(X_1^{*}\right)^{k}}{\left|X_1\right|^{k+1}} = g_k + s_k + n_k , \tag{15}
$$

where $g_k$ is the generator's harmonic at the socket, $s_k$ the scope's own harmonic referred to its input, and $n_k$
noise, all relative to the fundamental. The reference to the fundamental's phase makes $m_k$ independent of where the
record starts. The noise is not the problem. With the scope's −50 dBFS of noise per sample in the one-channel mode
(main note Section 5.13), a carrier at −2.7 dBFS and 1.25 GSa/s, the noise in a harmonic estimate is

$$
L_n = -50\ \text{dBFS} - 10\log_{10}\frac{1.25\ \text{GSa/s}}{2} + 2.7\ \text{dB} = -50 - 88.0 + 2.7 = -135.3\ \text{dBc in 1 Hz} , \tag{16}
$$

so 0.1 s of records, 2000 records of 65,536 samples in the model, reach −125.5 dBc. The problem is $s_k$: the scope's
harmonics are of the same order as the generator's, and the main note's Section 5.13 cannot split the −49 dBc of the
loopback between the two. There are five ways to deal with it.

**M0: an external spectrum analyser (the reference method).** A spectrum analyser outside the scope, behind a notch if
its own harmonics need it, measures $g_k$ directly, and a computer runs the loop (Figure 6). It needs no assumption
about the scope, but it is not self-contained: each setting needs the analyser, and the correction cannot follow a
drift once the analyser is gone.

![Figure 6](figures/flow/genpd_m0.png)

*Figure 6. M0, an external spectrum analyser (Section 5): the generator's output, behind an optional notch that keeps
the analyser's mixer linear, goes to an analyser, and a computer reads the harmonics and writes the corrections. It is
the reference method, but it needs the analyser for every setting and does not follow drift. The analyser's own
harmonics set its floor; their level depends on the instrument and was not looked up. Script:
`scripts_archive/flow_genpd.py`.*

**M1: the generator straight into a channel (limited).** The generator drives CH1 through a 50 Ω feed-through
(Figure 7). The loop then drives $g_k + s_k$ to zero and ends at

$$
g_k \to -s_k : \tag{17}
$$

the generator becomes exactly as distorted as the scope, with the opposite sign. In the model of this section the
second harmonic goes from −60.0 dBc to −62.5 dBc, which is the scope's own at −2.7 dBFS. M1 gains only where the scope
is much cleaner than the generator, and nobody knows whether it is. It has one honest use: with a broadband device
between the generator and the scope, and the scope at the same level in dBFS as during the calibration, the
generator's $-s_k$ cancels the scope's $s_k$, and the scope reads the device's own distortion, as the residual
calibration of an audio analyser does. That holds only for devices whose response is flat, apart from a delay,
between $f$ and $kf$.

![Figure 7](figures/flow/genpd_m1.png)

*Figure 7. M1, the generator straight into CH1 through a 50 Ω feed-through (Section 5): the loop drives the sum of the
generator's and the scope's harmonics to zero and leaves the generator at minus the scope's own (Eq. 17), −62.5 dBc in
the model, from −60 dBc. Script: `scripts_archive/flow_genpd.py`.*

**M2: two ranges (open).** A stage after the scope's range gain sees the signal at a level in dBFS that changes with
the range. For a weak polynomial nonlinearity, its $k$-th harmonic relative to the carrier changes by $(k-1)$ times any
change of that level, while the generator's does not. Measuring at two levels a ratio $\rho$ apart, through a tee onto
two channels or on one channel at two ranges, gives

$$
\hat g_k = \frac{m_k(2) - \rho^{k-1}\, m_k(1)}{1 - \rho^{k-1}} = g_k + s_k^\text{pre} , \tag{18}
$$

which removes the part made after the range gain and keeps $s_k^\text{pre}$, the part of the stages before it (Figure
8). For $\rho = 1/2$, −2.7 and −8.7 dBFS, the noise grows by $\sqrt{1+\rho^{2(k-1)}}/(1-\rho^{k-1})$, a factor of 2.24
for $k = 2$ and 1.37 for $k = 3$, which Eq. (16) easily affords. In the model the loop ends at the stage before the
range gain, −72.0 dBc. Two things keep M2 open. The scaling law holds for a weak polynomial, not for errors that come
from a converter's code structure. And on the DHO the harmonics of OOS's error budget stayed at −47 to −58 dBc from
0.25 to 1 V/div (main note Section 5.13), so whatever makes them sees the same volts at every range, as the generator
does, and M2 would leave it in. Whether those ranges share the RT1642's input attenuator is not documented; on the
MHO900, OOS records range switches at 10 mV/div and 0.1 V/div (main note Section 7.1).

![Figure 8](figures/flow/genpd_m2.png)

*Figure 8. M2, two ranges (Section 5): a tee feeds the same signal to CH1 at −2.7 dBFS and to CH2, or to a second
range, at −8.7 dBFS. By Eq. (18) the separation removes the scope's part made after its range gain, if that part
follows the scaling law of a weak polynomial, and keeps the stages before the range gain, which on the DHO are not
documented. Script: `scripts_archive/flow_genpd.py`.*

**M3: behind a diplexer (chosen).** A diplexer between the generator and CH1 takes the fundamental into a 50 Ω load
and passes the harmonics (Figure 9). CH1 can then run at a sensitive range, where the harmonics fill it, while a
resistive splitter feeds CH2 with the whole signal as the phase reference of Eq. (15). The scope's stage after its
range gain now sees the residual fundamental instead of the full one. At the same level in dBFS it makes the same
harmonics relative to that residual, so its contribution to the measured $g_k$ shrinks to

$$
s_k' \approx s_k^\text{post}\,\frac{|H_\text{d}(f)|}{|H_\text{d}(kf)|} , \tag{19}
$$

where $H_\text{d}$ is the diplexer's response from the generator to CH1. The stages before the range gain see a signal
$|H_\text{d}(f)|$ times smaller and contribute even less. For 50 dB of rejection at $f$ and the model's
$s_2^\text{post}$ of −66 dBc, Eq. (19) gives about −116 dBc, and the model's loop, at the end of this section, ends
at −117.7 dBc for $H_2$ and at −130 to −139 dBc for $H_3$. The harmonic arm needs no precise design, since the probe step of Eq. (4)
measures its gain at $kf$; in the model $|\hat G_2| = 0.83$ at an angle of 34°. An elliptic high-pass of order 6 that
passes $1.8f$ and above within 0.1 dB rejects $f$ by at least 60 dB (computed with scipy's `ellipord`, Part 6 of the
script). The low-pass arm into 50 Ω keeps the generator's load near 50 Ω at $f$ as well as at $kf$, so the generator
is calibrated into the load it will drive. The diplexer itself must not distort. Its parts should therefore carry no
ferroelectric or magnetic material, such as C0G capacitors and air-core inductors, and two diplexers built from
different parts should give the same corrected harmonics.

![Figure 9](figures/flow/genpd_m3.png)

*Figure 9. M3, behind a diplexer (Section 5): a resistive splitter feeds CH2 with the whole signal as the phase
reference, and feeds the diplexer, which takes the fundamental into 50 Ω and passes the harmonics to CH1 at a
sensitive range. The scope's own harmonics shrink by the rejection at $f$ (Eq. 19), and the loop leaves the generator
near −118 dBc in the model. The diplexer has not been built; an elliptic high-pass arm of order 6 rejects $f$ by at
least 60 dB. Script: `scripts_archive/flow_genpd.py`.*

**M4: online on a free channel (optional).** In an own image with design B, a coupler or resistive tap in the output
line, a diplexer and a free channel feed demodulators at $kf$ in the FPGA, and the coefficients follow slowly while
the experiment runs (Figure 10). This answers the drift of Eq. (6) instead of calibrating it once. It needs a free
channel, which halves the sample rate per channel, and a demodulator per harmonic, about one DSP slice each by the
main note's count for an internal-reference lock-in (Section 5.9).

![Figure 10](figures/flow/genpd_m4.png)

*Figure 10. M4, online on a free channel (Section 5): in an own image with design B, a tap in the output line feeds a
diplexer and a free channel, demodulators at $kf$ in the FPGA measure the harmonics while the experiment runs, and the
loop updates the coefficients slowly, following drift instead of calibrating once. The demodulators cost about one DSP
slice per harmonic; the tap's own effect on the experiment is not counted. Script: `scripts_archive/flow_genpd.py`.*

**The loop in the model.** Figure 11 runs the three methods that need no outside instrument on one test case: a
generator with harmonics of −60 and −66 dBc made in its AD8009 stage behind the traced filter, a DAC with an INL
shaped like the AD9744's typical curve, and a scope with −72 and −78 dBc before its range gain and −66 and −74 dBc
after it at −2.7 dBFS; design A plays on the grid of Eq. (14) at 1.0109 MHz, and each measurement averages 2000
records. These levels are a test case, not measured values. M1 ends at the scope's own −62.5 dBc, M2 at its stage
before the range gain, −72.0 dBc, and M3 at −117.7 dBc after two to three Newton steps. A 5 % change of the
generator's nonlinearity afterwards lifts M3's result to −85.9 dBc, as Eq. (6) predicts for 5 %:
$-60.0 - 26.0 = -86.0$ dBc. One more step takes it back to −118.2 dBc.

![Figure 11](figures/genpd_calibration_loop.png)

*Figure 11. The calibration loop in the model (Section 5), for design A at 1.0109 MHz on the grid of Eq. (14): the
generator's harmonic at the socket, as an ideal analyser would see it, after the uncorrected start (0), the probe step
with a gain guess of one (P) and six Newton steps of Eq. (4), for M1, M2 and M3; solid lines show $H_2$, dashed lines
$H_3$. The shaded steps show M3's $H_2$ after a 5 % change of the generator's nonlinearity (D, open circle) and one
step later (D+1). A notch of 50 dB at $f$ stands in for the diplexer's harmonic arm. The distortion levels, listed
beside the plot, are a test case and not measured values. Script: `scripts_archive/gen_predistortion.py`.*

## 6. What limits the result in practice

Why it matters: with M3 the method's own floor lies near −120 dBc, and what the generator does between calibrations
decides how much of that is usable.

- **Drift.** By Eq. (6) a correction done once keeps 20 dB for a 10 % change of the harmonic it cancels, 26 dB for 5 %
  and 40 dB for 1 %. How fast the generator's harmonics change with temperature, warm-up and time is not known; Step 0
  measures it.
- **The operating point.** The harmonics depend on the frequency, the amplitude, the gear and the load. The amplitude
  acts through `REFIO`, which sets the DAC's full-scale current, and through the swings of the amplifiers; the gear
  switches the pads in front of the THS3095 and the ×10 stage itself. A correction holds for the point at which it was
  found. For a weak polynomial the $k$-th harmonic scales as $A^{k-1}$ with the amplitude $A$, which gives a starting
  point after a change of amplitude, but the loop has to confirm it.
- **The gap in design A.** Each new table is a full start (Section 3). Whether the start also switches the output
  stage's supply, `FG_M2C`, which is on only while the output is enabled (`afg.md`, Short answer), and how long the
  harmonics take to settle after the gap, is not known. If the carrier RAM accepted writes while the output runs,
  which the main note's Section 5.4 lists as unknown, both questions would go away.
- **The band.** Only harmonics up to 60 MHz can be corrected (Eq. 7).
- **What predistortion does not touch.** The DAC's images, the table's address spurs of Eq. (13), clock spurs and
  noise stay as they are.

The floors, side by side:

| Limit | Level | Applies to |
|---|---|---|
| Rounding in the stock table on the grid of Eq. (14) | −122 dBc per harmonic on average, −117 dBc for the largest of $H_2$ to $H_{10}$ | design A |
| Rounding with a short repeat, $p = 8$ | −92 dBc per harmonic on average | design B without dither |
| Rounding with TPDF dither | −160 dBc/Hz, 0.3 to 1.1 dB above the DAC's own noise | design B |
| Integer outputs of a code lookup | −98.5 dBc in the model | design C |
| A memoryless correction before the filter | 40 dB of cancellation of $H_2$ at 5 MHz, 19 dB at 20 MHz | design C |
| The table's 13-bit address (spurs, not harmonics) | up to −74.3 dBc; none on the grid of Eq. (14) | design A |
| The scope's own harmonics | −62.5 dBc in the model | M1 |
| The scope's stages before its range gain | −72.0 dBc in the model | M2 |
| What the diplexer leaves of the scope's harmonics | about −118 dBc in the model, for 50 dB of rejection | M3 |
| Noise in a harmonic estimate | −135.3 dBc in 1 Hz | all methods |
| Drift between calibrations | 20 dB of cancellation for a 10 % change, 26 dB for 5 % | M0 to M3 |

## 7. The plan

**Step 0, with the stock FPGA and OOS.** Nothing in it needs gateware.
1. Build a diplexer for the test frequency, for example 1.0109 MHz ($m = 53$ in Eq. 14): an elliptic high-pass arm of
   order 6 into CH1 behind a 50 Ω feed-through, a low-pass arm into 50 Ω, and a resistive splitter in front that feeds
   CH2.
2. Measure the generator's harmonics through it, uncorrected, at the settings of OOS's error budget, 1.6 Vpp at 1 and
   10 MHz. This alone settles what the main note leaves open: how large the generator's harmonics are (Sections 5.11
   and 8) and, from the difference to the loopback, how large the scope's are (Section 5.13).
3. Run the loop with design A: compute the table from Eq. (2), upload it with `:SOURce:ARB:DATA`, measure, and update
   with Eq. (4). A step takes the start of about 0.9 s, the settling after the gap and the records. Twenty records of
   1 Mpts on two channels, 80 MB, read at 280–340 MB/s (main note Section 2.3) with about 6 ms of fixed cost per read
   (main note Section 3.6), take $0.24\text{–}0.29\ \text{s} + 20 \times 6\ \text{ms} \approx 0.4$ s. Eight steps fit
   in well under a minute per setting.
4. Leave the last table running and measure its harmonics every few minutes for an hour, from a cold start, to find
   the drift that Eq. (6) turns into a depth; repeat at another amplitude and in another gear.
5. Once the generator is clean, its loopback into CH1 shows the scope's own harmonics in the one- and the
   four-channel mode, which is what the main note's Section 5.13 asks for.

**Step 1, in an own image.** Design B with TPDF dither on the AD9744, its coefficients as register words with a table
of $c_k(f)$ for sweeps, and M4 where drift demands it. It costs a few hundred LUTs and a DSP slice per harmonic
(Section 3), and it fits wherever an own image already drives the generator's DDS, as in the lock-in plan's design
point L3 (main note Section 3.6).

**On the MHO900** the generators are DDS blocks with 16384-sample memories (main note Section 5.9), so design A should
carry over. The grid of Eq. (14) would become $m \times 250\ \text{MHz}/16384$ if those memories are full-period
tables addressed like the DHO's, which is not documented.

**Open questions.**
- How large the generator's own harmonics are, and how they split from the scope's (Step 0, item 2).
- How fast they drift (Step 0, item 4).
- Whether a new table switches the output stage's supply, and whether the carrier RAM accepts writes while the output
  runs (main note Section 5.4).
- How the FPGA maps the table's 16 bits onto the DAC's 14; this note assumes that it drops the two low bits.
- Whether OOS holds frequencies as whole microhertz (Eq. 14).
- Whether OOS's arbitrary-wave path works on the unit; it is host-tested only.
- How the RT1642 is built inside, which M2 would need.
