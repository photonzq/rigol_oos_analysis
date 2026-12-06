# A DDC receiver and a high-resolution digitizer on the DHO800/DHO900: implementation plan

This note plans FPGA gateware for two related instruments on a DHO800/DHO900: a digital down-converter (DDC)
receiver, which tunes to a band anywhere in the front end's range and delivers it as complex samples, and an
oversampling high-resolution digitizer, which low-pass filters and decimates every channel to gain bits. Both are
decimation chains on the same samples, so they can run at the same time. The note works out their numbers, then
the limits of every way the results can leave the FPGA: through the generator's DAC as an analog signal, into the
FPGA-side DDR3, into the RK3399's RAM, and off the scope over LAN or USB. It ends with what fits into the XC7Z015 and
the work in order, each step with a check. No gateware exists; every number is a design estimate or a model result
unless a source says otherwise.

The background is in the main note, `OOS_lockin_watch.md`: the hardware (Section 2.2), the stock data path (Section
2.3), the generator's DAC and the PCIe link (Section 5.5), the ports (Section 5.7), the FPGA budget and the first
DDC estimate (Section 5.8), the DDS and the servo path (Section 5.9), the ADC's noise (Sections 5.10 and 5.13) and the
generator board (Section 5.11). The real-time spectrum analyser plan, `RTSA_implementation_plan.md`, uses the wideband
front end of Section 2 here, and the time-tagging plan, `Time_tagging_implementation_plan.md`, gives the counting
rules behind the resource figures (its Section 6.1). The lock-in with its reference on a second channel,
`Lockin_extref_implementation_plan.md`, builds on Sections 2, 4 and 6.6 here. Equation numbers here are local to this
note.

## 1. What the instruments should do

The targets fix every later number, so they come first.

- **A DDC receiver.** Up to four narrowband down-converters, or one wideband one, each on any input channel and
  tuned anywhere within the front end's bandwidth in steps of a few microhertz. They are phase-coherent with each
  other and with the generator, since everything runs from one clock. The output is complex, from 19.1 kSa/s to
  4.88 MSa/s for a narrowband DDC and 78.1 MSa/s for the wideband one, as 16+16 or 32+32 bits. Several narrowband
  channels can instead share one wideband front, which keeps aliases at least 62 dB down at every output rate for no
  more LUTs (Section 6.6), and one back end shared in time serves up to about 500 frequencies on one input, inside a
  narrow window or, after a channelizer, with narrow IF bands anywhere (Section 6.8).
- **A high-resolution digitizer.** Every enabled channel is low-pass filtered and decimated in the FPGA, with proper
  anti-aliasing, from 19.1 kSa/s to 4.88 MSa/s, as 16- or 24-bit words. The stock scope does neither: its
  sample-rate divider keeps one sample in $N$ without filtering, and its high-resolution mode is a boxcar computed in
  software on a finished record (main note Section 2.3, items 3 and 4).
- **Both at the same time**, from the same samples, gap-free at any output rate the chosen path can carry, with
  every packet numbered so that the host can prove the data continuous.
- **Four ways out**: the RK3399's RAM over PCIe, the FPGA-side DDR3 as capture memory or elastic buffer, the LAN and
  USB ports for a PC or a USB stick, and the generator's DAC on the S models for one analog signal, such as a lock-in's
  $X$, a band shifted to an intermediate frequency (IF), or a waveform streamed from the host (Section 6.7). AUX OUT
  can give a slow analog output, on the models without the generator as well.
- Each instrument preferably in an image of its own with a basic preview scope (Section 6.4); both together, beside
  the scope or in one dedicated image, remain possible (Sections 6.2 and 6.3). The high-resolution digitizer can also
  be an acquisition mode inside the scope image, where it keeps the scope's triggers and segmented frames (Section
  6.5).

## 2. The DDC receiver

Why it matters: a DDC is the front end of a lock-in, a receiver, a phasemeter and the spectrum analyser, so its
costs and limits carry over to all of them.

**Mixing.** The fabric receives eight samples per clock at $f_\text{clk} = 156.25$ MHz in every channel mode; with
$m$ = 1, 2 or 4 channels sharing the ADC's eight cores, each channel gets $P = 8/m$ samples per clock at
$f_\text{ch} = 1.25\ \text{GSa/s}/m$. The numerically controlled oscillator (NCO) is a 48-bit phase accumulator that
advances by the phase step of eight samples per clock, with fixed offsets for the samples in between, so its
frequency step is

$$
\Delta f = \frac{f_\text{ADC}}{2^{48}} = \frac{1.25\ \text{GHz}}{2.8\times10^{14}} = 4.4\ \mu\text{Hz} . \tag{1}
$$

Sine and cosine come from quarter-wave tables of 1,024 entries addressed by 12 phase bits, whose largest truncation
spur lies $6.02 \times 12 - 3.92 = 68.3$ dB down in the worst case (main note Eq. 21), level with the strongest of
the ADC's own core spurs, −68 to −77 dBc (main note Section 5.10). Mixing a real sample with the complex oscillator takes two products, so a DDC built for $P$ samples per clock
needs

$$
n_\text{mix} = 2P = \frac{16}{m}\ \text{DSP slices} , \tag{2}
$$

16 in the one-channel mode (main note Eq. 20). The budget of Section 6 builds every DDC for that mode.

**The first decimation, in two grades.** The mixer's eight products per clock must be brought down to one, and how
that is done decides how well bands at multiples of 156.25 MHz from the oscillator are kept out.
- *Narrowband grade.* The DSP slices sum their eight products along their cascade, which costs nothing extra (Figure 1). That
  sum is a boxcar of $P$ samples. After it, a component at $f_\text{clk} - \delta$ lands at $-\delta$, attenuated by
  the boxcar's response there,

  $$
  |H_1(\delta)| \approx \frac{\pi\,\delta}{f_\text{clk}\,P\sin(\pi/P)} , \tag{3}
  $$

  a first-order null. At the band edge $\delta = 0.4 f_\text{out}$ (defined below) it gives 63 dB of rejection at an
  output rate of 266 kSa/s in the one-channel mode, but only 38 dB at 4.88 MSa/s.
- *Wideband grade.* A five-stage CIC of $P$ samples, built polyphase as three stages of $(1 + z^{-1})^5$, each
  followed by a decimation by 2, raises Eq. (3) to the fifth power. It costs 98 adders of about 24 bits for I and Q
  together (Section 6). At the full 78.1 MSa/s output it still rejects 62 dB at the band edge (Figure 2). The spectrum analyser
  plan uses the same front end.

**The further decimation.** A five-stage CIC with rate change $R_\text{CIC}$ follows at $f_\text{clk}$, then a
48-tap compensation FIR that flattens the passband and decimates by 2. The output rate is therefore

$$
f_\text{out} = \frac{f_\text{clk}}{2R_\text{CIC}} = \frac{156.25\ \text{MHz}}{2R_\text{CIC}} \tag{4}
$$

in every channel mode, and the usable complex band is $0.8 f_\text{out}$ wide. The CIC's register width grows as in
the main note's Eq. (22). The CIC folds onto the band edge the components at 0.8 of its output Nyquist frequency,
which it attenuates by

$$
\left|\frac{\sin(0.8\pi)}{0.8\pi}\right|^{5} = 0.234^{5} = -63\ \text{dB} . \tag{5}
$$

The narrowband grade is therefore limited by its first stage above about 270 kSa/s and by the CIC below; the
wideband grade by the CIC throughout. Toward the band centre both reject much more than at the edge. The flattening
need not stay in the DDC, and the CIC's adders need not stay in LUTs: Section 6.3 hands the first to the stage after
the DDC, turns the FIR into a half-band filter and moves the second into DSP slices.

![Figure 1](figures/flow/ddc_nb_ddc.png)

*Figure 1. Flow of the narrowband DDC of Section 2: an eight-phase NCO and 16 DSP slices whose cascade sum is the first decimation, the CIC with $R_\text{CIC}$ = 16 to 4096, scaling, the 48-tap FIR by 2 and the output stage, feeding the formatter and, directly, the DAC stage. It takes 3,250 LUTs, 18 DSP slices and 5.5 BRAM36 (Section 6.1); the first stage of Eq. (3) limits the aliases to 63 dB below 266 kSa/s and 38 dB at 4.88 MSa/s. Script: `scripts_archive/flow_ddc.py`.*

![Figure 2](figures/flow/ddc_wb_ddc.png)

*Figure 2. Flow of the wideband DDC of Section 2: the polyphase five-stage CIC by 8 (98 adders) and the 48-tap FIR by 2 at 156.25 MSa/s give 78.1 MSa/s complex, a 62.5 MHz band, with one more half-band budgeted for 39 MSa/s (Section 6.4). It takes 5,050 LUTs and 46 DSP slices and rejects 62 dB at the band edge; it has no second CIC with a rate change $R_\text{CIC}$, Section 6.1 lists its items, and Section 6.3 turns its FIR into a half-band in 12 DSP slices. Script: `scripts_archive/flow_ddc.py`.*

**A third arrangement shares the wideband front.** A fifth-order front inside every DDC would cost about 3,050 LUTs
per DDC. A narrowband channel needs only a second-order first stage, but that loses the cascade sum's indifference to
the channel mode. One wideband front shared by several narrowband back ends, each with its own oscillator, rejects
aliases by at least 62 dB at every output rate for the LUTs of four narrowband DDCs or fewer, as long as the channels
of an input lie within about ±29 MHz of the front's oscillator. Section 6.6 counts it.

**Noise and dynamic range.** The measured noise is $N_\text{FS} = -49.2$ dBFS per sample in the one-channel mode
(main note Eq. 33). Spread white over the channel's Nyquist band, it leaves in a band of width $B$

$$
\text{SNR}(B) = -N_\text{FS} + 10\log_{10}\frac{f_\text{ch}}{2B} , \tag{6}
$$

relative to a full-scale sine. A DDC's complex band of width $B$ counts as $B$. Spurs do not average down: the ADC's
core spurs, the harmonics of −47 to −58 dBc seen with the built-in generator as source (main note Section 5.13), and
the NCO's 68 dB in the worst case set the spur-free range whenever a strong signal is present.

| $R_\text{CIC}$ | $f_\text{out}$ | DDC band | SNR in the DDC band | Alias rejection, narrowband grade | Latency (Eq. 15) |
|---|---|---|---|---|---|
| 16 | 4.88 MSa/s | 3.91 MHz | 71.2 dB | 38 dB | 2.9 µs |
| 64 | 1.22 MSa/s | 977 kHz | 77.3 dB | 50 dB | 10.9 µs |
| 256 | 305 kSa/s | 244 kHz | 83.3 dB | 62 dB | 42.9 µs |
| 1024 | 76.3 kSa/s | 61.0 kHz | 89.3 dB | 63 dB | 171 µs |
| 4096 | 19.1 kSa/s | 15.3 kHz | 95.3 dB | 63 dB | 682 µs |

The SNR column is for the one-channel mode; the two- and four-channel modes lose 3 and 6 dB if the noise per sample
stays the same. Lower rates come from further decimation on the RK3399 (Figure 3), where the samples are few.
Figure 4 shows the receiver, the digitizer of Section 3 and their output paths.

![Figure 3](figures/flow/ddc_host_decimation.png)

*Figure 3. Rates below 19.1 kSa/s: the narrowband DDC's lowest output reaches the RK3399's RAM through the formatter and the PCIe DMA, and software decimates further. Below about 66 kSa/s, and for outputs meant for further decimation, the DDC sends 32+32-bit words, since 16+16 bits would cost more than 0.5 dB of SNR there (Section 3). Script: `scripts_archive/flow_ddc.py`.*

![Figure 4](figures/dhr_block_diagram.png)

*Figure 4. The DDC receiver (blue), the high-resolution digitizer (green) and their output paths. Both decimators
feed the stream formatter, which sends numbered packets to the PCIe DMA and the RK3399 and can capture into, or buffer
through, the FPGA-side DDR3. The DAC output stage (red) takes its signal directly from the decimators, without the
formatter's delay. Script: `scripts_archive/dhr_block_diagram.py`.*

## 3. The high-resolution digitizer

Why it matters: decimation with a proper filter turns the scope's 12-bit samples, 8 effective bits each, into fewer
samples with more bits, gap-free, which the stock firmware cannot do.

**The chain** is the DDC's without the mixer (Figure 5), on real samples: a polyphase five-stage CIC that brings each channel to
$f_\text{clk}$ (by 8, 4 or 2 in the one-, two- and four-channel modes), a five-stage CIC with rate change
$R_\text{CIC}$, and the 48-tap compensation FIR. The output rate is again Eq. (4), and the passband is
$0.4 f_\text{out}$. Three time-shared DSP slices run the FIR for all four channels up to $f_\text{out} = 4.88$ MSa/s.
Section 6.5 puts the digitizer in front of the scope's record writer as an acquisition mode and gives its minimal
form, a boxcar.

![Figure 5](figures/flow/ddc_hires_digitizer.png)

*Figure 5. The digitizer of Section 3 as a streaming instrument: the polyphase CIC by 8, 4 or 2, a five-stage CIC per channel and the 48-tap FIR on three shared DSP slices give 19.1 kSa/s to 4.88 MSa/s for the formatter, the DMA and a 1 GiB ring, in 16-bit words from about 133 kSa/s up, and in 24-bit words at the slower rates and for streams that the host decimates further (Section 3). It takes 4,700 LUTs and fits beside the scope (S2, 76 %, Section 6.2); its bits follow Eqs. (6)–(8) and Figure 6a. Script: `scripts_archive/flow_ddc.py`.*

**The bits gained.** With Eq. (6), the noise-limited effective number of bits is

$$
\text{ENOB} = \frac{\text{SNR}(B) - 1.76\ \text{dB}}{6.02\ \text{dB}} , \tag{7}
$$

e.g. 12.5 bits in 1 MHz, 15.9 bits in 10 kHz and 17.5 bits in 1 kHz in the one-channel mode (Figure 6a). These are
white-noise figures: with the density measured on the user's unit (main note Section 5.13) a full-scale sine keeps
about 9.9 bits in 1 MHz and 10.8 bits in 10 kHz at 1 V/div. A word of $b$ bits holds an SNR of $6.02\,b + 1.76$ dB,
so

$$
b = 16:\ 98.1\ \text{dB},\qquad b = 24:\ 146.2\ \text{dB} , \tag{8}
$$

and in the passband $0.4 f_\text{out}$, which takes 0.8 of the output's Nyquist band, a 16-bit word's rounding noise
lies $10\log_{10}(1/0.8) = 0.97$ dB lower, 99.1 dB below full scale. That noise adds to the band's own. The lowest
rate, Eq. (4) with $R_\text{CIC} = 4096$, is $f_\text{clk}/8192 = 19.07$ kSa/s, and in its passband of 7.63 kHz,
Eq. (6) gives $49.2 + 10\log_{10}\big(1.25\ \text{GSa/s}/(2 \times 7.63\ \text{kHz})\big) = 49.2 + 49.1 = 98.3$ dB in
the one-channel mode, or 16.0 bits by Eq. (7). Rounded to 16 bits, that band carries rounding noise about as large as
its own, and the sum, $-10\log_{10}\big(10^{-9.83} + 10^{-9.905}\big) = 95.7$ dB, costs 2.7 dB. The cost stays below
0.5 dB while the rounding noise lies at least 9.1 dB below the band's noise, i.e. for SNRs up to 89.9 dB, which
Eq. (6) gives for bands of 53 kHz and wider, output rates of about 133 kSa/s and up. The digitizer therefore sends
16-bit words from about 133 kSa/s up, and 24-bit words, which hold 146.2 dB, at the slower rates and in streams that
the host decimates further, where each halving of the band adds 3 dB: 107.2 dB in 1 kHz and 137.2 dB, or 22.5 bits,
in 1 Hz. The DDC's complex output follows the same rule with its band of $0.8 f_\text{out}$: 16+16 bits cost 1.5 dB
in its narrowest band, 15.3 kHz at 19.1 kSa/s with 95.3 dB (Section 2), and less than 0.5 dB from about 66 kSa/s up;
its 32+32-bit words serve the slower rates and streams meant for further decimation.

**What the decimation removes and what it does not.**
- *The cores' offset pattern* lies at multiples of $f_\text{ADC}/8 = 156.25$ MHz, exactly on the nulls of the first
  stage, so it vanishes from the output; only the mean offset of the cores remains.
- *Gain and timing differences between the cores* do not create spurs in the band from in-band signals. They do let
  an out-of-band signal near a multiple of 156.25 MHz leak into the band, at the mismatch level of −68 dBc and below
  (main note Section 5.10).
- *Aliasing at the ADC itself* is untouched (Figure 7). In the four-channel mode the channel samples at 312.5 MSa/s, and anything
  between 156 and 250 MHz that the front end passes folds into the band before any digital filter sees it. The
  20 MHz limit, or an external filter, is the anti-alias filter there.
- *Low-frequency noise and drift.* The density measured on the user's unit at 1 mV/div and 1 V/div (main note
  Section 5.13) rises below about 10 MHz on 1 V/div, with a hump near 10 kHz, so the bits of Figure 6a, which assume
  white noise by Eq. (6), are upper bounds below about 10 MHz on that range. On a DHO914S recorded on every range
  (main note Section 5.13) the hump is fixed in volts at the input within each input path, absent up to 50 mV/div and
  largest in dBFS on 100 mV/div, 500 mV/div and 5 V/div, so the highest range of a path is the quietest; the offset
  drift is not measured, and Step 0 of Section 7 adds it.
- *Distortion* does not average: a full-scale signal keeps its harmonics, whatever the bandwidth.

![Figure 6](figures/dhr_signal_chain.png)

*Figure 6. (a) Noise-limited SNR of a full-scale sine and the ENOB of Eq. (7) against the output bandwidth, for the
measured −49.2 dBFS per sample, in the three channel modes; the dashed line marks what a 16-bit word holds. (b) Alias
rejection at the band edge against the output rate in the one-channel mode: the first stage as a boxcar of 8 (first
order, Eq. 3) and as a polyphase CIC of 8 (fifth order), and the CIC stage of Eq. (5). Script:
`scripts_archive/dhr_signal_chain.py`.*

![Figure 7](figures/flow/ddc_anti_alias.png)

*Figure 7. Anti-aliasing in the four-channel mode (Section 3): each channel samples at 312.5 MSa/s, so input at 156–250 MHz folds into the band at the ADC, before any digital filter. The plan makes the 20 MHz limit or an external filter the anti-alias filter there (Section 8 lists the risk). Script: `scripts_archive/flow_ddc.py`.*

## 4. The ways out and their limits

Why it matters: the FPGA can produce data far faster than most paths take it, so the path decides the bandwidth that
reaches the user without gaps.

**The data rate.** A set of outputs, each with $n_i$ components of $b_i$ bytes at a rate $f_i$, produces

$$
\Gamma = \sum_i n_i\,b_i\,f_i . \tag{9}
$$

A narrowband DDC at 4.88 MSa/s with 16+16 bits gives $2 \times 2\ \text{B} \times 4.88\ \text{MSa/s} = 19.5$ MB/s;
four high-resolution channels at 1.22 MSa/s with 16 bits give 9.8 MB/s. The table and Figure 8 give what each path sustains and
what that means in samples.

