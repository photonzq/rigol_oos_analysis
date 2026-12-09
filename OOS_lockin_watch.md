# OOS for the Rigol DHO800/DHO900, and whether the scope can work as a lock-in amplifier

This note follows the open replacement operating system OOS for the Rigol DHO800/DHO900 oscilloscopes. It has two
questions in view. The first is whether the scope can be made into a digital down-converter (DDC) and dual-phase
lock-in, with or without changes to the FPGA. The second is whether the Bode plot that OOS ships performs proper
synchronous demodulation, in contrast to the stock Rigol implementation.

Sources are the two GitHub trees [dekajoule/oos](https://github.com/dekajoule/oos) and
[yottabytesolutions/oos](https://github.com/yottabytesolutions/oos), cloned and read locally, and the EEVblog threads
[OOS – an open operating system for the Rigol scopes](https://www.eevblog.com/forum/testgear/oos-an-open-operating-system-for-the-rigol-scopes/)
and [Hacking the Rigol DHO800/900 scope](https://www.eevblog.com/forum/testgear/hacking-the-rigol-dho800900-scope/).
File references of the form `path:line` point into the trees at the commits listed in the baseline section at the end.
Nothing was built or run on a scope. Every downloaded source (data sheets, schematics, papers, photos, tree snapshots)
is kept in `sources/`, indexed in `sources/README.md`.

## 1. The short answer

OOS already gives full software control of the acquisition and raw 12-bit records over PCIe. A lock-in that
demodulates those records on the scope's processor is therefore possible today without touching the FPGA. Its only
real cost is dead time: the stock FPGA records a block, stops, and only then hands it over. With the front end's
20 MHz bandwidth limit on and the sample rate set to twice that bandwidth, the scope sees the signal about 65 % of the
time. For reference frequencies that need the full bandwidth, the figure drops to about 11 % (Section 5.1).

The stock FPGA already contains a two-channel hardware I/Q demodulator, which the stock Bode function uses. It is
probably referenced to the internal generator's DDS and returns only 12-bit I and Q words (Section 4). Nobody has
tested it under OOS yet. It is the cheapest route to FPGA-side demodulation, and could even work with an external
reference if the reference is fed to a second channel.

Writing your own gateware is technically open. The bitstream is not encrypted, the FPGA can be restarted with
another flash image without restarting the scope, and JTAG works (Section 5.3). It has also begun. On 2026-11-25 the OOS maintainer reported their
own FPGA test images on a DHO924S, loaded over JTAG without touching the flash (Section 6.3):
- all 28 ADC lanes are captured error-free on the ADC's test patterns;
- a PCIe stream reaches 575 MiB/s on the stock two lanes and 752 MiB/s on all four lanes, which the board wires;
- writes into DRAM the stock image does not use reach the full 2.5 GB/s;
- a first edge trigger works.

These are experiments, not a usable image, and they are not public. The yottabyte fork's author separately holds a
private netlist of the stock image with a withheld pin map. The protocol of Rigol's ADC remains undocumented in
public, and OOS's rules exclude anything derived from vendor files (Section 5.3).

The OOS Bode plot does use synchronous demodulation: a least-squares sine fit at the known frequency, applied to
both channels of the same record. Mathematically that is a dual-phase lock-in with a boxcar filter. Its weakness is
the integration time. It is fixed at about five periods of the test frequency, because the fit runs only over the
screen window. The time base is set to show five periods, so the equivalent noise bandwidth grows in proportion to
frequency. There is no averaging, no per-point autoranging and no control of sample rate or bandwidth limit (Section 3).
All of this can be fixed in software alone.

On the S models, the generator board that an own image would use as its output carries a real arbitrary-generator
chain: the 14-bit AD9744, a ninth-order elliptic filter, an AD8009 difference amplifier, relay attenuators and a
THS3095 amplifier with a gain of ten. Its parts would allow about −150 dBc/Hz of white noise and −60 to −70 dBc
harmonics. Rigol specifies only −40 dBc and an S/N of 40 dB, and nobody has measured which of the two the output
reaches (Section 5.11).

The ADC chain delivers about 8 effective bits per sample. Its limit is its own noise, about −50 dBFS or 4–5 LSB rms,
which averages away in a lock-in. Its harmonics and spurs, measured at −47 to −80 dBc, do not average away, and they
decide what happens in the presence of strong interferers (Section 5.13).

## 2. What OOS is, and the hardware it drives

Knowing which block does what (Figure 1) decides where a demodulator can live. The FPGA handles everything at sample speed. The
processor only configures the FPGA and reads finished records.

![Figure 1](figures/flow/mn_2_2_a.png)

*Figure 1. The stock signal chain of the DHO800/DHO900 (Section 2.2): four RT1642 front ends, the RT8847IQ ADC with 8 cores at 1.25 GSa/s and 28 lanes, the XC7Z015 with ADC capture, trigger, sample memory, read path and generator DDS, and the PCIe Gen2 ×2 link with XDMA, the only data path to the RK3399. The LMX2582 makes the 1.25 GHz sample clock, from which the 156.25 MHz fabric and DDS clock derives; the AD9744 generator DAC is fitted on the S models only. One channel gets 1.25 GSa/s and 125 Mpts, two get 625 MSa/s and 62.5 Mpts each, and three or four get 312.5 MSa/s and 31.25 Mpts each. Script: `scripts_archive/flow_main_a.py`.*

### 2.1 The project and its two trees

OOS replaces the stock Android-based software with a Linux 6.12 kernel and a new scope application written in Rust (Figure 2).
It boots from the scope's own SD card next to the stock system and can be switched back. It loads the stock FPGA image
from the scope's flash unchanged and reads the factory calibration files. It never writes the FPGA flash
(`README.md`, dekajoule tree).

![Figure 2](figures/flow/mn_2_1_a.png)

*Figure 2. OOS as the platform on a DHO (Section 2.1): it boots from the scope's SD card beside the stock Android-based system, which it can switch back to, loads the stock FPGA image from the flash unchanged, reads the factory calibration files and never writes the FPGA flash. Hardware verification so far covers one DHO924S and one DHO804, plus user reports for a DHO802, while many functions are tested on the host only. Script: `scripts_archive/flow_main_a.py`.*

The original tree is dekajoule/oos, started by Julian Decker. Its first public commit is dated 2026-11-07. The
second tree, yottabytesolutions/oos, is a hard fork made on 2026-11-17 at upstream commit `15b819e2`. It works on a
DHO804 without generator or logic analyser. It continues a DHO804 fork that had first offered its changes upstream
(dekajoule/oos PR #7, by the GitHub user `ichnograph`, who also opens the yottabyte tree's FPGA issues). The
yottabyte ADR 0001 gives as the reason that merging upstream changes kept failing its own stricter review gate, and
that porting changes back cost more than it returned. Since the split the two trees develop independently: 443
commits on the dekajoule side and 514 on the yottabyte side.

The two trees also take different positions on sources. dekajoule/oos admits only "black-box" descriptions of the
scope's behaviour at its interfaces and no material derived from vendor code. This is set out in its ADRs 0013,
0026 (dated 2026-11-16) and 0030 (dated 2026-11-17). The yottabyte tree's FPGA offload specifications (`docs/fork/specs/`) are explicitly
based on static analysis of the stock driver library `libscope-auklet.so`, kept in a private analysis repository. For
the FPGA questions of this note, the yottabyte specifications are the richer source. Their findings are register
layouts read from the library, and none of them has run on hardware.

Both trees are written to a large extent by coding agents. The commit authors include `dekajoule-oos-agent[bot]`,
`yottabyte-oos-agent[bot]` and `Cursor Agent`. The code comes with extensive host tests, but the README of each tree
lists many functions as "tests on the host only". Hardware verification so far is on one DHO924S (the dekajoule
developer's unit) and one DHO804 (yottabyte), plus user reports for a DHO802. dekajoule/oos is porting OOS to the
MHO900 series. Its test builds `mho-dev-1` to `mho-dev-7` boot and reach the FPGA and both ADCs. From `mho-dev-14`
on, the board measures, started by replaying each unit's own recording of the stock system's cold start. By
`mho-dev-53` (24 November) every channel, the time bases up to 4 GSa/s, the picture of peak detect, the counter, both
generators and Bode work on owners' units; the logic analyser, 50 Ω and a fixed memory depth are not yet verified,
and fast edges at 4 GSa/s are not right yet (maintainer's summary of 26 November, msg6413267). The JESD204 link and
the ADC set-up are replayed rather than understood (Sections 6.3 and 7.1).

### 2.2 The parts in the signal path

| Part | Role | How it is known |
|---|---|---|
| AMD Zynq-7000 XC7Z015, CLG485 | acquisition FPGA and PCIe endpoint: ADC capture, trigger, sample memory, read path, generator DDS | IDCODE 0x0373B093 in the loaded image; package marking on teardown photos (`docs/hardware/datasheets.md`) |
| Rigol RT8847IQ | 12-bit ADC, 8 interleaved cores, 1.25 GSa/s, 28 serial lanes into the FPGA | chip marking on teardown photos; no public datasheet |
| Rigol RT1642 (×4) | analog front end per channel: coupling, attenuator, gain, offset DAC, bandwidth filter | chip marking; programmed by OOS over a GPIO-driven SPI bus |
| TI LMX2582 | 1.25 GHz sample clock; everything else derives from it (ADC/8 = 156.25 MHz fabric and DDS clock) | programmed by OOS (`docs/protocols/pll.md`) |
| PCIe Gen2 ×2 with Xilinx XDMA | the only data path between FPGA and RK3399 | stock device tree; OOS uses `/dev/xdma0_c2h_0` and the register BAR |
| Rockchip RK3399 | 2× Cortex-A72 + 4× Cortex-A53, about 4 GB LPDDR4; runs OOS | U-Boot output |
| AD9744 DAC (S models only) | generator output; the DDS itself is in the FPGA (phase step at 156.25 MHz with $2^{52}$ steps per cycle, written as 56 bits; 8192-sample wave RAM) | generator board traced in the hacking thread (Section 5.11); OOS drives it (dekajoule `docs/protocols/afg.md`, section 2) |

From the Zynq-7000 overview (DS190), the XC7Z015's fabric has 46,200 LUTs, 92,400 flip-flops, 160 DSP48E1 slices,
95 block RAMs of 36 kb and four GTP transceivers. Two of the GTPs carry the PCIe link.

Sample rate and memory per channel depend on how many channels are on, because the eight ADC cores are shared. One
channel gets 1.25 GSa/s and 125 Mpts. Two channels get 625 MSa/s and 62.5 Mpts each. Three or four channels get
312.5 MSa/s and 31.25 Mpts each.

**DHO800 and DHO900.** Both series are built on the same main board, with the same FPGA and the same FPGA
configuration file (ebastler, hacking thread msg5321435), the same ADC, front-end chips, processor, sample memory and
display. The DHO900 adds hardware around that board; within a series, the models differ by firmware:

| | DHO800 (DHO802, 804, 812, 814) | DHO900 (DHO914, 924; S models with generator) | How it is known |
|---|---|---|---|
| Analog channels | 2 or 4; the two-channel models carry three front-end chips and an external trigger input | 4 | data sheets; DHO800 quick guide, p. 7 ("2+EXT") and p. 11, item 13 (the data sheet's feature list calls this connector an output); norbert.kiszka, msg6151145; OOS `docs/models.md` |
| Rated bandwidth | 70 or 100 MHz | 125 or 250 MHz | the front end's filter code, set from the licence (OOS `docs/models.md`); a DHO804 runs at 250 MHz as another model (TheoB, msg5798891) |
| Memory depth, stock | 25 Mpts | 50 Mpts | data sheets; OOS reaches 125 Mpts on both |
| Smallest scale, stock | 500 µV/div | 200 µV/div | data sheets; below 1 mV/div both use digital gain (OOS `afe-settings.md`) |
| Logic analyser | none | 16 channels on a 50-pin connector for the PLA2216 probe, thresholds ±15 V | DHO900 data sheet, p. 11 |
| DDR3L on the Zynq's processing system | two empty sites | two chips, which the stock image is not known to use | aXit, msg5480500; empeka, msg5332838; OOS issue #532; the maintainer's own images record into them (Section 6.3) |
| Generator | none | on the S models, a separate board (Section 5.11) | data sheets; the generator board traced in the hacking thread |

S2084 turned a DHO814 into a DHO924 "with full hardware compliance" by fitting three K4B4G1646E DDR3L chips, two
TP1282 dual op-amps, an MPM3630 step-down module and the 50-pin connector, for 18.29 € (hacking thread msg5413268,
26 March 2024). The DHO800's own sample-memory chip is a GigaDevice DDR3L on the FPGA fabric (msg5480500), and a
DHO900 carries three DDR3L chips in all, one there and two on the processor side (empeka's DHO914 has three
K4B4G1646E, msg5332838). Three chips for two empty sites suggests that S2084 also replaced the GigaDevice chip, so
that "all three" match; the post does not say so outright. By their data sheets the TP1282, rated to 36 V, suits the
logic analyser's ±15 V thresholds and the 3 A MPM3630 the added memory's supply; that reading of their roles is not
traced. Whether the DHO800's analog path matches the DHO900's at 250 MHz is not settled either: OOS has not measured
it, and AndyBig's frequency responses of several models from 10 to 600 MHz (msg5765675) sit behind the forum's login.

### 2.3 Facts about the data path that matter for demodulation

1. **Record, stop, then read.** In normal acquisition the FPGA fills its memory, stops, and only then plays the record
   to PCIe. Recording and reading never overlap (`docs/hardware/overview.html`, section "Acquisition"; Figure 3).
   The scope is blind in between. Since release 0.2.3, OOS shows the share of the time its records cover (Section
   5.1): 97 % at 5 ms/div with two channels, but a few per cent at 1 µs/div, where every record still has to be
   stopped, read and armed again. The maintainer calls that remaining cost a limit of how acquisition and read-out
   alternate in the FPGA design, not of the drawing (OOS thread msg6414075).
2. **Measured read rate.** A deep 4-channel read of $4 \times 10$ Mpts at 2 bytes per sample (80 MB) took 236 to 283 ms
   on the yottabyte fork's DHO804, i.e. 280 to 340 MB/s. Small batches are dominated by per-read cost: 775 kB took
   8.6 ms. The link is not the limit: the rate is the same at 2.5 and 5 GT/s, and the authors attribute it to the XDMA
   driver pinning and mapping the user pages of every read. A persistent DMA mapping is an open improvement that could
   raise the rate (yottabyte `docs/hardware/fpga.md`, section "Throughput and what limits it"). The maintainer's
   "about 200 MB/s" for OOS's reads comes without a record size or method (Section 6.3).
3. **The sample-rate divider does not filter.** Below the maximum rate, the FPGA keeps one sample in $N$ and filters
   nothing beforehand. A 20.3 MHz sine sampled at 31.25 MSa/s shows up as a full-amplitude 10.95 MHz sine. None of the
   candidate "filter" bits (0x1004 bits 2 and 12, 0x10dc) changes that. This was measured on the unit on 2026-11-14
   (dekajoule `docs/protocols/horizontal-config.md`, section 1.7; Figure 4). Noise above half the reduced rate therefore folds
   into the band.
4. **High resolution is done in software.** OOS's "high res" is a boxcar mean of the record behind each screen point,
   computed on the processor (`horizontal-config.md`, line 329; Figure 5). The stock firmware writes no FPGA register for it
   either (yottabyte `docs/fork/specs/02-hires-fir.md`). Section 5.14 plans a hardware mode for an own image, a
   boxcar in front of the record writer that keeps the triggers and the segmented frames. Upstream opened a feature
   issue on 27 November for a configurable enhanced resolution of 0.5 to 4 extra bits, a FIR or boxcar filter in
   `oos-dsp` (#631, asked for in OOS thread msg6413841). The issue calls today's High res averaging in the FPGA, but
   upstream's own protocol notes at 0.2.3 still describe it as computed in software (`horizontal-config.md`,
   line 275), as stated here.
5. **A dormant FIR.** The stock FPGA holds a loadable 16-tap polyphase FIR (registers 0x1098, 0x109c and 0x10a0, with
   coefficients of 23 bits and DC gain $2^{22}$). The stock driver never loads it. Whether it sits before or after the
   decimator is unknown, and so is whether it could act as an anti-alias filter (`02-hires-fir.md`).
6. **Roll mode streams, but only display data.** At slow time bases the FPGA streams fixed 216-byte chunks without
   stopping. They are thinned by the read path for display, about 1000 chunks per second at 100 ms/div, so this is
   not a raw full-rate stream (dekajoule `docs/protocols/roll-mode.md`; Figure 6).
7. **Hardware segmented memory with trigger timestamps** exists in the stock FPGA. The latch registers 0x40b0–0x40c4
   are specified from the library (`docs/fork/specs/03-segmented-timestamps.md`). The 48-bit time stamp in header
   words 5–7 of each frame is verified on the yottabyte unit. In a segmented recording, the header of segment $k$
   carries the latch of segment $k-1$ (`docs/hardware/fpga.md`, section "Data formats"; Figure 7).
8. **Deep records in OOS.** Up to release 0.2.2, a deep record of 10 M to 125 M points that was stopped at a short
   time base and then zoomed out showed only the few microseconds of the live window, about 7 µs at 50 ns/div. After
   the STOP, the ring of the deep record was written again before the views could read it (issue #47, reproduced
   12 times out of 12 on a DHO924S with a user's steps from OOS thread msg6413895). Release 0.2.3 lets such a record
   finish before it holds the picture (pull request #637), and the device test now finds the whole record at 10 M,
   50 M and 125 M points after STOP and after SINGLE. A DHO804 owner confirmed it in 24 of 24 tries at 50 ns/div and
   0.2 ms/div, and issue #47 was closed on 28 November. By design, the raw read right after a STOP is the screen and a
   quarter screen on each side, 3.75 M points at 0.2 ms/div; zooming out reads the rest from the stored record
   (`docs/fork/deep-meas.md`). The raw read over SCPI still fails (issue #563, open). On a DHO804 with 0.2.3,
   `:WAVeform:MODE RAW` after a STOP answered the 3600 points of the screen record in 60 of 60 tries at 10 M, 50 M and
   125 M points with no measurement on the screen, and in 9 of 80 tries at 1 M to 125 M points with the default
   measurements shown. OOS reads the raw window only when the deep measurements want it, so without a measurement
   there are no raw samples to answer with, and RAW then returns the screen's min/max pairs under its own name, with
   no error. On a DHO924S on 5 December, with 20 tries per depth at 0.2 ms/div (1 ms/div at 1 M points), the case with
   the default measurements shown no longer occurred under `main` of 4 December (0 of 120 tries at 10 M to 125 M
   points, also with a 100 kHz sine), against 9 of 60 on a build of 29 November; the STOP confirmation of #736 is the
   likely cause, not isolated. Without measurements, both builds answered the 3600-point screen record in 60 of 60
   tries at 10 M, 50 M and 125 M points, and the full record at 1 M points. Until that is fixed, a host program that
   reads raw records has to check the length of every answer.
   Long records matter for Section 5.1: a record of 0.1 s at the 500 MSa/s that $B$ = 250 MHz needs is
   $0.1\ \text{s} \times 500\ \text{MSa/s} = 50$ M points.

![Figure 3](figures/flow/mn_2_3_a.png)

*Figure 3. The stock acquisition path (Section 2.3, items 1 and 2): the FPGA fills its memory, stops, and only then plays the record to PCIe, so recording and reading never overlap. A deep read of 80 MB took 236–283 ms, i.e. 280–340 MB/s, at 2.5 and 5 GT/s alike; the authors attribute the limit to the XDMA driver pinning and mapping the pages of every read, and a persistent DMA mapping, the optional path, is an open improvement that could raise the rate. Script: `scripts_archive/flow_main_a.py`.*

![Figure 4](figures/flow/mn_2_3_b.png)

*Figure 4. The stock sample-rate divider (Section 2.3, item 3) keeps one sample in $N$ and filters nothing: a 20.3 MHz sine sampled at 31.25 MSa/s shows up as a full-amplitude 10.95 MHz sine, and none of the candidate filter bits (0x1004 bits 2 and 12, 0x10dc) changes that. Noise above half the reduced rate therefore folds into the band, by the factor of Eq. (10). Script: `scripts_archive/flow_main_a.py`.*

![Figure 5](figures/flow/mn_2_3_c.png)

*Figure 5. OOS's existing high resolution (Section 2.3, item 4) is a boxcar mean of the record behind each screen point, computed on the processor; the stock firmware writes no FPGA register for it either. Section 5.14 plans a hardware mode in front of the record writer. Script: `scripts_archive/flow_main_a.py`.*

![Figure 6](figures/flow/mn_2_3_e.png)

*Figure 6. The roll-mode stream (Section 2.3, item 6): at slow time bases the stock FPGA streams fixed 216-byte chunks without stopping, and the read path thins them for display, about 1000 chunks per second at 100 ms/div. It is therefore not a raw full-rate stream. Script: `scripts_archive/flow_main_a.py`.*

![Figure 7](figures/flow/mn_2_3_f.png)

*Figure 7. Hardware segmented memory with trigger time stamps (Section 2.3, item 7): at each trigger the latch registers 0x40b0–0x40c4 capture a free-running counter, and the 48-bit time stamp lands in header words 5–7 of each frame, where the header of segment $k$ carries the latch of segment $k-1$. The counter's 0.8 ns step is taken from Sections 5.4 and 5.14; the time stamp is verified on the yottabyte unit. Script: `scripts_archive/flow_main_a.py`.*

## 3. How the OOS Bode plot works

The Bode plot is a swept lock-in measurement in all but name (Figure 8). How it demodulates, and over how long, sets its noise
floor and dynamic range.

### 3.1 The demodulation is a least-squares sine fit

Each frequency point goes through `oos_dsp::bode::sine_fit` (`dsp/src/bode.rs:12`). It fits the record of each
channel with

$$
y_k = a \sin(\omega k \Delta t) + b \cos(\omega k \Delta t) + c + n_k, \qquad k = 0,\dots,N-1, \tag{1}
$$

where $y_k$ is the $k$-th sample in volts, $\Delta t$ the sample period, $\omega = 2\pi f$ the known stimulus
frequency, $a, b$ the quadrature amplitudes, $c$ the offset and $n_k$ the noise. The fit solves the $3 \times 3$
normal equations and truncates the record to a whole number of periods (`bode.rs:16–21`). Over whole periods the
regressors are orthogonal: $\sum_k \sin^2 = \sum_k \cos^2 = N/2$, and the cross sums and the sums of $\sin$ and $\cos$
vanish. The solution then reduces to

$$
\hat a = \frac{2}{N} \sum_{k} y_k \sin(\omega k \Delta t), \qquad
\hat b = \frac{2}{N} \sum_{k} y_k \cos(\omega k \Delta t), \tag{2}
$$

which is exactly a dual-phase demodulator followed by a boxcar (integrate-and-dump) filter of length $T = N\Delta t$.
The amplitude is $\sqrt{\hat a^2 + \hat b^2}$ and the phase $\operatorname{atan2}(\hat b, \hat a)$.
`gain_phase` (`bode.rs:77`) fits the input and the output channel of the same record and returns
$20 \log_{10}(A_\text{out}/A_\text{in})$ and the phase difference. Both channels share one trigger, so trigger jitter
cancels in the phase. Over whole periods the stimulus harmonics are orthogonal to the fundamental and do not leak into
it.

With white noise of variance $\sigma_n^2$ per sample, Eq. (2) gives

$$
\sigma_{\hat a}^2 = \left(\frac{2}{N}\right)^2 \sigma_n^2 \sum_k \sin^2(\omega k \Delta t) = \frac{2\sigma_n^2}{N}
= \frac{S_n}{T}, \qquad S_n = \frac{2\sigma_n^2}{f_s}, \tag{3}
$$

where $f_s = 1/\Delta t$ and $S_n$ is the one-sided noise power spectral density in V²/Hz. Only the fit length $T$
and the noise density count, not the number of samples, provided the sampling does not alias (fact 3 of Section 2.3).

### 3.2 The integration time is about five periods

`bode_send_freq` (`ui/src/ui/bode.rs:367–385`) sets the generator frequency. It then picks the time base that shows
about five periods on the ten divisions (`bode::tdiv_for(f, 5.0)`) and skips two records while the generator and the
time base settle. `bode_point` (`bode.rs:493–514`) fits the next record. The samples come from `meas_slice`
(`ui/src/ui/records.rs:506–514`): every raw sample of the screen window when a raw frame is available, not the
3600 display points. So $N$ is large, but $T$ is only the screen window:

$$
T \approx \frac{5}{f} \quad\Rightarrow\quad \sigma_{\hat a} \approx \sqrt{\frac{S_n f}{5}}. \tag{4}
$$

Compare this with a fixed integration time $T_0$. The noise penalty of the five-period window is
$\sqrt{T_0 f / 5}$. For $T_0 = 0.1$ s at $f = 1$ MHz:
$\sqrt{0.1 \times 10^{6} / 5} = \sqrt{2 \times 10^{4}} \approx 141$, i.e. 43 dB. At 1 kHz the same comparison gives
$\sqrt{0.1 \times 10^{3}/5} \approx 4.5$, i.e. 13 dB. The noise floor of the OOS Bode plot therefore rises by
10 dB per decade of frequency, as a consequence of the window choice.

![Figure 8](figures/flow/mn_3_1_a.png)

*Figure 8. The OOS stepped Bode plot (Sections 3.1–3.3): for each frequency the sweep control sets the generator and a time base of about five periods on screen, skips two records, and fits every raw sample of the screen window of both channels with a least-squares sine fit over whole periods (Eqs. 1–2). That is a dual-phase lock-in with a boxcar filter of length $T \approx 5/f$, so the noise floor rises by 10 dB per decade, 43 dB above a fixed 0.1 s at 1 MHz (Eq. 4). There is no averaging, no autoranging, no control of sample rate, memory depth or bandwidth limit, and no crosstalk correction (Section 3.3). Script: `scripts_archive/flow_main_a.py`.*

### 3.3 What the stepped sweep does not do

- **No averaging and no settable integration time.** One record per point, with the window fixed by the time base.
- **No autoranging.** `bode_begin` (`bode.rs:387–458`) turns both channels on and sets an edge trigger at 0 V on the
  input channel in Auto mode. It never changes V/div, so the stopband of a filter is measured at the vertical scale
  chosen for the passband.
- **No control of sample rate, memory depth or bandwidth limit.** At low frequencies the five-period window is long,
  the rate falls with the user's memory depth, and by fact 3 the full analog noise bandwidth folds into the band.
- **No crosstalk correction.** Leakage from the input channel into the output channel is coherent with the stimulus,
  so neither the fit nor averaging removes it. It sets the floor of deep-stopband measurements unless it is measured
  (for example with the output channel terminated) and subtracted as a complex vector.

The **free sweep** mode (`sweep_response`, `bode.rs:301`; Figure 9) is a separate path for an external generator that sweeps on
its own and marks the start with a sync pulse. It records one deep record of the whole sweep and fits windows of four
local periods against the chirp's own phase $p(t)$. Phase is reported only where both fits explain at least 80 % of
the signal power. The idea is sound, but the window again sets a bandwidth proportional to frequency.

![Figure 9](figures/flow/mn_3_3_a.png)

*Figure 9. The OOS free-sweep mode (Section 3.3): an external generator sweeps on its own and marks the start with a sync pulse, OOS records the whole sweep in one deep record and fits windows of four local periods against the chirp's own phase $p(t)$, and phase is reported only where both fits explain at least 80 % of the signal power. The idea is sound, but the window again sets a bandwidth proportional to frequency. Which input takes the sync pulse is not stated. Script: `scripts_archive/flow_main_a.py`.*

The DSP code is identical in both trees apart from formatting. The Bode UI differs only by refactoring. By
2026-11-24 dekajoule/oos had closed the user requests: linear or logarithmic spacing with the gain in dB or V/V (#51),
amplitude steps in Vpp or Vrms (#52), CSV export (#53), the cursor on a knob (#50) and axis values. The demodulation
itself is unchanged: `bode_send_freq` still sets five periods per screen (`tdiv_for(f, 5.0)`) and skips two
records. No issue addresses integration time or dynamic range.

**An external generator over USB.** Since 0.1.11 the stepped sweep can also drive an external generator from the
scope's front USB-A port, with the scope as the USBTMC host and no computer in between. There is a preset for UNI-T's
UTG900 series, and Rigol DG and Siglent SDG generators work as well (changelog of 0.1.11, which says it was tested on a
host with a simulated device only). A user reports it working on 0.2.2 with a UNI-T UTG962 (OOS thread msg6413865,
27 November). It gives the stepped plot to the models without a generator, with every limit of this section.

### 3.4 What would make it a proper frequency-response analyser

All of the following are software changes within OOS (Figure 10):

1. Fit over a settable time $T$ or number of cycles, independent of the screen. Set the record length and memory
   depth from $T$, and fit the whole record rather than the window.
2. Average $M$ records per point, coherently: average the complex ratio, not the magnitudes.
3. Autorange each channel's V/div per point, with a coarse pre-measurement, so that the output channel always fills
   most of the ADC range.
4. Choose the sample rate $R \geq 2B$, where $B$ is the analog noise bandwidth. Switch on the 20 MHz bandwidth limit
   whenever the test frequency allows, and correct its response from a through measurement.
5. Add a settling delay scaled to the device under test, and a crosstalk vector calibration.

![Figure 10](figures/flow/mn_3_4_a.png)

*Figure 10. What would make the OOS Bode plot a proper frequency-response analyser (Section 3.4), all software changes within OOS: a fit over a settable time $T$ and the whole record, coherent averaging of $M$ records on the complex ratio, per-point autoranging after a coarse pre-measurement, a rate $R \geq 2B$ with the 20 MHz limit whenever the test frequency allows and its response corrected from a through measurement, and a crosstalk vector calibration. The settling delay scaled to the device under test is not drawn. No issue addresses integration time or dynamic range (Section 3.3). Script: `scripts_archive/flow_main_a.py`.*

### 3.5 What the stock Rigol Bode does, for comparison

According to the yottabyte specification `docs/fork/specs/09-bode-iq.md`, written from static analysis of the stock
library, the stock Bode function does not fit records (Figure 11). It reads the FPGA's hardware I/Q unit (Section 4) 99 times per
frequency point, with a restart pulse and a 1 ms sleep between readings. It averages gain and phase over those
readings, which takes about 0.1 s per point plus generator settling. Each reading returns I and Q as signed 12-bit
numbers. That narrow result word would limit the dynamic range of a single reading to about
$20\log_{10}(2^{11}) \approx 66$ dB of full scale before noise dithering and averaging. This is a plausible cause of the stock function's
poor reputation, but it is an inference from the register layout, not a measurement.

![Figure 11](figures/flow/mn_3_5_a.png)

*Figure 11. The stock Rigol Bode function as read from the stock library (Section 3.5): it reads the FPGA's I/Q unit (Section 4) 99 times per frequency point, with a restart pulse and a 1 ms sleep between readings, and averages gain and phase, about 0.1 s per point plus generator settling. Each reading returns I and Q as signed 12-bit numbers, which would limit a single reading to about 66 dB of full scale; the note calls this a plausible cause of the function's poor reputation, but an inference from the register layout, not a measurement. Script: `scripts_archive/flow_main_a.py`.*

### 3.6 The built-in generator as the stimulus of a frequency-response analyser

Whether the S models' generator is worth using for frequency-response measurements, and whether direct access to it
from own gateware would add much, decides where the work on a proper analyser should go. The analyser needs three
things from its stimulus: a frequency that the analysis knows, a level that holds during the fit, and a reference
channel that records what reaches the device. With the ratio of the two channels (`gain_phase`, Section 3.1), the
generator's flatness, its harmonics and most of its noise drop out for a linear device: a fit over whole periods
rejects the harmonics, and the stimulus's level and noise near the test frequency appear in both channels alike. What
the generator does decide is whether the frequency is known exactly.

**The stimulus's phase noise cancels as well, up to the device's delay.** Write the stimulus as
$A\cos(\omega t + \varphi(t))$ with phase noise $\varphi(t)$. CH1 samples it at the device's input at the same
instants at which CH2 samples the output, and a linear device passes the same $\varphi$, delayed by its group delay
$\tau_g$. The ratio of the two fits therefore sees only $\varphi(t) - \varphi(t - \tau_g)$, whose spectrum is the
generator's phase noise at offset $f_m$ weighted by
$\lvert 1 - e^{-i2\pi f_m \tau_g}\rvert^2 = 4\sin^2(\pi f_m \tau_g)$, and only offsets inside the fit's bandwidth of
about $1/T$ reach the result. For $\pi f_m \tau_g \ll 1$ the weight is $(2\pi f_m \tau_g)^2$: with $\tau_g$ = 1 µs
and $f_m$ = 10 Hz it is $(2\pi \times 10\ \text{Hz} \times 10^{-6}\ \text{s})^2 = 3.9\times10^{-9}$, a suppression by
84 dB. Only long delays let some through. A resonance of quality factor $Q$ at $f_0$ delays by
$\tau_g = Q/(\pi f_0)$, which is $10^{4}/(\pi \times 10^{6}\ \text{Hz}) = 3.2$ ms for $Q = 10^4$ at 1 MHz, and there
the weight at 10 Hz is $4\sin^2(\pi \times 10\ \text{Hz} \times 3.2\ \text{ms}) = 0.040$, i.e. −14 dB. The same holds
for an external generator, whose phase noise is unrelated to the scope's clock but common to both channels, and for
the scope's own sampling jitter, since one clock samples both channels. What does not cancel is the independent
additive noise of each channel, which sets the floor of Eq. (3), and phase noise whenever the reference is not
sampled at the same time, as in a one-channel measurement against the generator's set phase. A deterministic error of
the sampling remains as well: by OOS's reading of the ADC's core mapping, the two channels of the two-channel mode
sample 0.8 ns apart (lock-in plan Section 2), which shifts the measured phase by $2\pi f \times 0.8\ \text{ns}$,
0.29° at 1 MHz and 14.4° at 50 MHz, until a through measurement (Section 3.4, item 4) removes it.

**An external generator has to be estimated.** Since 0.1.11 the stepped sweep can drive an external generator over
USB on every model (Section 3.3). Such a generator runs on its own clock, and no DHO800/900 or MHO900 has a 10 MHz
reference input or output (Section 5.7), so in the scope's time base the stimulus sits at $f(1+\varepsilon)$ for an
unknown $\varepsilon$. A fit at the set frequency $f$ then carries the common factor of Eq. (5) with
$\Delta = \varepsilon f$. The ratio stays exact, but the signal shrinks by
$\lvert\operatorname{sinc}(\pi\varepsilon fT)\rvert$, which costs 0.14 dB at $\varepsilon fT = 0.1$, since
$\sin(0.1\pi)/(0.1\pi) = 0.984$, and the whole signal at $\varepsilon fT = 1$. Today's five-period window, $T = 5/f$,
tolerates $\lvert\varepsilon\rvert \le 0.1/5 = 0.02$. The long fits of Section 3.4 do not: a loss below 0.14 dB needs
$\lvert\varepsilon\rvert \le 0.1/(fT)$, which for $T$ = 0.1 s is
$0.1/(10^{6}\ \text{Hz} \times 0.1\ \text{s}) = 1\times10^{-6}$ at 1 MHz and $1\times10^{-7}$ at 10 MHz. Unless the
two clocks are measured against each other, nothing guarantees that agreement, so the analysis has to estimate the
frequency from the rotation of CH1's fit, as Section 4 proposes for the I/Q unit (Figure 12). A multisine from
such a generator leaks for the same reason, because its period is not a whole number of the scope's samples.

![Figure 12](figures/flow/mn_3_6_a.png)

*Figure 12. An external generator with long fits (Section 3.6): OOS steps the generator over SCPI on the front USB-A port, the device's input and output go to CH1 and CH2, and the records are fitted as a ratio. Neither instrument can take the other's reference, so the stimulus frequency in the scope's time base is off by the unknown ratio of the two clocks, and a fit of length $T$ at frequency $f$ needs it to within $0.1/(fT)$ for a loss below 0.14 dB, $10^{-6}$ at 1 MHz with $T$ = 0.1 s; the analysis has to estimate it from CH1, and a multisine from such a generator leaks. The stepped sweep itself is Figure 155. Script: `scripts_archive/flow_main_a.py`.*

**The built-in generator is exact by construction.** The stock DDS runs on the 156.25 MHz clock that the LMX2582
derives from the ADC's 1.25 GHz sample clock (Section 2.2), and its frequency is a phase increment with $2^{52}$
steps per cycle, $3.5\times10^{-8}$ Hz each (Section 5.4). In the ADC's time base the stimulus is therefore exactly
at the frequency that was set, for any fit length and with no estimate: a fit may run over a whole deep record, and
records can be averaged as complex ratios at the known frequency (Figure 13). A new frequency takes the six
register writes of Section 5.4, 0.36–0.42 ms at today's 60–70 µs per write, which is short against the integration
and settling of a useful point. Because the frequency is exact, it can also be chosen so that the record holds a
whole number of periods, and the stimulus's harmonics are then rejected exactly.

![Figure 13](figures/flow/mn_3_6_b.png)

*Figure 13. A coherent stepped sweep with the built-in generator (Section 3.6): the stock DDS runs on the 156.25 MHz clock that the LMX2582 derives for the ADC, with $2^{52}$ steps per cycle, so the stimulus frequency is exact in the ADC's time base; OOS sets each frequency in six register writes, about 0.4 ms, and fits records of any length, averaged as complex ratios, at the exact frequency over whole periods, with no estimate. S models only. Script: `scripts_archive/flow_main_a.py`.*

**One record for all frequencies.** The same coherence lets the stock generator play a multisine that the scope
samples without leakage. The carrier table holds 8192 samples of 16 bits (Section 5.4). With the phase increment set
to $2^{39-p}$, the table advances one entry every $2^p$ clocks, so the output repeats exactly every $8192 \cdot 2^p$
clocks, with no phase-truncation error, at the fundamental
$f_0 = 156.25\ \text{MHz}/(8192 \cdot 2^{p}) = 19{,}073.5\ \text{Hz}/2^{p}$. A table filled with tones at chosen
multiples $k f_0$, $k \le 4095$, is a multisine whose period is $4 \cdot 8192 \cdot 2^p = 32{,}768 \cdot 2^p$ samples
of each channel at 625 MSa/s; at a record rate divided by $D$, every $D/\gcd(D, 32{,}768 \cdot 2^p)$ periods hold a
whole number of samples. The FFT bins of both channels at the tone frequencies then give the ratio at every tone from
one record, without a window and without an estimate (Figure 14). Holding each entry shapes the tones by
$\lvert\operatorname{sinc}(\pi k/8192)\rvert$, $-3.9$ dB at $k = 4095$, which cancels in the ratio. Writing the table
takes 8192 writes, 0.49–0.57 s, once. For $p = 10$, $f_0$ = 18.63 Hz, the tones reach $4095 f_0$ = 76.3 kHz, and ten
periods take 0.537 s; a record at, for example, 62.5 MSa/s holds them in 33.6 Mpts per channel, within the 62.5 Mpts
of the two-channel mode (Section 2.2). About ten points per decade over these 3.6 decades, 36 tones, would take a
stepped sweep of ten periods per point $(10/f_0)/(1 - 10^{-0.1}) = 0.537\ \text{s} \times 4.86 = 2.61$ s, plus a
settling and a read per point; the multisine needs one settling and one record. It does not gain noise: each of $K$
tones carries about $1/K$ of the power, 15.6 dB less for $K = 36$, which the $K$ times longer integration per tone
gives back, apart from the multisine's larger crest factor.

![Figure 14](figures/flow/mn_3_6_c.png)

*Figure 14. A coherent multisine from the stock table (Section 3.6): OOS writes a multisine into the 8192-entry carrier table once, about 0.5 s, and sets the increment to $2^{39-p}$, so each entry is held $2^p$ clocks and the output repeats exactly every $8192 \cdot 2^p$ clocks, at $f_0 = 19{,}073.5\ \text{Hz}/2^p$; records of whole periods, $32{,}768 \cdot 2^p$ samples of each channel at 625 MSa/s, give the ratio at every tone from the FFT bins of both channels, without a window or an estimate, and the device settles only once. S models only. Script: `scripts_archive/flow_main_a.py`.*

**What own gateware adds is the demodulation, not the generator.** An own image could put its own DDS on the AD9744
(Section 5.9), but the stock DDS already gives what the stimulus needs: a frequency exact in the ADC's time base,
steps of $3.5\times10^{-8}$ Hz, a retune in 0.4 ms and an arbitrary period of 8192 samples. Direct access would add
phase-continuous steps timed by the FPGA, longer tables for finer multisine grids, and sweeps without register
traffic. None of these changes the accuracy or the noise floor, which come from the fit length, the ratio and the
calibrations of Section 3.4. The gain of an own image lies in its demodulators. The stock path records, stops and
reads (Section 2.3, item 1). Two channels of 2-byte samples at a record rate $R$ need $4R/\Gamma$ of reading per unit
of recording, with $\Gamma$ = 280–340 MB/s, so the records cover at most a share $1/(1 + 4R/\Gamma)$ of the time. At
the full $R$ = 625 MSa/s of the two-channel mode that is $1/(1 + 2.5\ \text{GB/s} / (0.28\text{–}0.34\ \text{GB/s}))$
= 10–12 %, and at $R$ = 62.5 MSa/s, which the 20 MHz bandwidth limit allows without folding the front end's noise
(Section 3.4, item 4), 53–58 %. For the same measurement time, a gap-free demodulator at the full rate therefore
lowers the noise floor by $10\log_{10}$ of the inverse share: 2.4–2.8 dB in the second case, and 9.2–10.0 dB in the
first, which applies when the noise is white up to the ADC's Nyquist frequency, since the rate divider does not
filter (Section 2.3, item 3). Short points gain more. A straight line through the two measured reads of Section 2.3
(80 MB in 236–283 ms, 775 kB in 8.6 ms) gives about 6 ms per read before the data. At $T$ = 1 ms a point then costs
about 1 + 0.8 + 6 + 0.4 + 0.2 = 8.4 ms on the stock path (fit, reading, the read's fixed cost, retune, settling), and
200 points about 1.7 s, against 0.24 s for the coherent analyser of Section 5.9. A multisine gains in the same way
once the demodulators sit in the FPGA: the time-shared back ends of the DDC plan's Section 6.8 demodulate many
frequencies of one input at once, and one such bank per channel gives the ratio at every tone without gaps (Figure
15).

![Figure 15](figures/flow/mn_3_6_d.png)

*Figure 15. A gap-free multisine analyser in an own image (Section 3.6): an own DDS plays a multisine from a longer table, the ADC capture of the maintainer's own image (mainline, as `Own_images_organisation_plan.md` calls it) delivers eight samples per 156.25 MHz clock, and a bank of demodulators on both channels, the time-shared back ends of the DDC plan's Section 6.8, sends I/Q per tone through the formatter and the DMA, so OOS forms the ratio at every tone without gaps. Its gain over Figure 14 lies in the demodulators, not in the DDS; the stepped version is Figure 73. Script: `scripts_archive/flow_main_a.py`.*

**The verdict.** The built-in generator is worth using whenever the scope has one. It is the only stimulus whose
frequency the analysis knows exactly, which is what long fits, averaged records and multisines need, and it costs no
gateware. Its −40 dBc harmonics and 40 dB S/N, Rigol's typical figures (Section 5.9), do not limit a ratio
measurement of a linear device, and its range, flat within 0.3 dB to 25 MHz and capped by OOS at 60 MHz (Sections 5.4
and 5.11), covers most uses of these scopes. Above it, or on the models without a generator, the external generator
over USB remains, with its frequency estimated. Direct access to the generator from own gateware adds little to this.
What own gateware adds to frequency-response measurements is gap-free demodulation in the FPGA, and that comes with
the lock-in image, whose point L3 already drives the generator's DDS at 71 % of the LUTs (lock-in plan Section 6).
The analyser is then a mode of that image rather than an image of its own. Until then, the software changes of
Section 3.4 matter more than any of this, and with the built-in generator they need no frequency estimate.

## 4. The demodulator that already sits in the stock FPGA

A hardware demodulator in the existing bitstream would give gapless, full-rate demodulation without writing any
gateware. The yottabyte specification gives this register map (all from static analysis, none verified on hardware; Figure 16):

| Register | Bits | Content |
|---|---|---|
| 0x151c | 3:0 | input channel (0-based) |
| 0x151c | 7:4 | output channel (0-based) |
| 0x151c | 8 | enable |
| 0x151c | 9 | restart pulse (write 1, then 0) |
| 0x1520 | | decimation count = integration length ("DeciNum") |
| 0x1524 | 0 | read latch (write 1, then 0) |
| 0x1528 | 27:16, 11:0 | input channel I and Q, signed 12-bit |
| 0x152c | 27:16, 11:0 | output channel I and Q, signed 12-bit |

The register map has no local-oscillator setting. The reference must therefore come from elsewhere in the FPGA,
most likely the generator's DDS. The yottabyte developer's unit is a DHO804 without the generator, so the
specification marks the feature as blocked until a hardware modification ("mod C") fits the generator section.

![Figure 16](figures/flow/mn_4_a.png)

*Figure 16. The stock FPGA's I/Q unit (Section 4), all from static analysis: 0x151c selects the input and output channels and holds the enable and restart bits, 0x1520 sets the integration length, 0x1524 latches the result, and 0x1528 and 0x152c return I and Q as signed 12-bit words, which the stock code polls at about 1 kHz. The register map has no local-oscillator setting, so the reference is most likely the generator's DDS, which OOS caps at 60 MHz for sines. Nobody has tested it under OOS yet; it is the cheapest route to FPGA-side demodulation, with its limits set by the 12-bit result and two channels (Sections 4.1 and 5.2). Script: `scripts_archive/flow_main_a.py`.*

It is worth testing whether the unit also works without the generator hardware. The DDS lives in the FPGA, not on
the generator board. The DHO800 and DHO900 use the identical FPGA file (ebastler, hacking thread msg5321435), so the
DDS and the I/Q unit are present on units without a generator too. If the DDS runs regardless, then
an external reference on the "input" channel makes the unit usable as a lock-in with external reference (Figure 17). Let the
external frequency be $f_x$ and the DDS frequency $f_d$, with $\Delta = f_x - f_d$. Boxcar integration over a window
$[t_0, t_0 + T]$ then gives each channel $j$ the complex result

$$
Z_j = A_j e^{i\phi_j} \cdot e^{i 2\pi \Delta t_0} \, e^{i\pi\Delta T} \, \frac{\sin(\pi \Delta T)}{\pi \Delta T}, \tag{5}
$$

with $A_j$ and $\phi_j$ the amplitude and phase of channel $j$ at $f_x$. All factors after the first are the same
for both channels, so the ratio

$$
\frac{Z_\text{out}}{Z_\text{in}} = \frac{A_\text{out}}{A_\text{in}} e^{i(\phi_\text{out} - \phi_\text{in})} \tag{6}
$$

is exact as long as $|\Delta| T \lesssim 0.5$, which keeps the common sinc factor away from its zero. The DDS needs to
be tuned only to within about $1/(2T)$ of the reference; a slow software loop on the measured rotation of
$Z_\text{in}$ would do that. A test on any unit under OOS:

1. Program the DDS registers for, say, 1.000000 MHz with the generator output off or absent.
2. Feed one external 1 MHz sine to CH1 and CH2. Enable the unit with input = CH1 and output = CH2, and read
   0x1528/0x152c repeatedly.
3. If the I/Q vectors rotate at the frequency offset and their ratio is constant, the unit works against the DDS.
   Then vary 0x1520 and record how the reading noise depends on it. That reveals whether it integrates at the full
   ADC rate and what its scaling is.

![Figure 17](figures/flow/mn_4_b.png)

*Figure 17. The I/Q unit with an external reference on CH1 and the signal on CH2, with the DDS programmed to $f_d$ and the generator output off or absent (Section 4). Both readings carry the same factor of Eq. (5), so their ratio (Eq. 6) is exact while $|\Delta| T \lesssim 0.5$, and a slow software loop on the rotation of $Z_\text{in}$ keeps the DDS within about $1/(2T)$ of the reference. It is untested; the note finds it worth testing, since the DHO800 and DHO900 use the identical FPGA file. Script: `scripts_archive/flow_main_a.py`.*

Its limits are the 12-bit result, the register-polled readout (the stock code polls at about 1 kHz), two channels,
and a frequency range bounded by the DDS: OOS caps the generator at 60 MHz for sines.

### 4.1 The integration length is not the limit; the 12-bit result may be

The unit does not work on the acquisition memory. It integrates the live sample stream over a window set by 0x1520,
so the record length plays no part. A short window does not make it useless either. The reference is the
phase-continuous DDS, so the I/Q readings of consecutive windows are coherent and can be averaged in software (Figure 18). $n$
windows of length $T_w$ give, by Eq. (3),

$$
\sigma^2 = \frac{S_n}{n T_w}, \tag{7}
$$

the same as one window of length $nT_w$. The only loss is the dead time between windows: latch, two register reads
and the restart pulse. OOS currently pauses 60–70 µs after each register write (yottabyte `docs/hardware/fpga.md`),
so the four writes of one cycle cost about 0.25–0.3 ms. That leaves a duty cycle of about 70 % at 1 ms windows and
about 97 % at 10 ms windows, if the window can be set to end just before the latch. That is better than the software
route of Section 5.1 at high reference frequencies.

![Figure 18](figures/flow/mn_4_1_a.png)

*Figure 18. Chaining the I/Q unit's windows (Section 4.1): the phase-continuous DDS makes the readings of consecutive windows coherent, so $n$ windows of length $T_w$ give the noise of one window of length $nT_w$ (Eq. 7). The dead time of each cycle, a latch, two register reads and a restart pulse, costs 0.25–0.3 ms at today's 60–70 µs per register write, which leaves a duty cycle of about 70 % at 1 ms windows and about 97 % at 10 ms if the window can end just before the latch, better than the software route of Section 5.1 at high reference frequencies. Script: `scripts_archive/flow_main_a.py`.*

What can make the unit unusable as a lock-in is the 12-bit result. Assume the reading is the mean over $M$ samples,
scaled to ADC codes. Then its noise is $\sigma_r = \sigma_n\sqrt{2/M}$ codes, where $\sigma_n$ is the rms noise per
sample in codes (Eq. 3 with $N = M$). Averaging readings removes quantization only if the noise dithers the output
step $q$, roughly $\sigma_r \gtrsim q/2$. With $q = 1$ code that requires

$$
M \lesssim \frac{8\sigma_n^2}{q^2} = 8\sigma_n^2, \tag{8}
$$

i.e. a few tens of samples for $\sigma_n$ of a few codes. That is a few tens of nanoseconds at 1.25 GSa/s. Any useful
window gives readings that are effectively noise-free and quantized. Averaging them returns the same quantized value,
so the floor stays at about one code of the 2047-code half scale, i.e. $20\log_{10}(2047) \approx 66$ dB below the
ADC's full scale. The large signals at the input (background, interference, the noise itself) set that full scale.
A component more than about 66 dB below it reads as zero, however long the integration. The processing gain the FPGA
could provide, $10\log_{10}(M/2) \approx 58$ dB for 1 ms at 1.25 GSa/s, is thrown away at the output word.
Commercial lock-ins offer a dynamic reserve above 100 dB.

Under that assumption the unit is still useful for a frequency-response measurement in which both channels are
autoranged to a large fraction of full scale. At half scale (about 1024 codes) a reading resolves the amplitude to
about 0.1 % and the phase to about $1/1024$ rad $\approx 0.06°$. As a weak-signal lock-in it would be poor.

The assumption is the open point. If the hardware instead outputs the accumulated sum shifted by a fixed amount, the
result scales with $M$. Then 0x1520 also works as a gain control, and the floor can be moved down. The test
of Section 4, step 3, distinguishes the two cases: double 0x1520 and see whether the reading doubles (a sum) or
stays the same (a mean). Also check whether the reading noise exceeds one code.

## 5. Three routes to a lock-in

### 5.1 A software lock-in on transferred records, with the stock FPGA

This route works today with OOS as the platform. The scope records signal and reference on two channels. The RK3399
demodulates each record (Eq. 2 with a numerically controlled oscillator; Figure 19), and $X$, $Y$, $R$ and $\theta$ are filtered
over records. The reference phase comes from one of three sources. It can come from a reference channel, demodulated
in the same record, as in the Bode ratio of Eq. (6). It can come from the internal generator on S models: the DDS is
clocked from the same PLL as the ADC, so its frequency is an exact rational multiple of the sample clock, and a
trigger on the generator fixes its phase (Figure 20). Or it can come from the trigger timestamps of segmented memory,
which count in 0.8 ns steps and are verified on the yottabyte unit (Section 2.3, item 7). They place every short
segment on one time axis, so that its phase follows from its time stamp and short segments can be stitched
phase-continuously (Figure 21). One step of 0.8 ns is $360° \times 1\ \text{MHz} \times 0.8\ \text{ns} = 0.29°$ of
a 1 MHz reference.

Whichever source is used, the trigger channel must move far enough within the record for OOS to keep it. OOS checks
each hardware frame in software for its trigger edge near the trigger point, as a guard against frames joined with
old memory, and leaves out every frame whose trace does not leave the band around the level. On a DHO924S with OOS
0.2.3, a 50 Hz sine of 150 mVpp at 200 mV/div in Normal mode gave 0 records a second at 1 k points from 200 µs/div
down, at 10 k from 100 µs/div, at 100 k from 500 µs/div and at 1 M from 1 ms/div, while the hardware still delivered
50 frames a second; one time base slower, all 50 were drawn (EEVblog, msg6418795, 4 December; issue #833). The forum
reply puts the threshold at a fifth of a division of travel; the issue's host replay found the dropped records short
of the 40 mV below zero the software check required. On a DHO804 the same test under 0.2.3 froze only at 1 M points
and 1 ms/div and at 10 M points and 20 µs/div, where about 34 triggers a second were acquired and every one was
dropped. Under `main` of 4 December (`1247b85e`), which adds the slow-slope rule of #662, every one of the five settings
delivered records, but many were still left out: at 1 M points and 1 ms/div 60 of 130 frames were used in 4 s (66
filtered by the trigger check), and at 10 M points and 20 µs/div 36 of 126 (91 filtered). A square wave at 10 M points
and 20 µs/div also lost about half of its frames to the same filter (63 of 126), so the filter count alone does not
show how many losses the slow edge causes; the comparison also spans several changes besides #662. The issue was
closed on that result. A slow or small reference therefore
still costs records, and needs a V/div that makes it fill the screen, or a time base long enough to contain its edge.
For a lock-in the safe choice is a large, fast-edged reference, such as the generator's square wave, on the trigger
channel, with the frame counters of `:SYSTem:PIPeline:COUNt?` read alongside to see what was left out.

![Figure 19](figures/flow/mn_5_1_a.png)

*Figure 19. The software lock-in on transferred records, with the stock FPGA and the reference on a second channel (Section 5.1): records of $N$ points at rate $R$ come over PCIe at $\Gamma \approx 300$ MB/s, and the RK3399 demodulates each one with an NCO (Eq. 2), forms the ratio of the channels (Eq. 6) and averages $X$, $Y$, $R$ and $\theta$ over records. Dead time and the non-filtering divider set the time efficiency of Eqs. (9)–(11): $\eta_\text{max} = 0.65$ for $B$ = 20 MHz and $\eta = 0.11$ for $B$ = 250 MHz (Figure 22), with a result every 0.1 s or more. It works today, as a measurement lock-in, not a feedback lock-in. Script: `scripts_archive/flow_main_a.py`.*

![Figure 20](figures/flow/mn_5_1_b.png)

*Figure 20. The software lock-in of Section 5.1 with the reference from the internal generator of an S model: the DDS is clocked from the same PLL as the ADC, so its frequency is an exact rational multiple of the sample clock, and a trigger on the generator fixes its phase, which gives the NCO in software both. The note lists it as one of three sources of the reference phase. Script: `scripts_archive/flow_main_a.py`.*

![Figure 21](figures/flow/mn_5_1_c.png)

*Figure 21. The software lock-in of Section 5.1 with its phase carried across records by the trigger time stamps of segmented memory, which count in 0.8 ns steps and are verified on the yottabyte unit (Section 2.3, item 7), so that short segments can be stitched phase-continuously. Script: `scripts_archive/flow_main_a.py`.*

Dead time costs signal-to-noise. Let $N$ be the points per channel, $R$ the sample rate per channel, $n_\text{ch}$ the
number of channels and $\Gamma$ the PCIe read rate in bytes per second, at 2 bytes per sample. Neglecting the
millisecond arm overhead against records of 0.1 s and longer, the duty cycle is

$$
d = \frac{T_\text{rec}}{T_\text{rec} + T_\text{read}}, \quad T_\text{rec} = \frac{N}{R}, \quad
T_\text{read} = \frac{2 n_\text{ch} N}{\Gamma} \quad\Rightarrow\quad d = \frac{1}{1 + 2 n_\text{ch} R / \Gamma}. \tag{9}
$$

Below $R = 2B$, where $B$ is the analog noise bandwidth, the non-filtering divider folds white noise into the kept
band and raises its density by $2B/R$:

$$
S_\text{eff} = S_n \max\!\left(1, \frac{2B}{R}\right). \tag{10}
$$

By Eq. (3) the variance of the estimate scales as $S_\text{eff}/(d\,t)$ for a total measurement time $t$. The time
efficiency against an ideal continuous, alias-free demodulator is therefore

$$
\eta = d \cdot \min\!\left(1, \frac{R}{2B}\right), \qquad
\eta_\text{max} = \eta(R = 2B) = \frac{1}{1 + 4 n_\text{ch} B/\Gamma}. \tag{11}
$$

The inputs are $\Gamma = 300$ MB/s (the measured 280–340 MB/s of Section 2.3) and $n_\text{ch} = 2$. With the
20 MHz bandwidth limit on, $B = 20$ MHz and

$$
\eta_\text{max} = \frac{1}{1 + 4 \cdot 2 \cdot 2\times10^{7} / 3\times10^{8}} = \frac{1}{1.533} = 0.65 .
$$

For reference frequencies that need the full bandwidth, take $B = 250$ MHz, the rated bandwidth of the top model, as
the condition. The best legal rate in two-channel mode is then 625 MSa/s, where nothing folds:

$$
\eta = d = \frac{1}{1 + 2 \cdot 2 \cdot 6.25\times10^{8} / 3\times10^{8}} = \frac{1}{9.33} = 0.11 .
$$

The noise bandwidth of a particular model with its licensed bandwidth has not been measured. The two values of $B$
are conditions, not measured properties.

**A measured duty cycle.** Since release 0.2.3, OOS shows $d$ itself while it runs, next to the waveforms a second, as
the share of the time the records cover: waveforms a second times the length of one record (OOS wiki, "Waveforms a
second"). On a DHO924S with two channels in XY, the release notes give $r$ = 12.1, 23.1 and 44 records a second,
covering $d$ = 97, 92 and 70 % at 5, 2 and 1 ms/div. Each record then lasts $d/r$ = 80, 40 and 16 ms, and leaves a dead
time of $(1-d)/r \approx$ 2.5, 3.5 and 6.8 ms. These lengths are those of $N = 10^{5}$ points at 1.25, 2.5 and
6.25 MSa/s, and the wiki's own example, 100 kpts at 2 ms/div, confirms the 40 ms. Eq. (9) charges such a record only
its read, $T_\text{read} = 2 \cdot 2 \cdot 10^{5}\ \text{B} / 3\times10^{8}\ \text{B/s} = 1.3$ ms, and would give
$d$ = 98, 97 and 92 %. The rest is the overhead that Eq. (9) neglects: stopping, a fixed cost per read, arming and the
pre-trigger fill. fumingcaps puts the read at about 7 ns per sample, which is the 280–340 MB/s of Section 2.3, plus
roughly 0.7 ms per batch (OOS thread msg6413921). Against records of 0.1 s and longer, these few milliseconds cost a
few per cent of $d$, as Eq. (9) assumes. At fast time bases they dominate, and the share falls to a few per cent at
1 µs/div. Release 0.2.2 covered about 70 % at 5 ms/div, because it waited for a second record and armed the next one
only after the last was prepared for the screen (msg6414075).

**Coverage is not efficiency.** The high shares come from slow time bases, where the stock divider keeps one sample in
$N$ and drops the rest without averaging them (Section 2.3, item 3). The ADC still samples at 1.25 GSa/s, but the
record holds only $R$ = 1.25, 2.5 and 6.25 MSa/s, and the noise above $R/2$ folds into the band. By Eq. (10) the noise
density then rises by $2B/R$ = 32, 16 and 6.4, i.e. 15, 12 and 8 dB, with the 20 MHz limit on, and by 400, 200 and 80,
i.e. 26, 23 and 19 dB, at the full 250 MHz. With the measured $d$, Eq. (11) gives $\eta = d\,R/2B$ =
$0.97 \times 1.25/40 = 3.0$ %, $0.92 \times 2.5/40 = 5.8$ % and $0.70 \times 6.25/40 = 10.9$ % with the 20 MHz
limit, and 0.24, 0.46 and 0.88 % at 250 MHz (Figure 22). The share and the efficiency thus move in opposite
directions: of the three settings, 1 ms/div has the lowest share and the highest efficiency. A measurement at
5 ms/div needs $1/0.030 = 33$ times the time of an ideal continuous demodulator for the same noise, against
$1/0.65 = 1.5$ times at the optimum of Eq. (11). That optimum keeps $R$ at $2B$, i.e. 40 MSa/s with the 20 MHz limit,
with records of 0.1 s or more, i.e. 4 M points per channel, so that the few milliseconds per record measured above
stay small. A record of 100 kpts would last only 2.5 ms at that rate, and the 2.5–6.8 ms of dead time measured with
the same record length would bring $d$ down to 0.27–0.5. Only an integrating front end removes the trade-off: the
high-resolution mode of Section 5.14, or a DDC, adds all $N$ samples instead of keeping one, which removes the folding
and makes $\eta = d$ for white noise.

![Figure 22](figures/cpu_lockin_efficiency.png)

*Figure 22. Time efficiency $\eta$ of a lock-in that demodulates transferred two-channel records on the RK3399, against
an ideal continuous FPGA demodulator (Eqs. 9–11, $\Gamma = 300$ MB/s, $n_\text{ch} = 2$). The rising branch is noise
folding by the non-filtering divider, and the falling branch is transfer dead time. Open circles: the share of the
time covered, $d$, that OOS 0.2.3 measures at 5, 2 and 1 ms/div (DHO924S, XY, two channels); filled circles: the
efficiency $\eta = d\,R/2B$ that follows from it with the 20 MHz limit on. The settings with the highest share have the
lowest efficiency (Section 5.1). Script: `scripts_archive/plot_cpu_lockin_efficiency.py`.*

So for references up to about 10 MHz, the software route reaches about two thirds of the time efficiency of an
ideal instrument (Figure 22). That is a 1.5-fold longer measurement for the same noise. At 50–100 MHz references it needs about
nine times longer. The processor keeps up: the decode of a 4 MB batch (2 Msamples) to floating point took 0.15 ms on
an arm64 development host, which the OOS authors estimate at about four times slower on the A72
(yottabyte `docs/fork/perf-plan.md`). Demodulation costs about as much as decoding, so the demodulator handles more
than $10^9$ samples/s against an average inflow of $\Gamma/2 = 1.5 \times 10^8$ samples/s.

What this route cannot give is low latency. Results come once per record plus read, i.e. 0.1 s or more, so it is a
measurement lock-in, not a feedback lock-in for locking a laser or a cavity.

In OOS this would be an analyser page like the Bode or spectrum pages (`docs/analyser-modules.md`): fixed frequency,
repeated records, exponential or boxcar averaging of $X$ and $Y$ over records, and output through SCPI and the web
remote.

### 5.2 The stock I/Q unit

This route is described in Section 4. It costs a register-level driver and a test. It gives nearly gapless
demodulation in the FPGA if the unit integrates at the full rate. The window length is not the limit, because
readings can be chained (Section 4.1). The decisive unknown is the scaling of the 12-bit result. If it is a mean in
ADC codes, the dynamic reserve stops at about 66 dB, which suits a frequency-response measurement with autoranged
inputs but not a weak-signal lock-in.

### 5.3 Own gateware with a real DDC

This is the only route to 100 % duty cycle at the full 1.25 GSa/s, to long time constants at high reference
frequencies, and to analog feedback outputs through the generator DAC on S models (Figure 23).

What is favourable:

- **The bitstream is open to inspection and replacement.** It is a plain full bitstream: not encrypted, not
  compressed, CRC on, 8684 frames of 101 words (dekajoule `docs/protocols/fpga-image.md`, section 4).
- **An own image can be started without a power cycle.** The Zynq's boot monitor (on the processing system, reached
  by the RK3399 over SPI) knows only `BOOT <address>` and `PROG <address> <size>`. A custom `BOOT.bin` written once to
  a flash slot can be started with `BOOT`, and another `BOOT` returns to the stock image; a power cycle returns to the
  golden image. The flash has 4 MiB slots: 0x000000 golden, 0x400000 stock, 0x800000 a factory self-test image. A
  badly framed `PROG` with size 0x1000000 erases the whole chip, golden image included (`fpga-image.md`, sections 1
  and 2). **JTAG works:** the OOS maintainer loads test images over JTAG into the FPGA only, which needs no flash
  write at all (OOS thread msg6412633, 2026-11-25). How a switch works, what it costs and what OOS allows follows at
  the end of this subsection.
- **It has been done in part.** The maintainer's test images on a DHO924S (msg6412633 and msg6413267; Figure 24)
  report the following:
  - all 28 ADC lanes captured and aligned, with the ADC's test patterns error-free, and the ADC configured from the
    image itself;
  - two channels decoded in hardware with a per-core offset correction, which reduces the spread of the cores' means
    from about 20 codes to about 1.3;
  - a PCIe stream of up to 575 MiB/s on the stock Gen2 ×2 link, and 752 MiB/s on Gen2 ×4, using the two lanes the
    board wires but the stock image leaves unused. They see the limit on the RK3399's side from there;
  - writes at the full ADC rate of 2.5 GB/s into the 512 MiB of DRAM that the DHO900 carries beside the acquisition
    chip and the stock image does not use, the two extra chips of Section 6.1, with a 64 MiB capture of a test
    pattern coming back bit-exact;
  - a first edge trigger with a ring buffer in that memory, and triggered frames that OOS reads over PCIe, shown as a
    first live picture in a local test build of OOS.

  Still open are the ADC's start-up synchronisation and the integration into OOS beyond that local build. The post of
  25 November reports a lane alignment that changes from one power cycle to the next (msg6412633); the post of 26
  November reports all lanes aligned without saying whether that holds across power cycles (msg6413267; Section 6.3).
  None of it is public, and so far it runs only on the maintainer's bench.
- **The resources suffice.** The FPGA receives several samples per clock: at 1.25 GSa/s the eight ADC cores deliver
  8 samples per 156.25 MHz clock. The stock FIR's polyphase layout has 4 branches (yottabyte `02-hires-fir.md`,
  section 1.3), so it either runs at twice that clock, 312.5 MHz, or sees at most half the full rate, for example
  behind the decimator; which of the two holds is not known. A DDC at 1.25 GSa/s therefore needs a polyphase NCO and
  mixer. The mixer multiplies a
  real sample by a complex local oscillator, i.e. two real products per sample. At 8 samples per 156.25 MHz clock
  that is $2 \times 8 = 16$ DSP48E1 slices. The same 16 serve four channels at 312.5 MSa/s each, because the total
  is still 8 samples per clock. The first decimation stage is an adder tree, and the later CIC and compensation FIR
  stages run at a low rate. That is a small part of the 160 DSP slices. After decimation, $4$ channels of complex
  32-bit samples at 1 MSa/s are only 32 MB/s over PCIe.
- **Free tools.** The free Vivado ML Standard Edition supports the XC7Z015 (AMD UG973, 2024.2, Table 1), on x86-64
  hosts only (Section 5.6); the same guide warns that "some devices might have bitstream generation under license
  control", so the first build for the part settles that. The XDMA core, the DMA/Bridge Subsystem for PCI Express,
  comes "at no additional cost with the AMD Vivado Design Suite under the terms of the End User License" (PG195 v4.2,
  "Licensing and Ordering"), and AMD's product page lists Zynq 7000 among its devices.
- **OOS already handles everything on the processor side.** It programs the PLL, the four front ends and the
  generator relays over GPIO from the RK3399. It documents the ADC set-up words that the FPGA sends to the ADC, and
  the lane eye scan (`docs/protocols/adc-spu-init.md`, `pll.md`, `afe-spi.md`).

![Figure 23](figures/flow/mn_5_3_a.png)

*Figure 23. Own gateware with a real DDC (Section 5.3): the 28 lanes deserialised with IDELAY and ISERDES at 536–625 Mb/s each, by the unknown lane format, a polyphase NCO and mixer of 16 DSP48E1 slices at 8 samples per 156.25 MHz clock, an adder tree as the first decimation, CIC and compensation FIR at a low rate, and four channels of complex 32-bit samples at 1 MSa/s, 32 MB/s over PCIe, with the generator DAC as an optional analog feedback output. It is the only route to 100 % duty cycle at the full 1.25 GSa/s, and the resources suffice (Section 5.8); the hard parts are the undocumented pinout and the unknown ADC lane protocol. Script: `scripts_archive/flow_main_a.py`.*

![Figure 24](figures/flow/mn_5_3_b.png)

*Figure 24. The maintainer's experimental test images on a DHO924S, loaded over JTAG into the FPGA only (Sections 5.3 and 6.3): all 28 ADC lanes captured and aligned, error-free on the ADC's test patterns, with the ADC configured from the image; two channels decoded with a per-core offset correction that brings the spread of the cores' means from about 20 to about 1.3 codes; writes at 2.5 GB/s into the 512 MiB of the DHO900's two extra DRAM chips, which the stock image does not use; a first edge trigger with a ring buffer, and triggered frames that OOS reads over PCIe, shown as a first live picture in a local test build of OOS; and PCIe streams of 575 MiB/s on two lanes and 752 MiB/s on four. Still open are whether the lane alignment holds from one power cycle to the next and the integration into OOS beyond that local build; the images are experiments that run only on the maintainer's bench and are not public. These 512 MiB sit on the Zynq processing system's DDR interface, apart from the acquisition chip (Section 6.1). Script: `scripts_archive/flow_main_a.py`.*

What is hard:

- **The FPGA pinout is undocumented.** It covers which balls carry the 28 ADC lanes and their clock, the ADC's SPI,
  PCIe reset, the generator DAC, the LA comparators and the trigger outputs, with their I/O standards. An unencrypted
  bitstream contains this information in its I/O configuration (Figure 25). Reading it requires a bitstream database for the
  XC7Z015 of the Project X-Ray kind. Neither the openXC7 nor the F4PGA database covers the part, and producing one
  means running Project X-Ray's fuzzers with Vivado (Section 5.6). Tracing a BGA board by hand is not realistic.
- **The ADC lane protocol is unknown.** There is no datasheet for the RT8847IQ: bit order, framing, which lane
  carries which core, and the training patterns all have to be worked out. The set-up words OOS documents help. An
  integrated logic analyzer in your own design, after the stock initialisation (Figure 26), is the realistic way to find the
  rest.
- **Clocking and deserialising** the 28 LVDS lanes with IDELAY and ISERDES calibration per lane (`adc-spu-init.md`).
  The samples carry $1.25\ \text{GSa/s} \times 12\ \text{bit} = 15$ Gb/s. Spread over all 28 lanes that is
  $15\ \text{Gb/s}/28 = 536$ Mb/s each; at 625 Mb/s, four bits per 156.25 MHz clock, the samples fill 24 lanes and
  leave four for framing or extra bits. Which of the two holds is part of the lane protocol that has to be worked out.
  That is standard work for an FPGA engineer, but it is work.
- **Project rules and law.** dekajoule/oos would not take anything derived from the vendor bitstream (ADR 0030).
  Bitstream analysis is reverse engineering of vendor data, and whether that is permissible depends on jurisdiction.
- **While the custom image runs, the normal scope functions are gone.** Switching back, or to another image, takes
  about 5–15 s and a full restart of the acquisition (below).

![Figure 25](figures/flow/mn_5_3_j.png)

*Figure 25. Five ways to the XC7Z015's pin map, with the note's verdicts (Sections 5.3, 5.6, 6.2 and 6.3): (a) reading the unencrypted stock bitstream with a Project X-Ray-type database, which does not exist for this part; (b) tracing the BGA board by hand, which is not realistic; (c) the yottabyte fork's private netlist, whose pin map is withheld (task 0071); (d) the maintainer's own test images, which solved the ADC interface for one unit by a route the post does not give; and (e) matching the Zynq's I/O banks to the board layout, which gives the bank level only. Script: `scripts_archive/flow_main_a.py`.*

![Figure 26](figures/flow/mn_5_3_k.png)

*Figure 26. Finding the ADC lane protocol (Section 5.3): with no data sheet for the RT8847IQ, bit order, framing, the mapping of lanes to cores and the training patterns have to be worked out, and an integrated logic analyzer in an own design, after the stock initialisation, is the realistic way; LiteScope would take the place of Vivado's integrated logic analyzer in the open flow (Section 5.6). The note does not say how the stock initialisation would survive the switch to an own image, after which the cold boot runs again. Script: `scripts_archive/flow_main_a.py`.*

**Loading an own image while the scope runs.** Whether images can be swapped without a reboot decides how practical
separate images are, for example a scope image, a lock-in image and a spectrum-analyser image (Section 5.8). The FPGA
can be restarted without restarting the scope, but the switch is never seamless (Figure 27). The sources are dekajoule
`docs/protocols/fpga-boot.md` and `fpga-image.md`, `hal/src/dho/boot/`, `fpgad/src/dho/bringup.rs` and kernel patch
0007, read at `main` `81158008`, and `docs/mho.md` on the branch `mho/preview` at `7358cc74`.
- *What `BOOT` does.* It writes the slot address to the Zynq's multiboot register and soft-resets the Zynq's whole
  processing system. The boot ROM and the first-stage loader then run again, load that slot's bitstream into the
  fabric through the configuration port, and start that slot's monitor (`fpga-image.md`, section 2.3). No command
  loads a bitstream from RAM (section 2.2).
- *What the RK3399 must do around it.* The PCIe endpoint sits in the fabric, so every `BOOT` takes the link down.
  Reconfiguring the FPGA behind a bound endpoint can lock up the RK3399, because a configuration read behind a dead
  link never completes (`fpga-boot.md`, and the description of kernel patch 0007). The order is therefore:
  1. unmap the register window;
  2. unload `xdma` and the PCIe host driver;
  3. send `BOOT` and wait, 3 s under OOS and 10 s under the stock system;
  4. load the host driver again, with retries, because the RK3399's host cannot retrain after a failed attempt
     without a reload;
  5. load `xdma` and check the version register 0x4000.
- *Verified under OOS.* OOS runs exactly this sequence when the first `BOOT` after power-on is lost
  (`up_with_boot_retries` in `hal/src/dho/boot/io.rs`). On 8 November 2026 four cold starts of a DHO924S went through
  it, at about 4 s extra each. A warm restart of the RK3399 leaves the FPGA running. The stock system switches the same
  way in `reload_fpga.sh` and in its factory DDR calibration, which flashes `BOOT_SelfTest.bin` into slot 0x800000,
  boots it and later returns to 0x400000.
- *After every switch the fabric has lost its state,* so the cold boot runs again: the LMX2582 sample clock, the front
  ends, the eye scan of the 28 ADC lanes and the ADC trims. From the waits above plus the cold boot, a switch costs
  roughly 5–15 s by my estimate.
- *What OOS allows.* Its library starts only slots 0x000000 and 0x400000 (`FPGA_SLOTS` in `hal/src/dho/boot/regs.rs`).
  Slot 0x800000 is left out on purpose, and no code path sends `PROG`. The command-line tool
  `oos-hw fpga-boot <address>` (`tools/hw/oos-hw.c`) takes any address, so another slot can be started by hand. The
  yottabyte fork reserves slot 0x800000 for a future OOS bitstream, behind an opt-in that the owner approves (its
  ADR 0011).

![Figure 27](figures/flow/mn_5_3_c.png)

*Figure 27. Switching FPGA images while the scope runs (Section 5.3): the RK3399 unmaps the register window, unloads `xdma` and the PCIe host driver and sends `BOOT` with a slot address to the Zynq's boot monitor, whose boot ROM and FSBL load that slot's bitstream from the 4 MiB flash slots; after waiting 3 s under OOS (10 s under the stock system) it reloads the drivers, checks register 0x4000 and runs the cold boot again. OOS has run this sequence on four cold starts of a DHO924S at about 4 s extra each; the note estimates 5–15 s per switch and calls the switch never seamless. A badly framed `PROG` with size 0x1000000 erases the whole chip, golden image included. Script: `scripts_archive/flow_main_a.py`.*

Three ways lead to an own image on a DHO:
1. *JTAG,* volatile and without any flash write, as the maintainer uses it (Section 6.3; Figure 28). The PCIe drivers have to be
   unloaded and reloaded here as well; the post does not say how they handled it.
2. *One flash write of an own boot image* into a spare slot (Figure 29). Its monitor keeps the `BOOT` frame and adds a
   load-from-RAM command. Bitstreams then arrive over SPI, later over PCIe, and go into the fabric without further
   flash writes, and a power cycle returns to the golden image (`fpga-image.md`, sections 1 and 6). Over SPI at 10 MHz,
   about 1.2 MB/s, a full bitstream of 3.5 MB takes $t = 3.5\ \text{MB}/(1.2\ \text{MB/s}) \approx 3$ s. There are two
   caveats. No slot is known to be free, since 0x800000 holds the factory self-test image. And the Zynq-side DDR that
   such a monitor would load bitstreams from is the pair of extra chips that only the DHO900 carries (Section 6.1);
   on a DHO800 the monitor has to feed the bitstream in pieces through on-chip memory.
3. *Partial reconfiguration,* with PCIe, DMA and ADC capture in a fixed region and only the processing swapped (Figure 30). It is
   the only way to change functions without dropping the link or repeating the cold boot. It needs an own image
   first, and nobody has tried it on these scopes.

![Figure 28](figures/flow/mn_5_3_d.png)

*Figure 28. Own image route 1 (Section 5.3): JTAG loads a test image into the FPGA fabric only, volatile and without any flash write, as the maintainer does (Section 6.3). The PCIe drivers have to be unloaded and reloaded here as well; how the maintainer handled that is not stated. Script: `scripts_archive/flow_main_a.py`.*

![Figure 29](figures/flow/mn_5_3_e.png)

*Figure 29. Own image route 2 (Section 5.3): one flash write of an own boot image into a spare slot, whose monitor keeps the `BOOT` frame and adds a load-from-RAM command, so that bitstreams arrive over SPI, later over PCIe, without further flash writes; a 3.5 MB bitstream takes about 3 s over SPI at 10 MHz, about 1.2 MB/s, and a power cycle returns to the golden image. No slot is known to be free, and on a DHO800, which lacks the Zynq-side DDR that the DHO900's two extra chips provide, the monitor has to feed the bitstream in pieces through on-chip memory. Script: `scripts_archive/flow_main_a.py`.*

![Figure 30](figures/flow/mn_5_3_f.png)

*Figure 30. Own image route 3 (Section 5.3): partial reconfiguration, with PCIe, DMA and ADC capture in a fixed region and only the processing swapped. It is the only way to change functions without dropping the link or repeating the cold boot; it needs an own image first, and nobody has tried it on these scopes. Script: `scripts_archive/flow_main_a.py`.*

**On the MHO900 the RK3399 loads the FPGA itself,** at every start (`docs/mho.md`; Figure 31). It reads `sparrow3_K160T.bit` or
`sparrow3_RT688.bit` from `/rigol/FPGA` and streams it in slave-serial mode over `/dev/spidev5.0` at 25 MHz, with
PROGRAM_B, INIT_B and DONE on GPIO lines. On an MHO98 the FPGA raised DONE after 3.0 s and PCIe trained on four lanes
(verified, GitHub issue #4). An own image is then only another file, with the same driver unload and reload around
it, and a power cycle brings back the stock file. The obstacle is the toolchain on the FMK230T boards (Section 7.2).
The DHO1000 fork also loads its bitstream from the host over SPI (`docs/protocols/dho1000.md` on `Mandarancio/oos`,
branch `dho1000`).

![Figure 31](figures/flow/mn_5_3_g.png)

*Figure 31. On the MHO900 the RK3399 loads the FPGA itself at every start (Section 5.3): it reads the unit's image file from `/rigol/FPGA`, chosen by the hardware code, and streams it in slave-serial mode over SPI at 25 MHz, with PROGRAM_B, INIT_B and DONE on GPIO lines; on an MHO98 DONE rose after 3.0 s and PCIe trained on four lanes. An own image is only another file, and a power cycle brings back the stock one; the obstacle is the toolchain of the FMK230T boards (Section 7.2). Script: `scripts_archive/flow_main_a.py`.*

**For separate images,** in the way the DHO1000/4000 keep a separate Bode image (Section 6.2), this means an outage
of about 5–15 s per switch on all three scopes. On a DHO it also needs JTAG or one flash write; on an MHO900 it needs
nothing but the file. Modes that share one image switch with a register write instead; which ones fit together is
worked out in Section 5.8.

### 5.4 The built-in generator as an output path

A lock-in becomes far more useful with an analog output, either for $X$ and $Y$ or as a servo signal. The generator
of the S models is the only analog output the scope has. This section asks what can be streamed out through it.
The source is dekajoule `docs/protocols/afg.md`, of which sections 9 and 14 are verified on a DHO924S.

**How the generator is driven.** The generator is a DDS inside the FPGA (Figure 32). The RK3399 reaches it only through 32-bit
register writes on BAR1, offsets 0x3000–0x3ffc, in three banks opened and closed by select registers at 0x3ff0
(DDS), 0x3ff4 (modulation) and 0x3ff8 (amplitude and offset).
- The carrier table is one RAM of 8192 signed 16-bit samples, filled through a single auto-incrementing data port
  (0x3038), one register write per sample.
- The modulation table is a 4096-entry RAM for AM, FM and PM.
- The frequency is a phase increment at the 156.25 MHz DDS clock, with $2^{52}$ to one table cycle, so one step is
  $156.25\ \text{MHz}/2^{52} = 3.5\times10^{-8}$ Hz. The register is 56 bits wide and is written in four pieces of
  16, 16, 16 and 8 bits, low bits first (registers 0x3048–0x3054; `afg.md`, sections 2.2 and 2.3). There is also a
  16-bit start phase.
- Amplitude and offset are two 16-bit control-DAC words.
- The FPGA plays the table into the AD9744 DAC. Relays, attenuators and the output-stage supply are switched from
  RK3399 GPIOs.
- The DAC runs at 156.25 MSa/s, so a square's edges fall at different phases of its clock unless the frequency divides
  156.25 MHz. rdtsc saw two edge shapes at 100 kHz (10–90 % rise 9.9 and 12.8 ns through a 1× probe), one at
  125 kHz and four at 200 kHz, the same on 0.1.14 (msg6413403). That fits the period in DAC samples:
  $156.25\ \text{MHz}/100\ \text{kHz} = 1562.5$ alternates between two phases, 1250 at 125 kHz keeps one, and 781.25
  at 200 kHz cycles through four. A clean, repeatable edge from the generator needs such a whole-number ratio.

There is no DMA, no FIFO, no marker or sync output, and no burst or sweep engine. The stock sequence turns the
output off (0x3000 = 0) before every table upload, so every new table causes a gap. A full start takes about 0.9 s.
That matches some 12,300 register writes at the 60–70 µs that OOS currently spends on each (`hal/src/dho/bus.rs`
sleeps 10 µs after every write, and the kernel's timer slack stretches it). The stock software does not move data
to the generator by DMA either. The XDMA core does expose a host-to-card channel (`/dev/xdma0_h2c_0`), but neither
the stock driver nor OOS uses it, and where it leads inside the FPGA is not known (yottabyte
`docs/fork/specs/10-transfer-efficiency.md`).

![Figure 32](figures/flow/mn_5_4_a.png)

*Figure 32. How the stock generator is driven (Section 5.4): the RK3399 writes 32-bit registers on BAR1 at 0x3000–0x3ffc, in banks selected through 0x3ff0, 0x3ff4 and 0x3ff8, to fill the 8192-sample carrier table through the port 0x3038, the 4096-entry modulation table, the phase increment at 156.25 MHz, $2^{52}$ to a cycle and written as 56 bits, and the amplitude and offset words; the FPGA plays the table into the AD9744, and RK3399 GPIOs switch the relays, attenuators and output-stage supply. With no DMA, FIFO, marker or sync output, burst or sweep engine, every new table causes a gap, and a full start of some 12,300 writes takes about 0.9 s. The XDMA host-to-card channel exists but is unused, and where it leads is not known. Script: `scripts_archive/flow_main_a.py`.*

**It is not a digital data path.** The generator only makes a voltage at the BNC `AFG OUT` on the rear panel (DHO900
data sheet DSA37101-1110, p. 20), which OOS's documents call GI/GO. To get data off the scope, the paths are the
100 Mbit Ethernet (about 11.7 MB/s measured over SSH) and the USB ports. The front USB-A port sits on the RK3399's
DWC3 controller at fe900000, and its link speed is not documented. The OOS kernel has no driver for USB network
adapters (`CONFIG_USB_RTL8152` and `CONFIG_USB_USBNET` are off in `kernel/config`), so a gigabit USB Ethernet adapter
would need a kernel change.

**What can be streamed out as an analog signal with the stock FPGA:**

1. **A slow analog output by rewriting control words.** One update of the offset word takes three writes: select,
   word, deselect. In DC mode the offset word alone sets the output, within ±2 V on the offset-only gear or ±5 V on
   the high gear. OOS's `afg::retune` already changes the offset and amplitude words of a running output without a
   table upload; this was verified on the unit with sine offset steps. With $n_w$ writes per update, each taking
   $t_w$, the update rate is

   $$
   f_\text{upd} = \frac{1}{n_w t_w} = \frac{1}{3 \times 65\ \mu\text{s}} \approx 5\ \text{kHz} \tag{12}
   $$

   with today's write pause. The output cannot follow at that rate. The offset word sets the control voltage
   `Offsets` on the generator board's connector J1; OOS computes it with a factor of 0.11 instead of 1.1 when the ×10
   stage after the injection is in the path (`afg.md`, section 4.2). That voltage passes the offset injection of
   Section 5.11 (item 7), whose feedback pole at 3.96 Hz limits the output to about 4 Hz. A step of the word appears
   within about a millisecond at a fifth of its size, since U7's gain well above that pole is one instead of 5.02,
   and the rest follows with the time constant $40.2\ \text{k}\Omega \times 1\ \mu\text{F} = 40$ ms. The output gear
   must not change, because relay switching glitches and needs 3 ms. With the stock FPGA this output suits static
   offsets and levels that change slowly against 40 ms, such as a temperature set point (Figure 33) or an $X$ output
   with a time constant long against 40 ms, driven from the I/Q unit's readings or from the software lock-in. It is
   too slow for faster outputs and for a lock such as Pound–Drever–Hall. With own gateware the DAC codes carry such
   signals at full speed, and the offset path is best left to static offsets (Section 5.11).
2. **A software-driven oscillator.** Rewriting the phase increment retunes the DDS while the phase accumulator keeps
   running, so the scope can run a slow digital PLL (Figure 34) that tracks a resonance or a drifting beat note. An
   update takes six writes: the bank select, the four pieces of the increment and the deselect (`afg.md`,
   section 2.4). By Eq. (12) with $n_w = 6$ that is $1/(6 \times 65\ \mu\text{s}) \approx 2.6$ kHz of updates with
   today's write pause. Unless the FPGA takes the new value only when the bank is closed (unknown), the frequency is
   briefly wrong between the writes.
3. **Arbitrary waveform streaming by refilling the table while it plays.** This is possible only if three unknowns
   work out (Figure 35):
   - The RAM must accept writes while the output is on. The stock code always switches the output off first.
   - The writer must know the DDS read position. The phase accumulator must not be read, but the free-running
     0.8 ns timestamp counter (latch at 0x40b8, verified on the unit) could provide it if the accumulator starts
     from a known moment.
   - The write rate must keep up. If the data port always starts at address 0, refilling one half means rewriting
     the other as well, so the play rate is bounded by
     $$
     r_\text{play} \le \frac{r_w}{2}, \tag{13}
     $$
     where $r_w$ is the sustained register write rate. With today's pause, $r_w \approx 1.5 \times 10^{4}$ writes/s
     and $r_\text{play} \lesssim 7.5$ kSa/s. Without it, $r_w$ is unmeasured: millions of posted writes per second
     would allow on the order of 1 MSa/s, with the zero-order hold of the DDS and no interpolation.

![Figure 33](figures/flow/mn_5_4_b.png)

*Figure 33. A slow analog output with the stock FPGA (Section 5.4, item 1): each update rewrites the offset word in three register writes, as OOS's `afg::retune` already does on a running output, which gives about 5 kHz of updates with today's write pause (Eq. 12). The word sets the generator board's `Offsets` voltage, and the offset injection's feedback pole at 3.96 Hz limits the output to about 4 Hz: a step appears at once at a fifth of its size and settles with a 40 ms time constant (Section 5.11). In DC mode the output spans ±2 V on the offset-only gear or ±5 V on the high gear, and the gear must not change, because relay switching glitches and needs 3 ms. It suits static offsets and slowly changing levels such as a temperature set point, not faster outputs or a lock such as Pound–Drever–Hall. Script: `scripts_archive/flow_main_a.py`.*

![Figure 34](figures/flow/mn_5_4_c.png)

*Figure 34. A software-driven oscillator (Section 5.4, item 2): software tracks a resonance or a drifting beat note in the recorded signal and rewrites the phase increment in six register writes, the bank select, four pieces of 16, 16, 16 and 8 bits and the deselect, while the DDS accumulator keeps running, which closes a slow digital PLL through the device. Unless the FPGA takes the new value only when the bank is closed, which is unknown, the frequency is briefly wrong between the writes. With today's write pause the six writes allow about 2.6 kHz of updates (Eq. 12). Script: `scripts_archive/flow_main_a.py`.*

![Figure 35](figures/flow/mn_5_4_d.png)

*Figure 35. Arbitrary waveform streaming by refilling the stock table while it plays (Section 5.4, item 3): the RAM must accept writes while the output is on, the writer must know the DDS read position, which the 0.8 ns counter latched at 0x40b8 could provide if the accumulator starts from a known moment, and the write rate must keep up. With the data port always starting at address 0, $r_\text{play} \le r_w/2$ (Eq. 13): about 7.5 kSa/s with today's write pause, and of order 1 MSa/s only if millions of posted writes per second are possible, which is unmeasured. Script: `scripts_archive/flow_main_a.py`.*

**With own gateware (Section 5.3)** the generator becomes the natural fast output (Figure 36). The FPGA would drive the AD9744
directly from the demodulator or a servo, with latency well below a microsecond. That turns the scope into a
real-time lock-in or servo, with its own ADC as input. The unused host-to-card DMA channel could also stream
waveforms from the RK3399. Section 5.5 works out whether that reaches the DAC's full rate. All of this needs an S
model or a unit with the generator section fitted, because the DHO800 and the plain DHO900 models do not have the
DAC board.

![Figure 36](figures/flow/mn_5_4_e.png)

*Figure 36. The generator as a fast output with own gateware (Section 5.4): the FPGA drives the AD9744 directly from a demodulator or servo, with latency well below a microsecond, and the unused host-to-card DMA channel could stream waveforms from the RK3399 (Section 5.5). It needs an S model or a unit with the generator section fitted. Script: `scripts_archive/flow_main_a.py`.*

### 5.5 Streaming to the AD9744 at full rate with own gateware

A custom FPGA image could play arbitrary, non-repeating data through the generator DAC at its full clock (Figure 37). The data
must come from the RK3399, either from its memory or computed there. Each link in the chain is checked below.

![Figure 37](figures/flow/mn_5_5_a.png)

*Figure 37. Streaming to the AD9744 at full rate with own gateware (Section 5.5): full rate needs 312.5 MB/s (Eq. 14) of a ×2 link with 1000 MB/s raw per direction (Eq. 15), about 800 MB/s by the note's estimate, and an own image has measured 752 MiB/s card-to-host on four lanes, 2.5 times the need. A FIFO for a refill latency of 1 ms needs 312.5 kB (Eq. 16), about all the block RAM, so longer Linux latencies need the FIFO in the FPGA-side DDR3, where the 512 MiB of the DHO900's two extra chips, which every S model carries, last 1.7 s, unless the driver keeps its transfers queued ahead; a PC can only upload sequences slowly in advance. The DAC's pins and clock routing are unknown and the host-to-card rate needs a test design. Script: `scripts_archive/flow_main_a.py`.*

**The DAC and its interface.** The AD9744 is a 14-bit DAC with a parallel CMOS input, specified up to 210 MSa/s. On
this board it runs at 156.25 MSa/s, one sample per DDS clock, a clock derived from the 1.25 GHz sample clock.
Fourteen data lines plus a clock at 156.25 MHz are routine for the Zynq's 3.3 V I/O banks. Whether the FPGA drives the
DAC's clock pin, which would let a custom image choose another rate, is not documented. The DAC pins are among the
undocumented pin assignments of Section 5.3. The analog stage after the DAC is the real bandwidth limit. Its
reconstruction filter passes 60 MHz within 0.5 dB, but the first image of a 60 MHz tone at 156.25 MSa/s is then only
about 45 dB down (Section 5.11). OOS caps sines at 60 MHz, and the factory flatness tables end at 25 MHz.
At 60 MHz the DAC's zero-order hold also costs
$\left|\operatorname{sinc}(\pi \cdot 60/156.25)\right| = 0.934/1.206 = 0.77$, i.e. $-2.2$ dB, which the streamed data
can pre-compensate.

**The PCIe link.** At 2 bytes per sample, full rate needs

$$
\Gamma_\text{req} = 2\ \text{B} \times 156.25\ \text{MSa/s} = 312.5\ \text{MB/s} \tag{14}
$$

(420 MB/s at the part's 210 MSa/s). The raw capacity per direction of the Gen2 ×2 link, with 8b/10b coding, is

$$
\Gamma_\text{raw} = n_\text{lanes} \times 5\ \text{GT/s} \times \tfrac{8}{10} \times \tfrac{1}{8\ \text{bit}}
= 2 \times 500\ \text{MB/s} = 1000\ \text{MB/s}. \tag{15}
$$

With the 128-byte maximum payload both ends are set to, and roughly 20–28 bytes of packet overhead per packet, about
82–86 % of that carries data, i.e. about 800 MB/s at best. This is an estimate, not a measurement. Full rate thus
needs about 40 % of the link in the host-to-card direction. PCIe is full duplex, so acquisition data flowing to the
host uses the other direction and does not compete for link bandwidth. The 280–340 MB/s measured card-to-host
(Section 2.3) is limited by how the XDMA driver maps memory for each read: the authors find the same rate at 2.5 and
5 GT/s. A streaming design would use a persistent buffer ring with chained descriptors instead. The device tree
configures four lanes, and the stock image trains two. The board wires all four. The maintainer's own test image
trained Gen2 ×4 on a DHO924S and streamed 752 MiB/s to the RK3399, against 575 MiB/s on ×2 (msg6412633). They see
the limit on the processor's side from there. Measured with an own image, then, the link carries
$752\ \text{MiB/s} = 788.5\ \text{MB/s}$, about 2.5 times the 312.5 MB/s of Eq. (14).

**The RK3399 is specified for 2.5 GT/s only.** Linux commit `84d08ff902f1` (written 16 June 2026, committed 13 October 2026, "PCI: rockchip: Drive at 2.5
GT/s, error other speeds") now configures the RK3399's PCIe controller for 2.5 GT/s whatever the device tree asks.
It gives two grounds. Rockchip's Shawn Lin "reiterated that there may be danger of 'catastrophic failure'" at
5.0 GT/s, but informally and without an erratum, so that "the particulars are thus unknown". And the RK3399 datasheet
(Rev 2.1, 20 March 2020) lists for its one PCIe port compatibility with Base Specification 2.1, up to four lanes and
"Support 2.5GT/s serial data transmission rate per lane per direction" (p. 24), and its PCIe PHY table gives every
parameter at 2.5 GT/s only (Table 3-15, p. 73); it names no 5 GT/s mode, rather than forbidding one in words.
OOS's kernel (Linux 6.12.115) predates that change. Until 3 December its device tree
requested Gen2, and the pinned host driver retrained to 5.0 GT/s after the first training at Gen1. Since 3 December
(pull request #793, commit `0dc97c1e`, from issue #769) the DHO's device tree requests Gen1, `max-link-speed = <1>`,
for both board variants and keeps `num-lanes = <4>`; the driver then skips its retrain. With 2.5 GT/s in
Eq. (15) the raw capacity per direction halves to $n_\text{lanes} \times 250$ MB/s, i.e. 500 MB/s with two lanes and
1000 MB/s with four, and with the 82–86 % efficiency above about 410–430 MB/s and 820–860 MB/s of data. Three
consequences follow. The maintainer's 575 MiB/s = 603 MB/s on two lanes exceeds the 500 MB/s raw capacity of Gen1 ×2,
so that test ran at 5 GT/s, the speed Rockchip warns against. The 752 MiB/s = 788.5 MB/s on four lanes fits within
Gen1 ×4. And full-rate streaming of 312.5 MB/s, Eq. (14), uses $312.5/(410\ \text{to}\ 430) = 73$ to $76$ % of a
Gen1 ×2 link but only 36 to 38 % of a Gen1 ×4 link, so an own image that streams should train all four lanes rather
than rely on Gen2.

The stock link was then measured (pull request #793, a DHO924S, installed images, a cold start before each reading,
2 December). With the present device tree, which requests Gen2, the root port and the endpoint both trained 5.0 GT/s
×2; the endpoint advertises 5.0 GT/s ×2 at most and the root port 5.0 GT/s ×4. With the Gen1 request both trained
2.5 GT/s ×2, in one training step and with no later retrain, and acquisition ran without DMA timeouts. The stock image
thus runs at the speed Rockchip warns against, and on two lanes. Over the 22 views of `device-bench.py`, the same
code with only the device tree changed gave the same pictures a second (about 32.5) at both speeds. The records used
a second fell 4 to 6 % in the fastest single-channel views at Gen1, for example from 22,019 to 20,946 at 200 ns/div,
and moved by 2 % or less in the four-channel and slow views. One view, four channels at 100 µs/div in peak detect with
1 k points, fell from 223 to 169 records a second, by 24 %; an earlier Gen2 build had measured 442 in the same view,
and with one run per image the repeatability of that view is unknown. Today's read path thus barely uses the doubled
link rate, as the 280–340 MB/s measured on reads already showed.

The decision went back and forth before it settled. On 2 December the maintainer first chose Gen1 as the default,
because the device tree should stay "within the RK3399's rated link speed, as upstream's `rk3399-base.dtsi` does",
and because the measured cost was small; then, on the author's recommendation, Gen2 as the default with Gen1 as an
opt-in for diagnosis or recovery. The author then reversed that recommendation: Gen2 "is outside the hardware's
supported link-speed configuration and is strongly discouraged". On 3 December the maintainer decided on
"Gen1 always", with no Gen2 option, and merged the change after the author confirmed that the device-tree source of
the measured image was identical to the merged one. The measured cost was accepted as it stands: 4 to 6 % fewer
records a second in the fastest single-channel views, the same pictures a second, and no DMA timeouts. A second unit
confirmed the link on 4 December: a DHO804, cold-started from full power-off with the signed build of 3 December,
trained 2.5 GT/s ×2 at both the root port and the endpoint, and its acquisition counter rose by 32,716 records in
5.01 s, i.e. $32{,}716/5.01\ \text{s} \approx 6{,}530$ records a second, with no DMA timeouts. The rule thus rests on the
data sheet and the vendor's warning, not on a failure seen on a scope. The readings that exist show 5.0 GT/s ×2
working. In OOS's early bring-up the link came up on the first load of the host driver, trained at 2.5 GT/s and
reached 5.0 GT/s ×2 through the driver's retrain, with the stock FPGA version and BARs (`docs/protocols/fpga-boot.md`;
the unit and date are not given). On the DHO924S of #793 both the Gen2 control and the build of 1 December read
5.0 GT/s ×2 at both ports, with one training line each. OOS requested Gen2 in every build until 3 December; the Gen2
control of #793 ran the same device tests and benchmark as the Gen1 image, and no failure in the project's issues has
been traced to the link speed. The maintainer's own test
images also streamed 575 MiB/s on two lanes, above the 500 MB/s raw of Gen1 ×2, so at 5 GT/s. What those runs
cannot exclude is the unknown failure Rockchip warns of; no one has run a long-term error-counter or data-integrity
test at 5 GT/s on a DHO.

Rigol's own firmware asks for 5 GT/s, and on one unit reached it. The stock-system probe of a DHO1074 (issue #619,
Rigol firmware 00.02.14.00.07, Android build `rk3399_rigol-userdebug 7.1.2`, Linux 4.4.126) shows the same platform as
the DHO800/900: an RK3399 root port `1d87:0100` and the XDMA endpoint `10ee:7022` with BAR0 at `0xfa000000` (64 KiB)
and BAR1 at `0xfa010000` (32 KiB), and a link width of ×2. Its device tree requests Gen2, `max-link-speed = <2>`, and
configures four root-port lanes, `num-lanes = <4>`, as OOS's does, so the ×2 is presumably the endpoint's limit, as
on the DHO924S, whose endpoint advertises ×2 at most. Its
`current_link_speed` fields are empty, as Linux 4.4 expected, and the log does not print the speed, but it settles it
indirectly. In Rockchip's 4.4 driver (`pcie-rockchip.c` of the `develop-4.4` and `release-4.4` branches), a Gen2
request makes the driver retrain the link after the first training at 2.5 GT/s and poll up to 500 ms for 5 GT/s;
if that fails it logs "PCIe link training gen2 timeout, fall back to gen1!", and it then logs "current link width is
x%d". Both lines are debug messages of the same function and device. The DHO1074's log holds the second, "current
link width is x2", with 31 other debug lines of the same kind, and not the first, so the retrain to 5 GT/s succeeded.
The root port's error reporting (AER) was loaded and logged no error over the 19 minutes the log covers. This rests
on one unit of the DHO1000 series, on the assumption that Rigol's kernel carries this Rockchip driver (its messages
match it word for word), and on a reading of the log rather than of the Link Status register. A stock-system probe of
a DHO800/900 would make it direct. One point stays open:
the generic Linux link-recovery path can raise a 2.5 GT/s target when a downstream port advertises more, which is not
verified on these boards. The useful DMA bytes a second were not measured either. Since 3 December the acquisition thread
counts them: `:SYSTem:PIPeline:STAGes?` ends with `PAYL,<reads>,<frames>,<bytes>`, the exact sum over all batch reads
since the start (#811), so two answers $\Delta t$ apart give the served payload
$\Gamma_\mathrm{payload} = \Delta\mathrm{bytes}/\Delta t$ and the read cadence $\Delta\mathrm{reads}/\Delta t$ on a unit.
Roll, scan, hardware segments and STOP's re-reads are not counted in it.

For an own image the consequence is direct. The stock FPGA image advertises 5.0 GT/s ×2, so under Gen1 the link
carries at most 500 MB/s raw per direction, about 410–430 MB/s of data with the 82–86 % estimate above. The
root port is configured for four lanes, so an own image whose endpoint advertises ×4 would train Gen1 ×4 and recover
the 1000 MB/s raw of the old Gen2 ×2 link within the RK3399's rating.

**Gen2 would buy little.** Nothing in the hardware rules it out: the controller has the mode (the select bit the Linux
commit removed from the driver), the link reached it on the DHO924S and in the early bring-up, and the stock
endpoint advertises it. Against it stand three things: Rockchip neither specifies nor characterises 5 GT/s, so no
margin over temperature, supply or process is guaranteed; the warned failure is of unknown kind; and newer kernels
refuse the speed, since the commit is marked for the stable series, so OOS would have to carry a revert. The gain is
small in both cases that matter here. With the stock image's two lanes, deep reads run at 280–340 MB/s at either
speed, limited by the driver's page pinning (Section 2.3, item 2) and below the 410–430 MB/s that Gen1 ×2 carries;
the measured cost of Gen1 is the 4 to 6 % fewer records a second in the fastest single-channel views. Those views
read many small records, where the fixed cost of a read dominates (775 kB took 8.6 ms), and the wire time of such a
read grows from $775\ \text{kB}/(820\ \text{to}\ 860\ \text{MB/s}) \approx 0.9$ ms to
$775\ \text{kB}/(410\ \text{to}\ 430\ \text{MB/s}) \approx 1.8$ ms, which is of the order of the observed loss (an
inference, not a measurement). With an own image, a ×4 endpoint at Gen1 has the same 1000 MB/s raw as Gen2 ×2. The
own images measured 602.9 MB/s at Gen2 ×2 and 788.5 MB/s at Gen2 ×4. The second was not set by the link, whose
2000 MB/s raw carries about 1640–1730 MB/s of data; the maintainer sees the processor side as the limit, but the
RK3399's memory path and driver and the test image's own DMA engine were not measured separately. Gen1 ×4, with an
estimated 820–860 MB/s of data, would run at $788.5/(820\ \text{to}\ 860) = 92$ to $96$ % of its capacity for the
same stream, so for that stream Gen2 ×4 adds only a few per cent of headroom, and Gen1 ×4 reaching 788.5 MB/s is
still to be measured. If the test image's DMA engine set the limit, a better image could use more than Gen1 ×4
carries, and only then would Gen2 ×4 pay. Gen2 therefore matters only for an
image that must keep the stock ×2 endpoint and needs more than about 420 MB/s, such as a time tagger above about
51 M tags a second; the lock-in, the DDC, the spectrum analyser and DAC streaming at 312.5 MB/s fit within Gen1. A
soak test could bound the risk if Gen2 were ever wanted: an FPGA image writes a known sequence at full rate at
5 GT/s for hours, cold and warm, and the host checks every word and logs every retraining. Errors on the wire are
caught and resent by the link's own CRC and replay, so the concern is a fault inside the controller that passes
those checks, which only a data check sees. Such a test would bound the error rate on one unit; it would not explain
Rockchip's warning.

**We shall try Gen2 in our own fork.** The evidence above makes 5 GT/s worth a trial of our own, done so that its
risk is measured rather than assumed. The fork sets `max-link-speed = <2>` again in the DHO device tree; on a kernel
that carries commit `84d08ff902f1` it must also revert that commit, which forces 2.5 GT/s whatever the device tree
asks. Two cases are worth trying on the same unit: the stock ×2 endpoint at 5 GT/s, which doubles its raw rate to
1000 MB/s, and an own ×4 image at 5 GT/s against the same image at Gen1 ×4, which shows whether our image can use
more than Gen1 ×4 carries, i.e. whether the 788.5 MB/s of the maintainer's test image was set by his DMA engine or
by the RK3399. Each case runs the soak test above, and reads the delivered bytes and
records from `PAYL` and `:SYSTem:PIPeline:COUNt?`, before 5 GT/s carries any measurement we rely on.

**Reading the link speed needs no kernel module.** Under our fork, as under OOS (Linux 6.12), each PCI device's
sysfs folder holds `current_link_speed`, `current_link_width`, `max_link_speed` and `max_link_width`; reading them
for the root port `0000:00:00.0` and the FPGA endpoint `0000:01:00.0` gives the negotiated and the advertised link,
and `lspci -vv` shows the same as `LnkSta` and `LnkCap`. Rigol's own firmware runs Linux 4.4.126, and those sysfs
files are not in Linux 4.4 (`drivers/pci/pci-sysfs.c` gained them by 4.13), so OOS's stock-system probe, which reads
`current_link_speed`, comes back empty there, as it did on the DHO1074 above. The same registers can be read from the
configuration space instead,
which the unmodified stock system lets root read over network adb (issue #19); a reader without root sees only the
first 64 bytes, which do not reach the capability (`pci_read_config` in `drivers/pci/pci-sysfs.c` of Linux 4.4). In
`/sys/bus/pci/devices/<device>/config`, the byte at offset 0x34 starts the capability list, whose entry with ID 0x10
is the PCI Express capability; the offsets and bit fields below are those of Linux's
`include/uapi/linux/pci_regs.h` (v4.4). Its Link Capabilities register at +0x0C holds the maximum speed in bits 3:0 (1 for
2.5 GT/s, 2 for 5.0 GT/s) and the maximum width in bits 9:4, its Link Status register at +0x12 the negotiated speed
and width in the same bits, and its Link Control 2 register at +0x30 the target speed in bits 3:0. Reading these
registers changes nothing. The speed the stock device tree requests is in its `max-link-speed` property under
`/proc/device-tree`, which the probe also saves.

**Buffering in the FPGA.** DMA arrives in bursts and the DAC needs a constant rate, so the FPGA needs a FIFO deep
enough to ride out the host's refill latency $\tau$:

$$
D = \Gamma_\text{req}\,\tau = 312.5\ \text{MB/s} \times 1\ \text{ms} = 312.5\ \text{kB}. \tag{16}
$$

All 95 block RAMs together hold $95 \times 36$ kb $= 427.5$ kB, so block RAM alone covers only about a millisecond.
For Linux scheduling latencies of 10 ms or more, the FIFO belongs in DRAM on the FPGA side. The S models are DHO900
models, which carry two DDR3 chips beside the acquisition chip; the stock image leaves them unused, and the
maintainer's own image wrote their 512 MiB at 2.5 GB/s (Section 6.1). They buffer
$512\ \text{MiB} / 312.5\ \text{MB/s} = 536.9\ \text{MB} / 312.5\ \text{MB/s} \approx 1.7$ s. A non-repeating
sequence of up to about 1.7 s, i.e. $2.7 \times 10^{8}$ samples, could even be preloaded and played without streaming
at all (Figure 38). The acquisition chip also holds 512 MiB, but the stock memory interface reaches only 256 MiB of
it, 0.86 s at this rate (Section 6.1). If acquisition writes into the same memory as the FIFO, as the maintainer's
ring buffer does, the memory bandwidth budget has to include both. The FIFO has to
cover the refill latency only if the host refills on demand. A driver that keeps transfers queued ahead, as SDR
dongles do on USB, lets the DMA engine go from one transfer to the next without waiting for a program, and the FIFO
then covers only the gap between two queued transfers, which has not been measured.
`DDC_and_hires_implementation_plan.md` (Section 6.7) sizes it and counts the stream in each image.

![Figure 38](figures/flow/mn_5_5_b.png)

*Figure 38. A non-repeating sequence preloaded into the FPGA-side DDR3 and played at 156.25 MSa/s without streaming (Section 5.5), uploaded slowly in advance from a PC or the RK3399. The 512 MiB of the DHO900's two extra DDR3 chips, which every S model carries, hold up to about 1.7 s, $2.7 \times 10^{8}$ samples. Script: `scripts_archive/flow_main_a.py`.*

**The source of the data.** The RK3399's LPDDR4 easily delivers 312.5 MB/s. Synthesising 156 MSa/s in real time on
the Cortex-A72s is realistic for simple waveforms (tables, sums of tones) and tight for heavier computation. Data from
outside cannot arrive at that rate (Figure 39). The 100 Mbit Ethernet carries about 12 MB/s, 26 times too little, and the SD card
is also far too slow. Full-rate streaming therefore means streaming from the scope's own memory, or from the
processor's real-time synthesis. A PC can upload sequences slowly in advance.

![Figure 39](figures/flow/mn_5_5_c.png)

*Figure 39. Data from outside the scope cannot feed the DAC at full rate (Section 5.5): the 100 Mbit Ethernet carries about 12 MB/s, 26 times too little for the 312.5 MB/s of Eq. (14), and the SD card is also far too slow. Full-rate streaming therefore means streaming from the scope's own memory or from the processor's real-time synthesis. Script: `scripts_archive/flow_main_a.py`.*

**What remains unknown:** the FPGA pins and the clock routing of the DAC, and the actual host-to-card rate of the
RK3399 root complex with a streaming driver. The first can be read from the unencrypted stock bitstream once a
bitstream database for the XC7Z015 exists (Section 5.6). The second needs a test design. The four lanes it can use
are wired: an own image trained Gen2 ×4 and streamed 752 MiB/s card-to-host (msg6412633).

### 5.6 Toolchains, including the open-source ones

Own gateware needs a tool that can build a bitstream for the scope's FPGA. An open-source flow would also give a
second capability that matters more in the short term: reading the stock bitstream back into its configuration
features, which is where the undocumented pin assignment lives. The open 7-series flow (Figure 40) consists of Yosys for
synthesis, nextpnr-xilinx for place and route, and the Project X-Ray database of bitstream bits. That database comes
in two versions: the original F4PGA one ([f4pga/prjxray-db](https://github.com/f4pga/prjxray-db), last changed in
December 2021) and the actively maintained [openXC7](https://github.com/openXC7) fork. Its installer and demo
projects were last updated on 2026-11-21. Device coverage was read from the two repositories on 2026-11-22.

| FPGA | Where | Vivado, free edition | openXC7 database | F4PGA database |
|---|---|---|---|---|
| XC7Z015 (CLG485) | DHO800/DHO900 | yes (UG973 2024.2, Table 1) | **no** (zynq7 covers 7z007s, 7z010, 7z020, 7z030, 7z035, 7z045, 7z100) | no (7z010, 7z020) |
| XC7K160T (FFG676) | MHO900, hardware codes 1 and 8–11 | yes (UG973 2024.2, Table 1) | **yes**, including `xc7k160tffg676-1/-2/-2L/-3`, the exact part in the stock image's header | no (only 7k70t in kintex7) |
| "FMK230T" | MHO900, hardware codes 2–7 | no | no | no |

![Figure 40](figures/flow/mn_5_6_ab.png)

*Figure 40. Toolchains for the DHO's XC7Z015 (Section 5.6): Vivado's free ML Standard Edition supports the part (AMD UG973, 2024.2, Table 1), and the XDMA IP comes with it, while the open flow of Yosys, nextpnr-xilinx and the Project X-Ray database has no database for this part in openXC7 or F4PGA. Producing the part's tile grid and package pins means running Project X-Ray's part-specific fuzzers with Vivado, documented but a long compute job, so until then Vivado is the only route, both for building and, effectively, for reading the stock bitstream. Script: `scripts_archive/flow_main_a.py`.*

**What the open flow supports.** The packer and FASM writer of openXC7's nextpnr-xilinx (commit `bc9b234`,
2026-09-25) handle the primitives a scope design needs: ISERDESE2, OSERDESE2 and IDELAYE2 for LVDS ADC lanes,
MMCME2_ADV, the GTP and GTX transceivers with their COMMON blocks, the PCIe hard block PCIE_2_1, the Zynq processing
system PS7, and XADC. The database carries the bitstream bits of the GTX channels and of the PCIe block for Kintex-7,
and of the GTP and PCIe block for Artix-7. The openXC7 demo projects show the following on hardware:
- DDR3 through LiteDRAM on Spartan-7, Artix-7 and five Kintex-7 boards, among them the KC705 and the 325T, 420T and
  480T parts;
- SATA over GTP transceivers on an Artix-7;
- a PS7 design on a Zynq-7020.

There is no PCIe demo there. A separate project fills that gap. [regymm/pcie_7x](https://github.com/regymm/pcie_7x)
is a PCIe endpoint built directly on PCIE_2_1 and the GTP/GTX transceivers, with no proprietary Vivado IP, and is
built with openXC7. It supports Gen1 ×1 and Gen2 ×1 on Artix-7 and Kintex-7. It is tested on AMD and Intel PCs and on
a Raspberry Pi 5, which, like the RK3399, is an ARM host. Multi-lane links are not listed. A Gen2 ×1 link carries
500 MB/s raw by Eq. (15), still above the 280–340 MB/s the DHO reads today. Open link layers exist for the other
interfaces: LiteDRAM for DDR3, and LiteJESD204B for the MHO900's ADCs, though the latter has not been demonstrated
under openXC7. The usual open replacements for Xilinx's XDMA DMA engine (LitePCIe) and its JESD204 core build on
Vivado-generated blocks, or need them, so they are not yet fully open on 7-series.

**What that means per scope:**

- **An MHO900 with an XC7K160T board** (hardware code 1 or 8–11) is the one case where both open capabilities exist
  today.
  - *Reading the stock image.* The `bit2fasm` tool of Project X-Ray, with the openXC7 database for
    `xc7k160tffg676`, can turn the unit's own `sparrow3_K160T.bit` into configuration features (Figure 41). The I/O tiles among
    them give which pins are used, with their I/O standard, termination and delay settings. That only works if the
    image is not encrypted, which has not been reported.
  - *Building your own.* A design with LiteDRAM, a ×1 PCIe endpoint from `pcie_7x` and LiteJESD204B on the GTX
    transceivers could in principle be built without any vendor tool (Figure 42). The JESD204 part and multi-lane PCIe are
    unproven.
- **The DHO800/DHO900 (XC7Z015)** has no database. The tile types are all documented already: Artix-7 fabric, GTP
  and the PCIe block, in the artix7 database, and PS7 in zynq7. What is missing is the part's own tile grid and
  package pins. Producing them means running Project X-Ray's part-specific fuzzers with Vivado, which supports the
  part. That is documented, mechanical work, but a long compute job on a machine with Vivado installed. Until it is
  done, Vivado is the only route, both for building and, effectively, for reading the stock bitstream. The boot image
  around the bitstream can be built without Xilinx tools: open replacements exist for `bootgen` (for example Antmicro's
  `zynq-mkbootimage`), and U-Boot's SPL can replace the FSBL on Zynq-7000. To my knowledge both work, but neither has
  been tried on this board.
- **An MHO900 with an FMK230T board** (codes 2–7, every unit reported so far) has no open path. The only identified
  vendor flow is Fudan's own EDA suite Procise, according to Chinese investment-research coverage
  ([Eastmoney](https://caifuhao.eastmoney.com/news/20240918173700498320730)). Its availability outside Fudan's
  customers is unknown. Fudan's JFM7K325T is a known clone of the Kintex-7 325T
  ([CNX Software](https://www.cnx-software.com/2023/06/21/fudan-micro-jfm7k325t-is-a-clone-of-amd-embedded-kintex-7-325t-fpga/)),
  but no public source describes the FMK230T or confirms that its bitstream is compatible with Xilinx's.

![Figure 41](figures/flow/mn_5_6_d.png)

*Figure 41. Reading the MHO900's stock image on boards with the XC7K160T (Section 5.6): Project X-Ray's `bit2fasm` with the openXC7 database for `xc7k160tffg676` turns `sparrow3_K160T.bit` into configuration features, whose I/O tiles give the pins in use with their I/O standard, termination and delay settings. That only works if the image is not encrypted, which has not been reported. Script: `scripts_archive/flow_main_a.py`.*

![Figure 42](figures/flow/mn_5_6_e.png)

*Figure 42. A fully open build for the MHO900's XC7K160T (Section 5.6): a design with LiteDRAM for the DDR3, a ×1 PCIe endpoint from `pcie_7x` and LiteJESD204B on the GTX transceivers, through Yosys, nextpnr-xilinx and the openXC7 database, could in principle be built without any vendor tool. The JESD204 part and multi-lane PCIe are unproven, and LiteJESD204B has not been demonstrated under openXC7. Script: `scripts_archive/flow_main_a.py`.*

Neither EEVblog thread mentions Project X-Ray or an open toolchain for these scopes (Section 6). The two OOS
developers who propose own gateware have not said which tools they would use. The open flow is less mature in timing
analysis than Vivado. For links at 536–625 Mb/s per lane (DHO) or JESD204 at several Gb/s (MHO), that is the
practical risk. LiteScope, an open logic analyser that runs over PCIe or a UART, would take the place of Vivado's
integrated logic analyzer.

**Building our fork needs a different host for each stage.** Building OOS itself, with the stock FPGA image, needs
Docker, Rust from rustup, Python 3, git and curl on the computer, and the kernel archive
`linux-6.12.115-base.tar.xz` of a release; `rust-toolchain.toml` pins Rust 1.100.0 with the target
`aarch64-unknown-linux-musl`, and everything that needs a Linux tool chain runs in Docker (the OOS wiki page
"Building"). The project names three hosts: macOS on Apple silicon, where OOS grew up; Linux on arm64, natively; and
Linux on x86-64, where the kernel and the Rust programs cross-compile and a few parts build in arm64 containers through
QEMU, whose registration has to be repeated after every reboot. Windows is supported only through a Linux virtual
machine or WSL 2 with Docker, which the wiki calls untested, and there is no native Windows build (ADR 0033); one
forum user reported building and running OOS under WSL 2 (OOS thread msg6417663). The kernel takes 5 to 30 minutes, about 5 minutes on an
M-series Mac. The user interface alone needs neither Docker nor a scope: `cd ui && cargo run --release -- --serve`
serves the screen with demo signals at `http://localhost:8080/`, with SCPI on port 5555. Testing on a unit needs a
DHO800/900 on the network with SSH and a key (`tools/device-deploy.sh` runs a build from RAM, and
`tools/device-test.py` runs the tiers a0 to a2 in about 17 minutes), a second SD card for `oos-dev.img` or a USB stick
for the GEL file, and a signal source; `OOS_POWER=mcu` power-cycles the scope through its own restart, so no switched
outlet is needed. A run from RAM does not reach the boot path, so changes there need the image installed and a cold
start (`docs/device-testing.md`). Own gateware adds Vivado. Its free ML Standard Edition, which has needed no licence
since 2016, lists the XC7Z015 and the MHO900's XC7K160T (UG973, 2024.2, Table 1; the guide adds that some devices
may have bitstream generation under licence control, which a first build settles), and the XDMA core comes with it at
no extra cost (PG195 v4.2, "Licensing and Ordering"), but Vivado runs only on x86-64, under
Windows 10 or 11 or under Linux such as Ubuntu 24.04 LTS (UG973, 2024.2, Supported Operating Systems). An Apple
silicon Mac or an arm64 Linux machine can therefore build OOS but not a bitstream. The gateware stage also needs a JTAG
adapter and the board's JTAG connection, whose location no public post gives (Section 6.2), and the pin assignment
of the FPGA, which is not documented (`docs/protocols/fpga-image.md`, section 6). An own image has to keep the PCIe
endpoint with the stock BAR layout, or OOS loses its data path, and must never write below flash address 0x400000
(the same section). One x86-64 Linux machine thus covers both stages: OOS through its x86-64 route, Vivado natively,
the USB serial and JTAG adapters attached directly, and the long builds kept off the computer used for calls.

**Getting a build onto the scope needs the card only once.** The `.GEL` file is the stock system's own update format:
the stock Storage > Upgrade installs OOS from a USB stick onto the card already in the scope, beside the stock system,
without opening it (OOS `docs/install-usb.md` §1, read 7 December); the build makes the file too, in `boot/out/`. The
other first install puts `oos-<version>.img` on a second card, which means opening the scope but leaves the original
card untouched (wiki "Installation"). Once OOS runs, new builds come over the network, in two ways. A change to the
programs alone (the user interface, the acquisition, the measurements) runs from RAM: `tools/device-deploy.sh IP`
copies the tree's build to `/tmp` over SSH and restarts `oos-ui` with it, and `--restore` brings back the installed
one, with nothing written to the card (`docs/device-testing.md`). A change to what runs once at a start (the kernel
and its device tree, the initramfs scripts, `oos-fpgad cold-boot` and `fpga-boot`) needs the whole image:
`boot/build-dev-image.sh` writes `boot/out/oos-dev.oosupd`, signed with an own key if one exists (`OOS_UPDATE_KEY`, or
`~/.config/oos/update-signing.key`) and otherwise with the community key, whose secret half the repository carries on
purpose as `keys/community-signing.key` and whose public half every build trusts, so that a self-built package
installs on any OOS scope (`boot/build-dev-image.sh` and `keys/update.pub`, read 7 December). It goes in through the
web page (`http://<scope>:8080/update`, or `curl --data-binary @boot/out/oos-dev.oosupd http://<scope>:8080/update`)
or with `oos-update install FILE --execute` over SSH. The scope restarts by kexec into the new build, which installs
itself in about a minute while the previous image stays as the rollback, and the next power cycle starts it on trial:
a crash loop writes the previous image back, and System > Roll back update does the same by hand (`docs/update.md`,
"Keys" and "Use"). An older build than the installed one needs `--downgrade`, and with `OOS_POWER=mcu`
`tools/bench-power.sh` power-cycles the scope through its own restart, so the trial start needs nobody at the bench.
The card has to come out only when a build's kernel hangs before the first script of its image runs: the stock loader
has no start counter, so every power-on then hangs the same way, and the card must go into a reader for
`boot/switch.py stock`, or be swapped on the second-card route (wiki "Updates and Going Back", table "When OOS cannot
be reached"). For work on the start itself, such as a PCIe link at Gen2, a second card is therefore the safer set-up.
Neither way loads gateware: OOS never writes the FPGA flash. How the two systems share the card, what each release
file is for, and what our fork would change about them are set out in Section 5.16.

### 5.7 Getting data off the scope: USB and the other ports

Whatever the FPGA delivers, a continuous stream to a PC is capped by the narrowest port. The ADC produces
$1.25\ \text{GSa/s} \times 12\ \text{bit} = 1.875$ GB/s, or 2.5 GB/s in 16-bit words. Every external port is one to
three orders of magnitude slower, so what leaves the scope has to be decimated, demodulated or recorded first.

**Which USB controllers exist.** The OOS device tree (`kernel/dts/rk3399-rigol-dho900.dts`) enables both USB
controllers of the RK3399 and no separate USB 2.0 host controllers.

| Controller | Mode in the device tree | Speed limit in the device tree | Port and use |
|---|---|---|---|
| `usbdrd_dwc3_0` (fe800000) | `otg`, cable detection through the USB 2 PHY (`extcon = <&u2phy0>`) | `maximum-speed = "high-speed"` | the USB device port; the stock system runs USB functions on it (kernel modules `usbtmc_dev`, `libcomposite`) |
| `usbdrd_dwc3_1` (fe900000) | `host` | none | the front USB-A host port, bus 3-1 (`docs/protocols/frontpanel.md`) |

The device port is therefore USB 2.0 High-Speed. That is set explicitly, and it fits the absence of any Type-C
orientation controller, which SuperSpeed over a Type-C connector would need. The front host port has no speed
limit in the device tree and its Type-C PHY (`tcphy1`) is enabled. Whether the board routes the SuperSpeed pairs to
the USB-A connector is not documented for the DHO. The MHO900 uses the same main board (Section 7.1), and its data
sheet specifies both ports as USB 2.0 (pages 7 and 25–26). SuperSpeed on the front port is therefore unlikely.
Plugging a USB 3 device into the front port and running `lsusb -t` under OOS would settle it for a DHO: a SuperSpeed
device shows "5000M", a USB 2-only port "480M". On the MHO900, a USB 2 gigabit Ethernet adapter on the front port has
carried 28.5–35.2 MB/s under the stock system (Section 7.3), which confirms the USB 2 figures below.

**Cap of each path.** USB 2.0 High-Speed allows at most 13 bulk packets of 512 bytes per 125 µs microframe:

$$
\Gamma_\text{USB2} \le 13 \times 512\ \text{B} \times 8000\ \text{s}^{-1} = 53.2\ \text{MB/s}. \tag{17}
$$

Linux gadget drivers typically reach 35–42 MB/s of that in practice. USB 3.0 SuperSpeed signals at 5 Gb/s with
8b/10b coding:

$$
\Gamma_\text{USB3,raw} = 5\ \text{Gb/s} \times \tfrac{8}{10} \times \tfrac{1}{8\ \text{bit}} = 500\ \text{MB/s}, \tag{18}
$$

of which RK3399-class hosts typically sustain about 300–400 MB/s to a fast SSD. The practical figures are typical
values for these controllers, not measurements on the scope.

| Path | Status under OOS | Cap |
|---|---|---|
| Built-in Ethernet (RK3399 GMAC, RMII, YT8512 10/100 PHY) | works | 100 Mbit/s by hardware; TCP ceiling 11.8 MB/s by Eq. (19); 11.7 MB/s measured over SSH (`msg6405947`) |
| Wi-Fi with a USB stick on the front port (Figure 43) | the RTL8188EU stick: driver works, joining a network not yet verified. A Wi-Fi 6 stick (TP-Link Archer TX10UB Nano, Realtek RTL8851BU, driver `rtw89` from Linux 6.18) joined a 5 GHz network on a DHO924S (OOS ADR 0027) | RTL8188EU: a few MB/s (802.11n, one stream). RTL8851BU: 80 MiB in 8 s, about 10.5 MB/s (84 Mbit/s), at a 540 Mbit/s link rate, measured by OOS |
| Rear USB device port to a PC | in dekajoule/oos since 2026-11-24, off by default: a USB network link (RNDIS for Windows, CDC ECM for macOS and Linux) and a USBTMC instrument for VISA (`docs/usb-device.md`) | 53.2 MB/s by Eq. (17). Measured over USBTMC on a DHO924S with a macOS host and pyvisa-py: a RAW record of 3.75 MB at 14.4 MB/s, read in pyvisa's default requests of 20 KiB, one USBTMC round trip each; requests of 1 MiB should give about 27–39 MB/s (`DDC_and_hires_implementation_plan.md`, Section 4). The network link's rate is not reported |
| Front USB-A to a USB storage device (Figure 44) | works (USB sticks) | about 35–40 MB/s if the port is USB 2; about 300–400 MB/s to an SSD if it is SuperSpeed |
| Front USB-A to a USB Ethernet adapter | needs a kernel driver (`CONFIG_USB_RTL8152` and `CONFIG_USB_USBNET` are off) | USB 2: about 35 MB/s; SuperSpeed: about 110 MB/s with a gigabit adapter, about 280 MB/s with a 2.5 Gbit adapter |
| HDMI port into a USB 3 capture stick (MacroSilicon MS2130) | not built; the port works as a monitor output (`ui/src/drm.rs`) | 124 MB/s with data in gray pixels, 248 MB/s with the stick forced to 4:2:2, at 1080p60; 372 MB/s with a capture device that passes 24-bit RGB unchanged; untested (paragraphs "HDMI as a data output" and "Capturing the HDMI stream on the PC side" below) |

![Figure 43](figures/flow/mn_5_7_c.png)

*Figure 43. Wi-Fi through a USB stick on the front port (Section 5.7): with an RTL8188EU stick the driver works, but joining a network is not yet verified, at a few MB/s, while a Wi-Fi 6 stick (TP-Link Archer TX10UB Nano, Realtek RTL8851BU, driver `rtw89` from Linux 6.18) joined a 5 GHz network on a DHO924S and moved 80 MiB in 8 s, about 10.5 MB/s, at a 540 Mbit/s link rate. That is about the rate of the built-in Ethernet. Script: `scripts_archive/flow_main_a.py`.*

![Figure 44](figures/flow/mn_5_7_e.png)

*Figure 44. USB storage on the front USB-A port (Section 5.7): USB sticks work, at about 35–40 MB/s if the port is USB 2, while an SSD would take about 300–400 MB/s only if the board routes the SuperSpeed pairs, which the MHO900's data sheet makes unlikely. Running `lsusb -t` with a USB 3 device would settle it: 5000M for SuperSpeed, 480M for USB 2. Script: `scripts_archive/flow_main_a.py`.*

**How the LAN port is driven.** The RK3399's own Ethernet MAC (GMAC at fe300000, Linux driver `dwmac-rk` with
`stmmac`) connects to a Motorcomm YT8512 PHY at MDIO address 0 over RMII (Figure 45). RMII is the reduced 100 Mbit interface: two
data bits each way at a 50 MHz reference clock, which here is fed into the MAC (`clock_in_out = "input"`). The PHY's
reset line is GPIO3_B7. The device tree states `phy-mode = "rmii"` (`kernel/dts/rk3399-rigol-dho900.dts`, lines
403–429), and `docs/network.md` section 1 gives the same picture. Both the PHY, which supports only 10/100 Mbit/s,
and the RMII wiring cap the link at 100 Mbit/s. The RK3399's MAC could run gigabit over RGMII, but that would need a
different PHY and more signal lines on the board, i.e. a hardware redesign. One quirk on the software side: the link
sometimes comes up at 10 Mbit/s after a cold start. OOS restarts the autonegotiation once if it sees that
(`docs/network.md`, section 2).

The TCP payload ceiling at 100 Mbit/s follows from the frame overhead. A full frame occupies 1538 bytes on the wire,
counting preamble, header, frame check and inter-frame gap. Of those, 1448 bytes are TCP payload when TCP timestamps
are on:

$$
\Gamma_\text{TCP} = 12.5\ \text{MB/s} \times \frac{1448}{1538} = 11.8\ \text{MB/s}. \tag{19}
$$

The measured 11.7 MB/s over SSH is therefore already at the wire's limit. The bottleneck is the link, not the
processor or the encryption.

![Figure 45](figures/flow/mn_5_7_a.png)

*Figure 45. The built-in Ethernet (Section 5.7): the RK3399's GMAC (driver `dwmac-rk` with `stmmac`) connects over RMII, two data bits each way at a 50 MHz reference clock, to a YT8512 10/100 PHY, so both cap the link at 100 Mbit/s; OOS restarts the autonegotiation once if the link comes up at 10 Mbit/s. The TCP payload ceiling is 11.8 MB/s by Eq. (19), and the 11.7 MB/s measured over SSH is already at the wire's limit. Gigabit over RGMII would need a different PHY and more signal lines, i.e. a hardware redesign. Script: `scripts_archive/flow_main_a.py`.*

**How a stream would use the Ethernet.** Since the wire is the limit, a protocol of its own gains little. Without TCP
timestamps the payload rises to 1460 of the 1538 bytes (11.9 MB/s), with UDP to 1472 (12.0 MB/s) and with raw
Ethernet frames to 1500 (12.2 MB/s). Only jumbo frames, which both ends would have to accept at 100 Mbit/s, approach
12.4 MB/s. That is at most 4–6 % more (`DDC_and_hires_implementation_plan.md`, Eq. 13), and TCP's retransmission is
worth more to a gap-free record. The implementation is therefore plain (Figure 46). The FPGA's stream formatter writes numbered
packets through the PCIe DMA into a ring buffer in the RK3399's RAM. A server thread sends them on a TCP connection of
its own, beside SCPI's port 5555, with a socket buffer of a few megabytes for the computer's short stalls and the RAM
ring for long ones (about 92 s per GiB at 11.7 MB/s). The packets' sample counters and overflow counts prove a record
continuous, or show where it is not. At this rate the copies cost the A72 cores nothing worth avoiding. Before a
stream starts, the server should check that the link runs at 100 Mbit/s: a link that came up at 10 Mbit/s carries
only 1.2 MB/s. More than about 12 MB/s needs another port, i.e. the network over the rear USB cable or a USB gigabit
adapter on the front port (below). Upstream now has the same idea for its records: a feature issue of 27 November
asks for a binary waveform stream over TCP beside SCPI, VXI-11 and HiSLIP, for example into ngscopeclient (#635, from
OOS thread msg6413841). Its protocol is still open, and on this port it meets the same 11.7 MB/s.

![Figure 46](figures/flow/mn_5_7_b.png)

*Figure 46. A stream over the Ethernet as the note proposes it (Section 5.7): the FPGA's stream formatter writes numbered packets through the PCIe DMA into a ring buffer in the RK3399's RAM, about 92 s per GiB at 11.7 MB/s, and a server thread sends them on a TCP connection of its own beside SCPI's port 5555, after checking that the link runs at 100 Mbit/s rather than 10 Mbit/s, which carries only 1.2 MB/s. TCP without time stamps, UDP, raw Ethernet frames and jumbo frames would give 11.9, 12.0, 12.2 and about 12.4 MB/s, at most 4–6 % more, so the implementation stays plain TCP. Script: `scripts_archive/flow_main_a.py`.*

**What fits through 40 MB/s, the safe assumption of a USB 2 link.**

- Raw 16-bit samples: $40\ \text{MB/s} / 2\ \text{B} = 20$ MSa/s in total, e.g. one channel at 20 MSa/s or two at
  10 MSa/s (26.7 MSa/s if packed as 12 bits).
- DDC output as complex 16+16-bit samples: 10 MS/s complex, i.e. a 10 MHz wide complex band on one channel, or
  2.5 MS/s complex on each of four channels.
- Lock-in outputs ($X$, $Y$ at kHz rates): negligible.

**With Rigol's FPGA the stream is gapped.** The record–stop–read cycle remains, so "streaming" means blocks with
gaps, at the duty cycle of Eq. (9). A useful arrangement for a 40 MB/s port (Figure 47) is to record two channels at
$R = 2B = 40$ MSa/s with the 20 MHz bandwidth limit on (160 MB/s over PCIe, duty about 65 %, Figure 22). The
processor then filters and decimates properly in software, for example to 5 MSa/s per channel, and sends the result
out at 20 MB/s. The processor then provides the anti-alias filter that the FPGA's divider lacks. Gapless output
needs own gateware (Section 5.3; Figure 48). Its continuous card-to-host stream would leave USB or Ethernet as the
only limit. The link carries of order 800 MB/s by Eq. (15) on four lanes at 2.5 GT/s, the speed that Linux sets
for the RK3399 and that OOS has requested on every boot since 3 December (Section 5.5), as much as two lanes
carried at 5 GT/s. The stock image's endpoint trains only two lanes, which at 2.5 GT/s carry about 410–430 MB/s,
so an own image needs an endpoint that trains all four.

![Figure 47](figures/flow/mn_5_7_h.png)

*Figure 47. A gapped stream with Rigol's FPGA (Section 5.7): two channels recorded at $R = 2B = 40$ MSa/s with the 20 MHz limit on need 160 MB/s over PCIe at a duty cycle of about 65 % (Figure 22), and the processor filters and decimates them, for example to 5 MSa/s per channel, which sends 20 MB/s out over a 40 MB/s USB 2 link. The processor thereby provides the anti-alias filter that the FPGA's divider lacks; gapless output needs own gateware. Script: `scripts_archive/flow_main_a.py`.*

![Figure 48](figures/flow/mn_5_7_i.png)

*Figure 48. Gapless output with own gateware (Section 5.7): an own image's continuous card-to-host stream, of order 800 MB/s by Eq. (15) on four lanes at the 2.5 GT/s that Linux and OOS now set (about 410–430 MB/s on the stock image's two lanes, Section 5.5), would leave USB or Ethernet as the only limit. The maintainer's test images streamed 575–752 MiB/s to the RK3399 at 5 GT/s (Section 6.3). Script: `scripts_archive/flow_main_a.py`.*

**The useful upgrade paths, in order of effort:**
1. Use the rear port's USB device function, which dekajoule/oos added on 2026-11-24 (off by default; Figure 49). Its USBTMC
   path moved a RAW record at 14.4 MB/s, read in pyvisa's requests of 20 KiB. The header bytes of USBTMC cost under
   0.1 %; the round trip that each request needs costs most of the time. Larger requests should give about
   27–39 MB/s with no change on the scope. A streaming bulk interface beside USBTMC, as SDR dongles use it, should
   give about 27–40 MB/s: the ADALM-PLUTO, a Zynq with a Linux gadget like the scope, sustains 26.1 MiB/s that way
   (`DDC_and_hires_implementation_plan.md`, Section 4). No hardware change is needed. In release 0.2.2 (26 November)
   the rear port offers only the network link (ECM or RNDIS, off by default): the USBTMC function was taken out again
   until OOS has a USB product ID of its own, and the maintainer expects it in the next release (pull request #615;
   msg6413267). The 14.4 MB/s above was measured on a development build that had it.
2. Enable the `r8152` driver and put a USB 2 gigabit Ethernet adapter on the front port. That gives about
   30–35 MB/s to a PC, as the MHO900 shows (Figure 50). Only if a test showed the front port to train SuperSpeed, which the MHO900
   data sheet makes unlikely, would a USB 3 SSD or a 2.5 Gbit adapter give a few hundred MB/s.
3. Use the HDMI port as a data output into a USB 3 capture stick, as hsdaoh does from FPGAs: about 248 MB/s at
   1080p60 with no hardware change, if the checks of the next paragraph pass. A capture device that passes 24-bit RGB
   unchanged would give 372 MB/s (paragraph "Capturing the HDMI stream on the PC side").

![Figure 49](figures/flow/mn_5_7_d.png)

*Figure 49. The rear USB device port to a PC (Section 5.7), USB 2 High-Speed with a cap of 53.2 MB/s (Eq. 17), through the gadget functions that dekajoule/oos added on 2026-11-24, off by default: USBTMC moved a 3.75 MB RAW record at 14.4 MB/s in pyvisa's requests of 20 KiB, and requests of 1 MiB should give about 27–39 MB/s with no change on the scope. The rate of the USB network link (RNDIS or CDC ECM) is not reported, and a streaming bulk interface beside USBTMC, as SDR dongles use it, should give about 27–40 MB/s. Script: `scripts_archive/flow_main_a.py`.*

![Figure 50](figures/flow/mn_5_7_f.png)

*Figure 50. A USB Ethernet adapter on the front port (Section 5.7) needs the `r8152` and `usbnet` drivers, which are off in the OOS kernel. A USB 2 gigabit adapter then gives about 30–35 MB/s to a PC, as the MHO900 shows; only a SuperSpeed port, which is unlikely, would allow about 110 MB/s with a gigabit adapter or about 280 MB/s with a 2.5 Gbit adapter. Script: `scripts_archive/flow_main_a.py`.*

**HDMI as a data output.** The fastest way off a DHO800/900 without new hardware may be the HDMI port (Figure 51). The RK3399
drives it from a frame buffer in RAM through its own HDMI transmitter (`dw-hdmi` at ff940000). The transmitter sits
on the second display controller, VOP-big, whose pixel clock comes from a PLL of its own
(`kernel/dts/rk3399-rigol-dho900.dts`), and OOS already sets it up as a second output (`ui/src/drm.rs`). Rigol
specifies HDMI 1.4 (DHO900 data sheet, p. 20). At 1080p60 the port carries
$1920 \times 1080 \times 60 = 124.4$ Mpixel/s of active pixels.

*Someone has done it from FPGAs.* Steve Markgraf's hsdaoh ("High Speed Data acquisition over HDMI", OsmoDevCon 2024
slides) sends data as video into a USB 3 capture stick with the MacroSilicon MS2130. Such sticks are marked "U3"; the
older USB 2 sticks with the MS2109 are too slow. The stick's USB output is fixed to 4:2:2 YUV, 16 bits per pixel, and
it normally sharpens, scales and adjusts colour. Register writes put it into a "transparent" mode that forces
YCbCr 4:2:2 input and switches all of that off. The slides report 102–184 MB/s from small FPGA boards, 156 MB/s of
them from a Zynq-7010. The stick's ceiling is 4K at 18 frames per second,
$3840 \times 2160 \times 2\ \text{B} \times 18 = 298.5$ MB/s. Each line ends in a few status pixels: the line's payload
length, and a magic word, a frame counter and an optional checksum spread over the lines. Blanking is cut to 62
pixels and 4 lines.

*Getting 16 bits per pixel out of an RGB port.* In HDMI's YCbCr 4:2:2 mapping, TMDS channel 1 carries the Y bits 11–4
and channel 2 the C bits 11–4 (slide "HDMI YCbCr 4:2:2 channel mapping"). In RGB the same channels carry G and R. If
the RK3399 sends ordinary RGB888 from a 32-bit frame buffer and the stick is forced to read 4:2:2, the G byte arrives
as Y and the R byte as C. That follows from the mapping but has not been tried. The payload at 1080p60, with 8 status
pixels per line, is $124.4\ \text{Mpixel/s} \times (1 - 8/1920)$ times the bytes per pixel:

| Variant | Bits per pixel | Payload at 1080p60 | Against the Ethernet's 11.7 MB/s |
|---|---|---|---|
| Data only in gray pixels, R = G = B | 8 | 124 MB/s | ×11 |
| Stick forced to 4:2:2, G → Y and R → C | 16 | 248 MB/s | ×21 |
| A lossless RGB 4:4:4 capture device | 24 | 372 MB/s | ×32 |

At 248 MB/s the port carries 124 MSa/s of 16-bit samples, or 62 MS/s of complex 16+16-bit samples, a band of about
50 MHz. It also carries two channels of raw 16-bit records at 40 MSa/s each (160 MB/s), which the stock FPGA's
transfers of Section 5.1 can feed.

![Figure 51](figures/flow/mn_5_7_j.png)

*Figure 51. The HDMI port as a data output (Section 5.7): the A72 cores repack the data into the frame buffer, which the RK3399's VOP-big and its `dw-hdmi` transmitter send at 1080p60, 124.4 Mpixel/s, to a capture device on the PC, in hsdaoh's format with status pixels at the end of every line. Data only in gray pixels carry 124 MB/s, a stick forced to 4:2:2 that reads G as Y and R as C 248 MB/s, and a lossless RGB 4:4:4 capture device 372 MB/s; the 16-bit variant carries 124 MSa/s of 16-bit samples, or two raw channels at 40 MSa/s each from the stock transfers. Nothing is built or tried yet: range compression, the passthrough of G and R, the non-standard pixel clock and error counting must be checked first. Script: `scripts_archive/flow_main_a.py`.*

*What must be checked first:*
- *Range compression.* In mainline `dw-hdmi`, a CEA mode such as 1080p60 is sent as limited-range RGB, with 0–255
  squeezed into 16–235. That would corrupt every data byte. A non-CEA timing such as hsdaoh's reduced blanking (1982
  × 1084 in total, 128.9 MHz) defaults to full range, and so does a sink whose EDID allows a selectable range; the
  MS2130's EDID is writable. Whether OOS's Rockchip 6.12 kernel behaves the same is not checked.
- *The passthrough.* Whether a real stick passes G and R unchanged when it is forced to 4:2:2.
- *The pixel clock.* Whether the Rockchip HDMI driver accepts the non-standard clock; 148.5 MHz is always accepted,
  but it is the CEA mode.
- *Errors and losses.* HDMI pixels carry no checksum, and USB frames that the PC misses are not sent again. Frame
  counters and checksums must therefore show every gap. One hour at 248 MB/s is $7.1\times10^{12}$ bits for a
  bit-error test.
- *The repacking.* Two payload bytes in each 4-byte pixel mean 498 MB/s of frame-buffer writes on the A72 cores, a
  modest load. While it carries data, the port cannot drive a monitor.

A first test needs no FPGA work. Under OOS, fill the HDMI frame buffer with a counter and capture it with the stick in
transparent mode. Then compare the bytes, values 0–15 and 236–255 included, and count frames and bit errors over an
hour. If the frames follow hsdaoh's format exactly, its host library could be used on the PC as it is. The numbers are
in `scripts_archive/hdmi_data_link.py`.

**Capturing the HDMI stream on the PC side.** The 16-bit variant needs only the MS2130 stick that hsdaoh uses (Figure 52). The
24-bit variant needs a capture device that delivers RGB 4:4:4 at 1080p60 to the PC without changing a bit. Whether
such a device can be bought, or has to be built, decides whether 372 MB/s is within reach. At 1080p60 the device must
move $124.4\ \text{Mpixel/s} \times 3\ \text{B} = 373.2$ MB/s in a 3-byte format (RGB24, BGR24),
$124.4 \times 4 = 497.7$ MB/s in a 4-byte format (RGB32, BGR32, XRGB), and $124.4 \times 2 = 248.8$ MB/s in 4:2:2
(YUY2, UYVY). USB 3.0 carries at most 500 MB/s per direction (Eq. 18). Infineon's FX3 bridge moved 450.4 MB/s into a
PC with an Intel host controller and 352.1 MB/s with a Renesas one (AN86947, document 001-86947 Rev. \*D, Table 9,
p. 13). A 3-byte format at 1080p60 therefore takes 83 % of the better host and more than the other can take, and no
4-byte format fits USB 3.0 at 1080p60. A PCIe Gen2 ×1 card has about 400 MB/s of capture DMA (Magewell's figure for
its Pro Capture HDMI), of which RGB24 takes 93 %.

*What can be bought.* The devices that list 24-bit RGB at 1080p60, and the cheap sticks, from the vendors' pages.
Prices are Blackmagic's list prices, or retailer listings seen in search results on 2026-11-25 and not checked on the
shops' pages:

| Device | Link to the PC | 24-bit RGB at 1080p60 | Input, EDID | Linux | Price |
|---|---|---|---|---|---|
| Magewell USB Capture HDMI 4K Pro (32150) | USB 3.2 Gen 2×2, 20 Gbit/s | RGB24 at 1920 × 1080 up to 240, 120 and 60 frames/s on 20, 10 and 5 Gbit/s ports (Magewell KB 0002020002) | 600 MHz receiver, custom EDID | V4L2 | about USD 635 (retailer listing) |
| Magewell Pro Capture HDMI 4K Plus (11150) | PCIe Gen2 ×4, about 1600 MB/s of DMA | BGR24 at 1080p60 and 1080p144 | 594 MHz receiver, custom EDID | yes | about USD 1,170 (retailer listing) |
| Magewell USB Capture HDMI Gen 2 (32060) | USB 3.0 | RGB24 and RGB32 listed, 1080p up to 75 frames/s, "can be limited by the USB bandwidth" | 165 MHz receiver, up to 2048 × 1080 at 60 frames/s 4:4:4, custom EDID | V4L2 | about USD 320 (retailer listing) |
| Magewell Pro Capture HDMI (11040) | PCIe Gen2 ×1, about 400 MB/s of DMA | BGR24 listed, about 80 frames/s at 1920 × 1080 | 225 MHz receiver, custom timings, custom EDID | yes | about USD 530 (retailer listing) |
| Blackmagic DeckLink Mini Recorder HD | PCIe Gen2 ×1 | HDMI input "8-bit RGB 4:4:4 ... in all standards", 1080p60 among them | broadcast standards only | Desktop Video | USD 149 (Blackmagic) |
| Blackmagic DeckLink Mini Recorder 4K | PCIe Gen2 ×4 | HDMI 2.0a input, 4:4:4 up to 12 bit | broadcast standards only | Desktop Video | USD 235 (Blackmagic) |
| MacroSilicon MS2130 or MS2131 stick ("U3") | USB 3.0 | none: the host gets YUYV 4:2:2 only; this is hsdaoh's 16-bit path | EDID writable | libhsdaoh | about USD 20 (not checked) |
| MacroSilicon MS2130S or MS2131S stick ("4K 60Hz U3 PLUS") | USB 3.0 | XRGB and NV12 per the hsdaoh README; the frame rate in XRGB is not known | not documented | libhsdaoh | about USD 20 (not checked) |

Four points qualify the table:
- *No vendor promises bit-exact output.* Every Magewell device lists scaling, colour-format conversion and frame-rate
  conversion. The USB Capture Utility (V3 manual, p. 12) sets the quantization to full (0–255) or limited (16–235)
  range, and the saturation to full, limited or extended (1–254). A neutral path would need RGB input forced to full
  range, RGB24 capture at full range and full saturation, no cropping, and an output size equal to the input. That is
  an inference from the settings, not a documented "bypass" mode, so the counter test of the paragraph above has to
  decide for each device.
- *The frame rate must match.* At 128.9 MHz the reduced-blanking timing runs at
  $128.9\ \text{MHz} / (1982 \times 1084) = 59.9957$ Hz. A capture at 60.000 frames/s then repeats a frame every
  232 s, or drops one if the capture is slower. A pixel clock of $1982 \times 1084 \times 60 = 128.909$ MHz gives
  60 Hz to within the PLL's step, and hsdaoh's frame counter shows any repeat or drop that remains.
- *The DeckLink cards take broadcast standards only.* So they need the CEA timing at 148.5 MHz, and with it the range
  question of the paragraph above. On the Mini Recorder HD a 4-byte RGB format at 1080p60 (497.7 MB/s) would also
  exceed its Gen2 ×1 link; that rests on the DeckLink SDK's 8-bit RGB formats being 4 bytes per pixel, which is not
  checked here.
- *The MS2130S and MS2131S may be the cheapest test of 24 bits.* The hsdaoh README (at `c7681852`) says these
  sticks, available since mid-2025, might allow raw RGB capture and so the use of the third TMDS channel. libhsdaoh
  already holds a register sequence for an RGB transparent mode (`hsdaoh_ms213xs_transparent_mode_rgb`), but nothing
  calls it yet. At 4 bytes per pixel, 1080p60 would exceed USB 3.0, so the usable rate in XRGB is open.

Other devices do not fit this use, according to their vendors' pages and an OBS capture-card guide; apart from AJA's
spec sheet these were not re-read at source for this note. Elgato's 4K60 Pro MK.2 and Cam Link 4K work internally in 4:2:0. AVerMedia's
Live Gamer 4K (GC573) has drivers for Windows only. Epiphan's AV.io HD and HD+ output YUV 4:2:2 only. Datapath's
VisionSC-HD4+ lists RGB 8-8-8 over PCIe Gen3 ×8 but costs about USD 3,000. AJA's KONA HDMI captures 4:2:2 at 10 bit
for USD 1,853 (its spec sheet).

![Figure 52](figures/flow/mn_5_7_k.png)

*Figure 52. Capture devices for the DHO's HDMI data, by class, at 1080p60 (Section 5.7): 4:2:2 needs 248.8 MB/s, a 3-byte RGB format 373.2 MB/s and a 4-byte one 497.7 MB/s, against at most 500 MB/s per direction on USB 3.0, of which an FX3 bridge moved 450.4 MB/s into a PC with an Intel host controller. The MS2130 or MS2131 stick gives the 16-bit path for about USD 20, the MS2130S and MS2131S may be the cheapest test of 24 bits, Magewell's USB Capture HDMI 4K Pro (USB 3.2 Gen 2×2) and Pro Capture HDMI 4K Plus (PCIe Gen2 ×4) carry RGB24 with room to spare, the Pro Capture HDMI (PCIe Gen2 ×1) at 93 % of its DMA, and Blackmagic's DeckLink Mini Recorder HD and 4K take broadcast timings only. Elgato's 4K60 Pro MK.2 and Cam Link 4K, AVerMedia's Live Gamer 4K, Epiphan's AV.io HD and HD+, Datapath's VisionSC-HD4+ and AJA's KONA HDMI do not fit this use; no vendor promises bit-exact output, and none of these devices has been tried with the DHO. Script: `scripts_archive/flow_main_a.py`.*

*What would have to be built, and whether that is needed.* It is not needed for the rate: the 4K Pro and the Pro
Capture HDMI 4K Plus carry 24-bit RGB at 1080p60 with room to spare. Building pays only if no bought device passes
the counter test, or to save money. The options, from least to most work (Figure 53):
- *A single-board computer as the capture device.* Mainline Linux has a driver for the RK3588's HDMI receiver
  (`drivers/media/platform/synopsys/hdmirx/snps_hdmirx.c`, read at torvalds/linux `40212b29`). It takes pixel clocks
  of 20–600 MHz. It picks the output format from the incoming colour format, delivering RGB888 as BGR24 and the
  YCbCr forms as NV24, NV16 and NV12 (function `hdmirx_get_pix_fmt`). It only reports the AVI InfoFrame's
  quantization range (control `rgb_range`) and asks for no conversion. The series' cover letter (v13, Collabora,
  4 Mar 2025) states HDMI 1.4b and 2.0 and testing on a Radxa ROCK 5B, with an example capture of 1920 × 1080 at 60
  in BGR24. The frames land in the board's own RAM, so no USB or PCIe link sits in the path. The board must then
  store or forward 373 MB/s itself; which boards qualify and how fast data leaves them follows after this list.
  Whether the receiver's hardware leaves RGB untouched is not checked.
- *An FPGA board with an HDMI input and PCIe.* NeTV2 (Artix-7, two HDMI inputs, PCIe 2.0 ×4) has open gateware,
  LiteX's HDMI2PCIe, whose Linux driver moves raw UYVY frames (`HowTo-HDMI2PCIe-on-NeTV2`, wiki mirror). Capturing
  RGB means changing that gateware. Whether the board can still be bought is not checked. Boards such as the Digilent
  Zybo Z7 have HDMI inputs, but only Gigabit Ethernet and USB 2 to the PC, so they are slower than the MS2130 stick.
- *A receiver chip and a USB bridge on a board of one's own.* The FX3's parallel port reached at best 394.0 MB/s into
  USB (AN86947, Table 8, pp. 12–13), 95 % of what RGB24 needs, so that design would run at its edge. Infineon's FX20
  receives a 32-bit LVCMOS bus at up to 160 MHz and sends over USB 3.2 Gen 2×2 (data sheet 002-33684 Rev. \*J,
  p. 1). A receiver's 24-bit bus at 148.5 MHz would therefore fit without an FPGA; that is an inference. HDMI receivers
  with such a bus are, for example, the ADV7611 and the IT6801. This is a new circuit board and months of work.

![Figure 53](figures/flow/mn_5_7_l.png)

*Figure 53. Capture hardware that could be built instead of bought (Section 5.7): a single-board computer with the RK3588's HDMI receiver and its mainline driver, an FPGA board with HDMI input and PCIe such as the NeTV2 with LiteX's HDMI2PCIe, or a receiver chip and a USB bridge on a board of one's own, where the FX3's 394.0 MB/s would run at the edge and an FX20 would fit by inference; a Digilent Zybo Z7 is slower than the MS2130 stick. Building is not needed for the rate: it pays only if no bought device passes the counter test, or to save money. Script: `scripts_archive/flow_main_a.py`.*

*Which RK3588 boards can capture, and how fast the data leaves them.* Only the full RK3588 has the HDMI receiver.
In mainline its node sits in `rk3588-extra.dtsi`, which `rk3588.dtsi` includes and `rk3588s.dtsi` does not (both
read at `40212b29`). Boards with the RK3588S, such as Radxa's ROCK 5A and 5C or the Orange Pi 5 and 5B, therefore
have no HDMI input. Among Banana Pi's RK3588 boards, only the BPI-W3 has one; the BPI-M7 has none. Boards with an
HDMI input, from the vendors' pages and the mainline device trees at `40212b29`:

| Board | HDMI input | Ethernet | M.2 M-key slot | Receiver enabled in mainline |
|---|---|---|---|---|
| Banana Pi BPI-W3, sold also as ArmSoM-W3 | HDMI IN 2.0 | one 2.5GbE | one, PCIe 3.0 ×4 | no: its device tree enables neither the receiver nor the USB-C controller, so it needs a device-tree patch or the vendor's kernel |
| Radxa ROCK 5B | micro HDMI, up to 4Kp60 | one 2.5GbE | one, PCIe 3.0 ×4 | yes |
| Radxa ROCK 5 ITX | HDMI IN | two 2.5GbE | one, PCIe 3.0 ×2 (the other two lanes go to a SATA controller, `data-lanes = <1 1 2 2>`) | yes |
| Orange Pi 5 Plus | up to 4Kp60 | two 2.5GbE (RTL8125BG) | one, PCIe 3.0 ×4 | yes |
| FriendlyElec NanoPC-T6 and T6 LTS | standard HDMI, up to 4Kp60 | two 2.5GbE | one, PCIe 3.0 ×4 | yes |

The ArmSoM-W3 page lists the same ports as the BPI-W3; that they are one board is an inference from the identical
lists. The mainline trees of the ROCK 5B, Orange Pi 5 Plus and NanoPC-T6 give the USB-C controller a role switch, so
it can act as a USB device; the second USB 3 controller is set to host only. Other boards with the receiver enabled
in mainline are the ROCK 5B+, 5T, CM3588 NAS kit, Youyeetoo YY3588, LubanCat-5 IO and Vicharak Axon; their ports were
not checked here.

The ways off such a board, against the 373 MB/s of RGB24 at 1080p60 (`scripts_archive/hdmi_data_link.py`; Figure 54):
- *One 2.5GbE port* carries at most $312.5\ \text{MB/s} \times 1448/1538 = 294$ MB/s of TCP payload, the frame ratio
  of Eq. (19). A ROCK 5B sending to a server measured 2.35 Gbit/s, i.e. 294 MB/s (Jeff Geerling's sbc-reviews,
  issue 3, `iperf3 -c` from the board, vendor kernel). That is 79 % of RGB24, so one port carries the 16-bit variant
  (248.8 MB/s, 85 % of the port) but not 24 bits at full rate. Two ports at once would give about 588 MB/s, but no
  measurement of both sending together was found, and the PC needs two ports or a switch with a faster uplink.
- *A 10GbE card in the M.2 slot.* On a ROCK 5B, a Mellanox ConnectX-4 Lx (CX4411A) on an M.2 adapter trained at
  8 GT/s with 2 lanes and carried 9.75 Gbit/s over 10 s in several parallel iperf3 streams (Radxa forum thread
  19680, post 31, 6 Feb 2024). That is 1.22 GB/s, 3.3 times RGB24. The post does not give the direction or the CPU
  load. Earlier cards in the same thread trained only at 2.5 or 5 GT/s, which the author later blamed on the
  adapter's power supply. On a board with one M-key slot the card takes the place of the NVMe drive.
- *The USB-C port as a USB 3.1 Gen 1 device.* No measured rate on the RK3588 was found. Rockchip's USB performance
  guide (V1.1.1, 2020, p. 22) measured the RK3399, whose USB 3 controller is the same Synopsys design, as a
  mass-storage gadget: 250 MB/s read by the PC, 300 MB/s with the small cores off and the big cores fixed at
  1.8 GHz. That is below RGB24, so this route probably carries only the 16-bit variant.
- *PCIe endpoint mode.* The RK3588's PCIe 3.0 controller can act as a root complex or as an endpoint (data sheet
  Rev 1.6, p. 15), and mainline has both the endpoint driver and an overlay for the ROCK 5B
  (`rk3588-rock-5b-pcie-ep.dtso`). In the series' first version, a ROCK 5B in endpoint mode wrote 1,024,000 bytes
  into the host's memory by DMA at 2,106,090 KB/s, about 2.1 GB/s (Niklas Cassel, cover letter of 24 Apr 2024). As an
  NVMe target the same board served 512 KB random reads to the host at 2.82 GB/s (Damien Le Moal, v9 cover letter,
  3 Jan 2025). The board would then look like a PCIe card or an NVMe drive to the PC, 5.6 times or more the rate
  RGB24 needs. It needs a cable from the board's M.2 slot to a PC slot with the transmit and receive pairs crossed
  and separate reference clocks (the overlay's "SRNS" configuration); none of the sources names a cable that can be
  bought.
- *Recording on the board.* A PCIe 3.0 ×4 NVMe drive takes the stream if its sustained write, after its cache is
  full, stays above 373 MB/s; one hour is 1.34 TB. The data then leave the board after the recording.

![Figure 54](figures/flow/mn_5_7_m.png)

*Figure 54. How data leave an RK3588 capture board, against the 373 MB/s of RGB24 at 1080p60 (Section 5.7): one 2.5GbE port carries 294 MB/s of TCP payload, 79 % of RGB24 and enough for the 16-bit variant; two ports together are not measured; a 10GbE card in the M.2 slot carried 1.22 GB/s on a ROCK 5B; the USB-C port as a device probably carries only the 16-bit variant, by the RK3399's 250–300 MB/s; PCIe endpoint mode wrote about 2.1 GB/s but needs a crossed cable that no source names for sale; and an NVMe drive records an hour as 1.34 TB. Boards with the receiver enabled in mainline include the ROCK 5B, ROCK 5 ITX, Orange Pi 5 Plus and NanoPC-T6, while the BPI-W3 needs a device-tree patch and RK3588S boards have no HDMI input. Script: `scripts_archive/flow_main_a.py`.*

Two points from the driver's code (`40212b29`) bear on the DHO's timing. Its sanity check rejects a timing only
when a front porch, sync or back porch is zero, the horizontal sync exceeds 200 pixels, the vertical sync exceeds
100 lines, a porch exceeds 3000, or the active size lies outside 100–5000 (`hdmirx_check_timing_valid`). The
reduced-blanking timing, with 62 pixels and 4 lines of blanking, passes if each of its porches and syncs is at least
one pixel or line. The pixel clock is measured from the TMDS clock, within the 20–600 MHz limits. Nobody was found
to have streamed 1080p60 RGB off such a board, and the driver is young: it was committed in March 2025 and has had fixes
since, for dropped-frame counting (May 2025), detecting a broken interrupt (January 2026), the hot-plug detect hold
time (May 2026) and the pixel clock on the first lock after boot (September 2026), by the commit dates of
`7b59b132ad43`, `57c8d79adf05`, `a813338d910b`, `d1162a5adbb5` and `e8554ac86035`.

The order of tests this suggests:
1. The MS2130 stick for the first test, at 248 MB/s.
2. For 24 bits, the cheap checks: an MS2130S stick in libhsdaoh's unused RGB mode, or an RK3588 board with the
   mainline receiver driver. For the board, the ROCK 5B, Orange Pi 5 Plus or NanoPC-T6 work with mainline as they
   are, and the BPI-W3 needs a device-tree patch. One 2.5GbE port then passes on the 16-bit variant; 24 bits at
   full rate need a 10GbE card in the M.2 slot, PCIe endpoint mode, or recording on the board.
3. If those fail, the Magewell USB Capture HDMI 4K Pro on a 10 Gbit/s port.

**A 2.5GbE-class goal is enough.** The SDR processing computer at the other end may not keep up with more than a
2.5GbE port carries, at most 294 MB/s of TCP payload by Eq. (19)'s frame ratio. The 16-bit variant fills such a
port: its 248.8 MB/s of frame data, status pixels included, is 85 % of it. Two ways deliver it (Figure 55):
- *The MS2130 stick in the processing computer's own USB 3 port.* This is the first test above, a stick of about
  USD 20, with no board and no network in between.
- *An RK3588 board with one 2.5GbE port,* when the computer sits elsewhere on the network. The DHO keeps the same
  frame format, with the data in G and R. The board captures the frames as BGR24, 373.2 MB/s, and drops the unused
  byte before sending, a copy of 248.8 MB/s on its own cores. Its capture only has to pass G and R unchanged, the
  same check as for the stick.

Below that rate the computer sets the pace. Each line's status pixels carry the line's payload length, so the DHO
can send less without changing the video timing. The DDC of an own FPGA image lowers the rate at the source: half
the payload, 124 MB/s, carries 31 MS/s of complex 16+16-bit samples, a band of about 25 MHz. The 24-bit options
above matter only if more than a 2.5GbE port is wanted.

![Figure 55](figures/flow/mn_5_7_n.png)

*Figure 55. Why a 2.5GbE-class goal is enough (Section 5.7): the 16-bit variant's 248.8 MB/s, status pixels included, is 85 % of the 294 MB/s that a 2.5GbE port carries, delivered either by the MS2130 stick in the processing computer's own USB 3 port or by an RK3588 board that captures BGR24 at 373.2 MB/s, drops the unused byte and sends 248.8 MB/s over one 2.5GbE port. Below that rate the computer sets the pace, since each line's status pixels carry its payload length, and an own image's DDC halves the payload to 124 MB/s, 31 MS/s of complex samples, a band of about 25 MHz. Script: `scripts_archive/flow_main_a.py`.*

**Which operating systems hsdaoh runs on.** The hsdaoh README (at `c7681852`) gives Linux first (Figure 56). There it installs
like rtl-sdr, with libusb and libuvc from the distribution and udev rules for access without root. For Windows it
gives a build under MSYS2 (MINGW64), against the author's own fork of libuvc (`steve-m/libuvc`), ending in a zip of
the programs and their DLLs. The repository has no tags, no releases and no build workflow, so on Windows one builds
it oneself. macOS should build, because libusb and libuvc are cross-platform, but the README calls it untested. One
point the README leaves out: libhsdaoh claims the stick's video and HID interfaces through libusb
(`libusb_claim_interface`, interfaces 1 and 4) and streams through libuvc. On Windows, libusb can claim an
interface only if a libusb-compatible driver such as WinUSB is bound to it, so the stick's usual UVC driver would
probably have to be replaced, for example with Zadig. That is an inference from how libusb works on Windows, not
from the README. The repository ships three programs: `hsdaoh_file` records to a file or FIFO, `hsdaoh_tcp` serves
the stream on a TCP socket (port 1234 by default) like `rtl_tcp`, and `hsdaoh_test` checks the rate and the test
counter. No plug-in for an SDR framework was found under the author's account. `hsdaoh_tcp` also gives a way around
Windows: a small Linux machine with a USB 3 port, such as an RK3588 board with the stick in its USB 3 port, runs the
capture and serves the stream over its 2.5GbE port to a processing computer running any system. That route needs
no HDMI input on the board.

![Figure 56](figures/flow/mn_5_7_o.png)

*Figure 56. Where hsdaoh's host side runs (Section 5.7): its README gives Linux first, with libusb, libuvc and udev rules; Windows needs a build under MSYS2 against `steve-m/libuvc` and probably a WinUSB driver bound to the stick, for example with Zadig, which is the note's inference; macOS should build but is untested. A small Linux machine with the stick in its USB 3 port can serve the stream with `hsdaoh_tcp` (port 1234) over 2.5GbE to a processing computer on any system; the other programs are `hsdaoh_file` and `hsdaoh_test`. Script: `scripts_archive/flow_main_a.py`.*

None of these devices has been tried with the DHO. The rates are in `scripts_archive/hdmi_data_link.py`.

**The DHO1000 has the faster ports.** Rigol's DHO1000 data sheet (DSA32106-1110, Sept. 2023, page 18; Figure 57) lists two
USB 3.0 host ports on the front, one USB 3.0 device port on the rear, a 10/100/1000 Base-T LAN port, and a 10 MHz
reference input and output on BNC; the DHO1000U data sheet (DSA42100-1110, Oct. 2023) has the same table. The
DHO1000 belongs to the same board family as the DHO800/900: an RK3399 with the FPGA on PCIe (`docs/protocols/dho1000.md`
of the Mandarancio/oos branch `dho1000`, Section 0). Its rear port is therefore most likely the same first USB
controller, this time with the SuperSpeed lanes routed. That is an inference from the data sheet, not checked on a
unit. On such a unit the caps of this section would change:
- *USB 3.0 to a PC:* 500 MB/s by Eq. (18). The RK3399's device side has not been measured. At 300 MB/s it would carry
  75 MS/s of complex 16+16-bit samples, a band of about 60 MHz.
- *Gigabit Ethernet:* Eq. (19) at ten times the bit rate gives 117.7 MB/s of TCP payload, i.e. 29 MS/s complex.
- *The 10 MHz reference input* lets the sample clock follow a laboratory reference, which no DHO800/900 or MHO900 can
  do (Section 5.12).

Nothing of this has been measured on a DHO1000. Its port (`dho1000` at `71146613`, 2026-11-25) runs on the stock
kernel 4.4.126 and does not touch USB yet; its fastest path so far is the internal record export at 12–20 MB/s
(Section 4a of its document). On a unit, `lsusb -t` with a USB 3 device on a front port, and a bulk transfer from the
rear port, would settle both points.

![Figure 57](figures/flow/mn_5_7_p.png)

*Figure 57. The DHO1000's faster ports, from its data sheet (Section 5.7): a rear USB 3.0 device port, 500 MB/s by Eq. (18), which at 300 MB/s would carry 75 MS/s of complex samples, a band of about 60 MHz; gigabit Ethernet with 117.7 MB/s of TCP payload by Eq. (19), 29 MS/s complex; and a 10 MHz reference input for the sample clock. That the rear port has its SuperSpeed lanes routed is an inference, and nothing of this has been measured on a DHO1000, whose port does not touch USB yet. Script: `scripts_archive/flow_main_a.py`.*

### 5.8 What fits into the XC7Z015: a DDC lock-in and a real-time spectrum analyser

With own images now running (Section 6.3), the practical question is whether demodulation, or even a real-time
spectrum analyser (RTSA), fits into the DHO's FPGA next to what any image must carry. The answer sets how much of the
lock-in idea can live on the scope itself.

**What the maintainer's test images already show** (OOS thread msg6412633 and msg6413267, DHO924S, loaded over JTAG):

| Result | What it means here |
|---|---|
| All 28 ADC lanes captured, ADC test patterns error-free; two channels decoded in hardware | The pin assignment, I/O standards and clocking of the ADC interface are solved for this unit. That was the main obstacle of Section 5.3 |
| Per-core offset correction: spread of the cores' means from about 20 to about 1.3 codes | The interleave offset spurs at multiples of $f_s/8$ scale with that spread, so they drop by $20\log_{10}(20/1.3) = 23.7$ dB |
| PCIe streaming at 575 MiB/s (Gen2 ×2) and 752 MiB/s (Gen2 ×4) | $575\ \text{MiB/s} = 602.9$ MB/s is 60 % of the 1000 MB/s raw ×2 link of Eq. (15); $752\ \text{MiB/s} = 788.5$ MB/s is 39 % of ×4. The maintainer places the limit on the RK3399's side |
| 512 MiB of DRAM unused by the stock image, the DHO900's two extra chips, written at 2.5 GB/s; 64 MiB captured bit-exact | 2.5 GB/s is 1.25 GSa/s in 16-bit words. 64 MiB is 26.8 ms of full-rate signal, and the whole 512 MiB would be 215 ms |
| Edge trigger with a ring buffer, trigger sample placed exactly | A complete minimal acquisition path exists |
| Triggered frames read by OOS over PCIe, a first live picture in a local test build; the ADC configured from the image | The path from the ADC to OOS's screen exists end to end on an own image, in a local test build |
| Open: ADC start-up synchronisation, integration into OOS beyond a local build | The post of 25 November reports a lane alignment that changes from one power cycle to the next; the post of 26 November reports the lanes aligned without saying whether that holds across power cycles |

**The device and the fixed infrastructure.** The XC7Z015 has 46,200 LUTs, 92,400 flip-flops, 160 DSP48E1 slices and
95 block RAMs of 36 kb. In the Zynq family it sits between the 7Z010 and the 7Z020, and it is the only one of the
three with transceivers and a hard PCIe block. Read from DS190 v1.11.1, Table 1 (page 3) and Table 2 (page 4):

| | XC7Z010 | XC7Z015 (DHO800/900) | XC7Z020 |
|---|---|---|---|
| Logic cells | 28 k | 74 k | 85 k |
| LUTs | 17,600 | 46,200 | 53,200 |
| Flip-flops | 35,200 | 92,400 | 106,400 |
| Block RAM | 2.1 Mb (60 × 36 kb) | 3.3 Mb (95) | 4.9 Mb (140) |
| DSP slices (peak, symmetric FIR) | 80 (100 GMAC/s) | 160 (200 GMAC/s) | 220 (276 GMAC/s) |
| PCI Express hard block | none | Gen2 ×4 | none |
| Transceivers | none | 4 GTP, 6.25 Gb/s (CLG485) | none |

So it has 2.6 times the LUTs, twice the DSP slices and 1.6 times the block RAM of the 7Z010, which is the part in
the Red Pitaya STEMlab 125-14 that runs the PyRPL lock-in. Against the 7Z020 it has 87 % of the LUTs, 73 % of the
DSP slices and 68 % of the block RAM. The PCIe block and the transceivers explain Rigol's choice, because they are
the link to the RK3399.

DS190's footnote to Table 2 adds that the Z-7015 in CLG485 is pin-to-pin compatible with the Z-7030 in SBG485. The
Z-7030 is a Kintex-class device with 78,600 LUTs, 400 DSP slices and 265 BRAM36. Swapping the BGA (Figure 58) is only a thought
experiment, though. The Z-7030 in that package has 50 high-range I/Os (1.2–3.3 V) and 100 high-performance I/Os
(1.2–1.8 V only), where the Z-7015 has 150 high-range I/Os. Whether the DHO's bank voltages allow the swap is not
known. It would also need a design for the new part.

![Figure 58](figures/flow/mn_5_8_l.png)

*Figure 58. The thought experiment of swapping the XC7Z015 in CLG485 for the pin-compatible XC7Z030 in SBG485, which has 78,600 LUTs, 400 DSP slices and 265 BRAM36 against 46,200, 160 and 95. In that package 100 of the XC7Z030's 150 I/Os are high-performance banks for 1.2–1.8 V only, where the XC7Z015 has 150 high-range I/Os, so the swap depends on the DHO's bank voltages, which are not known, and it would need a design for the new part (Section 5.8). Script: `scripts_archive/flow_main_b.py`.*

Every own image carries some infrastructure (Figure 59), sized as follows:
- *PCIe DMA.* Xilinx's XDMA is the largest block. AMD's utilization tables (DMA/Bridge Subsystem v4.2, 7-series rows)
  give 13,109–14,318 LUTs, 14,183–15,453 flip-flops and 25–26 BRAM36 plus four BRAM18 at Gen2 ×4 with one channel
  each way. The budget uses the upper row. An open endpoint such as `pcie_7x` (Section 5.6) would be much smaller but
  runs only one lane today.
- *DDR3 memories.* AMD's DS176 gives 14,016 LUTs and 9,019 flip-flops for a 72-bit DDR3 controller. A user report
  puts a ×16 controller at about 14 % of an XC7S50, i.e. 4,560 LUTs, for the acquisition chip. The DHO900's two extra
  chips hang on the processing system's own 32-bit DDR interface, whose controller sits in the processing system with
  dedicated I/Os and shares the memory with the fabric through four high-performance AXI ports (DS190 v1.11.1,
  pp. 8 and 12; Section 6.1). An own image therefore needs no controller for them in the fabric, only write and read
  paths to those ports. What these paths cost has not been estimated; the budget holds their place with the
  7,300 LUTs that a ×32 fabric controller would take, interpolated in data width.
- *Everything else is estimated:* ADC capture and alignment, trigger and read path, registers, generator, and the
  signal-processing blocks below. These are not synthesis results. The totals below, in a table and a figure, are therefore budgets with
  an uncertainty of order ±30 % per block, not reports.

![Figure 59](figures/flow/mn_5_8_a.png)

*Figure 59. The infrastructure that every own image carries: ADC capture and alignment, trigger and read path, registers and generator (estimates, of order ±30 % per block), Xilinx's XDMA at Gen2 ×4 with one channel each way (13,109–14,318 LUTs, 25–26 BRAM36 and four BRAM18; the budget uses the upper row), a ×16 DDR3 controller of about 4,560 LUTs for the acquisition chip, and 7,300 LUTs, the size of a ×32 fabric controller, held for the path through the processing system to the DHO900's two extra DRAM chips. The image's own processing is drawn as one block. A scope image built on this base takes 79 % of the LUTs and 49 % of the block RAM (Section 5.8, Figure 68). Script: `scripts_archive/flow_main_b.py`.*

**A digital down-converter.** At 1.25 GSa/s the fabric sees
$f_s/f_\text{clk} = 1.25\ \text{GSa/s} / 156.25\ \text{MHz} = 8$ samples per clock. Mixing a real sample with a complex local oscillator costs two real multiplications. With
$N_\text{LO}$ oscillators the mixer needs

$$
N_\text{DSP,mix} = 2\,N_\text{LO}\,\frac{f_{s,\text{tot}}}{f_\text{clk}}
= 2 \times 1 \times \frac{1.25\times10^{9}}{1.5625\times10^{8}} = 16 , \tag{20}
$$

where $f_{s,\text{tot}}$ is the total sample rate of all channels together. The count depends only on that total,
not on the channel count. A signal-plus-reference pair at 625 MSa/s each costs the same 16 DSP slices as one
channel at 1.25 GSa/s. The local oscillator is a phase accumulator with eight phase offsets and sine/cosine tables
in block RAM. Sixteen lookups per clock need eight dual-port tables, i.e. eight BRAM18 for 1024-entry tables. A
table addressed by $P$ phase bits truncates the accumulator's phase to those bits, and its largest spur appears
when the phase increment falls halfway between two addresses. The truncated phase then lags the true one by 0 and by
half an address step, $\pi/2^{P}$ rad, in alternate samples. That alternating lag of $\pm\pi/2^{P+1}$ multiplies
the slope of the sine and leaves one spur with an amplitude of $\pi/2^{P+1}$ relative to the carrier, i.e.
$20\log_{10}(\pi/2^{P+1}) = 3.92 - 6.02\,P$ dB:

$$
\text{SFDR}_\text{NCO} = 6.02\,P - 3.92\ \text{dB} = 56.3\ \text{dB for } P = 10,\quad 68.3\ \text{dB for } P = 12 . \tag{21}
$$

A simulation of an ideal table gives these values to 0.002 dB, and spurs 3 dB lower for an increment a quarter step
off (`scripts_archive/dds_truncation_spurs.py`). That is comparable to a 12-bit ADC's own spurs.
The eight products per clock are summed (an 8:1 boxcar, i.e. the
first decimation stage). A CIC decimator then follows, with $N = 5$ stages and rate change $R$. Its registers need

$$
B_\text{out} = B_\text{in} + N\log_2 R = 33 + 5 \times \log_2 1024 = 83\ \text{bits} , \tag{22}
$$

where the input width of 33 bits comes from a 12-bit sample times an 18-bit oscillator word, plus 3 bits for the
eight-term sum. With $R = 1024$ and a final decimate-by-2 compensation filter (Figure 60), each demodulator delivers
$1.25\ \text{GSa/s} / (8 \times 1024 \times 2) = 76.3$ kSa/s complex, about 0.6 MB/s at 2 × 32 bits. That is
negligible for the link. The lock-in's time constant is then set by further filtering, in the FPGA or in software.
One demodulator costs about 18 DSP slices, 6 BRAM36 and 3,300 LUTs.

How many fit depends on the limiting resource, after the infrastructure of the lock-in image (PCIe, ADC capture,
registers, generator: about 19,800 LUTs, 2 DSP, 37 BRAM36):
- DSP slices allow $(160 - 2)/18 = 8.8$ demodulators;
- block RAM allows $(95 - 37)/6 = 9.7$;
- LUTs allow $(46{,}200 - 19{,}800)/3{,}300 = 8.0$.

So about eight demodulators fit at the full 1.25 GSa/s: for example a signal and a reference channel with the
fundamental and three harmonics each, or eight frequencies on one channel. The budget below takes four. If the DSP
slices run at twice the fabric clock (312.5 MHz), the mixer cost halves. Whether that closes timing depends on the
unknown speed grade.

![Figure 60](figures/flow/mn_5_8_b.png)

*Figure 60. One DDC demodulator at 1.25 GSa/s: an NCO with eight phase offsets and sine and cosine tables in eight BRAM18 (56.3 dB SFDR for 10 phase bits in the worst case, Eq. 21), a mixer of 16 DSP slices (Eq. 20), an 8:1 boxcar, a CIC with $N = 5$ and $R = 1024$ (83-bit registers, Eq. 22) and a decimate-by-2 compensation filter, giving 76.3 kSa/s complex, about 0.6 MB/s. Further filtering, in the FPGA or in software, sets the lock-in's time constant. One demodulator costs about 18 DSP slices, 6 BRAM36 and 3,300 LUTs, and about eight fit at the full rate (Section 5.8). Script: `scripts_archive/flow_main_b.py`.*

**A lock-in with its reference.** On S models the generator's DDS is clocked from the same PLL as the ADC, so an
internal reference is exactly known in frequency and phase (Figure 61). An external reference goes into a second channel. The
FPGA then either demodulates it with the same oscillator and forms the ratio of Eq. (6) in hardware (Figure 62), or runs a
digital PLL that steers the oscillator onto it (Figure 63). The PLL costs a second demodulator plus a loop filter. The
generator's DAC (Sections 5.4 and 5.5) can output $X$, $Y$ or a servo signal with sub-microsecond latency.

![Figure 61](figures/flow/mn_5_8_c1.png)

*Figure 61. Lock-in with an internal reference on the S models: the generator's DDS runs from the same PLL as the ADC, so the reference is exactly known in frequency and phase, and the DDS phase serves as the demodulator's local oscillator. It fits, since about eight demodulators of Figure 60 fit at the full rate (Section 5.8). Script: `scripts_archive/flow_main_b.py`.*

![Figure 62](figures/flow/mn_5_8_c2.png)

*Figure 62. Lock-in with an external reference on a second channel, the ratio formed in hardware: signal and reference at 625 MSa/s each are demodulated with one oscillator and divided as in Eq. (6), which stays exact while the offset stays inside the filters' band ($|\Delta| T \lesssim 0.5$ for a boxcar of length $T$, Section 4). The pair costs the same 16 mixer DSP slices as one channel at 1.25 GSa/s by Eq. (20), so it fits (Section 5.8); the dual-phase version near 5 MHz is planned in `Lockin_extref_implementation_plan.md`. Script: `scripts_archive/flow_main_b.py`.*

![Figure 63](figures/flow/mn_5_8_c3.png)

*Figure 63. Lock-in with an external reference and a digital PLL: the reference's demodulator measures its phase, and a loop filter steers the common oscillator onto it, so that the signal's demodulator runs at the reference frequency. The PLL costs a second demodulator plus a loop filter, which fits beside the demodulators of Figure 60 (Section 5.8). Script: `scripts_archive/flow_main_b.py`.*

**A real-time spectrum analyser.** The RTSA here is a down-converter, a decimating filter, an FFT computed on every
sample with overlap, and a density ("persistence") map accumulated in the FPGA (Figure 64). Take a total decimation
$R_\text{tot} = 16$ to $f_{s,c} = 78.125$ MSa/s complex, an FFT length $N = 1024$, a hop of $H = N/2$ (50 % overlap) and a Hann
window (equivalent noise bandwidth 1.50 bins). Then

$$
\begin{aligned}
\text{span} &\approx 0.8\,f_{s,c} = 0.8 \times 78.125\ \text{MHz} = 62.5\ \text{MHz},\\
\text{RBW} &= 1.50\,\frac{f_{s,c}}{N} = 1.50 \times \frac{78.125\ \text{MHz}}{1024} = 114\ \text{kHz},\\
\text{spectra per second} &= \frac{f_{s,c}}{H} = \frac{78.125\times10^{6}}{512} = 152{,}588 ,
\end{aligned} \tag{23}
$$

where the factor 0.8 leaves room for the decimation filter's transition band. A signal is captured in full by at
least one FFT frame, whatever its timing, if it lasts at least $N + H - 1$ samples. That gives the minimum
duration for 100 % probability of intercept (POI):

$$
T_\text{100\,\%} = \frac{N + H - 1}{f_{s,c}} = \frac{1024 + 512 - 1}{78.125\times10^{6}\ \text{s}^{-1}} = 19.6\ \mu\text{s} . \tag{24}
$$

The cost is modest, for four reasons:
- *Overlap comes free.* One pipelined radix-2² FFT engine accepts one sample per clock, twice the decimated data
  rate, so the 50 % overlap needs no second engine. A 1024-point engine has $\log_4 1024 - 1 = 4$ non-trivial
  complex multipliers, i.e. 12 DSP slices. Window and $|X|^2$ add 4.
- *The decimation filter is the larger part.* A five-stage CIC (no multipliers) plus a 48-tap symmetric compensation
  filter on I and Q costs about 24 DSP slices.
- *The density map fits in block RAM.* With 512 frequency columns, 256 amplitude rows and 8-bit counts it needs

  $$
  M = 512 \times 256 \times 8\ \text{bit} = 1{,}048{,}576\ \text{bit} = 28.4\ \text{BRAM36} \rightarrow 29 , \tag{25}
  $$

- *The map's update rate is easy.* It is updated at

  $$
  512 \times 152{,}588\ \text{s}^{-1} = 7.81 \times 10^{7}\ \text{s}^{-1} = 0.5\ \text{per clock at 156.25 MHz} , \tag{26}
  $$

  so one port of the memory suffices. The screen reads the map out at 30 frames/s, i.e. 128 KB per frame, about
  4 MB/s.

![Figure 64](figures/flow/mn_5_8_d.png)

*Figure 64. Real-time spectrum analyser at $R_\text{tot} = 16$: down-converter, five-stage CIC with a 48-tap compensation filter (about 24 DSP slices), one pipelined 1024-point FFT engine with Hann window and 50 % overlap (16 DSP slices), and a 512 × 256 density map of 29 BRAM36 (Eq. 25), updated 0.5 times per clock (Eq. 26) and read out at about 4 MB/s. At $f_{s,c}$ = 78.125 MSa/s it gives 62.5 MHz of span, 114 kHz RBW and 152,588 spectra/s (Eq. 23), with 100 % intercept for signals of 19.6 µs or longer (Eq. 24). As a dedicated image it fits at 77 of 95 BRAM36, limited by block RAM; beside the scope it fits only tightly, with the smaller map (Section 5.8, Figure 68). Script: `scripts_archive/flow_main_b.py`.*

The tighter variant (Figure 65) halves the decimation to $R_\text{tot} = 8$. Then $f_{s,c} = 156.25$ MSa/s, the span is about
125 MHz, RBW 229 kHz, 305,176 spectra/s and $T_\text{100\,\%} = 9.8$ µs. It needs a second FFT engine and a sharper
8:1 polyphase filter. That puts the DSP count near 100–120 of 160 and block RAM near the limit, possible but without
room for much else. Since the DHO's analog bandwidth is 70–250 MHz, a 62.5–125 MHz real-time span, tuned anywhere
in that range by the oscillator, covers a large part of it.

![Figure 65](figures/flow/mn_5_8_e.png)

*Figure 65. The tighter real-time spectrum analyser at $R_\text{tot} = 8$: a sharper 8:1 polyphase filter to $f_{s,c}$ = 156.25 MSa/s and a second FFT engine give about 125 MHz of span, 229 kHz RBW, 305,176 spectra/s and 100 % intercept from 9.8 µs. The two added blocks put the DSP count near 100–120 of 160 and the block RAM near the limit: possible, but without room for much else (Section 5.8). Script: `scripts_archive/flow_main_b.py`.*

**Without 100 % POI.** If the FPGA only sends decimated I/Q and the RK3399 does the FFTs (Figure 66), the span with gap-free
analysis is limited by the processor's sustained FFT throughput $P$ (floating-point operations per second). A
complex FFT costs about $5\log_2 N$ operations per sample, and the overlap multiplies that by $N/H$:

$$
f_{s,c,\max} = \frac{P}{5\log_2 N \cdot N/H} = \frac{P}{5 \times 10 \times 2} = \frac{P}{100} . \tag{27}
$$

The A72 cores' sustained $P$ on this workload has not been measured. If it were $2 \times 10^{9}$ operations per
second, the processor would keep up with 20 MSa/s complex, about 16 MHz of span with full POI. Above that rate it
must skip frames, and the POI for short events falls to roughly the fraction of frames analysed. The FPGA-side FFT
avoids that limit entirely. A middle course also works (Figure 67): the FPGA streams decimated I/Q (4 bytes per complex sample,
312 MB/s at 78 MSa/s, within the measured 575–752 MiB/s), and the RK3399 records it gap-free into its RAM for
later analysis.

![Figure 66](figures/flow/mn_5_8_f.png)

*Figure 66. Spectrum analysis without 100 % intercept: the FPGA sends decimated I/Q and the RK3399 computes the FFTs, so gap-free analysis reaches only $f_{s,c,\max} = P/100$ by Eq. (27), with $P$ the A72 cores' sustained rate, which has not been measured. With $P = 2\times10^{9}$ operations per second that would be 20 MSa/s complex, about 16 MHz of span; above it frames are skipped, and the intercept for short events falls to roughly the share of frames analysed (Section 5.8). Script: `scripts_archive/flow_main_b.py`.*

![Figure 67](figures/flow/mn_5_8_g.png)

*Figure 67. The middle course, which the note says also works: the FPGA streams decimated I/Q at 4 bytes per complex sample, 312 MB/s at 78 MSa/s, within the 575–752 MiB/s measured with own images, and the RK3399 records it gap-free into its RAM for later analysis (Section 5.8). How long a record the RAM holds, and where the later analysis runs, are not stated. Script: `scripts_archive/flow_main_b.py`.*

| Image | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Scope image (PCIe ×4, both DDR3 memories, ADC, trigger, generator) | 36,647 (79 %) | 38,764 (42 %) | 10 (6 %) | 47 (49 %) |
| Lock-in image, 4 demodulators (no deep memory) | 33,018 (71 %) | 40,153 (43 %) | 74 (46 %) | 61 (64 %) |
| Spectrum-analyser image, $R_\text{tot} = 16$ (no deep memory) | 27,818 (60 %) | 34,653 (38 %) | 56 (35 %) | 77 (81 %) |
| XC7Z015 | 46,200 | 92,400 | 160 | 95 |

![Figure 68](figures/fpga_budget_xc7z015.png)

*Figure 68. Estimated share of the XC7Z015 used by possible own images (Eqs. 20–26 and the infrastructure figures
above). (a) Three separate images, all four resources. (b) One image holding several modes, from the table below:
LUTs and block RAM, the two resources that bind. The grey dashed line marks the 85 % taken as the practical limit, the
black one the device's capacity. Script: `scripts_archive/fpga_budget_xc7z015.py`.*

The scope image lands near 80 % of the LUTs (Figure 68a). fumingcaps remarks that the stock image is nearly full, although the
stock image uses only one of the two DDR3 memories counted here; its own logic is therefore larger than the
minimal scope logic of this budget (see below). The lock-in image is limited by LUTs, the spectrum-analyser image by
block RAM, mostly the density map and the PCIe DMA. A lock-in and a spectrum analyser together would fit only with a
smaller PCIe core or a smaller density map. They are better built as separate images, switched like the stock one (Figure 69).

![Figure 69](figures/flow/mn_5_8_h.png)

*Figure 69. Three separate own images, each of which fits: a scope image at 79 % of the LUTs and 49 % of the block RAM, a lock-in image with four demodulators at 71 % and 64 %, and a spectrum-analyser image at $R_\text{tot} = 16$ at 60 % and 81 % (Section 5.8, Figure 68). A switch unloads the PCIe drivers, loads the image by JTAG or by `BOOT` from a flash slot, reloads the drivers and repeats the cold boot, which costs about 5–15 s and a restart of the acquisition (Section 5.3). Script: `scripts_archive/flow_main_b.py`.*

**Several modes in one image.** Switching between separate images takes about 5–15 s (Section 5.3), while modes
inside one image switch with a register write. The table below adds processing blocks to a minimal scope part (Figure 70): the
PCIe DMA, one ×16 DDR3 controller as in the stock image, ADC capture, trigger and read path, registers, and the
generator's DDS with arbitrary memory and modulation (1,000 LUTs, 2 DSP slices and 6 BRAM36, Section 5.9). Every row
therefore already carries the generator. Unlike the scope image above, the scope part leaves out the path to
the two extra DRAM chips.
- A demodulator is one DDC front end plus one lock-in back end. The PID servo is the entry of Section 5.9's resources
  table, from a demodulator to the DAC.
- The smaller density map holds 256 columns by 128 rows of 8-bit counts,
  $256 \times 128 \times 8\ \text{bit} = 262{,}144\ \text{bit}$, i.e. 7.1, rounded up to 8 BRAM36, against 29 for the
  full map of Eq. (25). Both maps add 2 BRAM36 for the traces.
- I take about 85 % of the LUTs or of the block RAM as the practical limit for placement and timing closure at
  156.25 MHz. That is a rule of thumb, not a property of these designs. With ±30 % per block, a verdict can move by
  one class.

| One image holding | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| Scope part (×16 memory, generator DDS) | 29,382 (64 %) | 34,090 (37 %) | 10 (6 %) | 45 (47 %) | fits |
| + 2 demodulators | 35,982 (78 %) | 42,090 (46 %) | 46 (29 %) | 57 (60 %) | fits |
| + 2 demodulators + PID servo | 36,582 (79 %) | 42,890 (46 %) | 50 (31 %) | 57 (60 %) | fits |
| + 4 demodulators | 42,582 (92 %) | 50,090 (54 %) | 82 (51 %) | 69 (73 %) | over the limit (LUTs) |
| + RTSA, 512 × 256 map | 38,382 (83 %) | 45,790 (50 %) | 66 (41 %) | 91 (96 %) | over the limit (block RAM) |
| + RTSA, 256 × 128 map | 38,382 (83 %) | 45,790 (50 %) | 66 (41 %) | 70 (74 %) | tight |
| + 2 demodulators + RTSA, 256 × 128 map | 44,982 (97 %) | 53,790 (58 %) | 102 (64 %) | 82 (86 %) | over the limit (LUTs) |

So a scope with a small lock-in fits in one image, two demodulators and a PID servo to the generator included, and
its modes switch at once. A real-time spectrum analyser fits beside the scope only with the smaller map, and tightly.
All three together do not fit. The spectrum analyser then stays a separate image, or the modes are swapped by partial
reconfiguration (Section 5.3). The scope part is the minimal one: the stock image also carries units such as hardware
averaging, the FIR filter, segmented memory with timestamps (Section 2.3) and the Bode I/Q unit (Section 4), and a
scope image that keeps them leaves less room.

![Figure 70](figures/flow/mn_5_8_i.png)

*Figure 70. Several modes in one image, switched by a register write: the minimal scope part (PCIe DMA, one ×16 DDR3 controller, ADC capture, trigger and read path, registers and the generator's DDS with arbitrary memory and modulation) with optional demodulators, a PID servo to the DAC and a real-time spectrum analyser. Against the 85 % practical limit of Section 5.8, the scope part alone fits (64 % of the LUTs, 47 % of the block RAM), with two demodulators it fits (78 %, 60 %), with two demodulators and a PID servo it fits (79 %, 60 %), with four demodulators it is over the limit in LUTs (92 %), with the RTSA's 512 × 256 map over the limit in block RAM (96 %), with the 256 × 128 map tight (83 %, 74 %), and with two demodulators plus that RTSA over the limit in LUTs (97 %). Script: `scripts_archive/flow_main_b.py`.*

A dedicated spectrum-analyser image is planned in a separate note, `RTSA_implementation_plan.md`. It budgets the
image without a scope part, and it sets out two ways of building the intensity-graded display: the density map in
the FPGA's block RAM, or on the RK3399. It also lists the measurements that will decide between them, and orders the
work into steps with a check for each.

A gap-free time tagger, with a preview of the detected edges running at the same time, is planned in a second note,
`Time_tagging_implementation_plan.md`. It counts each of its blocks item by item with stated rules for LUTs,
flip-flops, DSP slices and block RAM (its Section 6.1). By that count, a four-channel tagger with histograms and
waveform snippets fits beside the scope part of this section at about 77 % of the LUTs and 75 % of the block RAM.

A third note, `DDC_and_hires_implementation_plan.md`, plans a DDC receiver and an oversampling high-resolution
digitizer running at the same time, and the limits of every way out: the DAC, the FPGA-side DDR3, the RK3399's RAM,
and LAN or USB. Counted the same way, a narrowband DDC takes 3,250 LUTs, 18 DSP slices and 5.5 BRAM36, close to the
3,300 LUTs, 18 DSP slices and 6 BRAM36 estimated above. Beside the scope part, two DDCs with the DAC output, or the
four-channel digitizer, fit, but not both. Several narrowband DDCs can share one wideband front, which keeps aliases at
least 62 dB down at every output rate; with a real front at 0 Hz the lock-in image then needs 74 % of the LUTs instead
of 79 %, for channels up to 22–29 MHz (its Section 6.6, with `scripts_archive/dhr_shared_front.py`). A stream from
the host to the generator's DAC costs about 2,200 LUTs and 8.5 BRAM36 in a lock-in image, and makes the DDC receiver a
transceiver at 73 % (its Section 6.7, with `scripts_archive/dac_stream_budget.py`). Many frequencies on one input need
no oscillator per frequency at the full rate: after the shared front, one back end shared in time serves $M$
frequencies within a window $W$ with $MW \approx 62.5$ MHz, e.g. 32 below 1.95 MHz or 512 below 122 kHz, and after a
channelizer $M$ channels anywhere with IF bands $B$, $MB \approx 25$ MHz; block RAM for their states ends it at about
512 per image (its Section 6.8, with `scripts_archive/dhr_multifreq.py`).

**One image per feature, each with a basic preview scope.** Every feature fits more easily, and with more of its
blocks, in an image of its own; what it then lacks is a view of the signal. A basic preview scope gives that: an edge
trigger on one channel, a record of 16 k samples of all channels in block RAM (13.1 µs at the full rate), decimation
by keeping one sample in $N$ or the minimum and maximum of $N$, and the clock count at the trigger, read by the host
through the DMA and drawn by OOS. Counted item by item (`DDC_and_hires_implementation_plan.md`, Section 6.4, with
`scripts_archive/preview_scope_budget.py`), it takes 1,750 LUTs, no DSP slice and 5.5 BRAM36, against the 10,564
LUTs, 10 DSP slices and 14 BRAM36 that the scope part above adds to a dedicated image's infrastructure. With the
preview, the time tagger with all its blocks takes 60 % of the LUTs, a lock-in with four DDCs and the DAC output 79 %,
and the high-resolution digitizer with DDR3 capture and the DDC receiver that saves to the DDR3 or streams to the host,
68 % each. The DDC receiver and the
digitizer together fit at 79 % once the digitizer's adders move into DSP slices. The price is the switch between
images, 5–15 s and a restart of the acquisition (Section 5.3). A common shell of ADC capture, DMA, stream formatter
and preview keeps the images alike, and partial reconfiguration of the feature's region could later make a switch
quick.

**High resolution inside the scope image.** The high-resolution digitizer does not need an image of its own. A filter
between the ADC capture and the scope part's record writer changes only what the writer receives, so the scope's
triggers, its segmented frames with their time stamps, the DMA and the display stay as they are (Section 5.14 in
full, and `DDC_and_hires_implementation_plan.md`, Section 6.5). The minimal filter is
a boxcar, the moving average that oscilloscopes call high resolution: it needs adders only, 1,300 LUTs and no DSP
slice, and gains $10\log_{10}R$ in SNR, i.e. 11.9 effective bits at $R = 256$ (4.88 MSa/s) in the one-channel mode.
With it the scope image takes 66 % of the LUTs, or 74 % if the segmented memory and the stock trigger types have to be
added to the scope part's round estimate. Its weakness is aliasing near half the output rate, where a component folds
back with only about 4 dB of attenuation. The full digitizer chain in the same place fits too: 75 %, or 82 % with those
additions and 75 % again once its adders move into DSP slices. A filter with multipliers at the ADC rate would not be
minimal, since it takes about 55 DSP slices for 60 dB whatever the decimation. Fed with the filtered words, the trigger
gains sensitivity as the noise falls, as in Rohde & Schwarz's HD mode, for 450 LUTs more. Rigol's DHO1000 and MHO900
offer a high-resolution acquisition mode of 14 or 16 bits, but on the DHO1000 it is one of five modes of which one is
selected at a time, so it excludes UltraAcquire (DHO1000 User Guide, p. 54).

**A lock-in with an external reference on a second channel.** A fourth note, `Lockin_extref_implementation_plan.md`,
works out the external reference of the paragraph "A lock-in with its reference" above, for a dual-phase lock-in
near 5 MHz. Any two channels run at 625 MSa/s each. Signal and reference pass through identical chains whose
oscillators start together, and the reference's own angle, taken from its chain's output, is removed from the signal,
so the oscillator only has to stay inside the band; a crossing counter and a frequency-locked loop keep it there, and
the result does not depend on that loop. The reference must be free of its image at $-2f_r$ before its angle is
taken, which limits the chain's output rate to about $3.3 f_r$; with a wider chain the quadrature output is lost, as a
model of the chain shows. By OOS's reading of the ADC's core mapping the two channels sample 0.8 ns apart, 1.44° at
5 MHz, which the phase calculation removes. $X$ and $Y$ come at up to 4.88 MSa/s, with time constants from 0.41 µs.
In 1 Hz the white floor lies 134 dB below full scale, and the ADC side's input noise is 0.61 nV/√Hz per mV/div in the
two-channel mode, while the front end's own noise on the sensitive ranges is not measured. For a narrowband
measurement the choice of front matters little below about 28 MHz: two narrowband chains reject a line within 1 kHz
of their nulls by 103 dB at any reference frequency, while the real front at 0 Hz folds lines at
$156.25\ \text{MHz} \pm f_r$ exactly onto the measurement, 144 dB down at 5 MHz but only 31 dB at 50 MHz. The plan
therefore takes the narrowband chains, which reach the front end's bandwidth; as an image of its own with the preview
scope the lock-in then needs 69 % of the LUTs, or 73 % with the real front for wide records below 28 MHz.

**How the own images would be organised.** A fifth note, `Own_images_organisation_plan.md`, sketches how the images
of the four plans would be built: one image per feature on the mainline platform, with the ADC capture and its
equalization, the PCIe DMA and the DDR path taken from the maintainer's own image once it is public, and the stream
formatter, the preview scope, the DAC stage and AUX OUT written once for every image. It fixes the interfaces between
these parts (eight 12-bit samples per 156.25 MHz clock into every feature core, 64-bit words into the formatter,
numbered packets to one parser on the RK3399), shows where the clock domains would cross, keeps the correction of the
analog response in each feature's compensation filter until mainline equalizes at the full rate, and orders the work
so that models, interfaces, cores simulated alone and the host's parser come first while the images wait for the
mainline image.

**On the MHO900** the same arithmetic has more room, wherever an XC7K160T is fitted (hardware codes 1 and 8–11): 600
DSP slices, 325 BRAM36 and 101,400 LUTs (DS180). At 4 GSa/s and a 250 MHz fabric clock there are 16 samples per
clock, so a demodulator's mixer costs 32 DSP slices by Eq. (20). An RTSA with $R_\text{tot} = 16$ would run at
$f_{s,c} = 250$ MSa/s, giving about 200 MHz of span and
$T_\text{100\,\%} = 1535/2.5\times10^{8}\ \text{s}^{-1} = 6.1$ µs. On the FMK230T boards this needs Fudan's tools (Section 5.6).
With 2.2 times the XC7Z015's LUTs, 3.4 times its block RAM and 3.75 times its DSP slices, one image holding scope,
lock-in and spectrum analyser together is plausible there (Figure 71); it has not been estimated block by block for 16 samples
per clock.

![Figure 71](figures/flow/mn_5_8_m.png)

*Figure 71. The same arithmetic on an MHO900 with an XC7K160T (hardware codes 1 and 8–11; 101,400 LUTs, 600 DSP slices, 325 BRAM36): at 4 GSa/s and a 250 MHz fabric clock a mixer costs 32 DSP slices by Eq. (20), and an RTSA at $R_\text{tot} = 16$ runs at 250 MSa/s with about 200 MHz of span and $T_{100\,\%}$ = 6.1 µs. One image holding scope, lock-in and spectrum analyser is plausible there but has not been estimated block by block, and the FMK230T boards need Fudan's tools (Sections 5.6 and 5.8). Script: `scripts_archive/flow_main_b.py`.*

### 5.9 A DDS on the generator's DAC: reference, stimulus and servo output

A lock-in is most useful with its own excitation and an analog output. On the DHO's S models the FPGA drives the
generator's AD9744, a 14-bit DAC rated to 210 MSa/s, at one sample per 156.25 MHz clock (Section 5.4). An own image
can put its own DDS there, clocked from the same PLL as the ADC. That makes it phase-coherent with the
demodulators of Section 5.8 by construction.

**Resolution, spurs and range.** With a $B$-bit phase accumulator the frequency step is

$$
\Delta f = \frac{f_\text{clk}}{2^{B}} = \frac{156.25\ \text{MHz}}{2^{48}} = 5.6\times10^{-7}\ \text{Hz} \tag{28}
$$

for $B = 48$; the stock DDS, with $2^{52}$ steps per cycle in a 56-bit register (`afg.md`, section 2.3), has
$3.5\times10^{-8}$ Hz. Two effects limit the purity of the sine. A table addressed by $P$ phase bits puts its
largest truncation spur $6.02\,P - 3.92$ dB below the carrier, for a phase increment halfway between two addresses
(Eq. 21). The DAC's 14 bits set a quantisation noise floor at $6.02 \times 14 + 1.76$ dB below full scale:

$$
\text{SFDR}_\text{table} = 6.02\,P - 3.92\ \text{dB} = 74.3\ \text{dB}\ (P = 13),\ 80.4\ \text{dB}\ (P = 14);\qquad
\text{SNR}_\text{DAC} = 86.0\ \text{dB} . \tag{29}
$$

$P = 13$ is the stock 8192-entry table; $P = 14$ is a 4096-entry quarter-wave table, which fits in one BRAM36. On
the frequency grid $f = m\,f_\text{clk}/2^{P}$ the increment is a whole number of addresses, and the table adds no
truncation spur. The DAC's data sheet gives an SFDR of 73–80 dBc for tones of 10–21 MHz and an SNR of 70–77 dB at
125–165 MSa/s (Section 5.11). In the worst case the stock table therefore limits about as much as the DAC, and with
the quarter-wave table the DAC limits. The usable range and the first image follow from the clock:

$$
f_\text{out} \le 0.4\,f_\text{clk} = 62.5\ \text{MHz},\qquad f_\text{image} = f_\text{clk} - f_\text{out} = 96.25\ \text{MHz at}\ f_\text{out} = 60\ \text{MHz} . \tag{30}
$$

The hold droop of the DAC, $|\operatorname{sinc}(\pi f_\text{out}/f_\text{clk})|$, is $-0.24$ dB at 20 MHz and $-2.2$ dB
at 60 MHz. The FPGA can pre-compensate it in the amplitude word. OOS caps the output at 60 MHz, and the factory
flatness tables end at 25 MHz (Section 5.4). At 60 MHz the first image is only about 45 dB below the carrier, because
the reconstruction filter's stop band begins near 96 MHz (Section 5.11).

**How good the analog output is.** Eqs. (28)–(30) describe the digital side only. Behind the DAC sits a full
arbitrary-generator chain, DC-coupled throughout (Section 5.11): a ninth-order elliptic reconstruction filter, an
AD8009 difference amplifier, relay-switched π attenuators of 10, 20 and 20 dB, and a THS3095 output amplifier with a
gain of 10.09. Its parts would allow about −150 dBc/Hz of white noise at full scale (Eqs. 40–41) and, by their data
sheets, harmonics of −60 to −70 dBc. Rigol specifies far less, as typical values: −40 dBc for harmonics and for spurs, THD below 1 % and an
S/N of 40 dB (DHO900 data sheet DSA37101-1110, p. 17). Why the two differ has not been measured. What OOS has
observed on a DHO924S (`docs/protocols/afg.md` §14, `docs/protocols/adc-mode.md` §6.1):
- In the generator-to-ADC test the harmonics sit at about −49 dBc, and they cannot be split between generator and
  ADC (Section 5.10).
- The response is flat within ±0.2 dB to 2.6 MHz but rises to +1.3 dB at 20 MHz, where both filters are still flat.
  The factory flatness table ends at 25 MHz.
- The output's middle steps by about 85 mV where the gear changes at 2 Vpp.
- With the output on, a few per cent of the frames at 100 ns/div carried bursts of about 89 MHz at about 40 mV.

The output's noise density, its distortion versus frequency and its settling have not been measured with an
external analyser. Until they are, Rigol's −40 dBc and 40 dB are the figures to plan with. The output is adequate
wherever the result is a ratio against a channel that sees the same stimulus: frequency response, lock-in
excitation, network analysis. There the stimulus's amplitude and phase errors divide out, and synchronous detection
rejects its harmonics. It is also adequate as a modulation source, for example Pound–Drever–Hall sidebands, and as a
slow servo output, where purity matters little. It is questionable as a low-noise actuator drive for a fast lock, or
as a clean stimulus for distortion measurements, where its own noise and harmonics enter the result directly. There
an external attenuator, filter or low-noise buffer would be needed, unless a measurement shows that the parts'
figures are reached.

**Predistortion against the harmonics.** Where the stimulus's harmonics do matter, the DDS can play a sine with small
harmonics of the opposite sign added, found by measuring the output with the scope's own channels behind a diplexer
that takes out the fundamental. With the stock FPGA this is an uploaded arbitrary table. The 14-bit DAC does not set
the limit: on the frequency grid $f = m\,f_\text{clk}/8192$ with odd $m$, the table's rounding leaves about −122 dBc
per harmonic. The limits are the scope's own harmonics, which a direct loopback would copy into the generator with
the opposite sign, and the generator's drift between calibrations. `Generator_predistortion_plan.md` works this out.
It also finds, as Eq. (29) states, that the stock table's 13-bit address gives spurs, not harmonics, of up to −74 dBc
for the worst phase increment, and none on that grid.

**What coherence buys.** ADC and DAC run from one PLL, so the excitation frequency is an exact rational multiple of
the sample rate. If both are started together in the FPGA, the DDS phase is known for every ADC sample. A demodulator
can then use the same phase accumulator as its local oscillator, and no reference channel is needed. What remains
unknown is the fixed delay of DAC, output stage, cable and front end. A through measurement calibrates it once, as a
complex correction per frequency. This enables four things:
1. **An internal-reference lock-in** (Figure 72), single- or multi-tone. Each further tone costs about one DSP slice for its
   amplitude and shares the sine table through the second BRAM port.
2. **A coherent frequency-response analyser.** The FPGA steps the DDS and demodulates input and output channels
   together (the ratio of Eq. 6; Figure 73), with the same integration time $T$ at every point, instead of the five periods of
   the OOS Bode plot (Eq. 4). With $T = 1$ ms and 0.2 ms of settling per point, 200 points take 0.24 s. The settling
   needed depends on the device under test. The stock Bode function takes about 0.1 s per point (Section 3.5).
3. **A tracking generator for the spectrum analyser** of Section 5.8 (Figure 74): a DDS swept, or a multi-tone comb, in step with
   the spectra. That gives scalar or, with the demodulators, vector network analysis up to 60 MHz.
4. **A servo output.** A demodulator feeds a PID controller in the FPGA (Figure 75), which drives the DAC as a DC level or as a
   modulation. The latency is

   $$
   \tau \approx \frac{N_\text{pipe}}{f_\text{clk}} + \tau_\text{DAC} + \tau_\text{out} = \frac{40}{156.25\ \text{MHz}} + \tau_\text{DAC} + \tau_\text{out} = 0.26\ \mu\text{s} + \tau_\text{DAC} + \tau_\text{out} , \tag{31}
   $$

   where $N_\text{pipe} = 40$ pipeline cycles through demodulator, filter and controller is my estimate. The delays
   of the DAC, $\tau_\text{DAC}$, and of the output stage, $\tau_\text{out}$, are not measured. From the traced
   circuit they add up to roughly 0.02 µs, mostly the 13 ns of the two filters (Section 5.11). The output-stage
   relays must not switch while the loop runs (Section 5.4). The analog offset path covers ±2 V or ±5 V, but it is
   filtered at 4 Hz, so a servo's own DC belongs in the DAC codes.

![Figure 72](figures/flow/mn_5_9_b.png)

*Figure 72. Internal-reference lock-in: ADC and DAC run from one PLL, so the DDS phase is known for every ADC sample and the demodulator uses the same phase accumulator as its local oscillator, without a reference channel. The fixed delay of DAC, output stage, cable and front end is calibrated once by a through measurement, as a complex correction per frequency; the note does not say where it is applied, and the figure puts it in software. It fits, each further tone costing about one DSP slice (Section 5.9). Script: `scripts_archive/flow_main_b.py`.*

![Figure 73](figures/flow/mn_5_9_c.png)

*Figure 73. Coherent frequency-response analyser: the FPGA steps the DDS and demodulates the input and output channels together, forming the ratio of Eq. (6) with the same integration time $T$ at every point. With $T$ = 1 ms and 0.2 ms of settling, 200 points take 0.24 s, against about 0.1 s per point for the stock Bode function (Sections 3.5 and 5.9); the settling needed depends on the device under test. Script: `scripts_archive/flow_main_b.py`.*

![Figure 74](figures/flow/mn_5_9_d.png)

*Figure 74. Tracking generator for the spectrum analyser of Figure 64: a DDS swept, or a multi-tone comb, in step with the spectra gives scalar network analysis up to 60 MHz, and vector analysis with the demodulators (dotted path). A sine-only tracking generator takes the spectrum-analyser image's block RAM from 77 to 78 of 95 BRAM36, and one with an arbitrary memory to 86, which is tight (Section 5.9). Script: `scripts_archive/flow_main_b.py`.*

![Figure 75](figures/flow/mn_5_9_e.png)

*Figure 75. Servo output: a demodulator feeds a PID controller in the FPGA (+600 LUTs, +4 DSP slices), which drives the DAC as a DC level or as a modulation and closes the loop through the plant. By Eq. (31) the latency is 40 pipeline cycles, 0.26 µs (an estimate), plus about 0.02 µs for DAC and output stage, mostly the 13 ns of the two filters (Section 5.11); the delay from the input socket into the fabric is not measured. The output relays must not switch while the loop runs, and the servo's own DC belongs in the DAC codes (Section 5.9). Script: `scripts_archive/flow_main_b.py`.*

**Resources** (estimates, in the units of Figure 68):

| DDS variant | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| Single tone: 48-bit phase accumulator, quarter-wave table (4096 × 16 bit), amplitude and offset (Figure 76) | 300 | 400 | 1 | 1 |
| Lower spurs: Taylor correction of the truncated phase | +150 | +150 | +1 | 0 |
| Arbitrary-waveform memory, 16384 × 16 bit = 262,144 bit = 7.1 BRAM36 | +200 | +200 | 0 | +8 |
| AM, FM, PM from a second DDS | +300 | +400 | +2 | +1 |
| Each further tone of a multi-tone excitation | +150 | +200 | +1 | +0.5 |
| PID servo from a demodulator to the DAC | +600 | +800 | +4 | 0 |
| Host-fed waveform through the PCIe DMA's host-to-card channel, FIFO in block RAM | +500 | +600 | 0 | +4 |

The cost is small against the 160 DSP slices and 46,200 LUTs. The lock-in image of Figure 68 already carries a
generator line with arbitrary memory and modulation (1,000 LUTs, 2 DSP, 6 BRAM36). A PID servo adds 4 DSP slices to
it. Adding a sine-only tracking generator to the spectrum-analyser image takes its block RAM from 77 to 78 of 95.
With an arbitrary memory it would reach 86, which is tight. Full-rate host streaming needs the DDR FIFO of Section
5.5 unless the driver keeps its transfers queued ahead; the DDC plan's Section 6.7 counts both cases.

![Figure 76](figures/flow/mn_5_9_a.png)

*Figure 76. Own DDS on the S models' AD9744: a 48-bit phase accumulator at 156.25 MHz with steps of $5.6\times10^{-7}$ Hz (Eq. 28), a quarter-wave table in one BRAM36 with a table SFDR of 80.4 dB in the worst case (Eq. 29), and amplitude and offset, for 300 LUTs, 1 DSP slice and 1 BRAM36, with tones up to 62.5 MHz (Eq. 30). The dotted blocks are the variants of the resources table: Taylor correction (+1 DSP), an arbitrary memory of 16384 × 16 bit (+8 BRAM36), AM, FM and PM from a second DDS (+2 DSP, +1 BRAM36) and each further tone (+1 DSP, +0.5 BRAM36). The DAC limits the purity before the table, at 73–80 dBc SFDR by its data sheet (Sections 5.9 and 5.11); where its clock comes from is not known, so the PLL is drawn to the DDS only. Script: `scripts_archive/flow_main_b.py`.*

**What is still missing for the DHO.** The maintainer's report covers the ADC, PCIe, memory and trigger, but not the
DAC (Section 6.3). An own image also needs the FPGA pins that drive the DAC's 14 parallel data lines, and it needs to
know where the DAC's single-ended clock comes from. Both reach the generator board on its connector J1 (Section 5.11).
The relays and the output stage's supply are on the RK3399's GPIOs, which OOS already drives. Only the S models (DHO914S, DHO924S) carry the
DAC.

**On the MHO900** the generators are DDS blocks in the acquisition FPGA, verified under OOS (Section 7.1). They
have a phase step referenced to 250 MHz, 16384-sample memories and two channels. With a 48-bit accumulator the step
would be $250\ \text{MHz}/2^{48} = 8.9\times10^{-7}$ Hz. The DAC38J82 takes its data over JESD204B, so an own image
needs a JESD204B transmitter (Figure 77). LiteJESD204B, an open link layer originally written for DACs, is one candidate. The
generator option is rated to 100 MHz (AFG100).

![Figure 77](figures/flow/mn_5_9_f.png)

*Figure 77. Own generator on the MHO900: two DDS with 48-bit accumulators would step by $8.9\times10^{-7}$ Hz at 250 MHz, playing 16384-sample memories into the option board's DAC38J82 and THS3491, rated to 100 MHz with AFG100. The DAC takes its data over JESD204B, so the design is conditional on a JESD204B transmitter in the own image, for which LiteJESD204B is one candidate (Section 5.9). Script: `scripts_archive/flow_main_b.py`.*

### 5.10 Against a Red Pitaya: ENOB, noise and the front end

The comparison that matters is with the Red Pitaya STEMlab 125-14. It has two 14-bit inputs at 125 MSa/s, two 14-bit
outputs, a Zynq-7010 and the open PyRPL lock-in. For a lock-in the decisive figures are the noise density at the
reference frequency and the dynamic reserve, more than the ENOB itself. This subsection collects what is measured
for the DHO.

**Measured on a DHO924S** (OOS `docs/protocols/adc-mode.md` §6.1, 2026-11-21; Figure 78). The source was the built-in generator,
1.6 Vpp on CH1 at 0.25 V/div, 1 channel at 1.25 GSa/s, with the cores' offsets matched:

| Frequency | SINAD | ENOB at the signal's level | ENOB referred to full scale | Noise | Harmonics | Largest core spur |
|---|---|---|---|---|---|---|
| 1 MHz | 44.6 dB | 7.1 bits | 7.6 bits | −46.5 dBc | −49.1 dBc | −67.9 dBc (gain) |
| 10 MHz | 46.4 dB | 7.4 bits | 7.9 bits | −49.3 dBc | −49.5 dBc | −69.0 dBc (gain) |
| 50 MHz | 35.2 dB | 5.6 bits | 6.0 bits | −35.3 dBc | −57.8 dBc | −55.2 dBc (timing) |

$\text{ENOB} = (\text{SINAD} - 1.76)/6.02$. Full scale is $65536/7500 = 8.74$ divisions, so the 1.6 Vpp sine sits
at $-2.7$ dBFS, which adds 0.45 bit when the ENOB is referred to full scale. The OOS authors find that the cores do
not limit SINAD; noise does. Section 5.13 shows that this noise is the scope's own, about −50 dBFS per sample.
A clipped trace shows the same full scale from the other side: a sine larger than the screen at 2 V/div with a 10×
probe reads 17.476 Vpp under OOS 0.2.3, i.e. $17.476/2 = 8.74$ divisions, whatever its amplitude (issue #663,
28 November). Since 1 December OOS marks such values as the stock firmware does (pull request #727, commit
`bb68ef62`): a Max or Min within half a code of the end words 0 or 65,535 marks the trace as clipped, and a
measurement the clip spoils reads `----` on the screen and 9.9E37 over SCPI. On a DHO804 the stock firmware refuses
Pk-pk and Max for a trace clipped at the top, Pk-pk and Min at the bottom, everything but Freq when both ends clip,
and everything when the trace is off the screen; OOS matches it for those six measurements, and the grouping of the
others is assumed. Under HiRes a clip can go undetected, because the filtered samples may stay short of the end words.
Since 5 December OOS also shows it (pull request #822, commit `89676bc3`, ported from the OOS-plus fork): a red note
"Clipping: CHn · raise V/div or move the trace" at the start of the plot's note line, and a query
`:CHANnel<n>:CLIPping?` that answers 1 while the channel is on and its record reaches an end of the range, and 0
otherwise, in record mode and without a range (demo, replay). It uses the same test as the 9.9E37 answers above, so
it shares their blind spot under HiRes. A script can now check for a clip before it trusts an amplitude. Host-tested
only.

**These figures describe the whole chain from the built-in generator to the ADC, not the ADC alone, and are lower
bounds for the converter.** The generator may be the weaker end of that chain. Rigol specifies its harmonics and spurs
only at −40 dBc (typical), although its parts would allow −60 to −70 dBc (Section 5.11):
- its harmonics cannot be separated from the ADC's in this test;
- its images at multiples of $f_s/8$ coincide with the core patterns;
- the rise of the noise at 50 MHz, which the authors read as about 50 ps rms of jitter, may come from it as well as
  from the sample clock.

![Figure 78](figures/flow/mn_5_10_a.png)

*Figure 78. OOS's ADC error-budget test: a 1.6 Vpp sine from the built-in generator at 1, 10 and 50 MHz on CH1 at 0.25 V/div ($-2.7$ dBFS), one channel at 1.25 GSa/s with the cores' offsets matched, analysed by OOS into SINAD, noise, harmonics and core spurs. The SINAD of 44.6, 46.4 and 35.2 dB gives 7.6–7.9 effective bits referred to full scale up to 10 MHz, but the generator's harmonics, images and noise are inside the result, so these are lower bounds for the converter (Section 5.10). Script: `scripts_archive/flow_main_b.py`.*

The MHO900's data sheet gives a typical 8.0–8.5 bits at 10 MHz for the same ADC, presumably with a clean source. A
low-distortion external generator behind a band-pass filter would give the ADC's own figures (Figure 79).

![Figure 79](figures/flow/mn_5_10_b.png)

*Figure 79. The clean-source test that would give the ADC's own figures: a low-distortion external generator behind a band-pass filter into one input. It has not been done; the MHO900's data sheet gives a typical 8.0–8.5 bits at 10 MHz for the same ADC (Sections 5.10 and 5.13). Script: `scripts_archive/flow_main_b.py`.*

The converter is modest even on the generous reading: at least 7.6–7.9 effective bits up to 10 MHz in this
source-limited test, and 8.0–8.5 by the MHO's data sheet. A 14-bit 125 MSa/s converter should do clearly better per
sample; the Red Pitaya's ENOB is not checked here.

**Why that costs a lock-in less than it seems.** Three effects offset the low ENOB.

*Quantisation is irrelevant on the sensitive ranges.* A $N$-bit converter with full scale $\text{FS}$ quantises in
steps $q = \text{FS}/2^{N}$. Spread white over $f_s/2$, that gives the density

$$
e_q = \frac{q}{\sqrt{6 f_s}},\qquad q = \frac{8.74\,V_\text{div}}{4096} , \tag{32}
$$

which is 0.012 nV/√Hz at 0.5 mV/div, 0.25 nV/√Hz at 10 mV/div, 6.2 nV/√Hz at 0.25 V/div and 25 nV/√Hz at 1 V/div. The
measured noise is far above it, so the front end and the ADC's analog noise set the floor, not the bit count:
- *At 0.25 V/div:* the noise of $-46.5$ dBc on the 0.566 V rms sine is 2.68 mV rms. Spread over 0–625 MHz that is
  107 nV/√Hz; over the 250 MHz analog bandwidth it is 169 nV/√Hz. Part of it may be the generator's noise, so these
  are upper bounds for the scope.
- *On the sensitive ranges:* a quiet input read 0.07 mV rms at 10 mV/div (`docs/protocols/afg.md` §14). That is
  4.4 nV/√Hz if the noise spreads over 250 MHz, or 15.7 nV/√Hz if the 20 MHz bandwidth limit applied. That
  measurement is coarse: it was read in 8-bit words, within ±2 codes, and its bandwidth is not stated.

*The sample rate buys processing gain.* For white noise, the signal-to-noise ratio in a lock-in's equivalent noise
bandwidth $B_L$, relative to a full-scale sine, is

$$
\text{SNR}(B_L) = -N_\text{FS} + 10\log_{10}\frac{f_s}{2B_L} = 49.2 + 10\log_{10}\frac{1.25\times10^{9}}{2 \times 1\ \text{Hz}} = 137\ \text{dB} , \tag{33}
$$

with $N_\text{FS} = -46.5 - 2.7 = -49.2$ dBFS the measured noise referred to full scale and $B_L = 1$ Hz. Since that
noise may include the generator's, the 137 dB is a conservative figure. Against a
converter at 125 MSa/s the tenfold rate is worth

$$
10\log_{10}\frac{1.25\ \text{GSa/s}}{125\ \text{MSa/s}} = 10\ \text{dB} \approx 1.66\ \text{bits} , \tag{34}
$$

so for white noise the DHO recovers about 1.7 of the bits it lacks. Eq. (33) is a white-noise figure. It does not
include spurs, $1/f$ noise or drift. The measured density of Section 5.13 shows how much that matters: on 1 V/div
the 137 dB hold within 2 dB for references above 10 MHz, while a reference at 1 MHz gets 132 dB, one at 100 kHz
124 dB and one at 10 kHz 105 dB.

*A programmable front end puts the signal near full scale.* The DHO's front end runs from 0.5 mV/div to 10 V/div
with AC or DC coupling, an offset DAC and a 20 MHz bandwidth limit; the MHO900 adds 50 Ω. The Red Pitaya's input
range is fixed by jumpers at ±1 V or ±20 V, DC-coupled. A 1 mV signal therefore uses a large part of the DHO's range
but 0.05 % of the Red Pitaya's ±1 V. For small signals without large interferers, the DHO's floor is the front end's
noise density, not the converter's.

**Where the DHO is weaker, or unknown:**
- *Dynamic reserve.* When a large interferer sets the range, the floor is the converter's noise referred to full
  scale, about 49 dB below it per sample. A converter with better ENOB keeps an advantage here that oversampling only
  partly closes (Eq. 34).
- *Spurs.* After offset matching the interleave spurs are at −68 to −77 dBc. Harmonics are at about −49 dBc, possibly
  partly the generator's. A spur or harmonic that falls on the reference frequency biases a lock-in and cannot be averaged away.
  The reference should be placed away from $k f_s/8 \pm f$ of strong interferers.
- *Low-frequency noise and drift.* Neither the $1/f$ corner of the front end nor its offset drift has been measured.
  A scope front end is built for bandwidth, so it is plausibly worse below a few kHz than a dedicated lock-in input.
  The standard remedies apply: modulate above the corner, or put a low-noise preamplifier in front. The measurement
  is easy under OOS (Figure 80): long raw records at the most sensitive range with the input shorted or terminated,
  with the bandwidth limit on, then a Welch PSD. Records at 78.125 MSa/s give the true density down to about 14 Hz if
  the limit's noise bandwidth stays below 39 MHz; slower records reach lower frequencies but raise the white floor by
  $2B/R$ (Eq. 10), while a $1/f$ part above that floor is still measured as it is (Section 5.15).
- *Outputs and maturity.* The Red Pitaya has two fast outputs and a mature open FPGA flow. The DHO has one DAC, on S
  models only, and its own FPGA images are not public yet (Section 6.3).

![Figure 80](figures/flow/mn_5_10_c.png)

*Figure 80. The low-frequency noise and drift measurement proposed in Section 5.10: long raw records at the most sensitive range, with the input shorted or terminated, the 20 MHz bandwidth limit on, followed by a Welch PSD: true down to about 14 Hz at 78.125 MSa/s, with the white floor raised by $2B/R$ (Eq. 10) in slower records (Section 5.15). Neither the front end's $1/f$ corner nor its offset drift has been measured; the note does not say whether the PSD is computed on the scope or on a computer. Script: `scripts_archive/flow_main_b.py`.*

For scale, a [Red Pitaya](https://redpitaya.com) STEMlab 125-14 with the open PyRPL gateware already offers two
14-bit 125 MSa/s inputs, I/Q demodulators and analog outputs for feedback, up to about 50 MHz. A DHO800 with its own
DDC gateware would beat it in input bandwidth (up to 250 MHz), channel count and ADC rate, but not in resolution or
maturity.

### 5.11 The generator board, as traced from a DHO914S

Sections 5.4, 5.5 and 5.9 need to know what stands between the DAC and the BNC socket. The hacking thread has the
answer. The forum user Aleksandr traced the generator board of a DHO914S into a complete circuit diagram, after taking
the parts off the board and measuring them
([msg5642995](https://www.eevblog.com/forum/testgear/hacking-the-rigol-dho800900-scope/msg5642995/#msg5642995),
15 September 2024). Ten days later he posted a second version with corrected parts and positions
(`AFG_DHO914S_V2.pdf`,
[msg5654749](https://www.eevblog.com/forum/testgear/hacking-the-rigol-dho800900-scope/msg5654749/#msg5654749),
25 September 2024). The replies only praised
the work. It followed Mechatrommer's attempt to build a generator module for a DHO804 (Figure 81): the module worked
but kept 5–10 mVpp of noise and crosstalk, which Mechatrommer suspects comes from economising on the module's
switching regulators
([msg5635515](https://www.eevblog.com/forum/testgear/hacking-the-rigol-dho800900-scope/msg5635515/#msg5635515),
9 September 2024).

![Figure 81](figures/flow/mn_5_11_e.png)

*Figure 81. The generator retrofit to a DHO804: a forum user's own generator module, driven by a main board whose FPGA file is the same as the S models', worked but kept 5–10 mVpp of noise and crosstalk, which its builder suspects comes from the module's inexpensive switching regulators (Sections 5.11 and 6.2). How the module connects to the main board is not stated in the note. Script: `scripts_archive/flow_main_b.py`.*

What follows is read from the second version. The drawing gives each resistor's printed marking code, so the
resistor values are reliable. Capacitors carry no marking, so their values are measurements of removed parts and
scatter around the nominal values.

**The signal path,** from the connector to the BNC socket (Figure 82):
1. **The connector J1** (40 pins) brings from the main board the DAC's 14 data bits and a single-ended `CLOCK`, two
   analog control voltages (`REFIO/AFG_AMPL` for the amplitude and `Offsets`), five relay lines (K1–K5), `AFG_EN` for
   the board's supplies, a `Select` pin tied to ground through 1 kΩ, and +12 V and +3.3 V.
2. **The DAC.** The AD9744 (U1) sets its full-scale current from `FS ADJ` (R4 = 2 kΩ) and the voltage on `REFIO`,
   which the main board drives through 100 Ω. Each output drives 49.9 Ω (R6, R7) to a common node. A TP1282
   integrator (U5) and a PNP transistor (Q5) to −5 V servo that node so that the outputs' common mode sits at 0 V. The
   output pins then swing by ±0.25 V around ground, inside their compliance range of −1.0 to +1.25 V
   ([AD9744 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/AD9744.pdf) Rev. C,
   Table 1).
3. **The reconstruction filter.** A differential ninth-order elliptic low-pass, identical in both legs: five shunt
   capacitors and four series traps, each an inductor in parallel with a capacitor. The traps put zeros at 100.3,
   105.9, 125.7 and 178.0 MHz.
4. **The difference amplifier.** An AD8009 (U6), a 1 GHz current-feedback amplifier on ±5 V, converts to
   single-ended with a gain of $R_{37}/R_{35} = 220/120 = 1.83$. Its input network terminates each leg in 50 Ω: 59 Ω ∥
   340 Ω on one leg, and 160 Ω ∥ 73 Ω on the other. 73 Ω is the inverting input's resistance under differential drive.
5. **Source resistance and clamp.** 13.3 Ω (R47), a BAV99W clamp to ±5 V and 49.9 Ω (R48) follow, so the stage
   drives the attenuators from 63.2 Ω.
6. **The relay attenuators.** Three π pads are each switched in or out by a Hongfa HFD4/4.5-S relay. K1 gives
   10.2 dB, and K2 and K3 give 19.8 dB each. Their image impedances are 64 and 66 Ω, matched to the 63.2 Ω source.
7. **The offset injection.** The `Offsets` voltage passes a low-pass of 1 kΩ and 1 µF (R38, C62), with its corner at
   $1/(2\pi \times 1\ \text{k}\Omega \times 1\ \mu\text{F}) = 159$ Hz, and is amplified $1 + 40.2/10 = 5.02$ times by
   both halves of a second TP1282 working in parallel (U7). Their feedback capacitors of 1 µF across 40.2 kΩ put a
   pole at $1/(2\pi \times 40.2\ \text{k}\Omega \times 1\ \mu\text{F}) = 3.96$ Hz, above which the gain falls from
   5.02 towards one. The result is smoothed by 11 µF behind 5 Ω, a corner at
   $1/(2\pi \times 5\ \Omega \times 11\ \mu\text{F}) = 2.9$ kHz, and fed through 259 Ω (R45 + R46) into the node
   after the attenuators.
8. **The output amplifier.** Relay K4 either bypasses the amplifier or passes the signal through a THS3095 (U8) on
   ±12 V. The drawing labels it "THS3905", but its pins match the THS3095, including REF on pin 1 and PD on pin 8
   (TI's THS3091/THS3095 data sheet [SLOS423K](https://www.ti.com/lit/ds/symlink/ths3095.pdf), April 2023,
   Figure 6-2). It is non-inverting with a gain of $1 + R_{83}/R_{80} = 1 + 866/95.3 = 10.09$. That is the
   data sheet's own G = 10 set-up with $R_F = 866\ \Omega$, rated at 190 MHz small-signal bandwidth on ±15 V
   (SLOS423K, Section 7.5). Its output is back-terminated by 49.9 Ω, made of two parallel pairs of 49.9 Ω resistors
   in series.
9. **The output relay and filter.** K5 switches the output. A π low-pass of 37 pF, 160 nH and 37 pF follows, and then
   pin 5 of the output connector J2.

**Protection and supplies.**
- Four LM339 comparators watch two nodes against thresholds of ±2.26 V. The first is the node after the
  attenuators, through 51 kΩ and 100 kΩ, so it trips at ±3.4 V. The second is the amplifier's output behind its
  back-termination, through 102 kΩ and 24.9 kΩ, so it trips at ±11.5 V. Their wired-OR output leaves on pin 9 of J2
  as `Protection`.
- A P-MOSFET (AO3401A) switches the +12 V input under `AFG_EN`. An LM61460-Q1 converter makes −12 V and an MPM3630
  module +5.1 V; an SGM2209-ADJ regulator makes −5 V from the −12 V. So the +5 V and −12 V rails come from switching
  converters, and every amplifier sits behind its own LC filter.

![Figure 82](figures/flow/mn_5_11_a.png)

*Figure 82. The stock S-model generator chain from connector J1 to the BNC, as traced from a DHO914S: the AD9744 with $I_\text{FS}$ = 2–20 mA set by `REFIO` (Eq. 35) and a common-mode servo, the differential ninth-order elliptic filter with zeros from 100.3 MHz, the AD8009 difference amplifier with a gain of 1.83, the 63.2 Ω source with its clamp, relay π pads of 10.2 and twice 19.8 dB, the offset injection (×5.02, pole at 4 Hz, 259 Ω), relay K4 with the THS3095 at a gain of 10.09 or bypassed, relay K5 and a π low-pass to J2; four LM339 comparators trip at ±3.4 V after the pads and at ±11.5 V at the output. The path is DC-coupled throughout; its parts would allow about −150 dBc/Hz and −60 to −70 dBc, while Rigol specifies −40 dBc (Section 5.11, Figures 83 and 85). Script: `scripts_archive/flow_main_b.py`.*

**Full scale.** The DAC's full-scale current is

$$
I_\text{FS} = 32\,\frac{V_\text{REFIO}}{R_\text{SET}} = 32 \times \frac{1.25\ \text{V}}{2\ \text{k}\Omega} = 20\ \text{mA} \tag{35}
$$

at the top of the reference input's range of 0.1–1.25 V, and 2 mA at its bottom (AD9744 Rev. C, Table 1 and its
note 2). The amplitude is thus set in analog over 20 dB by the main board's control voltage, and the relays add
0–50 dB in 10 dB steps. Each leg carries a sine current of amplitude $I_\text{FS}/2$ into 49.9 Ω ∥ 50.2 Ω, so the
differential amplitude at the termination, and the amplitude at the AD8009's output, are

$$
V_\text{d} = I_\text{FS}\,(49.9\ \Omega \parallel 50.2\ \Omega) = 0.500\ \text{V},\qquad V_{8009} = 1.833\,V_\text{d} = 0.917\ \text{V} . \tag{36}
$$

Behind 63.2 Ω, with the 259 Ω of the offset path to AC ground, a 50 Ω load sees in the low gear (amplifier bypassed)

$$
V_\text{low} = V_{8009}\,\frac{259 \parallel 50}{63.2 + 259 \parallel 50} = 0.917\ \text{V} \times 0.399 = 0.366\ \text{V} \tag{37}
$$

and in the high gear

$$
V_\text{high} = 10.09\,V_{8009}\,\frac{259}{63.2 + 259}\cdot\frac{50}{49.9 + 50} = 3.72\ \text{V} , \tag{38}
$$

all as peak values of a full-scale sine. That is 0.73 Vpp and 7.45 Vpp into 50 Ω, or 1.48 Vpp and 14.9 Vpp
open-circuit. Rigol's limits of 10 Vpp up to 10 MHz and an offset range of ±5 V (DHO900 data sheet DSA37101-1110,
Jul. 2023, pp. 17–18) fit inside the high gear.

**The filters.** Figure 83 shows the response of one leg of the reconstruction filter between its terminations,
computed from the drawing's values, and that of the output π filter between 50 Ω terminations.
- The reconstruction filter is flat within 0.3 dB to 25 MHz and within 0.5 dB to 60 MHz. Between 70 and 88 MHz it
  ripples by about 1 dB, it is 3 dB down at 91 MHz, and from its first zero at 100.3 MHz up to 250 MHz it stays
  below −63 dB. Its group delay is 9 ns up to 25 MHz and 14 ns at 60 MHz.
- The output π filter is 1 dB down at 77 MHz and 3 dB down at 95 MHz, with 3.5 ns of delay.

Since both filters are flat at 20 MHz, the +1.3 dB that OOS measured there (Section 5.9) does not come from them.

![Figure 83](figures/afg_filters.png)

*Figure 83. Response of one leg of the generator's differential reconstruction filter between its terminations of
49.9 Ω and 50.2 Ω, and of the output π filter between 50 Ω terminations, computed from the values of the traced
DHO914S board. The dashed grey curve is the zero-order hold of a DAC clocked at 156.25 MSa/s. The dotted lines mark
the first images of 60 MHz and 25 MHz tones, and the shaded band is Rigol's sine range. Script:
`scripts_archive/afg_board_analysis.py`.*

The filter suits the 156.25 MSa/s clock of Section 5.4. A tone at $f$ has its first image at $f_\text{clk} - f$,
which the chain suppresses relative to the carrier by

$$
A_\text{img}(f) = \frac{|H(f_\text{clk} - f)|\,\left|\operatorname{sinc}\!\left(\pi\,\frac{f_\text{clk} - f}{f_\text{clk}}\right)\right|}{|H(f)|\,\left|\operatorname{sinc}\!\left(\pi\,\frac{f}{f_\text{clk}}\right)\right|} , \tag{39}
$$

where $H$ is the product of both filters and the sinc factors are the DAC's hold. At 156.25 MSa/s this gives −99 dBc
for 25 MHz, −85 dBc for 40 MHz, −45 dBc for 60 MHz and −3 dBc for 70 MHz, whose image at 86 MHz lies in the
passband. OOS's cap at 60 MHz therefore sits at the filter's limit. These figures assume ideal parts. Stray coupling
on the board will limit the real stop band to less, and it has not been measured. If an own image could clock the
DAC at its rated 210 MSa/s (Figure 84), the images of 60 and 70 MHz tones would fall to −90 and −87 dBc, and tones up to about
75 MHz would become usable. That needs the `CLOCK` line on J1 to come from an FPGA pin, which is not yet known.

![Figure 84](figures/flow/mn_5_11_b.png)

*Figure 84. Clocking the AD9744 at its rated 210 MSa/s from an own image: the first images of 60 and 70 MHz tones would fall to −90 and −87 dBc by Eq. (39), against −45 and −3 dBc at 156.25 MSa/s, and tones up to about 75 MHz would become usable. It is conditional on the `CLOCK` line on J1 coming from an FPGA pin, which is not yet known (Section 5.11). Script: `scripts_archive/flow_main_b.py`.*

**Noise.** The white noise at a 50 Ω load comes from the DAC, the AD8009 stage and, in the high gear, the THS3095
stage. Each amplifier stage's output noise density is

$$
\begin{aligned}
e_\text{out}^2 &= (e_n G_N)^2 + (i_{n-} R_F)^2 + (i_{n+} R_P G_N)^2 \\
&\quad + 4kT\left[R_F + R_G \left(R_F/R_G\right)^2 + R_P\,G_N^2\right] ,
\end{aligned} \tag{40}
$$

with the noise gain $G_N = 1 + R_F/R_G$ and $R_P$ the resistance at the non-inverting input. The amplifiers'
white-noise figures $e_n$, $i_{n+}$ and $i_{n-}$ are 1.9 nV/√Hz, 46 pA/√Hz and 41 pA/√Hz for the AD8009 at 10 MHz
([AD8009 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/AD8009.pdf) Rev. F, p. 2),
and 1.1 nV/√Hz, 15 pA/√Hz and 14 pA/√Hz for the THS3095 above 10 kHz (SLOS423K, Section 7.5).
- *The AD8009 stage:* $R_F = 220\ \Omega$; $R_G = 120 + 38 = 158\ \Omega$, including the 38 Ω source resistance of
  its leg; $R_P = 220 \parallel 147 = 88\ \Omega$; $G_N = 2.39$. That gives 14.6 nV/√Hz at its output, mostly from
  the two current noises (9.0 and 9.7 nV/√Hz).
- *The THS3095 stage:* $R_F = 866\ \Omega$; $R_G = 95.3\ \Omega$; $R_P = 33.2 + (63.2 \parallel 259) = 84\ \Omega$;
  $G_N = 10.09$. That gives 26.8 nV/√Hz at its output.

The DAC's noise relative to the carrier follows from its SNR, taking that SNR to integrate the noise up to half the
clock rate:

$$
L_\text{DAC} = -\text{SNR} - 10\log_{10}\frac{f_\text{clk}}{2} = -77 - 10\log_{10}\left(6.25\times10^{7}\right) = -155.0\ \text{dBc/Hz} . \tag{41}
$$

This uses the 77 dB at 125 MSa/s. The 70 dB at 165 MSa/s gives −149.2 dBc/Hz (AD9744 Rev. C, Table 2, 5 MHz output,
20 mA), and the DHO's 156.25 MSa/s lies between the two. The table below and Figure 85 sum the sources for a
full-scale sine.

| Source | Low gear, 0.259 V rms (nV/√Hz) | High gear, 2.63 V rms (nV/√Hz) |
|---|---|---|
| DAC, −155.0 to −149.2 dBc/Hz | 4.6–9.0 | 47–92 |
| AD8009 stage | 5.8 | 59.2 |
| THS3095 stage | – | 13.4 |
| Resistors (network, back-termination) | 0.5 | 0.5 |
| Total | 7.4–10.7 | 77–110 |
| Total relative to the carrier | −150.8 to −147.6 dBc/Hz | −150.7 to −147.6 dBc/Hz |
| S/N in 25 MHz | 77–74 dB | 77–74 dB |

![Figure 85](figures/afg_noise_budget.png)

*Figure 85. White noise of each source at a 50 Ω load, relative to a full-scale sine, in the low gear (0.73 Vpp) and
the high gear (7.45 Vpp), from Eqs. (40) and (41) and the data-sheet noise figures. The two DAC rows use the SNR at
125 and 165 MSa/s, and the shaded band is the total for either. The offset path counts only below its 2.9 kHz
smoothing corner. Script: `scripts_archive/afg_board_analysis.py`.*

Below a few kHz the floor rises. The amplifiers' current noise has a $1/f$ region: the THS3095's inverting current
noise is about 70 pA/√Hz at 100 Hz (SLOS423K, Figure 7-16). In addition, below the offset path's 2.9 kHz smoothing
corner, the TP1282's 25 nV/√Hz at 1 kHz (3PEAK TP1281/2/4 data sheet Rev. A.2, p. 1) reaches the load as 1.7 nV/√Hz
in the low gear and 17.5 nV/√Hz in the high gear.

**Clock jitter.** If the DAC clock carries an rms jitter $\sigma_t$, a tone at $f$ reaches at most

$$
\text{SNR}_\text{j} = -20\log_{10}\left(2\pi f\,\sigma_t\right) , \tag{42}
$$

which is 84 dB at 1 MHz and 56 dB at 25 MHz for $\sigma_t = 10$ ps. Keeping the table's 74–77 dB at 25 MHz would
need about 1 ps. Where the clock on J1 comes from, and how clean it is, is not known.

**Distortion.** The data sheets put each stage near −60 to −80 dBc at this board's operating points:
- the AD9744: SFDR 80 dBc for 10 MHz at 65 MSa/s, 73 dBc for 21 MHz at 165 MSa/s, and THD −77 dBc for 2 MHz at
  125 MSa/s (AD9744 Rev. C, Table 2);
- the AD8009 at G = 2 with 2 Vpp into 100 Ω: HD2 −73 and −66 dBc, HD3 −77 and −75 dBc, at 10 and 20 MHz (AD8009
  Rev. F, p. 2). Here it delivers 1.83 Vpp into 105–322 Ω;
- the THS3095 into 100 Ω on ±15 V: HD2 and HD3 near −70 dBc at 8 MHz for 4–20 Vpp at G = 5 (SLOS423K, Figure 7-12),
  and about −60 dBc at 25 MHz for 4 Vpp at G = 2 (Figure 7-9). The board runs it at G = 10 on ±12 V, with less
  headroom at the top of its swing.

**What this says about the generator.** The board is a careful arbitrary-generator design, not a cheap one. Its parts
would allow a white floor near −150 dBc/Hz, or about 75 dB of S/N in 25 MHz, and harmonics of −60 to −70 dBc up to
about 25 MHz. Rigol specifies far less, as typical values: harmonic distortion −40 dBc, non-harmonic spurs −40 dBc,
THD below 1 % and an S/N of 40 dB (DHO900 data sheet, p. 17). The gap has not been explained. Possible causes are
the stock DDS and its 8192-entry table (Section 5.4), the DAC clock, and the layout and supplies, which Mechatrommer
suspects in the home-built module of Figure 81. Rigol's figures may also just be cautious. The generator-to-ADC test
of OOS already shows −49 dBc harmonics and −46.5 dBc noise for generator and ADC together (Section 5.10), better
than Rigol's figures for the generator alone. Only a measurement with a spectrum analyser can settle it.

**What it means for own gateware.**
- The path is DC-coupled from the DAC to the socket, so an own image can output DC and slow servo signals through
  the DAC codes at full speed (Figure 86). The analog offset path, with its 4 Hz and 2.9 kHz poles, suits static offsets only.
- Amplitude is best set by `REFIO` and the relays (Figure 87), with the DDS at full digital scale, so that the table spurs and
  quantisation of Eq. (29) keep their level relative to the carrier. The relays are the quiet way down: a tenfold cut
  of $I_\text{FS}$ lowers the DAC's thermal output noise only from 50 to 30 pA/√Hz (AD9744 Rev. C, Table 2), so it
  costs the DAC about 16 dB of S/N.
- The chain adds about 13 ns of filter delay at low frequencies (9 ns and 3.5 ns), plus the DAC's 1 ns propagation
  delay behind its input latch and a few ns in the two amplifiers. In Eq. (31), $\tau_\text{DAC} + \tau_\text{out}$
  therefore comes to roughly 0.02 µs, small against the 0.26 µs of the pipeline.
- Only the S models carry this board.

![Figure 86](figures/flow/mn_5_11_d.png)

*Figure 86. DC and slow servo signals through the DAC codes, recommended in Section 5.11: the path is DC-coupled from the DAC to the socket, so an own image can output them at full speed. The analog offset path, with its poles at 4 Hz and 2.9 kHz, suits static offsets only. Script: `scripts_archive/flow_main_b.py`.*

![Figure 87](figures/flow/mn_5_11_c.png)

*Figure 87. Amplitude set by `REFIO` and the relays, recommended in Section 5.11: the DDS stays at full digital scale, so the table spurs and quantisation of Eq. (29) keep their level relative to the carrier, while `REFIO` (0.1–1.25 V, from the main board's control DAC) sets 20 dB and the relays 0–50 dB in 10 dB steps. The relays are the quiet way down: a tenfold cut of $I_\text{FS}$ lowers the DAC's thermal output noise only from 50 to 30 pA/√Hz, so it costs the DAC about 16 dB of S/N. Script: `scripts_archive/flow_main_b.py`.*

### 5.12 A wishlist from the Red Pitaya, the Moku and Zurich Instruments, with judged feasibility

The Red Pitaya boards, Liquid Instruments' Moku family and Zurich Instruments' lock-in amplifiers show what a
laboratory expects from a digital lock-in and its neighbours. This subsection lists their functions and judges each
for three cases: a DHO800/DHO900 without the generator, the DHO S models with the generator board of Section 5.11,
and the MHO900. The reference figures come from Red Pitaya's documentation and the papers linked below, from the
Moku:Pro Specifications (v26-0817, August 2026), and from Zurich Instruments' specification tables and product pages
(the MFLI, UHFLI, GHFLI and SHFLI, and the discontinued HF2LI). They are as of 25 November 2026.

**The classes** used in the table and in Figure 88:
- **N, now:** works today under OOS, in software on transferred records, with the dead time of Section 5.1.
- **I, own image:** needs an own FPGA image (Section 5.3) that fits the XC7Z015 with room to spare (Section 5.8).
- **T, tight or conditional:** needs an own image that fits only as a dedicated image, or that depends on an unknown:
  where the DAC clock comes from, the pin map or, on the MHO900, the FMK230T's toolchain.
- **B, blocked:** needs hardware the scope does not have.
- **\*:** a reduced version works now, on gapped records or with an external generator.

**The hardware facts that decide most entries.**
- The DHO S models have one analog output, `AFG OUT` on the rear panel, and the other DHO models have none (DHO900
  data sheet DSA37101-1110, p. 20). The MHO900 has two generator channels where the option is fitted (Section 7.3).
- The only digital output is `AUX OUT`, a trigger or pass/fail pulse of at least 2.5 V open-circuit (same page). By
  OOS's register tests on a DHO924S it is one FPGA output behind a 3.3 V buffer: register 0x1430 selects trigger
  out, a trigger flag, a constant low or the pass/fail pulse (dekajoule `docs/fork/auxout.md`). An own image can
  therefore put any logic signal on it (Figure 89), one bit wide; its edge speed has not been measured.
- No model has a 10 MHz reference input (DHO900 data sheet, p. 20; Section 7.2 for the MHO900). An external
  reference has to come in on an input channel.
- Data leave the scope over 100 Mbit Ethernet or USB 2.0 (Section 5.7).
- The inputs are 12-bit, at 7.6–7.9 effective bits in OOS's source-limited test (Section 5.10).

**The numbers behind the judgements.**

*Loop bandwidth.* An integrating loop with a total delay $\tau$ and 45° of phase margin crosses over at

$$
f_c = \frac{1}{8\tau} . \tag{43}
$$

Tourigny-Plante et al. measured 565 ns through a Red Pitaya running their digital PLL, which limits it to about
225 kHz ([arXiv:1804.01028](https://arxiv.org/abs/1804.01028), abstract). PyRPL's controller delay is about 200 ns,
half of it in the converters ([arXiv:2310.00086](https://arxiv.org/html/2310.00086)), which by Eq. (43) allows
625 kHz. The Moku:Pro's PID reaches 150 kHz at 30° of phase delay (Moku:Pro Specifications, p. 59). For a DHO S,
$\tau$ is the 0.26 µs pipeline of Eq. (31), plus about 0.02 µs of analog output (Section 5.11), plus the unmeasured
delay from the input socket through front end, ADC and lane receivers into the fabric. For $\tau$ = 0.3–1 µs,
Eq. (43) gives 420–125 kHz, comparable with the Red Pitaya and the Moku:Pro.

*Phase noise floor.* For a full-scale sine whose white noise totals $N_\text{FS}$ (in dB relative to the sine) and
spreads evenly from 0 to $f_s/2$, the single-sided phase noise density is

$$
\sqrt{S_\varphi} = \frac{e_n}{A_\text{rms}} = \frac{10^{N_\text{FS}/20}}{\sqrt{f_s/2}} = \frac{10^{-49.2/20}}{\sqrt{6.25\times10^{8}\ \text{Hz}}} = 0.14\ \mu\text{rad}/\sqrt{\text{Hz}} , \tag{44}
$$

with the −49.2 dBFS that OOS measured at 1.25 GSa/s (Eq. 33). The Moku:Pro specifies 0.1 µrad/√Hz at 10 Hz
(Moku:Pro Specifications, p. 56). For a Red Pitaya's ADC, Cárdenas-Olaya et al. report −148 dBrad²/Hz white and
−105 dBrad²/Hz of flicker at 1 Hz, i.e. 0.04 and 5.6 µrad/√Hz, as preliminary results (Table I of their paper,
[PDF](https://publiweb.femto-st.fr/tntnet/entries/11800/documents/author/data)). The DHO's white floor is thus
comparable. Its $1/f$ region and the close-in phase noise of its sample clock have not been measured, and they
decide the floor at the offsets a phasemeter is used for.

*Streaming.* Decimated complex samples of 16-bit I and Q take 4 B each, so the rear USB gadget carries

$$
r_\text{IQ} = \frac{\Gamma}{4\ \text{B}} = \frac{14.4\ \text{MB/s}}{4\ \text{B}} = 3.6\ \text{MSa/s} , \tag{45}
$$

and Ethernet, at 11.7 MB/s, 2.9 MSa/s (Section 5.7). That is enough for many demodulators or an SDR's I/Q, but not
for raw samples.

*Histograms.* A BRAM36 can be shaped as 32K × 1, 16K × 2, 8K × 4, 4K × 9, 2K × 18, 1K × 36 or, with one read and one
write port, 512 × 72 ([UG473 v1.14](https://docs.amd.com/v/u/en-US/ug473_7Series_Memory_Resources), p. 11, and its
Tables 1-13 and 1-14 on p. 30). Only the widths of 9, 18, 36 and 72 bits carry parity bits (p. 12 and Table 1-14), so
only they use all 36,864 bits; the narrower shapes hold 32,768. A 32-bit counter leaves the 4 parity bits of a 36-bit
word unused, and in every shape a BRAM36 holds at most 1,024 such counters, or 512 sums of 64 bits. A pulse-height or
time-interval histogram of $N_\text{bins}$ counters of $w$ = 32 or 64 bits in one shape therefore needs

$$
N_\text{BRAM36} = \left\lceil \frac{N_\text{bins}}{1024} \right\rceil \frac{w}{32\ \text{bit}} = \frac{16{,}384}{1024} \times 1 = 16 , \tag{46}
$$

i.e. 16 of the 95 BRAM36, which fits even beside the scope image of Figure 68 with its 47. Splitting each counter
across shapes reaches 15, the least possible (`scripts_archive/bram_histogram_count.py`): the lower 27 bits in 4K × 9
primitives take $3 \times 4 = 12$ BRAM36, and the upper 5 bits, too few to fill a 9-bit slice, take three narrow ones
(two 16K × 2 and one 32K × 1). The bit count $16{,}384 \times 32\ \text{bit}/36{,}864\ \text{bit} = 14.2$ is not
reachable, because the narrow shapes that hold those 5 bits have no parity bits.

*Receiver floor.* With the same white noise, a receiver of bandwidth $B$ sees

$$
N_B = N_\text{FS} - 10\log_{10}\frac{f_s}{2} + 10\log_{10}B = -49.2 - 88.0 + 33.8 = -103.4\ \text{dBFS} \tag{47}
$$

for an SSB channel of $B$ = 2.4 kHz.

*Cross-spectrum.* Two channels that see the same signal, with $M$ cross-spectra averaged, lower the noise of the two
channels, which is uncorrelated, by

$$
\Delta = 5\log_{10}M\ \text{dB} , \tag{48}
$$

20 dB for $M = 10^{4}$. This is how a phase-noise analyser gets below a single channel's floor. On the DHO it costs
two of the four channels, at 625 MSa/s each.

*The closest commercial match.* Zurich Instruments' UHFLI digitises with a 12-bit converter at 1.8 GSa/s, the class
of the DHO's ADC. Its digitizer option specifies an SFDR of 56 dB, an SNR of 48 dB, a SINAD of 47 dB and 7.6
effective bits for a 100.1 MHz sine at −1 dBFS on the 1.5 V range
([UHF-DIG](https://www.zhinst.com/americas/en/products/uhf-dig-digitizer/)). Per sample it, too, is noise-limited,
at a level similar to the DHO's 49–54 dB at 1–10 MHz (Section 5.13). Its specification table still gives a dynamic
reserve of 90 dB typical and 100 dB maximum, time constants from 30 ns to 76 s, and at most 3 µs from the signal
input to an auxiliary output ([UHF specifications](https://docs.zhinst.com/uhf_user_manual/specifications.html)).
Its PID option has a minimum delay of 1.5 µs from signal input to signal output and a loop filter of up to 300 kHz
([UHF-PID](https://www.zhinst.com/americas/en/products/uhf-pid-quad-pidpll-controller/)). By Eq. (43) that delay
alone limits a loop with 45° of margin to $1/(8 \times 1.5\ \mu\text{s}) = 83$ kHz. What the UHFLI adds over a DHO is
hardware around the converter: a front end of 4 nV/√Hz with 50 Ω and 1 MΩ inputs, two signal outputs, four
auxiliary outputs, 32 digital lines, a 10 MHz reference and synchronisation across instruments. Its software
functions, such as the PID Advisor, sideband demodulation, the boxcar and impedance compensation, could be rebuilt on
a DHO; its I/O cannot.

**The wishlist.**

| Function | Reference implementations | DHO, no generator | DHO S | MHO900 | What decides it |
|---|---|---|---|---|---|
| Lock-in, gap-free, several demodulators | Zurich UHFLI: 8 demodulators with UHF-MF, time constants 30 ns–76 s, dynamic reserve 90 dB typical, 100 dB maximum; MFLI 120 dB. Moku:Pro: 1 mHz–600 MHz, time constants from 12.8 ns, dynamic reserve > 120 dB. Red Pitaya: PyRPL's IQ modules; RePLIA, demodulating up to 50 MHz with 90 nV/√Hz at 500 kHz ([doi:10.1063/1.5083797](https://doi.org/10.1063/1.5083797)) | I\* | I\* | T\* | 4–8 demodulators fit (Section 5.8); gapped version now (Section 5.1); external reference on a channel, planned in `Lockin_extref_implementation_plan.md`; per-sample noise of a 12-bit ADC, as in the UHFLI (Section 5.13; Figure 90) |
| Harmonic demodulation (2f, 3f, …) | Zurich: harmonics 1–1023 on every demodulator | I\* | I\* | T\* | the scope's own harmonics of a strong fundamental, −47 to −58 dBc as measured (Section 5.13), land on $nf$ and bias it (Figure 91) |
| AM/FM and sideband demodulation | Zurich MOD option: three demodulators per unit, sidebands $m f_c \pm n f_m$ up to order 32 | I | I | T | three demodulators per unit fit a lock-in image, but not beside the scope in one image (Section 5.8; Figure 92) |
| Phasemeter (digital PLL) | Zurich UHF-PID: PLL from 10 Hz to 600 MHz, bandwidth up to 300 kHz. Moku:Pro: 0.1 µrad/√Hz at 10 Hz, tracking 1 Hz–1 MHz. Red Pitaya: the digital PLLs above | I | I | T | white floor 0.14 µrad/√Hz (Eq. 44); $1/f$ and clock noise unmeasured (Figure 93) |
| Spectrum analyser (FFT, zoom) | Zurich: zoom FFT of demodulated data, spans up to 800 kHz (UHFLI). Moku:Pro: DDC and FFT, RBW from 0.62 Hz. Red Pitaya: 16,384-point FFT | N | N | N | FFT of transferred records; long records give fine RBW (Figure 94) |
| Real-time spectrum analyser | none of the three offers one | T | T | T | dedicated image: 77 of 95 BRAM36 for a 62.5 MHz real-time span; 125 MHz takes most of the DSP (Section 5.8; Figure 95) |
| SDR, multi-channel DDC receiver | Red Pitaya: [Pavel Demin's receivers](https://pavel-demin.github.io/red-pitaya-notes/), 8 DDCs at 48–192 kSa/s | I | I | T | floor of Eq. (47); output at most 3.6 MSa/s complex (Eq. 45); planned with the high-resolution digitizer in `DDC_and_hires_implementation_plan.md` (Figure 96) |
| Time tagging, interval statistics | Zurich UHF-CNT: time stamps at 4.44 ns resolution. Moku:Pro: interpolating sampled TDC, < 20 ps rms | I\* | I\* | T\* | interpolation on 1.25 GSa/s; jitter set by front-end noise and sampling jitter, at most about 50 ps rms by OOS's reading (Section 5.10); planned gap-free, with an edge preview, in `Time_tagging_implementation_plan.md` (Figure 97) |
| Pulse-height and counting histograms | Zurich UHF-CNT: 4 gated counters to 225 MHz. Red Pitaya: Demin's MCPHA, threshold counters | I\* | I\* | T\* | 16 BRAM36 per 16k × 32-bit histogram (Eq. 46; Figure 98); planned in `MCA_implementation_plan.md`, which counts 16 BRAM36 per 16k histogram in 1024 × 36 primitives |
| Boxcar and periodic waveform averaging | Zurich UHF-BOX: 2 units, gates from 556 ps, a periodic waveform analyser of 1024 phase bins; MF-BOX: gates from 17 ns. Red Pitaya and Moku: none | I\* | I\* | T\* | gated sums on 0.8 ns samples, triggered from an input or the generator (Figure 99); a 1024-bin analyser with 64-bit sums takes 2 BRAM36 by Eq. (46) |
| Phase noise, Allan deviation | Zurich: zoom FFT of phase and frequency. Moku:Pro phasemeter with PSD and Allan deviation; Koheron's phase-noise analyser on the Red Pitaya | I\* | I\* | T\* | gap-free data for Allan deviation; two-channel cross-spectrum (Eq. 48; Figure 100) |
| Arithmetic on results (ratios, normalisation) | Zurich UHFLI: Arithmetic Unit on any signal of the aux outputs | I\* | I\* | T\* | a few DSP slices in the fabric, or software for slow data (Figure 101) |
| Data logging, streaming | Zurich UHFLI: demodulator data at 1.6 MSa/s over 1 GbE, digitizer at 14 MSa/s. Moku:Pro: 10 MSa/s to its SSD. Red Pitaya: 62.5 MB/s over the network | N | N | N | 3.6 MSa/s complex (Eq. 45), the range of Zurich's demodulator streams; raw full-rate streaming is blocked (Figure 102) |
| Function and arbitrary generator | Zurich UHF-AWG: 2 channels at 1.8 GSa/s, 128 MSa per channel, sequencer branching on measured results within 1 µs. Moku:Pro: 4 channels to 500 MHz. Red Pitaya: 2 channels to 50 MHz | B | N | N | DHO S: stock 25 MHz, own DDS to 60 MHz (Sections 5.9, 5.11), branching on demodulator results in the fabric, long waveforms only through the DDR3 (Section 5.5); MHO900: 2 channels to 100 MHz (Figure 103) |
| Frequency response, impedance | Zurich MF-IA: 1 mΩ–1 TΩ at 0.05 % basic accuracy, six compensation methods; Sweeper. Moku:Pro: 10 mHz–500 MHz. Red Pitaya: Bode 1 Hz–60 MHz, LCR meter with an add-on module | N\* | N | N | the software fixes of Section 3.4, compensation included; without a generator an external source; currents through an external shunt or amplifier; coherent version in an own image (Section 5.9; Figure 104) |
| PID or IIR filter, input to output | Zurich UHF-PID: 4 controllers, 1.5 µs minimum delay, loop filter up to 300 kHz, PID Advisor and Auto Tune. Moku:Pro: 150 kHz at 30°. PyRPL: about 200 ns delay | B | I | T | one output; 420–125 kHz by Eq. (43), against 83 kHz for 1.5 µs; model-based tuning is software and portable (Figure 105) |
| Optical PLL, offset lock | Zurich UHF-PID: PLL to 600 MHz, up to 300 kHz. Red Pitaya: digital PLL, 565 ns, about 225 kHz. Moku: laser lock box as a PLL | B | I | T | one output suffices; beat note within the input bandwidth (Figure 106) |
| Laser lock box (PDH) | Moku:Pro: modulation, demodulation, fast and slow PIDs, scan, lock assist. Red Pitaya: PyRPL's lockbox, [Linien](https://github.com/linien-org/linien). Zurich: lock-in with the PID option and output adders | B | T | T | needs a modulation and a feedback output: the DHO S has one, which works only if both drive the same actuator (a diode laser's current) or with an external modulation source; the MHO900 has two (Figure 107) |
| Dither locks of several actuators | Moku: multichannel lock-in control of photonic ICs. Zurich UHFLI: 8 oscillators, 4 aux outputs | B | T | T | four inputs could demodulate four dither tones, but each actuator needs an output (Figure 108) |
| Pulsed transmit and receive (NMR, ultrasound, FMCW) | Red Pitaya: Demin's pulsed NMR, the OCRA and MaRCoS consoles, an FMCW radar kit. Zurich: AWG with boxcar and counters | B | T | T | transmit on the generator, receive by DDC; a gate or blanking pulse can use `AUX OUT`, an FPGA output (Figure 109) |
| Several instruments at once | Moku: multi-instrument mode, partial reconfiguration, 4 slots on the Pro. Zurich: options run side by side in one instrument | T | T | T | a scope with two demodulators and a PID servo fits in one image and switches modes at once; a spectrum analyser or more demodulators pass the 85 % limit (Section 5.8) and need a separate image, 5–15 s per switch (Section 5.3); partial reconfiguration not tried (Figure 110) |
| User-programmable FPGA slot | Moku Compile; Red Pitaya's open Vivado flow, PyRPL, Koheron SDK. Zurich: none current; the HF2LI-RT, a processor programmed in C, is discontinued | T | T | T | needs the pin map and an open shell around ADC, PCIe and DAC (Sections 5.3, 5.6; Figure 111) |
| Threshold logic to a digital output | Zurich MFLI Threshold Unit: 4 units, conditions on demodulator and PID values combined into TTL outputs | I | I | T | one bit on `AUX OUT`, an FPGA output; the MHO900's `AUX OUT` is not characterised (Figure 112) |
| External reference, multi-unit sync | Zurich: 10 MHz in and out, rubidium clock option, multi-device sync to better than 1 ns (UHFLI). Moku:Pro: 10 MHz in and out. Red Pitaya: external clock on some boards | B | B | B | no reference input on any model (Figure 113) |
| Current or differential input | Zurich MFLI: current input with ranges from 1 nA to 10 mA, 15 fA/√Hz typical at 100 Hz on the 1 nA range; differential voltage inputs | B | B | B | needs an external transimpedance or differential amplifier; two channels subtracted make a pseudo-differential input limited by their matching (Figure 114) |
| Fast digital outputs, patterns | Zurich: 32-bit DIO. Moku:Go: 16 DIO at 125 MSa/s. Red Pitaya: 16 GPIO | B | B | B | one bit only, `AUX OUT`, which an own image can drive (a trigger, gate or lock flag); the logic-analyser port is input-only (Figure 115) |
| 10–100 GbE streaming | Moku:Delta: Gigabit Streamer | B | B | B | 100 Mbit Ethernet, USB 2.0 (Figure 116) |

![Figure 88](figures/wishlist_matrix.png)

*Figure 88. Feasibility of the wishlist functions on a DHO800/DHO900 without generator, on the DHO S models and on
the MHO900, as judged in the table above. Lines separate the functions that only measure, those that need an analog
output, and platform features. Script: `scripts_archive/wishlist_matrix.py`.*

![Figure 89](figures/flow/mn_5_12_a.png)

*Figure 89. The one-bit digital output: by OOS's register tests on a DHO924S, `AUX OUT` is one FPGA output behind a 3.3 V buffer, and register 0x1430 selects trigger out, a trigger flag, a constant low or the pass/fail pulse; Rigol specifies at least 2.5 V open-circuit. An own image can therefore put any logic signal on it, one bit wide, but its edge speed has not been measured (Section 5.12). Script: `scripts_archive/flow_main_b.py`.*

**What the list shows.**
- *The measuring half is where the DHO is strong.* With an own image, a gap-free lock-in with several
  demodulators, a phasemeter, a DDC receiver, a time tagger and histogram counters all fit. The DHO's four inputs,
  1.25 GSa/s and programmable front end then beat a Red Pitaya on bandwidth and channel count (Section 5.10).
- *The output half is where it is weak.* There is one output, on the S models only, no reference input and no fast
  digital output. A single-actuator loop is realistic on a DHO S: a PID, an offset lock, or a PDH lock that modulates
  and corrects a diode laser through its current. A lock box with separate modulation and slow outputs, or several
  actuators, needs external hardware. A comb with $f_\text{CEO}$ and $f_\text{rep}$ loops needs two outputs (Figure 117), so two
  DHO S units or one MHO900.
- *Little works in software alone:* spectrum analysis, frequency response and logging. Everything that must see every
  sample needs an own image, and none is public yet (Section 6.3).
- *Against Zurich Instruments the converter is not the gap.* The UHFLI's own 12-bit ADC is noise-limited per sample
  at a similar level, and its 90–100 dB of dynamic reserve comes from narrowband processing that an own image can do
  as well. The gap is the analog hardware: a low-noise front end (with a current input on the MFLI), signal and
  auxiliary outputs, digital lines, a reference input and synchronisation across instruments. Zurich's functions that
  are software at heart (PID Advisor and Auto Tune, AM/FM and sideband demodulation, boxcar and periodic waveform
  averaging, threshold logic, arithmetic, impedance compensation) are I or N in the table.
- *On the MHO900* the T entries that come from the toolchain become I on boards with the XC7K160T (hardware codes 1
  and 8–11, Section 7.2), and its two generator channels make it the better servo platform.

![Figure 90](figures/flow/mn_w01.png)

*Figure 90. The wishlist's gap-free lock-in with several demodulators: the signal and, for an external reference, a second channel feed four to eight demodulators in an own image, which deliver gap-free $X$ and $Y$; the dotted path is the reduced version that works now, software on gapped records (Section 5.1). Class I* on the DHO and the DHO S and T* on the MHO900, with the per-sample noise of a 12-bit ADC, as in the UHFLI (Sections 5.8 and 5.13). Script: `scripts_archive/flow_main_b.py`.*

![Figure 91](figures/flow/mn_w02.png)

*Figure 91. Harmonic demodulation with demodulators at $f$, $2f$, $3f$, … in an own image. The scope's own harmonics of a strong fundamental, −47 to −58 dBc as measured (Section 5.13), land on $nf$ and bias the readings; class I* on the DHO and the DHO S, T* on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 92](figures/flow/mn_w03.png)

*Figure 92. AM, FM and sideband demodulation with three demodulators per unit, at the carrier $f_c$ and the sidebands $f_c \pm f_m$. Three demodulators fit a lock-in image, but not beside the scope in one image (Section 5.8): class I on the DHO and the DHO S, T on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 93](figures/flow/mn_w04.png)

*Figure 93. Phasemeter: a demodulator as phase detector, a loop filter and an NCO form a digital PLL that tracks the input's phase. Its white floor is 0.14 µrad/√Hz by Eq. (44), while the $1/f$ region and the close-in phase noise of the sample clock are unmeasured; class I on the DHO and the DHO S, T on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 94](figures/flow/mn_w05.png)

*Figure 94. Spectrum analysis by an FFT of records transferred from the stock FPGA, computed in OOS; long records give a fine RBW. Class N on all three: it works today. Script: `scripts_archive/flow_main_b.py`.*

![Figure 95](figures/flow/mn_w06.png)

*Figure 95. Real-time spectrum analyser as in Figure 64: down-converter, decimating filter, an FFT on every sample with overlap, and a density map in block RAM. It needs a dedicated image, 77 of 95 BRAM36 for a 62.5 MHz real-time span, while 125 MHz takes most of the DSP slices (Section 5.8): class T on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 96](figures/flow/mn_w07.png)

*Figure 96. SDR receiver: several DDCs in an own image, their output sent from the RK3399 to a computer. The noise floor follows Eq. (47), and the output is at most 3.6 MSa/s complex over the rear USB 2.0 gadget by Eq. (45); class I on the DHO and the DHO S, T on the MHO900, planned with the high-resolution digitizer in `DDC_and_hires_implementation_plan.md`. Script: `scripts_archive/flow_main_b.py`.*

![Figure 97](figures/flow/mn_w08.png)

*Figure 97. Time tagging: an edge detector interpolating on the 1.25 GSa/s samples delivers gap-free time stamps, with a jitter set by front-end noise and sampling jitter, at most about 50 ps rms by OOS's reading (Section 5.10). The dotted path is the reduced version on gapped records; class I* on the DHO and the DHO S, T* on the MHO900, planned with an edge preview in `Time_tagging_implementation_plan.md`. Script: `scripts_archive/flow_main_b.py`.*

![Figure 98](figures/flow/mn_w09.png)

*Figure 98. Pulse-height and counting histograms in block RAM: a 16k × 32-bit histogram takes 16 BRAM36 by Eq. (46). The dotted path is the reduced version on gapped records; class I* on the DHO and the DHO S, T* on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 99](figures/flow/mn_w10.png)

*Figure 99. Boxcar and periodic waveform averaging: gated sums on 0.8 ns samples, triggered from an input or the generator, and a 1024-bin periodic waveform analyser with 64-bit sums in 2 BRAM36 by Eq. (46). Class I* on the DHO and the DHO S, T* on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 100](figures/flow/mn_w11.png)

*Figure 100. Phase noise and Allan deviation: the same signal on two channels at 625 MSa/s each, two phase demodulators and gap-free data, from which the cross-spectrum and the Allan deviation are computed; $M$ averaged cross-spectra lower the two channels' uncorrelated noise by $5\log_{10}M$ dB (Eq. 48). Class I* on the DHO and the DHO S, T* on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 101](figures/flow/mn_w12.png)

*Figure 101. Arithmetic on results, such as ratios and normalisation: a few DSP slices in the fabric, or software for slow data (dotted path). Class I* on the DHO and the DHO S, T* on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 102](figures/flow/mn_w13.png)

*Figure 102. Data logging and streaming from the RK3399 to a computer: 14.4 MB/s over the rear USB 2.0 gadget, 3.6 MSa/s complex by Eq. (45), or 11.7 MB/s, 2.9 MSa/s complex, over the 100 Mbit Ethernet (Section 5.7). Class N on all three, the range of Zurich's demodulator streams; raw full-rate streaming is blocked. Script: `scripts_archive/flow_main_b.py`.*

![Figure 103](figures/flow/mn_w14.png)

*Figure 103. Function and arbitrary generator: the DDS in the FPGA plays into the S models' AD9744 and analog chain, stock to 25 MHz and with an own DDS to 60 MHz (Sections 5.9 and 5.11), with long waveforms only through the DDR3 (Section 5.5). Class B on the DHO, which has no generator board, and N on the DHO S and the MHO900, whose two channels reach 100 MHz. Script: `scripts_archive/flow_main_b.py`.*

![Figure 104](figures/flow/mn_w15.png)

*Figure 104. Frequency response and impedance with OOS's Bode and the software fixes of Section 3.4: a generator, built in or external, drives the device under test, whose input and output are recorded on two channels, with currents through an external shunt or amplifier; the dotted path is the coherent version in an own image (Figure 73). Class N* on the DHO and N on the DHO S and the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 105](figures/flow/mn_w16.png)

*Figure 105. PID or IIR filter from input to output: the plant's signal is filtered in an own image and fed back through the one DAC. For a total delay of 0.3–1 µs, Eq. (43) gives 420–125 kHz of loop bandwidth, against 83 kHz for the UHFLI's 1.5 µs; class B on the DHO, which has no analog output, I on the DHO S and T on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 106](figures/flow/mn_w17.png)

*Figure 106. Optical phase lock: the beat note of two lasers, within the input bandwidth, is phase-detected and fed back to a laser's current through the one DAC output, which suffices. Class B on the DHO, which has no output, I on the DHO S and T on the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 107](figures/flow/mn_w18.png)

*Figure 107. Laser lock box (Pound–Drever–Hall): the photodiode signal is demodulated, and the correction and the modulation are summed into the one output. That works only if both drive the same actuator, such as a diode laser's current, or with an external modulation source; class B on the DHO and T on the DHO S and on the MHO900, which has two outputs. Script: `scripts_archive/flow_main_b.py`.*

![Figure 108](figures/flow/mn_w19.png)

*Figure 108. Dither locks of several actuators: four inputs could demodulate four dither tones, but each actuator needs an output of its own, and the DHO S has one. Class B on the DHO and T on the DHO S and the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 109](figures/flow/mn_w20.png)

*Figure 109. Pulsed transmit and receive (NMR, ultrasound, FMCW): a pulse sequence from the DDS goes out through the generator and the echo is received by a DDC; a gate or blanking pulse can use `AUX OUT`, an FPGA output. Class B on the DHO, which has no generator, and T on the DHO S and the MHO900. Script: `scripts_archive/flow_main_b.py`.*

![Figure 110](figures/flow/mn_w21.png)

*Figure 110. Several instruments at once: a scope with two demodulators and a PID servo fits one image and switches modes at once, while a spectrum analyser or more demodulators pass the 85 % limit and need a separate image, 5–15 s per switch (Sections 5.3 and 5.8); partial reconfiguration has not been tried. Class T on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 111](figures/flow/mn_w22.png)

*Figure 111. A user-programmable FPGA slot inside an open shell around ADC capture, PCIe and DAC. It needs that shell and the pin map, which is not public (Sections 5.3, 5.6 and 6.3): class T on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 112](figures/flow/mn_w23.png)

*Figure 112. Threshold logic to a digital output: conditions on demodulator or PID values, combined into one bit on `AUX OUT`, an FPGA output (Figure 89). Class I on the DHO and the DHO S, T on the MHO900, whose `AUX OUT` is not characterised. Script: `scripts_archive/flow_main_b.py`.*

![Figure 113](figures/flow/mn_w24.png)

*Figure 113. External reference and multi-unit synchronisation: a 10 MHz reference would need a reference input to the sample-clock PLL, and no model has one. Class B on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 114](figures/flow/mn_w25.png)

*Figure 114. Current or differential input: the scope has no current input, so an external transimpedance or differential amplifier is needed in front; two channels subtracted make a pseudo-differential input limited by their matching. Class B on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 115](figures/flow/mn_w26.png)

*Figure 115. Fast digital outputs and patterns: an own image can drive only one bit, on `AUX OUT`, as a trigger, gate or lock flag; there are no parallel outputs, and the logic-analyser port is input-only. Class B on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 116](figures/flow/mn_w27.png)

*Figure 116. 10–100 GbE streaming: the scope's ports are the 100 Mbit Ethernet, 11.7 MB/s measured, and USB 2.0, 14.4 MB/s measured over the rear gadget (Section 5.7); no faster port exists. Class B on all three. Script: `scripts_archive/flow_main_b.py`.*

![Figure 117](figures/flow/mn_5_12_b.png)

*Figure 117. A frequency comb's $f_\text{CEO}$ and $f_\text{rep}$ loops on one DHO S: the two inputs and the two loops fit, but the loops need two outputs and a DHO S has one, so the comb needs two DHO S units or one MHO900 (Section 5.12). Script: `scripts_archive/flow_main_b.py`.*

### 5.13 Is the ADC limited by noise or by distortion?

For a lock-in the distinction decides what the measured 7.6–7.9 effective bits mean. Noise averages away in a
lock-in's narrow bandwidth; spurs and harmonics do not.

**The test that separates them.** OOS's error budget (Section 5.10; Figure 118) used the same 1.6 Vpp sine at 0.25, 0.5 and
1 V/div. Relative to full scale the sine therefore sits at

$$
S = 20\log_{10}\frac{V_\text{pp}}{8.74\,V_\text{div}} = -2.7,\ -8.7,\ -14.7\ \text{dBFS} , \tag{49}
$$

and every level the budget gives in dBc, relative to the sine, converts to full scale as

$$
L_\text{FS} = L_\text{c} + S . \tag{50}
$$

Noise or spurs that the scope makes after its range switching keep the same $L_\text{FS}$ when the range changes.
Anything that rides on the signal, from the source or from a stage that sees the same volts at every range, keeps
the same $L_\text{c}$, so its $L_\text{FS}$ falls by 12 dB from 0.25 to 1 V/div. Figure 119 plots both kinds.

![Figure 118](figures/flow/mn_5_13_a.png)

*Figure 118. The range-stepping test of OOS's error budget: the same 1.6 Vpp sine at 0.25, 0.5 and 1 V/div sits at −2.7, −8.7 and −14.7 dBFS (Eq. 49), and each level in dBc converts to full scale by Eq. (50). Noise made after the range gain keeps its level in dBFS, and anything riding on the signal keeps its level in dBc: the noise stays at −48.7 to −53.6 dBFS and is the scope's own, while the harmonics stay at −47 to −58 dBc and follow the signal, which only a filtered external source can settle (Section 5.13, Figure 119). Script: `scripts_archive/flow_main_b.py`.*

**What the data show** (OOS `docs/protocols/adc-mode.md` §6.1, DHO924S CH1, 1.25 GSa/s, cores matched):
- *The noise is the scope's own.* At 1 and 10 MHz it sits at −48.7 to −53.6 dBFS on all three ranges, while the
  signal drops by 12 dB. With the input open, the yottabyte fork's author measured about 1.0 mV rms at 100 mV/div and
  1.25 GSa/s, from point-to-point differences after the cores were matched (dekajoule `docs/fork/core-offset.md`,
  round 13). That is −49.8 dBFS, the same level without any signal. In 12-bit steps the noise is

  $$
  \sigma = \frac{2^{12}}{2\sqrt{2}}\,10^{L_\text{FS}/20} = 1448 \times 10^{-50/20} = 4.6\ \text{LSB} , \tag{51}
  $$

  and 3.0–5.3 LSB rms over the measured cases. Quantisation contributes 0.29 LSB rms, at −74.0 dBFS, so the noise is
  analog. Since it does not change with V/div, it arises after the range gain, in the ADC or in the stage that drives
  it. A front-end input noise of, say, 10 nV/√Hz over 250 MHz would add only about 0.2 mV rms, −64 dBFS at
  100 mV/div.
- *The harmonics follow the signal.* They stay at −47 to −58 dBc on all three ranges, so in full-scale terms they
  fall with V/div, along the dotted line of Figure 119. They therefore come from the source, whose harmonics Rigol
  specifies only at −40 dBc (Section 5.11), or from a stage that sees the same volts at every range. Harmonics made
  by the ADC itself would fall in dBc as the signal leaves the top of its range. In the four-channel mode the 1 MHz
  harmonics read −59 dBc against −49 dBc in the one-channel mode, with the same source, so part of them may belong to
  the eight-core mode. Only a filtered external source can settle this.
- *Noise carries most of the error power.* With the cores matched it carries 65 % and 51 % of the error power at 1
  and 10 MHz on 0.25 V/div, where harmonics and noise are about equal, and 83–89 % on 0.5 and 1 V/div even against
  the worst harmonic of each range. Gain and timing corrections of the cores would add at most 0.1 dB of SINAD up to
  10 MHz (Section 5.10).
- *At 50 MHz a signal-dependent part appears.* The noise rises to −38 to −43 dBFS. It needs the signal, since the open
  input sits at −50 dBFS, and from 10 to 50 MHz it grows by 14 dB, as jitter does. At 0.25 V/div it equals about
  50 ps rms. It also grows with V/div, which jitter alone would not do. Whether it comes from the generator's clock,
  from the sample clock or from a range-dependent effect in the front end is open.

![Figure 119](figures/adc_noise_vs_range.png)

*Figure 119. Noise and harmonics of OOS's error budget (DHO924S CH1, 1.6 Vpp sine from the built-in generator,
1.25 GSa/s, cores matched), referred to full scale by Eqs. (49) and (50) and plotted against the vertical scale, with
the open-input noise at 100 mV/div. The shaded band is the noise level implied by Rigol's typical ENOB of 8.0–8.5 bits
for the MHO900. The dotted line is a level fixed relative to the signal. Script:
`scripts_archive/adc_noise_vs_range.py`.*

**So, noise or distortion?** Per sample the chain is noise-limited. With a clean source its SINAD would approach the
noise alone, an SNR of 49–54 dB referred to full scale, i.e. 7.9–8.6 effective bits by
$\text{ENOB} = (\text{SNR} - 1.76)/6.02$. That brackets Rigol's typical 8.0–8.5 bits at 10 MHz for the MHO900, which
uses the same ADC (Section 7.3). Per FFT bin the chain is spur-limited, because a long record spreads the noise thin.
For a Hann window over $N$ points, the noise in one bin lies

$$
\Delta_\text{bin} = 10\log_{10}\frac{1.5}{N/2} \tag{52}
$$

below the integrated noise: 40 dB for the 32,768 samples of OOS's budget and 55 dB for $N = 10^{6}$. The −50 dBFS of
noise then appears at −90 to −105 dBFS per bin, under every harmonic and core spur.

**The ENOB blog post.** The post
["To ENOB or not to ENOB"](https://electronicprojectsforfun.wpcomstaging.com/to-enob-or-not-to-enob/) (Electronic
Projects for Fun, last updated 2025-10-11) measured a Rigol HDO4000, the series Rigol renamed DHO4000. Its main board
carries two ADCs marked "RIGOL RT8847IQ", the ADC of the DHO800/900, which have one; they serve its 4 GSa/s, against
1.25 GSa/s on the DHO ([EEVblog teardown photo DSC05853](https://www.flickr.com/photos/eevblog/52393925309/), markings
read at full resolution). The source was a 10 MHz sine from a Rigol DG1062Z behind the
author's low-pass filters, read as 1 Mpts records with ten spectral averages. The post reports about 10 bits
from about 10 mV full scale up to 2 V, which it puts down to harmonics such as the third at 30 MHz, falling to about
6.2 bits at the 100 µV/div setting, where noise rules. Its "SINAD", however, is the ratio of the carrier to the
second-highest peak of the averaged spectrum, which is an SFDR. By Eq. (52) the white noise lies 55 dB below its
integrated value in such a spectrum, so the method cannot see it. The post's own plots, read off its saved figures
(`scripts_archive/read_post_spectra.py`), do not show a line at the level that its 10 bits imply:
- The 10.07 bits reported at both 0.5 V and 2 V full scale correspond to $10.07 \times 6.02 + 1.76 = 62.4$ dB.
- In the plotted spectra the largest line away from the carrier lies 73.2 dB below it at 2 V full scale, the third
  harmonic at 30 MHz, and 77.2 dB below it at 0.5 V full scale, a line near 89 MHz. By the post's formula these
  would give 11.9 and 12.5 bits. At the 100 µV/div setting the largest line is the low-frequency end near 3 kHz,
  42.4 dB below the carrier, or 6.7 bits, against the 6.16 bits reported.
- The 62.4 dB can then only come from within a few hundred kHz of the carrier, where the plotted carrier hides the
  bins, for instance from its own window leakage or phase-noise skirt, and not from the harmonics.
- Summed as a THD, the harmonics in the 2 V spectrum come to −72.0 dBc over the second to fifth and −69.4 dBc over
  all of them up to 200 MHz, the twentieth; at 0.5 V the sums are −75.4 and −69.4 dBc. Put in place of SINAD, a THD
  gives a distortion-only ENOB, here 11.2–12.2 bits. It bounds the IEEE figure from above, since it leaves out the
  noise and the spurs that are not harmonics, and after a filter only the harmonics inside the band count.
- An integrated noise of −50 dBFS would hold the IEEE SINAD to about 8 bits.

Both readings are true, for different questions. The post's claim that ENOBs "cannot be overestimated by this method"
holds only when spurs carry most of the error power, which is not the case at −50 dBFS of noise. The post also found
that Rigol's HRES mode leaves its figures unchanged. A spur-based measure has to show that, since such a mode lowers
only the noise floor, which the measure ignores, so the finding says nothing about the noise that a filter removes
(Section 5.14). The post also says
that Rigol uses Texas Instruments ADCs. That conflicts with its own earlier statement that the chip is unknown, and
with the RT8847IQ marking.

**What it means for a lock-in.** The noise averages away: in a 1 Hz bandwidth the −50 dBFS per sample becomes the
137 dB of Eq. (33). The spurs do not. Harmonics and intermodulation of a large interferer, and the core patterns at
$k f_s/8 \pm f$ (−64 to −80 dBc after matching), bias the reading if they land on the reference. In a lock-in's
narrow bandwidth the DHO is therefore spur-limited for strong interferers. Their harmonics are at most −47 to −58 dBc
as measured here with the built-in generator, and at least 73 dB below the carrier in the HDO4000's plotted
spectra with a filtered source. A signal without strong interferers sees
only the noise, at the level that the measured density below gives for the reference frequency.

**A measured noise density.** The user's unit was measured at 1 mV/div and 1 V/div from 0.63 kHz to 625 MHz, the
Nyquist frequency of 1.25 GSa/s (Figure 120). The plot was digitized column by column, with its log axes fitted to
0.3 pixel (`scripts_archive/digitize_noise_density.py`), and the density was integrated as a one-sided spectrum
(`scripts_archive/noise_density_estimates.py`). A second plot of the same two ranges gives the same 100 MSa/s figures
within 0.05 bit. The plot does not record the unit's model, the input termination or the averaging. What it shows:
- *Per sample, 1 V/div agrees with the error budget.* Without its spectral lines the density integrates to 9.28 mV
  rms from 0 to 625 MHz, $20\log_{10}(9.28\ \text{mV}/3.090\ \text{V}) = -50.5$ dBFS, inside the −48.7 to −53.6 dBFS
  of OOS's test. From about 20 MHz up it lies near the white level that −49.2 dBFS per sample implies,
  $3.090\ \text{V} \times 10^{-49.2/20}/\sqrt{625\ \text{MHz}} = 0.43\ \mu\text{V}/\sqrt{\text{Hz}}$. The lines at
  multiples of 156.25 MHz, the cores' offset pattern, stand on top of it.
- *Below about 10 MHz the density rises.* It is 0.52 µV/√Hz at 10 MHz, 0.79 at 1 MHz, 2.0 at 100 kHz and about 17
  µV/√Hz at 10 kHz, the middle of a broad hump from 5 to 20 kHz. At 10 kHz the two ranges lie at −103 and −105
  dBFS/Hz, which would fit noise after the range gain, but the front end's $1/f$ noise alone explains the 1 mV/div
  value, and the records on every range below show that this part does not follow the range: it is fixed in volts
  at the input within each input path.
  Across the hump the 1 V/div density is 560 to 920 times the 1 mV/div one, close to the factor of 1000 between the
  ranges, but only 140 times at 1 kHz and 360 times at 50 kHz. In read-out codes, 7500 to a division, the two ranges
  meet at the hump's peak: $17.7\ \mu\text{V}/\sqrt{\text{Hz}} \times 7500/1\ \text{V} = 0.133$ and
  $20.6\ \text{nV}/\sqrt{\text{Hz}} \times 7500/1\ \text{mV} = 0.155$ codes/√Hz at 10 kHz
  (`scripts_archive/density_ratio.py`). The chip's offset DAC is not the hump's source. Noise of a fixed number of DAC
  codes scales with the input path's volts per code, 1.70 mV on the path of 1 V/div against 61 µV on that of 1 mV/div
  (CH3, OOS `docs/fork/afe-offset.md`), 28 times, and would put
  $17.7\ \mu\text{V}/\sqrt{\text{Hz}}/28 = 0.63\ \mu\text{V}/\sqrt{\text{Hz}}$ at 10 kHz on 1 mV/div, about 30 times
  the measured value. The front end takes a different input path at each of 1 mV/div, 100 mV/div and 1 V/div
  (Section 6.2), and the records below show the hump only on the paths from 100 mV/div up, scaled with each path, so
  it does not come from the ADC side. A forum user saw more low-frequency noise on CH1 than on CH2, nearer the chips'
  DC-DC converters (Section 6.2), so the channel measured matters as well; the records below are of CH1.
- *At 1 mV/div the front end rules.* Its white level is about 3 nV/√Hz above 3 MHz, with a $1/f$ rise below and
  lines at 0.7 to 2.8 MHz on it, close to the DHO804 figures that the MCA plan uses (3.16 nV/√Hz with a corner at
  0.57 MHz, its Section 2). Per sample it gives 72 µV rms, −32.6 dBFS.

So the decimation gain of Eq. (33), which assumes white noise, holds only for bands that reach well above 10 MHz
(Figure 120b). In a 100 MSa/s output the measured density leaves 9.2 bits at 1 V/div instead of 9.7, and in
narrower bands a full-scale sine keeps about 10 bits from 1 MHz down to 20 kHz and 10.8 bits in 10 kHz, where the
white model gives 12.5 to 15.9 bits (Section 5.14). A lock-in reads the density at its reference frequency rather
than a band from zero. On 1 V/div a full-scale sine has an SNR in 1 Hz of 138 dB at 100 MHz, as in Eq. (33), but
132 dB at 1 MHz, 124 dB at 100 kHz and 105 dB at 10 kHz; on 1 mV/div it has 121, 118, 113 and 103 dB at the same
frequencies.

![Figure 120](figures/noise_density_measured.png)

*Figure 120. (a) The noise density measured on the user's unit at 1 mV/div and 1 V/div, digitized from its plot and shown as a running median over 11 pixel columns, which shortens the spectral lines; dashed, the white level that −49.2 dBFS per sample implies at 1 V/div (Eq. 33) and the 1 mV/div model of the MCA plan (3.16 nV/√Hz with a $1/f$ corner at 0.57 MHz). (b) The effective bits of a full-scale sine in a band from 0 to $B$, from the density with its lines removed (a running median over 41 columns), against the white model; squares, the boxcars of Section 5.14's table at 1 V/div, placed at $B = f_s/(2R)$; circles, the 100 MSa/s output (Section 5.13). Script: `scripts_archive/noise_density_figure.py`.*

**Records on every range.** Why it matters: the digitized plot above covers two ranges of a unit whose model and input
termination it does not record, while a lock-in, the high-resolution modes and the MCA plan each work on one range,
and the noise below 10 MHz decides how far that range falls short of the white model. The user recorded the noise of a
DHO914S on all thirteen ranges from 1 mV/div to 10 V/div: CH1 alone at 1.25 GSa/s, 50 Mpts (40 ms) per record, saved
as the scope's `.bin` files with the scope on its USB-PD supply, 1, 50 and 100 mV/div again with a power bank as the
supply, 50 mV/div, 100 mV/div and 1 V/div with an alternative supply, and 50 mV/div and 1 V/div once more after the
stock self-calibration. The files record neither the input termination nor the bandwidth-limit setting. The densities
come from the user's PSD viewer (`noise_psd.py`: Welch averaging with a Hann window and 50 % overlap, 1024 points per
octave, at least 16 and at most 2000 averages, from 1.79 kHz), which stops at the scope's 125 MHz bandwidth. The same
estimator, run from 0.46 MHz to the Nyquist frequency, continues them to 625 MHz; where the two overlap, their band
powers agree to within 0.09 dB from 1 to 10 MHz and 0.01 dB from 10 to 125 MHz
(`scripts_archive/noise914_analysis.py`, results in `runs/noise914_dho914s/`). The density is quoted per full scale,
$L_d = 10\log_{10}S - 20\log_{10}\big(8.74\,V_\text{div}/(2\sqrt2)\big)$ in dBFS/Hz, with a full-scale sine as 0 dBFS
as in Eq. (49); on 1 V/div the reference is $8.74\ \text{V}/(2\sqrt2) = 3.090$ V rms. In the table, the noise per
sample is the rms of the samples about their mean; "without lines" is the density integrated from 1.79 kHz to 625 MHz
with every point above three times a running median over 101 points replaced by that median; "at the input" is the
density at 10 kHz in volts at the BNC; and the line widths are those of the MCA point below, from the trapezoid run
over each record.

| Range | Noise per sample | Without lines | $L_d$ at 10 kHz (dBFS/Hz) | $L_d$ at 1 MHz (dBFS/Hz) | At the input, 10 kHz | FWHM at 0.468 µs (keV) | at 1 µs | at 4.68 µs | at 25.6 µs |
|---|---|---|---|---|---|---|---|---|---|
| 1 mV/div | 42.0 µV, −37.3 dBFS | −37.9 dBFS | −102.3 | −118.4 | 23.7 nV/√Hz | 6.95 | 4.49 | 3.63 | 3.43 |
| 2 mV/div | 45.2 µV, −42.7 dBFS | −43.5 dBFS | −109.4 | −124.3 | 21.0 nV/√Hz | 3.52 | 2.30 | 1.84 | 1.71 |
| 5 mV/div | 62.1 µV, −47.9 dBFS | −50.1 dBFS | −116.9 | −131.6 | 22.0 nV/√Hz | 1.50 | 0.99 | 0.78 | 0.71 |
| 10 mV/div | 113.8 µV, −48.7 dBFS | −51.0 dBFS | −121.3 | −133.6 | 26.8 nV/√Hz | 1.04 | 0.74 | 0.52 | 0.45 |
| 20 mV/div | 206.7 µV, −49.5 dBFS | −53.0 dBFS | −127.7 | −138.3 | 25.7 nV/√Hz | 0.56 | 0.39 | 0.26 | 0.21 |
| 50 mV/div | 510.3 µV, −49.6 dBFS | −53.8 dBFS | −131.2 | −140.4 | 42.6 nV/√Hz | 0.41 | 0.29 | 0.18 | 0.14 |
| 100 mV/div | 1.50 mV, −46.3 dBFS | −47.8 dBFS | −98.8 | −124.3 | 3.5 µV/√Hz | 3.25 | 3.38 | 3.47 | 5.19 |
| 200 mV/div | 2.34 mV, −48.4 dBFS | −51.3 dBFS | −106.4 | −130.3 | 3.0 µV/√Hz | 1.60 | 1.65 | 1.69 | 2.38 |
| 500 mV/div | 6.53 mV, −47.5 dBFS | −49.2 dBFS | −100.3 | −127.4 | 14.9 µV/√Hz | 2.01 | 1.88 | 2.41 | 4.25 |
| 1 V/div | 10.70 mV, −49.2 dBFS | −52.4 dBFS | −107.1 | −133.2 | 13.6 µV/√Hz | 1.02 | 0.93 | 1.14 | 1.98 |
| 2 V/div | 19.01 mV, −50.2 dBFS | −54.2 dBFS | −113.6 | −138.1 | 13.0 µV/√Hz | 0.57 | 0.50 | 0.58 | 1.00 |
| 5 V/div | 58.03 mV, −48.5 dBFS | −50.7 dBFS | −102.6 | −129.9 | 115.0 µV/√Hz | 1.44 | 1.29 | 1.97 | 3.85 |
| 10 V/div | 101.14 mV, −49.7 dBFS | −53.2 dBFS | −107.2 | −135.2 | 135.2 µV/√Hz | 0.76 | 0.66 | 0.96 | 1.81 |
| White, −50 dBFS per sample | | | −138.0 | −138.0 | | 0.51 | 0.35 | 0.16 | 0.07 |

What the records show:
- *The converter's floor is the same in dBFS on every range from 10 mV/div up, and it is white to 625 MHz*
  (Figure 121). From 300 to 600 MHz it lies at −142.3 to −143.9 dBFS/Hz; on 1 V/div, for instance,
  $20\log_{10}\big(205\ \text{nV}/\sqrt{\text{Hz}}\,/\,3.090\ \text{V}\big) = -143.6$ dBFS/Hz, which over the band of
  625 MHz is $-143.6 + 10\log_{10}\big(6.25\times10^{8}\big) = -55.6$ dBFS per sample, and −54.4 to −56.0 dBFS over
  the ranges from 10 mV/div up. The 125 MHz bandwidth does not limit this floor, so 53 to 88 % of the noise power per
  sample on those ranges lies above 125 MHz (Figure 122). On 1 mV/div the input stage's white noise, 2.83
  nV/√Hz from 20 to 40 MHz, has fallen to half that power at 177 MHz and keeps falling, while the converter's floor
  does not. The chip's bandwidth filter therefore sits between the input stage and the converter's noise, and on
  1 mV/div only the converter's floor, −141.8 dBFS/Hz, is left from about 300 MHz up.
- *Lines carry as much as the floor.* The lines at multiples of 156.25 MHz, the cores' offset pattern that the
  digitized plot shows too, carry −52.5 to −53.8 dBFS on every range from 10 mV/div up, almost all of it above
  125 MHz. Together with the floor and the excess below 10 MHz they make the measured −48.7 to −50.2 dBFS per sample
  on 10, 20 and 50 mV/div and on 1, 2 and 10 V/div, the −50 dBFS of the error budget; without the lines these ranges
  carry −51.0 to −54.2 dBFS. The other four ranges carry −46.3 dBFS on 100 mV/div, −48.4 dBFS on 200 mV/div,
  −47.5 dBFS on 500 mV/div and −48.5 dBFS on 5 V/div, because of the excess below 1 MHz that the point after next
  explains. Any filter or shaper whose band ends well below 156 MHz removes the lines. Under OOS they are smaller from
  the start: since 14 November OOS matches the cores' offsets in software, learning the eight offsets per channel set,
  channel and sample rate from Hann-weighted means of each frame's first 65,536 samples and taking them off every
  sample in normal acquisition, though not off the min/max pairs of Peak or compression (`ui/src/board/dho/cores.rs`).
  Its notes give up to ±90 of the 7,500 codes per division, about ±6 converter steps, on a DHO924S after the stored
  calibration, the size of the ±4 to ±6 steps in these records; the cores' gains, about ±0.06 % apart, stay as they
  are. The code gives no reason, but the numbers do (`scripts_archive/gain_mismatch_numbers.py`). The gains are
  trimmed in hardware by the stored calibration, through the converter's gain register per core in steps of 1/2048
  (0.049 %) and the FPGA's fine gain, until every core's span lies within about 0.07 % of the reference (OOS
  `docs/protocols/self-cal.md` §14.5), so ±0.06 % is that tolerance, and OOS's notes report a per-start scatter for
  the offsets but none for the gains. A spread $g_k$ of the gains multiplies the signal by a pattern of period 8,
  whose components $P_m = \tfrac{1}{8}\sum_k g_k e^{-2\pi i mk/8}$ shift copies of the signal by $m f_s/8$; by
  Parseval's theorem the copies carry $\sum_{m=1}^{7}|P_m|^{2} = \sigma_g^{2}$ of the signal's power, with
  $\sigma_g$ the gains' rms spread about their mean. Within ±0.06 % that is −64.4 dBc at most (four cores against
  four) and about −70 dBc for gains spread at random, each image line near −75 dBc. That lies below the harmonics of
  −47 to −58 dBc (Figure 118), grows and shrinks with the signal instead of standing there without one like the
  offset lines, and is 17 times inside the data sheet's DC gain accuracy of ±1 % (DSA37101-1110, p. 7). A gain is
  also harder to learn. An offset shows in any frame as a per-phase mean, known to 1.3 codes from one frame of
  65,536 samples against offsets of up to ±90 codes. A gain shows only through a signal: to 0.0035 % per frame with
  a full-scale sine, 0.35 % at −40 dBFS, and not at all with the input quiet. Its images are moreover as large as
  those of 0.95 ps of skew at 100 MHz, so a learner of gains alone would chase the skew as well.
- *Below 10 mV/div the input stage rules, with the corner that the MCA plan assumed.* On 1 mV/div the noise per
  sample is 42.0 µV rms, −37.3 dBFS. Fitted as $S = S_w(1 + f_c/f)$ with $S_w^{1/2} = 2.83$ nV/√Hz, its $1/f$ part
  gives $f_c$ = 0.51 to 0.69 MHz from 10 to 300 kHz, at 10 kHz for instance
  $f_c = \big((23.7/2.83)^{2} - 1\big)\times 10\ \text{kHz} = 0.69$ MHz. The forum readings on DHO804s that the MCA
  plan uses (its Section 3) gave 3.16 nV/√Hz and 52.2 µV per sample on a unit upgraded to 250 MHz, and a corner of
  0.57 MHz. This noise is fixed in volts at the input: at 10 kHz it is 21.0 to 26.8 nV/√Hz on every range from 1 to
  20 mV/div. Per sample it is $\sqrt{42.0^{2} - 9.8^{2}} = 40.9$ µV once the converter's −50 dBFS,
  $9.77\times10^{-3}\times V_\text{div}$ or 9.8 µV on 1 mV/div, is taken out, and the two shares are equal at
  $40.9\ \mu\text{V}/9.77\times10^{-3} = 4.2$ mV/div. They add to $\sqrt{40.9^{2} + 19.5^{2}} = 45.3$ µV on 2 mV/div
  and $\sqrt{40.9^{2} + 48.9^{2}} = 63.7$ µV on 5 mV/div, against the 45.2 and 62.1 µV measured.
- *The low-frequency excess is fixed in volts at the input within each input path* (the table). At 10 kHz the
  density at the BNC is 21.0 to 42.6 nV/√Hz on 1 to 50 mV/div, 3.0 to 3.5 µV/√Hz on 100 and 200 mV/div, 13.0 to
  14.9 µV/√Hz on 0.5 to 2 V/div and 115 to 135 µV/√Hz on 5 and 10 V/div. These groups are the front end's four input
  paths (Section 6.2: path 0 up to 10 mV/div, path 1 at 100 mV/div, path 2 at 1 V/div, path 3 at 10 V/div), which
  on this unit switch between 50 and 100 mV/div, between 200 and 500 mV/div and between 2 and 5 V/div. Path 0 has no
  hump; its low-frequency noise is the input stage's $1/f$. Paths 1 to 3 carry the hump from 5 to 20 kHz, larger by a
  factor of $13.8/3.25 = 4.3$ from path 1 to path 2 and $125/13.8 = 9.1$ from path 2 to path 3 (group means at 10
  kHz in µV/√Hz), as a source behind each path's divider would be. In dBFS the hump is therefore worst on the lowest
  range of each path: $L_d$ at 10 kHz is −98.8 dBFS/Hz on 100 mV/div, −100.3 dBFS/Hz on 500 mV/div and −102.6
  dBFS/Hz on 5 V/div, against −106.4, −113.6 and −107.2 dBFS/Hz on the highest ranges of the same paths, 200 mV/div,
  2 V/div and 10 V/div. It enters in the front end, behind the path's divider and ahead of the gain that changes
  within a path: a source after the chip would keep its level in dBFS on every range, and path 0's −127.7 and
  −131.2 dBFS/Hz on 20 and 50 mV/div rule that out. Whether it is the chip's own noise or its supply's, coupled in at
  that stage, is open; the records are of CH1, which a forum user found noisier at low frequencies than CH2
  (Section 6.2).
- *A power bank adds low-frequency noise at the input* (Figure 123). On 1 and 50 mV/div the power bank adds the same
  excess in volts at the BNC, 265 to 330 nV/√Hz from 3 to 10 kHz, 96 to 99 nV/√Hz at 30 kHz and 28 to 32 nV/√Hz at
  100 kHz, so it enters ahead of path 0's gain, which differs by a factor of 50 between the two ranges. From 1.8 to
  100 kHz that is +20.8 dB on 1 mV/div and +12.9 dB on 50 mV/div, and the noise per sample on 1 mV/div rises from 42.0
  to 69.2 µV, from −37.3 to −33.0 dBFS; on 50 mV/div it stays at 497 against 510 µV. On 100 mV/div the same 0.3 µV/√Hz
  would add $10\log_{10}\big(1 + (0.3/3.5)^{2}\big) = 0.03$ dB to the hump, and the two supplies agree to 0.14 dB
  there. Above 10 MHz they agree to within 0.7 dB on all three ranges. Whether the excess is ripple from the power
  bank's converter, or comes from the scope's ground floating differently against the bench without the USB-PD supply,
  is not recorded. The alternative supply, which the user recorded for this comparison on 50 mV/div, 100 mV/div and
  1 V/div, gives the adapter's density where the power bank does not (band powers over 16 segments of 2.5 ms per
  record, ± one standard error, `scripts_archive/noise914_supply_compare.py`). From 1.8 to 100 kHz it lies +0.39 ±
  0.14 dB from the adapter on 50 mV/div, where the power bank adds +12.8 dB, and +0.04 ± 0.19 and +0.43 ± 0.24 dB on
  100 mV/div and 1 V/div; at 10 kHz on 50 mV/div it gives 42.4 against 44.0 nV/√Hz. From 0.1 to 125 MHz it agrees with
  the adapter to within 0.6 dB on all three ranges, differences that are significant within the records but of the
  size by which the converter's own noise differs from one power-up to the next (on 50 mV/div the noisiest core
  carries 1.62 times the median core's rms noise in the record with the alternative supply and 1.45 times with the
  adapter). Above 125 MHz the band power follows the cores' lines, whose offsets every power-up moves anew (see the
  point on the self-calibration below), so it differs by −0.38 to −1.24 dB, while the floor between the lines agrees
  to within 0.5 dB. The adapter, the power bank and the alternative supply thus give the same density wherever the
  power bank adds nothing of its own, so noise coupled from the adapter is probably not a dominant part of these
  records, unless the supplies share the same ripple; a bench supply on a modified USB-C cable would settle it
  (`Power_supply_noise_test_plan.md`).
- *For the MCA, the quiet ranges meet the white model and the ranges with the hump do not* (Figures 124 and
  125). Through the MCA plan's plain trapezoid with a flat top of a quarter of the rise (its Eq. 6), for 3 MeV
  over 90 % of the range (its Eq. 4), the records give at a rise of 1 µs 0.39 keV on 20 mV/div and 0.29 keV on
  50 mV/div, against the 0.35 keV that −50 dBFS of white noise leaves, and 0.50 keV on 2 V/div, 0.66 keV on
  10 V/div, 0.93 keV on 1 V/div, 1.29 keV on 5 V/div, 1.65 keV on 200 mV/div, 1.88 keV on 500 mV/div and 3.38 keV on
  100 mV/div; on 1, 2, 5 and 10 mV/div the input stage leaves 4.49, 2.30, 0.99 and 0.74 keV. The trapezoid run over
  the records themselves gives the integral of the density times $|H|^{2}$ to within 1.6 % at every rise from 0.1
  to 25.6 µs, so the noise below the spectra's start at 1.79 kHz does not change these values. On path 0 the line
  keeps narrowing toward long rises, to 0.21 keV on 20 mV/div and 0.14 keV on 50 mV/div at 25.6 µs, while on paths
  1 to 3 it widens beyond rises of 0.3 to 1.6 µs as the trapezoid's band reaches the hump, to 1.98 keV on 1 V/div at
  25.6 µs.
  Behind the MCA plan's pole-zero correction for 50 µs tails the line widths change by at most 0.2 % at 1 µs and
  3.1 % at 4.68 µs; at 25.6 µs they grow by 5.5 to 6.1 % on paths 1 to 3 and by 25 to 71 % on path 0, where the
  correction passes the input stage's $1/f$ noise below about 3 kHz. The digitized plot's 1 V/div gave 1.15 keV at
  1 µs and 2.6 keV at 25.6 µs through the plain trapezoid (MCA plan Sections 2 and 3); the DHO914S's 1 V/div gives
  0.93 and 1.98 keV, since its density lies 1.3 to 1.9 dB lower, 13.6 against 17 µV/√Hz at 10 kHz, 1.64 against
  2.0 µV/√Hz at 100 kHz and 0.68 against 0.79 µV/√Hz at 1 MHz.
- *The converter's floor ripples every 10.9 to 11.0 MHz, because the noise of one ADC core has a memory of 14
  conversions* (Figure 126). On the eight ranges examined from 10 mV/div up, the density per full scale rises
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
  OOS, which sets up the converter itself, would show whether the stock set-up causes it. The stock self-calibration
  already rearranges it (next point).

- *After the stock self-calibration the cores' memory of 14 conversions is rearranged, and the ripple with it, while
  the same core stays the noisiest* (Figures 127 and 128). The user recorded 50 mV/div and 1 V/div once
  more after running the stock firmware's self-calibration. The noisiest core is still the one of all earlier records,
  recognised by the offset pattern as before (the aligned patterns correlate by 0.87 and 0.93), and its noise above
  3 MHz is still 1.40 and 1.17 times the median core's. Its correlation with its own conversion 14 earlier, however,
  has fallen to −0.079 and −0.031, from −0.46 to −0.53 in every earlier record on these two ranges. On 50 mV/div three
  more cores had correlated with their own conversion 14 earlier, by −0.21 to −0.33, −0.14 to −0.28 and −0.12 to
  −0.15, and several pairs at 115 and 116 samples by −0.28 to −0.50. After the calibration these three cores lie
  within ±0.04 and the pairs at 115 and 116 samples within ±0.20, while the core two slots after the noisiest one now
  correlates with its own conversion 14 earlier by +0.38 (+0.23 on 1 V/div, against −0.02 to +0.06 before) and pairs
  at 110 to 113 samples correlate by +0.22 to +0.32 (Figure 127c, d). The memory near 14 conversions has thus
  changed place and sign. It shows in the record's own correlation $R(L)$, the mean over the eight cores of each
  core's covariance with the sample $L$ earlier, divided by the mean variance: summed over the lags from 100 to 130,
  with its smooth part removed (its running median over 17 lags, which the front end's residual low-frequency noise
  leaves after the 3 MHz high-pass), it goes from −0.28 to −0.39 to +0.08 on 50 mV/div and from −0.20 and −0.30 to
  +0.02 on 1 V/div (`scripts_archive/noise914_cal_warmup.py`). The density follows, since
  $S(f) = S_0\big(1 + 2\sum_{L} R(L)\cos(2\pi f L/f_s)\big)$: a negative $R$ near 112 to 116 samples puts the peaks at
  odd multiples of about 5.5 MHz, and a positive one at multiples of about 11 MHz, where they now sit
  (Figure 127a, b). The ripple's rms from 3 to 600 MHz (the rms deviation of the log density from its running
  median over 20 MHz, with the lines removed and smoothed over 1 MHz) halves, from 1.76 to 2.12 dB to 0.95 dB on
  50 mV/div and from 1.33 and 1.66 dB to 0.64 dB on 1 V/div. The correlations account for it to within 20 %: by
  Parseval's theorem the rms that the sharp part of $R$ implies, $(10/\ln 10)\sqrt{2\sum_{L=60}^{400} R(L)^{2}}$, is
  1.75 to 2.52 dB before and 0.98 dB after on 50 mV/div, and 1.11 and 1.48 dB before and 0.70 dB after on 1 V/div. The
  band power from 3 to 600 MHz without lines goes from −53.17 to −53.85 dBFS to −54.54 dBFS on 50 mV/div and from
  −52.89 and −53.23 to −53.57 dBFS on 1 V/div, and the median core's noise falls by 0.3 to 0.6 dB.

  The self-calibration is documented only through OOS's reverse engineering of the stock firmware (OOS
  `docs/protocols/self-cal.md`, read 6 December 2026). It runs up to seven items in a fixed order, and an error stops
  the later ones (its §1.2): the converter's data link (the sync delay, the lanes' eye scan and the core alignment,
  the same steps that every start runs, nothing saved), the cores' gain and offset, the cores' sampling phase, the
  front end's zero, the vertical scale tables, the external trigger input and the FPGA's DDR memory. The
  gain-and-offset item matches the eight interleaved cores to each other without an external signal (its §4 and §14.3
  to §14.6). With all eight cores on one channel at about 50 mV/div, the front end's own 16-bit offset DAC sets two DC
  levels, and each core's span between them is measured. A 2-bit fine gain per core slot in the FPGA (register 0x1058)
  raises the cores with the smaller spans by about 0.2, 0.4 to 0.8 or 1.2 %. The converter's own gain trim per core
  (registers 0x15 + 8n, 7 bits of 1/2048, about 0.05 % each) is then iterated until every span lies within 32 codes,
  about 0.07 %, of the reference, and the offset trim per core (registers 0x14 + 8n, 11 bits of one converter step)
  until every core lies within ±1.5 steps of mid-scale. The results go to `cal_adc.hex`, which every start applies
  again; typical stored trims are −16 to +15 gain steps, about ±0.75 %, and −74 to +52 offset steps (its §14.10). The
  phase item trims the cores' sample-clock delays from an external sine and is of no use without one (its §5, §8 and
  §14.11), and the DDR item reprograms the FPGA's flash and ends with a forced power cycle (its §8). The vertical item
  measures, for each gain configuration of the front end, the real V/div and the offset-DAC code that centres the
  trace, in four passes whose bandwidth settings stand for four groups of bandwidth limits (its §2.1); every limit
  then takes the zero of its group. On a DHO924S after a self-calibration the zeros of the eight limits differ by up
  to 0.04 div, while on a DHO802 the 5 MHz limit sits 0.62 div off from 1 V/div up, where full bandwidth and 20 MHz
  are right (dekajoule/oos issue #817, one report each). Besides, every
  start runs an internal trim of the converter whose result is not stored (OOS `docs/protocols/cold-boot.md` §3.6); on
  a DHO804 it moves the cores' offsets by 2 to 6 steps from one start to the next, while within a start they agree to
  about 0.2 step (dekajoule `docs/fork/core-offset.md`, round 17). OOS has a self-calibration of its own, on the page
  System > Self-cal, since its first public version and in every release. Its vertical item is the default and has
  been verified on a unit, with gains within −0.50 to +0.52 % of the factory table on input path 0 and +0.02 to
  +0.12 % on the others (`self-cal.md` §13). The front end's zero is an option, off by default, because two of its
  trims scatter by ±15 codes between runs. The core item is an option too, off by default; it sets the FPGA's fine
  gains to zero and corrects by the converter's core gains alone (its §15). Its first run on a unit, a DHO924S,
  converged for CH1 alone and CH2 alone but not for CH3 alone: there one step of a core's offset register moved the
  core by only 0.5 to 0.8 converter steps, against the full step the loop assumes, and a change of 16 register steps
  in the trim of any of cores 3 to 7 moved other cores' outputs too, by up to 10 steps (dekajoule/oos issue #897).
  OOS writes its results to a folder of its own, since 6 December as one complete set that a small record selects,
  and never to the stock files, which the stock firmware keeps using (its §7.3). Which items the user's run
  included, and whether the scope restarted at its end, the records do not show.

  Whether the calibration made the change, rather than something else that differed between the records, needs the
  scatter between ordinary records. Each record was cut into 16 consecutive segments of 2.5 ms, far longer than any
  correlation of the noise (at most 400 samples, 0.32 µs), and every quantity was computed per segment (batch means,
  `scripts_archive/noise914_cal_stats.py`). Within a record the values are tight, for instance −0.079 [−0.083, −0.075]
  for the noisiest core's correlation after the calibration on 50 mV/div against −0.512 [−0.515, −0.509], −0.494
  [−0.496, −0.492] and −0.464 [−0.468, −0.460] with the power bank, the alternative supply and the adapter (95 %
  intervals). Between records they scatter more, so the eight records before the calibration, on 50 mV/div, 100 mV/div
  and 1 V/div, estimate the spread between records by a one-way random-effects model with one mean per range:
  $\sigma_b^{2} = s_w^{2} - \overline{\mathrm{SE}^{2}}$, with $s_w^{2}$ the variance of the record means about the
  mean of their range, pooled over the ranges with $\sum_r (n_r - 1) = 5$ degrees of freedom, and
  $\overline{\mathrm{SE}^{2}}$ the mean squared standard error within a record. A record after the calibration is set
  against the prediction for a new ordinary record of its range,
  $t = (y - \bar y_r)\big/\sqrt{\sigma_b^{2}(1 + 1/n_r) + \mathrm{SE}_y^{2} + \overline{\mathrm{SE}^{2}}/n_r}$, with 5
  degrees of freedom. For the noisiest core's correlation at 14 conversions $\sigma_b = 0.0274$ and
  $\overline{\mathrm{SE}^{2}} = 0.0013^{2}$, so on 50 mV/div
  $t = (-0.0788 + 0.4902)\big/\sqrt{0.0274^{2}\times 4/3 + 0.0019^{2} + 0.0013^{2}/3} = +13.0$,
  $p = 4.8\times10^{-5}$, and on 1 V/div $t = +14.1$, $p = 3.3\times10^{-5}$. The ripple's rms gives $t = -4.9$ and
  $-3.9$ ($p$ = 0.005 and 0.011), the band power $t = -3.1$ and $-1.5$ ($p$ = 0.028 and 0.18), the median core's noise
  $t = -3.1$ and $-1.2$ ($p$ = 0.028 and 0.28), and the noisiest core's noise relative to the median core, 1.40 and
  1.17 against 1.45 to 1.62 and 1.35 to 1.36, $t = -1.6$ and $-2.5$ ($p$ = 0.16 and 0.052). For these ten tests
  Bonferroni's threshold of 0.05/10 = 0.005 keeps the core's correlation on both ranges and the ripple on 50 mV/div.
  The cores' noise itself has not changed beyond the scatter between records: the noisiest core's excess, and the
  lower band power by 0.5 to 1.0 dB, stay within that scatter.

  Temperature, or anything else that drifts with the time the scope has been on, is the other candidate, and the
  records' clock is what tests it. The DHO800 and DHO900 keep no time across a power-off: unlike the DHO1000, which
  holds a CR1220 cell beside its RK808-D, they carry no battery for the clock (EEVblog, "Rigol DHO800/900 Oscilloscope
  Bug Reports + Firmware", gslick, msg5091412), and they set the time by themselves only when connected to a network
  (same thread, msg5090827 and msg5091472). Their clock therefore starts from the same default at every power-up, and
  these records read 18 January 2013 between 08:51:42 and 09:29:35. The power-bank and alternative-supply records
  interleave on it within 14 to 19 s (50 mV/div at 08:51:42 and 08:51:56, 100 mV/div at 08:52:19 and 08:52:38),
  although changing the supply means re-plugging the scope's only power input, and their files reached the computer
  three and a half hours apart. Each reading is therefore the time since the last power-up plus a fixed default. If
  the default is 08:50, the records before the calibration were saved 1.7 to 3.1 min (power bank, alternative supply)
  and 9.1 to 11.0 min (adapter) after a power-up, and the records after it 38.2 and 39.6 min after one; an earlier
  default adds the same time to all of them. The records before the calibration thus come from at least three
  power-ups, each with its own internal trim, and the noisiest core's correlation was −0.46 to −0.53 on 50 mV/div and
  1 V/div in all of them.

  The warm-up test fits the eight records before the calibration by one intercept per range plus a term in the time
  $t$ since power-up, either a linear drift or the response of a first-order thermal system,
  $y = c_r + \beta\,\big(1 - e^{-t/\tau}\big)$ with $\tau$ from 2 to 160 min, for defaults of 08:50, 08:40 and 08:30,
  by least squares with 4 degrees of freedom, and predicts each record after the calibration with its 95 % prediction
  interval (`scripts_archive/noise914_cal_warmup.py`). For the noisiest core's correlation the fitted terms are
  consistent with zero, the linear slope being −0.0019 ± 0.0029 per minute, and every model predicts −0.49 to −0.57 at
  38 to 40 min (Figure 128a). The model most favourable to a warm-up, the linear drift, gives −0.556 [−0.846,
  −0.266] on 50 mV/div and −0.566 [−0.847, −0.285] on 1 V/div, so the observed −0.079 and −0.031 lie outside,
  $p$ = 0.010 and 0.006, and the 21 first-order models reject them more strongly, with $p$ from $5.1\times10^{-4}$ to
  0.008 on 50 mV/div and from $2.5\times10^{-4}$ to 0.005 on 1 V/div. A thermal drift that moved the correlation from
  −0.5 to −0.05 between the 11th and the 38th minute would have moved it measurably during the first 11 minutes, where
  a first-order warm-up changes fastest, and no trend is seen there. The test assumes that each session started from a
  similar thermal state, which the records do not show, and it cannot exclude a dependence that sets in only after the
  first 11 minutes, or a change that happened once, between the last ordinary record and the calibration. For the
  ripple, the band power and the cores' relative noise the same test is not decisive ($p$ = 0.19 to 1 for the most
  favourable model), because their spread between records is larger (Figure 128b–d).

  A change of the cores' sampling instants, their skew, cannot do this either. The self-calibration does not trim them
  without an external sine, and a skew does not shape the converter's own noise. On these ranges the noise above a few
  MHz is mostly made inside the cores (on 50 mV/div the input stage's 2.83 nV/√Hz lies 12 dB below the converter's
  floor), and no sampling instant touches noise made after the sampling. The input noise that is sampled is
  band-limited near 125 MHz, and a skew $\Delta t$ changes a sample by $\Delta t\,\dot v$, at most
  $2\pi f\,\Delta t = 2\pi \times 125\ \text{MHz} \times 10\ \text{ps} = 7.9\times10^{-3}$ of that noise at the band
  edge for a skew of 10 ps, −42 dB, white and without any memory of 14 conversions. Skew matters for signals with fast
  slopes, where it puts images around multiples of 156.25 MHz.

  So the records point to the calibration, with a residual doubt that a control can remove. Three earlier power-ups,
  each with a fresh internal trim, kept the old structure, so a fresh start alone is an unlikely cause. The link
  calibration and the internal trim run at every start too, and the front-end items act on all cores alike, so if the
  calibration made the change, the per-core trims of the gain-and-offset item, in the converter and in the FPGA, are
  the likely cause. They did change: the power of the cores' static offset pattern fell from −51.8 to −52.6 dBFS to
  −54.6 dBFS on 50 mV/div and from −52.1 and −53.4 to −55.6 dBFS on 1 V/div ($t$ = −2.9 and −3.3, $p$ = 0.034 and
  0.021, by the same model with the spread between records alone). Yet five of the eight cores still sit more than 1.5
  steps from the mean, up to 4.1 steps, although the calibration stops at ±1.5 steps, and the noisiest core still has
  the largest offset, +2.9 steps against +2.9 to +5.2 before. Either the scope started again after the calibration and
  the internal trim moved the offsets once more, or the calibration's measurement does not see the offsets as the
  acquisition does, as the OOS notes suspect for a DHO804 with one core about 11 steps high (`core-offset.md`, round
  6). A trim that changes the sign and the place of a memory of 14 conversions suggests a correction loop inside the
  converter whose residue depends on the cores' mismatch; with no data sheet for the RT8847IQ this stays a reading.
  That the trims reach across cores inside the converter is established on one unit, where a change of one core's
  offset trim moved its neighbours' outputs (#897, above), so a change of trims can act on cores other than its own,
  as the change of place of the memory here suggests.
  The control is one session with the input terminated: records on 50 mV/div and 1 V/div every 5 min for the first
  40 min after a cold start without calibrating, which covers the 38 to 40 min of the records after the calibration;
  then the self-calibration and records right after it; then a power cycle and records again, which shows whether the
  change sits in the stored trims; and, under OOS, the `cal_adc.hex` of before the calibration, if a copy exists,
  loaded from OOS's own folder `/oos/cal`, which OOS prefers to the stock copy (`self-cal.md` §14.10). The batch-means
  statistics apply to each of these records as they stand.

So the input path, not the range, sets how much of the low-frequency excess a signal meets. Within a path the excess
is fixed in volts at the input, so for a signal of a given size the range inside the path does not change it, while
the converter's floor favours the range that the signal fills. The highest range of each path is therefore the
quietest place for a signal that fits it: 50 mV/div, with 437 mV of full scale, then 200 mV/div, 2 V/div and
10 V/div; 100 mV/div, 500 mV/div and 5 V/div are the ranges to avoid. For a lock-in, a full-scale sine at a
reference of 10 kHz keeps an SNR in 1 Hz of 131 dB on 50 mV/div and 128 dB on 20 mV/div but 99 dB on 100 mV/div, and
at 100 kHz 138, 135 and 114 dB.

![Figure 121](figures/noise914_density_dbfs.png)

*Figure 121. Noise density per full scale of a DHO914S (CH1, 1.25 GSa/s, 50 Mpts, USB-PD supply) on 1 mV/div, 10 mV/div, 100 mV/div, 1 V/div and 10 V/div (Section 5.13), from the user's PSD viewer up to the 125 MHz bandwidth (dotted) and from the same estimator above it, against the −138.0 dBFS/Hz of −50 dBFS per sample spread white to 625 MHz (dashed). The converter's floor near −143 dBFS/Hz is the same on every range from 10 mV/div up and stays white to 625 MHz, with the cores' lines at multiples of 156.25 MHz on it; the hump near 10 kHz is largest on 100 mV/div, the lowest range of its input path, and absent on 10 mV/div; on 1 mV/div the input stage's 2.83 nV/√Hz falls off from about 177 MHz. Script: `scripts_archive/noise914_analysis.py`.*

![Figure 122](figures/noise914_per_sample.png)

*Figure 122. Noise per sample of the same DHO914S against the vertical scale (Section 5.13): the rms of the samples about their mean (circles), the density integrated from 1.79 kHz to 625 MHz (squares) and only to the 125 MHz bandwidth (diamonds), and −50 dBFS per sample (dashed); triangles, the rms with a power bank as the supply on 1, 50 and 100 mV/div. The density accounts for the rms, and 53 to 88 % of it lies above 125 MHz on the ranges from 10 mV/div up; below 5 mV/div the input stage's 40.9 µV rules. Script: `scripts_archive/noise914_analysis.py`.*

![Figure 123](figures/noise914_powerbank.png)

*Figure 123. Noise density of the same DHO914S with its USB-PD supply and with a power bank, on 1, 50 and 100 mV/div (Section 5.13). The power bank adds the same excess in volts, about 0.3 µV/√Hz from 3 to 10 kHz, on 1 and 50 mV/div, which hides under the hump of 100 mV/div; above 10 MHz the two supplies agree to within 0.7 dB. Script: `scripts_archive/noise914_analysis.py`.*

![Figure 124](figures/noise914_linewidth_vs_range.png)

*Figure 124. Line width that the DHO914S's noise leaves after the MCA plan's plain trapezoid (flat top a quarter of the rise, 3 MeV over 90 % of the range, USB-PD supply), from the trapezoid run over each record, against the vertical scale at rises of 0.468, 1 and 4.68 µs, the rises for 100 k/s and 10 k/s by the MCA plan's Eq. (10) and one between; dashed, −50 dBFS of white noise at the same rise (Section 5.13). The highest range of input path 0, 50 mV/div, beats the white model at 0.468 and 1 µs and comes within 12 % of it at 4.68 µs; the lowest ranges of paths 1 to 3, 100 mV/div, 500 mV/div and 5 V/div, carry the hump. Script: `scripts_archive/noise914_analysis.py`.*

![Figure 125](figures/noise914_mca_linewidth.png)

*Figure 125. Line width against the rise time of the MCA plan's plain trapezoid on five ranges of the DHO914S (flat top a quarter of the rise, 3 MeV over 90 % of the range, USB-PD supply), from the density times $|H|^{2}$ (lines) and from the trapezoid run over the records (circles at 0.1, 0.468, 1, 4.68 and 25.6 µs, within 1.6 % of the lines), against −50 dBFS of white noise (dashed) (Section 5.13). On 10 mV/div the line keeps narrowing; on 100 mV/div, 1 V/div and 10 V/div it widens beyond 0.3 to 1.3 µs as the trapezoid reaches the hump near 10 kHz. Script: `scripts_archive/noise914_analysis.py`.*

![Figure 126](figures/noise914_ripple.png)

*Figure 126. The ripple of the DHO914S's noise floor (Section 5.13). (a) The density per full scale on a linear frequency axis on 20 mV/div and 1 V/div, from a Welch density with its lines removed and smoothed over 1 MHz: it rises and falls with a period of 10.9 to 11.0 MHz, with sharp peaks and broad troughs. (b) The correlation of the noise with itself L samples earlier on 1 V/div, with the cores' static offsets removed and the record high-passed above 3 MHz, for the noisiest of the eight ADC cores and for the mean of the other seven: the noisiest core correlates with its own conversions 14, 28 and 42 conversions earlier (dotted, 112, 224 and 336 samples) with alternating signs, as a first-order recursion with a delay of 14 conversions would. Script: `scripts_archive/noise914_ripple_figure.py`.*

![Figure 127](figures/noise914_calibration.png)

*Figure 127. The DHO914S's noise before and after the stock self-calibration (Section 5.13). (a), (b) The density per full scale on 50 mV/div and 1 V/div, from the adapter records (before) and the records after the self-calibration, with the lines removed and smoothed over 1 MHz: the peaks move from odd multiples of about 5.5 MHz to multiples of about 11 MHz and shrink. (c), (d) The correlation $r_j(L)$ of core $j$'s noise with the noise $L$ samples earlier on 50 mV/div, before and after, with the record high-passed above 3 MHz and the cores in the slot order of the power-bank record; the columns 104, 112 and 120 hold each core's own conversions 13, 14 and 15 earlier, the others pair it with the core $L \bmod 8$ slots before it. Before, the noisiest core and, more weakly, three others anticorrelate with their own conversion 14 earlier, and pairs at 115 and 116 samples anticorrelate too; after, the core two slots after the noisiest one correlates with its own conversion 14 earlier, and pairs at 110 to 113 samples correlate. Script: `scripts_archive/noise914_cal_figure.py`.*

![Figure 128](figures/noise914_calibration_stats.png)

*Figure 128. Tests of the change after the stock self-calibration (Section 5.13), for every record on 50 mV/div (circles), 100 mV/div (squares) and 1 V/div (triangles), before (blue) and after (red) the calibration, against the clock reading minus 08:50, the time since the last power-up if the scope's clock, which restarts at every power-up, starts at 08:50. (a) The noisiest core's correlation with its own conversion 14 earlier; (b) the ripple's rms from 3 to 600 MHz; (c) the band power from 3 to 600 MHz without lines; (d) the noisiest core's rms noise relative to the median core's. Error bars, the 95 % intervals of the batch means of 16 segments per record, mostly smaller than the markers; open grey markers, the prediction of the warm-up model most favourable to the records after the calibration, fitted to the eight records before it, with its 95 % prediction interval. Only (a) is precise enough to test a warm-up, and it rejects it with $p$ = 0.010 and 0.006. Scripts: `scripts_archive/noise914_cal_stats.py`, `noise914_cal_warmup.py` and `noise914_cal_figure.py`.*

### 5.14 High resolution as an acquisition mode of the scope

Why it matters: a high-resolution record is most useful together with what the scope already does around it, its
triggers, its fast segmented frames and their time stamps. The cheapest way to keep all of that in an own image is to
filter the samples before the scope records them, not to run the digitizer as a second instrument beside the scope.
The same analysis, numbered for that plan, is Section 6.5 of `DDC_and_hires_implementation_plan.md`; every number here
comes from `scripts_archive/hires_in_scope.py`.

**Where the filter sits.** The filter goes between the ADC capture and the scope part's record writer (Section 5.8; Figure 129),
and it changes only what the writer receives: eight 16-bit words per write, as from the ADC, but one write every few
clocks instead of every clock. The trigger, the pre-trigger ring, the post-trigger count, the segmented frames with
their 48-bit time stamps, the DDR3, the DMA and OOS's display stay as they are, provided they accept a strobe that
marks the clocks with valid words. The scope part needs that strobe anyway for its slow time bases, where it keeps one
sample in $N$; the high-resolution mode replaces "keep one sample in $N$" with "add all $N$". The stock DHO800/900 has
no such mode in its FPGA: its divider keeps one sample in $N$ without filtering, and OOS's high resolution is a boxcar
computed in software (Section 2.3, items 3 and 4). Rigol's DHO1000 averages sequential samples in a high-resolution
mode of 14 or 16 bits (DHO1000 User Guide, p. 55), which its separate Bode FPGA image drops (Section 6.1), and the
MHO900 has the same mode (MHO900 data sheet, p. 12). On the DHO1000 it is one of five acquisition modes, of which one
is selected at a time, so it excludes UltraAcquire, the segmented fast frames (User Guide, p. 54, Figure 7.1). In
front of the record writer the two are independent, and every frame of a segmented recording can be a
high-resolution frame.

![Figure 129](figures/flow/hires_boxcar_mode.png)

*Figure 129. The boxcar mode inside an own scope image. The ADC capture feeds a boxcar of $R$ samples and a packer, which hands the scope part's record writer eight 16-bit words per write together with a word strobe. The trigger works on the raw samples or, as an option, on the filtered words; the writer stores the frames with $R$ and the trigger index $n_t$ in their headers, and OOS draws the time axis by Eq. (58). The mode fits, with 1,300 LUTs and no DSP slice, and the scope image then takes 66–74 % of the LUTs (design points H1–H3). Script: `scripts_archive/flow_hires.py`.*

**The minimal filter is a boxcar.** A boxcar adds $R$ consecutive samples and keeps one sum in $R$: a filter whose $R$
coefficients are all one, followed by decimation by $R$. It needs adders only. It is the "High res" decimator of
Rohde & Schwarz's oscilloscopes, a moving-average filter whose length equals the decimation factor (application note
1TD06, Section 3.1.2 and Figure 3-1, p. 12), and the "single sample average" of the DHO1000 (User Guide, p. 55). What
it gains and what it gives up, with $f_\text{ch}$ the channel's sample rate and $f_\text{out} = f_\text{ch}/R$ the
output rate:
- *Noise.* The mean of $R$ samples of white noise has $1/R$ of the variance, so the noise-limited SNR of a full-scale
  sine is

  $$
  \text{SNR} = -N_\text{FS} + 10\log_{10} R , \tag{53}
  $$

  which is Eq. (33) with $B_L = f_\text{out}/2$, the boxcar's noise bandwidth. With $N_\text{FS} = -49.2$ dBFS in the
  one-channel mode (Section 5.10), $R = 16$ gives $49.2 + 12.0 = 61.2$ dB and, by
  $\text{ENOB} = (\text{SNR} - 1.76)/6.02$, 9.9 effective bits; $R = 256$ gives 73.3 dB and 11.9 bits;
  $R = 65{,}536$ gives 97.4 dB and 15.9 bits, which a 16-bit word still holds ($6.02 \times 16 + 1.76 = 98.1$ dB).
- *Bandwidth.* At a frequency $f$ the boxcar responds with

  $$
  |H(f)| = \left|\frac{\sin(\pi f R/f_\text{ch})}{R\,\sin(\pi f/f_\text{ch})}\right| , \tag{54}
  $$

  which is 3 dB down at $0.443 f_\text{out}$ and 3.9 dB down at $f_\text{out}/2$ (Figure 130).
- *Aliasing.* After the decimation, a component at $(1-\beta) f_\text{out}$ lands on $\beta f_\text{out}$, inside the
  band. For $R \gg 1$, Eq. (54) passes it, relative to a signal at $\beta f_\text{out}$, with the factor

  $$
  \frac{|H\big((1-\beta) f_\text{out}\big)|}{|H(\beta f_\text{out})|} \approx \left(\frac{\beta}{1-\beta}\right)^{K} ,
  \tag{55}
  $$

  where $K = 1$ for one boxcar: 19.1 dB of rejection for a band edge at $\beta = 0.1$, 9.5 dB at 0.25 and 3.5 dB at
  0.4. A cascade of $K$ boxcars (Figure 131) multiplies these figures by $K$. The digitizer chain of the DDC plan's Section 3, in
  the half-band form of its Section 6.3, keeps the aliases 60 dB down up to $\beta = 0.4$ (Figures 130 and 132).

The boxcar is therefore a clean anti-aliasing filter only for signals well below its output rate. That is what an
oscilloscope's high-resolution mode is for: slow signals at long time bases, measurements on them and averages of
frames. A component just above $f_\text{out}/2$ folds back just below it with only about 4 dB of attenuation, and the
sidelobes around $1.5 f_\text{out}$ and $2.5 f_\text{out}$ pass at −13 and −18 dB (Figure 130). Rohde & Schwarz show the
result as ringing beside a clock edge in their "High res" mode, which their HD mode, a linear-phase low-pass in the
acquisition path, does not show (1TD06, Figure 3-3, p. 14).

![Figure 130](figures/hires_in_scope.png)

*Figure 130. Response of one boxcar (the minimal high-resolution mode), three boxcars in cascade and the digitizer chain
of `DDC_and_hires_implementation_plan.md`, Section 3, in the half-band form of its Section 6.3, against frequency in
units of the output rate, for $R = 64$ (Eq. 54). Shaded: the bands that fold onto 0 to $0.25 f_\text{out}$. The notes
give the rejection of the worst alias at band edges of 0.1, 0.25 and $0.4 f_\text{out}$ (Eq. 55, evaluated exactly).
Script: `scripts_archive/hires_in_scope.py`.*

![Figure 131](figures/flow/hires_three_boxcars.png)

*Figure 131. Three boxcars in cascade, the next step up from the minimal mode: three boxcars of $R$ samples at the ADC rate, after which one sample in $R$ is kept for the record writer. Each further boxcar adds the rejection of Eq. (55) once more in decibels, so that three reach 57 dB for a band edge at $0.1 f_\text{out}$ against 19.1 dB for one (Figure 130). The cost of this variant is not counted here. Script: `scripts_archive/flow_hires.py`.*

![Figure 132](figures/flow/hires_full_chain.png)

*Figure 132. The digitizer chain of `DDC_and_hires_implementation_plan.md`, Section 3, in front of the record writer instead of the boxcar: a polyphase five-stage CIC that brings each channel to one sample per clock, a five-stage CIC with rate change $R_\text{CIC}$, and a 48-tap FIR or a 47-tap half-band that decimates by 2. It keeps the aliases 60 dB down up to a band edge of $0.4 f_\text{out}$ (Figure 130). It fits beside the scope part at 75 % of the LUTs (H4); with the stock features added it is tight at 82 % (H5), and at 75 % again once its adders move into DSP slices. Script: `scripts_archive/flow_hires.py`.*

**Why not a filter with multipliers at the full rate.** The decimation itself costs only the write strobe. A filter
with multipliers in front of it has to run at the ADC's rate (Figure 133). An equiripple low-pass that passes 0 to
$\beta f_\text{out}$ and suppresses by $A$ decibels everything that would fold onto that band needs, by the usual rule
of thumb for equiripple designs, about

$$
N \approx \frac{A}{22\,\Delta f/f_\text{ch}} = \frac{A\,R}{22\,(1-2\beta)} \tag{56}
$$

taps, with the transition band $\Delta f = (1-2\beta) f_\text{out}$ from $\beta f_\text{out}$ to
$(1-\beta) f_\text{out}$. Parks–McClellan designs in the script need 225 taps for $A = 60$ dB, $\beta = 0.4$ and
$R = 16$, against 218 from Eq. (56), and 95 against 87 for $\beta = 0.25$. With symmetric coefficients each output
takes $N/2$ products, and the ADC delivers eight samples per clock in every channel mode, so $8/R$ outputs per clock.
The DSP slices needed are

$$
n_\text{DSP} = \frac{8}{R}\cdot\frac{N}{2} = \frac{2A}{11\,(1-2\beta)} , \tag{57}
$$

independent of $R$: $120/2.2 = 54.5$, i.e. 55 slices, for $A = 60$ dB and $\beta = 0.4$, a third of the device's 160;
22 for $\beta = 0.25$; and 15 for 40 dB at $\beta = 0.25$. The filter also has to hold $N$ samples of every channel,
13,964 at $R = 1{,}024$ for 60 dB and $\beta = 0.4$ (6 BRAM36 per channel), with a set of 6,982 coefficients for that
$R$ alone. Multiplier-free stages at the ADC rate and a short FIR at the output rate, as in the DDC plan's Section 3,
avoid both, and the boxcar is the shortest such chain. The stock FPGA's dormant 16-tap FIR (Section 2.3, item 5; Figure 134) is a
filter of the first kind: at the ADC rate it cannot reach below about 0.03 of the rate, so it could protect a
decimation of about 16 at most, and only if it sits before the decimator, which nobody has measured (yottabyte
`docs/fork/specs/02-hires-fir.md`, Section 3.2).

![Figure 133](figures/flow/hires_fir_full_rate.png)

*Figure 133. A one-stage multiplier FIR at the ADC rate, ruled out. To protect a band edge of $0.4 f_\text{out}$ by 60 dB it needs $N = 13.6\,R$ taps (Eq. 56) and, whatever $R$, about 55 DSP slices (Eq. 57). It must also hold $N$ samples of every channel, 6 BRAM36 per channel at $R = 1{,}024$, and a set of coefficients for each $R$. Script: `scripts_archive/flow_hires.py`.*

![Figure 134](figures/flow/hires_stock_fir.png)

*Figure 134. The stock FPGA's dormant FIR as an anti-aliasing filter, untested. OOS could load the 16 coefficients of this polyphase filter, but nobody has measured where it sits in the stock data path. Only if it comes before the divider that keeps one sample in $N$ can it protect a decimation, and then one of about 16 at most (Section 2.3, item 5). Script: `scripts_archive/flow_hires.py`.*

**Triggers in a high-resolution record.**
- *On the raw samples*, as without the filter. Every trigger type, the hold-off and the trigger's time stamp stay as
  they are. The trigger falls somewhere inside a boxcar window, so the frame header carries the raw index of the
  trigger, $n_t$, counted from the first raw sample of the record. The host then places the high-resolution sample
  $j$, the mean of raw samples $jR$ to $jR + R - 1$, at

  $$
  t_j = \Big(jR + \frac{R-1}{2} - n_t\Big)\,\frac{1}{f_\text{ch}} \tag{58}
  $$

  from the trigger. The frames of a segmented recording thus line up to one raw sample, 0.8 ns in the one-channel
  mode, although their samples lie $R$ raw samples apart; without $n_t$ they would scatter by up to one output sample.
  The block latches the window count and the lane at the trigger (19 bits), which give $n_t$ together with the
  trigger's word address.
- *On the filtered samples*, as an option. When the signal of interest lies below the raw noise, a trigger on the raw
  samples fires on the noise or not at all. Fed with the packed 16-bit words instead, the trigger sees the filtered
  signal, whose noise is $\sqrt{R}$ times smaller by Eq. (53), and its sensitivity improves by the same factor, for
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
f_\text{frame} \le \frac{1}{N_f R/f_\text{ch} + t_\text{re}} . \tag{59}
$$

The stock scope's 1,000,000 frames per second (DHO900 data sheet, p. 9) put its re-arm time below 1 µs, the value the
table uses. The limit is the frame's length in time, which a raw frame of the same span shares; a high-resolution
frame only holds $R$ times fewer samples. If the pre-trigger part must refill before the next trigger, $t_\text{re}$
grows by the pre-trigger length. Since the words stay 16 bits wide, the memory holds as many high-resolution frames as
raw frames of the same number of samples. Averaging frames, as the stock "Average" mode does over 2 to 65,536 records
(DHO900 data sheet, p. 9), works on high-resolution frames as on raw ones and adds its own noise reduction to
Eq. (53).

| $R$ | $f_\text{out}$ | −3 dB bandwidth | SNR, Eq. (53) | ENOB, white noise | ENOB, measured density at 1 V/div | Frames per second of 1,000 samples, Eq. (59) |
|---|---|---|---|---|---|---|
| 16 | 78.1 MSa/s | 34.6 MHz | 61.2 dB | 9.9 | 9.3 | 72,500 |
| 256 | 4.88 MSa/s | 2.16 MHz | 73.3 dB | 11.9 | 9.8 | 4,860 |
| 4,096 | 305 kSa/s | 135 kHz | 85.3 dB | 13.9 | 10.0 | 305 |
| 65,536 | 19.1 kSa/s | 8.45 kHz | 97.4 dB | 15.9 | 10.9 | 19 |

The table is for the one-channel mode. In the two- and four-channel modes $f_\text{ch}$ is 625 and 312.5 MSa/s, so the
same $R$ gives a half and a quarter of the output rate, the bandwidth and the frame rate, and the same SNR if the noise
per sample stays the same. The column of the measured density puts each row's boxcar through the density of
Figure 120 at 1 V/div (`scripts_archive/noise_density_estimates.py`). Below about 10 MHz that density is far from
white, so Eq. (53) overstates the bits by 0.6 at $R = 16$ and by up to 5 in the narrowest row.

**One channel at 100 MSa/s.** That rate lies between the table's first row and $R = 8$ (156.25 MSa/s). From
1.25 GSa/s it needs the ratio 12.5, which no boxcar has, so it takes a fractional resampler, for instance 16/25 after
a first stage by 8, with a cut near the output's Nyquist frequency of 50 MHz. For white noise, Eq. (33) with
$B_L$ = 50 MHz gives the bits. The filter lowers the noise by $10\log_{10}(625/50) = 11.0$ dB, from −49.2 to
−60.2 dBFS, so a full-scale sine has an SNR of 60.2 dB, or 9.7 effective bits by
$\text{ENOB} = (\text{SNR} - 1.76)/6.02$. That is $\tfrac{1}{2}\log_2 12.5 = 1.8$ bits more than the 7.9 bits of one
sample. A passband that ends at 40 MHz, as the DDC's does at $0.4 f_\text{out}$, gives 61.1 dB and 9.9 bits, and the
49–54 dB per sample that Section 5.13 brackets give 9.7–10.5 bits. With a boxcar, the integer ratios nearby give
9.4 bits at $R = 8$, 9.7 bits at $R = 12$ (104.2 MSa/s) and 9.9 bits at $R = 16$
(`scripts_archive/hires_100msps_bits.py`). These figures are limited by noise only, and they assume it white. The
measured density of Figure 120 is not white below 10 MHz: the same 50 MHz hold 4.19 mV rms at 1 V/div, an SNR of
$20\log_{10}(3.090\ \text{V}/4.19\ \text{mV}) = 57.3$ dB or 9.2 bits, and 40 MHz give 9.3 bits. They are not the
roughly 10 bits of the ENOB post of Section 5.13, which measures the largest spectral line instead of the integrated
noise, and whose finding that a high-resolution mode changes nothing therefore does not bear on them. Three limits of
Section 5.13 do not average away:
- *Harmonics.* Those of a large signal that fall inside the 50 MHz band keep their level. OOS's test with the built-in
  generator found −49 dBc at 1 and 10 MHz on 0.25 V/div. If those are the scope's own, a full-scale sine keeps a
  SINAD near 49 dB, 7.8–7.9 bits, whatever the filter. On the HDO4000, which carries the same ADC, the ENOB post's
  plotted spectra with a filtered source put the harmonics that a 50 MHz band holds, the second to fifth of 10 MHz,
  at a THD of −72.0 dBc, the largest 73.2 dB below the carrier (Section 5.13). Harmonics at that level would leave a
  SINAD of 59.9 dB with white noise and 57.2 dB with the measured density, 9.7 and 9.2 bits, the noise carrying 94
  and 97 % of the error power. With white noise the two would become equal in a band of about 3.3 MHz, but the
  measured density keeps the noise above the harmonics in every band at 1 V/div, at −61.8 dBFS through the boxcar
  of $R$ = 4,096 and −66.5 dBFS in a band of 10 kHz (Figure 120b), so there the noise, not the harmonics, limits a
  full-scale sine. Only the filtered external source of Figure 79 can tell how large the DHO's own harmonics are.
- *The signal-dependent noise near 50 MHz.* With a sine at 50 MHz and −2.7 dBFS, the noise was −38.0 dBFS per
  sample. If it is broadband, as jitter of about 50 ps rms would be, the filter lowers it to −49.0 dBFS, and the sine
  keeps an SNR of 46.3 dB, about 7.4 bits. If it lies close to the carrier, the filter removes less.
- *The most sensitive ranges.* There the front end's noise ends at the analog bandwidth, so the filter removes less
  of it. On 1 mV/div the measured density gives 25.1 µV in 50 MHz, an SNR of 41.8 dB or 6.65 bits, where one sample
  has 72 µV and 5.1 bits; the DHO804 figures of the MCA plan (3.16 nV/√Hz with a corner at 0.57 MHz, its Section 2)
  give 23.7 µV, close to it. At 1 V/div the same band holds $4.19\times10^{-3}\,V_\text{div}$ rms, with $V_\text{div}$
  the scale in volts per division. If the 1 mV/div density is the front end's, fixed in volts, and the 1 V/div
  density is noise after the range gain, in proportion to $V_\text{div}$, the two are equal at 6.0 mV/div,
  10 mV/div gives 9.0 bits, and the 9.2 bits hold within 0.1 bit from about 15 mV/div up.

**Channel modes and the output word.** One adder tree serves all three channel modes. With the eight lanes ordered so
that each channel's samples are neighbours, the tree's first, second and third levels give the sums over one clock of
a channel in the four-, two- and one-channel modes, and four accumulators carry the sums across clocks. The output is
the mean in units of 1/16 of the ADC's step, a 16-bit word with four fraction bits. A sum of $R$ samples has
$12 + \log_2 R$ bits, so nothing is lost up to $R = 16$; above that the low bits are rounded away, at no cost, by
starting each accumulator from half an output step instead of zero. If the scope part keeps raw samples as 16-bit
words with the 12-bit code in the top bits, a high-resolution word has the same scale and OOS draws it unchanged; the
frame header carries $R$ and $n_t$.

**What it costs.** Counted item by item with the rules of `DDC_and_hires_implementation_plan.md`, Section 6.1 (its
Eqs. 16–19: an adder of $n$ bits takes $n$ LUTs, a multiplexer of $m \le 16$ inputs and $w$ bits $w\lceil m/4\rceil$
LUTs, and the sum is multiplied by 1.5 for logic that an item list misses):

| Item | Rule | LUTs | Flip-flops |
|---|---|---|---|
| Adder tree over the 8 samples of a clock: sums of 2, 4 and 8 (4 × 13, 2 × 14 and 1 × 15 bit) | adder | 95 | 95 |
| Accumulators across clocks, 4 × 28 bit, started from the rounding constant | adder | 112 | 112 |
| Hold registers for the finished sums, 4 × 28 bit, and the rounding constant | register | 0 | 140 |
| Window counter, 16 bit, and its end comparison | adder | 32 | 17 |
| Scaling to 16 bits with 4 fraction bits, 15 shifts, 4 channels | multiplexer | 256 | 64 |
| Slot selection between tree levels and accumulators, 4 slots × 16 bit | multiplexer | 64 | 64 |
| Packer into writes of 8 words (shift by 1, 2 or 4 words, 128 bit), fill count, write strobe | multiplexer, adder | 131 | 132 |
| Trigger phase: window count and lane at the trigger, 19 bit; trigger delayed by 4 clocks | register, delay line | 5 | 19 |
| Host registers (mode, $R$) and control | lump | 30 | 40 |
| Sum of the items | | 725 | 683 |

With the allowance, rounded up to 50, the mode takes $\lceil 1.5 \times 725 \rceil_{50} = 1{,}100$ LUTs and 1,050
flip-flops, no DSP slice and no block RAM, and 1,300 LUTs with the 2:1 selector of 128 bits that feeds the scope
part's record writer. The trigger on the filtered samples adds 450 LUTs: a 2:1 selector of 128 bits at the trigger's
input and four more bits in each of its 32 level comparisons. The scope part's 5,000 LUTs for the trigger and read
path are a round estimate (Section 5.8). If they cover only an edge trigger and the read path, the stock scope's other
features add, by rough item lists in the same script, 500 LUTs for the segmented memory with time stamps, 1,650 LUTs
for the timing, pattern and video triggers, and 1,050 LUTs for the serial triggers (RS232/UART, I2C, SPI, CAN and LIN,
the stock list on p. 10 of the DHO900 data sheet), 3,200 LUTs in all.

| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| H1: scope part + boxcar mode | 30,682 (66 %) | 35,340 (38 %) | 10 (6 %) | 45 (47 %) | fits |
| H2: H1 + trigger on the filtered samples | 31,132 (67 %) | 35,640 (39 %) | 10 (6 %) | 45 (47 %) | fits |
| H3: H2 + segmented memory, timing and serial triggers | 34,332 (74 %) | 38,940 (42 %) | 10 (6 %) | 45 (47 %) | fits |
| H4: scope part + the DDC plan's digitizer + trigger on the filtered samples | 34,732 (75 %) | 38,890 (42 %) | 13 (8 %) | 47 (49 %) | fits |
| H5: H4 + segmented memory, timing and serial triggers | 37,932 (82 %) | 42,190 (46 %) | 13 (8 %) | 47 (49 %) | tight |
| H5 with the digitizer's adders in DSP slices (DDC plan, Section 6.3) | 34,782 (75 %) | 42,190 (46 %) | 74 (46 %) | 47 (49 %) | fits |

The verdicts are those of Section 5.8: "fits" below 80 % of every resource, "tight" from 80 to 85 %. Nothing here is
a synthesis result, and the LUTs of the new blocks carry about ±30 %.

What this means:
- **High resolution fits inside the scope image and keeps the triggers and the fast frames.** The boxcar mode takes
  1,300 LUTs, 2.8 % of the device, and the scope image stays at 66–74 % (H1–H3), whatever the scope part's round
  figure turns out to hold.
- **The minimal filter is the boxcar, not a filter with multipliers.** It needs adders only, while a one-stage FIR at
  the ADC rate takes about 55 DSP slices for 60 dB, whatever $R$ (Eq. 57).
- **The boxcar trades alias rejection for simplicity.** It is clean for slow signals and not near $f_\text{out}/2$
  (Eq. 55). The DDC plan's digitizer in the same place is the clean alternative; it fits beside the scope (H4) and,
  with all the stock features, after the move of its adders into DSP slices (H5).
- **The scope part needs only the word strobe**, which its slow time bases need anyway; the frame header needs $R$ and
  $n_t$, and the trigger needs 16-bit comparisons if it is to work on filtered samples.
- **With the stock FPGA, the same boxcar can be computed in software** on frames recorded at the full rate (Figure 135), with the
  stock triggers and the segmented memory: the yottabyte fork's hardware segments with 0.8 ns time stamps work on a
  unit (Section 2.3, item 7; yottabyte `docs/fork/specs/03-segmented-timestamps.md`, Section 8), and a boxcar over
  each frame gives Eq. (53). Its limits are the frame memory, $R$ times more raw samples per frame (7,680 frames of
  16,000 samples, 12.8 µs each, by the stock limit formula in Section 1.5 of the same specification), the reading
  time, and the stock divider, which keeps one sample in $N$ below the full rate. Where the dormant FIR sits is the
  other test that needs no gateware (hardware check 4 of `02-hires-fir.md`).

![Figure 135](figures/flow/hires_stock_software.png)

*Figure 135. High resolution with the stock FPGA today, in software. The stock gateware records hardware frames at the full rate with 0.8 ns time stamps, OOS reads them over PCIe at 280–340 MB/s, and a boxcar of $R$ samples per output point runs in software. It works with the stock triggers and frames, but each frame must hold $R$ times more raw samples, for example 7,680 frames of 16,000 samples, and only the full rate avoids the stock divider, which drops samples. Script: `scripts_archive/flow_hires.py`.*

### 5.15 An FFT for the scope mode

After the time trace, the spectrum is what a scope is used for most. On the DHO it is bounded by how records reach the
processor and by how fast the processor transforms them. The second can be improved in software today, the first only
with an own image.

**What OOS does now.** OOS has a full spectrum-analyser mode (Figure 136), all of it in software on the RK3399 (`dsp/src/spectrum.rs`
of the snapshot 81158008 in `sources/code/`, called once per record by `spectrum_update` in
`ui/src/ui/analysis/update.rs`):
- it takes the measured record of the chosen channel, at most $2^{23}$ samples;
- a band far below the sample rate is first decimated by halving steps, each a binomial 1-4-6-4-1 low-pass with the
  gain $\cos^4(\pi f/f_s)$, while the sample rate stays at least eight times the top of the band; the droop is divided
  out afterwards;
- the window length follows the requested resolution bandwidth, $L = \text{ENBW}\,f_s/\text{RBW}$, up to $2^{17}$
  samples; a longer record is cut into half-overlapping segments whose power spectra are averaged (Welch), at most
  $2^{19}$ FFT points per update, each segment zero-padded up to eight times;
- detectors (peak, sample, average), trace average, maximum and minimum hold across updates, a search for spectral
  lines, markers, distortion after IEEE 1241 with a 7-term Blackman–Harris window, channel power, occupied bandwidth,
  adjacent-channel power, a waterfall of 120 rows and limit lines follow.

The automatic RBW of the user interface asks for the finest resolution the record allows, the window's ENBW over the
record's duration. The transform itself, `fft` in `dsp/src/math.rs`, is a textbook in-place radix-2 FFT in double
precision: one arithmetic operation at a time with no SIMD, twiddle factors by recurrence, and the real samples passed
as a complex signal with a zero imaginary part. The stock firmware's FFT analyses at most 1 Mpts, with six windows
(DHO900 data sheet DSA37101, p. 17). OOS's Math FFT, apart from the spectrum mode, has no frequency range of its
own: its Hz/div follows the sample rate, so a 63.7 kHz resonance could only be brought on screen by lowering the rate
(issue #664, 28 November). The stock firmware has Centre and Span for it and answers `:MATH1:FFT:FREQuency:STARt?`,
`:MATH1:FFT:FREQuency:END?`, `:MATH1:FFT:HSCale?` and `:MATH1:FFT:HCENter?`; the issue asks for the same.

![Figure 136](figures/flow/mn_5_15_oos.png)

*Figure 136. OOS's spectrum analyser as it is (Section 5.15), every step in software on the RK3399: the stock writer fills a record, which is read over PCIe only after it is complete, at 280–340 MB/s and at most $2^{23}$ samples; a band far below the sample rate is decimated by binomial halving steps whose droop is divided out afterwards; Welch segments with windows of up to $2^{17}$ samples, zero-padded up to eight times, go through a scalar radix-2 FFT in double precision, at most $2^{19}$ points an update; detectors, holds, the line search, markers and the waterfall follow. The record's own duration, its reading and the transform bound the update rate (Eq. 62), and the aliases that the stock divider leaves in a slow record cannot be taken out afterwards. Script: `scripts_archive/flow_main_c.py`.*

**Where an update's time goes.** A record is written first and read afterwards; recording and reading never overlap
(Section 2.3, item 1). Reading $M$ samples of $b$ = 2 bytes at the measured $\Gamma$ = 280–340 MB/s (Section 2.3,
item 2) takes

$$
t_\text{read} = \frac{b\,M}{\Gamma} , \tag{60}
$$

5.9–7.1 ms for 1 Mpts and 49–60 ms for the $2^{23}$ samples that OOS reads at most. A complex radix-2 FFT of $N$ points
takes about

$$
W_\text{FFT} \approx 5\,N\log_2 N \tag{61}
$$

real operations, 11.1 million for $N = 2^{17}$, and an update at OOS's cap of $2^{19}$ points, four such transforms,
44.6 million. How long that takes on the A72 cores has not been measured. With the record's own duration
$t_\text{rec}$ and the processing time $t_\text{FFT}$, updates come at most at

$$
f_\text{upd} \le \frac{1}{t_\text{rec} + t_\text{read} + t_\text{FFT}} . \tag{62}
$$

**What the stock records cannot give.** Below the full rate the stock sample-rate divider keeps one sample in $N$
without filtering (Section 2.3, item 3), so a record at a slow time base already holds every alias of what lies above
half its rate. OOS's halving filter protects only the decimation it does itself; no software can take the aliases out
of the record. Only a filter in front of the record writer removes them, the high-resolution mode of Section 5.14 or
the digitizer chain of `DDC_and_hires_implementation_plan.md`, and the record it writes is also shorter to read.

**Improvements in software, with the stock FPGA** (Figure 137).
1. *A faster transform.* RustFFT has used NEON on AArch64 since its version 6.1 of 7 November 2022, chosen
   automatically by its planner. Its announcement reports about 2.5 times the speed of scalar code in single precision
   and 1.5 times in double precision, measured on an Apple M1 ([announcement](https://users.rust-lang.org/t/release-rustfft-6-1-now-with-support-for-aarch64-neon-acceleration/83954),
   [changelog](https://docs.rs/crate/rustfft/6.1.0/source/CHANGELOG.md)). A transform for real input, which computes
   $N$ real points through one complex FFT of $N/2$ points, halves Eq. (61) again. Neither factor has been measured on
   the A72. Upstream takes no dependency besides `libc` (its ADR 0013, restated in ADR 0083 of 27 November), so the
   crate itself would not come in. ADR 0083 gives the route to the same speed instead: a NEON transform written with
   `core::arch` as a fast kernel of the DHO family, next to a portable reference in `oos-dsp` and proven equal to it
   on recorded frames.
2. *Single precision where it suffices.* The rounding of an $N$-point FFT in single precision lies about
   $\varepsilon\sqrt{\log_2 N}$ below full scale, with $\varepsilon = 2^{-24}$: −132 dB for $N = 2^{17}$, far under the
   12-bit samples and the −90 dB side lobes of the Flattop window. The distortion measurement keeps double precision
   for its −160 dB window.
3. *Both A72 cores.* The averaged segments are independent and can be transformed in parallel, while the next record is
   read.
4. *An automatic RBW matched to the display.* The finest RBW the record allows gives the longest windows, the fewest
   segments and the slowest updates. A fixed fraction of the span, such as the span over 100 that the analyser itself
   takes when it is given none, shortens the windows and averages more segments of the same record.
5. *All segments of a long record.* The cap of $2^{19}$ FFT points per update leaves most of a long record unused.
   Averaging all of it lowers the fluctuation of the noise floor as the square root of the number of segments.

![Figure 137](figures/flow/mn_5_15_sw.png)

*Figure 137. The steps that need no gateware (Section 5.15): all segments of a long record, with an RBW matched to the display instead of the finest one the record allows; a faster transform, with NEON as RustFFT has used it since its version 6.1, real input and single precision, whose rounding lies near −132 dB for $N = 2^{17}$; and both A72 cores, transforming segments in parallel while the next record is read. They help every DHO today; none of the gains has been measured on the A72. Script: `scripts_archive/flow_main_c.py`.*

**The GPU** (Figure 138). The RK3399's Mali-T860 MP4 already works for OOS, but only for drawing. OOS runs the mainline Panfrost
kernel driver (`CONFIG_DRM_PANFROST=y` in `kernel/config`) and its own build of Mesa 26.0.8 with Panfrost alone (EGL,
GLES 3 and GBM, with LLVM only at build time), in a separate process, `oos-gpu`, because `oos-ui` is one static musl
binary and Mesa needs glibc (`gpu/README.md` and ADR 0003 of the snapshot). Its shaders are GLES 3.0 (`#version 300 es`
in `gpu/oos-gpu.c`). What the stack offers for computing, by Mesa's pages on
[Panfrost](https://docs.mesa3d.org/drivers/panfrost.html) and [Rusticl](https://docs.mesa3d.org/rusticl.html):

| Interface | On the T860 (Midgard v5) with Mesa | What a GPU FFT would need |
|---|---|---|
| OpenGL ES 3.1 compute shaders | supported | the helper's shaders raised to `#version 310 es`, and an FFT written as compute shaders |
| OpenCL 3.0 | through Rusticl | Rusticl built in, with LLVM, libclc and the SPIR-V translator in the image, and `RUSTICL_ENABLE` set, since Rusticl advertises no device by default |
| Vulkan | not supported; Mesa's Vulkan driver begins with Bifrost | — |

The GPU is not idle either. At 30 frames per second it spends 9–13 ms of each 33 ms frame drawing the panel, and with a
monitor 8–10 ms for the panel and 12–15 ms for the monitor's picture, at a clock that the device tree caps at 600 MHz
(`gpu/README.md`, measured on a DHO924S). An FFT, moreover, is limited by moving data more than by arithmetic. A
transform whose kernels each carry out $k$ radix-2 stages reads and writes its $N$ complex single-precision points once
per kernel, i.e.

$$
B_\text{FFT} = 16\,N \left\lceil \frac{\log_2 N}{k} \right\rceil\ \text{bytes} , \tag{63}
$$

34 MiB for $N = 2^{17}$ in radix-2 passes ($k = 1$) and 12 MiB in radix-8 passes ($k = 3$), through the same LPDDR4
that the A72 cores and the display use. A compute-shader FFT in the existing helper is therefore possible, but it
promises no large gain over a NEON FFT on the A72 cores, and it takes GPU time from the display. It is worth trying
only if timing shows that the transform still dominates an update after the software steps above, and then for batches
of Welch segments. The waterfall's colouring (`spectrum::color`, on the CPU) is the kind of per-pixel work the helper's
shaders already do for the traces, and the better use of the GPU in the spectrum mode.

![Figure 138](figures/flow/mn_5_15_gpu.png)

*Figure 138. The GPU route (Section 5.15): the RK3399's Mali-T860 MP4 could run an FFT as GLES 3.1 compute shaders in the `oos-gpu` helper; OpenCL would need Rusticl built into the image, and Mesa has no Vulkan driver for this GPU. Every pass reads and writes all $N$ points through the LPDDR4 that the cores and the display share (Eq. 63), and the GPU already spends 9–13 ms of each 33 ms frame drawing the panel, so a GPU FFT promises no large gain over NEON on the A72 cores; the waterfall's colouring is the better use of the GPU. Script: `scripts_archive/flow_main_c.py`.*

**An FFT in the FPGA, with the scope kept.** An own scope image can carry an FFT engine beside the whole scope part. The
engine is the spectrum analyser's (`RTSA_implementation_plan.md`, Section 13): radix-2², one sample per clock, window
and $|X|^2$ included, $4{,}500 + 300\log_2(N/1024)$ LUTs, $3(\lceil\log_4 N\rceil - 1) + 4$ DSP slices and the block RAM
of that plan's Eq. (7). An accumulator for the averaged power and the maximum hold of every bin (a 40-bit adder, a
comparison, $N/2$ bins of 72 bits in block RAM, a segment counter) takes 350 LUTs and 1–8 BRAM36 for $N$ = 1,024–8,192,
and a record reader (addresses, the segment hop, selectors into the engine and back to the read path) 500 LUTs, both
counted item by item with the rules of `DDC_and_hires_implementation_plan.md` (its Eqs. 16–19) in
`scripts_archive/scope_fft_budget.py`. Two designs use them:
- *A, a record co-processor* (Figure 139). The engine reads the captured record through the scope part's read path, windows
  half-overlapping segments of $N$ samples and adds their power per bin. The host receives one averaged spectrum of
  $N/2$ bins, with its maximum hold, instead of the record, and OOS keeps everything after the transform: detectors,
  lines, markers, distortion and the display. At one sample per clock, with every sample in two segments, a record of
  $M$ samples takes

  $$
  t_A = \frac{2M}{f_\text{clk}} , \tag{64}
  $$

  12.8 ms for 1 Mpts with every segment averaged, where software reads the same record in 5.9–7.1 ms by Eq. (60) and
  then transforms at most $2^{19}$ points of it. The resolution is that of the record's rate,
  $\text{RBW} = \text{ENBW}\,f_s/N$: 458 kHz with a Hann window for $N$ = 4,096 at 1.25 GSa/s, but 1.8 kHz on a record
  that the high-resolution mode of Section 5.14 has filtered down to 4.88 MSa/s.
- *B, a live zoom FFT* (Figure 140). The wideband front of `DDC_and_hires_implementation_plan.md` (its Section 6.6: an oscillator at
  $f_c$, the five-stage polyphase CIC and a half-band filter, 78.125 MSa/s complex) feeds the engine without gaps, so a
  span of 62.5 MHz anywhere in the input's range is transformed in real time. Half-overlapping segments give

  $$
  n_\text{spec} = \frac{2 f_s}{N} \tag{65}
  $$

  spectra per second, 38,147 for $N$ = 4,096 at $f_s$ = 78.125 MSa/s, with a Hann RBW of 28.6 kHz. The FPGA averages
  or holds them and sends a few tens of traces per second. B is the spectrum analyser of `RTSA_implementation_plan.md`
  without its density map.

![Figure 139](figures/flow/mn_5_15_a.png)

*Figure 139. Design A, a record co-processor beside the whole scope part (Section 5.15): a record reader (500 LUTs) takes the captured record through the scope part's read path into the spectrum analyser's FFT engine, which windows half-overlapping segments and forms $|X|^2$, and an accumulator (350 LUTs, 1–8 BRAM36) adds the power and keeps the maximum of every bin. The host receives $N/2$ bins a record instead of the record, and OOS keeps everything after the transform. A record of $M$ samples takes $2M/f_\text{clk}$ (Eq. 64), 12.8 ms for 1 Mpts with every segment averaged. A fits at 75–76 % of the LUTs for $N$ up to 4,096 and is tight at 8,192, where block RAM reaches 84 %; with the high-resolution mode of Section 5.14 in front, slow time bases get spectra free of aliases. Script: `scripts_archive/flow_main_c.py`.*

![Figure 140](figures/flow/mn_5_15_b.png)

*Figure 140. Design B, a live zoom FFT beside the scope part (Section 5.15): the wideband front of `DDC_and_hires_implementation_plan.md` (an oscillator at $f_c$, the polyphase CIC and a half-band filter, 78.125 MSa/s complex) feeds the FFT engine without gaps, so a span of 62.5 MHz anywhere in the input's range is transformed in real time, 38,147 spectra a second for $N$ = 4,096 (Eq. 65) with a Hann RBW of 28.6 kHz; the FPGA averages or holds them and sends a few tens of traces a second. Beside the scope part it fits only with the front's adders in DSP slices, at 78–79 % of the LUTs for $N$ up to 4,096; with them in LUTs the image takes 86 %. B is the spectrum analyser of `RTSA_implementation_plan.md` without its density map, which a dedicated image does better. Script: `scripts_archive/flow_main_c.py`.*

The totals beside the scope part (29,382 LUTs, 10 DSP slices, 45 BRAM36; Section 5.8) are in the table and in
Figure 141:

| Design beside the scope part | $N$ | LUTs | DSP48E1 | BRAM36 | Verdict | RBW, Hann | Output |
|---|---|---|---|---|---|---|---|
| A, record co-processor | 1,024 | 34,732 (75 %) | 26 (16 %) | 50 (53 %) | fits | 1.83 MHz at 1.25 GSa/s | one spectrum per record |
| A, record co-processor | 2,048 | 35,032 (76 %) | 29 (18 %) | 54 (57 %) | fits | 916 kHz at 1.25 GSa/s | one spectrum per record |
| A, record co-processor | 4,096 | 35,332 (76 %) | 29 (18 %) | 63 (66 %) | fits | 458 kHz at 1.25 GSa/s | one spectrum per record |
| A, record co-processor | 8,192 | 35,632 (77 %) | 32 (20 %) | 80 (84 %) | tight | 229 kHz at 1.25 GSa/s | one spectrum per record |
| B, live zoom FFT, front's adders in DSP slices | 1,024 | 35,982 (78 %) | 103 (64 %) | 54 (57 %) | fits | 114 kHz | 152,588 spectra/s |
| B, live zoom FFT, front's adders in DSP slices | 4,096 | 36,582 (79 %) | 106 (66 %) | 67 (71 %) | fits | 28.6 kHz | 38,147 spectra/s |
| B, live zoom FFT, front's adders in DSP slices | 8,192 | 36,882 (80 %) | 109 (68 %) | 84 (88 %) | over the limit | 14.3 kHz | 19,073 spectra/s |
| B, live zoom FFT, front's adders in LUTs | 1,024 | 39,532 (86 %) | 54 (34 %) | 54 (57 %) | over the limit | 114 kHz | 152,588 spectra/s |

![Figure 141](figures/scope_fft_budget.png)

*Figure 141. Share of the XC7Z015 taken by an FFT beside the whole scope part (Section 5.15): the record co-processor A for $N$ = 1,024 to 8,192, and the live zoom FFT B with its front's adders in DSP slices, and once in LUTs. Dark: the scope part (29,382 LUTs, 45 BRAM36); light: what the FFT design adds. Dotted: 80 %; dashed: the 85 % practical limit. Script: `scripts_archive/scope_fft_budget.py`.*

What this means:
- **First the software.** A faster transform, both cores and an RBW matched to the display cost no gateware and help
  every DHO today. They are small changes to `dsp/src/math.rs` and `ui/src/ui/analysis/update.rs`, which OOS could take
  upstream. Timing the transform on the A72, with OOS's code and with RustFFT as the yardstick for a NEON kernel of
  OOS's own, tells how much of an update it is.
- **Then the record co-processor A** in an own scope image. It fits at 75–77 % of the LUTs, keeps every trigger, frame
  and analysis of OOS, averages whole records, and turns megabytes per update into kilobytes. With the
  high-resolution mode of Section 5.14 in front, slow time bases get spectra free of aliases and with fine resolution.
- **B belongs to the spectrum analyser.** Beside the scope part it fits only with the front's adders in DSP slices,
  which brings the question whether eight lanes of data reach the DSP columns (`DDC_and_hires_implementation_plan.md`,
  Section 6.3), and it gives up the density map; a dedicated spectrum-analyser image does more with the same blocks.
- **The GPU comes last.** Panfrost gives the T860 compute shaders, but the transform is bound by memory traffic
  (Eq. 63) and the GPU already draws the screen; a GPU FFT is worth trying only after the CPU path has been timed.
- **A trigger on the spectrum needs B.** Upstream's feature issue #633 of 27 November plans software qualifiers on
  math traces and FFT bins. As the issue itself says, these run on records already captured and only decide which
  records are shown, with the dead time of Section 2.3, item 1. Only the live zoom FFT of design B sees every spectrum
  without gaps, so only it could turn a bin above a level into a trigger.
- **Open measurements:** the transform's time on the A72; the rate at which the scope part's read path can feed the
  engine, so far measured only into the host (Section 2.3, item 2); all resource figures carry the ±30 % of Section 5.8,
  and none is a synthesis result.

**A Welch PSD on the RK3399, with the stock FPGA.** A noise measurement wants a density, in V/√Hz, over several
decades of frequency. OOS's spectrum mode already averages half-overlapping segments (Welch), so most of the work
exists. Four things are missing: the scaling to a density, the use of every segment, a logarithmic frequency axis,
and a rule that keeps the stock records' folding out of the result. All four are software on the RK3399; the filter
in the FPGA that would remove the folding belongs to a custom scope image (Section 5.14).
- *Scaling.* OOS divides each segment's $\lvert X_k\rvert^2$ by $(\sum w)^2$, so that a sine reads its RMS value
  whatever the window (`dsp/src/spectrum.rs`, snapshot 2ef7ea13 in `sources/code/`). For white noise of variance
  $\sigma^2$ per sample, $\langle\lvert X_k\rvert^2\rangle = \sigma^2 \sum w^2$, and with the one-sided density
  $S = 2\sigma^2/f_s$ the value OOS shows is

  $$
  P_k = \frac{2\,\langle\lvert X_k\rvert^2\rangle}{\left(\sum w\right)^2}
  = S\,\frac{f_s \sum w^2}{\left(\sum w\right)^2} = S\cdot\text{RBW} ,\qquad
  \text{RBW} = \text{ENBW}\,\frac{f_s}{L} , \tag{66}
  $$

  with ENBW in bins, $L\sum w^2/(\sum w)^2$. The density is the shown power divided by the RBW that OOS already
  computes, i.e. $10\log_{10}(\text{RBW}/1\ \text{Hz})$ subtracted in dB: a unit in the display and in SCPI, and one
  division in the code.
- *Every segment.* An update transforms at most $2^{19}$ points, and each segment is zero-padded up to eight times for
  the display (`MAX_WORK`, `MAX_FFT`). At the finest RBW of a $2^{23}$-sample record, $L = 2^{17}$, that leaves two to
  four of its 127 segments. A density from $K$ independent segments scatters by about $1/\sqrt{K}$:
  $10\log_{10}(1 + 1/\sqrt{4}) = 1.8$ dB for four, 0.4 dB for 127. A density needs no padding, so a PSD mode would
  average every segment: $127 \times 5N\log_2 N = 1.4\times10^{9}$ real operations for $N = 2^{17}$ by Eq. (61), half
  of that with a transform for real input, against 49–60 ms to read the record (Eq. 60); the time on the A72 is the
  open measurement above. Records read one after another add segments too: the dead time between them does not bias
  the density of stationary noise, so OOS's trace averaging across updates continues the Welch average (Figure 142).
- *A logarithmic axis.* A density from tens of hertz to tens of megahertz spans six decades, while one Welch average
  has one RBW. OOS's halving cascade already provides a record for each octave: the full-rate record gives short
  segments for the top decades, each halving a record of half the rate whose segments resolve the next octave down,
  and the bands are joined on a logarithmic axis, each taken from the stage with the most segments for it. With OOS's
  rule that the rate stays eight times the band's top, a component folded by a halving stage lies
  $\sin^8(\pi/16)$, i.e. 57 dB, below in power at the band's edge. The joining is the main new code (Figure 143).
- *What the stock records allow.* The divider keeps one sample in $N$ without filtering (Section 2.3, item 3), so a
  record at rate $R$ carries the folded density of Eq. (10), $\max(1, 2B/R)$ times the true one, with $B$ the analog
  noise bandwidth; no software undoes this, and the halving cascade protects only the decimation it does itself. A
  true density needs $R \ge 2B$. At the full 1.25 GSa/s of one channel a $2^{23}$-sample record lasts 6.7 ms, so the
  finest Hann RBW is $1.5/6.7\ \text{ms} = 224$ Hz. With the 20 MHz bandwidth limit on and the divider at 16,
  78.125 MSa/s, nothing folds if the limit's noise bandwidth stays below 39 MHz, which has not been measured, and a
  record lasts 0.107 s, an RBW of 14 Hz. Slower records reach lower frequencies but raise the white floor by $2B/R$;
  a $1/f$ part that stands above the raised floor is still measured as it is, since what folds in is the white noise
  from above. The true density down to 10 Hz, with an RBW of 5 Hz and a record of 0.3 s or longer, needs a filter
  before the record writer: the high-resolution mode of
  Section 5.14 in a custom scope image, or the dormant FIR of Section 2.3, item 5, if it turns out to sit before the
  divider.
- *With the custom image: a ladder of averaging ratios.* The high-resolution mode of Section 5.14 averages $R$
  samples in the FPGA before the record writer. The lowest band is taken from a record with a large $R$, and each
  higher band from a record with a smaller one, down to $R = 1$ for the top band; the bands are joined on the
  logarithmic axis as above. The boxcar keeps a white density exactly: the mean of $R$ samples has the variance
  $\sigma^2/R$ at the rate $f_\text{ch}/R$, so

  $$
  S_\text{out} = \frac{2\,\sigma^2/R}{f_\text{ch}/R} = \frac{2\sigma^2}{f_\text{ch}} = S_\text{in} , \tag{67}
  $$

  and the droop of Eq. (54) inside the band is made up by the aliases. A coloured part, $1/f$ noise or a spur above
  the band, folds with the rejection of Eq. (55), 19.1 dB for a band edge at $0.1 f_\text{out}$ with one boxcar and
  57 dB with three. Each band is therefore taken only up to $0.1 f_\text{out}$, where the droop is
  $20\log_{10}[\sin(0.1\pi)/(0.1\pi)] = -0.14$ dB.

  The ladder reuses the scope image's high-resolution mode as Section 5.14 counts it, with no gateware of its own:
  $R$ is a host register, so OOS sets it before each record, and the 16-bit window counter allows $R$ up to 65,536.
  What limits the largest useful ratio is the output word, the mean in units of 1/16 of the ADC's step. Its rounding
  lies $6.02 \times 16 + 1.76 = 98.1$ dB below a full-scale sine, while the averaged noise of one channel lies
  $49.2 + 10\log_{10}R$ dB below it (Eq. 53). The rounding therefore adds
  $10\log_{10}\!\big(1 + 10^{(49.2 + 10\log_{10}R - 98.1)/10}\big)$ to the floor: 0.22 dB at $R$ = 4096, 0.84 dB at
  16,384 and 2.67 dB at 65,536. Since the time a band takes does not depend on $R$ (Eq. 68 below), a small lowest
  ratio with a longer record costs no time. The ladder starts at 10 Hz, low enough for the front end's $1/f$ region
  and fast enough to update every few seconds. Four ratios, $R$ = 1, 16, 256 and 4096, i.e. output rates from
  1.25 GSa/s down to 305 kSa/s, then give bands from 10 Hz to 30.5 kHz, 30.5 to 488 kHz, 0.49 to 7.8 MHz and from
  7.8 MHz to the analog bandwidth (`scripts_archive/psd_ladder_numbers.py`), with the rounding adding 0.22 dB at
  the lowest rung. An RBW of half the band's lowest frequency and 32 half-overlapping Hann segments take 7,920
  samples, at most 1.6 ms, in each upper band, and 1,510,620 samples in the lowest band, 4.95 s at 305 kSa/s for an
  RBW of 5 Hz, within the $2^{23}$ samples that OOS reads at most. The lowest band sets the time, about 5 s per
  update; the upper bands can take longer records for a finer RBW at almost no cost. The ratios are set one after
  another, one record each (Figure 144).
- *Two channels.* With both channels on the same input, the cross-spectrum of their records takes the scope's own,
  uncorrelated noise down by Eq. (48), $5\log_{10}M$ dB for $M$ averaged segments, which brings a density below one
  channel's floor; the two-channel records come from the same stock read (Figure 145). With the stock records each
  channel's own folded noise is uncorrelated as well and averages away, but the input's noise folds the same way into
  both channels, so the cross-spectrum still shows the input's density folded by Eq. (10). The ladder of averaging
  ratios carries over in the custom image: both channels run through boxcars of the same ratio, and the cross-spectra
  of the bands are joined on the logarithmic axis as before. In the two-channel mode each channel runs at 625 MSa/s,
  so the same ratios give bands from 10 Hz to 15.3 kHz, 15.3 to 244 kHz, 0.24 to 3.9 MHz and from 3.9 MHz to the
  analog bandwidth, which the top band holds without folding up to 312.5 MHz. The rounding of the
  output word is uncorrelated between the channels as well and averages away with their noise
  (`scripts_archive/psd_ladder_numbers.py`). The averaging now sets the time: $M$ half-overlapping segments of the
  window $L$ for the RBW last

  $$
  T = \frac{(M+1)\,L}{2 f_\text{out}} = \frac{(M+1)\,\text{ENBW}}{2\,\text{RBW}} , \tag{68}
  $$

  whatever the ratio. For an RBW of 5 Hz in the lowest band that is 15 s for $M$ = 100, 10 dB below one channel's
  floor, and 25 min for $M$ = 10,000, 20 dB below it; the band above, at an RBW of 7.6 kHz, takes 1 s for
  $M$ = 10,000. The lowest band's record holds 2,311,707 samples per channel for $M$ = 100, within one read, and a
  larger $M$ comes from several records; records read one after another add segments, as for the single channel.
  What the cross-spectrum cannot remove is noise common to both channels: the ADC's shared sampling clock and whatever else the two channels
  share in the converter, and crosstalk between them. How far below one channel's floor that common part lies has
  not been measured; it is the floor of the method.

![Figure 142](figures/flow/mn_5_15_psd.png)

*Figure 142. The Welch PSD mode in OOS with the stock FPGA (Section 5.15): the whole record is read over PCIe, every half-overlapping segment is windowed and transformed without padding, the power is divided by the RBW to give a density (Eq. 66), and the result is averaged across records, as OOS's trace averaging already does, then shown in V/√Hz or dBV/√Hz and over SCPI. At the finest RBW of a $2^{23}$-sample record that is 127 segments instead of the two to four used today, $1.4\times10^{9}$ real operations by Eq. (61). Script: `scripts_archive/flow_main_c.py`.*

![Figure 143](figures/flow/mn_5_15_logaxis.png)

*Figure 143. The logarithmic axis from OOS's halving steps (Section 5.15): the full-rate record gives short segments for the top decades, each halving step a record at half the rate whose segments resolve the next octave down, and each band is taken from the stage with the most segments for it. With the stock records the density is true only where the record's rate covers the analog noise bandwidth, $R \ge 2B$: the stock divider keeps one sample in $N$ without filtering, so slower records raise the white floor by $2B/R$ (Eq. 10). Script: `scripts_archive/flow_main_c.py`.*

![Figure 144](figures/flow/mn_5_15_ladder.png)

*Figure 144. The ladder of averaging ratios in a custom scope image (Section 5.15): OOS sets the boxcar of the high-resolution mode (Section 5.14) to a large $R$ for the lowest band and to smaller ones upward, down to $R = 1$, takes one record per ratio, and joins the bands, each up to a tenth of its output rate, on a logarithmic axis. The boxcar keeps a white density exactly (Eq. 67), its droop at a tenth of the output rate is 0.14 dB, and a coloured part above a band folds 19.1 dB down with one boxcar (Eq. 55). The ladder reuses the scope image's high-resolution mode, with $R$ set by OOS before each record; with $R$ = 1, 16, 256 and 4096 the bands reach from 10 Hz to the analog bandwidth in about 5 s, set by the lowest band, and the 16-bit output word adds 0.22 dB to the floor at the largest ratio. Script: `scripts_archive/flow_main_c.py`.*

![Figure 145](figures/flow/mn_5_15_xspec.png)

*Figure 145. The cross-spectrum of two channels on one input (Section 5.15): both channels record the same signal, the cross-spectrum $X_1 X_2^{*}$ of each pair of segments is averaged, and the channels' own noise, which is uncorrelated, falls by $5\log_{10}M$ dB for $M$ averaged segments (Eq. 48), which brings a density below one channel's floor. In a custom image both channels pass boxcars of the same ratio, one ratio per band, and the bands' cross-spectra are joined on a logarithmic axis; with stock records the ratio is 1 and the input's density stays folded (Eq. 10). The averaging sets the time, $(M+1)\,\text{ENBW}/(2\,\text{RBW})$ by Eq. (68): 15 s for $M$ = 100 at 5 Hz. What both channels share, the ADC's sampling clock and crosstalk, does not average away. Optional. Script: `scripts_archive/flow_main_c.py`.*

With the stock FPGA, then, a Welch PSD is a modest change to OOS: the density unit, a mode that averages every segment
without padding, and the joining on a logarithmic axis. Its result is the true density above about 14 Hz with the
bandwidth limit on, or 224 Hz at the full rate, and the folded one below. In a custom scope image the ladder of
averaging ratios gives the true density from 10 Hz to the analog bandwidth, updated about every 5 s.

Upstream is moving the same way. Pull request #697 (ichnograph, 30 November, open, host tests only) fixes three
errors in the spectrum, the math FFT and the analyser. The Nyquist bin was doubled like a positive-frequency bin, so
an alternating ±1 V signal read 3.01 dB high. The RBW took the asymptotic ENBW, while a short Hann window of 16
points has 1.600 bins, not 1.5; it now comes from the window's own weights, as in Eq. (66). The noise floor took the
lowest tenth of the bins times a fixed factor, −1.7 dB off with one segment and +7.5 dB with many; it is now the mean
Welch density outside DC and the lines, within 0.2 dB for Hann, Blackman and Flattop windows, and channel power,
ACPR and OBW integrate that density. The analyser also refuses min/max envelopes, Peak records and records of slow
time bases, which an FFT would misread. After review the floor also leaves out the reach of each line's side lobes.
With a 1 V sine 60, 80 and 100 dB above the noise (8192 samples, RBW of 8 bins) the floor read within 0.08 dB for
Hann, Blackman and Flattop. With Rect and Hamming the side lobes cover the band at that height, and the estimate then
reads the least-leaked cells, an upper bound: Rect +0.5, +10.3 and +29.9 dB, against +7.3, +18.6 and +38.3 dB with
the old rule (pull request #697, comment of 30 November, 14:13 UTC). The spectrum view and pane now read every record
raw with the FPGA's compression off, so the waveform rate can drop while they are open.

Pull request #700 moves the live spectrum to a background thread on the small cores. A live job starts no earlier
than $1/30$ s after the last one and no earlier than twice the last job's duration, so the spectrum takes at most one
result a frame and at most half of one core. Its first description said the FFTs take "tens to hundreds of
milliseconds on the unit's cores"; after review the author stated how that is known. On an arm64 host in a release
build the analyser took $t_{16k} = 0.35$ ms for 16,384 points and $t_{128k} = 4.1$ ms for 131,072 points (Blackman,
full band). The ratio $t_{128k}/t_{16k} = 4.1/0.35 = 11.7$ is a little above the ratio of the FFT's operation counts,
$(131072 \cdot 17)/(16384 \cdot 14) = 9.7$, as expected when the larger transform falls out of the host's cache.
Scaled by the factor of about 30 between the host and an A53 core, which was measured for the drawing kernels, this
gives about 10 and 120 ms on the scope; that is an estimate, and the measurement on a unit (records a second, the
99th percentile of the gap between frames with and without the thread) was still to come (pull request #700,
comment of 30 November, 14:13 UTC).

**What was merged on 1 December.** Both pull requests went into `main` as one commit, `7c5b9f4f`, which carries #697's
fixes and the background thread; I read its diff in full. Six points matter for spectral work on the scope:
- *The thread is opt-in.* It runs only with `analysis.background = on` in `/oos/system.conf`, off by default and
  marked not yet verified on hardware. The merged commit contains no measured timing, on the host or on a unit; the
  host numbers above come from the review thread only. Without the flag the spectrum is computed in the frame loop as
  before.
- *Skipped records.* With the thread on, at most one job runs and only the newest record waits in a single slot;
  records that arrive meanwhile are never measured. An Average of $N$ then averages $N$ processed spectra, not the
  last $N$ acquired records, and a spectrum computed at once in between (a menu change, SCPI) folds the same record
  into the average a second time.
- *Analysis split.* `spectrum::measure` does the Welch FFTs on one record, and `spectrum::fold` does the averaging,
  holds and floor, so a thread or a custom image's data path can call the expensive half alone.
- *The Hann window is the symmetric form.* The test of the 16-point window uses $w_i = 0.5 - 0.5\cos(2\pi i/15)$, so
  the code's ENBW is $1.5\,L/(L-1)$ bins: $1.5 \cdot 16/15 = 1.600$ at $L = 16$, falling to $1.5$ only for long
  windows. The analyser reports the RBW from the actual weights, $\mathrm{ENBW} = L\sum w^2/(\sum w)^2$, so the
  readout is right either way.
- *The noise floor.* It is the mean Welch density outside the DC lobe, the Nyquist cell, each line's main lobe (at least
  1.2 lobes) and the reach of its side lobes down to 1 % of the floor. The reach comes from a table of each window's
  first side lobe and its fall per octave: for Hann $-31$ dB at 2.5 bins falling 18 dB per octave, for Blackman
  $-58$ dB at 3.5 bins falling 12 dB per octave. When fewer than 16 cells would remain, the estimate takes the least
  leaked 16, an upper bound. Channel power, ACPR and occupied bandwidth integrate this density cell by cell, so a
  Peak detector or a different number of display points no longer changes them.
- *Raw reads.* While the Spectrum view or pane is shown, the FPGA's min/max compression is switched off and every
  record is read raw, so the waveform rate can drop. On deep records in Run the spectrum stays that of the last raw
  record between raw reads. Envelope and Peak records are refused, and HiRes records are analysed at their own
  averaged sample interval.

The Math FFT also gained a band (`d7781d4b`, #726): Centre and Span in the Math menu and the stock commands
`:MATH<n>:FFT:HSCale`, `:HCENter`, `:FREQuency:STARt` and `:END`, clamped as on a DHO804 to 0 to 625 MHz with a span
of at least 10 Hz. It is a zoom of the display only: each pixel column shows the largest bin inside it, or a line in
dB between the two neighbouring bins when the column is narrower than a bin. The FFT itself is unchanged, so the bin
spacing stays $\Delta f = 1/T_\mathrm{rec}$, where $T_\mathrm{rec}$ is the record's duration; a 10 Hz span resolves
lines only when the record is longer than about 0.1 s.

Since 2 December (`7740c99d`, #746, which takes in #743 to #745) the Math FFT also has a unit and its own axes.
`:MATH<n>:FFT:UNIT DB|VRMS`, as on the stock firmware with DB by default, chooses dBV, with 1 Vrms = 0 dBV, +20 dBV on
the top line and a scale in dB/div, or Vrms, a linear scale in V/div with 0 Vrms on the bottom line. The spectrum is
kept in dB either way, and Vrms is derived point by point as $V_\mathrm{rms} = 10^{L/20}$ from the level $L$ in dBV.
The grid is labelled in Hz and that unit while the FFT is drawn alone or its menu is open. A tap on the FFT's label
makes it the cursors' source: the vertical cursors read frequency, the horizontal ones level, and Track reads the
level at the cursor's frequency, interpolated linearly in dB between the two neighbouring bins, so a line between two
bins reads with the window's scalloping loss, since there is no peak search. A level difference reads in dB in both
units, as $20\log_{10}(V_2/V_1)$ in Vrms. Touch gestures move the band, offset and scale, and they now restart the
statistics and re-arm Single like any other setting. On deep records the FFT of a channel now asks for raw reads and
keeps its last spectrum between them and while the next is computed in the background, so it follows the signal at
the rate of the raw reads instead of blinking. That rate is one read per second for each 2 MiB of the raw window, at
least 1 s apart, so a window at the 24 MiB limit of a deep read is read about once every 12 s (`policy/deep.rs`,
#798). All of this was tested on the host
only; on a unit only the multipurpose knobs' arrow LEDs were checked, by eye, on a DHO804.

Two changes of 1 December help to time an FFT on the unit itself. `:SYSTem:PIPeline:STAGes?` (#755, experimental)
answers the median and 99th percentile of the wall time of the frame loop's step, its picture and its presentation,
kept in buckets four per power of two, so a percentile reads at most a quarter high. The spectrum computed in the
frame loop falls into the step, so the step's tail with and without a spectrum pane bounds the analysis time. CPU time
per stage was first left out: on the DHO924S `/proc/thread-self/schedstat` advances only at a scheduler tick (4 ms at
HZ = 250) or a context switch, and one stage showed a CPU p99 of 524 µs against a wall p99 of 57 µs. Since 2 December
(#796) each stage also reports the CPU time of its thread from `clock_gettime(CLOCK_THREAD_CPUTIME_ID)`, which the
kernel brings up to date when it is read; the answer is `<name>,<count>,<p50>,<p99>,<cpu p50>,<cpu p99>`. It covers
the frame thread only, not the drawing workers, the GPU helper or the acquisition, and no values measured on a unit
were given. The board profile
(#754) records the RK3399's caches from Arm's and Rockchip's documents, not read on the unit, whose kernel lists the
caches without sizes: 32 KiB of level-1 data cache per core, 512 KiB of level-2 cache shared by the four A53 cores and
1 MiB shared by the two A72 cores; the core counts (capacities 381 and 1024) were read on the DHO924S. The analyser's
FFT works on two arrays of 64-bit floats, 16 bytes a point, so a transform of $2^{14}$ points needs
$2^{14} \times 16\ \text{B} = 256$ KiB and fits the A53 cluster's level-2 cache, while one of $2^{17}$ points needs
2 MiB, four times that cache and twice the A72's. The large transforms the background thread is to run on the A53
cores therefore stream from DRAM, which is the regime in which the host's timing ratio above already rose above the
FFT's operation count.

The analyser's peak list and numbered markers now pass through a tracker (#789, from the yottabyte fork's v0.2.2;
host tests only). A newly found line is listed only after it has been found in every update for 1.0 s, and a listed
line that is no longer found keeps its row and last values for 1.0 s. A line of a new spectrum is matched to a
tracked one within $\max(2\,\Delta f_\mathrm{pt}, \mathrm{RBW}/2)$, where $\Delta f_\mathrm{pt}$ is the display point
spacing, listed lines first and then the nearest pairs, one to one; the matched line takes the new frequency and
level unsmoothed, so a slowly drifting line keeps its row. Sorted by level, two rows swap only when they differ by more
than 1 dB. The tracker restarts at a new source, view, start frequency or point spacing, but not at a new RBW alone.
Its times are wall-clock seconds, so with spectra slower than about one a second, as with deep records on the
background thread, a line seen once is listed by the clock alone and a line missed once is dropped before the next
spectrum can confirm it.

### 5.16 Sharing the card with the stock system

Everything our fork installs lands on the SD card that carries the stock system, and the stock system has to keep
working beside it: it holds the scope's calibration and licences, it is the only system that installs Rigol's firmware
updates, and it is where the scope goes whenever OOS cannot start. Which bytes of the card belong to which system
therefore decides what an installer, an updater and a way back may do. It is also the frame for two changes that we
consider for our fork: one release file for every route onto the scope, and a way back to the stock system from within
OOS.

**OOS borrows three places on the card and leaves the rest as it was.** The RK3399 of the DHO800/900 boots from the SD
card, laid out by Rockchip's legacy "parameter" partition table, which the OOS developer verified on a unit against a
card image (OOS `docs/boot.md`, "Card layout"). OOS writes the first four bytes of `boot`, the whole of `recovery` and
the 112 MiB partition `backup`, which is all zero on an original card. It reads the calibration in `/rigol/data` and
starts the FPGA image that the stock system keeps in the FPGA's flash, and it writes neither of them (the maintainer's
answer in discussion #588, 26 November; `docs/install-usb.md` §2; wiki "Updates and Going Back", "Going back to
stock"). The table lists the whole card with the absolute start sector (LBA, 512 bytes each) of every region, and
Figure 146 shows which system owns which part.

| Region (start LBA) | Size | Stock contents | What OOS does with it |
|---|---|---|---|
| Loader and tables: IDB, vendor storage, `parameter`, `uboot`, `trust`, `misc` (64 to 32768) | about 20 MiB | Rockchip's loader stages, the MAC addresses, the partition table, U-Boot 2014.10, TF-A, Android's boot request | Never writes them; the partition table stays as it is, and `misc` is never written |
| `resource` (40960) and `kernel` (73728) | 16 MiB and 24 MiB | The stock device tree and logos, the stock Linux 4.4.126 | Never writes them; OOS brings its own kernel and device tree in `recovery` |
| `boot` (122880) | 32 MiB | The magic `KRNL` and the stock ramdisk | Writes the first four bytes only: `OOSK` selects OOS, `KRNL` the stock system |
| `recovery` (188416) | 64 MiB | The stock recovery ramdisk | Replaced by the OOS image (Linux 6.12, its device tree and the initramfs); the stock one is saved in the rescue set |
| `backup`, first 32 MiB (319488) | 32 MiB | All zero | A copy of the stock `boot`, the loader's last fallback; written at the first install, never by an update |
| `backup`, next 64 MiB (385024) | 64 MiB | All zero | The rollback slot: the previous OOS image |
| `backup`, last 16 MiB (516096) | 16 MiB | All zero | `/oos`, an ext2 file system that OOS makes at its first start: settings, saved setups, OOS's own calibration, SSH keys, the update state |
| `cache` to `frp` (548864 to 5046336) | about 2.1 GiB | Android's cache, system and small partitions | Never writes them |
| `rigol` (5047360) | 500 MiB | Rigol's apps, FPGA images, and the calibration and licences in `/rigol/data` | Reads the calibration, never writes |
| `userdata` (6299648) | the rest, about 26.8 GiB of a 32 GB card | Android's data | Never writes it |
| FPGA flash, on the board, not on the card | | The stock FPGA image | Starts it and checks its version, never writes |

![Figure 146](figures/flow/mn_5_16_card_map.png)

*Figure 146. What OOS and the stock system each own on the SD card (Section 5.16). OOS writes the first four bytes of `boot`, its switch, and owns `recovery` and the three parts of `backup`: the copy of the stock `boot` (32 MiB), the rollback slot (64 MiB) and `/oos` (16 MiB). It reads the calibration in `/rigol/data` and starts the stock image in the FPGA's flash, and writes neither; the loader and its tables, `resource`, `kernel`, the Android partitions and `userdata` stay as they were. The rescue set on the install stick keeps the stock `recovery` and `boot` as whole partitions, the first 36 MiB of the card and the calibration. Script: `scripts_archive/flow_card.py`.*

The stick install saves what it is about to change before it writes anything. Its folder `OOS-rescue` on the stick
holds a copy of `/rigol/data`, the first 36 MiB of the card (the loader, the vendor storage, `parameter`, `uboot`,
`trust`, `misc` and `resource`), `boot.bin` and `recovery.bin` as whole partitions, the scope's serial number in
`unit.txt` and the hashes in `SHA256SUMS`; without the calibration that is $36 + 32 + 64 = 132$ MiB
(`docs/install-usb.md` §1 and §3). The stock `recovery` survives only there. Losing it costs nothing in daily use: the
stock loader starts `recovery` only when `boot` fails its check, on a reboot flag or on a boot key, and the flag of
Android's `reboot recovery` does not survive the stock system's restart, which goes through the front-panel MCU as a
power cycle (`docs/boot.md`, "How the stock loader chooses"). Whatever the stock system would start in `recovery` no
longer works (`docs/install-usb.md` §3).

**Four bytes at the start of `boot` choose the system at every power-on.** The stock loader, Rockchip's U-Boot
2014.10, checks the magic and the SHA-1 of the image in `boot`; when it refuses that image it tries `recovery`, then
`backup`, and only then falls into Rockusb, where the scope shows up on USB as 2207:330c (`docs/boot.md`, "How the
stock loader chooses" and "Image refusal"). OOS writes `OOSK` over the magic `KRNL` at LBA 122880, so the loader
refuses the stock image on purpose and starts the OOS image in `recovery`, and if it refuses that too, the copy of the
stock `boot` in `backup` (Figure 147). The switch was verified on a unit, and so were the refusal into Rockusb
when `backup` holds no copy and the fact that Android's boot request in `misc` plays no part at power-on; the start of
the stock copy after a refused OOS image follows from the loader's order and is still on the project's list of checks
on a unit (`docs/install-usb.md` §6, item 5). In the default one-shot mode the first program of the OOS image writes
`KRNL` back, with an independent shell fallback when the updater fails, so the next power-on starts the stock system.
In persist mode the start-up watcher sets `OOSK` again after each confirmed start, and a start that is never confirmed
leaves `KRNL`, which builds a boot counter with one try out of a loader that has none (`docs/update.md`, "Boot mode").
The one failure that leaves neither system reachable is an OOS kernel that the loader accepts but that hangs before
the first program of its image: every power-on then starts it again, and the card has to come out of the scope
(`docs/install-usb.md`, the table at the top). This is why the stick install goes ahead on its own only on a model
whose hardware variant has already run OOS (§4).

![Figure 147](figures/flow/mn_5_16_power_on.png)

*Figure 147. How a power-on chooses between the two systems (Section 5.16). The stock loader checks the magic and the SHA-1 of `boot`: with `KRNL` the stock system starts; with `OOSK`, the four bytes that OOS writes, it refuses `boot` and tries `recovery`, where the OOS image starts if the loader accepts it, and the copy of the stock `boot` in `backup` if it does not (a refusal there as well ends in Rockusb, not drawn). In one-shot mode the first program of OOS writes `KRNL` back; in persist mode the start-up watcher sets `OOSK` again after each confirmed start. The switch and the refusal into Rockusb were verified on a unit; the start of the stock copy after a refusal is still on the project's list of checks. Script: `scripts_archive/flow_card.py`.*

**A Rigol firmware update runs inside the stock system, and none has yet been run over an installed OOS.** Rigol's own
`.GEL` is a gzip tar as well. The stock system's `/rigol/shell/do_update.sh` unpacks it to `/mnt/tmp` and starts its
`shell/do_extract.sh`, which installs the apps `Webcontrol.apk`, `Launcher.apk` and `Sparrow.apk` with Android's
package manager (`pm install -r`), logs to `/data/logs/tools_log/gel_update_logs.txt`, and restores the previous apps
when a step fails (hacking thread msg5311558 and msg5311612, zelea2, 1 February 2024, from a run by hand as root that
failed at `pm install`). The other steps of a stock update write the FPGA flash and files under `/rigol`, the steps
that OOS's own `.GEL` leaves out (`docs/install-usb.md` §2). The maintainer expects the update to work with OOS
installed, since it needs neither the stock `recovery` nor anything else that OOS changed, and expects the outcome to
depend on what it rewrites (discussion #588, 26 November; not tried on a unit). If it rewrites `boot`, the stock
system is selected and the OOS image stays in `recovery`, but the stick install then stops with "`backup` holds
something else than a stock copy: nothing written", because it compares the copy in `backup` with the current `boot`.
Issue #611 proposes to replace an older stock copy with the current one, which also keeps the loader's last fallback
in step with the `kernel` that the update brings (read from the code, not seen on a unit). If it rewrites `recovery`,
the OOS image is gone and OOS's `.GEL` puts it back, while `/oos` keeps the settings. If it brings a new FPGA image,
OOS's start-up stops at "FPGA image" without writing to the FPGA, and the screen comes up without traces until OOS
supports that image. `/rigol/data` stays where it is in every case.

**A release carries one build in three envelopes.** Release v0.2.3 (27 November) ships `DHO800_DHO900_OOS_Install.GEL`
(30,844,673 bytes) for the first install from a stick, `oos-0.2.3.img` (47,009,792 bytes) for a second card, and
`oos-0.2.3.oosupd` (47,010,137 bytes) for updates of a running OOS, with one line for each in `SHA256SUMS`; the
release's other files are the sources of its open-source parts (release page; wiki "Installation"). The `.oosupd` is
the `.img` behind a signed header of text lines, 345 bytes in v0.2.3: the format, the target, the build, the kernel,
the image's size and SHA-256, the key and an Ed25519 signature over every byte above it (`docs/update.md`, "Package
`.oosupd`"), together with lines that later builds add, such as `trial kexec` (the documented lines, at the widths of
the documented example, and the signed line `trial kexec` come to exactly 345 bytes;
`scripts_archive/card_sharing_numbers.py`). `boot/build-gel.py` puts the same `.oosupd`, unchanged, as
`oos/oos.oosupd` into a gzip tar beside the script `shell/do_extract.sh` and the static tool `oos/oos-update`. The
stock update takes any gzip tar whose name ends in `.GEL` and contains `DHO800_DHO900`, unpacks it and runs that
script as root; it checks no signature, which is what lets OOS's `.GEL` in. The script copies `/rigol/data` to the
stick and calls `oos-update gel-install` on the package, which does what only a first install needs: the model check,
the rescue set, the copy of the stock `boot` in `backup`, the image in `recovery` and, last, the switch, so that a cut
before the last step leaves a card that starts the stock system as before (`boot/build-gel.py`,
`boot/gel/do_extract.sh`, `docs/install-usb.md` §2; ADR 0011).

A running OOS has no stock update to unpack an envelope, so its updater takes the `.oosupd` itself and does what only
an update between OOS builds needs: it starts the new image by kexec with `recovery` untouched, writes only an image
that came up, and confirms its first start from the card or writes the previous image back (ADR 0012). The stick could
carry every build, since it writes a build newer than the card's, but each round means starting the stock system,
pressing Storage > Upgrade at the scope and starting OOS again, and such an install neither makes nor replaces a
rollback image (wiki "Updates and Going Back"). Where the stock system answers as root over ADB on port 55555, as a
modified stock system and an unmodified DHO802 do (issue #19), `oos-update gel-install` installs the plain `.oosupd`
without any `.GEL`, so the stock update is not the only way in, only the one that needs no network
(`docs/install-usb.md` §1, "Over ADB").

**For our fork, the `.GEL` can be the only release file.** Every route can take it: the stock update as it does today,
and, once the fork's tools unwrap it, the fork's `oos-update install` behind the web page, the shell and the stick,
and the card tool on a computer, which takes the `.img` today (Figure 148). The unwrap has to stay small and strict:
it checks the gzip magic, walks the tar headers, takes exactly one member, named `oos/oos.oosupd`, as a regular file
whose size the tar header gives and which is no larger than the 64 MiB of `recovery` plus a header, skips everything
else unread, and never runs the script or the bundled tool. The package then goes through the checks that exist today,
signature first, so the trust stays with the inner signature and the outer layer adds none. Nothing after the unwrap
changes, because the bytes that reach the card are the same: the kexec handoff, the rollback slot, the trial and
`oos-update status` see the `.oosupd` as they do now. A release is then one `.GEL`, its line in `SHA256SUMS`, the
attestation bundles of the release job, and the source archives that every release carries for its open-source parts.
The name has to end in `.GEL` and contain `DHO800_DHO900` for the stock update, and OOS's script finds its stick by
the stem `DHO800_DHO900_OOS` (`boot/gel/do_extract.sh`), so a version number can follow the stem.

![Figure 148](figures/flow/mn_5_16_one_package.png)

*Figure 148. The `.GEL` as the only release file, as proposed for our fork (Section 5.16). The stock update unpacks it and runs its script as root, which saves the calibration to the stick and makes the first install (model check, rescue set, fallback copy, image, switch). The fork's updater, behind the web page, the shell and the stick, unwraps only the signed package `oos/oos.oosupd`, under a size bound and without running the script, and updates as today (signature first, kexec trial, rollback slot); a card tool on a computer unwraps it the same way to write a second card. Only the image inside reaches the card, so the card's writes do not depend on the envelope (Eq. 69); on the wire the `.GEL` of v0.2.3 is 34 % smaller than its `.oosupd`, 30.8 against 47.0 MB. Script: `scripts_archive/flow_card.py`.*

**The naked `.oosupd` saves neither card writes nor temporary files.** The card sees the same writes whatever the
envelope, because only the image inside reaches it. An update writes the image $k$ times: in the whole-package handoff
the previous image goes to the rollback slot and the new one to `recovery`, so $k = 2$; in the staged handoff,
host-tested only, the candidate goes to the slot first and is read back, then the previous image over it and the
candidate into `recovery`, so $k = 3$ (`docs/update.md`, "Card layout used", "Trial start by kexec" and "Staged
handoff"). With $S_\mathrm{img}$ the size of the image, one update writes

$$
W = k\,S_\mathrm{img} , \tag{69}
$$

which for the 47.0 MB image of v0.2.3 is $W = 2 \times 47.0\ \text{MB} = 94.0\ \text{MB}$ or
$W = 3 \times 47.0\ \text{MB} = 141.0\ \text{MB}$, plus small writes of the state file. A development run of $N = 100$
image updates writes $N W$ = 9.4 to 14.1 GB, that is $N W / C$ = 0.29 to 0.44 of one full write of the stock card,
whose capacity is $C$ = 32 GB (`scripts_archive/card_sharing_numbers.py`). The first install from the stick writes the
first 32 MiB of `backup` and the image once, with no rollback image (`docs/install-usb.md` §2). None of these numbers
depends on the envelope.

Nor does either envelope leave a temporary file on the card: OOS runs from RAM (issue #612), so the web page's upload
of up to 70 MiB and a package copied over SSH to `/tmp` stay in RAM (`docs/update.md`, "Use" and "Web upload limits").
Unwrapping a `.GEL` there holds its body and the inflated package at once, $30.8 + 47.0 = 77.9$ MB at most, of the
same order as the 68 MB initramfs that the whole-package handoff already builds around a 48 MB package
(`docs/update.md`, "Trial start by kexec", step 3). On the stock route the stock update unpacks the `.GEL` to
`/mnt/tmp`, whose medium the documents do not name, once per stick install. On the wire the `.GEL` is the smaller
file, 30,844,673 against 47,010,137 bytes or 34 % less. The ramdisk inside the image is gzip-compressed already, so
the saving comes from the kernel, which the image carries uncompressed for the stock loader (`docs/boot.md`, "Image
format the stock loader accepts in `recovery`"). At a link rate of $R$ = 100 Mbit/s a file of $S$ bytes takes
$t = 8S/R$, which is $t = 8 \times 47.0\ \text{MB} / 100\ \text{Mbit/s} = 3.8\ \text{s}$ for the `.oosupd` and 2.5 s
for the `.GEL`, both short beside the minute that an install takes.

**The `.oosupd` format keeps its real advantages inside the `.GEL`.** They are structural. First, its signed header
comes first: the updater checks the signature over the first 345 bytes before it believes any size or hash, and it
refuses a damaged or foreign file before it reads more (`docs/update.md`, "Package `.oosupd`" and "What it protects
against"). A `.GEL` puts an unsigned gzip and tar in front, so the root process that writes the card must inflate and
parse unauthenticated input first, the kind of code that ADR 0105 keeps to vetted crates (`miniz_oxide` already
inflates in OOS's updater). The strict unwrap bounds this exposure, with one name, one member and a size checked from
the tar header before the inflater writes anything; it does not remove it. Second, the header's SHA-256 names exactly
the bytes that are written to `recovery`, read back, kept in the rollback slot and compared by `oos-update status`, by
`rollback` and by the staged receiver. That needs the `.oosupd` as the inner format, not as the transport, and the
`.GEL` carries it unchanged. Third, every existing tool takes the `.oosupd`: the web page and `curl --data-binary`,
`oos-update verify` and `kexec-check`, `head` for reading the header, and `gel-install` over ADB; with the unwrap
placed in front of `install` and in the card tool, they all stay as they are. The naked file keeps one practical use,
the development loop, in which `boot/build-dev-image.sh` makes the `.oosupd` directly and wrapping it is one step
more. The single file adds no cost on the stock side either. A `.GEL` is a root script for the stock update of any
DHO800/900, which checks nothing, and only checks on a computer stand between a swapped file and that script:
`SHA256SUMS` and, since #904 of 7 December, the build-provenance attestation that the release job signs for every
release file, which `gh attestation verify` or `tools/release-verify.py` holds to the one release workflow
(`docs/update.md`, "Where a release comes from"); that is already so for today's stick install, and OOS's updater
never runs the script and refuses a file whose inner package fails the signature.

As shipped, the signature keeps nobody out, and the project says so. Every build trusts the two keys listed in
`keys/update.pub`: the maintainer's, whose secret half is not published, and the community key, whose secret half the
repository publishes on purpose as `keys/community-signing.key`. Anyone can therefore sign a package that every OOS
scope takes, and the signature stops damaged and mistaken packages, not an attacker (ADR 0012; `docs/update.md`, "What
it protects against" and "Keys"). For that job alone, in our reading, a checksum over the header together with its own
lines (`OOS-UPDATE 1`, `target dho900-recovery`) would do. What the signature adds is a switch that the owner holds.
Whoever adds the public half of a key of their own (`oos-update keygen`) to `keys/update.pub`, removes the community
line and any other line they do not want, and installs that build gets a scope that takes only the packages they
trust, in either envelope. That matters because the web page's `POST /update` asks for no password: only the network
list `net.allow`, which answers 403 to any other address, and the trusted key stand between the network and the card,
while the root shell over SSH takes the password or a trusted key (`docs/update.md`, "Keys" and "Web upload limits").
One signed format for both cases means that a move to an own key, or to a key of the release builds, needs no other
package or code path, and signing costs a developer nothing, since `boot/build-dev-image.sh` signs with the community
key when there is no own key. On a shared laboratory network an own key is the setting that keeps other people's
images off the scope; the price is that a lost key needs an image installed by hand, with `card-install.py` on a
computer or `dd` over an authenticated SSH session (`docs/update.md`, "Keys"); the stick install from the stock
system, with a `.GEL` whose tool trusts a new key, should serve as well (our reading of `docs/install-usb.md` §1
and §2, not tried). A package carries one signature, so a build signed with an own key alone is refused over the
network by a scope that still runs upstream OOS, whose builds trust only the two keys above. The first step onto such
a fork goes either through the stick install, because `gel-install` checks the signature with the keys compiled into
the tool that the `.GEL` carries, which `boot/build-gel.py` takes from the same tree (`docs/update.md`, "Keys"), or
through one bridge build signed with the community key whose list already holds the own key.

**Since 7 December the scope also checks where a release comes from.** The release job signs a statement with a
release key of the maintainer, whose public half is `keys/release.pub` and whose secret half exists only in the GitHub
environment of the release job, and adds it to the package header as three signed lines: `release` with the tag,
`attestation` with the SHA-256 of the Sigstore bundle that attests the image, and `rsig`. The package is still signed
with the community key, so older scopes install it and ignore the lines (#917; ADR 0106, proposed; `docs/update.md`,
"Release statement"). `oos-update install`, `verify` and the web page name a package whose statement checks a release
of dekajoule/oos, say of a package without one that it is not a release and should be installed only by someone who
knows who built it, and report a statement by a release key the build does not know as not checked; a false statement
is always refused, by `gel-install` too. `update.releases_only = on` in `/oos/system.conf`, off by default and set
only by hand in a root shell, takes only checked releases, and `oos-update install --any-build` overrides it. That
gives an owner a second way to keep other people's packages off the scope, without an own key or build. It is
host-tested only, and the next tag will be the first release with a statement. For our fork, every package reads as
not a release of dekajoule/oos on an upstream scope and is refused there once the switch is on. A fork can carry a
release key of its own in its `keys/release.pub`; upstream scopes report its statements as not checked. Upstream's
`.GEL` keeps the package from before the statement, because the release job re-packs only the `.oosupd`
(`docs/update.md`, "Release statement", step 2), so a fork that releases only a `.GEL` has to build it after the
statement is added, or the package it unwraps reads as not a release.

**A Rigol firmware `.GEL` cannot run inside OOS, so the fork should recognise it and hand it over.** Its script is
written for the running stock system: it stops Rigol's services and installs apps with Android's package manager
(hacking thread msg5311558), and neither Android nor its package manager runs under OOS (Figure 149). Run under
OOS, some of its steps would fail while others, such as writing the FPGA flash or the files under `/rigol`, might
succeed and leave the stock firmware half updated, and OOS would have written the two stock parts that it otherwise
never writes. An OOS that ran `.GEL` scripts would also run any root script from any file of the right name, because
the format carries no signature. The fork can instead recognise the file, a gzip tar with `shell/do_extract.sh` and
`app/*.apk` but without `oos/oos.oosupd`, refuse to run it, and answer with the way to install it: select the stock
system for the next power-on, leave the file on the stick, and say that Storage > Upgrade installs it there
(Figure 150, third row). On the web page this works only for a Rigol `.GEL` within the 70 MiB that the page
takes; a larger one is answered with 413 before its body is read (`docs/update.md`, "Web upload limits"),
so the stick and the shell are its routes.

![Figure 149](figures/flow/mn_5_16_stock_gel_in_oos.png)

*Figure 149. Running a Rigol firmware `.GEL` inside OOS, rejected (Section 5.16). Rigol's script installs its apps with Android's package manager, which does not run under OOS, and its other steps write the FPGA flash and files under `/rigol`, which OOS never writes; run under OOS, it could stop halfway and leave the stock firmware half updated. The fork recognises such a file instead and hands it to the stock system (Figure 150). Script: `scripts_archive/flow_card.py`.*

**Going back to stock needs nothing on most days, and going back for good can move into OOS.** Three ways back cover
what an owner can mean (Figure 150). Starting the stock system exists: one-shot mode starts it at the power-on
after every OOS start, System > Back to stock says so, and persist mode needs System > Boot mode > One-shot first; OOS
stays in `recovery` and does nothing there (wiki "Updates and Going Back", "Going back to stock"). Going back for good
means writing the stock `recovery` back from `OOS-rescue/recovery.bin`, which today only
`boot/card-install.py restore` does, on a computer with the card in a reader, so that after a stick install the scope
has to be opened (`docs/install-usb.md` §5). Issue #612 proposes `oos-update uninstall OOS-rescue` instead: a dry run
without `--execute`; checks of `SHA256SUMS`, of `unit.txt` against this scope, of `recovery.bin` as a stock image
(`KRNL`) and of the partition table; then `KRNL` in `boot`, read back, and `recovery.bin` in `recovery`, read back,
with `backup` left as it is, because the stock system does not use it and `/oos` is mounted there while OOS runs. It
would start from OOS over SSH with the rescue set on a stick, from the stock system with an `oos-uninstall.txt` beside
the `.GEL`, or over ADB. Our fork can take this over together with the option that the issue leaves for later,
clearing `backup` once `/oos` is unmounted, which OOS can do because it runs from RAM. With `KRNL`, the saved
`recovery` and a zeroed `backup`, every region that OOS wrote is again what it was before the install. The third way,
a Rigol firmware update, belongs to the stock system; the fork's part is to hand over to it, as above.

![Figure 150](figures/flow/mn_5_16_ways_back.png)

*Figure 150. The ways back to the stock system, as proposed for our fork (Section 5.16). Starting the stock system once exists today: one-shot mode starts it after every OOS start, and persist mode needs System > Boot mode > One-shot first. Removing OOS for good writes the stock `recovery` back from the rescue set after a warning and, optionally, clears `backup` (the stock copy, the rollback slot and `/oos`); today this needs the card in a reader, and issue #612 proposes it as `oos-update uninstall`. A Rigol firmware `.GEL` that OOS recognises is installed by the stock system's Storage > Upgrade after OOS has selected the stock system; what the update does to OOS afterwards has not been tried. Script: `scripts_archive/flow_card.py`.*

The warning before the removal can name exactly what goes, since the card map is known: "OOS will be removed from this
card. The OOS image, its rollback image and `/oos`, with OOS's settings, saved setups, its own calibration and its SSH
keys, will be gone. The stock system, its calibration in `/rigol/data` and the FPGA flash stay as they are. To install
OOS again, give its `.GEL` to the stock system's Storage > Upgrade."

The removal needs the rescue set, which today lives on the stick or a computer, but a copy on the card is possible.
The card is large, 32 GB on the documented unit, but almost all of it belongs to the stock system. OOS keeps to
`recovery` and the 112 MiB of `backup`, whose three parts are taken, and `recovery.bin`, a copy of the whole 64 MiB
partition, is four times the 16 MiB of `/oos`. The stock `/data` (`userdata`), on the other hand, holds about 1.4 GB
of its 26.8 GiB on a stock card (`docs/sdcard-backup.md`, "A smaller second card"; `docs/boot.md`, "Card layout"), and
the stick install already runs as root inside the stock system that owns it. The fork's install script could therefore
leave a second copy of the rescue set in a folder of `/data`, as the ADB route already does with
`/data/local/tmp/OOS-rescue`, 132 MiB (`docs/install-usb.md` §1, "Over ADB"). The removal would read it there: from
the stock system directly, and from OOS through a read-only mount of `userdata`, just as OOS mounts the stock `rigol`
partition at every start and only reads it (`docs/boot.md`, rcS step 5, `oos-mount-rigol`), so that OOS still writes
nothing of the stock system's. That `userdata` is not encrypted as a whole partition follows from
`tools/sdcard-clone.sh fit`, which checks and shrinks it on a computer as an ordinary ext4 file system
(`docs/sdcard-backup.md`).

Such a copy has three limits. It shares the card's fate, so the copy on the stick or a computer stays the one to keep.
A reset of the stock system that wipes `/data` would take it along; whether Rigol's reset does so is not documented.
And it adds a folder of the stock system's `/data` to what the install writes, which `docs/install-usb.md` §2 keeps to
four bytes of `boot`, `recovery` and the first 32 MiB of `backup` today. A compressed copy in `/oos` is the other way:
the stock image inside `recovery.bin` is `KRNL`, a 32-bit length and the gzip ramdisk, and that length, which has not
been read, decides whether the copy fits beside the rest of `/oos`.

**The sizes on the card are Rigol's partition table, which OOS keeps by choice.** The 64 MiB of `recovery` and the
112 MiB of `backup` are partitions of the stock table, not limits of the card. OOS stays inside them because it never
writes the table: the table stays as it is, no update changes it, and every OOS tool that writes the card first checks
the table's entries for `parm`, `misc`, `boot`, `recovery` and `backup` (`docs/boot.md`, "Consequences for OOS";
`docs/update.md`, "Not covered"; issues #288 and #324). The developer assumes, without a test on hardware, that U-Boot
checks a CRC over the first 942 bytes of the table's copy and drops into Rockusb when the table has changed
(`docs/boot.md`). Growing `recovery` or `backup` would shift every partition behind it, among them `system`, `rigol`
with the calibration and `userdata`, so it would move the stock system's data, the opposite of what the coexistence is
for. Room taken from the end of the card moves nothing. `userdata` runs to the end and holds about 1.4 GB, the
project's `tools/sdcard-clone.sh fit` already shrinks its ext4 file system on a computer for smaller cards
(`docs/sdcard-backup.md`), and a new partition behind it would leave every entry that OOS checks unchanged. That still
rewrites the table, all its copies and the CRC if the loader checks one; it belongs on a computer, after a backup of
the whole card, and should be tried once on a spare card.

For a larger OOS image, `recovery` is not the only bound. The stock loader places the kernel at 0x00280000 in a window
that ends at 0x00200000 + 0x3800000 = 0x3A00000, which leaves at most 0x3A00000 − 0x280000 = 0x3780000 bytes,
55.5 MiB, for the kernel, and it takes the ramdisk and the device tree only when together they stay below
0x3000000 bytes, 48 MiB (`docs/boot.md`, "Image format the stock loader accepts in `recovery`"); OOS never replaces
the loader (`docs/update.md`, "Not covered"). The rollback slot holds 64 MiB as well, the web page takes at most
70 MiB per upload, and the staged kexec handoff refuses payloads above 90 MiB, a guard set by the watchdog's margin
(`docs/update.md`, "Web upload limits" and "Kexec payload and watchdog margin"). The v0.2.3 image fills 70 % of
`recovery`, 47.0 of 67.1 MB, which leaves 19.2 MiB (`scripts_archive/card_sharing_numbers.py`). Past the loader's
windows the usual way out is a small first stage that the loader takes and that mounts a larger root file system from
the card after the start, for instance from a partition at the end of the card.

The choices this leaves open for our fork are whether the updater keeps taking the naked `.oosupd` beside the `.GEL`,
for the development loop, the ADB route and upstream packages; whether the install leaves a second copy of the rescue
set in the stock `/data`; whether the removal also clears `backup`; whether the fork takes room at the end of the card
by shrinking `userdata`; whether it signs release statements with a release key of its own; whether the removal is
offered on the screen or only in the shell, and whether a `.GEL` route for it should exist at all, the two questions
that issue #612 leaves open; and the stem of the release file's name.

## 6. What the forum says

The forum shows who is working on the FPGA and what they intend, which the code does not. Links have the form
`.../msgN/#msgN` on the base
`https://www.eevblog.com/forum/testgear/oos-an-open-operating-system-for-the-rigol-scopes/`. The posts were read
through a summarising fetch tool, so the content below is paraphrased. Check a post on the page before quoting it.

### 6.1 The OOS thread

**Who is who.** The thread starter and maintainer is dj2280, i.e. Julian Decker of dekajoule/oos. Their GitHub
account appears as `deckerjulian` up to 15 November and as `dekajoule` afterwards. The DHO804 fork with the FPGA
register analysis belongs to **fumingcaps**. They submitted it as PR #7, which on GitHub is filed by `ichnograph`.
They announced on 17 November that they would stop contributing to main and continue in their own fork, the same
day the yottabyte hard fork is dated (msg6406915). Their stated reasons were ADRs changed without discussion, direct
commits on main, and three rebases of one PR in a day. The maintainer answered with a protected main, PR-only
changes and the proposed ADR 0030 on black-box reimplementation (msg6406955). A third fork, "OOS Plus" by W4R, adds
measurements, PSRR and impedance modes for the Bode sweep, and a desktop application.

**FPGA.** Apart from the maintainer's own test images, loaded over JTAG and reported on 25 November (msg6412633;
Section 6.3), no post reports a custom bitstream, a decoded or modified stock bitstream, bitstream encryption, Project
X-Ray, or pinout extraction. The only other JTAG mention is a plan to check for "JTAG pads".
- fumingcaps's "interoperability analysis" (msg6404027, 13 November) reports these findings:
  - ADC lane alignment works only through IDELAY taps; the bit-slip register has no effect.
  - Hardware peak detect takes min/max over $2N$ samples across all eight cores (Figure 151).
  - Hardware averaging appears to be a read-modify-write in DDR3, which they say is not yet verified (Figure 152).
  - The PL-side DDR3 runs at 600 MHz with timings for 533 MHz.
- fumingcaps's long-term plan is an open Zynq design (Figure 153) that speaks OOS's register and DMA interface. They say the stock
  image is nearly full, so new FPGA features need a replacement image. The design would use the two Cortex-A9 cores,
  which today run only the SPI boot monitor, and possibly two unpopulated DDR3 footprints. They call it a large
  project with a good chance it never gets done, and offered to share register-level notes.
- On 17 November they said they would work on "FPGA firmware" in their fork (msg6406915).
- The maintainer's 0.1.15 announcement (msg6410127, 20 November) calls "an FPGA image of our own" a "longer road",
  with no owner or timeline.
- The same announcement reports that the FPGA-side memory is 512 MiB, of which the stock software uses only the
  lower half. OOS 0.1.15 can use the upper half after a memory probe, which would double the hardware segment
  count. fumingcaps showed on a DHO804 that this upper half is a mirror (msg6410313, 22 November; Figure 154):
  - every segment recorded above 256 MiB reads back with the same minimum, maximum and mean as the segment 256 MiB
    below it: 79 of 80 at 1 M points, 5 of 5 at 10 M, 3 of 3 at 25 M;
  - none of 7140 unrelated segment pairs match;
  - their explanation is taken from the FPGA image itself: its memory interface has 22 address and control pins,
    i.e. 14 row bits and 256 MiB, so the FPGA addresses only half of the fitted 512 MiB chip.

  The maintainer accepted the argument (msg6410393) and removed the upper half again on 2026-11-22 (#533, "the memory
  above 256 MiB is not used again"). fumingcaps also pointed to two further DDR3 chips on the larger models that no
  firmware uses, and the maintainer confirmed them as a memory apart from the acquisition chip (msg6410393). They are
  the DHO900's: a DHO800 has two empty sites there, wired to the Zynq's processing system and its built-in DDR
  controller, and a DHO914 carries three DDR3L chips (Section 6.2). The stock boot loader sets that interface up as
  32-bit DDR3-1066 with 14 row bits, i.e. 512 MiB, and the stock image does not use it (dekajoule
  `docs/protocols/fpga-image.md`, short answer item 2 and section 3.4). These are the 512 MiB that the maintainer's
  own test image wrote at 2.5 GB/s (Section 6.3). That rate fits the 32-bit bus, whose peak is
  $2 \times 533.3\ \text{MHz} \times 4\ \text{B} = 4.27$ GB/s, and exceeds the
  $2 \times 600\ \text{MHz} \times 2\ \text{B} = 2.4$ GB/s of the ×16 acquisition chip at the stock image's clock. The
  chips reported are 4 Gbit parts, so the pair holds 1 GiB, within the 1 GB that the processing system's controller
  addresses (DS190 v1.11.1, p. 8); whether an own boot image can reach more than the stock 512 MiB has not been tried.
  On 7 December fumingcaps reported that DDR3 chips soldered into a DHO800's empty sites work: one of the two reads
  and writes data so far, and the other needs another reflow. The part is the one Rigol fits in the DHO900 (LCSC
  C5184009); the stock system leaves the chips unused, and they are to become useful with an own image (OOS thread
  msg6420737).

![Figure 151](figures/flow/mn_6_1_a.png)

*Figure 151. The stock hardware peak detect as fumingcaps's interoperability analysis reports it: minimum and maximum over $2N$ samples across all eight ADC cores, into the record that OOS reads (Section 6.1). It exists in the stock image. Script: `scripts_archive/flow_main_b.py`.*

![Figure 152](figures/flow/mn_6_1_b.png)

*Figure 152. The stock hardware averaging, which fumingcaps's analysis reads as a read-modify-write in the DDR3, not yet verified (Section 6.1). Its hardware test (`01-hw-averaging.md`) is among the items to watch in Section 8. Script: `scripts_archive/flow_main_b.py`.*

![Figure 153](figures/flow/mn_6_1_d.png)

*Figure 153. fumingcaps's long-term plan: an open Zynq design that replaces the stock image, which they say is nearly full, speaks OOS's register and DMA interface and uses the two Cortex-A9 cores that today run only the SPI boot monitor, and possibly the two unpopulated DDR3 footprints. They call it a large project with a good chance it never gets done, and on 23 November they parked the new firmware until the acquisition pipeline is optimised (Sections 6.1 and 6.3). Script: `scripts_archive/flow_main_b.py`.*

![Figure 154](figures/flow/mn_6_1_e.png)

*Figure 154. OOS 0.1.15's use of the upper 256 MiB, rejected: on a DHO804 every segment recorded above 256 MiB read back like the one 256 MiB below it (79 of 80 at 1 M points, 5 of 5 at 10 M, 3 of 3 at 25 M, none of 7140 unrelated pairs), because the stock image's memory interface has 22 address and control pins, i.e. 14 row bits and 256 MiB. The maintainer removed the upper half again on 2026-11-22 (Section 6.1). Script: `scripts_archive/flow_main_b.py`.*

**PCIe link.** fumingcaps describes the link as a single lane at Gen 1 (msg6409419, 20 November) and gives no
bandwidth figure. This conflicts with the stock device tree (four lanes configured, two trained) and with the yottabyte
`docs/hardware/fpga.md`, which states ×2 and says the read rate is the same at 2.5 and 5 GT/s. The measured
280–340 MB/s also exceeds what Gen 1 ×1 can carry: 2.5 GT/s with 8b/10b coding is 250 MB/s raw. So the measurement
rules out Gen 1 ×1. Section 5.1 uses the measured rate in any case.

**Bode.** The thread discusses the Bode plot only at the level of features. emoned and GeorgeM2 asked for a
free-running sweep with an external generator, which arrived in 0.1.9. nctnico objected (msg6403325) that a Bode
measurement needs the generator to dwell at each frequency, so that the scope can correlate, adjust the vertical
scale for dynamic range and reject out-of-band content. That is the point of Section 3.3. The maintainer agreed,
and 0.1.11 added stepped control of a USBTMC generator (Figure 155). emoned confirmed it works with a UNI-T UTG900. The open
requests (issues #50–#53, #387) concern entry, cursor, scale and CSV export. Nobody asks how gain and phase are
estimated, nobody raises integration time or dynamic range, and lock-in, I/Q, DDC and demodulation are never
mentioned.

![Figure 155](figures/flow/mn_3_1_b.png)

*Figure 155. The OOS Bode plot with an external generator stepped over USBTMC, added in 0.1.11 after nctnico's objection to the free sweep and confirmed with a UNI-T UTG900 (Section 6.1). The note does not describe the analysis in this mode, so the figure shows it only as the Bode analysis in OOS. Script: `scripts_archive/flow_main_a.py`.*

**Raw data.** SCPI `:WAV:MODE RAW` reads every sample, and W4R added paging with `:WAVeform:STARt/STOP`. No SCPI
download rate for raw records is reported. The only network figure is SSH at about 11.7 MB/s out of the scope over
its 100 Mbit Ethernet. Above 1 Mpts the live data path delivers min/max pairs. OOS reads the screen window raw about
once a second for mean and RMS, at a cost of about 5 % of the records (msg6405699; Figure 156). That raw read happens
only when a measurement on the screen wants it, so after a STOP with no measurement shown, `:WAV:MODE RAW` answers the
screen's min/max pairs instead of raw samples (issue #563; Section 2.3, item 8).

![Figure 156](figures/flow/mn_6_1_g.png)

*Figure 156. The raw-data paths in OOS: the live display gets min/max pairs above 1 Mpts, OOS reads the screen window raw about once a second for mean and RMS at a cost of about 5 % of the records, and SCPI `:WAV:MODE RAW` reads every sample, with paging added by W4R. No SCPI download rate for raw records is reported; the only network figure is 11.7 MB/s over SSH (Section 6.1). Script: `scripts_archive/flow_main_b.py`.*

**The logic analyser and the sample rate.** ebastler asked where the bottleneck lies that halves a DHO900's analog
sample rate when the logic analyser is on. fumingcaps answered that the FPGA image is the most likely place, since it
also carries the logic analyser's code in a limited number of logic blocks, so that the halving would be a trade-off
there, and that an own image takes up the normal acquisition first and the generator and the logic analyser later (OOS
thread msg6420767 to msg6420847, 7 December). rdtsc added that the data sheet's footnote on the digital channels' skew
gives their sample rate as 625 MSa/s, a period of 1.6 ns, while one analog channel samples at up to 1.25 GSa/s
(msg6421241; DHO900 data sheet DSA37101-1110, 2023-07, p. 23, note [6]). ebastler then pointed out what the data sheet
does not say: with the digital channels on, the total analog sample rate also drops from 1.25 GSa/s to 625 MSa/s, so
that with three or four analog channels a channel gets $625\ \text{MSa/s}/4 = 156$ MSa/s, as Howard Long reported
three years earlier (msg6421509, citing msg5119131 and msg5120976 of the DHO800 teardown thread). rdtsc suggested
sending the digital channels as changes only, which would cut their bandwidth for all but the busiest captures
(msg6421617), and W4R wrote that he is about to look at the logic analyser in his own fork (msg6421463).

### 6.2 The hacking thread and the related threads

The hacking thread has 184 pages, too many to read in full. About 28 pages were read: those that searches pointed
to, plus their neighbours. The DHO914S and DHO804 Bode threads were also read in full, and parts of the teardown and
HDO1000/4000 threads. Attachments (flash dumps, boot logs, diagrams) were not opened, apart from the generator-board
diagram of Section 5.11, so a post about JTAG or bitstream decoding may exist unseen. Links have the form
`.../msg<number>/#msg<number>` on the thread named.

**In short: nobody has written, loaded or decoded their own bitstream for the DHO800/900 Zynq.** The work done is
on the boot chain and the flash. The proposals for own gateware all come from the OOS thread (Section 6.1).

**What has been done on hardware or on files:**

- **Parts and architecture.** The teardown thread identified the parts of a DHO800 in July 2023: the XC7Z015, one
  4 Gbit DDR3L with two empty DRAM sites, which the poster guessed were for the DHO900, and the RT8847IQ, the same
  ADC as in the DHO1000/4000 (Azusa, teardown thread msg4965292 and msg4965307). On the DHO900 the sites are filled:
  a DHO914 carries three DDR3L chips, all K4B4G1646E (hacking thread msg5332838, February 2024), and a DHO814
  rebuilt as a DHO924 received three K4B4G1646E among its added parts (msg5413268, March 2024). EEVblog's HDO4000
  teardown photo shows two chips marked RT8847IQ on that board
  ([DSC05853](https://www.flickr.com/photos/eevblog/52393925309/)), and the MHO98 teardown thread counts one ADC in the
  DHO1000 and two in the DHO4000 (TurboTom, msg6045513). The PCIe link to the RK3399 was recognised in September 2023 (tom66, msg5046658). AceyTech
  reports that two of the four lanes are used, and that a console UART next to the FPGA prints the boot messages of
  its first-stage loader (FSBL) (hacking thread msg5481889, 3 May 2024).
- **FSBL boot log.** EEVblog's Dave posted the FPGA's UART boot log (teardown thread msg5045203, 5 September 2023; Figure 157).
  It shows a Xilinx FSBL of release 2020.2, booting from QSPI, loading the bitstream through PCAP and starting an
  application in on-chip memory. That application then receives a boot command for 0x400000 and resets. The log
  shows no encryption or authentication lines.
- **One FPGA file for all models.** The update archive holds `BOOT.bin` and `BOOT_SelfTest.bin`, both 3,631,368 bytes
  (AndyBig, msg5321303). The DHO800 and DHO900 use the identical FPGA file (ebastler, msg5321435). gabiz_ro decoded
  the partitions: FSBL, the bitstream `SPU_H12S1.bit` (offset 0x11740, length 0x3591A0) and the application
  `update.elf`, loaded at 0xFFFF0000 (msg5334725 and msg5335379).
- **The newest stock firmware keeps the FPGA image.** Firmware 00.01.05.00.03, with release notes dated 9 October
  2026, is offered only on Rigol North America's DHO800 and DHO900 pages, in a package still named
  `DHO800_DHO900_Firmware_Update_v1.05.zip` and repacked on 24 November; the European pages still list
  00.01.05.00.02. rdtsc compared the two update packages: 64 of their 66 files are byte-identical, and only
  `app/Sparrow.apk` and `app/Webcontrol.apk` changed, so the FPGA image and the drivers are those of 00.01.05.00.02
  (OOS thread msg6414243, 27 November 2026). The release notes list four fixes of the application, and the option
  unlocks still work on it (msg6414305 and msg6414527).
- **Flash dumps with an external reader.** gabiz_ro dumped a DHO804's QSPI flash and mapped it: 0x000000 an image that
  differs between units, 0x400000 `BOOT.bin`, 0x800000 `BOOT_SelfTest.bin` (msg5332337, msg5332511, msg5332712).
  Dumps of a DHO914 and a DHO814S agree.
- **The SPI boot monitor.** zelea2 decoded its protocol: `\rPROG\r` and `\rBOOT\r`, each with an address. The flash
  hangs off the Zynq and cannot be read back through the monitor. zelea2 also released a replacement for Rigol's
  `spi2*` tools (msg5335106 and msg5336132; [zelea2/rigol_vendor_bin](https://github.com/zelea2/rigol_vendor_bin)).
  Rigol's `spi2flash` refuses addresses below 0x400000. Writing `BOOT.bin` to 0x800000 once crashed and rebooted the
  system (Randy222, msg5332709).
- **The I/O banks.** aXit matched the Zynq's banks against the board layout (msg5480500, 2 May 2024):
  - bank 13 holds the DDR3L, so the memory controller is in the fabric;
  - bank 35 appears to be the ADC interface;
  - bank 34 probably carries the logic-analyser inputs and control signals;
  - transceiver bank 112 carries PCIe;
  - the DHO800's unpopulated memory sites belong to the processing system, which therefore has no DDR memory on
    that model.
  
  No pin-level map or I/O standards have been extracted.
- **Foreign images flashed.** norbert.kiszka wrote DHO1000/4000 images, which are built for an Artix-7, to the Zynq's
  boot slot and reported "works the same", with spikes and only partial self-calibration (msg5389763, msg5390288,
  msg5390360, March 2024). Others objected that an Artix bitstream cannot configure a Zynq and that a pin turned into
  an output could damage the board (AndyBig, msg5390312 and msg5390378). An Artix bitstream lacks the Zynq boot
  header, and its IDCODE would be refused (Figure 158). Most likely the boot fell back to another slot and the Artix design never
  ran.
- **The generator board traced.** Aleksandr traced a DHO914S generator board into a circuit diagram, with the parts
  taken off and measured (msg5642995, 15 September 2024), and posted a corrected second version (msg5654749,
  25 September 2024). Section 5.11 reads it. It came during Mechatrommer's work on a generator module for a DHO804,
  which worked but kept 5–10 mVpp of noise and crosstalk; Mechatrommer suspects the module's inexpensive switching
  regulators (msg5635515, 9 September 2024).
- **The front end.** Each channel has a Rigol RT1642IQ, the same chip as in the DHO1000/4000 (Azusa, teardown thread
  msg4965310, 17 July 2023), and the two-channel models carry three of them (norbert.kiszka, msg6151145). Nobody has
  traced the DHO800/900's input network; Performa01 called it a single attenuator stage without showing it (DHO804 Test
  and Compare thread msg5073454). The one board-level tracing is the HDO4000's, from photos, by Kleinstein ("Hacking
  the HDO1k/HDO4k" thread msg4574608, msg4574743 and msg4574962, 11 December 2022):
  - The 1 MΩ path is a split path. An AC-coupled branch with trimmed correction networks feeds one chip input, a
    681 kΩ/316 kΩ divider feeds a separate DC input, and a 750 kΩ divider (about 1:4) with further small dividers feeds
    at least three DC-coupled inputs. A PhotoMOS switch bridges the AC coupling capacitor.
  - The 50 Ω path uses Pi attenuators (294/17.8/294 Ω, then 294/17.8/294 or 56.2/383/56.2 Ω) on two more chip inputs,
    chosen by relays.
  - The chip itself selects among these inputs. The coarse gain steps lie outside it, with no JFET stage and no
    external bandwidth filter, so band limiting happens inside the chip.

  The chip's control interface is better known than its circuit. norbert.kiszka rewrote the stock driver of its SPI
  bus (msg5755175, 20 December 2024) and lists its selectable filters as full, 400, 125, 100 and 70 MHz, with LC
  filters between it and the ADC setting the full bandwidth (msg6016731). OOS documents the protocol and the stage
  codes per V/div from the factory calibration (`docs/protocols/afe-spi.md`, `afe-settings.md`): the input path is
  0 from 0.5 to 10 mV/div, 1 at 100 mV/div, 2 at 1 V/div and 3 at 10 V/div. Its example rows do not give the exact
  switch points, which every unit's `cal_vertical.hex` holds.

  OOS drives the bus with its own code, `hal/src/dho/afe.rs`, described in `docs/protocols/afe-spi.md`,
  `afe-settings.md` and `cold-boot.md` (the same at commits 81158008 and 30b668a9, 25 and 28 November). It bit-bangs
  SPI mode 0 at about 100 kHz on seven RK3399 GPIOs, the pins of the SPI2 controller, with one chip select per
  channel. A write is 24 bits, an 8-bit register address followed by a 16-bit value. Only register 0 answers a read,
  with comparator and efuse bits, so OOS keeps a shadow copy of every register and always writes whole words. The init
  of a chip writes a 24-word table to registers 0x20 to 0x37, switches the chip's offset DAC on at mid-code (r27 bits
  15 and 7, r28 = 0x8000), reads six factory trim words bit by bit from the chip's efuse and writes them to registers
  0x2f to 0x34. The cold boot runs this init on all four chips and later their "Hz enable" (`cold-boot.md` section 4,
  steps 3 and 20). Everything else comes with the configuration of an enabled channel (`afe-settings.md` 3.1 and 5.1):
  the filter, the stage codes of the calibration record for the V/div, the outputs, the gear line, the zero and
  bandwidth trims and the offset DAC code. `oos-fpgad run` and `oos-ui --hw` configure the chips only with `--afe`,
  which the normal start-up passes (`boot/build-dev-image.sh`); without it, and on a channel that is switched off, a
  chip keeps whatever it was last given.

  A chip that is not initialised can therefore be in one of two states. Before any write it holds its power-on values,
  which are unknown, since its registers cannot be read back. After the init and the Hz enable but without a
  configuration, its shadows are known (`afe-settings.md` 1.1): the mode bits are those of input paths 1 to 3, but r20
  carries none of the codes that select one of them; the stage codes resemble the 100 mV/div row; the filter field
  holds (3, 3, 57), almost as open as OFF; no zero or bandwidth trims are applied; and OOS has not yet driven the gear
  line. In neither state is the gain from the BNC to the ADC known, and most likely it is low. A lower noise reading
  in such a state can therefore simply be a lower gain, whether it is read in codes or in volts converted with a V/div
  the chip is not set to. Only the noise referred to the input compares, that is the noise divided by the gain
  measured with a known signal in the same state.

  Two noise findings are norbert.kiszka's:
  - With the stock driver of the bus not loaded (the `insmod spi2afe_gpio` line commented out), so that the chips stay
    in their power-on state, the noise became "about 5 times smaller" (msg5753905, 19 December 2024). He concluded
    that about 80 % of the noise comes from the front end and almost all of it from the chips' supply, and later put
    most of it in the chip's first stages and almost none in the ADC (msg6149721). A front end that passes little or
    nothing gives that factor: the ADC and its driver lie about 20 dB under the configured front end at 0.5 mV/div and
    8 dB under at 2 mV/div (OOS `docs/bandwidth-test.md`, Test A). On the user's unit the noise in read-out codes at 1
    V/div, where the gain from the BNC is 1000 times lower, bounds that floor from above, and 1 mV/div has 8 times as
    much at 30 MHz, $3.11\ \text{nV}/\sqrt{\text{Hz}} \times 7500/1\ \text{mV} = 0.023$ against
    $0.385\ \mu\text{V}/\sqrt{\text{Hz}} \times 7500/1\ \text{V} = 0.0029$ codes/√Hz, and 7.8 times per sample, 540
    against 70 codes rms. The experiment thus shows that the front end dominates at small V/div. It cannot show which
    part of the front end, nor that the supply is the source, because without the gain the chip's own noise and the
    noise it takes from its supply go away together.
  - CH1, nearer the two DC-DC converters that feed the chips through four inductors under the heatsink, shows much
    more low-frequency noise than CH2 (msg6150253).

  One measurement would settle what the uninitialised state says: a known sine through the uninitialised chip gives
  its gain, and with it the noise referred to the input. Where the 5 to 20 kHz hump enters is already settled: the
  records on every range in Section 5.13 show it only on the input paths from 100 mV/div up, fixed in volts at the
  input within each path, so it enters in the front end, behind each path's divider, and not after the chip at the
  ADC, its driver or their supply. Under OOS the second state is `oos-fpgad run` without `--afe` after a
  cold boot. The power-on state needs a boot without the init, which OOS always runs, or the stock system without the
  driver. OOS has `oos-hw afe-init` and `oos-hw afe-rd` but no command that writes one register, so stepping through
  the init needs a small addition.

  TurboTom found the offset linear only within about ±50 divisions at 10 mV/div, with distortion visible at a 500 mV
  shift on 50 mV/div (DHO804 Test and Compare thread msg5114523 and msg5114547).
- **Overclocking attempts** in March 2024 and February 2025 gave no result. Under OOS, the PLL locks up to 2 GHz, but
  full-rate records lose about 5 % of their samples (`docs/models.md`; Figure 159).

![Figure 157](figures/flow/mn_6_2_a.png)

*Figure 157. The stock FPGA boot chain of the DHO800/900: the Xilinx FSBL of release 2020.2 boots from QSPI, loads the bitstream `SPU_H12S1.bit` through PCAP and starts `update.elf`, the SPI boot monitor, in on-chip memory; the RK3399 sends it `PROG` and `BOOT`, and a `BOOT` resets into that slot. The flash holds a per-unit image at 0x000000, `BOOT.bin` at 0x400000 and `BOOT_SelfTest.bin` at 0x800000, and the boot log shows no encryption or authentication lines (Sections 5.3 and 6.2). Script: `scripts_archive/flow_main_b.py`.*

![Figure 158](figures/flow/mn_6_2_d.png)

*Figure 158. DHO1000/4000 images, built for an Artix-7, written to the Zynq's boot slot, reported to work the same, with spikes and only partial self-calibration. The note rejects that reading: an Artix bitstream lacks the Zynq boot header and its IDCODE would be refused, so most likely the boot fell back to another slot and the Artix design never ran (Section 6.2). Script: `scripts_archive/flow_main_b.py`.*

![Figure 159](figures/flow/mn_6_2_e.png)

*Figure 159. Overclocking the sample clock: attempts in March 2024 and February 2025 gave no result, and under OOS the PLL locks up to 2 GHz, but full-rate records lose about 5 % of their samples (Section 6.2). Where the samples are lost is not stated. Script: `scripts_archive/flow_main_b.py`.*

**Not found in any post:** a JTAG header location or connection on the DHO800/900, a test of bitstream encryption
(the evidence for "not encrypted" is the OOS document `fpga-image.md` and the clean FSBL log), Project X-Ray,
partial reconfiguration, or a custom bitstream. Earlier posters judged Xilinx bitstreams practically unparseable
(maxspb69, msg5334716; iMo and tv84, msg5108706 and msg5108778). On the legal side, ebastler quoted Rigol's terms,
which forbid reverse engineering (msg5471491).

**The DHO1000/4000 have a separate Bode FPGA image.** Their FPGA readme lists a self-test, a normal and a "Bode" image
for each Artix variant, and the Bode image drops high resolution (bob808, HDO1000/4000 thread msg4573372). For the
DHO800/900, nobody on the forum has reported the Bode I/Q unit of Section 4. It is known only from the yottabyte
specification.

**Bode and demodulation.** Nobody proposes a lock-in, DDC or I/Q demodulator for these scopes. The DHO914S Bode
thread comes closest. mawyatt notes that good analysers use correlated sampling and narrow filtering at the stimulus
(msg5738639). gf proposes a windowed-DFT detector, needing at least about 4.55 periods with a Kaiser window
(msg5739565, msg5740457), and vector averaging of the CH2/CH1 complex ratio (msg5767297). That is the method of
Section 3.4. Complaints about the stock Bode were ripple in gain and phase (TimFox, msg5096874), too little settling
time (msg5738659) and points drawn at the wrong positions at decade boundaries (Lathe26, msg5327351). Rigol's firmware
00.01.05.00.01 "optimized" the Bode curve, and Lathe26 confirmed a fix (msg6176307, msg6179823, msg6210073).

**Raw data.** No deep-memory SCPI download times for the DHO800/900 were found. On the related MHO900 series, Harvs
measured about 1.4 MB/s over stock SCPI and 35.2 MB/s by hooking the stock firmware's internals (MHO900 streaming
thread msg6357886). The second figure shows how far the stock software stays below even the USB 2 class of
Section 5.7.

### 6.3 Who is reverse engineering the FPGA

The question is whether anyone is reading the stock bitstream itself, as opposed to driving it through its
registers. That is the step towards the pin map and own gateware. Every fork of both trees was fetched and compared
with upstream on 2026-11-23, and the developers' other public repositories and GitHub as a whole were searched.

**The one real effort is private, in the yottabyte fork's analysis repository.** Its public documents cite a
netlist of the stock DHO800/900 bitstream of firmware 00.01.05.00.01, held in private "RE notes"
(`docs/re/netlist`), in commits authored "Jeroen" from 2026-11-13 on. In that fork's `docs/fork/trigger-lockin.md`, a
table (`regmap/read_sim.tsv`) gives the source flip-flop of each register bit that can be read. Logic cones were
dumped with a script (`regmap/nl.py`) over "the pickled netlist", and register flip-flops were named from register
maps of the ADC and SCU blocks. The serial-trigger pages (`docs/fork/hwserial.md`, `hwuart.md`) take their field
layouts "from a simulation of the FPGA netlist". The compression page tests the min/max pairs by netlist simulation
for $k$ up to 16383, and an averaging specification traces a bit's routing in the netlist. Results reached the public
tree as interface facts: which status bits mean "trigger unit fired" and "trigger accepted", the SPI and I2C trigger
wiring and field layouts, the averaging and play-out coupling, and the compression behaviour. The decisive item is
withheld. The fork's task 0071 (status of 2026-11-16) keeps out the **pin map**, the **PL clock structure**, the
serial receivers and AUX OUT detail. The reason given is "no hardware confirmation", and the owner decides on them
from a "withheld list". So this developer has a pin map, from analysis of the vendor image, but has not published
it. Which tool turned the bitstream into a netlist is not stated anywhere public. The public databases have no
XC7Z015 (Section 5.6), so it is either a database generated for that part or a decoder of their own. The fork's last
public push was on 19 November. On the forum, the same developer wrote on 20 November that they were working on
the acquisition pipeline and on FPGA firmware in their fork (OOS thread msg6409419).

**Upstream has taken itself out of this.** dekajoule/oos removed "the stock-library analyses" from its tree on
2026-11-15 (commit `84deb245`, "Public tree: hardware facts in plain terms"), and its `main` no longer contains the
word "netlist". Its ADR 0030 (2026-11-17) admits only black-box descriptions. Upstream will therefore not publish
bitstream analysis. Its own FPGA image remains "a longer road".

**The two developers now talk about coordinating the FPGA work** (OOS thread, 23–25 November).
- fumingcaps wrote on 23 November that they had "parked the new firmware" until the acquisition pipeline is
  optimised and bug-free (msg6410897). On 17 November they had announced work on FPGA firmware in their fork, so this
  probably refers to it; that reading is mine.
- On 25 November they said they now publish only at release points, because ideas they disclosed early were picked up
  by upstream's coding agents before they were ready (msg6412147, msg6412195).
- The maintainer answered that the FPGA side interests them "mostly as a way to learn", and offered to coordinate. They
  framed one of the open questions as "Stock FPGA images and our own. Once our own FPGA images are ready …", noted that
  the MHO has "no own image yet", and announced a GitHub discussion on these questions (msg6412201).
- fumingcaps answered that they would rather coordinate than have two people find the same things twice. They proposed
  to first compare notes on what each has established about the hardware, then split the parts, and offered to write
  up what they have verified on their unit (msg6412249).

**The first own FPGA images exist, as experiments.** That evening the maintainer opened the announced GitHub
discussion on roadmap and collaboration, including "stock and own FPGA images" (msg6412615). They also agreed that
work from the yottabyte fork comes into OOS only from its release tags, with attribution. As a first contribution to
comparing notes, they described their own test images on a DHO924S (msg6412633). These were loaded over JTAG into
the FPGA only, without touching the flash:
- **PCIe:** an own design trains Gen2 ×2 like stock and streams up to 575 MiB/s to the RK3399. For comparison the
  post says that OOS reads "about 200 MB/s today", with no record size or method; the deep reads of 80 MB that the
  yottabyte fork measured on its DHO804 reach 280–340 MB/s (Section 2.3). With all four lanes, which the board wires
  although the stock image uses two, it trained Gen2 ×4 and reached 752 MiB/s. The limit then seems to lie on the
  RK3399's side.
- **ADC:** all 28 lanes are captured, with the ADC's test patterns error-free. Two channels are decoded in hardware
  with a per-core offset correction, which brings the spread of the cores' means from about 20 codes to about 1.3.
- **Memory:** the DHO900's 512 MiB of FPGA-side DRAM that the stock image does not use takes writes at the full ADC
  rate of 2.5 GB/s. A 64 MiB capture of a test pattern came back bit-exact. This memory is the pair of extra DDR3
  chips on the processing system's DDR interface, not the acquisition chip (Section 6.1).
- **Trigger:** a first edge trigger with a ring buffer in that memory puts the trigger sample where it belongs, on
  rising and falling edges.
- **Open:** the ADC's start-up synchronisation (the lane alignment changes from one power cycle to the next), and any
  integration with oos-ui. The maintainer calls it "far from a usable image". On the MHO900 the same kind of problem
  was solved in software on 29 November, by scanning the input delay of every ADC data line at each start
  (Section 7.1).

Upstream's ADR 0090 (pull request #678, 29 November, by ichnograph; accepted by the maintainer on 1 December, commit
`e5bea25a`) sets how OOS is to start an image that is not the stock one. The start reads the image's ID before any write to the FPGA or its lines. From a slot other than
the stock one it boots only images on a list of known own images, kept as data of the board family. An image that
gives no known ID within a bound leads to one boot of the stock slot. OOS still writes nothing to the FPGA's flash.
The revision of 30 November adds that no `BOOT` command is sent while the PCIe endpoint is bound: the drivers are
unloaded before the fallback boot and the link is brought up again after it. Statements about own images are marked
as assumed, not yet seen on hardware, and an image that hangs before its boot monitor runs is outside the guarantee.
Pull request #698 (30 November) shows why the link matters. An update installed by kexec starts the new kernel from
the running one with xdma still bound and PERST high, so the FPGA reconfigured behind a trained link: an own image
then did not appear on PCIe, and the stock image gave transfer timeouts, until a warm reboot. The fix unloads xdma,
oosfpga and the PCIe host driver and holds PERST low (GPIO2_C2) before the kexec start.

As accepted, ADR 0090 asks four things of an own image, which a custom DDC or lock-in image would have to meet:
- After `BOOT` it must answer a bounded, fallible PCIe read of its ID, version and capabilities before OOS writes
  anything to it.
- It must stand on the known-image list, which is data of the board family and changes only by a reviewed pull
  request; the list is a compatibility check, not a signature.
- It must sit in a slot other than the golden one at 0x000000, which is taken out of every selection and fallback; the
  stock slot is 0x400000.
- Its backend is chosen by what it answers, never by the slot.

The implementation, including the order change of the stock start, which has to be shown on a unit from a cold and a
warm start, is still to come.

The kexec stack went in on 1 December as one commit (`81fcae7a`, #704, with #698, #702 and #703), and its final form
shows how far the link teardown goes. On a DHO804 on 30 November the teardown made 10 of 10 kexec installs with an own
image start cleanly, against "FPGA did not appear on PCIe" in 2 of about 8 before. With the stock image the link came
up in 10 of 10 installs, but every one gave DMA timeouts and no records until a warm reboot; stale interrupt
translation tables (ITS/LPI), which survive a kexec, are suspected and not shown. The merged design therefore never
acquires in a kexec-started kernel: that kernel only installs, does not boot the FPGA, and the new build's first trial
start follows a power cycle, or a warm restart only with `update.warm_restart = on`. A new OOS build therefore always
meets the FPGA after a fresh start of the FPGA and its PCIe link, never across a kexec jump.

The post does not say how the pin assignment was obtained, and none of these images or their sources are public.
fumingcaps also re-ran their benchmark against upstream with the trigger pinned and three runs per build. The 1.3×
advantage they had reported at 1 channel, 200 ns/div was a trigger artefact; the two builds are equal there
(msg6412671).

**The maintainer's update of 26 November** (msg6413267, posted with release 0.2.2). The own images now also configure
the ADC from the image, record into the processing system's DDR at the full rate, 512 MiB "on a path of its own",
which confirms the reading of Section 6.1, and give triggered frames that OOS reads over PCIe, with a first live
picture in a local test build. The post reports all 28 lanes received and aligned without saying whether the
alignment holds across power cycles. They still run only on the maintainer's bench, loaded over JTAG, and the
protocol and the design are left to the roadmap discussion's question on stock and own FPGA images. On the software
side, upstream has made room for such images: its ADR 0083 of 27 November lets a board family, or the backend of a
family's own FPGA image, register fast versions of the per-sample kernels for a record layout that only its image
produces, each proven equal to a portable reference in `oos-dsp`.

**A repository of its own for the FPGA work was proposed on 27 November.** In the OOS thread, zrq asked whether
reverse engineering or redeveloping the FPGA image should have a separate repository, since an own image will take
long to reach the mainline and some users will want to stay with the stock image. Research results, such as reports
on the interfaces or partial HDL, could then be shared before an own image is usable (msg6414165). By 28 November
nobody had answered. The same evening dj2280 opened a Discord server for OOS, for quick help and for organising
tests and "agreeing who looks at what"; the thread stays the place for reports and GitHub the place for bugs
(msg6414261). The server needs an account, so this note follows only what reaches the thread or GitHub. There, the
roadmap discussion's question on how FPGA designers should coordinate (#586, question 5) has one reply, which
promises a fuller answer later (Section 9).

**The yottabyte fork's author is merging back.** On 30 November fumingcaps wrote that the focus is now on the basics
of the scope, "re-integrating my fork and the FPGA firmware", so that visible updates may be fewer for a week or so
while work continues in the background. A plugin or module system and a better Bode plot come later, after the basics;
targeted fixes are welcome, but capacity for larger work is "mostly saturated" (msg6416031). The post does not say
into which tree the FPGA firmware is being re-integrated, nor whether it is the parked FPGA work of their fork or the
maintainer's own test images. It fits the change of 28 to 30 November, when ichnograph's account (which filed
fumingcaps's earlier register analysis, see above) opened most of upstream's new pull requests. On 8 December the
maintainer announced fumingcaps, ichnograph on GitHub, as a core maintainer of OOS, who can review, triage and merge
pull requests directly and helps decide the CI, the gates and how the project works (OOS thread msg6421967); the
repository's gate learnt co-maintainers the same evening (#1021).

**What GitHub shows of the FPGA plans** (read on 2026-11-25).
- *Upstream's roadmap discussion.* dekajoule/oos discussion
  [#586](https://github.com/dekajoule/oos/discussions/586), "Roadmap and working together: open questions", has eight
  questions and no replies yet. Question 5, "Stock FPGA images and own images", states that "there is work on own FPGA
  images, here and elsewhere". It asks how to use their potential while keeping the stock images supported, notably
  on the MHO, which "will have no own image for a while", and how FPGA designers should coordinate. Question 1
  discloses that a weekly script turned forum and fork news into issues (label "scout"). That is how ideas were picked
  up before their authors were done, and the script is paused until the discussion settles.
- *Upstream issues.* Issue [#532](https://github.com/dekajoule/oos/issues/532) files the two unused DDR3 chips of the
  top models as a long-term wish that "needs an FPGA image of our own". It first asks which models carry them and how
  they are wired. The posts of Section 6.2 answer both: the DHO900 models carry them, on the processing system's DDR
  interface. The MHO900 acquisition preview, pull request #575, carries the label "hold" and waits for the
  maintainer.
- *The yottabyte fork's FPGA plan.* Discussion
  [#2](https://github.com/yottabytesolutions/oos/discussions/2), "An open FPGA design for the DHO800/900" (2026-11-17,
  no replies), sets out a clean-room design (Figure 160) "built from documented behaviour, never from the vendor's bitstream". Its
  rules exclude vendor bitstreams, decompiled code, netlists and copied tables from pull requests and the thread. It
  lists what an open design could change: a persistence histogram in the FPGA, hardware min/max decimation, triggers
  evaluated on every sample, hardware averaging and high-resolution modes, measurements per acquisition without a
  round trip, and a clean, documented interface between FPGA and software. Its plan ends with the features one by
  one, "histogram first, then decimation, triggers, averaging".
- *Its project board.* The [FPGA firmware](https://github.com/orgs/yottabytesolutions/projects/1) board lists ten
  items, all "Todo": the interface model, the memory timing and bandwidth budget, a capture-path simulation harness,
  the toolchain choice (vendor free edition or open toolchain), a reproducible bitstream build in CI, safe test
  loading with a documented way back, and four features: the persistence histogram, min/max decimation for deep
  memory, trigger evaluation on every sample, and hardware averaging and high-resolution modes. The measurements
  without a round trip have no item of their own.
- *Nothing public.* There is no FPGA repository or branch in the dekajoule, yottabytesolutions or ichnograph accounts.
  The maintainer's JTAG test images are not published. The only new repositories are dekajoule's `oos-desktop`, a PC
  program that controls an OOS scope, and a `pid.codes` site fork, both from 24 November.

![Figure 160](figures/flow/mn_6_3_c.png)

*Figure 160. The yottabyte fork's clean-room FPGA plan, built from documented behaviour and never from the vendor's bitstream: its project board lists the interface model, the memory timing and bandwidth budget, a capture-path simulation harness, the toolchain choice, a reproducible bitstream build in CI and safe test loading with a documented way back, and then four features: a persistence histogram, hardware min/max decimation, triggers on every sample, and hardware averaging and high-resolution modes. The discussion's further goal of measurements without a round trip has no item on the board; all ten items are Todo and no HDL is public (Section 6.3). Script: `scripts_archive/flow_main_b.py`.*

Neither plan mentions a down-converter, I/Q demodulation or a lock-in. Their FPGA goals are display rate, deep memory
and triggering.

**A third port works from the stock library: the DHO1000.** Martino Ferrari's fork (`Mandarancio/oos`, branch `dho1000`,
16–25 November) ports OOS towards the DHO1000 series (Figure 161). Its `docs/protocols/dho1000.md` was measured on a DHO1204:
- a from-scratch acquisition without the stock software, 1 M samples at 10 MSa/s with no gaps;
- roll-mode stream rates;
- record-page export at 12–20 MB/s.

The trigger engine, averaging, serial receivers and other blocks are reconstructed from the stock library. It
reports, also from the stock library, that the SoC loads the FPGA over SPI ("a K7 GPIO handshake plus 49 MHz SPI"),
as on the MHO900. The same page calls the board "RK3399 + Zynq". The forum's DHO1000/4000 FPGA readme lists Artix-7
images (A100T, A75T). Which FPGA the DHO1000 carries is therefore not settled here. The port does not yet drive the
scope: nothing has run as OOS code, and the FPGA start, the front panel and calibration are open. It is driver-level
work, not bitstream analysis. Upstream has now been asked for the same: on 27 November a DHO1074 owner filed DHO1000
support as a long-term request (dekajoule/oos issue #619; hardware 3, firmware 00.02.14.00.07 of 13 October 2026,
bandwidth unlocked from 70 to 200 MHz). They attached the archive of OOS's platform probe, and upstream's MHO check
found no MHO900 image on the scope. The issue text does not say what the probe found, so it does not yet settle the
FPGA question, and there is no answer yet.

![Figure 161](figures/flow/mn_6_3_d.png)

*Figure 161. The DHO1000 port in a fork's `dho1000` branch: it reconstructs the trigger engine, averaging, serial receivers and other blocks from the stock library, and on a DHO1204 it measured a from-scratch acquisition of 1 M samples at 10 MSa/s with no gaps and record-page export at 12–20 MB/s. The SoC loads the FPGA over SPI (a K7 GPIO handshake plus 49 MHz SPI), but which FPGA the DHO1000 carries is not settled, nothing has run as OOS code, and the FPGA start, front panel and calibration are open (Section 6.3). Script: `scripts_archive/flow_main_b.py`.*

**The other forks.** dekajoule/oos has 14 forks. Only these carry commits of their own:
- `wasimlhr/oos-plus`, W4R's "OOS Plus": 224 commits up to 23 November, on measurements, protocol decoding
  (FlexRay) and a desktop "Studio";
- `betamoojw`: 18 commits, copies of upstream refactors;
- `Mandarancio`: 9 commits;
- `halma1`: 4 commits;
- `mj1911`: 4 commits, one a documentation note on where the Zynq boot flash's JEDEC ID was read.

None contains HDL, constraint files, bitstream tools, Project X-Ray or FASM material, or pin data. The yottabyte tree
has no forks.

**Elsewhere.** The developers' other public repositories hold no FPGA work: norbertkiszka's DSRemote port, LMX2582
tool, RK3399 kernels and MHO900 small projects; zelea2's vendor-file and flash tool; Bradyok's NovaOS kernel, boot
loader and Debian sources; harvie256's MHO900 speed patch and spectrum tap. The yottabyte author's GitHub account
shows nothing related. GitHub repository searches for "xc7z015", "DHO800/DHO804 fpga", "rigol bitstream", "MHO900
fpga", "rigol zynq" and Project X-Ray with the 7Z015 found nothing about these scopes.

**The MHO900 port uses no FPGA reversing at all, and now measures.** Its method is to record the stock system's
cold start of the acquisition board and its register settings on each owner's unit (`mho-check.py --capture-all`,
`--snapshot`), then replay them under OOS (Figure 162). The JESD204 and ADC set-up is copied rather than understood. On
2026-11-22 this gave the first measurement under OOS on an MHO900: hp197's MHO98 showed the probe compensation
square at 0 to 0.312 V with a mean of 0.156 V, the stock reading of the same unit (issue #4). A second MHO98 (issue
#491) and an MHO934 (#248) followed the same evening. With `mho-dev-29` on 2026-11-23, an MHO98 measures one channel
at a time, at every scale and time base the owner recorded, with the hardware trigger working.

![Figure 162](figures/flow/mn_6_3_e.png)

*Figure 162. The MHO900 bring-up by record and replay: the stock system's cold start of the acquisition board and its register settings are recorded on each owner's unit (`mho-check.py --capture-all`, `--snapshot`) and replayed under OOS, so the JESD204 and ADC set-up is copied rather than understood. It works: it gave the first measurement under OOS on an MHO98 on 2026-11-22, and with `mho-dev-29` one channel at a time at every recorded scale and time base, with the hardware trigger (Sections 6.3 and 7.1). Script: `scripts_archive/flow_main_b.py`.*

**Update of 2026-11-24.**
- *The yottabyte fork is active again.* It tagged its first own releases, v0.2.0 and v0.2.1, on 24 November, built
  and installed on a DHO924S. The work is release engineering, the update system and acquisition refactors. One commit
  removes a switch for the FPGA's play interpolation.
- *Its docs were scrubbed the same day* (commit `c4f101b7`, "prepare the records for publication"). Every pointer to
  the private analysis repository went: its paths, "the pickled netlist" and the scripts. The pages still give
  "netlist simulation" and "tracing the source flip-flops … in the 00.01.05.00.01 bitstream" as evidence.
- *The pin map stays withheld.* Task 0071 is unchanged.
- *Still nothing in public:* no HDL, constraint file or bitstream tool appeared in any tree.
- *Two new forks:* `MichaDit/OOS-DHO800-900`, with no commits of its own, and `hp197/oos`, the MHO98 owner's, whose
  six commits are MHO generator and recording work that went upstream.
- *Nothing FPGA-related elsewhere either.* W4R's oos-plus added 14 commits. Its "I/Q record" is an import of
  spectrum-view sessions saved by another instrument (`.tss` files), not a demodulator running on the scope.

## 7. The MHO900 series

The MHO900 (MHO934, MHO954, MHO984, MHO98) shares the DHO's main board and most of its register interface. Its
acquisition board is different: a larger FPGA loaded from a file, two ADCs interleaved to 4 GSa/s, and a four-lane
PCIe link (Figure 163). On paper that makes it the better platform for a DDC. The facts below come from the MHO port in
dekajoule/oos: tag `mho-dev-7`, its files `docs/mho.md` and `docs/protocols/mho-acquisition.md`, and the probe reports
of owners in GitHub issues #4 (MHO954 and MHO98), #248 (MHO934) and #491 (MHO98). Section 7.3 adds the official
specifications and the forum.

### 7.1 What the OOS port has found

| | DHO800/DHO900 | MHO900 |
|---|---|---|
| Main board | RK3399, 4 GB, GMAC with 10/100 PHY, SD card | the same; probes of an MHO954, two MHO98 and an MHO934 show the same device tree, I2C devices, partitions and PMIC |
| Acquisition FPGA | Zynq XC7Z015, boots from its own QSPI flash | loaded by the RK3399 at **every start** in slave-serial mode: PROGRAM_B, INIT_B and DONE on GPIOs, the bitstream streamed over SPI at 25 MHz, about 3 s. The image is the unit's own file under `/rigol/FPGA`, chosen by the board's hardware code |
| FPGA images | one `BOOT.bin` | code 1: `sparrow3_K160T.bit`; codes 2–7: `sparrow3_RT688.bit`, whose header names the part **"FMK230T"** (8,292,412 bytes; read by OOS's bring-up on an MHO98, issue #4); codes 8–11: `sparrow3_K160T_LR.bit`. Every unit reported so far has code 3 |
| FPGA chip | — | marked "RIGOL RT6888IF / FFG676" on an MHO98 teardown photo, i.e. relabelled by Rigol. FFG676 is the package of the XC7K160T-FFG676 that the code-1 image targets |
| Acquisition memory | one 4 Gbit DDR3L on the PL side | four GigaDevice GDP2BFLM DDR3L (4 Gbit each) around the FPGA on the MHO98 photo, i.e. about 2 GiB (forum: 500 Mpts in the hardware of every model) |
| ADCs | one RT8847IQ, 8 cores, 1.25 GSa/s, 28 LVDS lanes | **two** ADCs interleaved to 4 GSa/s. The MHO98 teardown photo ([2048-pixel version](https://www.flickr.com/photos/eevblog/54893557790/sizes/k/), read directly) shows two identical QFNs below the FPGA, both marked **RIGOL RT8847IQ #2507 CHN**: the DHO's ADC. The FPGA's SPI bridge at 0x3000 has two select bits (ADC 0 and ADC 1), and both answered on two units. Per ADC that is 2 GSa/s, if both sample one channel in turn (inferred: 4 GSa/s ÷ 2), against 1.25 GSa/s on the DHO. OOS's notes assume a JESD204 link for each, from the `sysref_reset` line and a block at 0x20004–0x20818 |
| Sample clock | TI LMX2582 | TI LMK04821, 136-word table per hardware code |
| PCIe | Gen2 ×2, XDMA `10ee:7022`, 32 KiB register window | Gen2 **×4**, trained at 5.0 GT/s on an MHO98; XDMA `10ee:7024`; 16 MiB register window |
| Register map, read-out | — | 169 of the 235 register offsets OOS uses on the DHO have the same function. The read-out format is identical: 16-bit words, 7500 codes per division around 32768 |
| Bode in the FPGA | I/Q unit 0x151c–0x152c (Section 4) | a "Bode analysis" block 0x5000–0x5040 and a "Bode source" selection 0x6058–0x6064, used by the stock system and not yet analysed |
| Filters | dormant 16-tap FIR 0x1098–0x10a0; 0x10dc without effect | the same FIR block, used by the stock system, and an anti-alias setting 0x10dc (Figure 164) |
| Generator | DDS in the FPGA, AD9744 on the main board (S models) | two **DDS in the acquisition FPGA**. Each has a waveform memory in the FPGA's register window (generator 1 at 0x100000–0x107ffc, generator 2 at 0x200000) of 16384 signed 16-bit samples, and a phase step referenced to 250 MHz ($f / 250\ \text{MHz} \times (2^{51}-1)$), with AM, FM and PM words. The option board (AFG50/AFG100; standard on the MHO98) carries the DAC, a **TI DAC38J82** (dual 16-bit, JESD204B input) per the forum, and a THS3491 amplifier. Its microcontroller on UART `ttyS4` handles only relays and DAC configuration. Verified under OOS on an MHO98 (`mho-acquisition.md` 12.5, from `mho-dev-37`; Figure 165) |
| Front end | four RT1642, 1 MΩ | one **RIGOL RT1642IQ** per channel on the teardown photo, the DHO's part, plus relays. A relay-switched **50 Ω** path. OOS records registers 0x06–0x36 being written; three ranges at 1 MΩ (switching at 10 mV/div and 0.1 V/div) plus 50 Ω; a 20 MHz limit per ADC lane |
| Sample rates seen | 1.25 GSa/s / 625 / 312.5 MSa/s by channel count | one channel at 4 GSa/s from 2 to 100 ns/div, 1 GSa/s at 1 µs/div; below that the divider counts down from 250 MSa/s |

![Figure 163](figures/flow/mn_7_1_a.png)

*Figure 163. The stock MHO900 acquisition chain as the OOS port found it: an RT1642IQ front end per channel with a relay-switched 50 Ω path, two RT8847IQ ADCs interleaved to 4 GSa/s on an LMK04821 clock, an acquisition FPGA (XC7K160T or FMK230T) with four DDR3L of about 2 GiB, PCIe Gen2 ×4 to the DHO's RK3399 main board, and the generator's DDS in the FPGA. The RK3399 loads the unit's image file from `/rigol/FPGA`, chosen by the hardware code, at every start in slave-serial mode at 25 MHz, in about 3 s (Section 7.1). Script: `scripts_archive/flow_main_b.py`.*

![Figure 164](figures/flow/mn_7_1_c.png)

*Figure 164. The MHO900's filters: the stock system uses the FIR block, which by the forum sets the model bandwidth and has a 1.6 GHz coefficient set, and the anti-alias setting 0x10dc. Whether the FPGA filters before decimating at lower sample rates is not known (Sections 7.1 and 7.3). Script: `scripts_archive/flow_main_b.py`.*

![Figure 165](figures/flow/mn_7_1_d.png)

*Figure 165. The MHO900 generator as verified under OOS on an MHO98: two DDS in the acquisition FPGA, each with a 16384-sample waveform memory in the register window and a phase step referenced to 250 MHz, with AM, FM and PM words, feeding the option board's DAC38J82 (JESD204B per the forum) and THS3491. The board's microcontroller on `ttyS4` handles only relays and the DAC's configuration (Section 7.1). Script: `scripts_archive/flow_main_b.py`.*

**State of the port.** The development builds `mho-dev-1` to `mho-dev-7` (21–22 November) run the OOS platform with a
demo signal on all three units: screen, touch, Ethernet (100 Mbit/s on the MHO934), SSH, web remote, front-panel keys
and LEDs. A manual bring-up (`oos-fpgad bringup`; Figure 166) is verified on an MHO98, and its ADC step also on an MHO934. It
reads the clock chip's TI vendor ID, loads the unit's FPGA image with DONE going high, trains PCIe ×4, reads FPGA
version 0x20260110, and reads all 32 ADC registers of both ADCs through the bridge. From `mho-dev-14` on, the board is
started by replaying each unit's own recording of the stock system's cold start and settings, and it measures:
first on 2026-11-22, and by `mho-dev-29` (2026-11-23) one channel at a time at every recorded scale and time base,
with the hardware trigger (Section 6.3). Not yet understood: the JESD204 link and the ADC set-up (the stock system
XORs each write with a mask that is still unknown), which are replayed rather than reproduced.

![Figure 166](figures/flow/mn_7_1_e.png)

*Figure 166. OOS's manual MHO900 bring-up (`oos-fpgad bringup`), verified on an MHO98: it reads the clock chip's TI vendor ID, loads the unit's FPGA image with DONE going high, trains PCIe ×4, reads FPGA version 0x20260110 and all 32 ADC registers of both ADCs, and from `mho-dev-14` on it starts the board by replaying the unit's own recording, after which the board measures. The JESD204 link and the ADC set-up are replayed rather than understood, because the stock system XORs each write with a mask that is still unknown (Section 7.1). Script: `scripts_archive/flow_main_b.py`.*

By `mho-dev-53` (2026-11-24) the port had the following verified on owners' MHO98 and MHO934 units (maintainer's
summary of 26 November, msg6413267):
- every channel and channel set, the scales, time bases up to 4 GSa/s with the edge at the trigger point, offset, AC
  and GND coupling, the 20 MHz limit, slow time bases and roll mode in software;
- the picture of peak detect and the counter;
- both generators with every shape (generator 1 also on a second MHO98), and Bode with the built-in generator through
  a cable, flat within +0.14/−0.05 dB from 100 Hz to 1 MHz.

Built in but not yet verified on hardware are the logic analyser at a quarter of the analog rate, 50 Ω, which can be
set on the screen but not yet over OOS's SCPI, and a fixed memory depth, which takes at most 1 M points for now. The
same holds for the read-out delay words, which go to every channel's lane since `mho-dev-52`; written to one lane
only, they left CH3 of an MHO934 6 to 7 samples behind the others with all four channels on. On an MHO934 the counter
counts extra edges when a flat stretch of the signal lies exactly on the screen's centre line (`mho-dev-53` release
notes). As far as is known, the counter's comparator switches at a fixed threshold at the screen centre, and OOS
sets no hysteresis for it. Under the stock system the same unit's counter threshold follows the trigger level
(issue #248, 27 November). The two threshold words 0x2200 and 0x2204 do not show how: under the stock system they read
0 at every trigger level from −2.5 V to 2.5 V, and whether they read back what was written is not known. `mho-dev-54`
(28 November) wrote the trigger level's comparator code (bits 15:0 of the level word) into both while the trigger was
on the counter's channel; the MHO934 then counted 3.3 to 96 kHz for the 1 kHz probe compensation signal at every
trigger level and offset tried, so `mho-dev-55` went back to 0x8080 (commits `74229ff7` and `7ddae2b3`, and the
protocol page `docs/protocols/mho-acquisition.md` they change). The words are therefore not the threshold in that
form, and whether the stock counter takes the trigger comparator's output or has a comparator of its own set to that
level is still open. The forum summary of 26 November
lists CH3 and CH4 of one MHO934 as reading a few per cent low (msg6413267). In issue #248 that spread was traced on
24 November to a start without the recording of the stock cold start: 14 to 16 of each ADC's 128 registers then keep
values other than the stock system's, even after OOS writes them again. They look like the ADCs' own set-up or
calibration, which only the replayed cold start performs. With the recording the four channels read alike (means
1.54 to 1.60 V, Vpp 3.15 to 3.20 V). The plan is to bring the MHO900 into `main` as a preview with stated criteria.
The first map of an MHO954 under the stock system (issue #4, 26 November) matches the others: the same FPGA version
0x20260110 and hardware code 3.

Pull request #575 proposes the acquisition for dekajoule `main` as a preview built on each unit's own recordings (ADR
0082). For 4 GSa/s use, the interleaving of the two ADCs is solved in part (Figure 167). Under OOS the two ADCs sit 12
to 14 ns apart at 4 GSa/s, differently after every start, so fast edges are not right there yet (`mho-dev-50` release
notes; msg6413267). hp197 found that the alignment word 0x1020 is written per ADC (selected by bits 19:12 of 0x1014)
and that the replay had written it only to ADC 1. Since `mho-dev-51` it goes to both ADCs after every setting, which
ended the frames triggered on the wrong slope: 50 of 50 frames were right at 100 Hz and 1 kHz. The best value still
differs from start to start, and measuring it at each start, as the stock system does, is still to come. `mho-dev-70`
(`481e2696`, 5 December) adds that measurement as an option, off unless `/oos/mho-adc-core-align` exists (ADR 0010):
after the data-line calibration it derives each ADC's word 0x1020 from the ADC's preamble codes in 0x1030, by the
steps the DHO800/900's cold boot uses with the rule for two ADCs, writes the words to both ADCs and logs codes and
words. The commit gives the offset between the two ADCs' samples under OOS as 49 to 57 samples at 4 GSa/s, i.e.
$49/(4\ \text{GSa/s}) = 12.3$ ns to $57/(4\ \text{GSa/s}) = 14.3$ ns, different after every start. On an MHO98 two of
three starts without the measurement put about half of the frames on the wrong slope's edge and the two starts with it
none, so `mho-dev-71` (6 December) measures the alignment at every start (#491). It did not make 4 GSa/s right. With
generator 1's square, a step of about 15 ns, about half of the frames from 2 µs/div on (below 1 GSa/s) still came on
the other slope's edge, on an MHO98 and on an MHO934, while a pulse from the waveform table, whose step is slower,
gave every frame right at every duty from 10 to 90 % (issues #491 and #248, 7 December). Where the stock system shows
a smooth step, OOS shows a burst of samples jumping between the two levels for about 10 ns, also with an external
generator. Records of samples at 4 GSa/s showed why: taken modulo 16, groups of one to eight neighbouring sample
positions cross the step 17 to 29 samples away from the rest, i.e. $17/(4\ \text{GSa/s}) = 4.3$ ns to
$29/(4\ \text{GSa/s}) = 7.3$ ns, with the same pattern in every record of a start and another one after every start,
with or without the alignment, although the calibration of the data lines found a passing window on every line. The
two ADCs have eight cores each, sixteen in all, as many as those positions. A search of each ADC's sync delay, which
the stock start is assumed to run while it watches an ADC status register (0x07) that reads 2 under the stock system
and 0 or 1 under OOS, found no clean step and changed nothing (`mho-dev-77`), and a capture of the ADCs' parallel
samples in the FPGA read only zeros (`mho-dev-78`).

Letting every ADC core run its own calibration after the alignment, opt-in in `mho-dev-79` (`214e0cf5`), changed
nothing. Known patterns then located the fault (`mho-dev-80`, 7 December). The FPGA's own ramp, which takes the
samples' place inside the FPGA, came out in step, all sixteen positions within half a sample of one straight line,
while the ADCs' test pattern 9 came out shifted by whole samples of a core: groups of neighbouring cores of one ADC
sat one to three of their samples apart, and since one core's sample spans 16 samples of the record, that is 16 to 48
samples, $16/(4\ \text{GSa/s}) = 4$ ns to $48/(4\ \text{GSa/s}) = 12$ ns; the even and the odd positions are the two
ADCs. The positions therefore go out of step between the ADCs' cores and the FPGA's lanes, before the point where the
ramp enters. Within a start the pattern's lanes also changed with every new setting, until `mho-dev-83` (8 December)
wrote an ADC register only when its value changes, by default (`/oos/mho-adc-always` restores the old way). Writing an
ADC's mode register, however, only restarts the pattern's counters, and on a real edge no register write, reset or
sync pulse moved the samples: their shift is set when the board starts and stays until the next start (issue #4, an
MHO954). Choosing every data line's delay at one reference line's window (`mho-dev-85`) did not end it, and neither
did a second alignment after the cores' own calibrations (`mho-dev-86`), which a recording of the stock start on an
MHO934 showed the stock system to make. Restarting only parts of the start (`mho-dev-87`) gave the first clean edges
under OOS, after restarts of OOS's user-interface program and warm restarts, where the alignment read codes of 0x64 to
0x66 as under the stock system, against 0xa1 and 0xa2 after every full start; equal codes did not always give a clean
edge, though. A sweep of the alignment word 0x1020 then showed its structure: each ADC's word has two fields, and each
of the four fields moves one class of the sixteen positions, every fourth one, by whole samples, one value from 0 to 3
lining its four positions up. With the words the sweep found, every record showed one clean edge after a full start, a
restart of the program and a warm restart, 60 of 60 records on an MHO934 and on an MHO98. The right words differ from
start to start: 0x1010 and 0x1110, 0x1110 and 0x1010, and 0x1411 and 0x1010 in three starts of the MHO98, and in a
full start where OOS had written the measured 0x1414 and 0x1111, 0x1110 and 0x1011 would have been right. The codes
that OOS reads at the start do not predict them, so the stock system must find them another way. The ADCs' test
pattern 9 tells them apart: with the right words it showed the same lanes after every kind of restart, with every
measured word other lanes, so a tool on a computer found the words from the pattern alone and got the clean edge in
all 60 records, on an MHO98 and on an MHO934. Inside the scope the search first failed, because the pattern's counters
start anew at every switch; it works when the scope waits after a setting, switches the pattern on and then pulses the
ADC sync, which starts both ADCs' pattern counters in step. `mho-dev-95` (8 December, `02140c69`) searches the
alignment words this way at every start of the acquisition, about two seconds before the first frame, by default. On
two MHO934s and an MHO954 the step was one clean edge in all 40 records of two starts each, against 7 to 11 crossings
without the search, and an owner's screenshot shows a clean edge at 4 GSa/s (issues #491, #248 and #4).

The MHO934 owner then found single samples far off the signal at 100 µs/div and in peak detect, worst where the
signal sat on the centre line of the screen, the middle of the ADC's range, where many bits of the code change at once
(issue #248, 28 and 29 November). The ADCs' data lines turned out to be the cause. Each ADC sends its samples to the
FPGA over 28 lines, and each line has an input delay of 32 taps that must place the FPGA's sampling point in the
middle of the bit; register 0x1018 loads a tap into chosen lines, and a check against the ADC's test pattern gives one
pass bit per line (0x1024 and 0x1028). A trace of the stock start on an MHO98 showed it walking taps 0 to 31 on all
lines of each ADC and then loading one tap per line (taps 2 to 11 on that unit). The recording that OOS replays keeps
only the last of those writes, which loads nothing, so under OOS the lines kept the delays the FPGA image starts with.
The opt-in scan of `mho-dev-56` took for each line the middle of its own widest passing run, and that made the trace
break up at every level: on the first ADC, lines 14 to 27 showed the opposite bits of lines 0 to 13 at the same taps,
so they had no passing run of their own and stayed at tap 31. The maintainer's reading is that one run of taps is one
sample, so those lines delivered bits of a neighbouring sample. `mho-dev-57` gives all lines of an ADC one common
window, the median middle and width of its lines' runs, and puts every line in the run that holds that window's
middle. On the MHO934 this ended the far-off samples in normal and peak detect, at every vertical position and over six
starts, and they came back without the scan; which half of the first ADC's lines shows the opposite bits changed from
start to start. `mho-dev-58` therefore scans at every start (`/oos/mho-adc-lines-off` leaves it out), and it also
moves the trigger point in the record with the horizontal position, writing the points before and after the trigger
(0x4050 and 0x4054) as the DHO800/DHO900 do, where the record had stayed centred and part of the screen empty. That
happened only when a whole new setting was written, so a position turned after the time base still left the record
centred at 1 ms, 5 ms and 100 µs/div. `mho-dev-59` writes the two words when only the position changes; it had not run
on a unit (commits `b79f24b1`, `23544349`, `a7f728f6` and `612c8775`). With the threshold words back at 0x8080 the
counter under OOS does not follow the trigger level either: the owner's readings gave 90 to 139 kHz at offset 0 whatever
the level (maintainer's comment in issue #248, 28 November). The owner also asked for fewer relay clicks at every
change of offset or time base. Up to `mho-dev-59` every new setting sent each channel's whole front-end sequence
again, its switch-on set first; where that set holds another range than the new scale, the coupling register went
there and back. `mho-dev-60` (30 November, commit `73d4ed63`) sends a channel's whole sequence only the first time and
afterwards only the last word of each register whose value changes, and only the select lines whose level changes;
`/oos/mho-afe-every-word` restores the old behaviour for comparison. That the repeated switch-on set caused the clicks,
and that the front end keeps its registers between settings, are assumptions. On the MHO934 the relays then clicked
only when they had to (owner's report in issue #248, 30 November, 17:58 UTC).

Three more test builds followed on 30 November (commits `edc757da`, `4d7d1545` and `fbb93acc`; issues #248 and #491):
- `mho-dev-61`: a horizontal position past the record's end had set no points before or none after the trigger, and
  the board stopped triggering (WAIT); at least a hundredth of the record now stays on each side of the trigger. The
  power menu still sends nothing on the MHO900, because whether its panel MCU takes the DHO's power frames is not
  known; `oos-panel power-off` and `oos-panel restart` let an owner try them by hand over SSH.
- `mho-dev-62`: a new setting replays the recorded FPGA words, among them the logic analyser's rate word 0x12a4 at the
  stock recording's 0x8001, and OOS had written the analyser's own words again only when its rate or thresholds
  changed. On an MHO98 the lines then jumped with nothing on them, or D0 stayed high, after a change of time base. The
  analyser's words now follow every new setting; on the MHO98 D0 and D1 then followed the probe compensation signal
  at every time base from 50 µs/div to 5 ms/div (the owner's screenshots as read by the maintainer, issue #491,
  30 November, 20:00 and 20:42 UTC).
- `mho-dev-63`: at −1.6 ms the board triggered at every time base, but from 100 µs/div on the screen stayed empty,
  because the recorded setting's record spans only about the screen's ten divisions (125,000 points at 125 MSa/s,
  1 ms at 100 µs/div) and the trigger must stay inside it. With depth Auto, a position more than four divisions from
  the trigger now takes a record of the screen's ten divisions doubled until it spans twice the position plus two
  divisions, as the DHO800/DHO900's `delay_depth` does; at −1.6 ms and 100 µs/div that is 4 ms, 500,000 points at
  125 MSa/s. A depth set by hand stays as set. On the MHO98 it worked as described once the depth was set to Auto
  (owner's report, issue #491, 30 November, 20:50 UTC); setting the position from the menu still blanked the traces
  until the next change of time base.

The same thread clarified the edge trigger's hysteresis. OOS takes 0.3 divisions from the stock trigger words that
hp197 recorded at every scale. With a 10:1 probe at 5 V/div that is $0.3 \times 5\ \mathrm{V} = 1.5$ V at the probe
tip, so with the level at 0.564 V on the 0 to 3.3 V probe compensation signal the signal never fell far enough below
the level to re-arm a rising edge, and the scope waited in Normal mode. Under the stock firmware the same MHO98 did
not trigger at 0.56 V either, triggered unstably at about 0.95 V and stably at 1 V (owner's test, issue #491,
30 November, 20:34 UTC), so the stock system behaves the same way.

The next two builds found a fault in the record memory itself (commits `0e4920c3`, `68a21b61` and `a32789f1`, issue
#491). With depth Auto and the position at +1.6 ms, at 200 and 100 µs/div, the MHO98 triggered, but every frame was
dropped because the edge lay far from the trigger point. `mho-dev-64` logged where: 1,383 points before the trigger
in records of 20,000 points (5 MSa/s) and 2,767 points before it in records of 40,000 points (10 MSa/s), in every
frame. The record's memory segment, register 0x10e0, had been set to a quarter of the DHO800/DHO900's, which gave
0x200 and 0x400 there. Read as units of 32 points, those hold 16,384 and 32,768 points, fewer than the record, so the
record became a ring: its first points held data 16,384 and 32,768 points later. For the 1 kHz test square
(period 5,000 and 10,000 points at these rates) that lag puts an edge exactly where it was seen, since
$16{,}384 \bmod 5{,}000 = 1{,}384$ and $32{,}768 \bmod 10{,}000 = 2{,}768$, within a point of the logged offsets. The
stock recordings fit the same unit: 0x200 at 10,000 points and 0x8000 at 1,000,000 points. From `mho-dev-65` the
segment is the power of two of 32-point units that holds the record and 384 points more,
$S = 2^{\lceil \log_2((D + 384)/32) \rceil}$ for a depth of $D$ points (0x400 at 20,000 points, 0x1000 at 80,000 and
100,000). On the MHO98 the screen then filled at +1 ms (200 µs/div), +3 ms (100 µs/div, 80,000 points) and −1.6 ms,
and generator 1's 100 kHz square ran across the whole screen at 1 µs/div without a jump. The same short segment had
cut the left part of the 4 GSa/s records of 20,000 to 160,000 points (500 ns/div to 5 µs/div); that is assumed fixed
with it.

The MHO900's front-panel controller takes the DHO's power frames: on an MHO934 `oos-panel power-off` (`FA 05 01 2E
AF`, sent twice) switched the scope off and `oos-panel restart` (`FA 05 03 3C AF`) restarted it, and from `mho-dev-66`
the power menu sends them, also verified from the screen on that unit (commits `a72d4c90` and `22828c01`). After
either the unit starts the stock system, as every start does after the one-shot start of OOS over ADB. `mho-dev-67`
merges `main` into `oos-mho`, which brings the Average that starts over at a new view and fills at its count, and
`mho-dev-68` (`45d0397b`) records the switch to 50 Ω at every scale (`mho-settings.py --fifty-only`, about 10
minutes under the stock system) instead of at one scale only. On an MHO934 with its recording, a 50 Ω generator then
read as under the stock system from 1 mV/div to 1 V/div, but read double at 2 V/div and above. The recording showed
why: asked for 2, 5 or 10 V/div at 50 Ω, the stock system sets 1 V/div, so no 50 Ω setting exists above it, and OOS
had left the input at 1 MΩ, where a 50 Ω source reads twice its voltage. `mho-dev-69` (`26f58fb8`, 2 December) holds
a 50 Ω channel to 1 V/div at most, as the stock system does. It also gives a record shorter than the screen a deeper
one at the same rate: two and three channels are recorded only at some time bases, so at 2 ms/div CH1 and CH4 had
taken the 10 ms record of 1 ms/div (1 MSa/s × 10 k points) and covered half the screen. On 3 December the MHO934's
owner confirmed all three: 2 ms/div fills the screen with any number of channels, 50 Ω no longer goes past 1 V/div,
and the Average starts over at a new time base or scale. The 50 Ω limit of 1 V/div means about ±4 V across the input
on the eight vertical divisions, so a larger 50 Ω signal needs an external attenuator.

On 30 November the maintainer parked the MHO900 preview: pull request #575 (`mho/preview` into `main`) was closed so
that it cannot be merged by accident, and issue #724 holds the decision, labelled `hold`. The work stays on `oos-mho`,
contributors open their MHO900 pull requests against it, and a new pull request to `main` comes only when the
maintainer decides. The open points listed there are the logic analyser, 50 Ω and a fixed depth, which owners have
not verified; the two ADCs 12 to 14 ns apart at 4 GSa/s; CH3 and CH4 a few per cent low on an MHO934 started without
a recording of the stock cold start; and the extra counter edges on that MHO934.

![Figure 167](figures/flow/mn_7_1_f.png)

*Figure 167. Aligning the two ADCs for 4 GSa/s: the alignment word 0x1020 is written per ADC, selected by bits 19:12 of 0x1014, and the replay had written it only to ADC 1. Since `mho-dev-51` it goes to both ADCs after every setting, which ended the frames triggered on the wrong slope (50 of 50 right at 100 Hz and 1 kHz). The two ADCs still sit 12 to 14 ns apart at 4 GSa/s, differently after every start, so fast edges there are not right yet; the best value differs from start to start, and measuring it at each start, as the stock system does, is still to come (Section 7.1). Script: `scripts_archive/flow_main_b.py`.*

### 7.2 What it means for a DDC and a lock-in

**Better than the DHO:**

1. **Loading your own FPGA logic is safe and fast.** The stock system streams the bitstream from a file at every
   start, and OOS's bring-up already does the same. A custom image therefore needs no flash write, takes about 3 s to
   load, and a power cycle brings back the stock system. On the DHO, an own image needs either a flash write through
   the boot monitor, where one malformed command erases the chip, or JTAG, which loads it into the FPGA alone without
   any flash write but needs a JTAG adapter on the board, as the maintainer uses it (Sections 5.3 and 6.3).
2. **Twice the link.** Eq. (15) with four lanes gives $\Gamma_\text{raw} = 4 \times 500\ \text{MB/s} = 2000$ MB/s per
   direction, roughly 1.6 GB/s after packet overhead by the estimate of Section 5.5.
3. **A much larger fabric**, at least on the Xilinx boards. The XC7K160T has 101,400 LUTs, 600 DSP48E1 slices, 325
   block RAMs of 36 kb (11.7 Mb) and eight GTX transceivers (Kintex-7 data sheet DS180). That compares with 160 DSP
   slices and 3.3 Mb on the XC7Z015. A polyphase DDC at 4 GSa/s needs two real products per sample. At a fabric clock
   of 250 MHz that is 16 samples per clock and 32 DSP slices per mixer: easily accommodated (Figure 168).
4. **Possibly a standard ADC link, but this is uncertain.** OOS's notes assume the ADCs arrive over JESD204, whose
   link layer is standard. Open-source JESD204B link layers exist (for example LiteJESD204B), while Xilinx's own core
   needs a paid licence. The teardown argues against it. The ADCs are the DHO's RT8847IQ, which on the DHO uses LVDS
   lanes with a per-lane eye scan, and the MHO's register set has ADC bit-slip words (0x101c, 0x102c), a feature of
   parallel lanes. The JESD204-like block at 0x20000 could just as well serve the generator's DAC38J82, which is a
   JESD204B DAC (point 6). The LMK04821, a JESD204B clock chip, and its SYSREF line serve either case (Figure 169). This is my
   reading of the evidence, not a finding.
5. **A 50 Ω input** and up to about 1 GHz of bandwidth. The MHO98 is rated 1 GHz with one channel. An unlocked MHO954
   measured about 1080 MHz at −3 dB (forum, Section 7.3). Together with a DDC (Figure 170) that would make an RF lock-in up to
   hundreds of MHz.
6. **An FPGA-driven DAC.** The OOS port has shown that both generators are DDS blocks in the acquisition FPGA. Their
   waveform memories and phase steps sit in its register window, referenced to 250 MHz, and the board's
   microcontroller handles only relays and the DAC's configuration. This was verified on an MHO98: sine, square,
   ramp, pulse, noise and DC from OOS-loaded tables, and both generators together. The FPGA therefore streams the
   generator's samples at 250 MSa/s into the DAC38J82, over JESD204B per the forum's part identification. A custom
   image could drive a two-channel 16-bit output directly, with sub-microsecond latency (Figure 171): a better servo output than
   the DHO's AD9744 path. It needs the generator option, which is standard on the MHO98.

![Figure 168](figures/flow/mn_7_2_a.png)

*Figure 168. An own DDC or lock-in on an XC7K160T board: at 4 GSa/s and a 250 MHz fabric clock a polyphase DDC sees 16 samples per clock and needs 32 DSP slices per mixer, easily accommodated among 600, while 8 GB/s of samples against 2 GB/s of raw ×4 link (about 1.6 GB/s after overhead) still need decimation in the fabric. An own image is only a file, loaded in about 3 s without a flash write, and a power cycle restores the stock system; the FMK230T boards, every unit reported so far, need Fudan's tools (Section 7.2). Script: `scripts_archive/flow_main_b.py`.*

![Figure 169](figures/flow/mn_7_2_d.png)

*Figure 169. The two readings of the MHO900's ADC link: OOS's notes assume JESD204, from the `sysref_reset` line and a block at 0x20004–0x20818, which would allow an open link layer such as LiteJESD204B, while the teardown shows the DHO's RT8847IQ, which uses LVDS lanes with a per-lane eye scan, and the register set has the ADC bit-slip words 0x101c and 0x102c, a feature of parallel lanes. The JESD204-like block could serve the DAC38J82 instead, and the LMK04821 with its SYSREF line serves either case; the note calls this its reading of the evidence, not a finding (Section 7.2). Script: `scripts_archive/flow_main_b.py`.*

![Figure 170](figures/flow/mn_7_2_b.png)

*Figure 170. An RF lock-in on the MHO900: the 50 Ω input, rated to 1 GHz with one channel on the MHO98 and measured at about 1080 MHz on an unlocked MHO954, would with a DDC in an own image make a lock-in up to hundreds of MHz. With no reference input, the reference comes in on a second channel, which halves the rate to 2 GSa/s, or from the scope's own generator (Section 7.2). Script: `scripts_archive/flow_main_b.py`.*

![Figure 171](figures/flow/mn_7_2_c.png)

*Figure 171. A servo through the MHO900's DAC38J82: an own image could drive the two-channel 16-bit output directly with sub-microsecond latency, a better servo output than the DHO's AD9744 path. It needs the generator option, standard on the MHO98, and a JESD204B transmitter in the image (Sections 5.9 and 7.2). Script: `scripts_archive/flow_main_b.py`.*

**Worse than, or no better than, the DHO:**

1. **The toolchain depends on the board.** Production boards (hardware codes 2–7, every unit reported so far) load an
   image for the part "FMK230T". That is not a Xilinx part number, since Kintex-7 has no 230T. The chip is
   relabelled "RIGOL RT6888IF" in the same FFG676 package as the XC7K160T, and a forum member calls it a Fudan part
   that is "1:1 Xilinx compatible" (Section 7.3). The image's header carries a Vivado-style version field
   (`Version=2022.1`), but Vivado has no FMK230T target. Whether a Xilinx-built bitstream would run on it is untested.
   The firmware ships separate images for the two chips, which suggests it would not. Building for it needs that
   vendor's tools. Boards with codes 1
   and 8–11 load images for the Xilinx XC7K160T. The free Vivado edition supports that part (UG973, 2024.2), and so
   does the open openXC7 flow (Section 5.6), which can also decode the stock image if it is unencrypted. Anyone buying
   an MHO900 for gateware work would first want the unit's hardware code (Figure 172); `tools/mho-check.py` reports it under the
   stock system.
2. **The same unknowns as on the DHO:** the FPGA pinout and I/O standards, the ADC configuration, and here also the
   JESD204 parameters. Whether these Kintex-class images are encrypted has not been reported. That matters only for
   reading the pinout from the stock image, not for loading your own.
3. **No reference input.** Rigol's I/O tables list no external trigger input and no 10 MHz reference input or output.
   A lock-in's reference therefore has to come in on an analog channel, which halves the sample rate (2 GSa/s with two
   channels), or come from the scope's own generator.
4. **The same processor and the same ports.** The 100 Mbit LAN and the USB limits of Section 5.7 apply unchanged, and
   so does the processor's computing budget. At 4 GSa/s $\times$ 2 B = 8 GB/s, against 2 GB/s of raw link, continuous
   operation still needs decimation in the fabric.
5. **Unmeasured read rate.** How fast the MHO900 reads records over its ×4 link under OOS is not yet measured. If the
   driver limits it as on the DHO, a software lock-in (Section 5.1; Figure 173) gains little from the wider link.

![Figure 172](figures/flow/mn_7_2_e.png)

*Figure 172. The toolchain by board code: `tools/mho-check.py` reports the hardware code under the stock system; codes 1 and 8–11 carry the XC7K160T, which the free Vivado edition and openXC7 support (openXC7 can also decode the stock image if it is unencrypted), while codes 2–7, every unit reported so far, carry the FMK230T, which needs Fudan's own tools, Procise, whose availability is unknown (Sections 5.6 and 7.2). The design is therefore conditional on the unit's hardware code. Script: `scripts_archive/flow_main_b.py`.*

![Figure 173](figures/flow/mn_7_2_f.png)

*Figure 173. A software lock-in over the MHO900's ×4 link: the stock FPGA still records, stops and then reads, over PCIe Gen2 ×4 with 2000 MB/s raw, but the read rate under OOS has not been measured. If the XDMA driver limits it as on the DHO, to about 280–340 MB/s, the software lock-in of Section 5.1 gains little from the wider link (Section 7.2). Script: `scripts_archive/flow_main_b.py`.*

### 7.3 Official specifications and the forum

**From Rigol's data sheets.** Sources are the [MHO900](https://www.rigol.com/dam/global/downloads/brochures/en/data-sheet/oscilloscopes/MHO900-DataSheet.pdf)
data sheet (DSA46102-1110), pages 6–8, 11–12, 17, 20 and 25–31, and the
[MHO98](https://www.rigol.com/dam/global/downloads/brochures/en/data-sheet/oscilloscopes/MHO98-DataSheet.pdf) data
sheet, pages 6 and 8.

| Model | Bandwidth at 50 Ω, by channel count | Bandwidth at 1 MΩ | Typical ENOB (10 MHz, 100 mV/div) |
|---|---|---|---|
| MHO934 | 350 MHz | 350 MHz | 8.5 |
| MHO954 | 500 MHz (1–2 ch), 400 MHz (3–4 ch) | 500 / 400 MHz | 8.1 |
| MHO984 | 800 MHz (1–2 ch), 400 MHz (3–4 ch) | 500 / 400 MHz | 8.0 |
| MHO98 | 1 GHz (1 ch), 800 MHz (2 ch), 400 MHz (3–4 ch) | 500 / 400 MHz | 8.0 |

All models are four-channel with 16 digital channels.
- **Sampling:** 12 bits at 4 GSa/s with one channel, 2 GSa/s with two and 1 GSa/s with three or four. High-resolution
  mode gives 14 or 16 bits. Bandwidth limits are 20 MHz, 250 MHz or full.
- **Memory:** 100/50/25 Mpts standard on the MHO9x4, and 500/250/125 Mpts with an option or on the MHO98.
- **Generator:** optional on the MHO9x4 (AFG50 or AFG100) and standard on the MHO98. Two channels, 1 GSa/s, 16 bits,
  100 MHz.
- **Bode:** 10 Hz to 30 MHz with the internal generator only. A forum member reports the 30 MHz limit is set in
  software.
- **FFT:** at most 1 Mpts.
- **Interfaces:** one USB 2.0 host port at the front, one USB 2.0 device port at the rear, 10/100 Mbit/s LAN,
  HDMI 1.4, AUX OUT, and USB-C power at 20 V and 5 A.
- **No reference or trigger input:** there is no external trigger input and no 10 MHz reference in or out.

**From the forum.** The threads read were "Rigol MHO98 teardown" (all pages), "Hacking the Rigol MHO900 scope" (all
pages), most of "Rigol MHO98 and MHO900 oscilloscope series", "MHO900 raw data read patch", "Rigol MHO900 fast streaming
(FFT viewer)", and the MHO posts of the OOS thread. Chip markings were read from EEVblog's
[MHO98 teardown photos](https://www.flickr.com/photos/eevblog/albums/72177720330041928) at 1024-pixel width, so small
parts stayed unreadable.

- **The FPGA's identity.** The marking is "RIGOL RT6888IF / FFG676"
  ([photo](https://www.flickr.com/photos/eevblog/54893557790/)). PELL, working from the firmware, calls it a Fudan
  "FM230T" that is "1:1 Xilinx compatible" (MHO98 teardown thread msg6045323, 21 September 2025). dc101 found the
  firmware's mapping of hardware code to image file and identified the RT688 image as Fudan FMK230T (MHO98/MHO900
  thread msg6109421, 22 November 2025). The image's header names the design `little_sparrowIII_top`, version 2022.1,
  built on 2025-09-17. Nothing posted says whether any of the images is encrypted, or how large the K160T images are.
- **Raw data access.** ADB over Ethernet on port 55555 gives a root shell without authentication.
  - Harvs's [mho-speed-patch](https://github.com/harvie256/mho-speed-patch) uses Frida hooks in RAM (Figure 174) to make the
    stock SCPI waveform read use memcpy, which was building its reply byte by byte. It reaches about 10.8 MB/s on the
    built-in 100 Mbit LAN and 28.5 MB/s through a USB 2 gigabit Ethernet adapter (msg6347740, msg6347830).
  - His [mho-spectrum](https://github.com/harvie256/mho-spectrum) tap goes further. It hooks the arm and capture-done
    functions and copies records straight out (Figure 175): 35.2 MB/s over the same adapter, i.e. 17.5 records per second at
    1 Mpts on one channel and 8.8 on two (msg6357886).
  - The stream has gaps: a 1 Mpts record at 50 MSa/s covers 20 ms and arrives about every 62 ms, so about a third of
    the time is observed.
  - mdilab reports that the FPGA's path into memory moves at most 1 Mpts continuously and min/max-decimates beyond
    that (msg6385433).
  - These figures agree with the USB 2 cap of Section 5.7, on the same main board.
- **Bandwidth and filtering.** mdilab reports that the model bandwidth is set by a FIR filter loaded into the FPGA,
  with a 1.6 GHz coefficient set present, and that the analog path is down about 13 dB at 1.6 GHz (msg6385433). This
  matches the FIR block OOS sees the stock system use (Section 7.1). Ivan7enych measured about 1080 MHz at −3 dB on
  an unlocked MHO954 with one channel, about 700 MHz with two (hacking thread msg6171949, msg6171963). Whether the
  FPGA filters before decimating at lower sample rates is not known. One poster says there is no anti-alias
  filtering, which mdilab's FIR report partly contradicts.
- **Options and licences.** The licence key derives from the FPGA's DNA value. Option unlocking exists both as a paid
  patched app and as a free key-generation script, and every MHO900 shares the same hardware.
- **Custom gateware.** None has been reported for the MHO900. Nobody discusses lock-in, I/Q demodulation, DDC or a
  frequency-response analyser on it.

![Figure 174](figures/flow/mn_7_3_a.png)

*Figure 174. Harvs's mho-speed-patch on the stock MHO900 firmware: Frida hooks in RAM make the stock SCPI waveform read use memcpy instead of building its reply byte by byte. It works, reaching about 10.8 MB/s on the built-in 100 Mbit LAN and 28.5 MB/s through a USB 2 gigabit Ethernet adapter (Section 7.3). Script: `scripts_archive/flow_main_b.py`.*

![Figure 175](figures/flow/mn_7_3_b.png)

*Figure 175. Harvs's mho-spectrum tap: it hooks the stock arm and capture-done functions and copies records straight out, 35.2 MB/s over a USB 2 gigabit adapter, i.e. 17.5 records per second at 1 Mpts on one channel and 8.8 on two. The stream has gaps: a 1 Mpts record at 50 MSa/s covers 20 ms and arrives about every 62 ms, so about a third of the time is observed (Section 7.3). Script: `scripts_archive/flow_main_b.py`.*

**What this means.** A software lock-in on the MHO900 is possible today, without OOS, through Harvs's tap (Figure 176): records
of at most 1 Mpts, about a third of the time observed, the reference on a second channel at 2 GSa/s. Gap-free
demodulation needs a custom image. That in turn needs a K160T board for Vivado or the open flow, or Fudan's tools for
the FMK230T, plus the same reverse engineering of the ADC and clock set-up as on the DHO.

![Figure 176](figures/flow/mn_7_3_c.png)

*Figure 176. A software lock-in on the MHO900 through Harvs's tap, possible today without OOS: signal and reference on two channels at 2 GSa/s each, records of at most 1 Mpts with about a third of the time observed, demodulated on a computer. Gap-free demodulation needs a custom image (Section 7.3). Script: `scripts_archive/flow_main_b.py`.*

## 8. What to watch for

- **Hardware tests of the stock FPGA units:** the Bode I/Q unit (`09-bode-iq.md`), the position of the FIR relative
  to the decimator (`02-hires-fir.md`, test 4) and hardware averaging (`01-hw-averaging.md`). Segmented memory with
  timestamps (`03-segmented-timestamps.md`) works on the yottabyte unit (its section 8; Section 2.3, item 7). The
  yottabyte tree tracks the verification of FPGA units in its issue #121.
- **Changes to `dsp/src/bode.rs` and `ui/src/ui/bode.rs`** in either tree: integration time, averaging, autoranging,
  rate and bandwidth-limit control.
- **Any custom bitstream, JTAG finding or pinout extraction** in either forum thread or tree.
- **The yottabyte fork's private netlist work:** whether the withheld pin map and PL clock structure (task 0071) are
  published, whether the analysis repository or its bitstream tool becomes public, and any custom bitstream from
  the "FPGA firmware" work announced on 20 November and parked on 23 November (Section 6.3).
- **The FPGA coordination:** the hardware write-up fumingcaps offered, the GitHub discussion the maintainer opened on
  25 November ("stock and own FPGA images"), and any answer to the forum's proposal of a separate repository for the
  FPGA work (msg6414165; Section 6.3).
- **Waveform persistence in the FPGA for the ordinary scope mode:** a persistence histogram built in the gateware of
  the mainline image or a fork. It is the first feature of the yottabyte fork's plan for an open FPGA design
  (Section 6.3), and probably the way the stock firmware reaches its rated waveform rate. Upstream is the likely
  place for it, so it is not a priority of our plans. When it appears, the MCA's persistence map in the FPGA
  (`MCA_implementation_plan.md`, Section 6) and the spectrum analyser's density map (`RTSA_implementation_plan.md`,
  Sections 5 and 7) should reuse it rather than be written apart.
- **The maintainer's own FPGA test images** (msg6412633, msg6413267): whether the sources are published, whether the
  lane alignment holds across power cycles, when the images reach OOS beyond a local build, and whether a streaming
  or DDC path appears. A continuous stream at 575–752 MiB/s is 301–394 MSa/s of 16-bit samples, which alone would
  make a gap-free software lock-in possible (Section 5.1; Figure 177).
- **The DHO1000 port** in `Mandarancio/oos` (branch `dho1000`): the FPGA start, which chip it is, and the first run as
  OOS code.
- **The generator path:** whether the table RAM can be written while the output runs, whether the BAR write pause is
  dropped or shortened, and anything on the destination of the unused XDMA host-to-card channel.
- **The generator's real quality:** any spectrum-analyser measurement of an S model's output (harmonics, spurs, noise
  density), and where the DAC clock on the generator connector comes from. The parts allow about −60 to −70 dBc and
  −150 dBc/Hz; Rigol specifies −40 dBc and an S/N of 40 dB (Section 5.11).
- **The ADC with a clean source:** a filtered external sine at 1–50 MHz on several ranges, which would give the
  scope's own harmonics and settle the source of the excess noise at 50 MHz (Section 5.13).
- **The MHO900 port** (dekajoule `mho-dev-*` tags, issues #4, #248, #491, pull request #575): the JESD204 link and the
  ADC set-up, which are replayed rather than understood, the ADC alignment measured at each start, the measured read
  rate over ×4, the identity of the "FMK230T" part and its tools, and anything on the Bode block at 0x5000
  (Section 7).
- **Whether the yottabyte fork keeps going.** Its last push was on 2026-11-25, with release v0.2.2, while
  dekajoule/oos pushes daily. On 28 November its author sent a fix to dekajoule/oos from a fork of it (pull request
  #659, merged).

![Figure 177](figures/flow/mn_5_1_d.png)

*Figure 177. A gap-free software lock-in fed by an own image's continuous stream: the maintainer's test images stream up to 575 MiB/s on the stock two lanes and 752 MiB/s on four (Section 6.3), i.e. 301–394 MSa/s of 16-bit samples, which alone would make a gap-free software lock-in possible (Section 8). By the estimate of Section 5.1 the demodulator on the RK3399 handles more than $10^9$ samples/s. Script: `scripts_archive/flow_main_a.py`.*

## 9. Baseline for change tracking

Repository state as read on 2026-11-22 (UTC):

| Tree | `main` head | Head commit time (UTC) | Newest tags | Open issues + PRs | Stars / forks | Last push |
|---|---|---|---|---|---|---|
| dekajoule/oos | `1e509229dbe2` | 2026-11-22 03:43 | `mho-dev-7` (2026-11-22), `v0.1.15` (2026-11-21) | 31 | 192 / 13 | 2026-11-22 03:43 |
| yottabytesolutions/oos | `dd5bb013b117` | 2026-11-18 21:23 | `hard-fork-20261117`, `kernel-base-6.12.115`, `v0.1.13` (2026-11-15) | 37 | 2 / 0 | 2026-11-19 20:57 (feature branches) |

The MHO900 work sits on dekajoule tags, not on `main`: `mho-dev-7` is commit `634ef209` (2026-11-22 01:12 +0100).
The owners' probe issues stood at 29 comments (#4, MHO954 and MHO98), 18 (#248, MHO934) and 4 (#491, MHO98), last
updated 2026-11-22 00:16 UTC.

The trees share history up to `15b819e2` (2026-11-16 16:11 +0100). Since then dekajoule/oos has added 443 commits
and yottabytesolutions/oos 514.

Forum threads as read on 2026-11-21:

| Thread | Pages | Posts | Last post |
|---|---|---|---|
| OOS – an open operating system for the Rigol scopes | 7 (25 posts per page) | 166 (opening post + replies #1–#165) | reply #165 by Mar.S., 2026-11-21 02:52 forum time, msg6410241 (the 0.1.15 GitHub release lacks firmware images) |
| Hacking the Rigol DHO800/900 scope | 184 (25 posts per page; last page `.../4575/`) | 4589 | reply #4588 by Randy222 (a 3D-printed fan mount), msg6410027, shown as "Yesterday 05:19 pm"; by message order 2026-11-20 |

Message numbers are the reliable markers for change tracking. The forum shows relative dates in its own time zone.

State of 2026-11-23, when the forks were compared:
- dekajoule `main` was at `67fac1b2` (2026-11-23 15:41 UTC), and the MHO work at tag `mho-dev-30` (`e71a63d1`,
  2026-11-23 21:45 +0100).
- The yottabyte fork's last public commit was still from 2026-11-19.
- dekajoule/oos had 14 forks. The yottabyte tree had none.
- The probe issues stood at 51 new comments since 22 November (#4), 22 (#248) and 62 (#491).

State of 2026-11-24, at the next comparison:
- dekajoule `main` was at `fdf88335` (2026-11-24 20:32 UTC), and the MHO work at tag `mho-dev-53`
  (2026-11-24 22:06 +0100). Pull request #575 was open for the MHO acquisition preview.
- yottabytesolutions `main` was at `425470a3`, its release v0.2.1. Tag v0.2.0 is at `4ccfda17`.
- dekajoule/oos had 16 forks; the new ones are `MichaDit/OOS-DHO800-900` and `hp197/oos`.

State of 2026-11-25:
- dekajoule `main` was at `917676d4` (2026-11-25 10:50 UTC), with no new `mho-dev` tag after `mho-dev-53`. Pull request
  #575 was still open; its branch `mho/preview` is at `7358cc74`.
- yottabytesolutions was unchanged at `425470a3` (v0.2.1).
- The fork `jlpoltrack/oos` has been deleted. `Mandarancio/oos` added a bench harness on its `dho1000` branch
  (`71146613`).
- The OOS thread had 8 pages and 197 posts. The last read was reply #196 by fumingcaps, msg6412249, shown as "Today at
  09:51:02 am" on 2026-11-25.

State of the evening of 2026-11-25:
- dekajoule `main` was at `2ef7ea13` (21:16 UTC), 80 commits after v0.1.15. No new release or `mho-dev` tag.
- yottabytesolutions was at `18d31638` with release v0.2.2.
- The OOS thread had 9 pages and 201 posts. The last read was reply #200, msg6412673.

State of 2026-11-26, read after 02:26 UTC:
- dekajoule `main` was at `4eac59e1` (2026-11-26 02:26 UTC), five commits after `2ef7ea13`, all display and trigger
  fixes (pull requests #596, #597, #598, #600 and #602; #597 closes issue #581, a frame triggered on the wrong slope).
  Open were pull requests #599 and #601 and issue #578 (glitches while waiting at 1 ms/div). There was no new
  release: the newest MHO test build was still `mho-dev-53`, pull request #575 was open on `7358cc74`, and `mho/port`
  (`519a739e`) and `oos-mho` (`028ebba1`) had not moved since 2026-11-24.
- yottabytesolutions was unchanged at `18d31638` (v0.2.2). Its pull requests #197 (CPU clock floors) and #225 (I/O
  design) were closed unmerged on 2026-11-25 at 23:12 UTC, because their content had shipped in v0.2.2.
- dekajoule/oos had 15 forks and 197 stars, with no new fork; `Mandarancio/oos` `dho1000` was unchanged at
  `71146613`.
- The OOS thread had 9 pages and 202 posts. The last read was reply #201 by RubiRod, msg6412861 (XY mode on the
  fork's 0.2.1). The hacking thread ended at reply #4590 by Randy222, msg6411353 (2026-11-24, about options).
- Nothing about own FPGA images, the pin map or open gateware. GitHub's web pages, among them the discussions, could
  not be reached for this check; its API could.

State of 2026-11-26, read at 20:09 UTC:
- dekajoule `main` was at `090f5670` (2026-11-26 15:03 UTC), 14 commits after `4eac59e1`, and release v0.2.2 came
  out at 15:18 UTC, the first since v0.1.15. Its notes credit many waveform-rate changes to fumingcaps' fork: oos-ui
  built for the Cortex-A53 cores, the acquisition thread at real-time priority, Average, Peak, High res and zoom drawn
  on the four drawing cores, short time bases interpolated in fixed point, and the GPU helper allowed on every core.
  The rear USB port can be a network link (off by default); the USBTMC function was taken out again until OOS has a
  USB product ID of its own (pull request #615; Section 5.7). Hardware segments use the lower 256 MiB again. A known
  issue: after a STOP at 10 M to 125 M points, `:WAVeform:MODE RAW` sometimes answers the 3600 points of the screen.
- New issues were #618 (CPU compositing beats the GPU path with several channels) and #611 to #613 (installation).
  The only open pull request was #575, still on `7358cc74`; there was no `mho-dev` tag after `mho-dev-53`, and
  `mho/port` and `oos-mho` had not moved since 2026-11-24. Issue #4 received the first stock map of an MHO954
  (Section 7.1).
- Discussion #586 was readable this time: eight questions, among them question 5 on stock and own FPGA images and how
  FPGA work is coordinated. The weekly "scout" script that listed news from the forum and forks stays paused. One
  reply, by ichnograph (the yottabyte fork's author) on 26 November, promises a fuller answer later.
- yottabytesolutions was unchanged at `18d31638` (its v0.2.2). dekajoule/oos had 15 forks and 201 stars;
  `Mandarancio/oos` `dho1000` was unchanged at `71146613`.
- The OOS thread had 9 pages and 204 posts. Reply #202 by dj2280, msg6413267 (26 November, 13:26 forum time, edited
  14:00), sets 0.2.2 against fumingcaps' v0.2.1 (ahead in 14 of 18 views) and reports the state of the own FPGA
  images (Section 6.3) and of the MHO900 (Section 7.1). Reply #203 by rdtsc, msg6413403 (16:00 forum time), fixes the
  image build (pull request #617) and reports the generator's edge shapes (Section 5.4). The hacking thread had one new
  post, reply #4591 by Wolffy, msg6413549, about options lost after a firmware update.

State of 2026-11-26, read at 22:45 UTC:
- Neither tree had moved. dekajoule `main` was still at `090f5670`, the repository's last push was at 15:04 UTC, and
  its branches `main`, `mho/port`, `mho/preview` and `oos-mho` stood where they had at 20:09. No issue or pull request
  had changed since then; v0.2.2 was still the newest release and `mho-dev-53` the newest MHO test build.
  yottabytesolutions was at `18d31638`, last pushed on 2026-11-25 at 18:39 UTC.
- dekajoule/oos had 15 forks and 201 stars, with no new fork. Discussion #586 had no reply after ichnograph's.
  Discussion #588, a newcomer's questions about stock firmware updates and going back to stock, was answered by the
  maintainer on 26 November and is where issues #611 to #613 came from. The yottabyte fork's four discussions were last
  active on 17 November.
- The OOS thread still had 204 posts, ending at msg6413403. The hacking thread had two new posts, reply #4592 by stj
  (msg6413607) and reply #4593 by ygi (msg6413635), both about the stock firmware's option licences after reply #4591.
  Nothing concerned own FPGA images, the pin map or open gateware.

State of 2026-11-27, read at 00:31 UTC and unchanged at 01:15 and 03:04 UTC (no commit, release, issue, pull
request, discussion or forum post in between):
- dekajoule `main` was still at `090f5670`, with no push since 15:04 UTC on 26 November, no new release and no
  `mho-dev` tag after `mho-dev-53`. One new issue: #619, "Probe: DHO1074", opened at 00:10 UTC by thmjpr, a request
  for DHO1000 support with a platform-probe archive attached, not yet answered (Section 6.3). Open issues and pull
  requests: 32. dekajoule/oos had 15 forks and 201 stars.
- yottabytesolutions was unchanged at `18d31638`. Neither repository's discussions had new activity.
- The OOS thread had 205 posts. Reply #204 by RubiRod, msg6413669 (26 November, 23:06 forum time), answers the
  maintainer's comparison of 0.2.2 with the yottabyte fork's release. In XY mode on a demo track, their status window
  showed 10–12, 18–24 and 29–34 waveforms/s for fumingcaps' v0.2.2 against 7–9, 11–14 and 13–16 for upstream's 0.2.2
  at 5, 2 and 1 ms/div, where the maintainer had measured equal rates (msg6413267). The window also showed a percentage
  (87, 75 and 40 % against 63, 51 and 25 %) that the post does not explain. The frozen trace with the status "WAIT"
  did not recur on 0.2.2, and depths of 50 M points and more still fail (Section 2.3, item 8). The hacking thread had
  no new post after reply #4593.

State of 2026-11-27, read at 15:55 UTC:
- dekajoule `main` was at `4564adfb` (14:16 UTC), twelve commits after `090f5670`, and release v0.2.3 came out at
  14:41 UTC. The changes in it:
  - Records at slow time bases no longer wait for a second record, and the next record is armed while the last is
    prepared for the screen (Section 5.1).
  - Deep records after a STOP are whole again (#47; Section 2.3, item 8).
  - A stalled record transfer now ends after 1 s instead of 10 s, through xdma.ko's `c2h_timeout=1`; the loop then
    sets the acquisition up again and counts `dma timeouts` in `:SYSTem:STATe?` (`docs/protocols/fpga-boot.md`).
  - Display > Dots gained Auto, and power off and updates leave the card and the USB stick clean.
- ADR 0083 (#623) makes the per-sample loops kernels, with portable references and per-family fast versions
  (Sections 5.15 and 6.3).
- Eight feature issues, #628 to #635, came from one user's list of software features (msg6413841). Among them are
  ERES (#631; Section 2.3, item 4), triggers on math traces and FFT bins (#633; Section 5.15) and a binary TCP stream
  for ngscopeclient (#635; Section 5.7). Issue #622 is about the boot card.
- Open issues and pull requests: 40. dekajoule/oos had 203 stars and 15 forks. Issue #619 (DHO1074) had no answer
  yet, and there was no `mho-dev` tag after `mho-dev-53`.
- yottabytesolutions was unchanged at `18d31638`. Neither repository's discussions had new activity.
- The OOS thread had 217 posts, with replies #205 to #216 (msg6413823 to msg6414083):
  - #205: the maintainer said his comparison of 0.2.2 with v0.2.1 had counted pictures a second (31 to 33 on both),
    not the waveforms a second of RubiRod's table.
  - #206: a user's list of software features.
  - #207: a user found the Bode options of 0.2.2 working with a UNI-T UTG962 over USB (Section 3.3).
  - #208: RubiRod gave the steps that reproduced #47.
  - #209 and #213: fumingcaps explained the percentage as the capture duty cycle, with about 7 ns per sample and
    0.7 ms per batch of read-out (Section 5.1).
  - #215: the maintainer announced 0.2.3 with the measured rates and shares.
  - #216: rdtsc traced a `drm_mm` warning at every kexec install to the boot logo's memory reservation, which they
    found harmless.
- The hacking thread had two new posts, #4594 by Randy222 and #4595 by stj, about stock firmware versions and backing
  up the settings.

State of 2026-11-28, read at 16:58 UTC:
- dekajoule `main` was at `30b668a9` (16:50 UTC), thirteen commits after `4564adfb`. There was no new release after
  v0.2.3 and no `mho-dev` tag after `mho-dev-53`. The changes:
  - A STOP's grace is used up only by the looks at the frame count, and arming ahead has a test of its default
    (#653). xdma is loaded with the 1 s C2H timeout also where `xdma.params` is not allowed (#654).
  - The kernel console runs at 1.5 Mbaud, with the PMU IO domain set before it starts, so the first text reaches the
    screen about 1.6 s sooner (#644, #649). The change comes from rdtsc's patches (reply #218 below).
  - USB WLAN adapters with the RTL8821AU or RTL8811AU get the rtw88 driver of Linux 6.18.63 as modules beside the
    6.12 kernel (#641).
  - Dots Auto marks the samples of a deskewed channel on its line (#650). The rest are fixes to the stored settings,
    the update lock, the firewall and the tools.
- Pull request #659, the update-lock fix, came from ichnograph, the author of the yottabyte fork, through
  `ichnograph/oos`, a fork of dekajoule/oos created at 15:43 UTC. It was merged at 16:43 UTC. The yottabyte fork
  itself was unchanged at `18d31638`.
- New issues and pull requests:
  - #656: in Auto, a sine of about 5 Hz at 0.2 and 0.5 ms/div left a DHO804 in WAIT, with every frame left out. OOS
    checks in software that each frame has its edge at the trigger point. Here the slope needed about 40,000 samples
    to leave the hysteresis band, more than the 16,384 samples of the slow-edge rule (#580). Pull request #662 (open)
    adds a third rule for slopes slower than the hysteresis span.
  - #643 (a zstd initramfs) and #645 (the boot logo's memory reservation) came from rdtsc's posts, and #646 (the
    Default key loads a chosen set-up) from emoned's. #661 is a host test that fails on a computer with Bluetooth of
    its own.
- Issue #47 was confirmed fixed on a DHO804 and closed. Issue #563, the raw read after a STOP, is still open, now with
  measurements and a cause (Section 2.3, item 8; Section 6.1). In issue #578, a DHO804 with 0.2.3 still showed
  mirrored traces from frames triggered on the other slope, with mains hum on a hand-held probe at 0.5 and 1 ms/div.
  Issue #619 (DHO1074) had no answer yet.
- The MHO900 preview branch `mho/preview` (pull request #575) took in `main` twice and moved from `7358cc74` to
  `2af43aaf`, with the xdma timeout built for both families. `oos-mho` gained one commit, `4a22b134`: a failed
  generator setting is tried again, and the generators go off with the acquisition. `mho/port` stayed at `519a739e`.
  In issue #248 the MHO934 owner found that the stock counter's threshold follows the trigger level (Section 7.1).
- Open issues and pull requests: 45. dekajoule/oos had 203 stars and 16 forks. Neither repository's discussions had
  new activity, and `Mandarancio/oos` `dho1000` was unchanged at `71146613`.
- The OOS thread had 223 posts, with replies #217 to #222 (msg6414165 to msg6414405):
  - #217: zrq proposed a separate repository for reverse engineering or redeveloping the FPGA image, with research
    results shared before an own image is usable (Section 6.3). Nobody had answered.
  - #218: rdtsc measured the boot of a DHO924S. U-Boot reads the image from the card at about 10.5 MB/s
    (0.92 s + 0.095 s per MB), the console at 115200 baud takes 1.7 s of the 3.0 s from the kernel's start to the
    screen console, and the Rigol logo is missing because U-Boot writes no `video,clock`. With three patches against
    v0.2.3, the kernel's messages reached the screen 6.3 s after power-on instead of 8.4 s.
  - #219: rdtsc found that stock firmware 00.01.05.00.03 changes only two applications against 00.01.05.00.02, so
    its FPGA image is the same (Section 6.2).
  - #220: dj2280 announced a Discord server for OOS (Section 6.3).
  - #221: dj2280 filed rdtsc's findings as issues #643 to #645 and asked for a signed-off pull request.
  - #222: emoned reported faults of the floating measurement window.
- The hacking thread had 4601 posts on 185 pages, with replies #4596 to #4600 (msg6414245 to msg6414527) about the
  firmware versions. wond3r found the option unlocks still working on 00.01.05.00.03 and posted its release notes.

State of 2026-11-30, read at 02:17 UTC (the repositories only; the forum threads were not read):
- dekajoule `main` was at `7c184205` (2026-11-29 19:23 UTC), thirteen commits after `30b668a9`, with no release after
  v0.2.3. The changes:
  - The two NEON loops of the drawing code (column minimum and maximum, and the extremes of one channel's read-out
    words) moved unchanged into the DHO family's kernel table of ADR 0083, each held to a portable reference in
    `oos-dsp`; the comparison found all 276 pictures, 12,460 register lines and 40 live-run cases equal (#674). CI now
    builds the GPU helper and compares its pictures with the CPU's on an arm64 runner, the only job in which the NEON
    kernels are tested against their reference (#675, #687, ADR 0087 proposed).
  - The GPU helper writes each map texture whole for its first eight uploads, so Panfrost moves it to linear storage
    and later band uploads become plain copies. On a DHO924S with four channels at minimum persistence the upload went
    from 12 to 24 ms to 1.7 to 2.0 ms a frame and the GPU time of a panel picture from 22 to 47 ms to 10.6 to 12.2 ms,
    so pictures no longer arrive late (#673).
  - The phase measurements read in (−180°, 180°], as on the stock firmware. The delay is taken to the edge of B nearest
    the first edge of A; when that edge of A lies near the start of the record, the edge of B before it is outside the
    record and the one after it is taken, so the same phase read −66° or +294° from capture to capture (#684, from
    #665). Large records of two channels are measured in turn, so the second channel's values no longer stay "not
    available" (9.9E37 over SCPI) while the scope runs (#685, from #672).
  - `unsafe` code may stand only in the 26 files that `tools/unsafe-files.txt` names (#666, ADR 0086 proposed).
  - An empty Allowed list (`net.allow`) now admits this network only: loopback, the USB cable, link-local addresses,
    the IPv4 networks on the scope's links (/16 or longer, or inside 10.0.0.0/8 or 172.16.0.0/12) and the IPv6 prefixes
    on the link. Up to 0.2.3 an empty list loaded no firewall, and with IPv6 on the web remote with its update page,
    SCPI and VXI-11 answered from wherever the scope's IPv6 prefix is routed (#679, ADR 0089 proposed, #680). oos-ui's
    own second check follows the same rule (#686). A scope on a routed lab network reached from another subnet needs
    that subnet in Allowed; every address takes `0.0.0.0/0 ::/0`. The firewall part ran on a DHO924S on 29 November.
  - IPv6 off, the default, now switches IPv6 off on every interface but loopback. Before, the kernel still made EUI-64
    link-local and SLAAC addresses from the MAC address, which OOS derives from the SD card's CID, so the global
    addresses carried an identifier of the card (#681; run on a DHO924S on 29 November).
  - The rest are test and tool fixes: a test of the acquisition loop no longer feeds another test's drawing workers
    (#669), and `device-test.py` asks the unit whether its generator is fitted (#670).
- MHO900 test builds `mho-dev-55` to `mho-dev-59` came out between 28 November 22:47 and 29 November 21:27 UTC, on
  `mho/preview` at `612c8775`, 29 commits after `2af43aaf`, of which 7 are MHO900 commits, 5 merges and 17 commits of
  `main`. `mho-dev-55` took the counter's threshold words back to 0x8080 after `mho-dev-54` had tried the trigger
  level's code; `mho-dev-56` to `mho-dev-58` calibrate the ADCs' data lines, first opt-in and from `mho-dev-58` at every
  start; `mho-dev-58` and `mho-dev-59` move the trigger point in the record with the horizontal position; a docs commit
  says how others can work on the MHO900 through the branch `oos-mho` (Section 7.1). Pull request #575 stays open.
- Proposed records: ADR 0088 (#677, one plan per screen step for acquisition and drawing) and ADR 0090 (#678, an FPGA
  image's ID read before any write; Section 6.3), both from ichnograph, and ADR 0091 (#683) on module index files.
- New issues and pull requests:
  - #663: measurements on a clipped trace give no sign of it (Section 5.10). #664: the Math FFT has no centre and span
    (Section 5.15).
  - #671 and #690: in Average the measurements read the newest frame, and a new view keeps the old average; pull
    request #691 restarts it.
  - #667, with the closed pull request #668 as a sketch: driving a USB TinySA Ultra from OOS. Pull request #692 turns
    busybox's flock on, so that the bench power tool can hold the update lock.
- Open issues and pull requests: 58. dekajoule/oos had 206 stars and 16 forks. yottabytesolutions was unchanged at
  `18d31638`, last pushed on 25 November.
- Read again at 06:30 UTC: neither tree had moved, and `mho-dev-59` was still the newest MHO900 test build. The only
  new item was pull request #693, the second half of #692: the bench power tool power-cycles the scope through OOS's
  own Restart, with no switched outlet. dekajoule/oos had 208 stars and 59 open issues and pull requests.
- Read again at 16:36 UTC:
  - dekajoule `main` was at `89fdbe1b` (12:44 UTC), seven commits after `7c184205`:
    - The software Average starts over after a Clear and at a new time base, delay, zoom, vertical scale, offset or
      channel, and weighs the $k$-th record $1/k$ up to the set count $N$ of averages, a plain mean, and $1/N$ after
      it, as the stock
      firmware does on a DHO804; a new trigger level keeps the average. Before, a record of the old view started the
      average at full weight and faded at $1/N$ a record, so at Average 128 the old trace stayed for seconds (40 % of
      the picture 0.6 s after a change from 1 to 0.1 ms/div). An FPGA-averaged frame counts as a whole average (#691,
      from #671 and #690).
    - In Auto a frame whose slope is too slow to leave the hysteresis band within 16,384 samples of the trigger point
      now counts as at the trigger point when the whole span stays within 1.5 times the hysteresis of the level and the
      mean of its last quarter lies past that of its first quarter, in the trigger's direction, by a fiftieth of that
      band. On a DHO804, 4.9 to 5.1 Hz sines at 0.2 and 0.5 ms/div gave 5 records a second instead of none (#662,
      closing #656).
    - AC or GND coupling or the 20 MHz limit on one channel no longer switches the fast drawing path and its workers
      off for all channels, because the front end applies them before the ADC. Before, four channels with one
      AC-coupled gave 11 pictures a second with about 90 % of the frames dropped; on a DHO924S about 960 frames a
      second now pass the fast path with CH3 on DC, AC, GND or the 20 MHz limit alike (#696).
    - Kernel patch 0013 gives the boot logo's memory back when no display shows it (432 KiB on a DHO804, 212 KiB on a
      DHO924S), which also ends the `drm_mm_takedown` warning at every kexec install (#689, closing #645).
    - The image's busybox has `flock` again, so the bench power tool can hold the update lock over SSH; the lock ran on
      a DHO924S with a stand-in outlet (#692, ADR 0092 proposed).
    - The Bluetooth and WLAN pages take the stick's presence from the 2 s look that feeds the top bar, which fixes the
      host test of #661 that failed on computers with Bluetooth of their own (#688).
    - ADR 0088 (#677, proposed) sets one plan per screen step for acquisition and drawing and one pass over a record's
      codes, with a measured basis in `docs/draw-pipeline-plan.md`: on a DHO804 the deposit is 74 to 95 % of a record's
      CPU time and the decode 5 to 25 %.
  - `mho-dev-60` (09:19 UTC) sends the front ends only the registers that change, aimed at the relay clicks; not yet
    run on a unit (Section 7.1).
  - Open pull requests of note: #697 and #700 on the spectrum's accuracy and timing (Section 5.15), the revised
    ADR 0090 (#678) and #698 on the PCIe link at a kexec update (Section 6.3), #716 and #713 on measurements and the
    software average in Average mode, and a set of update, storage and boot hardening (#702 to #712).
  - Open issues and pull requests: 69. dekajoule/oos had 209 stars and 16 forks. yottabytesolutions was unchanged
    at `18d31638`.
- Read again at 20:51 UTC (commits read in full; pull requests from their descriptions and comments):
  - dekajoule `main` had not moved from `89fdbe1b`, and yottabytesolutions not from `18d31638`.
  - `mho-dev-61`, `mho-dev-62` and `mho-dev-63` came out on `oos-mho` (18:10 to 20:00 UTC): the trigger kept inside
    the record, the power frames to try by hand, the logic analyser set after every new setting, and a deeper record
    for a far horizontal position. The MHO900 preview is parked: pull request #575 closed, issue #724 (Section 7.1).
  - Average: pull request #713 lets the drawing workers take frames only once the average has reached its count, so
    with fast drawing it fills at its count and not many records later, and another mode chosen while stopped
    restarts it. Pull request #716 (from #671) makes the measurements, `:WAVeform:DATA?` and the stopped picture read
    the average of the native records, aligned at the trigger point, and limits the depth in Average to 1 M points,
    because above that the screen gets min/max pairs from the FPGA's compression. The stock DHO804's limits in
    Average are 10 M with one channel and 1 M with two or four. On a DHO804 with a 14 mVpp sine at 2 mV/div, Pk-pk
    read 13.98 to 13.99 mV at Average 16 and 13.92 mV at Average 128, against 14.11 to 14.15 and 13.94 to 13.97 mV
    under the stock firmware; with the input open at 1 µs/div the noise's Pk-pk fell from 0.20 mV in Normal to
    0.04 mV at Average 16 and 0.035 mV at Average 128.
  - Spectrum: #697 and #700 were revised after review (Section 5.15).
  - Update path, all host-tested unless said: #698 takes the FPGA link down before a kexec start (on a DHO804, 10 of
    10 kexec installs clean with an own FPGA image against "FPGA did not appear on PCIe" in 2 of about 8 before; with
    the stock image the link came up but C2H timeouts remained, hence a warm restart after every kexec install);
    #702 bounds the kexec payload against the hardware watchdog (90 MiB ceiling, a warning above it); #703 stages a
    signed image in the rollback slot so that only the header crosses the kexec jump (proposed ADR 0094; payload
    47.4 MB against 94.6 MB for a 47.3 MB package, computed); #704 reconciles an install cut by a power failure.
  - Robustness, host-tested: #705 stops acquisition when oos-ui's resident memory stays above 2048 MiB (warning at
    1536 MiB); #706 and #707 bound roll's queue and recover the C2H readers before a reconfiguration; #710 to #712
    check the card's identity, bound raw card writes and stage calibration files; #714 and #715 make tests wait on
    events and keep the start-up setup until it has run unchanged for 60 s; #718 to #723 fix indexed
    `:MEASure:CLEar`, the trigger interval after a Force, the I2C trigger's direction, USB decoding at a cut SYNC,
    GPIO errors and the Memory row's applied depth.
  - #682 (stable IPv6 addresses on every image through a `macaddr` parameter of the Ethernet driver, and name
    servers from router advertisements) ran on a DHO924S on 29 November and was marked unit-tested, not yet merged.
    In #622 the SDR104 card-mode trial worked on a DHO804, but a crash during an SDR104 session left the card at
    1.8 V and the unit on a black screen until a power-off, so the planned pull request turns panic restart off
    there.
  - New issues: #717 reports that OOS builds and passes its checks on WSL 2 with eight fixes to the steps; among them,
    a Windows program that opens `localhost` waits about 2 s a connection because Windows tries `::1` first and
    oos-ui on a computer listens on IPv4 only (29 to 66 ms through `127.0.0.1`). #725 asks the maintainer to choose a
    crypto library for WPA3, where wolfSSL would put the `wpa_supplicant` binary under GPL-3.0.
  - Open issues and pull requests: 77. dekajoule/oos had 209 stars and 16 forks.
- The forum threads, read at about 21:05 UTC on 30 November (every new post in full):
  - The OOS thread had new replies from msg6414859 to msg6416447 (reply numbers as of 1 December: #223 to #230).
    RubiRod confirmed that the memory works in every mode under 0.2.3 (issue #47) and that Dots Auto runs at the
    speeds of the maintainer's table (#224). Svyatoslavx asked for more than 200 points and free frequencies in Bode,
    enough to measure a quartz crystal (#227); a one-line request of theirs for USB control of an Owon generator in
    Bode (msg6415367) was later removed from the thread. emoned and W4R suggested a loadable per-instrument SCPI script
    or template for external generators (#225, #226). fumingcaps wrote that they are re-integrating their fork and the
    FPGA firmware (#228, Section 6.3). rdtsc reported that OOS builds and passes its checks under WSL 2 on Windows
    (#229, issue #717), and tsaG bought an MHO934 to contribute (#230).
  - The hacking thread had 4615 posts on 185 pages, with replies #4601 to #4614 (msg6414813 to msg6415695). They are
    help with the option-unlock tool under the stock firmware and a request that the stock firmware remember the Zoom
    setting of the horizontal knob; one reply repeats, without a source, that a vertical offset fault would need a
    change to the FPGA code (#4612). Nothing in them bears on a DDC or a lock-in.

State of 2026-12-01, read at 18:45 UTC (all 35 commits on `main` and the 3 on `oos-mho` read in full, messages and
diffs):
- dekajoule `main` was at `b63697eb` (18:41 UTC), 35 commits after `89fdbe1b`, with no release after v0.2.3. Most of
  the pull requests that were open on 30 November went in.
  - *Spectrum and FFT:* #697 and #700 as one commit, the thread opt-in, and the Math FFT band (#726); Section 5.15.
  - *Average:* the software Average now fills at its count also with fast drawing, because the drawing workers get
    no frames until the count is reached, and another mode chosen while stopped restarts it (#713). The
    measurements, `:WAVeform:DATA?` and the stopped picture read the average of the native records (#716). Each
    record is aligned to the nearest sample at its trigger point, and in Average the depth is capped at 1 M points,
    because deeper records reach the processor as min/max pairs from the FPGA's compression. The stock firmware's
    Average limits, measured on a DHO804, are 10 M points with one channel and 1 M with two or four. On the same
    unit OOS read the Pk-pk of a 14 mVpp sine at 2 mV/div within 0.1 mV of the stock firmware at Average 16 and 128.
    For a lock-in reading of these numbers, the weights matter. The $k$-th record since the start is blended at
    $1/k$ until the set count $N$, which gives the plain mean of the first $N$ records; after that each record is
    blended at $a = 1/N$, an exponential average $y_k = (1-a)\,y_{k-1} + a\,x_k$. For records with independent noise
    of variance $\sigma^2$ its steady-state variance $V$ follows from
    $V = (1-a)^2 V + a^2\sigma^2$, which gives $V = \sigma^2 a/(2-a)$;
    with $a = 1/N$ that is $\sigma^2/(2N-1)$. At $N = 128$ this is $\sigma^2/255$, about twice the reduction of a block mean of 128 records ($\sigma^2/128$),
    because the exponential memory, which decays as $(1-1/N)^k$, reaches back over about $2N$ records instead of
    ending after $N$. The price is the slower response: after a step in the signal the average still holds
    $(1-1/N)^k$ of the old value $k$ records later, $e^{-1} = 37$ % after $N$ records.
  - *Clipping:* a measurement that clipping spoils now answers 9.9E37, shown as `----`, as on the stock firmware
    (#727, from #663). A read-out word has 7,500 codes per division around 32,768, so it spans
    $65{,}536/7{,}500 = 8.74$ divisions, ±4.37 about the offset. A Max or Min within half a code of the end words 0 or
    65,535 marks the clip. On a DHO804 the stock firmware refuses Pk-pk and Max for a trace clipped at the top, Pk-pk
    and Min at the bottom, everything but Freq when both ends clip, and everything when the trace is off the screen;
    OOS gives the same pattern for those six measurements, and the grouping of the others is assumed. Under HiRes a
    clip can go undetected, because the filtered samples may stay short of the end words.
  - *Memory:* the Memory row shows the depth actually applied, for example `125M -> 62.5M`, and names a hidden trigger
    channel when that channel's acquisition is what halves the depth (#722, #733). oos-ui now watches its own resident
    memory: it warns above 1,536 MiB, stops acquisition above 2,048 MiB, and exits with code 75 only when the memory
    keeps rising for 5 s while stopped, after which acquisition stays stopped until an explicit RUN (#705, proposed
    ADR 0095). The sizing note counts about 477 MiB for one record of 125 M samples as floats.
  - *Acquisition:* a batch armed ahead is now sized from the drawing workers' current grant instead of the previous
    batch's count (#737, an idea from the yottabyte fork). Every failed C2H read, of any kind, now stops capture with
    the 17-write stop sequence, polls the STOPPED bit (0x4034 bit 13) at most ten times 20 ms apart, and backs off from
    1 s to 30 s on repeated failures (#707; not verified on hardware). Roll mode keeps one picture queued and stops its
    stream on STOP (#706, in the same commit).
  - *Records:* ADR 0090 was accepted (Section 6.3), and so were ADR 0089 (an empty Allowed list admits this network
    only) and ADR 0091. ADR 0088 now says that the drawing pipeline's grants price the whole path, and the proposed
    ADR 0098 puts every drawing path under one batch contract. The benchmark plan defines acquisition blind time as
    $B_\mathrm{acq} = 1 - R_\mathrm{acq}T_\mathrm{rec}$, with $R_\mathrm{acq}$ the acquired records a second and
    $T_\mathrm{rec}$ the applied depth divided by the sample rate, and proposes that a pipeline change must at least
    match the yottabyte fork's v0.2.2 in every one of its views; nothing has been measured against it yet.
  - *Update, storage and network:* the kexec stack (Section 6.3); the MCU restart as the bench's power cycle (#693,
    proposed ADR 0093; 37 s from the frame to a finished start on a DHO924S); stable IPv6 addresses through a
    `macaddr` parameter of the Ethernet driver, and name servers from router advertisements (#682); checked raw card
    writes and card identity (#711, #710); staged calibration files (#712); a start-up setup kept only after 10 s
    unchanged (#715); WLAN fixes (#728 to #731); smaller fixes (#709, #714, #718 to #723, #732).
- `mho-dev-64` and `mho-dev-65` came out on `oos-mho` (30 November 21:11 and 1 December 07:46 UTC) and found the
  short record segment (Section 7.1).
- New issues and pull requests: #741 reports that OOS uses another Ethernet MAC address than the stock firmware, which
  breaks static DHCP leases (OOS derives it from the SD card's CID; `eth.mac = vendor` takes the stock one). #743 to
  #746 (open) give the Math FFT a level in dBV or Vrms, touch gestures for its band, a steady display at depths of
  1 M and more, and cursors on it. #736 (open) keeps STOP captures across every disarm, #740 proposes a web remote laid
  out as the front panel, #748 and #750 make the ADC calibration loader skip a copy of the wrong size, and #739 and
  #742 list edge paths of the update stack and of the bench power tool.
- Open issues and pull requests: 59. dekajoule/oos had 211 stars and 16 forks. yottabytesolutions was unchanged at
  `18d31638`.
- The forum threads, read at about 18:50 UTC: the OOS thread had one new reply, from exe, who bought an MHO984 and
  offers to test (msg6417145); the hacking thread had none.

State of 2026-12-02, read at 00:55 UTC (all 9 commits on `main` and the 5 on `oos-mho` read in full):
- dekajoule `main` was at `2e77e5e9` (1 December 23:45 UTC), 9 commits after `b63697eb`:
  - `:SYSTem:PIPeline:STAGes?` gives the wall-time median and 99th percentile of the frame loop's stages (#755), and
    the board declares a profile of its cores and caches, shown on System info and not yet used for sizing (#754);
    Section 5.15.
  - `device-bench.py --triggered` measures the waveform rate in Normal sweep and fails a run whose acquired or used
    records stop advancing (#753).
  - The ADC calibration loader skips a copy with a valid CRC but a payload other than 1,848 bytes (#750), and
    self-calibration refuses to save a vertical table with fewer or more than 801 records a block (#761, #767).
  - Smaller fixes: source downloads of the image build retried (#760), the Allowed picker's saved row (#759), a test
    of setup loading (#766).
- `mho-dev-66` to `mho-dev-68` came out on `oos-mho` (1 December 19:32 to 21:20 UTC): the power menu, `main`'s Average
  and 50 Ω at every scale (Section 7.1).
- New issues and pull requests: #769 sets the DHO's PCIe link to 2.5 GT/s, as the RK3399 is specified (the link
  budget in Section 5.5). #771 (draft) counts every frame left out under a named cause and answers them through
  `:SYSTem:PIPeline:COUNt?`. #770 asks that Fit record and the catalog measurements use the retained acquisition in
  STOP, #762 keeps the data partition offline after a failed repair, and #752 asks for key repeat when stepping
  through segmented history. In #694, the kexec issue, a DHO804 again showed zero records and nine DMA timeouts after
  an SDR104 card-mode trial started by kexec, and acquired normally after an ordinary reboot.
- Open issues and pull requests: 63. dekajoule/oos had 211 stars and 16 forks. yottabytesolutions was unchanged at
  `18d31638`.
- The forum, read at about 01:05 UTC: one new reply in the OOS thread, from iMo, pointing to a thread of two years ago
  on driving a USB generator from the DHO800 for Bode plots (msg6417183); none in the hacking thread.

State of 2026-12-02, read at 04:47 UTC:
- Neither dekajoule `main` (`2e77e5e9`) nor `oos-mho` (`45d0397b`) nor yottabytesolutions (`18d31638`) had moved.
- Pull request #771 (draft), which counts every dropped frame under its cause, ran on a DHO924S. Its query
  `:SYSTem:PIPeline:COUNt?` answers acquired, used, dropped and the five causes; at 200 µs/div it read
  `189,188,1,0,1,0,0,0,0`, so the one dropped frame was not taken by the drawing workers and no drop was left
  unnamed. After the device tests, `used` (2,382) exceeded `acquired` (1,864), which means some path counts frames as
  shown that the acquisition never counted, likely redraws in STOP or the slow modes; the next pull request, on
  conservation, is to account for it. Until then the two counters cannot be combined into a displayed blind time.
- Pull request #772 (mj1911, open) hardens the bench power tool. It refuses a power cut when the next power-on would
  not start OOS, and it says when it does not know whether the restart frame was sent. On a DHO924S, a restart
  through the front-panel controller took 37 to 38 s from the frame to a confirmed start: up after 8 s and confirmed
  29 to 30 s later, because the start-up watcher needs oos-ui to run stably for 20 s. The traces show after about 20
  to 24 s.
- Open issues and pull requests: 64. The forum threads had no new posts.

State of 2026-12-02, read at 18:39 UTC (all 21 commits on `main` read in full, messages and diffs):
- dekajoule `main` was at `5c3b1293` (18:34 UTC), 21 commits after `2e77e5e9`; `oos-mho` and yottabytesolutions
  had not moved.
  - *Records:* ADR 0088 (one plan per screen step) and ADR 0098 (one batch contract) were accepted, and ADR 0081 is
    superseded (#783). ADR 0099 (proposed, #785) announces that a release after the next will add the image's build
    to the fourth field of `*IDN?`, as `oos-ui <version> build <build>`; the answer is unchanged for now.
  - *STOP:* every stop of the acquisition now waits up to 30 ms for the STOPPED bit (0x4034 bit 13), retries twice
    and then reconfigures the acquisition; a STOP that is not confirmed is not acknowledged to the screen (#736). Each
    acquisition request carries an identity, and records of an older one are dropped in every mode, not only in
    Single. RAW export and Full record measurements in STOP read the accepted capture, not the window a far zoom read
    again; in the test that capture measured a mean of 0.5 V against 3.0 V for the zoomed window. Host-tested only.
  - *Frame accounting:* `:SYSTem:PIPeline:COUNt?` answers `<acquired>,<used>,<dropped>` and six named causes: no
    buffer, not taken, filtered by the acquisition's own trigger checks, queue full (256 frames or $2^{25}$ samples),
    obsolete view and unclaimed (#771). Roll and scan pictures and hardware segments now count as acquired, and
    STOP's raw read of the newest frame counts nowhere (#784). `:SYSTem:PIPeline:PICTures?` counts each screen step
    as new, late, no batch, blank or unknown, with the latency from handing a batch to the drawing workers to its
    merge into the picture (#797). Section 5.15 has the stage clocks (#755, #796).
  - *Trigger with AC or LF-reject coupling:* the software refinement now searches only within 16 screen columns plus
    64 samples of the hardware trigger point and keeps that point when no edge lies there (#788). Before, it searched
    up to half a screen for a crossing of an approximate level, the set level plus the frame's mean; on the yottabyte
    fork's DHO804 (a ripple at 20 mV/div, 5 to 50 µs/div) that found no edge in 95 % of the frames, moved 4 % of them
    by 0.66 div to crossings of noise, and lost 9 to 37 % behind the busy drawing workers. With the near window a
    frame took 0.29 to 0.31 of the time and none was lost; OOS's own code has not run on a unit. For triggered
    averaging of an AC-coupled signal this removes records that were misaligned by a fraction of a division.
  - *Smallest raw read:* for windows of 8 points per channel OOS wrote a TX length of 128 points (register 0x11f0)
    at any interleave ratio, so with CH1 and CH2 or CH1 and CH3 at 1 ns/div the FPGA sent 512 bytes a frame while 32
    were read, and the DMA stalled or later frames shifted. It now writes the stock rule, 128 words shared by the
    channels (64 points for two), and reads the whole 256-byte stride (#786); verified with the fork's code on a
    DHO924S at 32.5 pictures a second.
  - *Spectrum:* the peak list and numbered markers are tracked (#789, Section 5.15).
  - *Smaller changes:* the data partition is mounted only after a forced and, where needed, verified filesystem
    check, otherwise the unit runs on the stock calibration with setups in RAM (#777); a portable reference of the
    display's column spans, each column the minimum and maximum of its samples and the sample before it (#792); the
    Eye worker shares its inputs instead of copying them (#795); mDNS, HiSLIP, menu, build and tool fixes (#774,
    #775, #780, #782, #790, #791, #800); and a recovery table in the wiki (#773).
- Open pull requests of note: #793 sets the DHO's PCIe request to Gen1, measured on a DHO924S (Section 5.5). #798
  narrows the raw window of deep records on two lanes, which at 10 M points and 1 ms/div needed 37.5 MB, over the
  24 MiB a deep read may take, so Mean, RMS and Area showed `----`. #799 adds the frames in flight and failed reads to
  `COUNt?`, which completes the accounting. New issues: #787 asks for an option to start every channel at 1 MΩ on
  the MHO900, #778 that a grid change keep the measurement statistics, and #781 that empty hand-overs to the drawing
  workers be skipped.
- Open issues and pull requests: 68. dekajoule/oos had 212 stars and 16 forks.
- The forum, read at about 18:45 UTC: two new replies in the OOS thread. fumingcaps put OOS's speed against the stock
  system down to running directly on Linux without Android's window manager (msg6417519), and W4R reported building
  and running OOS under WSL2 (msg6417663). None in the hacking thread.

State of 2026-12-04, read at 04:46 UTC (all 22 commits on `main` and the one on `oos-mho` read in full, messages and
diffs, with every comment since the last check):
- dekajoule `main` was at `7e6a4b6a` (4 December 03:20 UTC), 22 commits after `5c3b1293`; `oos-mho` moved to
  `26f58fb8`, released as `mho-dev-69` (Section 7.1). yottabytesolutions was unchanged at `18d31638`.
  - *PCIe:* the DHO's device tree requests Gen1 on every boot (#793, `0dc97c1e`), after the maintainer's decision of
    3 December for "Gen1 always"; Section 5.5 has the measurements and the decision.
  - *Frame accounting:* `:SYSTem:PIPeline:COUNt?` now has eleven fields, adding `<in flight>`, the frames acquired
    but not yet used or dropped, summed over five places (intake, queue, unclaimed, drawing, held), and `<unknown>`,
    one count per failed capture read whose frame count is unknown (#799). Then
    $\text{acquired} \le \text{used} + \text{dropped} + \text{in flight}$ at any moment, with equality when nothing
    moves. The motive was a unit reading 3 s after STOP: acquired 564,706 against used 514,575 plus dropped 50,130, one
    frame short, which was a frame left in flight after STOP and is now discarded as an obsolete view. A unit run
    then gave in flight 0 after each of three STOPs. Records refused by the zone or protocol trigger in software stay
    outside the balance.
  - *A memory ledger for the pipeline* (#808, #812, #816; ADR 0088 and ADR 0098): every allocation the pipeline
    holds is charged to one of five owners before it is made, and each owner has a bound counted in allocations, not
    bytes. Batch mode keeps three read-out buffers, two of them with the drawing workers; retained records are bounded
    at $2Q + 2$ with $Q$ the screen queue's length; drawn sets and Average runs at $2s + 2 + 64$ for $s$ drawing
    slots, 76 with four workers and the helper, about 8.7 MB with four channels at two 3600-point float arrays a run.
    A RUN or SINGLE right after STOP now waits until the stopped run's read-out buffers are back. On a DHO924S the
    time from the command to the next frame was 42 to 49 ms at 1 µs/div and 1 M points, as before, and 133 to 199 ms
    at 100 µs/div and 10 M points, against 109 to 201 ms before; the wait itself never triggered. In software Average,
    frames beyond the bound are now left out under `<no buffer>` instead of piling up. In STOP the retained record is
    reserved before its view is read, so a full bound no longer costs a read and decode every 20 ms. #811, #812 and
    #816 landed without a unit run, by the maintainer's decision, because the bench was unreachable.
  - *Batch-read timing:* `:SYSTem:PIPeline:STAGes?` gains `READ` (arming to bytes in the buffer, trigger wait
    included), `INTK` (the intake after the read) and `PAYL,<reads>,<frames>,<bytes>` (#811; Section 5.5).
  - *Deep raw windows:* two lanes at 10 M points and 1 ms/div (625 MSa/s, a 6.25 M point screen) needed 37.5 MB with
    quarter-screen margins, over the 24 MiB a deep read may take, so Mean, RMS, Std dev and Area showed `----`. The
    window now narrows its margins to what the budget leaves, at least 4096 points, about 20 k points a side there,
    so it fits at about 6.3 M points (#798). A unit run gave Vavg and Vrms in that case. Since a window is read once a
    second per 2 MiB, such values update about every 12 s.
  - *Hardware mask test:* the table now puts the trigger 6.5 samples after the record's trigger point, the median
    offset measured on a DHO804 between 6.23 and 6.84 samples at four time-base and depth pairs. On a DHO924S at 10 k
    points the hardware and software verdicts then agreed at 20 µs, 100 µs, 200 µs and 1 ms/div, clean signal and a
    shift of ±0.5 div; before, every clean frame failed in hardware at 1 ms/div. A unit blocked by a stall retries once
    after 5 s (#805).
  - *Math FFT:* a unit (dBV or Vrms), labelled axes, cursors, touch gestures and a steady display on deep records
    (#746; Section 5.15).
  - *Refactors with portable references in `oos-dsp`:* the trigger refinement's near search (16 columns plus 64
    samples, #806), the stock LE16 decode $(c - c_0)\,a - o$ in f32 with the trigger refine on codes (#807), sparse
    interpolation straight from the codes, a Lanczos sinc with 16 taps and 1024 phases, bit-identical to the old path
    (#814), and column spans that keep their source ranges (#819). Drawing changes remove per-record allocations
    (#827, #828, #832) and a geometry lookup per frame (#829). #820 documents the next step of the drawing plan, a
    grant that covers intake through presentation, as a plan only. #801 (VXI-11), #802 (HiSLIP tests), #804 (a
    device test that clipped since #727) and #815 (tests) are maintenance.
- Open issues and pull requests of note:
  - #833: Normal trigger stays in WAIT on a slow, small sine at several depths, the forum report of RubiRod and
    rdtsc (Section 5.1). The host replay reproduced it at 10 k points; the device cause is open.
  - #817: on a DHO802 with OOS 0.2.3 the zero offset changes, nonlinearly, with the vertical scale. No data yet.
  - #822 would name a clipping channel on the screen and add `:CHANnel<n>:CLIPping?` (Section 5.10).
  - #823 and #825: the maintainer of the OOS-plus fork (wasimlhr/oos-plus, running daily on a DHO924S) lists its
    features for porting, with screenshots. Items of interest here are clock jitter (period, cycle-to-cycle, TIE),
    a FIR/IIR filter designer applied as a Math channel, a histogram view of any source with mean and sigma, a
    spectrum peak list with its RBW over SCPI, measurements on Math channels, and paged 100 k point reads in every
    mode. None is in `main` yet.
  - #818 and issue #618: the GPU helper reads the panel picture back every fifteenth frame, about 2.46 MB at
    1024 × 600, also when nothing asks for it; a host prototype reads it only on request. Four-channel timing on a
    unit is still to be measured.
  - #824 (catalog statistics count a delivered record once across a STOP re-read), #821 (the Bus view counts each
    capture once), #813 (a grid change keeps the statistics), #834 (closed: sharing deep frames with Math would keep
    every channel of a replaced frame alive, about 160 MB for four 10 M point float channels, so it waits for
    separately shareable channel buffers), #835 to #838 and #809.
- Open issues and pull requests: 77. dekajoule/oos had 213 stars and 17 forks, the newest procdeveloper/oos.
- The forum, read at about 04:50 UTC: two new replies in the OOS thread, RubiRod's report of the frozen trace and
  rdtsc's reproduction with its explanation (msg6418687 and msg6418795, the source of #833). In the hacking thread,
  one question on removing installed options and its answer (msg6418583, msg6418641).

State of 2026-12-04, read at 19:46 UTC (the 4 new commits on `main` read in full, with every comment since 04:46 UTC):
- dekajoule `main` was at `1247b85e` (07:57 UTC), 4 commits after `7e6a4b6a`. `oos-mho` (`26f58fb8`, `mho-dev-69`)
  and yottabytesolutions (`18d31638`) had not moved.
  - Autoset (#836), Identify and Protocol Watch (#835) and the power analysis (#839) now read the retained samples in
    place instead of copying them, four bytes per sample; their results are unchanged, matched to the earlier output
    on host fixtures.
  - A host test now pins the stock batch wait (#840): with ten records armed, the wait for the ring to fill starts when
    the first record is ready, not when the batch is armed, and the read follows within one 200 µs poll once the
    wait's budget has run out, with only the records that arrived by then. The test uses a 25 ms budget.
- *PCIe:* the DHO804 cold boot of #793 is done, with the same 2.5 GT/s ×2 link as the DHO924S (Section 5.5).
- *Issue #833 closed:* on a DHO804, current `main` delivers records in all five settings of the forum report, though
  many are still left out by the trigger check (Section 5.1). fumingcaps wrote that his fork avoids the freeze through
  its rebuilt acquisition pipeline, which comes with the re-integration of his fork rather than as a separate fix
  (msg6418925).
- Open pull requests of note:
  - #847: with Dots On, the default display, and live compression enabled, live records up to 1 M points are read raw
    again instead of as min/max pairs, because a pair loses the sample positions and weights that dots show; the
    waveform rate can drop, and Vectors or Auto keep the compression.
  - #845 (the Bandwidth page and its RISE, BW and OVER queries read retained samples in place), #843 (a portable Dots
    deposit on codes), #842 (a test that a batch read writes nothing outside its transfer), #846 (raw SCPI display
    replies through a half-closed TCP socket), #818 (GPU memory targets read back only on request), #841, #844.
  - Issue #739: the author proposes that a rejected install handoff become its own start-up state, with acquisition
    held off and any trial left untouched, and asks the maintainer whether that is the intended rule.
- Open issues and pull requests: 81. dekajoule/oos had 213 stars and 17 forks.
- The forum, read at about 19:50 UTC: one reply in the OOS thread (fumingcaps, msg6418925, above) and one in the
  hacking thread, a further question on removing installed options (msg6418901).

State of 2026-12-05, read at 17:26 UTC (the 6 new commits on `main` and the one on `oos-mho` read in full, with every
comment since the last check):
- dekajoule `main` was at `65eb2955` (4 December 23:39 UTC), 6 commits after `1247b85e`; `oos-mho` gained one
  documentation commit, `4b60ee4d`, which records the three mho-dev-69 results confirmed on the MHO934 (Section 7.1).
  yottabytesolutions was unchanged at `18d31638`.
  - *Catalog measurement statistics* (#824): a statistics pass now starts when a record is delivered, not when its
    picture is drawn, and samples only the newest record delivered in a screen step. Ten records arriving in one step
    add one contribution, not ten, so these statistics grow at the screen's step rate rather than the record rate.
    A STOP re-read refreshes the displayed value without adding a contribution, and a value already measured for the
    delivered record still counts once when its job finishes after the STOP. Host-tested only.
  - The GPU helper reads a memory target back only when a frame asks for it (#818), the Bandwidth page and its
    RISE, BW and OVER queries read the retained samples in place (#845), a portable Dots deposit on native codes was
    added without a caller yet (#843), and #841 and #846 add tests. None of them changes a picture or a measured value.
- Open issues of note:
  - #563, raw reads after STOP: new DHO924S counts (Section 2.3, item 8). With the default measurements shown,
    current `main` no longer answers the screen record; without them it still does at 10 M points and deeper.
  - #817, a zero offset that changes with the vertical scale on a DHO802: on a DHO924S with the probe tip shorted,
    the mean read a constant fraction of a division, −0.004 to −0.010 div from 20 mV/div to 10 V/div, the same
    stepping up and down, i.e. −96 to −81 mV at 10 V/div; after a fresh self-calibration about −0.005 div,
    −51 to −41 mV at 10 V/div. Both lie inside the DC offset accuracy that the reporter of this measurement quotes
    from Rigol's DHO800 data sheet, $\pm(0.1\ \text{div} + 2\ \text{mV})$ at zero offset. One unit, one pass; the
    DHO802 owner has not answered yet.
  - #849: catalog rows other than the first can starve while live records arrive faster than the first row's job
    finishes; a fix is in review.
  - #741: OOS gives each SD card its own MAC address; `eth.mac = <address>` in `/oos/system.conf` keeps the stock
    address and a DHCP reservation, and `eth.mac = vendor` failed on one repaired DHO924S whose `vendor.bin` holds the
    address without colons.
  - The author of most recent pull requests reports their development paused while their independent reviews stop
    without a verdict, so #821, #837, #838, #842 and #849 wait.
- On the MHO900 the maintainer lists as open the alignment of the two ADCs at 4 GSa/s (part of the frames with very
  fast edges land on the wrong slope and are dropped, so the picture stays right but updates more slowly), the logic
  analyser on more units, whether the counter follows the trigger level, and smaller items.
- Open issues and pull requests: 77. dekajoule/oos had 213 stars and 17 forks.
- The forum, read at about 17:30 UTC: no new post in the OOS thread; one in the hacking thread, advice to rename
  rather than delete option files (msg6419669).

State of 2026-12-05, read at 21:07 UTC (the 8 new commits on `main` and the one on `oos-mho` read in full, with every
comment since 17:20 UTC):
- dekajoule `main` was at `1ab18b73` (19:40 UTC), 8 commits after `65eb2955`; `oos-mho` moved to `481e2696`,
  released as `mho-dev-70` (Section 7.1). yottabytesolutions was unchanged at `18d31638`.
  - *Clipping:* `:CHANnel<n>:CLIPping?` and the red note on the plot are merged (#822, Section 5.10).
  - *Dots mode with live compression* (#847): live compression, still an opt-in (`acq.compress = on`), sends the
    FPGA's min/max pairs instead of samples at 1 µs/div and slower. A pair keeps the extremes of a block but not the
    positions and dwell of its samples, and the raw re-read every 200 ms restores only the newest record, so with
    Dots On the earlier records of a batch were drawn as spans. Dots On, the default display, now keeps live batches
    raw up to 1 M points; Vectors and Auto keep the compression. For CH1 at 10 µs/div and 100,000 samples the plan
    carries 200,000 bytes raw against 13,328 bytes at a factor $k = 15$, so the waveform rate can drop with Dots On.
    Host-tested only; the unit check is pending.
  - *Grid* (#813): changing the grid style no longer restarts the measurement statistics or disarms Single; grid
    brightness and the time base still restart them.
  - *Bench tool* (#772): `tools/bench-power.sh` cuts power only when the next start is known to boot OOS, since a cut
    into the stock system would leave the scope without SSH (`--to-stock` overrides), holds the update lock for the
    whole cycle plus 60 s, and reports a dropped session by how far the restart got.
  - *Card tools* (#838): `card-install.py` and `switch.py` open the card once per operation and do the check, the
    backup, the writes and the read-back through that handle, so a path that changes after the check cannot redirect
    the writes to another card.
  - #809 reports on stderr a start-up setup that a deliberate exit could not save; #844 and #851 are tests.
  - #809, #813, #838 and #847 landed without a run on a unit, by the maintainer's decision, while the bench was
    unreachable; post-merge checks reached a DHO804 by SCPI only.
- Open issues and pull requests of note: #817 is settled by its reporter, whose offset went away after reinstalling
  and recalibrating. The reporter adds that with a bandwidth limit other than full or 20 MHz an offset of about 0.5 V
  appears at 1 V/div, because the calibration covers only those two settings (a DHO802, one report). New pull requests
  restart oos-ui with a growing delay after repeated crashes (#850), make the MCP screenshot wait for its own panel
  frame (#852), and mark the newest CH1 record drawn by the workers (#854, #855).
- Open issues and pull requests: 72. dekajoule/oos had 213 stars and 17 forks.
- The forum, read at about 21:10 UTC: no new post in either thread.

State of 2026-12-06, read at 07:00 UTC (the 5 new commits on `main` listed with their pull requests, and every comment
since 21:00 UTC on 5 December read):
- dekajoule `main` was at `1538650c` (03:21 UTC), 5 commits after `1ab18b73`: the eye diagram borrows synchronous
  analysis samples (#857), the rate caption's comments name what they cover (#853), and three changes to tests (#865,
  #868, #869). `oos-mho` was unchanged at `481e2696` (`mho-dev-70`), and yottabytesolutions at `18d31638`.
- #817, the zero offset that depends on the bandwidth limit: on a DHO924S with a test build after 0.2.3,
  self-calibrated on 5 December, the offset at 1 V/div with the input shorted is −0.024 to +0.020 div over the eight
  limits (full +0.012, 20 MHz −0.003, Auto −0.024 at 500 µs/div, 50 MHz +0.010, 100 and 200 MHz −0.008, 400 MHz
  −0.001, 1 GHz +0.020 div), about 15 times smaller than the 0.5 V reported on the DHO802, and Auto follows the sample
  rate (−0.025 div at 12.5 MSa/s, −0.002 to −0.008 div at 1.25 GSa/s). The vertical calibration keeps one zero per
  group of bandwidth limits (OOS `docs/protocols/self-cal.md` §2.1, checked), so limits that share a group share a
  zero but not their residual (Section 5.13).
- #861 (ichnograph, approved by the maintainer, open): the run-time correction of the ADC cores' offsets is split into
  learning, a Hann-weighted estimate of the eight offsets from up to 65,536 sample words, and applying, a correction of
  40 bytes, so that a later change can correct frames out of order. Behaviour unchanged, host-tested only.
- New pull requests harden the start: `boot.watchdog = on` restarts the scope after a kernel panic and feeds the
  hardware watchdog (#858), a kexec update hands the watchdog over and pings it last before the jump (#859), the
  console of a panic is archived in `/oos/crash` (#860), and oos-ui starts with default settings from the third crash
  on (#873, #874). The screen is offered over VNC, as a page of the web remote and on port 5900 (#863), and the MCP
  service gets a Full, Read-only or Off setting (#862). #856 and #870 to #872 add a portable packed-band fold and DSP
  tests. All are host-tested only.
- Open issues and pull requests: 83. dekajoule/oos had 214 stars and 17 forks. ichnograph's fork was pushed for the
  new pull requests; its branch `adr/0089-fpga-image-start` dates from 1 December (ADR 0090, Section 6.3). No FPGA
  news.
- The forum, read at about 07:00 UTC: no new post in either thread.
- Later the same day, read at 16:10 UTC: `main` had 13 more commits, up to `f6d9d4db`. The start hardening above was
  merged (#850, #858, #859, #860, #873, #874), as was the undo of a failed kexec start (#876). The self-calibration
  now publishes its results as one complete set in `/oos/cal/set-NNNN`, selected by `/oos/cal/selected` written last,
  and every reader takes the selected set whole or falls back to the earlier files (#880, #883; Section 5.13). Auto
  set-up takes its levels from the records (#875), power-off and restart drain the storage before the card is closed
  (#882), and #879 and #881 fix tools.

State of 2026-12-06, read at 18:10 UTC (every comment since 16:10 UTC and the new forum post read):
- No new commit: dekajoule `main` stayed at `f6d9d4db`, `oos-mho` at `481e2696` (`mho-dev-70`) and
  yottabytesolutions at `18d31638`; no new release.
- #817: the DHO802's reporter finds the offset only with bandwidth limits other than full and 20 MHz, and from
  1 V/div up: +0.62 V at 1 V/div and +1.24 V at 2 V/div with the 5 MHz limit, a constant 0.62 div that doubles in
  volts with each range, against at most 0.04 div on the DHO924S of the morning's report (Section 5.13).
- On an MHO98 (#491), the start-up check of `mho-dev-70` still ends without a variant that holds the square wave,
  with and without the opt-in ADC core alignment; an MHO934 owner posted start-up reports with and without that
  alignment (#4), not yet answered.
- Open issues and pull requests: 82. dekajoule/oos had 214 stars and 17 forks.
- The forum: one new post in the OOS thread, by the maintainer (msg6420219, reply #238). The fork's work is mostly
  merged into `main` and the last pieces are in final review; each piece was checked again on the way in and made more
  robust (crashes and restarts, updates, storage, calibration), and everything that touches the hardware is tested on
  a scope before it goes in. Contributions and feature requests will be opened once this groundwork is done. No
  FPGA news. No new post in the hacking thread.

State of 2026-12-07, read at 03:55 UTC (the commits listed with their pull requests; the comments on the issues and
pull requests that concern the hardware read in full):
- dekajoule `main` was at `9f30ee00` (03:28 UTC), 22 commits after `f6d9d4db`.
  - *Self-calibration:* a run started from the menu measures against the calibration set it starts from, and a second
    start while one runs is refused; on the bench DHO924S a second start was refused and a cancelled run published
    nothing (#896). The run-time matching of the cores' offsets is split into learning and applying (#861).
  - *Acquisition:* the first record of a batch is polled every 50 µs around its earliest completion, which on a
    DHO924S with a triggered 100 kHz square gives 10 % more records a second at 5 ns/div, 28 % more at 200 ns/div and
    9 % more with four channels at 1 µs/div, with the same pictures a second (#890). After a start by kexec the DMA
    driver polls instead of waiting for interrupts, since on a DHO804 every read from the card timed out there, the
    interrupt tables kept across kexec being the suspected cause (#889). Auto memory depth now chooses between the
    extended record and the screen's (#907).
  - *Other:* peak markers and the peak list of the spectrum (#901, #906); HiSLIP has a switch of its own, off by
    default, and the remote-services rows show VXI-11 and HiSLIP as they listen (#900, #909); the update's
    signatures, hashes and decompression come from vetted crates (#908); fixes to storage, USB, the safe start, the
    drawing pipeline and tests (#747, #854, #855, #870 to #872, #891, #893 to #895, #899).
- `oos-mho` moved to `5c3f20d1`, released as `mho-dev-71` (19:06 UTC). The alignment of the two ADCs is now measured
  at every start, on by default: with `mho-dev-70` on an MHO98, two of three starts without it put about half of the
  frames on the wrong slope's edge and the two starts with it none, and on an MHO934 single samples dropped to the
  bottom of the screen without it. A new tool, `mho-test.py`, runs a build through ten time bases, two and four
  channels and the trigger settings in one go. Its first full run on the MHO98 had no frame on the wrong slope from
  5 ns to 1 µs/div in any start, with or without the alignment, but about half of the frames triggered on the falling
  edge at 10 µs, 100 µs and 2 ms/div in every start, a fault of its own at the slow rates (#491).
- New issues: OOS's core calibration fails for CH3 alone on a DHO924S, where the cores' offset trims act at 0.5 to
  0.8 of a step and across cores 3 to 7 (#897; Section 5.13). CH3's DC level moves when the converter switches to the
  four-channel mode, by about 0.23 div on a DHO824 after two OOS self-calibrations but not under the stock firmware,
  and by +0.010 to +0.017 div on a DHO924S; each mode of the converter has its own record of core offsets in
  `cal_adc.hex` (#898). In #817 the DHO802's reporter proposes a zero per bandwidth limit. Open pull requests join
  WPA3-only wireless networks (#902) and attest the release builds (#904).
- Open issues and pull requests: 84. dekajoule/oos had 216 stars and 17 forks; yottabytesolutions was unchanged at
  `18d31638`.
- The forum, read at about 03:55 UTC: no new post in either thread.

State of 2026-12-07, read at 16:53 UTC (the commits listed with their pull requests; the comments on the MHO issues
read in full):
- dekajoule `main` was at `92f5fdb0` (16:43 UTC), 19 commits after `9f30ee00`.
  - *Releases:* tag builds attest every release file and the source archives the build read with GitHub's build
    provenance, checked on a computer against the one release workflow (#904; ADR 0103, proposed), and the release job
    adds a statement signed with a release key of the maintainer that the scope checks, with
    `update.releases_only = on` taking only releases (#917; ADR 0106, proposed; Section 5.16). Host-tested; the next
    tag will be the first release with a statement.
  - *System:* System info and `:SYSTem:CARD?` report the boot card's bus timing, and none for a card that is powered
    off (#931, #934); a durable remove syncs the directory after the unlink (#928).
  - *Acquisition and display:* the fine time base compresses for the time/div on the screen, not for the step (#923);
    an unconfirmed STOP is told apart from an observed one, and a completed SINGLE keeps the cores' trim (#919);
    review points of Auto memory depth (#910); the drawing pipeline funds a batch before the board arms it and an
    admitted batch carries the screen step it is meant for (#912, #921); each setting states what its change resets,
    and changes of view and layout keep the statistics (#929); the measurement catalog admits its workers in turn, so
    that pending rows no longer starve during RUN (#884, closing #849).
  - *Remote and tools:* the web remote, SCPI, VXI-11 and HiSLIP bound their intake and share one reply budget (#918,
    #920, #922); the LXI identification names oos-ui's version (#914); the end of oos-ui has one deadline for every
    worker (#905); simulator and test fixes, among them `gel-sim` handing the installer a card on the SD controller
    instead of a file (#911, #913, #915, #916).
  - Open pull requests make Average point-sample a dense record on every route instead of folding it into min/max
    pairs (#930), let a math job share the acquired frame (#933), keep a scan-out buffer charged until its flip
    retires it (#932), and refine the pipeline's admission (#924 to #927).
- `oos-mho` moved to `214e0cf5`, 13 commits released as `mho-dev-75` to `mho-dev-79` (13:07 to 16:04 UTC). Tests on an
  MHO98 (#491) and an MHO934 (#248) traced the frames on the wrong slope below 1 GSa/s to samples out of step at
  4 GSa/s: groups of one to eight neighbouring positions, taken modulo 16, sit 4 to 7 ns away from the rest, the same
  in every record of a start and different after every start, with or without the alignment. A search of the ADCs'
  sync delay and a capture of their parallel samples did not explain it; `mho-dev-79` lets every ADC core run its own
  calibration, opt-in, not yet reported on (Section 7.1).
- Open issues and pull requests: 85. dekajoule/oos had 216 stars and 19 forks, two of them new, `Shike69/oos` and
  `JimmyPedersen/oos` (the MHO934's tester); yottabytesolutions was unchanged at `18d31638`.
- The forum, read at about 16:55 UTC: five new posts in the OOS thread, replies #239 to #243 (msg6420737 to
  msg6420847). fumingcaps reports that DDR3 chips soldered into a DHO800's empty sites work, one of the two so far;
  ebastler asked why the logic analyser halves a DHO900's analog sample rate, and fumingcaps answered that it is most
  likely a trade-off inside the FPGA image, which an own image takes up after the normal acquisition (Section 6.1). No
  new post in the hacking thread.

State of 2026-12-08, read at 02:21 UTC (the commits listed with their pull requests; the comments on the MHO issues
read in full):
- dekajoule `main` was at `6e9e600f` (02:21 UTC), 17 commits after `92f5fdb0`.
  - *Averaging and statistics:* Average now point-samples a dense record on every route instead of folding it into
    min/max pairs (#930); the newest record a batch drew is counted once in the statistics (#948); a new trigger
    source chosen in the menu starts the statistics over, as over SCPI (#944); the rows that restart the statistics
    are pinned by a test (#936).
  - *Display and pipeline:* the batch record and the delivery of a batch (#924 to #927), a scan-out buffer kept
    charged until its flip retires it (#932), a stopped capture redrawn in the mode it was taken in (#943), and a math
    job that shares the frame instead of copying it (#933).
  - *Measurements, DSP and tools:* the Bandwidth page measures on a worker and checks for cancellation in batches
    (#940, #941); the fixed-point Lanczos dot products of the interpolation table become kernels, with a portable
    version for the DHO (#957); a portable packed-band difference fold (#856); a flicker meter compares the delivery
    of pictures between builds without a camera (#938); the boot card report compares modes by capability (#939).
  - Open pull requests load the DMA driver with MSI completion at a cold start (#958) and put threads and the DMA
    interrupts on fixed cores by default (#954), switch on Dots Auto and live compression as in the fork's release
    (#950), check the kexec install words before the start-up is skipped (#951), and continue the pipeline (#952,
    #959, #961, #962).
- `oos-mho` moved to `7af87c9c`, released as `mho-dev-80` to `mho-dev-83` (18:12 to 01:00 UTC). The MHO900's samples
  out of step at 4 GSa/s come from the ADC registers written again at every setting, which draws the lanes between the
  ADCs' cores and the FPGA anew; `mho-dev-83` writes a register only when its value changes, and on an MHO954 the
  lanes then stay over settings and nearly the same at each start, though the cores are not yet in step (Section 7.1).
  OOS now runs on that MHO954, installed through the stock update with `MHO900_OOS_Install.GEL` and
  `oos-any-model.txt` (#4), and a new MHO934 owner reported `mho-dev-76` working (#248).
- Open issues and pull requests: 95. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged at
  `18d31638`.
- The forum, read at about 02:25 UTC: one new post in the OOS thread, reply #244 by rdtsc (msg6421241), on the data
  sheet's digital sample rate (Section 6.1). No new post in the hacking thread.

State of 2026-12-08, read at 16:13 UTC (the commits listed with their pull requests; the comments on the MHO issues
read in full):
- dekajoule `main` was at `db5622cb` (14:54 UTC), 34 commits after `6e9e600f`.
  - *Defaults and start:* Dots Auto and live compression are on by default, as in the fork's release (#950); threads
    and the DMA interrupts sit on fixed cores by default (#954); a cold start can load the DMA driver with MSI
    completion, opt-in through `xdma.msi = on`, with polling as the default and after a start by kexec (#958; the MSI
    start not yet tested on a unit); the kexec install words are checked before the start-up is skipped (#951).
  - *Card and update safety:* the host tools require complete writes of the boot selector (#837), an incomplete read
    of the data area writes nothing (#975), and a test covers the raw-write protection at the data boundary (#888);
    the host scripts hash with whatever tool a computer has (#903).
  - *Other:* WPA3-only wireless networks (#902); the eye diagram keeps its results when an input is missing (#946); a
    Bandwidth fact of a long record waits for its fold, and page source changes keep pending folds (#942, #989); tests
    pin the stock batch's link budget (#985), retained DMA reads (#842), the drawing of Dots, lines and zoom from
    native codes (#935, #945, #947, #953, #956, #977 to #979, #992, #994, #997), roll snapshots (#995), identity
    across RUN and SINGLE (#996) and hostile HiSLIP input (#885); a document quantifies the drawing's costs (#886).
  - Open pull requests continue the pipeline that draws and measures from a frame's codes (#952, #959, #961 to #965,
    #968, #970, #971, #973, #980, #981) and give the trigger one near rule (#963, #990); follow-up issues #1003 to
    #1009 hold their review points.
- `oos-mho` moved to `a2cd3ba5`, released as `mho-dev-84` to `mho-dev-87` (03:07 to 14:42 UTC). The lanes of the ADCs'
  test pattern that changed with every setting were the pattern's own counters, restarted by the ADC's mode register;
  the samples' shift at 4 GSa/s is set at every start and moved by no register write. A sweep of the ADCs' alignment
  word found words that give one clean edge in every record after full, program and warm restarts on an MHO934 and an
  MHO98, but the right words change from start to start and the codes OOS reads do not predict them (Section 7.1). On
  the MHO954, OOS's 0 V for generator 1 lies 2.1 V low, because that unit's generator takes its offset word on another
  scale: the stock system leaves 0x3fff3fff, where the MHO98 used 0x047e1000 (#4).
- Open issues and pull requests: 105. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged at
  `18d31638`.
- The forum, read at about 16:15 UTC: three new posts in the OOS thread, replies #245 to #247 (msg6421463 to
  msg6421617), on the logic analyser: W4R is about to look at it in his own fork, ebastler adds that the digital
  channels also halve the analog rate, and rdtsc suggests sending the digital channels as changes only (Section 6.1).
  No new post in the hacking thread.

State of 2026-12-08, read at 23:54 UTC (the commits listed with their pull requests; the comments on the MHO issues
read in full):
- dekajoule `main` was at `76420a9e` (23:50 UTC), 30 commits after `db5622cb`.
  - *Drawing and measuring from the codes:* the workers draw every channel of a frame in one walk over its codes, Dots
    and dense zoom pictures too, a batch into one picture in bands, and a frame drawn from its codes is measured from
    them (#952, #959, #961, #965, #970, #971, #973, #980, #981, #1010); measured on a unit, #973 and #980 cost 3 to
    6 % at one channel and 3 to 4 % at four channels, at 1 µs/div (#1018). The software Average folds a deep frame
    from its read-out words (#962), a stopped replay is tied to its view (#968), the statistics count in the epoch
    their batch was fed in (#964, #966, #1014), and an edge trigger read at the full rate searches near the hardware's
    point only (#963, #990).
  - *Acquisition:* a record with large raw frames uses the FPGA's compression from k = 7 instead of 12; on a DHO924S
    at four channels and 10 µs/div the fork's release reached 887 records a second that way, against 478 raw in this
    tree (#1024; not run on a unit). The ADC core correction can work in place on one lane of an interleaved record, a
    mechanism that no caller uses yet (#976, ichnograph). A batch's readings carry its stamp (#969).
  - *Other:* restarts restore the earlier minimum clocks of the CPU and the GPU (#877); `:MEASure:ITEM?` answers from
    a capture of the current settings (#1026); a trace's lines are rounded once a column (#1031); tests of the card's
    write and identity limits (#1028) and of hostile HiSLIP input (#1029); the gate lets a co-maintainer pass the
    owner's check for their own pull requests and with their approval (#1021).
  - Open: the boot selection after a kexec reconciliation documented (#1034), an opt-in `acq.play_window` that plays a
    compressed batch's screen instead of its whole record (#1030), and more pipeline steps (#1016, #1022, #1027). New
    issue: the modulation of the MHO900's generator does nothing under OOS (#1019).
- `oos-mho` moved to `bf3b05c4`, released as `mho-dev-88` to `mho-dev-95` (the last at 19:32 UTC). The burst of
  samples on fast edges at 4 GSa/s is fixed: `mho-dev-95` finds the ADCs' alignment words from their test pattern at
  every start, by default, and gave one clean edge in every record on two MHO934s and an MHO954 (Section 7.1).
- Open issues and pull requests: 99. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged at
  `18d31638`.
- The forum, read at about 23:55 UTC: two new posts in the OOS thread. The maintainer announced fumingcaps (ichnograph
  on GitHub) as a core maintainer of OOS (reply #248, msg6421967; Section 6.3), and Forever Candle bought a DHO804 and
  an MHO934 for 1200 US dollars, delivered to the UK, to try OOS on them (reply #249, msg6422017). No new post in the
  hacking thread.

State of 2026-12-09, read at 06:49 UTC (the commits listed with their pull requests):
- dekajoule `main` was at `89c89e64` (06:44 UTC), 11 commits after `76420a9e`.
  - *Acquisition and drawing:* an opt-in `acq.play_window` lets a window under the FPGA's compression play its own
    points (#1030); the drawers fold and clear only the rows that a batch, a sparse frame or a record frame drew
    (#1027, #1045); the `PICTures?` query answers the records per picture at minimum persistence (#1036);
    `:MEASure:ITEM?` releases a held pair record only with a value of the current settings (#1037).
  - *Update:* the documentation now says how the boot selection ends after a kexec install that stopped before arming:
    an ordinary start's reconciliation keeps the one-shot disarm, a confirmed start selects OOS again only in persist
    mode, and the rollback of an incomplete write selects stock before it writes and OOS after the verified read-back
    (#1034; documentation and host tests only).
  - *Other:* the gate's wording for co-maintainers (#1039, #1041) and test fixes (#1035, #1042, #1047).
  - Open pull requests finish on the next start a first format of `/oos` that a power loss cut (#1048), make the
    played window the default (#1043), and let a batch that plays only its crop compress where the raw read keeps pace
    (#1044).
- `oos-mho` stayed at `bf3b05c4` (`mho-dev-95`), with no new comment on the MHO issues.
- Open issues and pull requests: 98. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged at
  `18d31638`.
- The forum, read at about 06:50 UTC: no new post in either thread.

State of 2026-12-09, read at 17:40 UTC (the commits listed with their pull requests; the comments on the MHO issues
read in full):
- dekajoule `main` was at `e7d15ef6` (16:19 UTC), 7 commits after `89c89e64`: the Bus view counts each observed
  capture once (#821), MCP screenshots follow the submitted panel frame, with the sender waiting at most 5 s for its
  pixels (#852, #1056), `PICTures?` counts the pictures on time apart from the late ones (#1052), and corrections and
  tests (#1046, #1049, #1050).
  - Open pull requests: a failed late save of the update state keeps the verified `recovery`, to be settled by the
    reconciliation (#1063, replacing #1053); host logic for a trial of the card's SDR104 mode, not yet wired (#1061);
    Peak batches capped at 48 records (#1055); device-bench records the pipeline's counters, the link payload and the
    blind time (#1058); the sparse Lanczos grid's inner points as a NEON kernel on the DHO (#1064); and tests (#1060,
    #1062, #1065 to #1067).
- `oos-mho` stayed at `bf3b05c4` (`mho-dev-95`). On the MHO954 (#4) the maintainer explained that OOS caps both
  generators at 10 MHz only as a placeholder, where the stock options reach 50 MHz for generator 1 and 100 MHz for
  generator 2: the DDS steps through its 16384-sample table at 250 MHz and clamps every value at 125 MHz, and
  `/oos/limits.conf` raises the caps by hand; measurements of each shape up to 100 MHz are to set the limits per shape
  and generator.
- Open issues and pull requests: 107. dekajoule/oos had 218 stars and 19 forks; yottabytesolutions was unchanged at
  `18d31638`, where pull request #210 (lint and review rules for idiomatic Rust) was updated.
- The forum, read at about 17:40 UTC: no new post in either thread.