| Path | Sustained rate | Kind | Real 16-bit samples/s | Complex, 16+16 bit | Complex, 32+32 bit |
|---|---|---|---|---|---|
| FPGA-side DDR3, write: the DHO900's pair on the processing system | at least 2,500 MB/s | measured with the maintainer's test image; the acquisition chip peaks at 2,400 MB/s | 1,250 M | 625 M | 312 M |
| PCIe Gen2 ×4 into the RK3399's RAM | 788.5 MB/s (752 MiB/s) | measured with the test image | 394 M | 197 M | 98.6 M |
| PCIe Gen2 ×2 into the RK3399's RAM | 602.9 MB/s (575 MiB/s) | measured with the test image | 301 M | 151 M | 75.4 M |
| PCIe ×2, the stock driver's record reads | 280–340 MB/s | measured | 140–170 M | 70–85 M | 35–42 M |
| USB 2.0, ceiling | 53.2 MB/s | bound (main note Eq. 17) | 26.6 M | 13.3 M | 6.7 M |
| Front USB-A to a USB stick | 35–40 MB/s if the port is USB 2 | typical for the controller | 17.5–20 M | 8.8–10 M | 4.4–5.0 M |
| USB 2 gigabit Ethernet adapter, front port | 28.5–35.2 MB/s | measured on an MHO900 | 14–18 M | 7.1–8.8 M | 3.6–4.4 M |
| Rear USB device port, USBTMC | 14.4 MB/s | measured with a development build, pyvisa's 20 KiB requests; not in release v0.2.2 | 7.2 M | 3.6 M | 1.8 M |
| Rear USB device port, streaming bulk interface | about 27–40 MB/s | estimate (Eqs. 11–12) | 13.7–20 M | 6.8–10 M | 3.4–5.0 M |
| Ethernet, 100 Mbit | 11.7 MB/s | measured | 5.8 M | 2.9 M | 1.5 M |
| Wi-Fi 6 stick on the front port | about 10.5 MB/s | measured by OOS, 80 MiB in 8 s | 5.2 M | 2.6 M | 1.3 M |

![Figure 8](figures/dhr_output_paths.png)

*Figure 8. Sustained rates of the paths out of the FPGA and the scope, with the data rates of four example output
sets. Bars: measured, typical for the controller but not measured on the scope, a bound, or an estimate; a light
segment marks the upper end of a range. Sources in the table. Script: `scripts_archive/dhr_output_paths.py`.*

**Into the FPGA-side DDR3.** Two memories sit on the FPGA's side, and every figure below says which it means (main
note Sections 5.5, 5.8 and 6.1). The acquisition chip, a 4 Gbit DDR3 behind a ×16 controller in the fabric, is on
every model. The stock memory interface reaches 256 MiB of it; an own image reaches all 512 MiB only if the chip's
address line A14 is wired, which is unknown. Its peak at the stock image's clock is
$2 \times 600\ \text{MHz} \times 2\ \text{B} = 2.4$ GB/s. The DHO900 models, the S models among them, also carry a pair
of DDR3 chips on the processing system's own 32-bit DDR interface, which the fabric reaches through the processing
system's high-performance AXI ports, with no controller of its own. The stock image leaves their 512 MiB unused; the
maintainer's test image wrote them at 2.5 GB/s, and a 64 MiB capture came back bit-exact (main note Section 5.8). A
DHO800 has only the acquisition chip. For either memory the rate is never the limit (Figure 9); the size is. A capture
of $M$ bytes at the rate $\Gamma$ lasts

$$
T = \frac{M}{\Gamma} , \tag{10}
$$

i.e. 1.7 s of one wideband DDC (312.5 MB/s) in 512 MiB and 0.86 s in 256 MiB, 55 s of four high-resolution channels
at 1.22 MSa/s in 512 MiB, and 15 min of four lock-in outputs at 19.1 kSa/s with 32+32 bits; 256 MiB hold half of
each. The capture is read out afterwards at the PCIe rate. The same memory also works as an elastic buffer between
the decimators and the DMA (Figure 10): it rides out stalls of the host, which the block RAM cannot, since all 95 block
RAMs hold 427.5 kB (Figure 11), about 1 ms at 312.5 MB/s (main note Section 5.5). A dedicated image without the scope
part has the acquisition chip free for this; beside the scope part, the scope's record path owns that chip, and S1–S3
capture through it (Section 6.2).

![Figure 9](figures/flow/ddc_ddr3_capture.png)

*Figure 9. Capture into the FPGA-side DDR3 (Section 4): the formatter's packets go through the capture logic (450 LUTs), then either through the ×16 fabric controller (4,564 LUTs) into the acquisition chip, 256 MiB for sure, or, on a DHO900, through the processing system's AXI ports into its DDR3 pair, 512 MiB written at 2.5 GB/s or more, measured; the budgets count the ×16 controller for both, a placeholder for the second. By Eq. (10) a wideband DDC fills 256 MiB in 0.86 s and 512 MiB in 1.7 s: the size is the limit. The capture is read out afterwards through the DMA. Script: `scripts_archive/flow_ddc.py`.*

![Figure 10](figures/flow/ddc_ddr3_elastic.png)

*Figure 10. The FPGA-side DDR3, the acquisition chip or the DHO900's pair on the processing system, as an elastic buffer between the decimators and the PCIe DMA (Section 4). It rides out stalls of the host, which the block RAM cannot; Step 5 of Section 7 checks it with deliberate stalls. Script: `scripts_archive/flow_ddc.py`.*

![Figure 11](figures/flow/ddc_bram_buffer.png)

*Figure 11. Block RAM as the only buffer before the DMA, ruled out in Section 4: all 95 block RAMs hold 427.5 kB, about 1 ms at 312.5 MB/s by Eq. (10), too short for the host's stalls. Script: `scripts_archive/flow_ddc.py`.*

**Into the RK3399's RAM.** An own image streams 575 MiB/s over the stock ×2 link and 752 MiB/s over ×4 (Figure 12), against
280–340 MB/s for the stock driver's record reads (main note Sections 2.3 and 5.8). One wideband DDC at 312.5 MB/s
therefore streams gap-free on ×2, and two need ×4. An own image gets ×4 by training all four lanes, which the board
wires and the device tree configures; the stock image trains two (main note Section 5.5). The RK3399 has about 4 GB of
RAM; a ring buffer of 1 GiB holds 3.4 s of a wideband DDC, or 110 s of four high-resolution channels at 1.22 MSa/s.
What the A72 cores can compute on the data, for example overlapped FFTs at about $P/100$ complex samples per second
for $P$ floating-point operations per second (main note Eq. 27), has not been measured.

![Figure 12](figures/flow/ddc_pcie.png)

*Figure 12. Streaming into the RK3399's RAM (Section 4): the formatter's packets cross the PCIe DMA (XDMA, 14,318 LUTs) over (a) the stock ×2 link, 602.9 MB/s, or (b) ×4, 788.5 MB/s, both measured with the test image, into a 1 GiB ring. One wideband DDC streams gap-free on ×2 and two need ×4, which an own image gets by training all four lanes that the board wires (main note Section 5.5). Script: `scripts_archive/flow_ddc.py`.*

**Off the scope.** The 100 Mbit Ethernet carries 11.7 MB/s, at the wire's limit, i.e. 2.9 MSa/s complex with 16+16
bits (main note Eq. 45) or 5.8 MSa/s of real 16-bit samples. The rear USB device port measured 14.4 MB/s over USBTMC,
read in pyvisa's default requests of 20 KiB; the next paragraphs show why, and that the same port should carry about
27–40 MB/s. That measurement came from a development build of OOS: release v0.2.2 offers the rear port only as a
network link, and USBTMC is to return in the next release, once OOS has a USB product ID of its own (OOS issue #615,
main note Section 5.7). A USB stick on the front port takes 35–40 MB/s if the port is USB 2 (Figure 13), and a USB 2 gigabit Ethernet adapter
there carried 28.5–35.2 MB/s on an MHO900, which needs the `r8152` driver enabled on the DHO (main note Section 5.7).
In bandwidth: about 2.3 MHz of complex band per DDC over Ethernet, and about 8 MHz over USB at 40 MB/s.
In software the front port needs no protocol of its own: the adapter and a Wi-Fi stick are network
interfaces, which the TCP server described below serves as it serves the built-in Ethernet, and for a USB
stick a thread on the RK3399 takes complete packets from the RAM ring and writes them to a file, which the
computer's parser reads later.

![Figure 13](figures/flow/ddc_front_port.png)

*Figure 13. The front USB-A port's three paths (Section 4): a USB stick, 35–40 MB/s if the port is USB 2 (typical, not measured on the scope); a USB 2 gigabit adapter, 28.5–35.2 MB/s on an MHO900, needing the `r8152` driver on the DHO; and a Wi-Fi 6 stick, about 10.5 MB/s, no faster than the cable. In software the adapter and the Wi-Fi stick carry the TCP stream of Section 4, and a thread writes the packets from the RAM ring to a file on the USB stick. Script: `scripts_archive/flow_ddc.py`.*

**Getting more out of the rear USB port.** The rear port is the one cable that needs neither a network nor the front
panel, so its rate sets what reaches a single computer directly. Most of the gap between its measured 14.4 MB/s and
USB 2.0's 53.2 MB/s lies in how the data were asked for, not in the bus.
- *USBTMC's own bytes are negligible.* Each transfer carries a 12-byte header and up to 3 bytes of padding, and OOS
  adds 4 zero bytes when a transfer would end on a packet boundary (ADR 0080 in the OOS snapshot of `sources/code/`).
  That is less than 0.1 % of a 20 KiB transfer.
- *The round trips are not.* USBTMC sends only what is asked for: each DEV_DEP_MSG_IN needs a REQUEST_DEV_DEP_MSG_IN
  before it. pyvisa reads in chunks of `chunk_size = 20 * 1024` bytes by default, and pyvisa-py sends one request
  per chunk, with the chunk as its TransferSize (`sources/usb_streaming/`). The record of 3.75 MB (Figure 14) took 183 round
  trips.
- *The scope's side adds gaps.* OOS writes each Bulk-IN transfer in pieces of 16 KiB with plain blocking writes,
  without asynchronous I/O, and caps a transfer at 1 MiB (`ui/remote/src/usbtmc_device/ffs.rs` in the snapshot).
  Between two pieces the endpoint has no request queued.
- *Linux's own USBTMC driver already avoids the round trips.* It sends one request per `read()` with the whole count
  as its TransferSize and keeps 16 blocks of 4 KiB in flight (`sources/usb_streaming/`).

![Figure 14](figures/flow/ddc_usbtmc_today.png)

*Figure 14. The rear USB port with USBTMC as it is (Section 4): OOS writes 16 KiB blocking pieces with a 1 MiB cap, and pyvisa asks for 20 KiB per request. The measured 14.4 MB/s lies far below 53.2 MB/s; by Eqs. (11)–(12) and Figure 15 the gap lies in how the data were asked for, not in the bus. Script: `scripts_archive/flow_ddc.py`.*

A transfer of $S$ bytes then takes

$$
t(S) = \frac{S}{\Gamma_w} + t_0 + n_g\,t_w ,\qquad n_g = \left\lceil \frac{S}{16\ \text{KiB}} \right\rceil - 1 , \tag{11}
$$

where $\Gamma_w$ is the rate on the wire while data flow, $t_0$ the cost of one round trip of request and reply, and
$t_w$ the idle time between two of OOS's writes. The port then delivers

$$
\Gamma(S) = \frac{S}{t(S)} . \tag{12}
$$

The measurement fixes one point: $S$ = 20 KiB at 14.4 MB/s, i.e. $t = 20{,}480\ \text{B}/14.4\ \text{MB/s} = 1.42$ ms
per transfer. With $\Gamma_w$ = 40 MB/s, about what the HackRF One sustains below, and $t_w = 0$, Eq. (11) leaves
$t_0 = 1.42 - 0.51 = 0.91$ ms per round trip, most of each transfer. Neither $\Gamma_w$ nor $t_w$ has been measured on
the scope, so the table and Figure 15 take 30 or 40 MB/s and 0 or 50 µs.

| Request size $S$ | $\Gamma(S)$ with $\Gamma_w$ = 40 MB/s | $\Gamma(S)$ with $\Gamma_w$ = 30 MB/s |
|---|---|---|
| 20 KiB, pyvisa's default (measured) | 14.4 MB/s | 14.4 MB/s |
| 64 KiB | 24.7–25.7 MB/s | 21.7–22.4 MB/s |
| 256 KiB | 32.1–35.1 MB/s | 25.8–27.7 MB/s |
| 1 MiB, OOS's cap | 34.7–38.7 MB/s | 27.0–29.4 MB/s |
| 3.75 MB, the record in one transfer | 35.4–39.6 MB/s | 27.4–29.8 MB/s |

The lower value of each range is for $t_w$ = 50 µs, the upper for $t_w = 0$.

![Figure 15](figures/dhr_usb_requests.png)

*Figure 15. Rate delivered by the rear USB port against the size of one USBTMC request, by Eqs. (11) and (12), with
$t_0$ fitted to the measured point for each pair of wire rate $\Gamma_w$ and gap $t_w$; dotted lines mark reference
rates on USB 2.0 High Speed. Script: `scripts_archive/usb_throughput_model.py`.*

**How SDR dongles use the same bus.** None of them asks for each block. Each streams on a vendor-specific bulk
endpoint, and its host library keeps several large transfers queued, so the bus never waits for software (sources in
`sources/usb_streaming/`).

| Device | How the data are read | Rate on USB 2.0 High Speed |
|---|---|---|
| HackRF One | 4 asynchronous transfers of 256 KiB in flight | 20 Msps of 8-bit I and Q, i.e. 40 MB/s |
| Airspy | 16 transfers of 256 KiB in flight; optional 12-bit packing, 25 % fewer bytes | not checked here |
| RTL-SDR | 15 transfers of 256 KiB in flight, in buffers without copies | at most 3.2 MS/s of 8-bit I and Q, i.e. 6.4 MB/s |
| ADALM-PLUTO, IIOD USB backend | a Zynq running Linux with a FunctionFS gadget and plain writes of large blocks, as on the scope | 26.1 MiB/s (27.4 MB/s), measured by ADI |
| ADALM-PLUTO, IIOD over RNDIS | the same data through a network gadget | 20.4 MiB/s (21.4 MB/s), measured by ADI |

The Pluto is the scope's closest relative, and its 27 MB/s with plain large writes is a realistic first target. The
HackRF's 40 MB/s shows what the bus allows with deep queues.

**What follows for the scope, in order of effort.**
1. *Larger requests on the computer.* pyvisa's `chunk_size` set to 1 MiB, NI-VISA, or Linux's `/dev/usbtmcN` (Figure 16) give
   about 27–39 MB/s by Eq. (12), with no change on the scope. Re-measuring the same record this way also measures
   $\Gamma_w$ and $t_0$.
2. *One write per transfer and no 1 MiB cap in OOS.* That removes $t_w$ and the round trips inside a long reply (Figure 17),
   i.e. it reaches the upper ends of the ranges above.
3. *A streaming interface beside USBTMC* for the DDC and digitizer streams (Figure 18). A vendor-specific bulk function on
   FunctionFS writes the stream formatter's numbered packets continuously; the computer keeps 8–16 transfers of
   256 KiB queued with libusb, as the dongles do; Windows binds WinUSB through the Microsoft OS descriptors that OOS
   already sends for USBTMC. Expect about 27 MB/s with plain large writes, as on the Pluto, and up to about 40 MB/s
   with several writes queued on the scope. That needs FunctionFS's asynchronous I/O, which OOS's ADR 0080 avoids.
4. *CDC-NCM in place of RNDIS and ECM* for the network over the cable, as OOS's issue #570 proposes for Windows (Figure 19). It
   packs many network frames into one USB transfer and gives sockets to any program; the Pluto shows a network gadget
   costing about 22 % against its own bulk protocol.
5. *Fewer bytes per sample.* Words sized to the band's SNR (Eq. 8; Figure 20): 12-bit packing, as the Airspy offers, or 8+8 bits
   for wide bands, as the HackRF uses.

![Figure 16](figures/flow/ddc_usbtmc_large.png)

*Figure 16. Step 1 for the rear port (Section 4): 1 MiB requests from the computer, with no change on the scope. Eq. (12) estimates about 27–39 MB/s, still limited by OOS's 16 KiB writes and 1 MiB cap, and the re-measurement fixes $\Gamma_w$ and $t_0$ of Eq. (11). Script: `scripts_archive/flow_ddc.py`.*

![Figure 17](figures/flow/ddc_usbtmc_oos.png)

*Figure 17. Step 2 for the rear port (Section 4): one write per transfer and no 1 MiB cap in OOS, with 1 MiB requests from the computer. Removing $t_w$ and the round trips inside a long reply reaches the upper ends of the ranges of Eq. (12) and Figure 15. Script: `scripts_archive/flow_ddc.py`.*

![Figure 18](figures/flow/ddc_usb_bulk.png)

*Figure 18. A streaming bulk interface beside USBTMC (Section 4): a vendor-specific function on FunctionFS writes the formatter's packets, and libusb keeps 8–16 transfers of 256 KiB queued. The estimate is about 27 MB/s with (a) plain large writes, as on the Pluto, and up to about 40 MB/s with (b) queued asynchronous writes, resting on the Pluto and the HackRF, not on the scope (Section 8). Script: `scripts_archive/flow_ddc.py`.*

![Figure 19](figures/flow/ddc_usb_network.png)

*Figure 19. The network over the rear cable (Section 4): CDC-NCM in place of RNDIS and ECM packs many frames into one USB transfer and gives sockets to any program. Untested on the scope; on the Pluto RNDIS carried 21.4 MB/s, about 22 % below its own bulk protocol. Script: `scripts_archive/flow_ddc.py`.*

| Stream rate | 16+16 bit | 12+12 bit, packed | 8+8 bit |
|---|---|---|---|
| 14.4 MB/s, USBTMC today | 3.6 MSa/s (2.9 MHz band) | 4.8 MSa/s (3.8 MHz) | 7.2 MSa/s (5.8 MHz) |
| 27.4 MB/s, Pluto-like | 6.8 MSa/s (5.5 MHz) | 9.1 MSa/s (7.3 MHz) | 13.7 MSa/s (11.0 MHz) |
| 40 MB/s, HackRF-like | 10.0 MSa/s (8.0 MHz) | 13.3 MSa/s (10.7 MHz) | 20.0 MSa/s (16.0 MHz) |

The table gives one DDC's complex samples per second and its band of $0.8 f_\text{out}$. The rear port is High Speed
only, so USB 2.0's 53.2 MB/s stays the ceiling and about 40 MB/s the realistic top.

![Figure 20](figures/flow/ddc_packing.png)

*Figure 20. Fewer bytes per sample (Section 4): words sized to the band's SNR by Eq. (8), 12+12 bits packed or 8+8 bits, raise one DDC's complex rate from 2.9 to 3.9 or 5.85 MSa/s on Ethernet and from 3.6–10.0 to 4.8–13.3 or 7.2–20.0 MSa/s on USB. Not costed in gateware. Script: `scripts_archive/flow_ddc.py`.*

**Getting the most out of Ethernet.** Ethernet is the path every bench has, but unlike USBTMC its measured 11.7 MB/s
already sits at the wire. The RK3399's MAC talks RMII to a Motorcomm YT8512, a 10/100 PHY, so the link runs at
100 Mbit/s by hardware, and only a different PHY and board would make it gigabit (main note Section 5.7). What is left
is framing. A frame with $p$ bytes of payload occupies $p + 38$ bytes on the wire (preamble and start delimiter 8,
header 14, frame check 4, inter-frame gap 12), so with a maximum frame payload of $M_\text{TU}$ bytes a stream gets

$$
\Gamma = \frac{100\ \text{Mbit/s}}{8\ \text{bit/B}} \cdot \frac{p}{M_\text{TU} + 38\ \text{B}} , \tag{13}
$$

i.e. $12.5\ \text{MB/s} \times 1448/1538 = 11.77$ MB/s for TCP with timestamps, the main note's Eq. 19, of which the
measured 11.7 MB/s is 99.4 %.

| Payload type | $p$ of the bytes on the wire | Share of the wire | $\Gamma$ |
|---|---|---|---|
| TCP with timestamps (IP 20 B, TCP 20 B, options 12 B), today | 1448 of 1538 B | 94.1 % | 11.77 MB/s |
| TCP without timestamps | 1460 of 1538 B | 94.9 % | 11.87 MB/s |
| UDP (IP 20 B, UDP 8 B) | 1472 of 1538 B | 95.7 % | 11.96 MB/s |
| Raw Ethernet frames with an own EtherType | 1500 of 1538 B | 97.5 % | 12.19 MB/s |
| Jumbo frames of 9000 B, UDP, if both ends take them at 100 Mbit/s | 8972 of 9038 B | 99.3 % | 12.41 MB/s |

![Figure 21](figures/flow/ddc_eth_alternatives.png)

*Figure 21. The leaner Ethernet protocols of Section 4 beside TCP with timestamps (11.77 MB/s, Eq. 13): (a) TCP without timestamps, (b) UDP, (c) own EtherType and (d) jumbo frames, 11.87–12.41 MB/s. Not adopted: they gain at most 4–6 % and cost TCP's retransmission or the standard network stack. Script: `scripts_archive/flow_ddc.py`.*

What follows for Ethernet:
- *A leaner protocol gains at most 4–6 %*, 0.4–0.7 MB/s (Figure 21), and costs TCP's retransmission or the computer's standard
  network stack. That is not worth a protocol of its own. UDP would only make a loss visible at once through the
  stream's own sample counters instead of TCP's delay; for gap-free records TCP's retransmission is the better trade.
- *The link must actually run at 100 Mbit/s.* A user saw it come up at 10 Mbit/s after every cold start, where TCP
  carries only 1.2 MB/s; OOS restarts the autonegotiation once when it sees that (OOS `docs/network.md`, Section 2).
  A stream should check the speed before it starts.
- *Fewer bytes per sample* help as much as on USB: at 11.7 MB/s, 12-bit packing carries 3.9 MSa/s complex (3.1 MHz of
  band) and 8+8 bits 5.85 MSa/s (4.7 MHz), against 2.9 MSa/s with 16+16 bits.
- *The faster networks of the scope are the other ports*: the network over the rear USB cable, where the Pluto's
  RNDIS carried 21.4 MB/s and CDC-NCM should do better; a USB 2 gigabit Ethernet adapter on the front port, which
  carried 28.5–35.2 MB/s on an MHO900 and needs the `r8152` driver on the DHO (main note Section 5.7). A Wi-Fi 6 stick
  on the front port is no faster than the cable: OOS measured 80 MiB in 8 s, about 10.5 MB/s, on a DHO924S (OOS ADR
  0027, Realtek RTL8851BU at a 540 Mbit/s link rate).

**How the Ethernet stream is built.** Because the wire, not the protocol, sets the rate (Figure 22), the implementation can stay
plain and put its care into never losing data unnoticed.
- *From the FPGA to the RK3399's RAM.* The stream formatter's numbered packets go through the PCIe DMA's card-to-host
  channel into a ring of buffers in the RK3399's RAM, mapped once and chained by descriptors rather than pinned per
  read (main note Section 5.5). The same packets serve USB, Ethernet and the DDR3 capture, so one parser on the computer
  reads them all.
- *From the RAM to the wire.* A server thread on the RK3399 takes complete packets from the ring and writes them with
  plain `send()` calls to one TCP connection of its own, beside SCPI's port 5555 and the other services of OOS. One
  connection carries every stream, since each packet names its source. At 11.7 MB/s, about 8,100 full frames per
  second, the copies cost the A72 cores nothing worth avoiding, so no zero-copy path is needed.
- *Buffers for the computer's stalls.* A socket send buffer of a few megabytes covers short pauses of the computer
  (100 ms at 11.7 MB/s is 1.2 MB). The RAM ring covers long ones: 1 GiB holds about 92 s. When the ring does
  overrun, the formatter's overflow count says how many samples were lost and where, so a record is either provably
  complete or says where it is not.
- *Checks before the stream starts.* The server compares the configured data rate of Eq. (9) with 11.7 MB/s and
  reads the link speed from `/sys/class/net/eth0/speed`: a link that came up at 10 Mbit/s carries only 1.2 MB/s, and
  the stream should refuse to start, or say so, rather than overflow.
- *On the computer.* A client that receives into a preallocated buffer (`recv_into` in Python, or C) and checks the
  sample counters keeps up with 12 MB/s easily; SCPI on port 5555 stays the control channel.

![Figure 22](figures/flow/ddc_eth_tcp.png)

*Figure 22. The chosen Ethernet stream (Section 4): packets from the ring go through a server thread's plain `send()` on one TCP connection and the 10/100 PHY to a client that checks the sample counters, with SCPI on port 5555 for control. It carries 11.7 MB/s, measured, 99.4 % of Eq. (13), and refuses a 10 Mbit/s link. Script: `scripts_archive/flow_ddc.py`.*

**Gap-free, and provably so.** Each packet carries the index of its first sample at its own rate and the count of
samples lost to overflow since the last packet. The host checks that consecutive packets join without a gap, as the
time tagger does with its heartbeats (`Time_tagging_implementation_plan.md`, Section 4). A path is gap-free as long as
$\Gamma$ stays below its sustained rate and the buffers cover the host's stalls.

**Through the DAC (S models).** The generator's AD9744 is a 14-bit DAC fed by the FPGA at 156.25 MSa/s, one sample
per clock (main note Section 5.5). An own image can send it any signal the decimators produce (Figure 23):
- a demodulator's $X$, $Y$, magnitude or phase as a voltage, as a lock-in's analog output does;
- a band of the input shifted to an IF $f_\text{IF}$, by modulating the complex output back onto a carrier,

  $$
  y = I\cos(2\pi f_\text{IF} t) - Q\sin(2\pi f_\text{IF} t) , \tag{14}
  $$

  so that a band received at, say, 200 MHz appears at 10.7 MHz, $0.8 f_\text{out}$ wide. $I$ and $Q$ each need an
  interpolator to 156.25 MSa/s for this, which the narrowband up-converter of Section 6.7 provides (1,350 LUTs, 2 DSP
  slices) beyond the DAC output stage's 850 LUTs;
- the high-resolution digitizer's filtered signal, i.e. a digital filter with an analog output;
- a servo output from a PID controller, as in the main note's Section 5.9;
- a waveform streamed from the host, out of the RK3399's RAM or from a computer through it, whose rates, buffers and
  cost Section 6.7 works out.

These are the eight sources among which the DAC output stage selects, with a demodulator's $X$, $Y$, magnitude and
phase counted separately. The stage's time-shared CORDIC computes the magnitude and phase from a DDC's $I$ and $Q$;
its other items are a third-order interpolator that brings a slow source such as $X$ to 156.25 MSa/s, scaling and
offset, the IF modulator of Eq. (14) and the sum with the generator's DDS (Section 6.1).

Its limits:
- *One output*, on the S models only. $I$ and $Q$ together need Eq. (14) or the MHO900's two channels.
- *Bandwidth.* 156.25 MSa/s; the reconstruction filter is flat to 25 MHz, where Rigol's flatness tables end, and
  passes 60 MHz within 0.5 dB, where the first image is only about 45 dB down and the DAC's hold costs 2.2 dB (main note
  Section 5.5).
- *Range and quality.* Full scale is 0.73 or 7.45 Vpp into 50 Ω, set by relay pads (main note Section 5.11). The DAC's
  data sheet gives an SFDR of 73–80 dBc and an SNR of 70–77 dB over its Nyquist band; in a narrow output band the noise
  is much lower. Rigol specifies the generator's harmonics only at −40 dBc, while its parts would allow −60 to
  −70 dBc (main note Section 5.11).
- *Latency.* The decimation filters dominate. The CIC delays by $N(R_\text{CIC}-1)/2 \approx 2.5\,R_\text{CIC}$
  clocks and the FIR by 23.5 of its input samples, i.e. $23.5\,R_\text{CIC}$ clocks, which with Eq. (4) adds up to

  $$
  \tau \approx \frac{13}{f_\text{out}} + 0.26\ \mu\text{s} + \tau_\text{filter} , \tag{15}
  $$

  where 0.26 µs is the pipeline of the main note's Eq. (31) and $\tau_\text{filter}$ = 9–14 ns is the output filter's
  group delay (main note Section 5.11). A loop closed through the DAC crosses over at $f_c = 1/(8\tau)$
  (main note Eq. 43): 43 kHz at 4.88 MSa/s, 11.5 kHz at 1.22 MSa/s. A servo that needs more takes a short CIC without
  the FIR, near the 0.26 µs of the main note's Eq. (31).

![Figure 23](figures/flow/ddc_dac_output.png)

*Figure 23. The DAC output on the S models (Section 4): a source selector and the DAC stage (interpolator, CORDIC, IF modulator of Eq. (14); 850 LUTs, 3 DSP slices) drive the AD9744 at 156.25 MSa/s, flat to 25 MHz. The PID and the short CIC are not counted (dotted); the eight sources are the signals of Section 4, with $X$, $Y$, magnitude and phase counted separately, the CORDIC computes the magnitude and phase from $I$ and $Q$, and the latency follows Eq. (15). Script: `scripts_archive/flow_ddc.py`.*

**Through AUX OUT.** AUX OUT is an FPGA output, on the DHO models without the generator as well (main note Section
5.12). Driven by a second-order
sigma-delta modulator at 156.25 MHz and followed by an external RC filter, it gives a slow analog output (Figure 24), for example
a lock-in's magnitude to a chart recorder. Its accuracy depends on the output's supply and edges and has not been
characterised.

![Figure 24](figures/flow/ddc_aux_out.png)

*Figure 24. A slow analog output on AUX OUT (Section 4): a second-order sigma-delta modulator at 156.25 MHz (100 LUTs) drives the FPGA pin, also on the models without the generator, through an external RC filter. Its accuracy has not been characterised. Script: `scripts_archive/flow_ddc.py`.*

## 5. Running them at the same time

Why it matters: both instruments read the same samples, so the question is only whether the outputs and the fabric
carry both.

- **The signal chains are independent.** The DDCs and the digitizer (Figure 25) tap the same eight samples per clock and share
  only the clock, which makes all of their outputs phase-coherent with each other and with the generator.
- **The data rates add** by Eq. (9). Two narrowband DDCs and four high-resolution channels, all at 305 kSa/s with
  16-bit words, give 4.9 MB/s and fit Ethernet. At 1.22 MSa/s they give 19.5 MB/s, beyond Ethernet and the measured
  USBTMC rate, but within a USB stick, or the rear port once it streams at about 27–40 MB/s (Section 4). One wideband
  DDC with the four channels at
  1.22 MSa/s gives 322 MB/s, which only PCIe and the DDR3 take: 1.7 s in 512 MiB, 0.83 s in 256 MiB, 3.3 s in a
  1 GiB ring buffer.
- **The DAC carries one signal** while the others stream, e.g. a demodulator's $X$ for a servo while its $I/Q$ and the
  digitizer's channels go to the host.
- **The fabric decides how much runs at once** (Section 6). Beside the scope part, two narrowband DDCs with the DAC
  output, or the four-channel digitizer, fit, but not both. In a dedicated image, two DDCs, the digitizer, the DAC
  output and the DDR3 fit together, tightly. With the digitizer's adders moved into DSP slices, one DDC, the digitizer
  and the DAC output fit beside the scope after all, and the dedicated image comfortably (Section 6.3). Each alone in
  an image of its own, with a basic preview scope, fits with room to spare (Section 6.4).

![Figure 25](figures/flow/ddc_both_at_once.png)

*Figure 25. Both instruments at once (Section 5): DDCs and digitizer share only the clock, their rates add by Eq. (9), and the DAC carries one signal. 4.9 MB/s fits Ethernet, 19.5 MB/s a USB stick or USB streaming, 322 MB/s only PCIe or the DDR3; both fit together only in a dedicated image, tightly (D1, 82 %, Section 6.2). Script: `scripts_archive/flow_ddc.py`.*

## 6. What fits, and how the figures were estimated

Why it matters: the fabric is shared with the infrastructure every image carries, and LUTs bind first.

### 6.1 How the figures were estimated

The fixed parts are the main note's (Section 5.8): the scope part of an image that keeps the scope, 29,382 LUTs,
34,090 flip-flops, 10 DSP48E1 and 45 BRAM36; the infrastructure of a dedicated image, 18,818 LUTs, 22,953
flip-flops, no DSP slice and 31 BRAM36; a ×16 DDR3 controller for the acquisition chip, 4,564 LUTs from a user
report; and the generator's DDS, 1,000 LUTs, 2 DSP slices and 6 BRAM36, a round estimate. Of the scope part's LUTs,
64 % are published figures, the PCIe DMA and the DDR3 controller, and the rest are round estimates that have not been
itemized. Every dedicated image below that keeps a DDR3 counts this ×16 controller. It is the right block for the
acquisition chip. The DHO900's pair on the processing system needs no controller in the fabric, only write and read
paths to the processing system's AXI ports, whose cost has not been estimated; for that memory the 4,564 LUTs hold
their place, as the 7,300 LUTs of a ×32 controller do in the main note's budget (Section 5.8).

The new blocks are counted item by item with the rules of the time-tagging plan (its Section 6.1), repeated here. An
adder, subtractor, counter or accumulator of $n$ bits takes, in LUTs $L$ and flip-flops $F$,

$$
L = n,\qquad F = n , \tag{16}
$$

and a comparator one flip-flop for its result. A multiplexer of $m \le 16$ inputs and $w$ bits takes

$$
L = w\left\lceil \frac{m}{4} \right\rceil , \tag{17}
$$

a delay line of up to 32 clocks one LUT per bit, and each product of up to 25 × 18 bits one DSP48E1. A memory of depth
$D$ and width $W$ takes the fewest block RAMs over the shapes $(D_a, W_a)$ from 512 × 72 to 32K × 1, counting a
RAMB18 as half a RAMB36:

$$
B = \min_{(D_a,\,W_a)} \left\lceil \frac{D}{D_a} \right\rceil \left\lceil \frac{W}{W_a} \right\rceil . \tag{18}
$$

Control that the items do not cover enters as a stated lump. The LUTs and flip-flops of each block are multiplied by
an allowance for logic that an item list misses and rounded up to 50,

$$
L_\text{block} = \left\lceil k_a \sum_i L_i \right\rceil_{50},\qquad k_a = 1.5 , \tag{19}
$$

and the same for $F$; DSP slices and block RAM follow from the chosen multipliers and memories and are not
multiplied. The narrowband DDC shows the counting; `scripts_archive/dhr_budget.py` prints every block the same way.

| Item | Rule | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|---|
| NCO: 48-bit accumulator, phase offsets of samples 1–7, seven 16-bit adds | Eq. (16), register | 160 | 496 | 0 | 0 |
| NCO: quarter-wave folding, address complement and sine/cosine swap for 8 samples | Eq. (17) | 368 | 368 | 0 | 0 |
| NCO: signs to the DSP slices, control | lump | 46 | 46 | 0 | 0 |
| NCO: tables, 4 dual-port copies of 1,024 × 36 bit | Eq. (18) | 0 | 0 | 0 | 4 |
| Mixer: 16 products, summed eight at a time along the cascade | one DSP per product | 0 | 0 | 16 | 0 |
| Mixer: alignment of samples and sine/cosine for the cascade, 7 × 48 bit | delay line | 336 | 0 | 0 | 0 |
| CIC integrators, pruned widths 84/76/68/60/52 bit, I and Q | Eq. (16) | 680 | 680 | 0 | 0 |
| CIC combs, one time-shared 52-bit subtractor each for I and Q, control | Eq. (16), lump | 144 | 124 | 0 | 0 |
| Programmable scaling, 24 of the bits in 4-bit steps, I and Q | Eq. (17) | 192 | 48 | 0 | 0 |
| Compensation FIR, time-shared, with its memory and control | DSP, Eq. (18), lump | 120 | 120 | 2 | 0.5 |
| Rounding, output FIFO of 512 × 64 bit, 48-bit sample counter | lump, Eq. (18), Eq. (16) | 88 | 112 | 0 | 1 |
| Sum of the items | | 2,134 | 1,994 | 18 | 5.5 |

By Eq. (19) the narrowband DDC takes $\lceil 1.5 \times 2{,}134 \rceil_{50} = 3{,}250$ LUTs and
$\lceil 1.5 \times 1{,}994 \rceil_{50} = 3{,}000$ flip-flops, with 18 DSP slices and 5.5 BRAM36. The main note's
round figure for a demodulator was 3,300 LUTs, 18 DSP slices and 6 BRAM36 (Section 5.8).

| Block | What dominates | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|---|
| Narrowband DDC | CIC integrators, NCO folding, cascade alignment | 3,250 | 3,000 | 18 | 5.5 |
| Wideband DDC | 98 adders of the polyphase CIC; FIR at 156.25 MSa/s | 5,050 | 6,200 | 46 | 5 |
| High-resolution digitizer, four channels | four CIC integrator chains; 49 polyphase adders | 4,700 | 4,300 | 3 | 2 |
| DAC output stage | interpolator, CORDIC, IF modulator | 850 | 900 | 3 | 1 |
| AUX OUT sigma-delta modulator | two 24-bit integrators | 100 | 100 | 0 | 0 |
| Stream formatter | arbiter, overflow counters, host registers, elastic FIFO | 1,000 | 1,700 | 0 | 2 |
| Capture into the scope part's record memory | a 2:1 selector of 128 bit | 200 | 200 | 0 | 0 |
| DDR3 capture and elastic-buffer logic, dedicated image | addresses, burst FIFOs, selector | 450 | 450 | 0 | 4 |

The wideband DDC has no second CIC with a rate change $R_\text{CIC}$: its 48-tap FIR takes the polyphase CIC's 156.25 MSa/s
straight down to 78.1 MSa/s, Eq. (4) with $R_\text{CIC} = 1$. Its items are the NCO of the narrowband DDC (574 LUTs,
4 BRAM36), the 16 products on 16 DSP slices, the polyphase CIC's 98 adders of about 24 bits (2,352 LUTs) with 50 LUTs
of rounding between its stages, the FIR on 24 DSP slices with its delay lines and control (196 LUTs), an optional
half-band by 2 to 39 MSa/s on 6 DSP slices (100 LUTs), and the rounding, the output FIFO and the sample counter
(88 LUTs, 1 BRAM36): 3,360 LUTs, 46 DSP slices and 5 BRAM36 before the allowance, 5,050 LUTs by Eq. (19). The
spectrum-analyser plan uses this count for its front end, without the half-band to 39 MSa/s, the rounding, the output
FIFO and the sample counter: 4,800 LUTs, 40 DSP slices and 4 BRAM36 with the 48-tap FIR, and the same LUTs with 28 DSP
slices when the half-band of Section 6.3 replaces the FIR.

### 6.2 The design points

The verdicts follow the main note: "fits" below 80 % of every resource, "tight" from 80 to 85 %, "over the limit"
above 85 %, the practical limit for placement and timing at 156.25 MHz (a rule of thumb).

| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| S1: scope + 2 narrowband DDCs + DAC output (Figure 26) | 37,932 (82 %) | 42,890 (46 %) | 49 (31 %) | 59 (62 %) | tight |
| S2: scope + high-resolution digitizer, four channels (Figure 27) | 35,282 (76 %) | 40,290 (44 %) | 13 (8 %) | 49 (52 %) | fits |
| S3: scope + 1 narrowband DDC + digitizer + DAC output (Figure 28) | 39,382 (85 %) | 44,190 (48 %) | 34 (21 %) | 56 (59 %) | over the limit |
| D1: 2 narrowband DDCs + digitizer + DAC output + DDR3 (Figure 29) | 37,982 (82 %) | 40,540 (44 %) | 44 (28 %) | 59 (62 %) | tight |
| D2: 4 narrowband DDCs + DAC output (Figure 30) | 34,768 (75 %) | 38,853 (42 %) | 77 (48 %) | 62 (65 %) | fits |
| D3: DDC receiver, saving to DDR3 or streaming (Figure 31) | 29,882 (65 %) | 34,240 (37 %) | 46 (29 %) | 44 (46 %) | fits |
| D4: time tagger + 2 narrowband DDCs + digitizer (Figure 32) | 37,118 (80 %) | 42,653 (46 %) | 43 (27 %) | 72 (76 %) | tight |

Every stream-producing point includes the stream formatter; S1–S3 capture through the scope part's memory, D1 and D3
carry their own DDR3 controller, and D1 and D2 the generator's DDS and the AUX OUT modulator (100 LUTs). D4 takes the
time tagger's blocks from that plan (`scripts_archive/tt_budget.py`). The DDR3 controller of D1 and D3 is the ×16 one
of the acquisition chip (Section 6.1); where they use the DHO900's pair on the processing system instead, its 4,564
LUTs stand for the AXI paths, so D1's "tight" and D3's "fits" then rest on that placeholder.

![Figure 26](figures/flow/ddc_point_s1.png)

*Figure 26. Design point S1 (Section 6.2): the scope part (fixed part, 29,382 LUTs), two narrowband DDCs, the formatter, the selector into the record memory and the DAC stage. Tight at 82 % of the LUTs; 77.6 % and fits with the DDCs' integrators in DSP slices (Section 6.3). Script: `scripts_archive/flow_ddc.py`.*

![Figure 27](figures/flow/ddc_point_s2.png)

*Figure 27. Design point S2 (Section 6.2): the scope part with the four-channel digitizer, the formatter and the selector into the record memory. It fits at 76 % of the LUTs. Script: `scripts_archive/flow_ddc.py`.*

![Figure 28](figures/flow/ddc_point_s3.png)

*Figure 28. Design point S3 (Section 6.2): the scope part with one narrowband DDC, the digitizer and the DAC stage. Over the limit at 85 % of the LUTs; 78.4 % and fits with the digitizer's adders in DSP slices (Section 6.3). Script: `scripts_archive/flow_ddc.py`.*

![Figure 29](figures/flow/ddc_point_d1.png)

*Figure 29. Design point D1, a dedicated image (Section 6.2): two narrowband DDCs, the digitizer, the formatter, the DDR3, the DAC stage with the DDS and the AUX modulator. Tight at 82 % of the LUTs, the AUX modulator's 100 LUTs included. Script: `scripts_archive/flow_ddc.py`.*

![Figure 30](figures/flow/ddc_point_d2.png)

*Figure 30. Design point D2 (Section 6.2): four narrowband DDCs, the formatter, the DAC stage with the DDS and the AUX modulator. It fits at 75 % of the LUTs, the AUX modulator's 100 LUTs included. Script: `scripts_archive/flow_ddc.py`.*

![Figure 31](figures/flow/ddc_point_d3.png)

*Figure 31. Design point D3, the DDC receiver (Section 6.2): the wideband DDC, the formatter, the PCIe DMA and the DDR3 with its controller and logic. It fits at 65 % of the LUTs. Script: `scripts_archive/flow_ddc.py`.*

![Figure 32](figures/flow/ddc_point_d4.png)

*Figure 32. Design point D4 (Section 6.2): the time tagger, whose blocks the time-tagging plan counts, two narrowband DDCs and the digitizer, without the DDR3 and the DAC. At 80.3 % of the LUTs it is tight, just past the edge of "fits"; with the digitizer's adders in DSP slices (Section 6.3) it takes 73.5 % of the LUTs and 65 % of the DSP slices and fits. Script: `scripts_archive/flow_ddc.py`.*

![Figure 33](figures/dhr_budget.png)

*Figure 33. Share of the XC7Z015 used by the design points of the table. S1–S3 keep the scope part in the image; D1–D4
are dedicated images. The grey dashed line marks the 85 % practical limit, the black line the device's capacity.
Script: `scripts_archive/dhr_budget.py`.*

What the table and Figure 33 say:
- **LUTs bind, never DSP slices or block RAM.** The PCIe DMA alone takes 14,318 LUTs, 31 % of the device.
- **Beside the scope, one of the two instruments fits.** Two DDCs with the DAC output come to 82 % (S1), the
  four-channel digitizer to 76 % (S2); both together pass the limit (S3).
- **In a dedicated image both fit with the DAC output and the DDR3**, tightly (D1, 82 %). Four DDCs with the DAC fit
  comfortably (D2), and so does the DDC receiver that saves to the DDR3 or streams to the host (D3).
- **The time tagger with two DDCs and the digitizer is tight** in a dedicated image without the DDR3 and the DAC (D4,
  80.3 %), just past the edge of "fits"; with the digitizer's adders in DSP slices it fits (Section 6.3).

With ±30 % on the LUTs of the new blocks, S1, D1 and D4 can each move by one class; synthesis of the narrowband DDC
and the digitizer (Section 7, Step 1) settles them. Section 6.3 shows how moving the filters' adders into DSP slices
changes the verdicts of S1, S3, D1 and D4.

### 6.3 Saving LUTs in the filters

Why it matters: LUTs bind in every design point above, while a third or more of the DSP slices stay idle, and most of
the new blocks' LUTs sit in the decimation filters. Two things help: handing part of the filtering to the stage after
it, and moving adders from LUTs into DSP slices.

**What the filters can hand on.** The compensation FIR does two jobs: it flattens the CIC's droop, and it filters
before the last decimation by 2. At the band edge, a fifth of its output rate, the five-stage CIC's droop is

$$
\left|\frac{\sin(0.2\pi)}{0.2\pi}\right|^{5} = 0.935^{5} = 0.716 ,\ \text{i.e.}\ -2.9\ \text{dB} , \tag{20}
$$

and 2.85 dB for the wideband front end's CIC of 8 at 31.25 MHz. That correction (Figure 34) can move to wherever the data go
next. A lock-in's time-constant filter is far narrower than the band, so it never sees the droop and needs no
correction at all. A receiver's software on the computer can equalise with a fixed correction. The spectrum analyser
corrects each column of its display (`RTSA_implementation_plan.md`, Section 3).

![Figure 34](figures/flow/ddc_droop_downstream.png)

*Figure 34. Handing the droop on (Section 6.3): after the decimating filter the correction of Eq. (20), 2.9 dB at the band edge, moves to where the data go next: a lock-in needs none, a receiver's software corrects with a fixed curve, and the spectrum analyser adds a fixed dB offset per column in its level stage (`RTSA_implementation_plan.md`, Section 3). Script: `scripts_archive/flow_ddc.py`.*

The filtering before the decimation by 2 cannot move (Figure 35). Without it, the CIC alone folds onto the edge of a band
reaching to a fraction $\beta$ of the output rate the components it attenuates by only

$$
\left|\frac{\sin\big((1-\beta)\pi\big)}{(1-\beta)\pi}\right|^{5} , \tag{21}
$$

29.7 dB for $\beta = 0.4$, the band edge of Eq. (4); 52.3 dB for $\beta = 0.25$; and 63.1 dB only for $\beta = 0.2$,
i.e. with half the band thrown away. Once the droop is corrected downstream, though, the decimating filter only has
to pass to 0.2 and stop from 0.3 of its input rate, which a half-band filter does with every other coefficient zero (Figure 36). A
Kaiser-window design reaches 64 dB with 47 taps (39 and 43 taps give 59 dB) and needs 12 multiplications per output
with its symmetry, against 24 for the 48-tap FIR. The wideband DDC's filter then takes 12 DSP slices instead of 24.
The narrowband DDC's time-shared filter is too small for the change to matter. A lock-in needs neither of the FIR's
jobs. Its time-constant filter keeps a band far narrower than the DDC's, and within a fifth of the CIC's output rate
the CIC alone rejects the aliases by 63.1 dB or more (Eq. 21). The lock-in DDC below therefore has no FIR and no
decimation by 2: the CIC's output, at $f_\text{clk}/R_\text{CIC}$, goes straight to the time-constant filter, as in
Section 6.8.

![Figure 35](figures/flow/ddc_no_decimating_filter.png)

*Figure 35. Dropping the filter before the last decimation by 2, rejected in Section 6.3: the CIC alone leaves aliases 29.7 dB down at a band edge of 0.4, 52.3 dB at 0.25 and 63.1 dB only at 0.2 (Eq. 21), with half the band thrown away. Script: `scripts_archive/flow_ddc.py`.*

![Figure 36](figures/flow/ddc_halfband.png)

*Figure 36. The half-band decimator of Section 6.3 in place of the 48-tap FIR, the droop corrected downstream: a 47-tap Kaiser design reaches 64 dB with 12 multiplications per output instead of 24. The wideband DDC's filter then takes 12 DSP slices instead of 24. Script: `scripts_archive/flow_ddc.py`.*

**What moves into DSP slices.** The polyphase CIC's adders and the CIC integrators run at the full fabric clock, so
no later stage can take their work, but they can leave the LUTs. A DSP48E1 in SIMD mode (Figure 37) adds two pairs of 24-bit
numbers per clock, and its 48-bit accumulator is an integrator, with two slices cascaded above 48 bits:

$$
n_\text{DSP} = \left\lceil \frac{n_\text{add}}{2} \right\rceil\ \ \text{for additions of up to 24 bit},\qquad
n_\text{DSP} = \left\lceil \frac{B}{48} \right\rceil\ \ \text{per integrator of}\ B\ \text{bit} . \tag{22}
$$

| Block | What moves into DSP slices | As counted | After the move |
|---|---|---|---|
| Narrowband DDC | CIC integrators of 84 to 52 bit, I and Q: 20 slices | 3,250 LUTs, 18 DSP | 2,200 LUTs, 38 DSP |
| Narrowband DDC for a lock-in (Figure 38) | the same, and no compensation FIR | 3,250 LUTs, 18 DSP | 2,050 LUTs, 36 DSP |
| High-resolution digitizer, four channels | 49 polyphase additions (25 slices) and four integrator chains (36 slices) | 4,700 LUTs, 3 DSP | 1,550 LUTs, 64 DSP |
| Wideband front end at 78.1 MSa/s with the half-band, as the spectrum analyser uses it | 98 polyphase additions (49 slices) | 4,800 LUTs, 28 DSP (40 with the 48-tap FIR) | 1,250 LUTs, 77 DSP |

![Figure 37](figures/flow/ddc_adders_in_dsp.png)

*Figure 37. Moving adders and integrators into DSP slices by Eq. (22) (Section 6.3); the lower row gives each block's LUTs and DSP slices as counted and after the move. The plan calls it a dial, not a switch, up to about 60–75 % of the DSP slices, with placement open until Step 1 (Figure 39). Script: `scripts_archive/flow_ddc.py`.*

![Figure 38](figures/flow/ddc_lockin_ddc.png)

*Figure 38. The narrowband DDC for a lock-in (Section 6.3): integrators in DSP slices and no compensation FIR, since the time-constant filter never sees the droop, for 2,050 LUTs and 36 DSP slices. It has no decimation by 2 after the CIC either: the CIC's output, at $f_\text{clk}/R_\text{CIC}$, goes straight to the time-constant filter, and within a fifth of that rate the CIC alone rejects the aliases by 63.1 dB or more (Eq. 21). Script: `scripts_archive/flow_ddc.py`.*

| Design point | As counted (LUTs, DSP) | With adders in DSP slices (LUTs, DSP) | Verdict after the move |
|---|---|---|---|
| S1: scope + 2 narrowband DDCs + DAC output, DDC integrators moved | 82.1 %, 31 %, tight | 77.6 %, 56 % | fits |
| S3: scope + 1 narrowband DDC + digitizer + DAC output, digitizer moved | 85.2 %, 21 %, over the limit | 78.4 %, 59 % | fits |
| S4: scope + 2 narrowband DDCs + digitizer + DAC output, digitizer moved | not counted | 85.5 %, 71 % | over the limit |
| D1: 2 narrowband DDCs + digitizer + DAC output + DDR3, digitizer moved | 82.2 %, 28 %, tight | 75.4 %, 66 % | fits |
| D1 with the DDC integrators moved as well | 82.2 %, 28 %, tight | 70.8 %, 91 % | over the limit (DSP) |
| D4: time tagger + 2 narrowband DDCs + digitizer, digitizer moved | 80.3 %, 27 %, tight | 73.5 %, 65 % | fits |

Block RAM does not change; it stays at 59–64 % in these points and at 76 % in D4.

![Figure 39](figures/dhr_dsp_trade.png)

*Figure 39. LUT and DSP shares of the design points as counted (open circles) and with adders and integrators moved
into DSP slices (filled circles), by Eq. (22); the dashed arrow moves D1's DDC integrators as well, S4 is shown
after the move only, and D4, the time tagger with two DDCs and the digitizer, moves its digitizer's adders. Shaded: below 80 % of both, "fits"; dashed lines: the 85 % practical limit. Script:
`scripts_archive/dhr_merge_options.py`.*

![Figure 40](figures/flow/ddc_point_s4.png)

*Figure 40. Design point S4 (Section 6.3): the scope part with two narrowband DDCs, the digitizer with its adders in DSP slices and the DAC stage. Over the limit at 85.5 % of the LUTs, with 71 % of the DSP slices. Script: `scripts_archive/flow_ddc.py`.*

What this changes (Figure 39):
- **One DDC, the four-channel digitizer and the DAC output now fit beside the scope** (S3, 78 %), which Section 6.2
  ruled out. Two DDCs with the digitizer still do not (S4; Figure 40).
- **The time tagger with two DDCs and the digitizer fits** once the digitizer's adders move (D4, 73.5 % of the LUTs
  and 65 % of the DSP slices).
- **It is a dial, not a switch.** Moving every adder overshoots on DSP slices (D1, 91 %). Blocks should move until
  the DSP slices reach about 60–75 %.
- **It has to be built that way on purpose.** The SIMD adders and accumulators are instantiated as DSP48E1 primitives
  in the HDL, since the open-source toolchain may not infer them, and eight lanes of data have to reach the DSP
  columns, which only placement settles. The figures carry the same ±30 % as Section 6.1.

### 6.4 One image per feature, with a basic preview scope

Why it matters: every feature fits more easily, and with more of its blocks, in an image of its own. What it then
lacks is a view of the signal, and a basic preview scope gives that for a fraction of the full scope part.

**The preview scope.** It is the smallest part that still shows the signal (Figure 41):
- an edge trigger on one channel (level, slope and hysteresis; auto, normal and single);
- a record of 16 k samples of all channels in block RAM: 16 k in the one-channel mode, 4 k per channel in the
  four-channel mode, i.e. 13.1 µs at the full rate;
- decimation by keeping one sample in $N$, or the minimum and maximum of $N$, for slower time bases;
- the 48-bit clock count at the trigger, so that each record can be placed among the feature's own data.

The host reads a record through the image's DMA as one more kind of packet, about 1 MB/s at 30 records per second,
and OOS draws it. There is no DDR3, no segmented memory, and no math or measurement in the FPGA. Counted with
Eqs. (16)–(19) in `scripts_archive/preview_scope_budget.py`:

| Item | LUTs | Flip-flops | BRAM36 |
|---|---|---|---|
| Trigger: level and re-arm comparisons on 8 samples, registers, counters, state machine | 370 | 232 | 0 |
| Decimation: one sample in $N$; minimum and maximum of $N$ (22 comparisons and selections) | 588 | 326 | 0 |
| Record of 2,048 clocks × 96 bit, its addresses and stop logic | 51 | 42 | 5.5 |
| Read-out through the DMA, clock count at the trigger, host registers | 135 | 447 | 0 |
| Sum of the items | 1,144 | 1,047 | 5.5 |

By Eq. (19) that is 1,750 LUTs and 1,600 flip-flops, no DSP slice and 5.5 BRAM36 (3 BRAM36 with 8 k samples), or
about 950 LUTs without the minimum-and-maximum decimation. The full scope part costs 10,564 LUTs, 10 DSP slices and
14 BRAM36 more than a dedicated image's infrastructure (its ×16 DDR3 controller, trigger and read path, and the
generator's DDS), so the preview saves 8,814 LUTs, 19 % of the device, and 8.5 BRAM36.

![Figure 41](figures/flow/ddc_preview_scope.png)

*Figure 41. The basic preview scope of Section 6.4: an edge trigger on one channel, decimation by one sample in $N$ or minimum and maximum, a 16 k-sample record in block RAM and a read-out through the DMA with the 48-bit clock count; OOS draws about 1 MB/s. By Eq. (19) it takes 1,750 LUTs and 5.5 BRAM36 and saves 8,814 LUTs against the full scope part. Script: `scripts_archive/flow_ddc.py`.*

**Each feature in an image of its own** (Figure 42).

| Image of its own, with the preview scope | LUTs | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|
| Time tagger with CFD, histograms, snippets and edge map (the tagging plan's D2) | 27,918 (60 %) | 13 (8 %) | 70 (74 %) | fits |
| Lock-in: 4 narrowband DDCs, DAC output, DDS (Figure 43) | 36,518 (79 %) | 77 (48 %) | 68 (72 %) | fits |
| High-resolution digitizer, 4 channels, DDR3 capture (Figure 44) | 31,282 (68 %) | 3 (2 %) | 47 (49 %) | fits |
| DDC receiver, saving to DDR3 or streaming (Figure 45) | 31,632 (68 %) | 46 (29 %) | 50 (53 %) | fits |
| DDC and digitizer together: 2 DDCs, digitizer, DAC output, DDR3 (Figure 46) | 39,732 (86 %) | 44 (28 %) | 65 (68 %) | over the limit |
| The same with the digitizer's adders in DSP slices (Section 6.3) | 36,582 (79 %) | 105 (66 %) | 65 (68 %) | fits |

Every image except the tagger also carries the stream formatter (1,000 LUTs). The lock-in and the DDC-and-digitizer
images carry the generator's DDS (1,000 LUTs, 2 DSP slices, 6 BRAM36) and the AUX OUT modulator (100 LUTs) as well,
and the digitizer, the DDC receiver and the DDC-and-digitizer images the ×16 DDR3 controller with its capture logic.
That controller is the acquisition chip's, which these images have free since they carry no scope part (256 MiB for
sure, 512 MiB if A14 is wired). On a DHO900 they can use the processing system's pair (512 MiB) instead, and the
4,564 LUTs then stand for its AXI paths, whose cost has not been estimated; the verdicts of these three rows rest on
that placeholder.

![Figure 42](figures/feature_images_preview.png)

*Figure 42. LUTs and block RAM of each feature's image of its own, with the share of the basic preview scope marked
light. Dotted: 80 %; dashed: the 85 % practical limit. Script: `scripts_archive/preview_scope_budget.py`.*

![Figure 43](figures/flow/ddc_lockin_image.png)

*Figure 43. The lock-in image of Section 6.4: four narrowband DDCs, the formatter, the DAC stage with the DDS and the AUX modulator, and the preview scope. It fits at 79 % of the LUTs (variant (a) of Section 6.6). The preview's records are drawn going straight to the DMA; the plan says only that the host reads a record through the image's DMA as one more kind of packet. Script: `scripts_archive/flow_ddc.py`.*

![Figure 44](figures/flow/ddc_hires_image.png)

*Figure 44. The digitizer image of Section 6.4: the four-channel digitizer, the formatter, the DDR3 and the preview scope. It fits at 68 % of the LUTs. Script: `scripts_archive/flow_ddc.py`.*

![Figure 45](figures/flow/ddc_receiver_image.png)

*Figure 45. The DDC receiver image of Section 6.4, D3 with the preview scope: the wideband DDC, the formatter and the DDR3. It fits at 68 % of the LUTs. Script: `scripts_archive/flow_ddc.py`.*

![Figure 46](figures/flow/ddc_ddc_hires_image.png)

*Figure 46. The DDC and digitizer image of Section 6.4, D1 with the preview scope. Over the limit at 86 % of the LUTs; 79 % and fits with the digitizer's adders in DSP slices (Section 6.3). Script: `scripts_archive/flow_ddc.py`.*

What this means:
- **Every feature fits alone with the preview.** The tagger and both receivers keep about a third of the LUTs free;
  the lock-in with four DDCs reaches 79 %.
- **The DDC and the digitizer together** need the move of Section 6.3 to fit with the preview.
- **A shared wideband front** (Section 6.6) makes the lock-in cheaper, 74 % with a real front at 0 Hz, and brings the
  DDC and digitizer image to 81 % without the move. A stream from the host to the DAC adds about 2,200 LUTs
  (Section 6.7).
- **The DDC receiver image saves or streams.** Its wideband DDC (Figure 47) delivers a 62.5 MHz band at 78.1 MSa/s complex,
  312.5 MB/s with 16+16 bits, through the stream formatter. The packets go straight to the RK3399 over PCIe, gap-free
  as long as the host keeps up (the ×2 link carries 603 MB/s; a ring buffer of 1 GiB holds 3.4 s); or into the
  FPGA-side DDR3 (0.86 s at the full rate in 256 MiB of the acquisition chip, 1.7 s in the DHO900's 512 MiB on the
  processing system, read out afterwards); or through the DDR3 as an elastic buffer on
  their way to the RK3399. Longer records need a narrower band: each half-band stage halves the rate (one is budgeted,
  giving 39 MSa/s), and below about 9 MSa/s complex, which a narrowband DDC or further half-band stages give, a USB
  stick at 35–40 MB/s keeps up indefinitely. The HDMI port would carry about
  62 MSa/s complex to a computer without end, if the capture-stick route of the main note's Section 5.7 works; it is
  untested.
- **The spectrum analyser** gets the same treatment in its own plan.
- **The cost is the switch.** Changing from one image to another takes 5–15 s and a full restart of the acquisition
  (main note Section 5.3). On a DHO an own image first needs JTAG or one flash write; on an MHO900 it is only a file.
- **One shell for every image** (Figure 48) keeps the work small: the infrastructure, the preview scope and the stream formatter
  stay the same, and only the feature differs. Partial reconfiguration of the feature's region (main note Section 5.3)
  would later make a switch quick without dropping PCIe, but nobody has tried it on these scopes.

![Figure 47](figures/flow/ddc_rx_routes.png)

*Figure 47. The DDC receiver image's routes (Section 6.4): (a) through the PCIe DMA into the RK3399, gap-free while the host keeps up, (b) into the DDR3, 0.86 s in 256 MiB of the acquisition chip or 1.7 s in the DHO900's 512 MiB, read out afterwards, (c) through the DDR3 as buffer, (d) half-bands down to below 9 MSa/s for a USB stick. The untested HDMI route is not drawn. Script: `scripts_archive/flow_ddc.py`.*

![Figure 48](figures/flow/ddc_shell.png)

*Figure 48. One shell for every image (Section 6.4): ADC capture, formatter, PCIe DMA and preview scope stay, and only the feature differs. The cost is the switch, 5–15 s and a full restart, with JTAG or one flash write on a DHO. Script: `scripts_archive/flow_ddc.py`.*

### 6.5 High resolution as an acquisition mode of the scope

Why it matters: a high-resolution record is most useful together with what the scope already does around it, its
triggers, its fast segmented frames and their time stamps. The cheapest way to keep all of that is to filter the
samples before the scope records them, not to run the digitizer as a second instrument beside the scope.

**Where the filter sits.** The filter goes between the ADC capture and the scope part's record writer (Figure 49), and it changes
only what the writer receives: eight 16-bit words per write, as from the ADC, but one write every few clocks instead of
every clock. The trigger, the pre-trigger ring, the post-trigger count, the segmented frames with their 48-bit time
stamps, the DDR3, the DMA and OOS's display stay as they are, provided they accept a strobe that marks the clocks with
valid words. The scope part needs that strobe anyway for its slow time bases, where it keeps one sample in $N$; the
high-resolution mode replaces "keep one sample in $N$" with "add all $N$". The stock DHO800/900 has no such mode in its
FPGA: its divider keeps one sample in $N$ without filtering, and OOS's high resolution is a boxcar computed in software
(main note Section 2.3, items 3 and 4). Rigol's DHO1000 averages sequential samples in a high-resolution mode of 14 or
16 bits (DHO1000 User Guide, p. 55), which its separate Bode FPGA image drops (main note Section 6.1), and the MHO900
has the same mode (MHO900 data sheet, p. 12). On the DHO1000 it is one of five acquisition modes, of which one is
selected at a time, so it excludes UltraAcquire, the segmented fast frames (User Guide, p. 54, Figure 7.1). In front
of the record writer the two are independent, and every frame of a segmented recording can be a high-resolution
frame.

![Figure 49](figures/flow/hires_boxcar_mode.png)

*Figure 49. The boxcar mode inside an own scope image. The ADC capture feeds a boxcar of $R$ samples and a packer, which hands the scope part's record writer eight 16-bit words per write together with a word strobe. The trigger works on the raw samples or, as an option, on the filtered words; the writer stores the frames with $R$ and the trigger index $n_t$ in their headers, and OOS draws the time axis by Eq. (28). The mode fits, with 1,300 LUTs and no DSP slice, and the scope image then takes 66–74 % of the LUTs (design points H1–H3). Script: `scripts_archive/flow_hires.py`.*

**The minimal filter is a boxcar.** A boxcar adds $R$ consecutive samples and keeps one sum in $R$: a filter whose $R$
coefficients are all one, followed by decimation by $R$. It needs adders only. It is the "High res" decimator of
Rohde & Schwarz's oscilloscopes, a moving-average filter whose length equals the decimation factor (application note
1TD06, Section 3.1.2 and Figure 3-1, p. 12), and the "single sample average" of the DHO1000 (User Guide, p. 55). What
it gains and what it gives up:
- *Noise.* The mean of $R$ samples of white noise has $1/R$ of the variance, so the noise-limited SNR of a full-scale
  sine is

  $$
  \text{SNR} = -N_\text{FS} + 10\log_{10} R , \tag{23}
  $$

  which is Eq. (6) with $B = f_\text{out}/2$, the boxcar's noise bandwidth, where $f_\text{out} = f_\text{ch}/R$ is the
  output rate. With $N_\text{FS} = -49.2$ dBFS in the one-channel mode, $R = 16$ gives $49.2 + 12.0 = 61.2$ dB and, by
  Eq. (7), 9.9 effective bits; $R = 256$ gives 73.3 dB and 11.9 bits; $R = 65{,}536$ gives 97.4 dB and 15.9 bits,
  which a 16-bit word still holds (Eq. 8).
- *Bandwidth.* At a frequency $f$ the boxcar responds with

  $$
  |H(f)| = \left|\frac{\sin(\pi f R/f_\text{ch})}{R\,\sin(\pi f/f_\text{ch})}\right| , \tag{24}
  $$

  which is 3 dB down at $0.443 f_\text{out}$ and 3.9 dB down at $f_\text{out}/2$ (Figure 50).
- *Aliasing.* After the decimation, a component at $(1-\beta) f_\text{out}$ lands on $\beta f_\text{out}$, inside the
  band. For $R \gg 1$, Eq. (24) passes it, relative to a signal at $\beta f_\text{out}$, with the factor

  $$
  \frac{|H\big((1-\beta) f_\text{out}\big)|}{|H(\beta f_\text{out})|} \approx \left(\frac{\beta}{1-\beta}\right)^{K} ,
  \tag{25}
  $$

  where $K = 1$ for one boxcar: 19.1 dB of rejection for a band edge at $\beta = 0.1$, 9.5 dB at 0.25 and 3.5 dB at
  0.4. A cascade of $K$ boxcars (Figure 51) multiplies these figures by $K$. The chain of Section 3, in the half-band form of
  Section 6.3, keeps the aliases 60 dB down up to $\beta = 0.4$ (Figures 50 and 52).

The boxcar is therefore a clean anti-aliasing filter only for signals well below its output rate. That is what an
oscilloscope's high-resolution mode is for: slow signals at long time bases, measurements on them and averages of
frames. A component just above $f_\text{out}/2$ folds back just below it with only about 4 dB of attenuation, and the
sidelobes around $1.5 f_\text{out}$ and $2.5 f_\text{out}$ pass at −13 and −18 dB (Figure 50). Rohde & Schwarz show the
result as ringing beside a clock edge in their "High res" mode, which their HD mode, a linear-phase low-pass in the
acquisition path, does not show (1TD06, Figure 3-3, p. 14).

![Figure 50](figures/hires_in_scope.png)

*Figure 50. Response of one boxcar (the minimal high-resolution mode), three boxcars in cascade and the chain of Section
3 in the half-band form of Section 6.3, against frequency in units of the output rate, for $R = 64$ (Eq. 24). Shaded:
the bands that fold onto 0 to $0.25 f_\text{out}$. The notes give the rejection of the worst alias at band edges of
0.1, 0.25 and $0.4 f_\text{out}$ (Eq. 25, evaluated exactly). Script: `scripts_archive/hires_in_scope.py`.*

![Figure 51](figures/flow/hires_three_boxcars.png)

*Figure 51. Three boxcars in cascade, the next step up from the minimal mode: three boxcars of $R$ samples at the ADC rate, after which one sample in $R$ is kept for the record writer. Each further boxcar adds the rejection of Eq. (25) once more in decibels, so that three reach 57 dB for a band edge at $0.1 f_\text{out}$ against 19.1 dB for one (Figure 50). The cost of this variant is not counted here. Script: `scripts_archive/flow_hires.py`.*

![Figure 52](figures/flow/hires_full_chain.png)

*Figure 52. The digitizer chain of Section 3 in front of the record writer instead of the boxcar: a polyphase five-stage CIC that brings each channel to one sample per clock, a five-stage CIC with rate change $R_\text{CIC}$, and a 48-tap FIR or the 47-tap half-band of Section 6.3 that decimates by 2. It keeps the aliases 60 dB down up to a band edge of $0.4 f_\text{out}$ (Figure 50). It fits beside the scope part at 75 % of the LUTs (H4); with the stock features added it is tight at 82 % (H5), and at 75 % again once its adders move into DSP slices. Script: `scripts_archive/flow_hires.py`.*

**Why not a filter with multipliers at the full rate.** The decimation itself costs only the write strobe. A filter
with multipliers in front of it has to run at the ADC's rate (Figure 53). An equiripple low-pass that passes 0 to
$\beta f_\text{out}$ and suppresses by $A$ decibels everything that would fold onto that band needs, by the usual rule
of thumb for equiripple designs, about

$$
N \approx \frac{A}{22\,\Delta f/f_\text{ch}} = \frac{A\,R}{22\,(1-2\beta)} \tag{26}
$$

taps, with the transition band $\Delta f = (1-2\beta) f_\text{out}$ from $\beta f_\text{out}$ to
$(1-\beta) f_\text{out}$. Parks–McClellan designs in the script need 225 taps for $A = 60$ dB, $\beta = 0.4$ and
$R = 16$, against 218 from Eq. (26), and 95 against 87 for $\beta = 0.25$. With symmetric coefficients each output
takes $N/2$ products, and the ADC delivers eight samples per clock in every channel mode, so $8/R$ outputs per clock.
The DSP slices needed are

$$
n_\text{DSP} = \frac{8}{R}\cdot\frac{N}{2} = \frac{2A}{11\,(1-2\beta)} , \tag{27}
$$

independent of $R$: $120/2.2 = 54.5$, i.e. 55 slices, for $A = 60$ dB and $\beta = 0.4$, a third of the device's 160;
22 for $\beta = 0.25$; and 15 for 40 dB at $\beta = 0.25$. The filter also has to hold $N$ samples of every channel,
13,964 at $R = 1{,}024$ for 60 dB and $\beta = 0.4$ (6 BRAM36 per channel), with a set of 6,982 coefficients for that
$R$ alone. Multiplier-free stages at the ADC rate and a short FIR at the output rate, as in Section 3, avoid both, and
the boxcar is the shortest such chain. The stock FPGA's dormant 16-tap FIR (main note Section 2.3, item 5; Figure 54) is a filter
of the first kind: at the ADC rate it cannot reach below about 0.03 of the rate, so it could protect a decimation of
about 16 at most, and only if it sits before the decimator, which nobody has measured (yottabyte fork,
`docs/fork/specs/02-hires-fir.md`, Section 3.2).

![Figure 53](figures/flow/hires_fir_full_rate.png)

*Figure 53. A one-stage multiplier FIR at the ADC rate, ruled out. To protect a band edge of $0.4 f_\text{out}$ by 60 dB it needs $N = 13.6\,R$ taps (Eq. 26) and, whatever $R$, about 55 DSP slices (Eq. 27). It must also hold $N$ samples of every channel, 6 BRAM36 per channel at $R = 1{,}024$, and a set of coefficients for each $R$. Script: `scripts_archive/flow_hires.py`.*

![Figure 54](figures/flow/hires_stock_fir.png)

*Figure 54. The stock FPGA's dormant FIR as an anti-aliasing filter, untested. OOS could load the 16 coefficients of this polyphase filter, but nobody has measured where it sits in the stock data path. Only if it comes before the divider that keeps one sample in $N$ can it protect a decimation, and then one of about 16 at most (main note Section 2.3, item 5). Script: `scripts_archive/flow_hires.py`.*

**Triggers in a high-resolution record.**
- *On the raw samples*, as without the filter. Every trigger type, the hold-off and the trigger's time stamp stay as
  they are. The trigger falls somewhere inside a boxcar window, so the frame header carries the raw index of the
  trigger, $n_t$, counted from the first raw sample of the record. The host then places the high-resolution sample
  $j$, the mean of raw samples $jR$ to $jR + R - 1$, at

  $$
  t_j = \Big(jR + \frac{R-1}{2} - n_t\Big)\,\frac{1}{f_\text{ch}} \tag{28}
  $$

  from the trigger. The frames of a segmented recording thus line up to one raw sample, 0.8 ns in the one-channel
  mode, although their samples lie $R$ raw samples apart; without $n_t$ they would scatter by up to one output sample.
  The block latches the window count and the lane at the trigger (19 bits), which give $n_t$ together with the
  trigger's word address.
- *On the filtered samples*, as an option. When the signal of interest lies below the raw noise, a trigger on the raw
  samples fires on the noise or not at all. Fed with the packed 16-bit words instead, the trigger sees the filtered
  signal, whose noise is $\sqrt{R}$ times smaller by Eq. (23), and its sensitivity improves by the same factor, for
  every trigger type. Rohde & Schwarz's digital trigger works this way on the output of their HD-mode filter, whereas
  their boxcar "High res" mode leaves the trigger's sensitivity unchanged (1TD06, Section 3.3, Figure 3-4, p. 15, and
  p. 16). The stock DHO's high-frequency rejection for the internal trigger, specified with a cut-off of 120 kHz
  (DHO900 data sheet, p. 10), is a fixed form of the same idea. The price is resolution: the trigger resolves one
  output sample, $R/f_\text{ch}$, until the host refines the crossing by interpolating between the two samples around
  it, and its comparators need 16 bits instead of 12. Since the packer delivers the filtered words in the raw words'
  format, eight per write in the same channel order, the trigger logic needs nothing else but the word strobe.

**Frames.** The filter runs without a pause, since it sits before the writer and does not stop between frames, so the
first sample of every frame is a complete mean. A frame of $N_f$ high-resolution samples lasts $N_f R/f_\text{ch}$,
and with a re-arm time $t_\text{re}$ the frame rate is at most

$$
f_\text{frame} \le \frac{1}{N_f R/f_\text{ch} + t_\text{re}} . \tag{29}
$$

The stock scope's 1,000,000 frames per second (DHO900 data sheet, p. 9) put its re-arm time below 1 µs, the value the
table uses. The limit is the frame's length in time, which a raw frame of the same span shares; a high-resolution
frame only holds $R$ times fewer samples. If the pre-trigger part must refill before the next trigger, $t_\text{re}$
grows by the pre-trigger length. Since the words stay 16 bits wide, the memory holds as many high-resolution frames as
raw frames of the same number of samples. Averaging frames, as the stock "Average" mode does over 2 to 65,536 records
(DHO900 data sheet, p. 9), works on high-resolution frames as on raw ones and adds its own noise reduction to
Eq. (23).

| $R$ | $f_\text{out}$ | −3 dB bandwidth | SNR, Eq. (23) | ENOB, Eq. (7) | Frames per second of 1,000 samples, Eq. (29) |
|---|---|---|---|---|---|
| 16 | 78.1 MSa/s | 34.6 MHz | 61.2 dB | 9.9 | 72,500 |
| 256 | 4.88 MSa/s | 2.16 MHz | 73.3 dB | 11.9 | 4,860 |
| 4,096 | 305 kSa/s | 135 kHz | 85.3 dB | 13.9 | 305 |
| 65,536 | 19.1 kSa/s | 8.45 kHz | 97.4 dB | 15.9 | 19 |

The table is for the one-channel mode. In the two- and four-channel modes $f_\text{ch}$ is 625 and 312.5 MSa/s, so the
same $R$ gives a half and a quarter of the output rate, the bandwidth and the frame rate, and the same SNR if the noise
per sample stays the same.

**Channel modes and the output word.** One adder tree serves all three channel modes. With the eight lanes ordered so
that each channel's samples are neighbours, the tree's first, second and third levels give the sums over one clock of
a channel in the four-, two- and one-channel modes, and four accumulators carry the sums across clocks. The output is
the mean in units of 1/16 of the ADC's step, a 16-bit word with four fraction bits. A sum of $R$ samples has
$12 + \log_2 R$ bits, so nothing is lost up to $R = 16$; above that the low bits are rounded away, at no cost, by
starting each accumulator from half an output step instead of zero. If the scope part keeps raw samples as 16-bit
words with the 12-bit code in the top bits, a high-resolution word has the same scale and OOS draws it unchanged; the
frame header carries $R$ and $n_t$.

**What it costs.** Counted with Eqs. (16)–(19) in `scripts_archive/hires_in_scope.py`:

| Item | Rule | LUTs | Flip-flops |
|---|---|---|---|
| Adder tree over the 8 samples of a clock: sums of 2, 4 and 8 (4 × 13, 2 × 14 and 1 × 15 bit) | Eq. (16) | 95 | 95 |
| Accumulators across clocks, 4 × 28 bit, started from the rounding constant | Eq. (16) | 112 | 112 |
| Hold registers for the finished sums, 4 × 28 bit, and the rounding constant | register | 0 | 140 |
| Window counter, 16 bit, and its end comparison | Eq. (16) | 32 | 17 |
| Scaling to 16 bits with 4 fraction bits, 15 shifts, 4 channels | Eq. (17) | 256 | 64 |
| Slot selection between tree levels and accumulators, 4 slots × 16 bit | Eq. (17) | 64 | 64 |
| Packer into writes of 8 words (shift by 1, 2 or 4 words, 128 bit), fill count, write strobe | Eqs. (17), (16) | 131 | 132 |
| Trigger phase: window count and lane at the trigger, 19 bit; trigger delayed by 4 clocks | register, delay line | 5 | 19 |
| Host registers (mode, $R$) and control | lump | 30 | 40 |
| Sum of the items | | 725 | 683 |

By Eq. (19) the mode takes 1,100 LUTs and 1,050 flip-flops, no DSP slice and no block RAM, and 1,300 LUTs with the
record path's 2:1 selector of Section 6.1's table. The trigger on the filtered samples adds 450 LUTs: a 2:1 selector
of 128 bits at the trigger's input and four more bits in each of its 32 level comparisons. The scope part's 5,000 LUTs
for the trigger and read path are a round estimate (Section 6.1). If they cover only an edge trigger and the read
path, the stock scope's other features add, by rough item lists in the same script, 500 LUTs for the segmented memory
with time stamps, 1,650 LUTs for the timing, pattern and video triggers, and 1,050 LUTs for the serial triggers
(RS232/UART, I2C, SPI, CAN and LIN, the stock list on p. 10 of the DHO900 data sheet), 3,200 LUTs in all.

| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| H1: scope part + boxcar mode | 30,682 (66 %) | 35,340 (38 %) | 10 (6 %) | 45 (47 %) | fits |
| H2: H1 + trigger on the filtered samples | 31,132 (67 %) | 35,640 (39 %) | 10 (6 %) | 45 (47 %) | fits |
| H3: H2 + segmented memory, timing and serial triggers | 34,332 (74 %) | 38,940 (42 %) | 10 (6 %) | 45 (47 %) | fits |
| H4: scope part + digitizer of Section 3 + trigger on the filtered samples | 34,732 (75 %) | 38,890 (42 %) | 13 (8 %) | 47 (49 %) | fits |
| H5: H4 + segmented memory, timing and serial triggers | 37,932 (82 %) | 42,190 (46 %) | 13 (8 %) | 47 (49 %) | tight |
| H5 with the digitizer's adders in DSP slices (Section 6.3) | 34,782 (75 %) | 42,190 (46 %) | 74 (46 %) | 47 (49 %) | fits |

What this means:
- **High resolution fits inside the scope image and keeps the triggers and the fast frames.** The boxcar mode takes
  1,300 LUTs, 2.8 % of the device, and the scope image stays at 66–74 % (H1–H3), whatever the scope part's round
  figure turns out to hold.
- **The minimal filter is the boxcar, not a filter with multipliers.** It needs adders only, while a one-stage FIR at
  the ADC rate takes about 55 DSP slices for 60 dB, whatever $R$ (Eq. 27).
- **The boxcar trades alias rejection for simplicity.** It is clean for slow signals and not near $f_\text{out}/2$
  (Eq. 25). The digitizer of Section 3 in the same place is the clean alternative; it fits beside the scope (H4) and,
  with all the stock features, after the move of Section 6.3 (H5).
- **The scope part needs only the word strobe**, which its slow time bases need anyway; the frame header needs $R$ and
  $n_t$, and the trigger needs 16-bit comparisons if it is to work on filtered samples.
- **With the stock FPGA, the same boxcar can be computed in software** on frames recorded at the full rate (Figure 55), with the
  stock triggers and the segmented memory: the yottabyte fork's hardware segments with 0.8 ns time stamps work on a
  unit (fork `docs/fork/specs/03-segmented-timestamps.md`, Section 8), and a boxcar over each frame gives Eq. (23).
  Its limits are the frame memory, $R$ times more raw samples per frame (7,680 frames of 16,000 samples, 12.8 µs each,
  by the stock limit formula in Section 1.5 of the same specification), the reading time, and the stock divider,
  which keeps one sample in $N$ below the full rate.

![Figure 55](figures/flow/hires_stock_software.png)

*Figure 55. High resolution with the stock FPGA today, in software. The stock gateware records hardware frames at the full rate with 0.8 ns time stamps, OOS reads them over PCIe at 280–340 MB/s, and a boxcar of $R$ samples per output point runs in software. It works with the stock triggers and frames, but each frame must hold $R$ times more raw samples, for example 7,680 frames of 16,000 samples, and only the full rate avoids the stock divider, which drops samples. Script: `scripts_archive/flow_hires.py`.*

### 6.6 One wideband front for several DDCs

Why it matters: the narrowband grade's first stage lets aliases in at only 38–62 dB above about 270 kSa/s (Section 2),
and the obvious cure, the wideband grade's front in every DDC, does not fit. Built once and shared, the same front
fits, and it makes the lock-in image cheaper.

**A front inside every DDC.** Each DDC multiplies the eight samples of a clock by its own oscillator, so its products
differ from every other DDC's, and its first decimation has to run on them at the full rate. The narrowband grade's
cascade sum does that for the 336 LUTs of its alignment delays. A binomial stage $(1+z^{-1})^n$ followed by a
decimation by 2 needs $a$ additions per output: $a = 7$ for $n = 5$ (three sums of sample pairs, $5x = 4x + x$,
$10x = 8x + 2x$, and two sums to combine them) and $a = 2$ for $n = 2$ ($x_0 + x_2 + 2x_1$). Three such stages bring
$P = 8$ samples per clock to one with $4 + 2 + 1 = P - 1$ outputs per clock, so for I and Q they need

$$
n_\text{add} = 2\,a\,(P - 1) , \tag{30}
$$

98 adders of about 24 bits for the fifth order and 28 for the second. In place of the cascade sum, the fifth order (Figure 56)
takes the narrowband DDC from 2,134 to $2{,}134 - 336 + 98 \times 24 + 50 = 4{,}200$ LUTs before the allowance, the 50
for the rounding between the stages, i.e. to 6,300 LUTs by Eq. (19) against 3,250. Four of them bring the lock-in
image of Section 6.4 to 48,718 LUTs, 105 % of the device (variant b below).

![Figure 56](figures/flow/ddc_front_fifth_order.png)

*Figure 56. Variant (b) of Section 6.6: a fifth-order first stage in each of four narrowband DDCs, 98 adders by Eq. (30), 6,300 LUTs per DDC. Over the limit: 105 % of the LUTs, as counted in the one-channel mode (Figure 60). Script: `scripts_archive/flow_ddc.py`.*

**The order a narrowband channel needs.** A first stage of order $n$ rejects $|H_1(\delta)|^n$ at the band edge, with
$H_1$ from Eq. (3), and the CIC after it stops at the 63.1 dB of Eq. (5) in any case, so a DDC rejects the aliases at
its band edge by

$$
A_n = \min\Big(-20\,n\log_{10}\big|H_1(0.4 f_\text{out})\big|,\ 63.1\ \text{dB}\Big) . \tag{31}
$$

| $f_\text{out}$ | First stage of order 1 | Order 2 | Order 5 | $A_1$, the plan | $A_2$ and $A_5$ |
|---|---|---|---|---|---|
| 19.1 kSa/s | 86.0 dB | 172 dB | 430 dB | 63.1 dB | 63.1 dB |
| 305 kSa/s | 61.9 dB | 124 dB | 310 dB | 61.9 dB | 63.1 dB |
| 1.22 MSa/s | 49.9 dB | 99.7 dB | 249 dB | 49.9 dB | 63.1 dB |
| 4.88 MSa/s | 37.7 dB | 75.5 dB | 189 dB | 37.7 dB | 63.1 dB |

The first order keeps up with the CIC as long as $|H_1(\delta)| \le 10^{-63.1/20} = 7.0\times10^{-4}$, which by Eq. (3)
means $\delta \le 7.0\times10^{-4} \times 156.25\ \text{MHz} \times 8\sin(\pi/8)/\pi = 106.5$ kHz, i.e.
$f_\text{out} = \delta/0.4 \le 266$ kSa/s. The second order already gives 75.5 dB at 4.88 MSa/s, so the CIC limits it at
every narrowband rate. The fifth order is what a band of 62.5 MHz needs: at $\delta = 31.25$ MHz one order gives
12.5 dB and five give 62.4 dB.

A second-order first stage costs 28 adders, 3,750 LUTs per DDC (+500; Figure 57), and four of them take the image to 83 %
(variant c). That holds in the one-channel mode only. The cascade sum works in every channel mode at no cost, because a
sum does not depend on which lane holds which sample: in the two-channel mode the DDC simply adds its channel's four
products. A binomial stage combines particular neighbouring samples, which in the two- and four-channel modes sit in
other lanes and in earlier clocks, so each of its 36 tap inputs needs a 2:1 selector of 24 bits. That adds
$36 \times 24 = 864$ LUTs before the allowance, a DDC then takes 5,050 LUTs, and the image reaches 95 % (variant c′).

![Figure 57](figures/flow/ddc_front_second_order.png)

*Figure 57. Variant (c) of Section 6.6: a second-order first stage, 3,750 LUTs per DDC, 83 % and tight, one-channel mode only; (c′) adds selectors at the 36 tap inputs for every mode, 95 % and over the limit. Both reject 63 dB, the CIC's limit in Eq. (31). Script: `scripts_archive/flow_ddc.py`.*

**One front for all channels.** The tuning splits in two, $f_\text{ref} = f_c + (f_\text{ref} - f_c)$:
- *the front*, built once: an oscillator at $f_c$ with eight phases per clock, the 16 products, the polyphase five-stage
  CIC by 8 and the half-band filter by 2 of Section 6.3, down to 78.125 MSa/s complex, as the spectrum analyser uses
  it (4,800 LUTs, 28 DSP slices, 4 BRAM36);
- *a back end for each channel*: an oscillator at $f_\text{ref} - f_c$ with one phase, a complex mixer on two DSP slices
  shared over two clocks, the five-stage CIC from 78.125 MSa/s with $R_\text{CIC}$ = 8 to 2048, and the time-shared
  FIR, which give the output rates of Eq. (4).

| Item of a back end | Rule | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|---|
| Oscillator: 48-bit accumulator, one phase per two clocks | Eq. (16) | 48 | 48 | 0 | 0 |
| Oscillator: quarter-wave folding, address complement and sine/cosine swap | Eq. (17) | 46 | 46 | 0 | 0 |
| Oscillator: table of 1,024 × 18 bit, sine and cosine from its two ports | Eq. (18) | 0 | 0 | 0 | 0.5 |
| Complex mixer: four products per sample on two DSP slices, two 24-bit additions | DSP, Eq. (16) | 48 | 48 | 2 | 0 |
| CIC integrators from 78 MSa/s, pruned 79/71/63/55/47 bit, I and Q | Eq. (16) | 630 | 630 | 0 | 0 |
| CIC combs, scaling, compensation FIR with its memory and control, as in the narrowband DDC | Eqs. (16)–(18), lump | 456 | 292 | 2 | 0.5 |
| Rounding, output FIFO of 512 × 64 bit, 48-bit sample counter, control | lump, Eqs. (18), (16) | 118 | 142 | 0 | 1 |
| Sum of the items | | 1,346 | 1,206 | 4 | 2 |

By Eq. (19) a back end takes 2,050 LUTs, 1,850 flip-flops, 4 DSP slices and 2 BRAM36. One front and four back ends
take $4{,}800 + 4 \times 2{,}050 = 13{,}000$ LUTs, as many as four narrowband DDCs, with 44 DSP slices instead of 72 and
12 BRAM36 instead of 22 (variant d). The 8-phase oscillator, the 16 multipliers and the 98 adders exist once instead
of four times, and each back end handles one sample every second clock.

**Where the channels may lie.** The front's nulls sit at multiples of $f_\text{clk}$ from its own oscillator, not from
the channel's. A channel at an offset $\nu$ from $f_c$ is therefore protected by the front's response at
$x = \nu + 0.4 f_\text{out}$ from a null, which is Eq. (3) without the small-angle approximation, to the fifth power:

$$
|H_\text{front}(x)| = \left|\frac{\sin(\pi x/f_\text{clk})}{P\sin\big(\pi(f_\text{clk} - x)/(P f_\text{clk})\big)}\right|^{5} .
\tag{32}
$$

For $P = 8$, $\nu = 29.3$ MHz and the widest back end ($0.4 \times 4.88\ \text{MSa/s} = 1.95$ MHz), $x = 31.25$ MHz:
$\sin(0.2\pi) = 0.588$, $8\sin(0.1\pi) = 2.47$, a ratio of 0.238, and $0.238^5 = 7.6\times10^{-4}$, i.e. 62.4 dB.

| Channel mode | $\nu = 0$ | 15 MHz | 25 MHz | 31.25 MHz | 62 dB or more up to |
|---|---|---|---|---|---|
| One channel, $P = 8$ | 188.7 dB | 91.4 dB | 69.5 dB | 59.5 dB | 29.5 MHz |
| Two channels, $P = 4$ | 185.3 dB | 88.7 dB | 67.1 dB | 57.4 dB | 28.1 MHz |
| Four channels, $P = 2$ | 170.7 dB | 77.1 dB | 57.2 dB | 48.5 dB | 22.1 MHz |

The table is for the widest back end; narrower ones leave a little more room. All channels of an input must
therefore lie within about ±29 MHz of the front's oscillator, i.e. between DC and 59 MHz for $f_c$ = 29.5 MHz in the
one-channel mode.

**In every channel mode.** The front above assumes that its eight lanes hold consecutive samples of one input, so it
serves the one-channel mode only. The same 98 adders can work as one front of eight lanes, two of four or four of two (Figure 58),
as the digitizer's polyphase CIC does (Section 3), with 2:1 selectors at the 36 tap inputs of the first two stages,
counted generously at 24 bits for I and Q (1,728 LUTs before the allowance), and two more clocks of history for the
two-lane inputs. The half-band filter goes, since one would be needed for each input: each back end takes its input's
156.25 MSa/s directly and mixes on four DSP slices (2,200 LUTs, 6 DSP slices, 2 BRAM36). All inputs then share the
front's oscillator. The front takes 7,250 LUTs and the image 86 % (variant f), or 78 % with the front's additions in
49 DSP slices by Eq. (22) (variant g).

![Figure 58](figures/flow/ddc_front_all_modes.png)

*Figure 58. Variant (f) of Section 6.6: one complex front for every channel mode (7,250 LUTs) feeds four back ends mixing at 156.25 MSa/s. Over the limit at 86 %; variant (g), its additions in 49 DSP slices, fits at 78 %, with all inputs within ±22–29.5 MHz of one $f_c$ (Eq. 32). Script: `scripts_archive/flow_ddc.py`.*

**A real front at 0 Hz.** With $f_c = 0$ (Figure 59) the front's mixer multiplies by one: I carries the samples, and Q is zero. The
front then needs no oscillator, no multipliers and no Q path; it is the digitizer's polyphase CIC, 49 additions of
17 bits, with the same selectors for the channel modes (2,150 LUTs, no DSP slice). Each back end picks its input and
mixes the real 156.25 MSa/s stream with its own complex oscillator, two products per clock (2,100 LUTs, 4 DSP slices,
2 BRAM36); the mirror component at $-2f_\text{ref}$ falls where it falls in the narrowband DDC. The image needs 34,068
LUTs (74 %), 21 DSP slices and 54 BRAM36 in every channel mode (variant h), less of every resource than with the four
narrowband DDCs. Since $\nu = f_\text{ref}$ here, the channels must lie between DC and 29.5, 28.1 or 22.1 MHz in the
one-, two- and four-channel modes. That covers the generator's calibrated range up to 25 MHz (main note Section 5.4),
except its top 3 MHz in the four-channel mode, but neither a lock-in above about 29 MHz nor the generator between 25
and 60 MHz.

![Figure 59](figures/flow/ddc_front_real.png)

*Figure 59. Variant (h) of Section 6.6: the digitizer's polyphase CIC as a real front at 0 Hz (2,150 LUTs) feeds four back ends with their own oscillators (2,100 LUTs each). It fits at 74 % in every channel mode, 71 % as variant (i), for channels from DC to 22–29.5 MHz. Script: `scripts_archive/flow_ddc.py`.*

| Lock-in image | LUTs | DSP48E1 | BRAM36 | Verdict | Aliases at the band edge | Restriction |
|---|---|---|---|---|---|---|
| (a) four narrowband DDCs, Section 6.4 | 36,518 (79 %) | 77 (48 %) | 68 (72 %) | fits | 63 dB below 266 kSa/s, 38 dB at 4.88 MSa/s | none |
| (b) a fifth-order first stage in each DDC | 48,718 (105 %) | 77 (48 %) | 68 (72 %) | over the limit | 63 dB | one-channel mode as counted |
| (c) a second-order first stage in each DDC | 38,518 (83 %) | 77 (48 %) | 68 (72 %) | tight | 63 dB | one-channel mode |
| (c′) the same, with selectors for every channel mode | 43,718 (95 %) | 77 (48 %) | 68 (72 %) | over the limit | 63 dB | none |
| (d) one front for one input, four back ends | 36,518 (79 %) | 49 (31 %) | 58 (61 %) | fits | 62 dB or more | one-channel mode; within ±29.5 MHz of $f_c$ |
| (e) the same, the front's additions in DSP slices | 32,968 (71 %) | 98 (61 %) | 58 (61 %) | fits | 62 dB or more | as (d) |
| (f) one front for every channel mode, four back ends | 39,568 (86 %) | 45 (28 %) | 58 (61 %) | over the limit | 62 dB or more | within ±22–29.5 MHz of one $f_c$ for all inputs |
| (g) the same, the front's additions in DSP slices | 36,068 (78 %) | 94 (59 %) | 58 (61 %) | fits | 62 dB or more | as (f) |
| (h) a real front at 0 Hz, every channel mode, four back ends | 34,068 (74 %) | 21 (13 %) | 54 (57 %) | fits | 62 dB or more | channels from DC to 22–29.5 MHz |
| (i) the same, the front's additions in DSP slices | 32,818 (71 %) | 46 (29 %) | 54 (57 %) | fits | 62 dB or more | as (h) |

Besides its DDCs, every variant (Figure 60) carries the infrastructure of a dedicated image (18,818 LUTs, 31 BRAM36),
the generator's DDS, the DAC output stage, the AUX OUT modulator, the stream formatter and the basic preview scope,
23,518 LUTs, 5 DSP slices and 45.5 BRAM36 in all. The script
`scripts_archive/dhr_shared_front.py` counts every block item by item, the fronts as well as the back ends.

![Figure 60](figures/dhr_shared_front.png)

*Figure 60. LUT and DSP shares of the lock-in image built in the ten ways of the table: four narrowband DDCs as
planned, a first stage of fifth or second order in each DDC, or one wideband front shared by four narrowband back
ends. Dotted: 80 %; dashed: the 85 % practical limit. Script: `scripts_archive/dhr_shared_front.py`.*

**Two more uses of a shared front.**
- *Mixed.* A real front with three back ends, and one narrowband DDC of Section 2 for a channel above 29 MHz (Figure 61), take
  35,218 LUTs (76 %), 35 DSP slices and 57 BRAM36.
- *The DDC and digitizer image of Section 6.4.* The digitizer already contains the real front (Figure 62), so its two DDCs can be
  back ends on the digitizer's own CIC. The image then needs 37,432 LUTs (81 %, tight) instead of 39,732 (86 %), or
  34,282 (74 %) instead of 36,582 (79 %) with the digitizer's adders in DSP slices, with 77 DSP slices instead of 105.
  Its DDC channels then lie between DC and 22–29.5 MHz.

![Figure 61](figures/flow/ddc_front_mixed.png)

*Figure 61. The mixed use of Section 6.6: a real front with three back ends, and one narrowband DDC for a channel above 29 MHz. 35,218 LUTs (76 %); the plan gives no verdict word, and 76 % is below its 80 % line for fits. Script: `scripts_archive/flow_ddc.py`.*

![Figure 62](figures/flow/ddc_front_ddc_hires.png)

*Figure 62. The DDC and digitizer image with its two DDCs as back ends on the digitizer's CIC (Section 6.6): 81 %, tight, instead of 86 %, or 74 % with the digitizer's adders in DSP slices. Script: `scripts_archive/flow_ddc.py`.*

**What this changes.**
- *The wideband front belongs before the channels, not inside them.* Built once, it keeps the aliases at least 62 dB
  down at every output rate for as many LUTs as four narrowband DDCs, or fewer.
- *For a lock-in up to about 22–29 MHz*, the real front (h) uses less of every resource than the four narrowband DDCs,
  in every channel mode. Channels anywhere in the front end's range, within one window of about 59 MHz per input, need
  the complex front for every mode with its additions in DSP slices (g), which brings the placement question of
  Section 6.3. The four narrowband DDCs (a) remain the design without a window; their 63 dB below 266 kSa/s covers the
  usual lock-in time constants. The lock-in with an external reference on a second channel takes the narrowband
  chains by default, since for a narrowband measurement they reject aliases as well as the real front and have no
  window, and the real front for wide records below 28 MHz (`Lockin_extref_implementation_plan.md`, Sections 3 and 6).
- *Phase and delay.* All channels behind one front share its delay, so their relative phases do not change. The front
  adds an estimated 0.05 µs to the latency of Eq. (15), 0.2 µs with the half-band filter, and the through calibration
  of the main note's Section 5.9 removes it from phases measured against the generator.
- *Many frequencies on one input* follow from the same split, with one back end shared in time (Section 6.8).

### 6.7 Streaming analog output through the generator

Why it matters: so far the DAC plays what the decimators make. A stream from the host turns it into an output of any
waveform and any length, such as chirps, noise, multisines or a transmitter's band, started at a known clock count and
therefore coherent with every input sample.

**What every image already has.** The PCIe DMA of the infrastructure (Figure 63) has a host-to-card channel besides its
card-to-host channel, counted in its 14,318 LUTs (main note Section 5.8), and neither the stock software nor OOS uses
it (main note Section 5.4). The DAC output stage of Section 4 selects among eight sources and holds the IF modulator of
Eq. (14).

**What a stream adds.**
- *An entry for the stream*: a clock-crossing FIFO of 32 KiB, a packet header with format, rate, start time and
  sequence number, the unpacking into samples, a start at a requested clock count, an underrun count and a status
  packet back into the card-to-host stream.
- *A narrowband up-converter (DUC)* for streams below the full rate (Figure 64): the narrowband DDC's decimator turned around, an
  interpolating 48-tap FIR by 2 and a five-stage CIC interpolator by $R_\text{CIC}$, for I and Q. The host sends
  $f_\text{clk}/(2R_\text{CIC})$, the rates of Eq. (4), 19.1 kSa/s to 4.88 MSa/s complex, and the IF modulator shifts
  the band to $f_\text{IF}$; a real stream uses I alone. An interpolator is the transpose of a decimator with the same
  response, so the CIC's images at the band edge are 63 dB down by Eq. (5). Its $j$-th integrator needs
  $B_\text{in} + (5 - j) + (j - 1)\log_2 R_\text{CIC}$ bits, 22 to 66 bits for 18-bit input and $R_\text{CIC} = 4096$.
  The same DUC gives the IF re-modulation of Eq. (14) an interpolator for I and for Q, while the DAC output stage's own
  third-order interpolator serves slow signals such as $X$.
- *A wideband DUC* for 78.125 MSa/s complex (Figure 65): one half-band interpolator by 2 for I and Q, with the 64 dB of Section
  6.3, in 12 DSP slices and 300 LUTs.
- *Full rate*: 156.25 MSa/s of real 16-bit samples go to the DAC with no interpolator (Figure 66).
- *The DDR3 as a playback ring* for full-rate streams that must ride out long stalls of the host (Figure 67): 200 LUTs and 2 BRAM36
  beside the capture logic where the image has the DDR3, and 5,014 LUTs and 6 BRAM36 for the controller and its buffer
  logic where it has not. That controller is the acquisition chip's ×16 one (Section 6.1). The generator exists only on
  S models, which are DHO900 models, so the ring can also sit in the processing system's 512 MiB, reached through its
  AXI ports; the controller's 4,564 LUTs then stand for those paths, whose cost has not been estimated.

![Figure 63](figures/flow/ddc_host_stream.png)

*Figure 63. The common path of a stream to the DAC (Section 6.7): the DMA's unused host-to-card channel, the stream entry (32 KiB FIFO, start by Eq. (33); 850 LUTs), an up-converter and the DAC stage, with an optional DDR3 ring and a status packet for underruns. In a lock-in image it costs about 2,200 LUTs and 8.5 BRAM36. Script: `scripts_archive/flow_ddc.py`.*

![Figure 64](figures/flow/ddc_nb_duc.png)

*Figure 64. The narrowband up-converter of Section 6.7, the DDC's decimator turned around: input select, interpolating 48-tap FIR, CIC combs and 22–66-bit integrators, scaling and the IF modulator. 1,350 LUTs and 2 DSP slices; its images at the band edge are 63 dB down by Eq. (5). Script: `scripts_archive/flow_ddc.py`.*

![Figure 65](figures/flow/ddc_wb_duc.png)

*Figure 65. The wideband up-converter of Section 6.7: one half-band interpolator by 2 for I and Q (64 dB, 12 DSP slices, 300 LUTs) and the IF modulator put a 62.5 MHz band around $f_\text{IF}$. Part of the transceiver image, which fits at 73 %. Script: `scripts_archive/flow_ddc.py`.*

![Figure 66](figures/flow/ddc_full_rate.png)

*Figure 66. A full-rate stream (Section 6.7): 156.25 MSa/s of real samples need 312.5 MB/s host-to-card, a rate not yet measured. By Eq. (10) the 32 KiB FIFO covers only 105 µs, which the plan calls thin. Script: `scripts_archive/flow_ddc.py`.*

![Figure 67](figures/flow/ddc_playback_ring.png)

*Figure 67. The DDR3 as playback ring (Section 6.7): 200 LUTs and 2 BRAM36 where the image has the DDR3, 5,014 LUTs and 6 BRAM36 where not, counted as the acquisition chip's ×16 controller and a placeholder for the AXI paths to the DHO900's pair; 512 MiB of the pair last 1.7 s at 312.5 MB/s, 256 MiB of the acquisition chip 0.86 s. Beside a lock-in the full rate through the DDR3 does not fit (87–89 %) with those 5,014 LUTs counted. The plan does not say where the ring sits in the chain; the figure puts it between the DMA and the stream entry. Script: `scripts_archive/flow_ddc.py`.*

| Item of the stream's entry | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Clock-crossing FIFO, 4,096 × 64 bit (32 KiB) | 0 | 0 | 0 | 8 |
| FIFO pointers in Gray code and their synchronisers | 56 | 78 | 0 | 0 |
| Packet header: format, rate, start time, sequence number | 100 | 188 | 0 | 0 |
| Unpacking 64-bit words into 16-bit or 16+16-bit samples | 62 | 72 | 0 | 0 |
| Start at a requested clock count (48-bit comparison), rate strobe, 48-bit sample counter | 112 | 113 | 0 | 0 |
| Underruns: detection, 32-bit count, output held at zero, status packet | 144 | 174 | 0 | 0 |
| Host registers, 8 × 32 bit, with read-back | 64 | 288 | 0 | 0 |
| Sum of the items | 538 | 913 | 0 | 8 |

| Item of the narrowband DUC | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Input selection, the host stream or a DDC's output, 2:1 of 32 bit | 32 | 32 | 0 | 0 |
| Interpolating FIR by 2, 48 taps, time-shared with symmetric pairs, I and Q, memory and control | 120 | 120 | 2 | 0.5 |
| CIC combs at the low rate, one time-shared 24-bit subtractor each for I and Q, control | 88 | 68 | 0 | 0 |
| CIC integrators at 156.25 MHz, 22/33/44/55/66 bit, I and Q | 440 | 440 | 0 | 0 |
| Programmable scaling, rounding to 16 bit, control | 204 | 98 | 0 | 0 |
| Sum of the items | 884 | 758 | 2 | 0.5 |

By Eq. (19) the entry takes 850 LUTs, 1,400 flip-flops and 8 BRAM36, and the narrowband DUC 1,350 LUTs, 1,150
flip-flops, 2 DSP slices and 0.5 BRAM36.

**What the sources carry**, by Eq. (9) with 16-bit words (Figure 68):

| Source of the stream | Rate it carries | Stream | Output band |
|---|---|---|---|
| The RK3399's RAM, over PCIe | 312.5 MB/s needed | 156.25 MSa/s real, no interpolator | to 60 MHz, the analog limit of Section 4 |
| The same | 312.5 MB/s needed | 78.125 MSa/s complex, wideband DUC | 62.5 MHz around $f_\text{IF}$ |
| A computer over the rear USB port, streaming (Section 4) | 27–40 MB/s | 4.88 MSa/s complex, narrowband DUC with $R_\text{CIC}$ = 16, 19.5 MB/s | 3.9 MHz |
| A computer over Ethernet | 11.7 MB/s | 2.44 MSa/s complex, $R_\text{CIC}$ = 32, 9.8 MB/s | 1.95 MHz |
| The FPGA-side DDR3, loaded beforehand | 2.5 GB/s measured for writes into the DHO900's pair | any of the above | as above; the pair's 512 MiB last 1.7 s at 312.5 MB/s and 27.5 s at 4.88 MSa/s complex, 256 MiB of the acquisition chip half that |

$R_\text{CIC}$ = 8 would let the USB port carry 9.77 MSa/s complex (39.1 MB/s, a 7.8 MHz band), with two more DSP
slices in the FIR. Reading 312.5 MB/s from the RAM is easy for the RK3399's LPDDR4, and synthesising the samples in
real time on the A72 cores is realistic for simple waveforms (main note Section 5.5). The host-to-card rate of the
RK3399 has not been measured; the card-to-host direction carried 603 MB/s on ×2 and 789 MB/s on ×4 (Section 4), and
the two directions do not compete.

![Figure 68](figures/flow/ddc_stream_sources.png)

*Figure 68. The sources of a stream to the DAC (Section 6.7): a computer over USB (4.88 MSa/s, $R_\text{CIC}$ = 16) or Ethernet (2.44 MSa/s, $R_\text{CIC}$ = 32), or the A72 cores, all through the RK3399's RAM and the DMA, or the DDR3 loaded beforehand. The host-to-card rate is unmeasured (Section 8). Script: `scripts_archive/flow_ddc.py`.*

**What the FIFO has to cover.** By Eq. (10), 32 KiB last 105 µs at 312.5 MB/s, 1.7 ms at 4.88 MSa/s complex and
6.7 ms at 1.22 MSa/s. The FIFO does not have to cover the host program's latency, only the gaps in the DMA's delivery:
with transfers queued ahead in the driver, as the SDR dongles of Section 4 keep theirs on USB, the engine goes from one
transfer to the next without waiting for a program. The gap between two queued transfers, the time the driver takes to
start the next, has not been measured. The main note's Eq. (16) sizes the FIFO for a refill latency of 1 ms instead,
312.5 kB at the full rate, nearly all the block RAM. So:
- *below a few MSa/s* the 32 KiB cover milliseconds and suffice;
- *at the full rate* 105 µs is thin. The lock-in image (h) with the stream leaves 14 BRAM36 below 80 % for a FIFO of
  22 BRAM36, about 290 µs; the DDR3 as playback ring holds 1.7 s in the DHO900's 512 MiB, 0.86 s in 256 MiB of the
  acquisition chip, and settles the question where the image has the DDR3;
- *an underrun is never silent*: the output holds zero from the first missing sample, and the status packet gives the
  count and the clock count of the first, so a measurement knows which excitation it saw.

**Starting at a known clock count.** The entry compares the 48-bit clock count with a requested start $n_0$, so sample
$k$ of a stream at the rate $f_\text{in}$ leaves the DAC at the clock count

$$
n_k = n_0 + k\,\frac{f_\text{clk}}{f_\text{in}} + n_\text{pipe} , \tag{33}
$$

where $n_\text{pipe}$ is the fixed delay of the DUC, the DAC and the output stage in clocks, measured once with a
loopback into an input. The input streams number their samples from the same clock (Section 4), so a chirp, noise or a
multisine from the host is as coherent with the inputs as the DDS (main note Section 5.9), and a transfer function
follows from any excitation.

**What a stream costs in each image** (Figure 69), all with the basic preview scope, counted in
`scripts_archive/dac_stream_budget.py`:

| Image | Without the stream | What is added | With the stream | Verdict |
|---|---|---|---|---|
| Lock-in (a), four narrowband DDCs | 36,518 LUTs (79 %), 68 BRAM36 | entry and narrowband DUC: +2,200 LUTs, +2 DSP, +8.5 BRAM36 | 38,718 LUTs (84 %), 79 DSP (49 %), 76 BRAM36 (80 %) | tight |
| Lock-in (h), real front (Figure 70) | 34,068 LUTs (74 %), 54 BRAM36 | the same | 36,268 LUTs (79 %), 23 DSP (14 %), 62 BRAM36 (65 %) | fits |
| Lock-in (h), full rate through the DDR3 | 34,068 LUTs (74 %), 54 BRAM36 | the same, and the DDR3 with its ring: +7,214 LUTs, +2 DSP, +14.5 BRAM36 | 41,282 LUTs (89 %), 23 DSP (14 %), 68 BRAM36 (72 %) | over the limit |
| Lock-in (i), full rate through the DDR3 | 32,818 LUTs (71 %), 54 BRAM36 | the same | 40,032 LUTs (87 %), 48 DSP (30 %), 68 BRAM36 (72 %) | over the limit |
| DDC receiver as a transceiver (Figure 71) | 31,632 LUTs (68 %), 50 BRAM36 | DAC output stage, entry, wideband DUC, DDR3 ring: +2,200 LUTs, +15 DSP, +11 BRAM36 | 33,832 LUTs (73 %), 61 DSP (38 %), 61 BRAM36 (64 %) | fits |
| The same with the narrowband DUC as well | 31,632 LUTs (68 %), 50 BRAM36 | +3,550 LUTs, +17 DSP, +11.5 BRAM36 | 35,182 LUTs (76 %), 63 DSP (39 %), 61 BRAM36 (64 %) | fits |

![Figure 69](figures/dac_stream_budget.png)

*Figure 69. LUTs and block RAM of lock-in and DDC-receiver images without a stream from the host and with it, the
stream's share marked light. Dotted: 80 %; dashed: the 85 % practical limit. Script:
`scripts_archive/dac_stream_budget.py`.*

![Figure 70](figures/flow/ddc_lockin_h_stream.png)

*Figure 70. The lock-in image (h) of Section 6.6 with a host stream (Section 6.7): real front, four back ends, stream entry and narrowband up-converter. It fits at 79 % of the LUTs, against 84 % and tight with four narrowband DDCs (Figure 69). Script: `scripts_archive/flow_ddc.py`.*

![Figure 71](figures/flow/ddc_transceiver.png)

*Figure 71. The DDC receiver as a transceiver (Section 6.7): the receiving wideband DDC, and the stream entry, DDR3 ring and wideband up-converter sending to the DAC, 312.5 MB/s each way. It fits at 73 %, 76 % with the narrowband up-converter; the DDR3 sees 1.25 GB/s of mixed traffic, unmeasured. Script: `scripts_archive/flow_ddc.py`.*

What this means:
- **In a lock-in image, a stream from the host costs about 2,200 LUTs, 2 DSP slices and 8.5 BRAM36.** With the four
  narrowband DDCs the image becomes tight (84 %, block RAM at 80 %); with the real front of Section 6.6 it stays at
  79 %.
- **Full rate with the DDR3 behind it does not fit beside a lock-in** (87–89 %), so a full-rate excitation in a lock-in
  image relies on the block-RAM FIFO. This verdict rests on the 5,014 LUTs of the ×16 controller and its logic, which
  hold the place of the AXI paths when the ring sits in the DHO900's pair; those paths have not been costed, and if
  they take much less than the controller, the verdict improves.
- **The DDC receiver becomes a transceiver for 2,200 LUTs.** It receives a 62.5 MHz band and sends one at the same
  time, at 73 % (76 % with the narrowband DUC as well). PCIe carries 312.5 MB/s each way, in separate directions; the
  DDR3, with an elastic buffer for each direction, sees 1.25 GB/s of writes and reads, half the write rate measured on
  the DHO900's pair and about half the acquisition chip's 2.4 GB/s peak, though mixed reads and writes have not been
  measured.
- **The analog limits of Section 4 stay**: one output, flat to 25 MHz and usable to 60 MHz, where the DAC's hold costs
  2.2 dB (0.37 dB at 25 MHz), which the stream can pre-compensate.

### 6.8 Many demodulation frequencies on one input

Why it matters: a lock-in or a receiver often needs many frequencies on one signal, such as harmonics, several
modulation frequencies or a comb, and the plan's narrowband DDC repeats its most expensive part for every frequency.
Where that work sits decides how many frequencies fit.

**What is shared and what each frequency keeps.** The ADC delivers eight samples per clock, so everything before the
first decimation handles eight samples per clock: an oscillator there produces eight sine/cosine pairs per clock from
four block-RAM tables, and the mixing takes 16 multipliers. A DDC multiplies by $e^{-j2\pi f_\text{ref} t}$, and the
oscillator factorises exactly,

$$
e^{-j2\pi f_\text{ref}\,t} = e^{-j2\pi f_c\,t}\; e^{-j2\pi (f_\text{ref} - f_c)\,t} , \tag{34}
$$

so the first factor can be applied before the decimation and the second after it, as long as the channel lies inside
the decimation filter's flat passband, the window. The plan's DDC applies all of it at the full rate, once per
frequency (Figure 72a). The shared front of Section 6.6 applies a common $f_c$ and decimates once; each frequency
keeps only an oscillator at $f_\text{ref} - f_c$ with one phase per sample, a mixer of two or four DSP slices, and its
own CIC and FIR, all at the low rate (Figure 72b). With the real front $f_c = 0$, and the shared oscillator and its
multipliers disappear. $N$ frequencies therefore need $N$ eight-phase oscillators in the plan, one eight-phase and $N$
one-phase oscillators with the complex front, and $N$ one-phase oscillators with the real front. Both levels run from
one clock, so every phase stays coherent and known to the host.

**Separate back ends.** Behind the real front each frequency costs 2,100 LUTs, 4 DSP slices and 2 BRAM36 (Section
6.6). Five fit in the lock-in image below 80 % of the LUTs (36,168 LUTs, 78 %), and six take 83 %.

**One back end shared in time.** After the front the signal no longer needs a sample every clock. If half-band stages
bring it to $f_s$, every input sample stays for $f_\text{clk}/f_s$ clocks, and in each clock one frequency takes its
turn (Figure 72c). One datapath then serves

$$
M = \frac{f_\text{clk}}{f_s} \tag{35}
$$

frequencies. The accumulator's adder, the sine/cosine table, the two mixer slices, the CIC adders and the FIR are built
once; each frequency keeps its phase step and phase, its integrator values and its comb values, in flip-flops up to
four deep and in shift-register LUTs, one per bit, up to 32 deep. The usable window shrinks to $W = 0.4 f_s$ from DC
with the real front, or $0.8 f_s$ around $f_c$ with the complex one, so that

$$
M\,W \approx 0.4\, f_\text{clk} = 62.5\ \text{MHz} \tag{36}
$$

for the real front and $0.8 f_\text{clk} = 125$ MHz for the complex front (Figure 73): halving the window doubles the frequencies
of one back end. The FIR stays within one DSP slice per path for $R_\text{CIC} \ge 16$, so the fastest output per
frequency is $f_\text{clk}/(32M)$.

| $M$ | $f_s$ | Window from DC | Fastest output per frequency | LUTs per frequency | Lock-in image: LUTs, DSP48E1, BRAM36 | Verdict |
|---|---|---|---|---|---|---|
| 1 | 156.25 MSa/s | 29.5 MHz | 4.88 MSa/s | 2,250 | 27,918 (60 %), 9, 50 (53 %) | fits |
| 2 | 78.1 MSa/s | 29.5 MHz | 2.44 MSa/s | 1,075 | 27,968 (61 %), 15, 50 (53 %) | fits |
| 4 | 39.1 MSa/s | 15.6 MHz | 1.22 MSa/s | 525 | 28,018 (61 %), 18, 50 (53 %) | fits |
| 8 | 19.5 MSa/s | 7.81 MHz | 610 kSa/s | 362 | 28,918 (63 %), 20, 50 (53 %) | fits |
| 16 | 9.77 MSa/s | 3.91 MHz | 305 kSa/s | 172 | 28,918 (63 %), 21, 50 (53 %) | fits |
| 32 | 4.88 MSa/s | 1.95 MHz | 153 kSa/s | 81 | 28,868 (62 %), 22, 51 (54 %) | fits |

For $M$ = 1 and 2 the window is the real front's own, 29.5 MHz by Eq. (32). Two back ends of 32 frequencies each give
64 frequencies at 31,468 LUTs (68 %), 26 DSP slices and 56 BRAM36. Each back end can also tap the chain of half-bands
at its own stage, for example two frequencies up to 29.5 MHz and 32 below 1.95 MHz.

**Many low frequencies: the states in block RAM.** Beyond 32 frequencies the states move into block RAM (Figure 74), read, updated
and written back every clock, and a first-order low-pass per frequency, the lock-in's time constant, replaces the
compensation FIR, which a lock-in does not need (Section 6.3). Each frequency then carries

$$
b = 96 + 2 \times 340 + 2 \times 5 \times 52 + 64 = 1{,}360\ \text{bit} , \tag{37}
$$

48 bits each of phase step and phase, the CIC integrators of Section 6.1 for I and Q, five 52-bit comb values for I
and Q, and two 32-bit low-pass states. With one subtractor per path doing the combs' five subtractions per output, the
fastest output per frequency is $f_\text{clk}/(5M)$.

| $M$ | $f_s$ | Window from DC (real front) | Window around $f_c$ (complex front) | Fastest output per frequency | Lock-in image: LUTs, DSP48E1, BRAM36 | Verdict |
|---|---|---|---|---|---|---|
| 64 | 2.44 MSa/s | 977 kHz | 1.95 MHz | 488 kSa/s | 29,118 (63 %), 22, 67 (71 %) | fits |
| 128 | 1.22 MSa/s | 488 kHz | 977 kHz | 244 kSa/s | 29,118 (63 %), 22, 67 (71 %) | fits |
| 256 | 610 kSa/s | 244 kHz | 488 kHz | 122 kSa/s | 29,118 (63 %), 22, 67 (71 %) | fits |
| 512 | 305 kSa/s | 122 kHz | 244 kHz | 61.0 kSa/s | 29,118 (63 %), 22, 67 (71 %) | fits |
| 1,024 | 153 kSa/s | 61.0 kHz | 122 kHz | 30.5 kSa/s | 29,118 (63 %), 22, 86 (91 %) | over the limit |

The image columns use the real front; the complex front, for LOs away from DC, adds about 2,650 LUTs and 28 DSP
slices. The back end takes 2,150 LUTs, 4 DSP slices and 21 BRAM36 for up to 512 frequencies, since memories 512 deep
cost the same whatever they hold, and 40 BRAM36 for 1,024: block RAM, not logic, limits one image to about 512
frequencies.

**Narrow IF bands with the LOs anywhere.** Eq. (36) binds the LOs to a narrow window. When the LOs are spread over the
whole window but each channel needs only a narrow IF band $B$, a channelizer after the front separates the two
(Figure 72d). A polyphase filter bank splits the complex front's 78.125 MSa/s into $K$ sub-bands of spacing
$\Delta = 78.125\ \text{MHz}/K$, oversampled by 2, i.e. at $2\Delta$ each and $f_\text{clk}$ sub-band samples per
second in all. Each channel takes the sub-band nearest its LO and tunes the remaining offset, at most $\Delta/2$, with
its fine oscillator, so one back end shared in time serves $M = K$ channels anywhere in the window. The IF band of a
channel is limited by its sub-band, $B \le \Delta/2$, and by the combs, $B \le 0.8 f_\text{clk}/(5K)$; the second is
the smaller, so that

$$
M\,B \approx 0.16\, f_\text{clk} = 25\ \text{MHz} . \tag{38}
$$

The channelizer's prototype filter passes $\pm 0.75\Delta$ and stops from $1.25\Delta$, a transition of $\Delta/2$, for
which Eq. (26) gives $60 \times 2K/22 = 5.5K$ taps for 60 dB: 6 taps per branch, and $4 \times 6$ products per input
sample at 78.125 MSa/s, i.e. 12 DSP slices. The FFT of $K$ points is counted with the spectrum-analyser plan's formula
for its FFT engine, without the slices for its window and $|X|^2$ (`RTSA_implementation_plan.md`, Section 13). For
$K = 256$:

| Item of the channelizer, $K = 256$ | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Polyphase FIR, 256 branches × 6 taps | 150 | 150 | 12 | 0 |
| Branch memory of 1,536 complex samples, 1,536 coefficients | 0 | 0 | 0 | 2.5 |
| FFT of 256 points, radix-2², one sample per clock: the spectrum-analyser plan's 3,900 LUTs and 5,200 flip-flops, before the allowance | 2,600 | 3,467 | 9 | 1 |
| Sign of every second frame, for the oversampling by 2 | 50 | 0 | 0 | 0 |
| Frame buffer that puts the sub-bands into the channels' order | 0 | 0 | 0 | 0.5 |
| Sum of the items | 2,800 | 3,617 | 21 | 4 |

By Eq. (19) the channelizer takes 4,200 LUTs, 5,450 flip-flops, 21 DSP slices and 4 BRAM36, and its back end, with a
complex mixer of four products, 2,200 LUTs, 6 DSP slices and 21 BRAM36.

| $K = M$ | Sub-band spacing $\Delta$ | Sub-band rate | IF band per channel | Fastest output per channel | Front and channelizer | Lock-in image: LUTs, DSP48E1, BRAM36 | Verdict |
|---|---|---|---|---|---|---|---|
| 64 | 1.22 MHz | 2.44 MSa/s | 391 kHz | 488 kSa/s | 8,400 LUTs, 46 DSP, 6 BRAM36 | 34,118 (74 %), 57 (36 %), 73 (77 %) | fits |
| 128 | 610 kHz | 1.22 MSa/s | 195 kHz | 244 kSa/s | 8,700 LUTs, 49 DSP, 6.5 BRAM36 | 34,418 (74 %), 60 (38 %), 73 (77 %) | fits |
| 256 | 305 kHz | 610 kSa/s | 97.7 kHz | 122 kSa/s | 9,000 LUTs, 49 DSP, 8 BRAM36 | 34,718 (75 %), 60 (38 %), 75 (79 %) | fits |
| 512 | 153 kHz | 305 kSa/s | 48.8 kHz | 61.0 kSa/s | 9,300 LUTs, 52 DSP, 11 BRAM36 | 35,018 (76 %), 63 (39 %), 78 (82 %) | tight |

**In software instead.** For low frequencies the FPGA need not demodulate at all (Figure 75). The high-resolution digitizer of
Section 3 streams its decimated signal without gaps, for example 1.22 MSa/s in 2.4 MB/s per channel, and the RK3399
demodulates as many frequencies as its cores allow. At about 20 operations per frequency and sample (oscillator update
6, mixing 2, two first-order low-passes on I and Q 8, and a margin; an estimate), 64 frequencies on 1.22 MSa/s, or 256
on 305 kSa/s, take 1.6 GFLOP/s, which the A72 cores' sustained rate, not yet measured, has to cover (Section 4). The
digitizer streams beside the scope (S2, 76 %), so the scope stays. What is lost is an analog output at FPGA speed: $X$
or a servo signal would reach the DAC through software, milliseconds late.

![Figure 72](figures/dhr_multifreq_diagram.png)

*Figure 72. Where the work of many demodulation frequencies sits: (a) the plan's narrowband DDC, built again for every
frequency at the full rate; (b) one shared front and a back end per frequency; (c) one shared front and one back end
time-shared by $M$ frequencies; (d) a channelizer for narrow IF bands with the LOs anywhere in the window. Script:
`scripts_archive/dhr_multifreq_diagram.py`.*

![Figure 73](figures/dhr_multifreq.png)

*Figure 73. Frequencies per back end against the window that holds the LOs (Eq. 36, real and complex front) or against
the IF band per channel with a channelizer (Eq. 38), with the design points counted in the tables; an open marker is
over the 85 % limit, and the dotted line marks about 512 frequencies, where the states of Eq. (37) fill the block RAM
of a lock-in image. Script: `scripts_archive/dhr_multifreq.py`.*

![Figure 74](figures/flow/ddc_bram_states.png)

*Figure 74. One time-shared back end with its states in block RAM (Section 6.8): 1,360 bits per frequency (Eq. 37) read and written back every clock, a first-order low-pass in place of the FIR. It fits up to 512 frequencies at 71 % of the block RAM; 1,024 take 91 %, over the limit (Figure 72c). Script: `scripts_archive/flow_ddc.py`.*

![Figure 75](figures/flow/ddc_software_demod.png)

*Figure 75. Demodulation in software (Section 6.8): the digitizer beside the scope (S2, 76 %) streams to the A72 cores, about 20 operations per frequency and sample. 64 frequencies on 1.22 MSa/s need 1.6 GFLOP/s of unmeasured capacity, and an analog output would come milliseconds late. Script: `scripts_archive/flow_ddc.py`.*

**What this means.**
- *The number of oscillators is not the limit.* A phase accumulator is 48 LUTs; what costs is producing eight phases
  per clock at the full rate, and the multipliers and filters behind them. Decimating first and tuning afterwards makes
  an extra frequency cost a few hundred LUTs or less.
- *The window or the IF band sets the count* (Eqs. 36 and 38): about 30 frequencies within 2 MHz of DC, 500 within
  120 kHz, and with a channelizer 64 to 512 channels anywhere in the window, with IF bands from 390 kHz down to 49 kHz.
- *Block RAM ends it* at about 512 frequencies per image, 1,360 bits each (Eq. 37).
- *All frequencies of one back end share its output rate*; their time constants differ through the low-pass of each.
- *Output data*: 512 frequencies at 1 kSa/s are 4.1 MB/s with 32+32 bits, which their 0.8 kHz bands need (Section 3),
  and any path carries that; 32 at 152.6 kSa/s, whose 122 kHz bands 16+16 bits hold, are 19.5 MB/s, which needs PCIe
  or USB streaming (Section 4).
- *Excitation*: a multi-tone DDS (Figure 76) costs about 150 LUTs and one DSP slice per tone (main note Section 5.9), or the host
  streams the excitation through the DAC (Section 6.7).

![Figure 76](figures/flow/ddc_excitation.png)

*Figure 76. Excitation for many frequencies (Section 6.8): a multi-tone DDS, about 150 LUTs and one DSP slice per tone, or a stream from the host (Section 6.7), into the DAC stage. Both are estimates. Script: `scripts_archive/flow_ddc.py`.*

## 7. The work, in order, with a check for each step

**Step 0: the numbers with the stock FPGA.** Long records at 1.25 GSa/s (Figure 77), transferred and processed in software on the
RK3399 or a PC, gapped as in the main note's Section 5.1. *Checks:* the noise against bandwidth with the input
terminated, against Eq. (6) and Figure 6a, down to the $1/f$ corner and the drift, which nobody has measured; the
same in the two- and four-channel modes; a bit-true NumPy model of every filter of Sections 2 and 3, run on the
recorded samples; the rear USB port's rate for the same RAW record with requests of 1 MiB (pyvisa's `chunk_size`, or
Linux's `/dev/usbtmcN`), which fixes $\Gamma_w$ and $t_0$ of Eq. (11) without any change on the scope. For the
high-resolution mode of Section 6.5: a software boxcar over hardware segments recorded at the full rate, with the
frames overlaid by Eq. (28); and the place of the dormant FIR, before or after the stock decimator, by the hardware
check 4 of the fork's `02-hires-fir.md` (its Section 5).

![Figure 77](figures/flow/ddc_step0_stock.png)

*Figure 77. Step 0 of Section 7 with the stock FPGA: gapped records at 1.25 GSa/s processed in software for the noise against bandwidth down to the $1/f$ corner, bit-true NumPy models, the USB rate with 1 MiB requests, a software boxcar over segments and the dormant FIR's place. Nobody has measured these numbers yet. Script: `scripts_archive/flow_ddc.py`.*

**Step 1: the blocks in HDL, synthesised alone.** Write the narrowband DDC and the four-channel digitizer, simulate
them bit-exactly against the Step 0 model, and synthesise them out of context with the toolchain the image will use
(main note Section 5.6), once with the CIC's adders and integrators in LUTs and once as DSP48E1 SIMD adders and
accumulators (Section 6.3). *Check:* the LUT, flip-flop and DSP counts against Section 6; if they exceed the estimates
by more than 30 %, recount the design points; both versions close timing at 156.25 MHz.

**Step 2: the digitizer streaming to the host.** ADC capture and DMA as in the maintainer's test images (main note
Section 5.8), with the digitizer, the stream formatter and the preview scope of Section 6.4. ADC capture, DMA,
formatter and preview make the shell that every later image keeps. *Checks:* consecutive packets join without gaps for
hours; the noise against bandwidth matches Step 0; an out-of-band tone near 156.25 MHz from an external generator is
rejected as Figure 6b predicts; the preview shows the input as the stock scope does.

**Step 3: the narrowband DDCs.** *Checks:* the phase between two DDCs on one split signal is constant; the NCO's
spurs stay at least 68 dB down, the worst case of main note Eq. (21); the SNR in the band follows Eq. (6). With a shared front (Section 6.6): the alias
rejection at 4.88 MSa/s against Eq. (31), with tones at the alias frequencies, and the window of Eq. (32), with
channels 25–31 MHz from the front's oscillator. With a back end shared in time (Section 6.8): each frequency of a
shared back end against a separate back end on the same tone, in amplitude and phase; the block-RAM states of
Eq. (37) updated every clock at 156.25 MHz; the channelizer's sub-band edges with a tone swept across them.

**Step 4: the DAC output on an S model.** *Checks:* a demodulator's $X$ at the output with the latency of Eq. (15),
measured with a step of the input; a band shifted to an IF by Eq. (14); a loop closed through a test plant with the
PID of the main note's Section 5.9. With a stream from the host (Section 6.7): the full rate from the RK3399's RAM
for an hour without an underrun, which also measures the host-to-card rate and the gap between queued transfers; the
start of Eq. (33) against a loopback into an input; the narrowband DUC's images at the band edge against Eq. (5).

**Step 5: the FPGA-side DDR3.** *Checks:* a capture comes back bit-exact; the stream survives deliberate stalls of
the host without a gap, with the DDR3 as elastic buffer; a pattern written into the acquisition chip's upper 256 MiB
leaves the lower half unchanged, which shows whether A14 is wired; on a DHO900, the write and read rates of the
processing system's pair from the fabric through its AXI ports, and the LUTs those paths take against the 4,564 LUTs
that hold their place.

**Step 6: off the scope.** One write per transfer and no 1 MiB cap in OOS's USBTMC function, then the streaming bulk
interface of Section 4 beside it (FunctionFS on the scope, libusb with 8–16 queued transfers on the computer), then the
TCP server of Section 4 on the same packets. *Checks:* the USB rates against Figure 15 and the Pluto's 27 MB/s; 11.7 MB/s
sustained over Ethernet; the sample counters of the streams join without gaps for hours; a deliberate stall of the
computer ends in a reported overflow, not a silent gap; the server refuses a stream on a 10 Mbit/s link; Windows binds
WinUSB without an install.

**Step 7: the wideband DDC.** *Check:* the alias rejection at the band edge and a 62.5 MHz band streamed into RAM.

**Step 8: the MHO900** (Section 9).

## 8. Open questions and risks

- **The low-frequency noise and drift** decide the digitizer's bits below about 1 kHz and are unmeasured (Step 0).
- **Spurs and distortion** do not average: the ADC's core spurs, and harmonics of −47 to −58 dBc of which part may
  come from the built-in generator used as source (main note Section 5.13).
- **Aliasing at the ADC** in the two- and four-channel modes, where the front end passes more than the channel's
  Nyquist band (Section 3).
- **The DAC's pins and clock** are among the undocumented pin assignments (main note Section 5.5), and the DAC exists
  only on the S models.
- **The FPGA-side memory**: whether an own image reaches the acquisition chip's upper 256 MiB (A14), and what the AXI
  paths to the DHO900's pair on the processing system cost; the budgets count a ×16 fabric controller for both
  (Section 6.1). A DHO800 has only the acquisition chip.
- **The rear USB port's wire rate and write gaps** ($\Gamma_w$ and $t_w$ of Eq. 11) are assumed, not measured, and
  the streaming interface's 27–40 MB/s rests on the Pluto and the HackRF, not on the scope's DWC3 controller. TCP at
  full load and the A72 cores' processing are unmeasured too.
- **The resource figures** carry about ±30 % (Section 6.1); LUTs bind, and a lighter DMA than XDMA would free the
  most.
- **The move into DSP slices** (Section 6.3) needs the SIMD adders and accumulators written as DSP48E1 primitives.
  Whether the open-source toolchain places them, and whether eight lanes of data reach the DSP columns at 156.25 MHz,
  is open until Step 1.
- **The selectors for the channel modes** in the shared fronts of Section 6.6 are counted at every tap input of the
  first two stages; a careful layout needs fewer, and variant (f) may then fit without the move into DSP slices.
- **The host-to-card direction**: its rate on the RK3399 and the gap between two queued transfers are unmeasured, and
  at the full rate a FIFO of 32 KiB covers only 105 µs (Section 6.7).
- **Block RAM read, updated and written back every clock** for the states of many frequencies (Section 6.8) has to
  close timing at 156.25 MHz; the channelizer's FFT is the spectrum-analyser plan's estimate, not an item count; and
  demodulation in software rests on the A72 cores' sustained rate, which nobody has measured.

## 9. Later: the MHO900

The MHO900 samples at 4 GSa/s with one channel, 2 GSa/s with two and 1 GSa/s with three or four, from two RT8847IQ
interleaved, and the MHO98 is rated 1 GHz with one channel at 50 Ω (main note Section 7.3). At a 250 MHz fabric clock (Figure 78)
there are 16 samples per clock, so a narrowband DDC's mixer takes 32 DSP slices by Eq. (2), and a DDC can tune up to
about 1 GHz. On boards with the XC7K160T (600 DSP slices, 101,400 LUTs, 325 BRAM36; main note Section 5.8), several
DDCs and the digitizer fit together. Its generator, standard on the MHO98 and optional on the others, has two
channels at 1 GSa/s with 16 bits and 100 MHz (main note Section 7.3), so $I$ and $Q$, or $X$ and $Y$ (Figure 79), can leave as
two analog signals. The DAC38J82 takes its data over JESD204B, so an own image needs a JESD204B transmitter for them,
as for its own DDS or a stream from the host; LiteJESD204B is one candidate (main note Section 5.9). The MHO900 uses
the same main board as the DHO (main note Section 5.7), so the LAN and USB limits of Section 4 are the same. On the
FMK230T boards the work needs Fudan's tools (main note Section 5.6).

![Figure 78](figures/flow/ddc_mho900.png)

*Figure 78. The MHO900 of Section 9: 16 samples per 250 MHz clock, a mixer of 32 DSP slices by Eq. (2) and tuning to about 1 GHz; several DDCs and the digitizer fit on the XC7K160T boards, and the LAN and USB limits of Section 4 stay. Not counted. Script: `scripts_archive/flow_ddc.py`.*

![Figure 79](figures/flow/ddc_mho900_dac.png)

*Figure 79. The MHO900's two-channel generator (Section 9): $I$ and $Q$, or $X$ and $Y$, leave as two analog signals at 1 GSa/s and 100 MHz. The DAC38J82 takes its data over JESD204B, so an own image needs a JESD204B transmitter for whatever it sends to the DAC, the DDC outputs as well as its own DDS or a stream from the host; LiteJESD204B is one candidate (main note Section 5.9). Script: `scripts_archive/flow_ddc.py`.*
