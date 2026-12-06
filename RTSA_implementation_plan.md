# A real-time spectrum analyser on the DHO800/DHO900: implementation plan

This note plans a dedicated FPGA image that turns a DHO800/DHO900 into a real-time spectrum analyser (RTSA) with an
intensity-graded ("density") display. It works out what fits into the scope's XC7Z015. It writes down three ways of
building the density map: hit counts in the FPGA (option F), the displayed brightness in the FPGA after the open
fosphor design (option P), or hit counts on the RK3399 (option H). It also lists the quantities that will decide
between them once the hardware can be measured. And it orders the work into steps, each with a check. Nothing here has been built
or run; every number is a design estimate unless a source says otherwise. Section 13 says where each number comes
from, how far it can move, and which script recomputes it.

The background is in the main note, `OOS_lockin_watch.md`: the hardware (Section 2), how an own image is loaded and
switched (Section 5.3), the resource budget of the XC7Z015 (Section 5.8) and the ADC's noise (Sections 5.10 and 5.13).
Equation numbers here are local to this note.

## 1. What the instrument should do

The targets fix every later number, so they come first.

- One input channel at the full 1.25 GSa/s, down-converted to a span placed anywhere within the front end's bandwidth.
- A real-time span of 62.5 MHz, or 125 MHz if the budget allows.
- Every sample analysed, so that any event longer than a stated minimum is seen: 100 % probability of intercept (POI).
- An intensity-graded display: for every cell of frequency and level, how often the spectrum passed through it, with
  persistence off, variable or infinite. The stock scope offers the same three modes for its waveform persistence
  (variable from 100 ms to 10 s) and 256 intensity levels on its 1024 × 600 screen (DHO900 data sheet DSA37101-1110,
  Jul. 2023, p. 19).
- Traces (maximum hold, average), a frequency-mask trigger, and optionally a capture of the down-converted I/Q
  samples around a trigger.
- A waterfall of the traces, with a history to step back through, any line chosen by its number or start time, and
  markers on the line shown (Section 14).
- Saving what is shown: the density map, the traces, the waterfall and the I/Q record, each with its centre, span,
  RBW, FFT length, window and level scale, and with the frequency that the NCO's phase increment actually gives
  rather than the one asked for (Section 14).
- A snapshot of the raw input, to check range, coupling and offset while the scope image is not loaded (Section 3).
- The scope's own functions are not needed at the same time. The RTSA is a separate image, loaded and left as the
  main note's Section 5.3 describes, so it has the whole fabric apart from the infrastructure every image needs.

## 2. The signal chain and its numbers

Span, resolution bandwidth and POI follow from three choices: the total decimation $R_\text{tot}$, the FFT length
$N$ and the hop $H$ between frames. With the ADC rate $f_s = 1.25$ GSa/s, the complex sample rate after decimation
and the usable span are

$$
f_{s,c} = \frac{f_s}{R_\text{tot}},\qquad \text{span} \approx 0.8\,f_{s,c} , \tag{1}
$$

where the factor 0.8 leaves room for the decimation filter's transition band. A Hann window has an equivalent noise
bandwidth of 1.50 bins, so the resolution bandwidth is

$$
\text{RBW} = 1.50\,\frac{f_{s,c}}{N} . \tag{2}
$$

The 1.50 bins hold exactly for the periodic Hann window, $w_n = \tfrac12\left[1 - \cos(2\pi n/N)\right]$ for
$n = 0, \dots, N-1$, at every $N \ge 3$. Its sums are $\sum w_n = N/2$ and $\sum w_n^2 = 3N/8$, so its equivalent
noise bandwidth $N \sum w_n^2 / (\sum w_n)^2$ is $N \cdot (3N/8)/(N/2)^2 = 1.5$ bins. The symmetric form, with
$N - 1$ in place of $N$ in the cosine, has $\sum w_n = (N-1)/2$ and $\sum w_n^2 = 3(N-1)/8$, hence $1.5\,N/(N-1)$
bins: 1.5015 at $N$ = 1024, a negligible 0.004 dB, but 1.600 at $N$ = 16. OOS's own analyser uses the symmetric
form, whose 1.600 bins at 16 points pull request #697 (dekajoule/oos) reported. The analyser had taken the
asymptotic 1.5 for its short windows. Since that pull request's fixes were merged with #700 on 1 December 2026
(commit 7c5b9f4f), it takes the bandwidth from the window's weights. Here the window table holds the periodic form,
for three reasons.
It gives exactly 1.50 bins at every length. Read at the strides of Section 14, it is exactly the periodic Hann
window of the shorter lengths, which the symmetric form is not. The three-tap kernel across neighbouring bins of
Section 3 equals it exactly.
OOS still computes the RBW from the coefficients it loads, so that another window reads correctly too.

With 50 % overlap, $H = N/2$, the analyser produces

$$
S = \frac{f_{s,c}}{H} = \frac{2 f_{s,c}}{N} \tag{3}
$$

spectra per second. A signal is captured whole by at least one frame, whatever its timing, if it lasts at least

$$
T_\text{100\,\%} = \frac{N + H - 1}{f_{s,c}} . \tag{4}
$$

An FFT engine that takes one sample per clock at $f_\text{clk} = 156.25$ MHz must see every sample twice because of
the overlap, so the number of engines is

$$
n_\text{FFT} = \left\lceil \frac{2 f_{s,c}}{f_\text{clk}} \right\rceil , \tag{5}
$$

one for $R_\text{tot} = 16$ and two for $R_\text{tot} = 8$ (Figure 1). The table evaluates Eqs. (1)–(5).

| $R_\text{tot}$ | $N$ | Span | RBW | Spectra per second | $T_\text{100\,\%}$ | FFT engines |
|---|---|---|---|---|---|---|
| 16 | 1024 | 62.5 MHz | 114.4 kHz | 152,588 | 19.6 µs | 1 |
| 16 | 2048 | 62.5 MHz | 57.2 kHz | 76,294 | 39.3 µs | 1 |
| 16 | 4096 | 62.5 MHz | 28.6 kHz | 38,147 | 78.6 µs | 1 |
| 16 | 8192 | 62.5 MHz | 14.3 kHz | 19,073 | 157.3 µs | 1 |
| 16 | 16384 | 62.5 MHz | 7.2 kHz | 9,537 | 314.6 µs | 1 |
| 8 | 2048 | 125 MHz | 114.4 kHz | 152,588 | 19.7 µs | 2 |
| 8 | 4096 | 125 MHz | 57.2 kHz | 76,294 | 39.3 µs | 2 |
| 8 | 8192 | 125 MHz | 28.6 kHz | 38,147 | 78.6 µs | 2 |

Keysight's Infiniium MXR, whose real-time spectrum mode is specified in this much detail, follows the same rules with
a record of 4096 samples and a hop of 2000 (Section 14).

**The decimation filter.** The fabric sees 8 samples per clock. An NCO and a complex mixer bring the span to zero
frequency (16 DSP slices, main note Eq. 20). A five-stage, i.e. fifth-order, CIC filter decimates by 8 (by 4 for
$R_\text{tot} = 8$). It is built polyphase so that it takes 8 samples per clock, as three binomial stages
$(1 + z^{-1})^5$ that each decimate by 2, or two of them for $R_\text{tot} = 8$; their cascade has the response of the
five-stage CIC. A 48-tap FIR decimates by 2 and flattens the passband; Section 3 shows that the flattening can move
after the FFT, which turns the FIR into a cheaper half-band filter.
- *The CIC stage.* Its output runs at $2 f_{s,c}$. Components near $2 f_{s,c} - 0.4 f_{s,c} = 1.6 f_{s,c}$ fold onto
  the edge of the span when it decimates. There five stages attenuate by
  $\left|\sin(0.8\pi)/(8\sin(0.1\pi))\right|^{5} = 0.238^{5}$, i.e. 62 dB, and by 60 dB when the CIC decimates by 4.
- *The FIR stage.* Decimating by 2 folds components from $0.6 f_{s,c}$ upwards onto the span, so its transition band
  runs from $0.4 f_{s,c}$ to $0.6 f_{s,c}$, a width of $\Delta\omega = 2\pi \times 0.2 f_{s,c}/(2 f_{s,c}) = 0.63$ rad
  at its input rate. Kaiser's estimate for 60 dB, $(60 - 8)/(2.285\,\Delta\omega) = 36$ taps, leaves margin in 48.

The ADC's own spurs, at −68 to −77 dBc after offset matching (main note Section 5.10), then set the floor, not the
filter.

![Figure 1](figures/flow/rt_r8.png)

*Figure 1. Decimation by $R_\text{tot} = 8$ for the 125 MHz span: the polyphase CIC decimates by 4 and the 48-tap FIR by 2 (48 DSP slices), and because an FFT engine takes one sample per clock at 156.25 MHz and must see every sample twice, two engines share the output (Eq. 5), giving RBW from 114.4 kHz at $N$ = 2048 to 28.6 kHz at 8192 (Section 2). The plan does not say how the samples are split between the two engines, so the figure leaves that open. Section 3 finds that "a 125 MHz span fits with two FFT engines (F3, H2) at about 64 % of the DSP slices". Script: `scripts_archive/flow_rtsa.py`.*

**Levels and rows.** The display needs the level in dB. A power $P = |X|^2$ held as a fixed-point number is written
as $P = 2^{e} m$ with $1 \le m < 2$. The exponent $e$ is a leading-zero count, and $\log_2 m$ comes from a table of
1024 entries in half a block RAM. Then

$$
L = 10\log_{10} P = (10\log_{10} 2)\,(e + \log_2 m),\qquad r = \left\lfloor \frac{L - L_\text{bot}}{\Delta} \right\rfloor ,
\qquad \Delta = \frac{L_\text{top} - L_\text{bot}}{R} , \tag{6}
$$

where $r$ is the row of the density map, clipped to $0 \ldots R-1$, and $R$ rows span the display range from
$L_\text{bot}$ to $L_\text{top}$. A 1024-entry table resolves $\log_2 m$ to about $1.4\times10^{-3}$, i.e. 0.004 dB.

Figure 2 shows the chain and where the three options for the density map branch off (Sections 5 to 7).

![Figure 2](figures/rtsa_block_diagram.png)

*Figure 2. The spectrum-analyser image and the three ways of building the density map. Option F (blue) keeps the
difference map in block RAM, where a sweep reads and clears it and sends it by DMA, and the RK3399 forms the running
sums of Eq. (10); option H (red) streams two row indices per column and the RK3399 builds the map; option P (green)
keeps the displayed brightness in block RAM, and the RK3399 only colours and draws it. All three share the FPGA front
end, whose FFT engine includes the window and $|X|^2$, and F and H share the host's persistence, density and colour
stage of Eq. (12). Script: `scripts_archive/rtsa_block_diagram.py`.*

## 3. What fits into a dedicated image

The FPGA's block RAM decides how large the density map can be if it lives in the FPGA, and how long the FFT can be.
This section counts it.

**The infrastructure every image needs** (Figure 3) is the PCIe DMA (XDMA, Gen2 ×4: 14,318 LUTs and 28 BRAM36, the upper row of
AMD's table), ADC capture (3,000 LUTs, 2 BRAM36) and registers and clocks (1,500 LUTs, 1 BRAM36). Together they take
18,818 LUTs (41 %) and 31 BRAM36 (33 %) before any signal processing. An XDMA configured for the card-to-host
direction only, or a lighter DMA engine, would free part of its block RAM; that has not been quantified.

![Figure 3](figures/flow/rt_infra.png)

*Figure 3. The infrastructure every image needs: ADC capture of the 28 lanes (3,000 LUTs, 2 BRAM36), registers and clocks (1,500 LUTs, 1 BRAM36), and the PCIe DMA, an XDMA Gen2 ×4 with 14,318 LUTs and 28 BRAM36 that writes into the RK3399's 4 GB of memory. Together they take 18,818 LUTs (41 %) and 31 BRAM36 (33 %) before any signal processing (Section 3). The dotted variant, an XDMA for the card-to-host direction only or a lighter DMA engine, would free part of the DMA's block RAM, but "that has not been quantified" (Sections 3 and 11). Script: `scripts_archive/flow_rtsa.py`.*

**An FFT engine** (pipelined radix-2², window, $|X|^2$) needs block RAM for a hop buffer of $N$ complex samples
(32 bits each), the feedback delay lines (about $N$ words of 40 bits), the twiddle tables (about $12N$ bits) and the
window table ($9N$ bits). With a quarter lost to packing, and half a BRAM36 for the $\log_2$ table of Eq. (6),

$$
B_\text{FFT} \approx \left\lceil 1.25 \times \frac{93\,N\ \text{bit}}{36{,}864\ \text{bit}} + 0.5 \right\rceil , \tag{7}
$$

which gives 4, 7, 14, 27 and 53 BRAM36 for $N$ = 1024, 2048, 4096, 8192 and 16384. The engine's DSP count is
$3(\lceil \log_4 N \rceil - 1) + 4$, i.e. 16 to 22 slices.

**The bins must come in natural order.** A pipelined FFT delivers its bins in bit-reversed order. Only a map with
one point per bin could take them in that order (Figure 4). Column peaks, vertical connection, the traces and the even/odd banks
of option P (Section 7) all need neighbouring bins one after the other. Each engine therefore gets a buffer of $N$
levels of 16 bits after the level stage (Figure 5). One buffer suffices if writing and reading swap between natural and
bit-reversed addresses every frame, since bit reversal is its own inverse. That costs $\lceil 16N/36{,}864 \rceil$ =
1, 1, 2, 4 and 8 BRAM36 for $N$ = 1024 to 16384.

![Figure 4](figures/flow/rt_bitrev.png)

*Figure 4. The alternative to the buffer: the levels go to the map in the bit-reversed order in which the FFT delivers them, with no reorder buffer. Section 3 sets it aside, since "only a map with one point per bin could take them in that order", while column peaks, vertical connection, the traces and option P's even/odd banks need neighbouring bins one after the other. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 5](figures/flow/rt_nob.png)

*Figure 5. The natural-order buffer: the pipelined radix-2² FFT delivers its bins in bit-reversed order, so each engine gets one buffer of $N$ levels of 16 bits after the level stage, written in one address order and read in the other, the two swapping every frame since bit reversal is its own inverse. It costs $\lceil 16N/36{,}864 \rceil$ = 1, 1, 2, 4 and 8 BRAM36 for $N$ = 1024 to 16384 (Section 3). It is required because "the bins must come in natural order": column peaks, vertical connection, the traces and the even/odd banks of option P all need neighbouring bins one after the other. Script: `scripts_archive/flow_rtsa.py`.*

**A density map in block RAM** with 9-bit cells uses each BRAM36 as 4096 addresses of 9 bits, so

$$
B_\text{map} = \left\lceil \frac{C\,R}{4096} \right\rceil \tag{8}
$$

BRAM36 hold $C$ columns by $R$ rows: 32 for 512 × 256, 24 for 512 × 192, 16 for 512 × 128 and 128 for 1024 × 512.
The ninth bit of each byte lane comes free with this width. The main note's Eq. (25) counted bits instead and gave
29 BRAM36 for 512 × 256 × 8 bit; laid out in the 4K × 9 shape the same map takes 32.

**The design points.** The table, drawn as shares of the device in Figure 6, combines these blocks with the front end and the rest of the chain:
- *The front end:* NCO, mixer, polyphase CIC and the 48-tap FIR, counted item by item. That gives 4,800 LUTs,
  5,700 flip-flops, 40 DSP and 4 BRAM36 for $R_\text{tot} = 16$, and 4,300 LUTs, 5,200 flip-flops, 64 DSP and
  4 BRAM36 for 8 (Section 13).
- *The level and column logic:* 800 LUTs, 1 DSP, 1 BRAM36, plus the natural-order buffer of each engine.
- *Traces:* 600 LUTs and one BRAM36 per 512 columns.
- *The frequency-mask trigger:* 500 LUTs, 1 BRAM36. An MXR-style trigger with eight zones tested on every bin is
  the alternative of Section 14.
- *Where marked, the I/Q capture* into the FPGA-side DDR3 (the ×16 controller and its capture logic): 6,064 LUTs,
  6 BRAM36.
- *The map:* the F points carry a map engine (1,500 LUTs, 1 BRAM36) and the map of Eq. (8). The P point has the same
  plus three DSP slices, for rise, decay and the average trace it takes from fosphor (Section 7). The H points carry a
  stream formatter (500 LUTs, 2 BRAM36) instead.

The verdicts use 85 % of LUTs, DSP slices or block RAM as the practical limit for placement and timing at
156.25 MHz, a rule of thumb rather than a property of these designs. Every block except the DMA and the DDR3
controller carries an uncertainty of about ±30 %.

| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| F1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 31,968 (69 %) | 39,553 (43 %) | 60 (38 %) | 79 (83 %) | tight |
| F2: 62.5 MHz, $N$ = 2048, map 512 × 192, I/Q capture | 38,032 (82 %) | 44,490 (48 %) | 60 (38 %) | 77 (81 %) | tight |
| F3: 125 MHz, $N$ = 2048, map 512 × 128 | 36,418 (79 %) | 45,553 (49 %) | 103 (64 %) | 71 (75 %) | fits |
| P1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 31,968 (69 %) | 39,553 (43 %) | 63 (39 %) | 79 (83 %) | tight |
| H1: 62.5 MHz, $N$ = 8192, I/Q capture | 37,632 (81 %) | 44,090 (48 %) | 63 (39 %) | 78 (82 %) | tight |
| H2: 125 MHz, $N$ = 4096 | 36,018 (78 %) | 45,153 (49 %) | 103 (64 %) | 73 (77 %) | fits |
| Rejected: F with $N$ = 4096 and a 512 × 256 map | 32,268 (70 %) | 39,953 (43 %) | 60 (38 %) | 87 (92 %) | over the limit |
| Rejected: F with a 512 × 256 map and I/Q capture | 38,032 (82 %) | 44,490 (48 %) | 60 (38 %) | 85 (89 %) | over the limit |
| Rejected: H with $N$ = 16384 | 31,868 (69 %) | 39,553 (43 %) | 63 (39 %) | 102 (107 %) | over the limit |

![Figure 6](figures/rtsa_budget.png)

*Figure 6. Share of the XC7Z015 used by the design points of the table: F keeps hit counts in the FPGA, P keeps the
displayed brightness there, H builds the map on the RK3399. Script: `scripts_archive/rtsa_budget.py`.*

What the table says:
- **Block RAM binds first.** A map in the FPGA costs the FFT length: with a 512 × 256 map the FFT stops at
  $N$ = 2048 (RBW 57 kHz at 62.5 MHz span), and I/Q capture forces the map down to 512 × 192.
- **With I/Q capture the LUTs come close too.** F2 and H1 reach 81–82 % of the LUTs as well as of the block RAM, so
  they are tight on both.
- **A map on the RK3399 frees the block RAM for the FFT.** H1 reaches $N$ = 8192 (RBW 14.3 kHz) with I/Q capture;
  $N$ = 16384 does not fit even without it.
- **Option P costs what option F costs.** It uses the same 9-bit cells, so P1 is F1 plus three DSP slices, for its
  rise and decay units and for the average trace of fosphor's `f15_avg.v` (Section 7).
- **A 125 MHz span fits** with two FFT engines (F3, H2) at about 64 % of the DSP slices.
- **A 250 MHz span does not.** At $R_\text{tot} = 4$ the decimation FIR runs at 4 samples per clock and the FFT
  needs four engines; with symmetric filters that is about 96 + 64 + 16 = 176 DSP slices, more than the device has (Figure 7).
- **A map at the screen's full resolution is neither needed nor possible in the FPGA.** 1024 × 512 cells would need
  128 BRAM36 by Eq. (8), more than the whole device. Section 8 sets out which sizes are useful and the largest in each
  case; in the FPGA it is about 150,000 cells at best, 768 × 192 or 512 × 256.

![Figure 7](figures/flow/rt_span250.png)

*Figure 7. A 250 MHz span at $R_\text{tot} = 4$: the decimation FIR runs at 4 samples per clock and the FFT needs four engines (Eq. 5). With symmetric filters that is about 96 + 64 + 16 = 176 DSP slices, more than the 160 of the XC7Z015, so Section 3 concludes that "a 250 MHz span does not" fit. The plan does not assign the three terms to blocks or state the CIC's decimation at this rate, so the figure marks the FIR and the four engines together as the limit. Script: `scripts_archive/flow_rtsa.py`.*

**Saving resources in the front end.** The 48-tap FIR has two jobs. It removes what would alias when the rate
halves, and it flattens the passband that the CIC makes droop. Only the first has to happen before the FFT. Each
possible merge with the stages after it, priced in the resources it saves and costs:
- *The droop correction moves after the FFT.* Five CIC stages fall by
  $5 \times 20\log_{10}\lvert \sin(\pi f R_\text{CIC}/f_s) / (R_\text{CIC} \sin(\pi f/f_s)) \rvert$. That is
  −2.85 dB at the edge of the 62.5 MHz span ($f$ = 31.25 MHz, $R_\text{CIC}$ = 8) and −2.72 dB at the edge of the
  125 MHz span (62.5 MHz, $R_\text{CIC}$ = 4). For a spectrum display it is a fixed dB offset per column, added where
  Eq. (6) subtracts $L_\text{bot}$. That needs a table of $C$ entries of 16 bits, about 200 LUTs, and no DSP slice (Figure 8).
  At the span's edge the droop changes by about 0.02 dB across a column of 3.2 bins, far below a row.
  The analog front end's response over the span can go into the same table. It would be measured on our own unit,
  since OOS keeps vendor calibration files out of its tree (its ADR 0013). OOS computes the table on the RK3399, the
  CIC's droop at each column's centre from the expression above plus, once measured, the front end's response at
  the centre frequency and input range, and writes its $C$ entries through the host registers whenever the span,
  the number of columns, the centre frequency or the input range changes. With the settings counter of Section 14
  (lesson 5), the table is written before the counter advances, so that every spectrum with the new count carries
  the new table. Every level formed after the corrected subtraction carries the correction: the rows of the map, the
  column levels of the traces and of the mask trigger, the 12-bit level of the zone trigger and the bytes of the
  H-bins stream. The last two are per bin: each bin takes the entry of the table column it falls in, an error of
  about 0.02 dB at the span's edge (above). In option H the host can therefore still form and zoom its own columns,
  and no per-bin table is needed, which would take $0.8N$ entries of 16 bits, 1 BRAM36 at $N$ = 2048 and 3 at 8192.
  Captured I/Q keeps the droop, and the host corrects it when it analyses the record.
- *The decimating filter then becomes a half-band.* With no droop to correct, it only has to pass up to
  $0.4 f_{s,c}$ and stop from $0.6 f_{s,c}$. That band is symmetric about half its input band, which is the shape
  of a half-band filter, whose every other coefficient is zero. A Kaiser-window design reaches 60 dB with 47 taps,
  25 of them non-zero, i.e. 12 multipliers per output with symmetry. At $R_\text{tot} = 16$ one output every second
  clock, for I and Q, needs $12 \times 2 \times 0.5 = 12$ DSP slices instead of 24; at $R_\text{tot} = 8$ it needs
  24 instead of 48.
- *Dropping the decimating filter does not pay.* The CIC alone keeps 60 dB of alias rejection only up to 0.2 of its
  output rate: 63.1 dB there, 29.7 dB at 0.4. Keeping 62.5 MHz of span would take an FFT at twice the rate and twice
  the length. At $N$ = 2048 that is two engines of 4096 points and 32 instead of 8 BRAM36: +24 BRAM36 to save
  24 DSP slices. At $N$ = 4096 and 8192 it is +46 and +91 BRAM36 (Figure 9).
- *Windowing after the FFT does not pay either.* A Hann window can be applied after the FFT as a three-tap kernel
  across neighbouring bins, which saves the window table and two DSP slices per engine. But the neighbours must then
  arrive in natural order as complex values, so the buffer above holds 40-bit instead of 16-bit words. That buffer
  alone takes $\lceil 40N/36{,}864 \rceil$ = 3 BRAM36 at $N$ = 2048 and 9 at 8192. The 16-bit buffer and the window
  table that it replaces take 2 and 7 together (1 + 1 and 4 + 3, the table with the quarter for packing of Eq. 7), so
  the variant costs one BRAM36 more per engine at 2048 and two more at 8192 (Figure 10).
- *A trade rather than a merge: the CIC adders in DSP slices.* The polyphase CIC is 98 adders of about 24 bits at
  $R_\text{tot} = 16$ and 84 at 8, i.e. 2,352 and 2,016 LUTs raw. In SIMD mode a DSP48E1 makes two 24-bit additions,
  so they fit in 49 and 42 DSP slices. That frees about 3,550 LUTs with the allowance, 7.7 points of the device (Figure 11).

![Figure 8](figures/flow/rt_fe_b.png)

*Figure 8. The recommended front end: the CIC keeps its droop (−2.85 dB at the edge of the 62.5 MHz span, −2.72 dB at 125 MHz), the decimating filter becomes a 47-tap half-band with 25 non-zero taps (12 DSP slices instead of 24 at $R_\text{tot} = 16$, 24 instead of 48 at 8), and a table of $C$ entries of 16 bits (about 200 LUTs, no DSP slice), which can also hold the analog front end's response, adds a fixed dB offset per column where Eq. (6) subtracts $L_\text{bot}$. Captured I/Q keeps the droop, and the RK3399 corrects it when it analyses the record. OOS computes the table and writes it at every change of span, number of columns, centre frequency or input range, and every level formed after the corrected subtraction carries the correction: the map's rows, the traces, the triggers' levels and the H-bins bytes. Section 3 finds that it "changes no verdict" and "needs no compensation design, so it is the front end to build from the start". Script: `scripts_archive/flow_rtsa.py`.*

![Figure 9](figures/flow/rt_fe_d.png)

*Figure 9. Dropping the decimate-by-2 filter: the CIC alone keeps 60 dB of alias rejection only up to 0.2 of its output rate (63.1 dB there, 29.7 dB at 0.4), so keeping 62.5 MHz of span would take an FFT at twice the rate and twice the length. At $N$ = 2048 that means two engines of 4096 points and 32 instead of 8 BRAM36, i.e. +24 BRAM36 to save 24 DSP slices, and +46 and +91 BRAM36 at $N$ = 4096 and 8192. Section 3 rejects it: "dropping the decimating filter does not pay". Script: `scripts_archive/flow_rtsa.py`.*

![Figure 10](figures/flow/rt_fe_e.png)

*Figure 10. The Hann window applied after the FFT as a three-tap kernel across neighbouring bins, which saves the window table and two DSP slices per engine; the plan implies but does not state that $|X|^2$ and the levels follow the kernel. The neighbours must then arrive in natural order as complex values, so the buffer holds 40-bit instead of 16-bit words: 3 BRAM36 at $N$ = 2048 and 9 at 8192, against 2 and 7 for the 16-bit buffer and the window table together, one BRAM36 more per engine at 2048 and two more at 8192. Section 3 rejects it: "windowing after the FFT does not pay either". Script: `scripts_archive/flow_rtsa.py`.*

![Figure 11](figures/flow/rt_fe_c.png)

*Figure 11. The CIC adders moved into DSP slices on top of the half-band front end: in SIMD mode a DSP48E1 makes two 24-bit additions, so the polyphase CIC's 98 adders fit in 49 DSP slices at $R_\text{tot} = 16$ and its 84 adders in 42 at 8. That frees about 3,550 LUTs with the allowance, 7.7 points of the device, and brings F2 and H1 to 74–75 % of the LUTs, at the price of 61–76 % of the DSP slices. Section 3 calls it worth doing "if the synthesis shows the LUTs binding". Script: `scripts_archive/flow_rtsa.py`.*

The design points with these front ends, as LUTs / DSP slices / BRAM36. The last three rows are cases that the counted
front end puts over the limit:

| Design point | As counted | Half-band, droop per column | Half-band, droop per column, CIC adders in DSP |
|---|---|---|---|
| F1 | 69 % / 38 % / 83 %, tight | 70 % / 30 % / 83 %, tight | 62 % / 61 % / 83 %, tight |
| F2 (I/Q capture) | 82 % / 38 % / 81 %, tight | 83 % / 30 % / 81 %, tight | 75 % / 61 % / 81 %, tight |
| F3 (125 MHz) | 79 % / 64 % / 75 %, fits | 79 % / 49 % / 75 %, fits | 73 % / 76 % / 75 %, fits |
| P1 | 69 % / 39 % / 83 %, tight | 70 % / 32 % / 83 %, tight | 62 % / 62 % / 83 %, tight |
| H1 (I/Q capture) | 81 % / 39 % / 82 %, tight | 82 % / 32 % / 82 %, tight | 74 % / 62 % / 82 %, tight |
| H2 (125 MHz) | 78 % / 64 % / 77 %, fits | 78 % / 49 % / 77 %, fits | 72 % / 76 % / 77 %, fits |
| H, 125 MHz, $N$ = 2048, I/Q capture | 90 % / 64 % / 66 %, over | 90 % / 49 % / 66 %, over | 84 % / 76 % / 66 %, tight |
| H, 125 MHz, $N$ = 4096, I/Q capture | 91 % / 64 % / 83 %, over | 92 % / 49 % / 83 %, over | 85 % / 76 % / 83 %, tight |
| F, 125 MHz, $N$ = 2048, 384 × 192, I/Q capture | 92 % / 64 % / 83 %, over | 92 % / 49 % / 83 %, over | 86 % / 76 % / 83 %, over |

What the table says:
- **The half-band with the droop per column changes no verdict,** because DSP slices do not bind here. It frees 12
  to 24 of them and needs no compensation design, so it is the front end to build from the start.
- **The CIC adders in DSP slices relieve the LUTs where I/Q capture makes them tight.** F2 and H1 drop to 74–75 % of
  the LUTs and stay tight on block RAM only. Option H at 125 MHz with I/Q capture comes within reach, at the limit for
  $N$ = 4096 (84.9 % of the LUTs; 86.2 % at 8192). Option F there fits only at $N$ = 1024, at 84.5 % of the LUTs and
  with a map of at most 512 × 192 or 768 × 128 (79 or 80 BRAM36); at 2048 it needs 85.8 %. The price is 61–76 % of the DSP slices, so this is worth doing if the
  synthesis shows the LUTs binding.
- **Block RAM does not change** in any variant, so the map sizes and FFT lengths of Section 8 stand.
- **Time-domain outputs are different.** The DDC and digitiser outputs of the companion note
  `DDC_and_hires_implementation_plan.md` cannot be corrected per column. There, the analog equalising goes into the
  compensation filter's coefficients at no cost.

The front-end figures are the companion note's (`scripts_archive/dhr_merge_options.py`). The design points are
recomputed with this plan's budget in `scripts_archive/rtsa_frontend_merge.py`.

**A preview of the input.** While the RTSA image runs, the scope's own display is gone, but the input's range,
coupling and offset still have to be right before a spectrum can be trusted. Checking them needs the raw samples, not
the spectrum: the spectrum shows only what lies inside the span, and the input's DC level, signals outside the span
and clipping at the ADC never reach it. Very little is needed for this check. Tektronix's TDS1000B and TDS2000B
oscilloscopes keep "2.5K points at all time bases on all models", at 8-bit vertical resolution, on a ¼ VGA display,
i.e. 320 pixels wide (data sheet 3GW-19558-2, p. 3). OOS draws its waveforms into maps of 970 × 448 pixels
(Section 7), so a record of 1k samples gives about one sample per column. The preview therefore needs no processing
of its own:
- *A snapshot of what the chain already receives.* When the host writes a register, the next 128 clocks of the input
  channel's samples, taken before the NCO, go into a buffer, and a done flag is set. The host reads the buffer through
  the DMA as one more packet type. At 8 samples per clock that is $128 \times 8 = 1024$ consecutive samples, which
  span $1024 / (1.25\ \text{GSa/s}) = 0.82\ \mu\text{s}$. There is no trigger and no decimation. The host computes the
  minimum, maximum and mean of each snapshot and draws successive snapshots with persistence, so a signal slower than
  the window shows its swing as the trace moves from one snapshot to the next. At 30 snapshots per second the
  read-out is $30 \times 1024 \times 1.5\ \text{B} = 46$ kB/s (Figure 12).
- *A near-rail counter for what the snapshots miss.* Thirty snapshots of 0.82 µs cover
  $30 \times 0.82\ \mu\text{s} = 24.6\ \mu\text{s}$ of each second, a fraction of $2.5\times10^{-5}$. A counter
  therefore watches every sample. It counts the clocks in which any of the 8 samples has its top 4 bits all ones or
  all zeros, i.e. lies within 1/16 of either end of the ADC's range. Whether the analog front end saturates before the
  ADC reaches its end codes is not known; Step 0 of Section 10 can find out. Every own image is to carry a clip
  monitor in its shared part, with thresholds set by the host, a peak hold and a clip bit in each packet header
  (`Own_images_organisation_plan.md`, Section 4). With that monitor in place, this counter is part of it and can be
  dropped from the snapshot.
- *Not the FFT's hop buffer.* The hop buffer already holds $N$ samples at no extra cost, but they are complex samples
  after the NCO, mixer, CIC and FIR. The input's DC level sits at $-f_\text{NCO}$, usually outside the span, and
  clipping caused by a signal outside the span does not show, so the hop buffer cannot answer this question (Figure 13).
- *Not a scope-style preview either.* The images of one feature each in the companion note
  `DDC_and_hires_implementation_plan.md` (Section 6.4) carry a preview with an edge trigger, a record of 16 k samples,
  and decimation by keeping one sample in $N$ or the minimum and maximum of $N$ (Figure 14). It takes 1,750 LUTs, 1,600
  flip-flops and 5.5 BRAM36 with the allowance (`scripts_archive/preview_scope_budget.py`). Its record length sets
  only its block RAM, and 528 of its 1,144 raw LUTs are the minimum/maximum decimation, which this check does not
  need.

![Figure 12](figures/flow/rt_pv_snap.png)

*Figure 12. The input preview: when the host arms it, the next 128 clocks of raw samples, taken before the NCO (1024 samples, 0.82 µs, 96 bits per clock), go into a record of 1.5 BRAM36 or 384 LUTs of distributed RAM, a done flag is set, and the host reads the record by DMA as one more packet type (46 kB/s at 30 snapshots per second) and draws minimum, maximum and mean with persistence. A counter of clocks in which any sample lies within 1/16 of either end of the range watches every sample; the dotted block is the fallback of Section 11, a threshold set by the host (16 comparisons of 8 bits, about 200 LUTs with the allowance). With the allowance the preview takes 300 LUTs, or 850 with the record in distributed RAM, 400 flip-flops and no DSP slice, and "the snapshot changes no verdict" (Section 3). Script: `scripts_archive/flow_rtsa.py`.*

![Figure 13](figures/flow/rt_pv_hop.png)

*Figure 13. The FFT's hop buffer used as the preview: it holds $N$ samples at no extra cost, but they are complex samples after the NCO, mixer, CIC and FIR. The input's DC level sits at $-f_\text{NCO}$, usually outside the span, and clipping caused by a signal outside the span does not show, so Section 3 concludes that "the hop buffer cannot answer this question". Script: `scripts_archive/flow_rtsa.py`.*

![Figure 14](figures/flow/ddc_preview_scope.png)

*Figure 14. The basic preview scope of the images of one feature each in `DDC_and_hires_implementation_plan.md`, Section 6.4, which this plan does not use for its input check: an edge trigger on one channel stops a record of 16 k samples in block RAM, written after decimation by one sample in $N$ or the minimum and maximum of $N$, and the read-out sends the record through the DMA with the 48-bit clock count at the trigger. It takes 1,750 LUTs, 1,600 flip-flops and 5.5 BRAM36 with the allowance (`scripts_archive/preview_scope_budget.py`), and 528 of its 1,144 raw LUTs are the minimum/maximum decimation, which the check of range, coupling and offset does not need; the snapshot of Figure 12 makes that check for 300 LUTs with the allowance (Section 3). Script: `scripts_archive/flow_ddc.py`.*

The snapshot's memory is set by its width, not its depth. The ADC delivers $8 \times 12 = 96$ bits per clock. In
simple dual-port use a BRAM18 is at most 36 bits wide (512 × 36), so the record needs $\lceil 96/36 \rceil = 3$
BRAM18, i.e. 1.5 BRAM36, for any depth up to 512 clocks; 128 clocks use a quarter of them. In distributed RAM (LUTs
used as memory, in RAM64X1D blocks of 64 words × 1 bit in 2 LUTs) the same record takes
$\lceil 128/64 \rceil \times 2 \times 96 = 384$ LUTs raw; a denser packing (RAM64M, 64 words × 3 bits in 4 LUTs)
would take about two thirds of that. Counted item by item with the companion note's rules:

| Item | LUTs, raw | Flip-flops, raw | BRAM36 |
|---|---|---|---|
| Record, 128 clocks × 96 bits | 0, or 384 in distributed RAM | 0 | 1.5, or 0 in distributed RAM |
| Write address, arm and done | 27 | 17 | 0 |
| Read-out into the DMA: read address, 96 to 64 bits | 67 | 107 | 0 |
| Near-rail flags, 8 samples × 2, combined into one flag | 20 | 1 | 0 |
| Near-rail counter, 24 bits | 24 | 24 | 0 |
| Host registers, 2 × 32 bits with read-back | 32 | 96 | 0 |
| Sum | 170, or 554 | 245 | 1.5, or 0 |
| With the allowance of 1.5, rounded up to 50 | **300, or 850** | **400** | **1.5, or 0** |

It needs no DSP slice. The design points with the snapshot, with the half-band front end recommended above, as LUTs /
BRAM36 (BRAM36 count in brackets):

| Design point | Without the preview | Snapshot in block RAM | Snapshot in distributed RAM |
|---|---|---|---|
| F1 | 69.6 % / 83.2 % (79), tight | 70.3 % / 84.7 % (80.5), tight | 71.5 % / 83.2 % (79), tight |
| F2 (I/Q capture) | 82.8 % / 81.1 % (77), tight | 83.4 % / 82.6 % (78.5), tight | 84.6 % / 81.1 % (77), tight |
| F3 (125 MHz) | 79.3 % / 74.7 % (71), fits | 79.9 % / 76.3 % (72.5), fits | 81.1 % / 74.7 % (71), tight |
| P1 | 69.6 % / 83.2 % (79), tight | 70.3 % / 84.7 % (80.5), tight | 71.5 % / 83.2 % (79), tight |
| H1 (I/Q capture) | 81.9 % / 82.1 % (78), tight | 82.5 % / 83.7 % (79.5), tight | 83.7 % / 82.1 % (78), tight |
| H2 (125 MHz) | 78.4 % / 76.8 % (73), fits | 79.0 % / 78.4 % (74.5), fits | 80.2 % / 76.8 % (73), tight |

What the table says:
- **The snapshot changes no verdict** if its memory goes where there is more room. In block RAM it adds 0.65 points of
  the LUTs ($300/46{,}200$) and 1.6 points of the block RAM ($1.5/95$); in distributed RAM it adds 1.8 points of the
  LUTs ($850/46{,}200$) and no block RAM. Both are well inside the ±30 % of the estimated blocks (Section 13).
- **Where block RAM binds, the record goes into distributed RAM.** F1 and P1 then keep 83.2 % of the block RAM, and
  their LUTs rise to 71.5 %.
- **Elsewhere it goes into block RAM.** F2 stays at 83.4 % of the LUTs instead of 84.6 %, and F3 and H2 stay below
  80 % in every resource. For H1 both choices give 83.7 % in the larger of the two.

## 4. The density map: what the options share

Why it matters: the rasterisation and the counting scheme set the update rate that one of the two sides must carry.

**Rasterisation.** The FFT delivers $0.8N$ bins inside the span. Each display column $c$ covers $k = 0.8N/C$ bins.
For every spectrum, the column's run of rows goes from the lowest to the highest level among its bins, extended to
the last bin of the previous column so that the trace has no gaps. Its ends, $r_\text{lo}$ and $r_\text{hi}$, come
from Eq. (6). This "vertical connection" is a choice of this plan (Figure 15): every spectrum is drawn as an unbroken line, so a
single short event shows as a trace rather than as dots scattered over the rows where the spectrum is steep.
Tektronix's DPX, as its primer describes it, writes one point per column and spectrum instead (Figure 16), so that every column
collects the same number of hits (*DPX Acquisition Technology for Spectrum Analyzers Fundamentals*, Tektronix
37W-19638-6, 2012, p. 6 and Figure 6). Both rules suit options F and H below; option P can only use the second. With
one point per column,
$r_\text{hi} = r_\text{lo}$.

![Figure 15](figures/flow/rt_rast_vc.png)

*Figure 15. Rasterisation with vertical connection: for every spectrum, column $c$ takes the lowest and highest level among its $k = 0.8N/C$ bins and the previous column's last bin, and Eq. (6) turns them into $r_\text{lo}$ and $r_\text{hi}$, so that every spectrum is drawn as an unbroken line. On the noise floor such a run is 6.0–18.7 dB wide (Eq. 9), 16–49 rows of a 256-row map over 100 dB; it runs in the FPGA in option F and with H-pairs, and on the RK3399 with H-bins. It is "a choice of this plan" and suits options F and H, while option P can only use one point per column (Section 4). Script: `scripts_archive/flow_rtsa.py`.*

![Figure 16](figures/flow/rt_rast_pt.png)

*Figure 16. One point per column and spectrum, the rule of Tektronix's DPX: the run collapses to one row, $r_\text{hi} = r_\text{lo}$, and in option P that row comes from the largest of the column's bins so that a narrow signal is not lost (Sections 4 and 7). Both rules suit options F and H, while option P and the logarithmic counters of Section 5 can only use this one, because runs would need cell-by-cell updates (Eq. 9). Script: `scripts_archive/flow_rtsa.py`.*

**Why runs cannot be written cell by cell.** On the noise floor the power of one bin, in units of its mean, is
exponentially distributed, and its level is $10\log_{10}$ of it. A run spans the levels of $n = k + 1$ bins: the
column's own and the previous column's last. The smallest of $n$ independent such powers is again exponential, with
mean $1/n$, and the largest has the distribution function $(1 - e^{-x})^{n}$. Averaging the logarithms of both gives
the standard deviation of one level and the mean width of a run,

$$
\sigma_L = \frac{10}{\ln 10}\,\frac{\pi}{\sqrt{6}} = 5.57\ \text{dB},\qquad
\overline{W}_n = \frac{10}{\ln 10}\left[\ln n - \sum_{j=1}^{n} (-1)^{j-1}\binom{n}{j}\ln j\right] , \tag{9}
$$

where a non-integer $k$ mixes columns of $\lfloor k \rfloor$ and $\lfloor k \rfloor + 1$ bins. One bin per column
($n = 2$) gives $\overline{W}_2 = (10/\ln 10)\,2\ln 2 = 6.0$ dB. A map of 512 columns gives 7.8, 11.3, 15.0 and
18.7 dB at $N$ = 1024, 2048, 4096 and 8192 ($k$ = 1.6 to 12.8). The Hann window correlates neighbouring bins, which
narrows the runs by 0.4–1.2 dB in a simulation of the chain itself (Section 13), so these are slight overestimates.
With 100 dB over 256 rows (0.39 dB per row) a run covers $\overline{W}_n/\Delta + 1$ rows: 16 at one bin per column,
21 to 49 at 1.6 to 12.8 bins. Incrementing every cell of every run would multiply the update rate by that factor (Figure 17).

![Figure 17](figures/flow/rt_cell.png)

*Figure 17. Writing each run cell by cell: every row of every run is read, incremented and written back. With 100 dB over 256 rows a run covers 16 rows at one bin per column and 21 to 49 rows at 1.6 to 12.8 bins (Eq. 9), so this "would multiply the update rate by that factor", and Section 4 writes difference cells instead. Script: `scripts_archive/flow_rtsa.py`.*

**Difference cells.** Instead, each run is written as two updates into a difference map $D$ (Figure 18):

$$
D[c][r_\text{lo}] \mathrel{+}= 1,\qquad D[c][r_\text{hi}+1] \mathrel{-}= 1,\qquad
h[c][r] = \sum_{r'=0}^{r} D[c][r'] , \tag{10}
$$

where the hit count $h$ is recovered by a running sum down each column when the map is read. The update rate is then
two per column per spectrum, whatever the run length:

$$
U = 2\,C\,S . \tag{11}
$$

The running sum is linear, so this works only with linear counters; the logarithmic counters of Section 5 cannot
use it.

![Figure 18](figures/flow/rt_diff.png)

*Figure 18. Difference cells: each run becomes two updates, $+1$ at $r_\text{lo}$ and $-1$ at $r_\text{hi}+1$, into a difference map $D$, and a running sum down each column recovers the hit counts $h$ when the map is read (Eq. 10). The update rate is then $U = 2CS$ whatever the run length (Eq. 11), but the scheme "works only with linear counters" (Section 4). The roles are drawn as in option F, with the map in block RAM and the running sums on the RK3399; in option H every step runs on the RK3399. Script: `scripts_archive/flow_rtsa.py`.*

**Persistence, density and colour,** on the RK3399 in options F and H (Figure 19). Option P does persistence in the FPGA, and
its brightness takes the place of the density, while the RK3399's GPU still applies the palette (Section 7). Its
brightness law, Eq. (21), can also be applied on the host to counted hits (Figure 20). gr-fosphor does exactly that,
updating each cell once per batch of spectra from its hit count with the law's exact solution. With $h_k$ the hits
and $n_k$ the spectra of
display frame $k$,

$$
P_k = \alpha P_{k-1} + h_k,\qquad N_k = \alpha N_{k-1} + n_k,\qquad d = \frac{P_k}{N_k},\qquad
\alpha = e^{-\Delta t/\tau} , \tag{12}
$$

where $\Delta t$ is the frame interval, $\tau$ the persistence time ($\alpha = 0$ for persistence off, $\alpha = 1$
for infinite), and $d$ the density: the fraction of spectra that passed through the cell. At 30 frames per second
and $\tau$ = 1 s, $\alpha = e^{-1/30} = 0.967$. The colour index on a logarithmic scale is

$$
i = \operatorname{round}\!\left(255\,\frac{\log_{10} d - \log_{10} d_\text{min}}{-\log_{10} d_\text{min}}\right)
\quad \text{for } d \ge d_\text{min} , \tag{13}
$$

with 256 levels as on the stock display. The floor $d_\text{min}$ is set near one hit per persistence window, for
example $1/76{,}294 = 1.3\times10^{-5}$ for one second at $N$ = 2048. A single hit then stays visible, which is the
point of 100 % POI. The cost is one multiply-add, one logarithm (a table) and one palette look-up per cell and frame:
$1024 \times 512 \times 60 = 3.1\times10^{7}$ per second even for a 1024 × 512 map at 60 frames per second, light work for
the A72 cores.

![Figure 19](figures/flow/rt_hostdisp.png)

*Figure 19. Persistence, density and colour on the RK3399 in options F and H: each display frame adds its hits $h_k$ and spectrum count $n_k$ into decaying sums $P_k$ and $N_k$ with $\alpha = e^{-\Delta t/\tau}$, the density is $d = P_k/N_k$ (Eq. 12), and Eq. (13) maps it onto 256 logarithmic colour levels above $d_\text{min}$; at 30 frames per second and $\tau$ = 1 s, $\alpha$ = 0.967, and $d_\text{min} = 1.3\times10^{-5}$ for one second at $N$ = 2048 keeps a single hit visible. One multiply-add, one table logarithm and one palette look-up per cell and frame make $3.1\times10^{7}$ per second even for a 1024 × 512 map at 60 frames per second, "light work for the A72 cores" (Section 4). Script: `scripts_archive/flow_rtsa.py`.*

![Figure 20](figures/flow/rt_hostlaw.png)

*Figure 20. Option P's brightness law, Eq. (21), applied on the RK3399 to the hit counts of option F or H: each cell is updated once per batch of spectra with the law's exact solution, then coloured and drawn. Section 4 states only that this can be done and that gr-fosphor does exactly that, with no verdict and no cost. Script: `scripts_archive/flow_rtsa.py`.*

## 5. Option F: the histogram in the FPGA

Why it matters: this option spends block RAM to take the per-spectrum work off the RK3399 entirely, and it never
loses a spectrum.

**The map.** The difference map $D$ of Eq. (10) sits in block RAM (Figure 21), $C \times R$ cells of 9 bits, signed (−256 to
+255), in the 4K × 9 shape of Eq. (8). A three-stage read-modify-write pipeline applies the two updates per column.
Updates within one spectrum go to different addresses, and the same cell comes back only one spectrum later, far
beyond the pipeline's depth, so the pipeline needs no forwarding for its own updates.

**Reading it out.** A cell can collect at most one $\pm 1$ per spectrum, so 9-bit signed cells cannot overflow if
every cell is read and cleared at least

$$
F_r \ge \frac{S}{255} \tag{14}
$$

times per second: 299 Hz for $S$ = 76,294 (F1, F2) and 598 Hz for $S$ = 152,588 (F3). The read-and-clear sweeps the
map and sends it by DMA, two bytes per cell, so the PCIe link carries

$$
\Gamma_F = 2\ \text{B} \times C\,R\,F_r , \tag{15}
$$

78 MB/s for F1, 59 MB/s for F2 and 78 MB/s for F3, well inside the 575 MiB/s the maintainer's own image reached (main
note Section 6.3). The RK3399 forms the running sums of Eq. (10), $C R F_r$ additions per second (39 million for F1),
dense and vectorisable, and adds the result into the persistence buffer of Eq. (12).

**Memory ports.** Every update and every read-and-clear needs one read and one write. A true dual-port block RAM
gives one of each per clock, so the load per clock,

$$
\rho = \frac{U + C R F_r}{f_\text{clk}} = \frac{C}{N}\left(2 + \frac{R}{255}\right)\frac{2 f_{s,c}}{f_\text{clk}} , \tag{16}
$$

must stay below the number of banks. It is 0.75 for F1 and 0.69 for F2, so one bank suffices, and 1.25 for F3, which
needs two banks, split by even and odd columns. A clear can meet an update to the same cell inside the pipeline; an
address comparator over its three stages handles that (Figure 22), either by letting the update count towards the next read or
by holding it for one clock.

![Figure 21](figures/flow/rt_f.png)

*Figure 21. Option F in detail: a three-stage read-modify-write pipeline applies $+1$ and $-1$ per column (Eq. 10) to a difference map of signed 9-bit cells in block RAM, and a sweep in the FPGA reads and clears every cell at $F_r \ge S/255$ (Eq. 14), 299 Hz for F1 and F2 and 598 Hz for F3, sending two bytes per cell by DMA, 59–78 MB/s (Eq. 15). The RK3399 takes the stream from a ring buffer, forms the running sums ($CRF_r$ additions per second, 39 million for F1) and adds them into the persistence buffer of Eq. (12); a comparator over the pipeline's three stages handles a clear that meets an update, and the port load of Eq. (16), 0.75, 0.69 and 1.25 for F1 to F3, decides between one bank and two split by even and odd columns. F1 and F2 are tight and F3 fits (Section 3), and Section 9 picks F only "when exact densities or vertical connection are wanted". Script: `scripts_archive/flow_rtsa.py`.*

![Figure 22](figures/flow/rt_f_coll.png)

*Figure 22. Two ways to handle a clear from the read-and-clear sweep that meets an update to the same cell inside the pipeline: an address comparator over the three stages either lets the update count towards the next read (upper row) or holds it for one clock (lower row). Section 5 names both and does not choose between them. Script: `scripts_archive/flow_rtsa.py`.*

**A variant with logarithmic counters (F-log; Figure 23).** Where the read-and-clear stream of Eq. (15) comes close to
the link budget, as at 125 MHz and $N$ = 1024, where it needs 294 MB/s of the 300 MB/s budget (Section 8), the map can
instead be read only at the display rate. Each 9-bit cell then holds an approximate counter of the Morris kind: it is
incremented with probability $2^{-v/a}$ (a pseudo-random number compared with a table), and stands for
$\hat n = (2^{v/a} - 1)/(2^{1/a} - 1)$ hits. Its relative error and range are

$$
\varepsilon = \sqrt{\frac{2^{1/a} - 1}{2}},\qquad \hat n_\text{max} = \frac{2^{v_\text{max}/a} - 1}{2^{1/a} - 1} , \tag{17}
$$

7.4 % and 23,000 hits for $a = 64$ and $v_\text{max} = 511$, enough for the $305{,}176/30 = 10{,}173$ spectra of one
frame at 30 frames per second in that case. The cell value is already a logarithm, so it maps to colour almost
directly, and an exponential decay becomes a subtraction of $a\log_2(e)\,\Delta t/\tau$ per frame. The price is that
runs must be written cell by cell (Eq. 9), so the map stays at one hit per column, without vertical connection.

![Figure 23](figures/flow/rt_flog.png)

*Figure 23. Option F with logarithmic counters of the Morris kind (F-log), for when the read-and-clear stream of Eq. (15) comes close to the link budget, as at 125 MHz and $N$ = 1024, where it needs 294 MB/s of the 300 MB/s budget (Section 8), and the map is read only at the display rate instead: a pseudo-random number compared with a table increments a 9-bit cell $v$ with probability $2^{-v/a}$, and the cell stands for $\hat n = (2^{v/a} - 1)/(2^{1/a} - 1)$ hits. With $a = 64$ and $v_\text{max} = 511$ the relative error is 7.4 % and the range 23,000 hits (Eq. 17), enough for the 10,173 spectra of one frame at 30 frames per second in that case, and the cell value maps to colour almost directly. The price is that "the map stays at one hit per column, without vertical connection" (Section 5); the plan gives no resources for F-log and does not say where the per-frame decay, a subtraction of $a\log_2(e)\,\Delta t/\tau$, is applied. Script: `scripts_archive/flow_rtsa.py`.*

**For and against.**
- For: the FPGA counts every spectrum. What reaches the host is a dense stream of fixed rate (Eq. 15), written by DMA
  into a ring buffer and reduced by running sums. That work is small and vectorisable, so the POI hardly depends on
  how busy the host is.
- Against: block RAM limits the map, to about 150,000 cells at best and less with a longer FFT (Section 8), scaled to the plot
  area on the screen. Its read-modify-write engine, banking and read-and-clear arbitration are the most intricate part
  of the image. Changing $C$, $R$ or the level range means reprogramming and clearing the map.

## 6. Option H: the histogram on the RK3399

Why it matters: this option keeps the FPGA small and frees the map from the block-RAM limit, at the price of CPU time
on the RK3399.

**What the FPGA sends.** Two forms are possible:
- *H-pairs:* the two row indices $r_\text{lo}$ and $r_\text{hi}$ of every column of every spectrum, one byte each
  for up to 256 rows (two bytes each beyond), plus a spectrum number for loss detection (Figure 24);
- *H-bins:* one level byte per bin of the span, so that the host forms the columns itself and can change $C$, zoom or
  rescale without touching the FPGA (Figure 25).

The link then carries

$$
\Gamma_{H,\text{pairs}} = 2\ \text{B} \times C\,S,\qquad \Gamma_{H,\text{bins}} = 1\ \text{B} \times 0.8 N S = 1.6\ \text{B} \times f_{s,c} , \tag{18}
$$

39 MB/s or 125 MB/s for H1 with 1024 columns, and 156 MB/s or 250 MB/s for H2. The bin form does not depend on $N$.

![Figure 24](figures/flow/rt_hpairs.png)

*Figure 24. The H-pairs stream: the column logic sends the two row indices $r_\text{lo}$ and $r_\text{hi}$ of every column of every spectrum, one byte each for up to 256 rows and two bytes beyond, plus a spectrum number for loss detection. The link carries $2\ \text{B} \times C\,S$ (Eq. 18), 39 MB/s for H1 and 156 MB/s for H2 with 1024 columns, and the RK3399 applies two updates per column. Section 6 offers it as one of two forms without preferring either; Figure 2 draws this one. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 25](figures/flow/rt_hbins.png)

*Figure 25. The H-bins stream: the FPGA sends one level byte per bin of the span, and the RK3399 forms the columns itself, so it can change $C$, zoom or rescale without touching the FPGA. The link carries $1.6\ \text{B} \times f_{s,c}$ whatever $N$ and $C$ are (Eq. 18), 125 MB/s at 62.5 MHz and 250 MB/s at 125 MHz, both inside the 300 MB/s budget (Section 8), and the stream also serves as the test output of the front end in Step 2 (Section 10). Section 6 prefers neither form. The bytes carry the correction of the per-column droop table of Section 3; how the level byte is coded is not stated. Script: `scripts_archive/flow_rtsa.py`.*

**What the host does.** For every spectrum and column it applies the two updates of Eq. (10) to a difference map in
its own memory (Figure 26). With 16-bit cells a 512 × 256 map takes 256 KiB, a quarter of the A72 cluster's 1 MiB L2 cache, and
1024 × 512 would take all of it. Once per frame it forms the running sums, applies Eq. (12) and draws. The scattered
updates dominate:

$$
U = 2\,C\,S \le \eta\, n_c\, r_s , \tag{19}
$$

where $r_s$ is the rate at which one A72 core performs scattered increments into a map of that size, $n_c$ the cores
given to it and $\eta$ the fraction of their time. H1 needs $U$ = 39 million per second and H2 156 million. With
$\eta = 0.5$ on one core, H1 needs $r_s \ge 78$ million per second and H2 $r_s \ge 312$ million per second. $r_s$ has
not been measured on the RK3399; it is the first number to measure (Section 10).

![Figure 26](figures/flow/rt_h.png)

*Figure 26. Option H in detail: the FPGA sends H-pairs through the column logic or H-bins straight from the levels, through a formatter of 500 LUTs and 2 BRAM36 that adds spectrum numbers, and the link carries 39–250 MB/s for H1 and H2 (Eq. 18). On the RK3399 a ring buffer rides out stalls (Eq. 27; 64 MiB covers 0.27 s at 250 MB/s), H-bins are first reduced to columns, and two scattered updates per column and spectrum go into a difference map of 16-bit cells within $U = 2CS \le \eta\,n_c\,r_s$ (Eq. 19), after which the running sums feed persistence, density and colour once per frame. H1 is tight and H2 fits (Section 3), and Section 9 chooses H "if Eq. (19) holds with margin for the wanted $C$ and $S$ and no spectra are lost in a long run under full UI load". Script: `scripts_archive/flow_rtsa.py`.*

**For and against.**
- For: the map size is set by the host's rate, not by block RAM (Section 8), with exact counts and vertical
  connection at no extra cost in the FPGA. The FPGA part is the front end plus a small formatter, so the block RAM
  goes to a longer FFT and I/Q capture. The H-bins stream also serves as the test output of the front end.
- Against: the RK3399 must apply two updates per column of every spectrum. A ring buffer absorbs short stalls
  (Eq. 27), but a sustained deficit loses spectra, and with them the POI; the spectrum numbers in the stream make such
  a loss visible, but cannot undo it. The CPU time competes with OOS's user interface.

## 7. Option P: the displayed brightness in the FPGA

Why it matters: an open design already builds an intensity-graded display this way, on the same FPGA family. Like
option F it keeps the map in block RAM, but it stores what the screen shows rather than counts. That removes the
readout deadline, the host's work and most of the link load.

**Where it comes from.** gr-fosphor, by Sylvain Munaut (osmocom), is an "RTSA-like" display for GNU Radio written in
OpenCL and OpenGL (`lib/fosphor/display.cl`, read at commit `74d54fc0`). It runs an FFT of 1024 points and keeps a map
of 1024 columns by 128 rows, one point per bin and spectrum. Levels outside the range are clamped onto the edge rows.
The same author's FPGA version for Ettus's USRP radios (UHD `fpga/usrp3/lib/rfnoc/fosphor/`, LGPL-3.0-or-later, read
at `d1be6349`) keeps 1024 columns by 64 rows of 9-bit cells. They sit in two banks of even and odd columns, 16 BRAM36
in the 4K × 9 shape of Eq. (8), and the core takes one bin per clock. Counting the primitives it instantiates gives 6
DSP48E1 and about 19 BRAM36 for the whole core: the map, a log table in one BRAM36, and two more for the average,
max-hold and waterfall lines. Both trees are kept in `sources/code/`.

**The cell update.** Each cell holds a brightness $v$ from 0 to $V = 511$. A hit raises it towards full scale, and a
scan that visits one row every $m$ spectra lowers it:

$$
v \leftarrow \left\lfloor v + k_r\,(V - v) + u \right\rfloor \ \text{on a hit},\qquad
v \leftarrow \left\lfloor v - k_d\,v + u \right\rfloor \ \text{when the scan visits the cell} , \tag{20}
$$

where $k_r$ and $k_d$ are 16-bit fractions and $u$ is a fresh random number, uniform on $[0, 1)$ in units of the last
bit. The random term makes the rounding unbiased, $E\lfloor x + u \rfloor = x$, so steps far below one bit still act
on average. Without it, the decay of a dim cell would round to nothing. fosphor makes each update in one DSP48E1 and
draws the random bits from a few LFSRs (`f15_rise_decay.v`, `rng.v`).

**What the screen shows.** The scan visits a cell once every $mR$ spectra. A cell hit in a fraction $a$ of the spectra
settles where rise and decay balance on average, $a\,k_r\,(V - v) = (k_d/mR)\,v$, so

$$
\frac{v_\infty}{V} = \frac{a}{a + a_k},\qquad a_k = \frac{k_d}{m R\,k_r},\qquad \tau_d = \frac{m R}{k_d\,S} , \tag{21}
$$

where $\tau_d$ is the decay time constant in seconds. The brightness grows with the hit fraction and saturates, with
its knee at $a_k$; it plays the part of the logarithmic colour scale of Eq. (13). For example, a 512 × 256 map at
$N$ = 2048 ($S$ = 76,294 per second) with $m = 1$, $\tau_d$ = 1 s and $a_k = 10^{-3}$ needs
$k_d = mR/(\tau_d S) = 256/76{,}294 = 3.4\times10^{-3}$ and $k_r = k_d/(mR\,a_k) = 0.013$. A cell hit in every spectrum
then lights within $1/(k_r S)$ = 1.0 ms. A cell hit in one spectrum of a hundred shows at 91 %, one in a thousand at
50 %, one in $10^{5}$ at 1 %. A single hit adds $k_r V$ = 6.7 bits, 1.3 % of full scale, which decays with 1 s. A decay
visit removes at most 1.7 bits from a full cell and a small fraction of a bit from a dim one, which is why the
rounding must be dithered.

**Port load and link.** Take one point per column, from the largest of its bins so that a narrow signal is not lost,
and one decayed row every $m$ spectra. The map then needs, in read-modify-writes per clock and in bytes per second on
the link,

$$
\rho_P = \frac{C\,S\,(1 + 1/m)}{f_\text{clk}},\qquad \Gamma_P = 1\ \text{B} \times C\,R\,F_\text{disp} , \tag{22}
$$

where the decay scan's output, 8 bits per cell, is sent decimated to the display rate $F_\text{disp}$. Writing every
bin of the span as its own point, as fosphor does with one column per bin, raises the hits to $0.8NS$ per second
(Figure 27). The decay scan is also the readout, so there is no read-and-clear and no cell can overflow, and the host
only draws the 8-bit map. The cells are those of option F, so Eq. (8) and the largest maps of Section 8 hold
unchanged; for those shapes, with $m = 1$, $\tau_d$ = 1 s and 30 frames per second:

| Span | I/Q | $N$ | Shape (Section 8) | $\rho_P$, peak per column | $\rho_P$, every bin | $\Gamma_P$ | $k_d$ |
|---|---|---|---|---|---|---|---|
| 62.5 MHz | no | 1024 | 768 × 192 | 1.50 | 1.55 | 4.4 MB/s | $1.3\times10^{-3}$ |
| 62.5 MHz | no | 2048 | 512 × 256 | 0.50 | 1.05 | 3.9 MB/s | $3.4\times10^{-3}$ |
| 62.5 MHz | no | 4096 | 384 × 256 | 0.19 | 0.89 | 2.9 MB/s | $6.7\times10^{-3}$ |
| 62.5 MHz | no | 8192 | 128 × 256 | 0.03 | 0.82 | 1.0 MB/s | $1.3\times10^{-2}$ |
| 62.5 MHz | yes | 1024 | 640 × 192 | 1.25 | 1.43 | 3.7 MB/s | $1.3\times10^{-3}$ |
| 62.5 MHz | yes | 2048 | 384 × 256 | 0.38 | 0.99 | 2.9 MB/s | $3.4\times10^{-3}$ |
| 62.5 MHz | yes | 4096 | 384 × 192 | 0.19 | 0.89 | 2.2 MB/s | $5.0\times10^{-3}$ |
| 62.5 MHz | yes | 8192 | 128 × 128 | 0.03 | 0.82 | 0.5 MB/s | $6.7\times10^{-3}$ |
| 125 MHz | no | 1024 | 640 × 192 | 2.50 | 2.85 | 3.7 MB/s | $6.3\times10^{-4}$ |
| 125 MHz | no | 2048 | 384 × 256 | 0.75 | 1.98 | 2.9 MB/s | $1.7\times10^{-3}$ |
| 125 MHz | no | 4096 | 128 × 256 | 0.12 | 1.66 | 1.0 MB/s | $3.4\times10^{-3}$ |

Above a load of 1, the columns are spread over interleaved banks, two in fosphor (even and odd), up to three for the
125 MHz span at $N$ = 1024. A slower scan ($m = 2$) takes a quarter of the load off. Against option F at the same
shapes, the link load drops from 2–294 MB/s to 0.5–4.4 MB/s, and the host's running sums disappear.

![Figure 27](figures/flow/rt_rast_bin.png)

*Figure 27. One point per bin of the span, so that the columns are its $0.8N$ bins; gr-fosphor and fosphor's FPGA core write their maps by the same rule from all $N$ bins (Section 7). In option P this raises the hits to $0.8NS$ per second, the "every bin" column of the table above, and Section 3 notes that only such a map could take the bins in bit-reversed order; the plan gives the rule no verdict of its own. Script: `scripts_archive/flow_rtsa.py`.*

**For and against.**
- For: no readout deadline and no overflow; the link carries a few MB/s and the host only draws, so the POI does not
  depend on the host. The FPGA part is simpler than option F's: no difference cells, and banks only above a load of
  1. An open design for the same FPGA family exists, built from DSP48E1 and RAMB36E1 primitives that the XC7Z015 has.
  Dithered rounding gives long time constants in 9-bit cells.
- Against: the brightness follows Eq. (21), not the exact density $d$ of Eq. (12); time constants and knee are
  registers, but counts are not recoverable. Runs would need cell-by-cell updates (Eq. 9), so there is one point per
  column and no vertical connection, as in Tektronix's DPX and in fosphor. Changing $C$, $R$ or the level range clears
  the map, as for option F. Before fosphor's code is reused, its licences (LGPL-3.0-or-later for the FPGA core,
  GPL-3.0 for gr-fosphor) must be checked against OOS's; see the licence paragraph below.

**What can be taken over directly.** Read module by module (UHD at `d1be6349`, gr-ettus at `755ea5e7`, OOS at
`2ef7ea13`), most of fosphor's FPGA core can be reused as it is or with parameter changes (Figure 28):

| Module | What it does | Use on the DHO |
|---|---|---|
| `rng.v`, `delay.v`, `fifo_srl.v` | random bits from four LFSRs; delay lines and small FIFOs in shift registers | as it is |
| `f15_rise_decay.v` | one DSP48E1 per update, $v \pm k(\cdot)$ with dither, saturating (Eq. 20) | as it is |
| `f15_binmap.v` | one DSP: (level − offset) × scale → row, with a saturation flag | parameter `BIN_WIDTH` = 7 or 8 for 128 or 256 rows |
| `f15_histo_mem.v` | the map in even/odd banks of 4K × 9 block RAM, one hit and one decay per clock | parameter `ADDR_WIDTH` = 17 for 512 × 256 or 1024 × 128 (32 BRAM36, as Eq. 8) |
| `f15_eoseq.v` | puts even and odd bins on alternate clocks for the two banks | as it is |
| `f15_avg.v`, `f15_maxhold.v` | per-bin exponential average, and max hold with slow decay, one DSP | applied to the column levels instead of the bins, so the traces stay at 72 bits per column as Section 3 counts them; these are the average and max-hold traces |
| `f15_line_mem.v` | generic dual-port RAM | as it is |
| `f15_logpwr.v` | $\lvert X\rvert^2$ in 2 DSPs, leading-zero normalisation with random fill, $\log_2$ table of 2048 entries in one BRAM36 | its normaliser and table, the method of Eq. (6); $\lvert X\rvert^2$ comes from the FFT engine (below) |
| `f15_wf_agg.v` | waterfall lines, maximum or average over several spectra | optional spectrogram (Figure 29); the only file without a licence line, covered by its directory's `LICENSE.md` |
| `f15_core.v` | the wiring | edit (below) |
| `f15_packetizer.v`, the RFNoC wrapper and registers | Ettus's packets and bus | not usable; replaced by OOS's DMA and registers |

**What has to change.**
- *Columns are bins.* The core counts 1024 columns and 64 rows (10- and 6-bit counters) and writes one point per FFT
  bin. Where columns aggregate bins, the peak stage has to be added at the place `f15_core.v` leaves for it ("Not
  supported ATM but this is where it would be"), and the decay scan has to step per column.
- *The FFT output is 16 bits wide.* If a full-scale tone just fits, the noise per bin of Eq. (24) is 1.09, 0.77 and
  0.38 LSB rms per I or Q at $N$ = 1024, 2048 and 8192, against 0.29 LSB from rounding alone, so the floor is mostly
  rounding; the random fill only hides the steps. At 20 bits it is 17, 12 and 6 LSB. Option P takes $|X|^2$ from the
  FFT engine, which computes it for every option (Section 3), and uses only the normaliser and the table of
  `f15_logpwr.v`; the normaliser needs one more stage for the wider power, and the table stays (Figure 30). The squares
  take the 18 most significant bits of the 20-bit outputs, one DSP48E1 each as Section 3 counts: those bits carry
  4.36, 3.08 and 1.52 LSB of noise per I or Q against the 0.29 LSB of their rounding, which raises the floor by at
  most $10\log_{10}(1 + 0.29^2/1.52^2) = 0.16$ dB, at $N$ = 8192.
- *Bins in natural order,* from the buffer that Section 3 budgets for each engine.
- *Power-of-two maps.* The address is {row, column}, so shapes such as 384 × 256 or 640 × 192 in Section 8 need
  address arithmetic. As they are, the banks hold 512 × 256 or 1024 × 128 (32 BRAM36), 512 × 128 or 256 × 256 (16)
  and 256 × 128 (8).
- *One bin per clock.* That is exactly the rate at 62.5 MHz span; at 125 MHz the two bins per clock need the column
  peak first or two cores.

![Figure 28](figures/flow/rt_p.png)

*Figure 28. Option P in detail, built from fosphor's FPGA modules: levels by the method of `f15_logpwr.v`, the bins in natural order, a column peak to be added in `f15_core.v`, the row from `f15_binmap.v`, and the map in even/odd banks of 4K × 9 block RAM (`f15_histo_mem.v`, fed by `f15_eoseq.v`), where `f15_rise_decay.v` raises a cell on a hit and lowers it when the decay scan visits it, one DSP48E1 per update with dither from `rng.v` (Eq. 20). The scan, a row every $m$ spectra, is also the readout: 8 bits per cell at the display rate, 0.5–4.4 MB/s (Eq. 22), coloured by the RK3399's GPU through `oos-gpu`; the traces come from `f15_avg.v` and `f15_maxhold.v` applied to the column peaks, whose path to the RK3399 is not stated. P1 is tight (Section 3), and Section 10 builds P after H, "adapted from fosphor's FPGA core once its licence is cleared". Script: `scripts_archive/flow_rtsa.py`.*

![Figure 29](figures/flow/rt_p_wf.png)

*Figure 29. Fosphor's waterfall module `f15_wf_agg.v` forms waterfall lines as the maximum or average over several spectra, which Section 7 lists as an optional spectrogram for the DHO. The plan gives no cost for it and does not say how the lines reach the screen. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 30](figures/flow/rt_p_log20.png)

*Figure 30. Fosphor's log-power stage as it is (upper row) and as option P uses it (lower row): with the FFT output 16 bits wide, the noise per bin is 1.09, 0.77 and 0.38 LSB rms per I or Q at $N$ = 1024, 2048 and 8192, against 0.29 LSB from rounding alone, so the floor is mostly rounding. At 20 bits it is 17, 12 and 6 LSB. Option P takes $|X|^2$ from the FFT engine, which computes it for every option, and of `f15_logpwr.v` keeps only the normaliser, with one more stage, and the table of 2048 entries in one BRAM36 (Section 7); the squares take the 18 most significant bits of the 20-bit values, one DSP slice each, which raises the noise floor by at most 0.16 dB (Section 7). Script: `scripts_archive/flow_rtsa.py`.*

**Setups that need the fewest changes,** counted with this plan's rules. fosphor's own log table and lines take about
the 3 BRAM36 that the levels, traces and engine get here. The setups keep fosphor's column for every FFT bin, $C = N$,
beyond the $C \le 0.8N$ of Eq. (23), so the outer tenth of the columns at each edge shows bins outside the span, in
the decimation filter's transition band:

| Setup | Map | Map BRAM36 | Image BRAM36 | LUTs | dB per row over 100 dB |
|---|---|---|---|---|---|
| As Ettus runs it, $N$ = 1024 | 1024 × 64 | 16 | 61 (64 %) | 69 % | 1.6 |
| The same with I/Q capture | 1024 × 64 | 16 | 67 (71 %) | 82 % | 1.6 |
| $N$ = 1024, 128 rows | 1024 × 128 | 32 | 77 (81 %) | 69 % | 0.8 |
| $N$ = 2048, one column per bin | 2048 × 64 | 32 | 82 (86 %) | 69 % | 1.6 |

**The host side.** fosphor's display code is C and C++ with Qt and desktop OpenGL under GPL-3.0-or-later, and OOS's
Rust code depends on `libc` only (OOS ADR 0013), so it is not taken over as code. Its method carries over: gr-ettus
uploads the 8-bit map as a texture, lets linear filtering scale it to the plot, which is why 64 rows look acceptable,
and colours it through a palette lookup in a few lines of shader. OOS's GPU helper `oos-gpu` (C, GLES on the
Mali-T860 through Mesa, the default since OOS ADR 0003) already uploads 16-bit hit-count maps and colours them, so
this is one more shader case there. Whether OOS keeps the GPU path as its default is open: with four channels its CPU
compositing draws up to 14 % more waveforms a second than the GPU path, and ±0 in zoom (OOS issue #618, 26 Nov 2026).
For the analyser that matters little, since the palette look-up of Eq. (13) is light work for the CPU as well
(Section 4). OOS also has most of option H's host side for its waveforms (Figure 31): "phosphor maps" of
hit counts per pixel, 970 × 448 per channel, a decay pass, and deposit workers on the A53 cores that draw per-column
spans from min/max pairs (`compress::deposit_pairs`). Option H would take over their code but not their cores:
Eq. (19) budgets its updates on A72 cores, while OOS runs these workers and most of its drawing on the four A53 cores.
In release v0.2.2 (26 Nov 2026, `090f5670`) OOS builds its user interface for the A53 cores, "where nearly every frame
is drawn", and lets the GPU helper run on every core instead of only the two A72 cores, which it shared with the
screen loop and the acquisition thread (release notes, #604 and #608). The RTSA image needs no acquisition thread, so
the A72 time left for option H is what M4 measures under that release. The palettes of gr-ettus are
GPL-3.0 tables; the cubehelix scheme it also offers is a published formula
(`https://www.mrao.cam.ac.uk/~dag/CUBEHELIX/`) and can be computed afresh.

![Figure 31](figures/flow/rt_h_oosdep.png)

*Figure 31. Option H's host side as OOS already has it for its waveforms: deposit workers on the A53 cores draw per-column spans from minimum/maximum pairs (`compress::deposit_pairs`) into "phosphor maps" of hit counts per pixel, 970 × 448 per channel, which a decay pass ages, and `oos-gpu` uploads 16-bit hit-count maps and colours them (Section 7). The plan says only that OOS "has most of option H's host side", gives no verdict and does not say outright that the maps `oos-gpu` colours are these phosphor maps; option H would take over the workers' code but run it on A72 cores, where Eq. (19) budgets its updates (Section 7). Script: `scripts_archive/flow_rtsa.py`.*

**The licences.** OOS is GPL-2.0-or-later (its `LICENSE` and every crate's `Cargo.toml`). fosphor's FPGA code is
LGPL-3.0-or-later by its SPDX lines and its directory's `LICENSE.md`, which also offers other licences on request from
Ettus. gr-fosphor, gr-ettus and UHD's host-side controller are GPL-3.0-or-later. Combined with LGPL-3.0 code, the work
can be distributed under GPL-3.0, which OOS's "or later" allows; whether the maintainers accept that is their decision,
and this is not legal advice. OOS's rules against vendor material (ADRs 0013, 0026, 0030) concern Rigol's code, not
open third-party code, but every contribution is signed off. The alternatives are a licence from Ettus, or the small
modules written afresh from their description; the rise and decay update is a single DSP operation.

**Evidence that it runs.** On the usrp-users list, Ettus confirmed on 15 Feb 2021 that fosphor runs on the E310, whose
FPGA is a Zynq-7020, under UHD 4.0, in an image Radio → DDC → FFT → Fosphor. gr-ettus also ships N320 and X410 example
images with it, in the radio clock domain, and UHD has a testbench for it at 200 MHz. Its LUT count is not published;
a synthesis of the core alone for the XC7Z015 (Section 13) settles it without the pin map. The sources are archived
in `sources/code/` and `sources/web_pages/`.

## 8. The limits of each case

Why it matters: the implementation needs, for every combination of span, FFT length and extras, the largest map and
the resource that stops it, so that the parameters are chosen inside the limits from the start. A map at the screen's
full resolution is not needed. Columns beyond the bins of the span carry no new information, rows much finer than
the narrowest band the noise draws (Eq. 9) show nothing new, and the map is scaled to the plot area on the screen
anyway. For comparison, Tektronix's DPX displays use a bitmap of 801 × 201 cells (primer 37W-19638-6, p. 11), and
its Figure 9 example spreads 100 dB over them, 0.5 dB per row. fosphor uses 128 rows in its OpenCL version and 64 in
its FPGA version, each with an adjustable level range (Section 7).

**What a useful map needs.** The columns should not outnumber the bins in the span,

$$
C \le 0.8\,N , \tag{23}
$$

and the fewer bins a column holds, the narrower the band the noise floor draws ($\overline{W}_n$ of Eq. 9). The rows
should reach from full scale down past the lower ends of the runs on the noise floor. Relative to a full-scale sine,
the noise in one bin, and the level above which 90 % of the runs' lower ends lie, are

$$
L_\text{noise} = N_\text{FS} + 10\log_{10}\frac{\text{RBW}}{f_s/2},\qquad
L_{90} = L_\text{noise} + 10\log_{10}\frac{-\ln 0.9}{n} = L_\text{noise} - 9.8\ \text{dB} - 10\log_{10} n , \tag{24}
$$

with $N_\text{FS} = -49.2$ dBFS the noise the DHO924S showed over its whole Nyquist band at 1.25 GSa/s (main note
Eq. 33). That noise is the scope's own and does not change with V/div (main note Section 5.13), so Eq. (24) holds on
every range. The second expression holds because the smallest of $n$ exponential powers falls below $t$ times their
mean with probability $1 - e^{-nt}$, which is 10 % at $t = -\ln(0.9)/n$. For 512 columns:

| Span | $N$ | Bins per column | Run width $\overline{W}_n$ | $L_\text{noise}$ | $L_{90}$ | Range from 0 dBFS | Row, 256 rows | Row, 128 rows |
|---|---|---|---|---|---|---|---|---|
| 62.5 MHz | 1024 | 1.6 | 7.8 dB | −86.6 dBFS | −100.5 dBFS | 100.5 dB | 0.39 dB | 0.79 dB |
| 62.5 MHz | 2048 | 3.2 | 11.3 dB | −89.6 dBFS | −105.6 dBFS | 105.6 dB | 0.41 dB | 0.82 dB |
| 62.5 MHz | 4096 | 6.4 | 15.0 dB | −92.6 dBFS | −111.1 dBFS | 111.1 dB | 0.43 dB | 0.87 dB |
| 62.5 MHz | 8192 | 12.8 | 18.7 dB | −95.6 dBFS | −116.8 dBFS | 116.8 dB | 0.46 dB | 0.91 dB |
| 125 MHz | 1024 | 1.6 | 7.8 dB | −83.6 dBFS | −97.5 dBFS | 97.5 dB | 0.38 dB | 0.76 dB |
| 125 MHz | 2048 | 3.2 | 11.3 dB | −86.6 dBFS | −102.6 dBFS | 102.6 dB | 0.40 dB | 0.80 dB |
| 125 MHz | 4096 | 6.4 | 15.0 dB | −89.6 dBFS | −108.0 dBFS | 108.0 dB | 0.42 dB | 0.84 dB |
| 125 MHz | 8192 | 12.8 | 18.7 dB | −92.6 dBFS | −113.8 dBFS | 113.8 dB | 0.44 dB | 0.89 dB |

So the map needs a level range of about 100 to 117 dB; fewer columns deepen $L_{90}$ by $10\log_{10}$ of the ratio of
the $n$ values, 2.5 dB at 256 instead of 512 columns and $N$ = 2048. With 256 rows a row is 0.38–0.46 dB, as fine as
Tektronix's 0.5 dB, and even the narrowest noise band of 6.0 dB spans 13 rows or more. With 128 rows a row is
0.76–0.91 dB, coarser but usable. Levels finer than a row are read from markers on the traces, which keep the
resolution of Eq. (6). A map of 256 to 512 columns and 128 to 256 rows therefore shows what the FFT resolves; the
tables below give the largest map in each case.

Resolution is not accuracy, however. A line between two bins reads low on both by the window's scalloping loss.
Centred on the record ($m = n - N/2$), the periodic Hann window is
$\tfrac12 + \tfrac14 e^{2\pi i m/N} + \tfrac14 e^{-2\pi i m/N}$, so for large $N$ the bin nearest to a complex tone
$\delta$ bins away sees
$\tfrac12\operatorname{sinc}(\delta) + \tfrac14\operatorname{sinc}(\delta - 1) + \tfrac14\operatorname{sinc}(\delta + 1)$
of it, with $\operatorname{sinc}(x) = \sin(\pi x)/(\pi x)$. Since
$\operatorname{sinc}(\delta \pm 1) = -\sin(\pi\delta)/[\pi(\delta \pm 1)]$, the sum is
$\tfrac12\operatorname{sinc}(\delta)/(1 - \delta^2)$, and relative to a tone on the bin the amplitude is
$g(\delta) = \operatorname{sinc}(\delta)/(1 - \delta^2)$. At half a bin, $g(0.5) = (2/\pi)/0.75 = 0.849$, i.e.
$20\log_{10} 0.849 = -1.42$ dB, which a transform of 1024 points reproduces to within $10^{-5}$ dB
(`scripts_archive/marker_scalloping.py`). A marker on a column's maximum hold reads the largest bin in the column,
so it carries up to 1.42 dB of this loss, three to four rows of the 256-row map. OOS's Math FFT shows the same:
since pull request #746 (merged on 2 December 2026, commit 7740c99d) its cursors can take an FFT as their source,
and Track reads the level at the cursor's frequency by linear interpolation in dB between the two neighbouring bins,
with no peak search (`fft_level_at` in `ui/src/ui/fft_cursors.rs`), so a line midway between two bins reads with
its window's full loss. Two remedies fit this plan.
- *A flat-top window* removes the loss at a cost in resolution. The five-term flat top whose coefficients MATLAB's
  `flattopwin` takes from D'Antona and Ferrero (*Digital Signal Processing for Measurement Systems*, Springer,
  2006) keeps every offset within $-0.010$ to $+0.002$ dB. Its equivalent noise bandwidth of 3.77 bins widens the
  RBW of Eq. (2) by $3.77/1.50 = 2.51$ and raises $L_\text{noise}$ by $10\log_{10} 2.51 = 4.0$ dB. It costs no
  fabric if the host can write the window table.
- *A corrected marker* keeps Hann. The larger neighbour, at $1 - \delta$ from the tone, has the amplitude ratio
  $\alpha = g(1 - \delta)/g(\delta) = (1 + \delta)/(2 - \delta)$ to the peak bin, so
  $\delta = (2\alpha - 1)/(\alpha + 1)$ follows from the measured $\alpha = |X_{k\pm1}|/|X_k|$, and the level is
  $|X_k|/g(\delta)$, exact for one tone to within $10^{-5}$ dB at 1024 points. It needs the peak bin and its
  neighbours at full resolution, which the column traces discard whenever a column holds more than one bin (1.6 to
  12.8 bins in the table above), so the trace stage would have to keep them for each marker. That is not counted
  here.

**Options F and P: the largest map.** Both use the same 9-bit cells, and the map gets whatever block RAM the rest of
the image leaves:

$$
M_\text{max} = \kappa\,\left(B_\text{lim} - B_\text{other}\right) , \tag{25}
$$

where $\kappa$ is the number of cells per BRAM36 (4096 for 9-bit cells, 2048 for 18-bit cells), $B_\text{lim}$ is 80
BRAM36 at the 85 % limit or 95 at 100 %, and $B_\text{other}$ counts the infrastructure, the front end, the FFT
engines of Eq. (7) with their natural-order buffers, the map engine, traces for 512 columns, the mask trigger and,
where chosen, the I/Q capture. The
shapes are the largest $C \times R$ within $M_\text{max}$ with $C$ a multiple of 128 up to 1024 and within Eq. (23),
and with 128, 192 or 256 rows. Where several shapes hold the same cells, the table lists the one with the most rows:
it has the fewest columns, hence the fewest updates per spectrum and the lowest port load. The others draw a narrower
noise band (Eq. 9) with coarser rows. If fosphor's map memory is reused as it is, only power-of-two shapes are
addressable without changes (Section 7).

| Span | I/Q | $N$ | Spectra per second | LUTs without map | $B_\text{other}$ | 9-bit cells at 85 % | 9-bit cells at 100 % | Shape at 85 % | Same cells, more columns |
|---|---|---|---|---|---|---|---|---|---|
| 62.5 MHz | no | 1024 | 152,588 | 69 % | 44 | 147,456 | 208,896 | 768 × 192 | – |
| 62.5 MHz | no | 2048 | 76,294 | 69 % | 47 | 135,168 | 196,608 | 512 × 256 | 1024 × 128 |
| 62.5 MHz | no | 4096 | 38,147 | 70 % | 55 | 102,400 | 163,840 | 384 × 256 | 512 × 192, 768 × 128 |
| 62.5 MHz | no | 8192 | 19,073 | 70 % | 70 | 40,960 | 102,400 | 128 × 256 | 256 × 128 |
| 62.5 MHz | yes | 1024 | 152,588 | 82 % | 50 | 122,880 | 184,320 | 640 × 192 | – |
| 62.5 MHz | yes | 2048 | 76,294 | 82 % | 53 | 110,592 | 172,032 | 384 × 256 | 512 × 192, 768 × 128 |
| 62.5 MHz | yes | 4096 | 38,147 | 83 % | 61 | 77,824 | 139,264 | 384 × 192 | – |
| 62.5 MHz | yes | 8192 | 19,073 | 84 % | 76 | 16,384 | 77,824 | 128 × 128 | – |
| 125 MHz | no | 1024 | 305,176 | 78 % | 49 | 126,976 | 188,416 | 640 × 192 | – |
| 125 MHz | no | 2048 | 152,588 | 79 % | 55 | 102,400 | 163,840 | 384 × 256 | 512 × 192, 768 × 128 |
| 125 MHz | no | 4096 | 76,294 | 80 % | 71 | 36,864 | 98,304 | 128 × 256 | 256 × 128 |
| 125 MHz | no | 8192 | 38,147 | 81 % | 101 | none | none | – | – |

At 125 MHz with I/Q capture the image needs 91–95 % of the LUTs before any map with the counted front end, and as much
with the half-band, so that case is out at every $N$. With the CIC adders in DSP slices as well it needs 84.5 % at
$N$ = 1024, which leaves room for a map of 512 × 192 or 768 × 128, and 85.8 % at 2048, over the limit (Section 3).
With 18-bit cells (Figure 32) every entry of the two cell columns halves, in exchange for a readout only at the display rate:
such a cell overflows only after $2^{17} - 1 = 131{,}071$ spectra, 0.43 s at the highest $S$ of 305,176 per second,
so any readout above 2.3 Hz suffices. A ping-pong pair of maps (Figure 33), which avoids the read-and-clear arbitration, also
halves them.

![Figure 32](figures/flow/rt_f18.png)

*Figure 32. Option F with 18-bit cells: a BRAM36 then holds 2048 cells instead of 4096 (Eq. 25), so every map size of Section 8 halves, in exchange for a readout only at the display rate. Such a cell overflows only after $2^{17} - 1 = 131{,}071$ spectra, 0.43 s at the highest $S$ of 305,176 per second, so any readout above 2.3 Hz suffices; Section 8 states the trade without a verdict. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 33](figures/flow/rt_fpp.png)

*Figure 33. Option F with a ping-pong pair of maps, drawn with one map written while the other is read and cleared; the dotted paths are the roles after the two swap. Section 8 notes only that the pair "avoids the read-and-clear arbitration" and "also halves" the map, without describing the swap or giving a verdict. Script: `scripts_archive/flow_rtsa.py`.*

For option F the same shapes fix the readout of Eqs. (14)–(16); option P's load at these shapes is in Section 7:

| Span | I/Q | $N$ | Shape | Read and clear | PCIe | Running-sum additions | Port load $\rho$ | Banks |
|---|---|---|---|---|---|---|---|---|
| 62.5 MHz | no | 1024 | 768 × 192 | 598 Hz | 176 MB/s | 88 million/s | 2.06 | 3 |
| 62.5 MHz | no | 2048 | 512 × 256 | 299 Hz | 78 MB/s | 39 million/s | 0.75 | 1 |
| 62.5 MHz | no | 4096 | 384 × 256 | 150 Hz | 29 MB/s | 15 million/s | 0.28 | 1 |
| 62.5 MHz | no | 8192 | 128 × 256 | 75 Hz | 5 MB/s | 2 million/s | 0.05 | 1 |
| 62.5 MHz | yes | 1024 | 640 × 192 | 598 Hz | 147 MB/s | 74 million/s | 1.72 | 2 |
| 62.5 MHz | yes | 2048 | 384 × 256 | 299 Hz | 59 MB/s | 29 million/s | 0.56 | 1 |
| 62.5 MHz | yes | 4096 | 384 × 192 | 150 Hz | 22 MB/s | 11 million/s | 0.26 | 1 |
| 62.5 MHz | yes | 8192 | 128 × 128 | 75 Hz | 2 MB/s | 1 million/s | 0.04 | 1 |
| 125 MHz | no | 1024 | 640 × 192 | 1197 Hz | 294 MB/s | 147 million/s | 3.44 | 4 |
| 125 MHz | no | 2048 | 384 × 256 | 598 Hz | 118 MB/s | 59 million/s | 1.13 | 2 |
| 125 MHz | no | 4096 | 128 × 256 | 299 Hz | 20 MB/s | 10 million/s | 0.19 | 1 |

What binds, for option F:
- *Block RAM sets the map* in every case that fits at all; the LUTs stay at 69–84 %.
- *A short FFT buys map but costs readout.* At $N$ = 1024 the map is largest, but the readout reaches 147–294 MB/s,
  close to the 300 MB/s link budget at 125 MHz, and the port load needs two to four banks.
- *A long FFT leaves little map.* At $N$ = 8192 only 128 × 256 or 256 × 128 fits, and 128 × 128 with I/Q capture;
  the natural-order buffer of Section 3 takes 4 BRAM36 there.
- *The balance lies at $N$ = 2048 for 62.5 MHz:* 512 × 256 cells at 78 MB/s and one bank, or 1024 × 128 with a
  narrower noise band but two banks ($\rho$ = 1.25); with I/Q capture 384 × 256 or 512 × 192 at 59 MB/s. At 125 MHz
  the best is $N$ = 2048 with 384 × 256, 512 × 192 or 768 × 128, at 118 MB/s and two banks.

Figure 34 draws the largest map against $N$.

![Figure 34](figures/rtsa_limits_fpga.png)

*Figure 34. Options F and P: the largest density map that fits in block RAM, in thousands of 9-bit cells, against the FFT
length, at 85 % of the block RAM (solid) and at 100 % (dashed), from Eq. (25). The 125 MHz span with I/Q capture is
missing because it exceeds 85 % of the LUTs with the counted front end (Section 3). Script:
`scripts_archive/rtsa_budget.py`.*

**Option H: the longest FFT.** Here the block RAM goes to the FFT. By Eq. (7) and the rest of the budget, the longest
FFT within 85 % of block RAM and LUTs is $N$ = 8192 at 62.5 MHz, with or without I/Q capture; at 100 % it is still
8192, since $N$ = 16384 needs 102 BRAM36. At 125 MHz it is $N$ = 4096 without I/Q capture. At 125 MHz with I/Q capture
the LUTs reach 88 % or more at every $N$ with the counted front end and with the half-band, just over the limit. With
the CIC adders in DSP slices as well they come to 84 % at $N$ = 2048 and 85 % at 4096 (Section 3), so $N$ = 4096 is
then the longest FFT there, at the limit.

**Option H: the largest column count.** Three limits apply: the bins of Eq. (23), the host's rate of Eq. (19), and
the PCIe budget for the H-pairs stream of Eq. (18):

$$
C_\text{max} = \min\left(0.8\,N,\ \frac{\eta\,n_c\,r_s}{2S},\ \frac{\Gamma_\text{max}}{2\ \text{B} \times S}\right) , \tag{26}
$$

with $\Gamma_\text{max}$ = 300 MB/s as a planning budget, about half of what the maintainer's image reached. That
rate, 752 MiB/s on four lanes, was measured at 5 GT/s. Linux drives the RK3399's PCIe at 2.5 GT/s only since commit
84d08ff902f1, after Rockchip warned of a possible "catastrophic failure" at 5 GT/s. 2.5 GT/s is the only rate that
the RK3399 data sheet lists (Rev 2.1, 2020, p. 24) and the only one at which it characterises the PCIe PHY
(Table 3-15, p. 73). Since 3 December 2026 OOS requests the same speed in the DHO's device tree on every boot, keeping the request for four lanes
(pull request #793, commit 0dc97c1e, which closed issue #769). On a DHO924S the stock FPGA image's endpoint advertised 5.0 GT/s on
two lanes at most, so the stock link then trained 2.5 GT/s ×2, as it also did on a DHO804 after a cold start, with
no DMA timeouts (comment on #793, 4 December 2026). The XDMA core counted in Section 3, Gen2 ×4,
advertises four lanes, which the maintainer's four-lane test image shows to be wired, so against the same request it
trains 2.5 GT/s ×4 and its count stands. At 2.5 GT/s a lane carries
$2.5\ \text{GT/s} \times 8/10 / 8\ \text{bit} = 250$ MB/s. Posted writes with the 128-byte payloads both ends are set
to (main note Section 5.5) and 20–28 bytes of overhead each leave $128/156$ to $128/148$ of it, 82–86 %, as data:
821–865 MB/s on four lanes and 410–432 MB/s on two (`scripts_archive/pcie_gen1_budget.py`). The budget of
300 MB/s fits both, so no limit of
this section changes. The number of rows does not enter: on the host each run costs two updates whatever $R$ is. The table gives $C_\text{max}$
for one core at full load ($\eta\,n_c = 1$), and the rate $r_s = 2 S C/(\eta\,n_c)$ that 512 columns need.

| Span, $N$ | Spectra per second | $0.8N$ | PCIe limit | $r_s$ for 512 columns | $C_\text{max}$ at $r_s$ = 50 M/s | 100 M/s | 200 M/s | 400 M/s |
|---|---|---|---|---|---|---|---|---|
| 62.5 MHz, 2048 | 76,294 | 1638 | 1966 | 78 M/s | 328 | 655 | 1311 | 1638 |
| 62.5 MHz, 4096 | 38,147 | 3277 | 3932 | 39 M/s | 655 | 1311 | 2621 | 3277 |
| 62.5 MHz, 8192 | 19,073 | 6554 | 7864 | 19.5 M/s | 1311 | 2621 | 5243 | 6554 |
| 125 MHz, 2048 | 152,588 | 1638 | 983 | 156 M/s | 164 | 328 | 655 | 983 |
| 125 MHz, 4096 | 76,294 | 3277 | 1966 | 78 M/s | 328 | 655 | 1311 | 1966 |

The H-bins stream needs $1.6\ \text{B} \times f_{s,c}$ regardless of $C$: 125 MB/s at 62.5 MHz and 250 MB/s at
125 MHz, both inside the budget, and the host then also reduces the bins to columns, a dense pass over the same bytes.
The ring buffer that rides out a stall of the host for $t_\text{stall}$ needs

$$
M_\text{ring} \ge \Gamma_H\, t_\text{stall} , \tag{27}
$$

3.7 MiB per 0.1 s at 39 MB/s and 23.8 MiB per 0.1 s at 250 MB/s. With the RK3399's 4 GB of memory a ring of 64 MiB
costs nothing and rides out 0.27 s even at 250 MB/s.

What binds, for option H:
- *The host's rate $r_s$*, in every case: 512 columns need between 19.5 million updates per second ($N$ = 8192 at
  62.5 MHz) and 156 million ($N$ = 2048 at 125 MHz).
- *The PCIe budget* only at 125 MHz with short FFTs, where 983 columns is the ceiling at $N$ = 2048.
- *Block RAM* only for the FFT length: 8192 at 62.5 MHz, 4096 at 125 MHz.

Figure 35 draws $C_\text{max}$ against $r_s$ for each case.

![Figure 35](figures/rtsa_limits_host.png)

*Figure 35. Option H: the largest column count against the scattered-increment rate of one A72 core at full load,
from Eq. (26). The rising lines are the host's limit; the flat parts are the bins in the span or, at 125 MHz, the
300 MB/s PCIe budget. Script: `scripts_archive/rtsa_budget.py`.*

**The options side by side.** At 62.5 MHz and 512 columns, options F and P stop at $N$ = 2048 because of block RAM,
while option H reaches $N$ = 8192 as soon as one core manages 19.5 million scattered increments per second, and
$N$ = 4096 at 39 million. The map of F and P shrinks as the FFT grows; option H's host load shrinks as the FFT grows.
The longer the FFT that is wanted, the more option H is favoured. Between the two FPGA options, P has F's map sizes
at a fraction of its link and host load, and F keeps exact counts and vertical connection.

## 9. Weighing the three options once the hardware is known

Why it matters: no option is better in general; which one wins depends on four numbers that can only be measured,
and on whether the display must show exact densities.

| Criterion | Option F (counts in the FPGA) | Option P (brightness in the FPGA) | Option H (counts on the RK3399) | Decided by |
|---|---|---|---|---|
| Block RAM | map of Eq. (8) plus engine: 33 BRAM36 for 512 × 256 | the same as F | 2 BRAM36 for the formatter | the BRAM left after the infrastructure (M1) |
| Map size | set by block RAM: at 62.5 MHz 768 × 192 at $N$ = 1024, 512 × 256 at 2048, 128 × 256 at 8192 (Section 8) | the same as F | set by the host's rate: 512 columns need $r_s$ = 19.5–156 million per second (Section 8) | M1, M3 |
| FFT length at 62.5 MHz | $N \le 2048$ with a 512 × 256 map | the same as F | $N \le 8192$ with I/Q capture | M1 |
| PCIe load | Eq. (15): 59–78 MB/s for F1–F3, 2–294 MB/s over the cases of Section 8; constant in time | Eq. (22): 0.5–4.4 MB/s at 30 frames per second | Eq. (18): 39–250 MB/s for H1 and H2 | the sustained DMA rate (M2) |
| Host CPU | dense running sums, 1–147 million additions per second (Section 8) | drawing only | Eq. (19): 39–156 million scattered increments per second | $r_s$ (M3) and the UI's load (M4) |
| Spectra lost under host load | only if the host falls behind a dense stream reduced by running sums | never | if the scattered updates fall behind for longer than the ring buffer covers (Eq. 27) | M3, M4 |
| What the display shows | exact density $d$, with vertical connection | brightness of Eq. (21), one point per column | exact density $d$, with vertical connection | the user's needs |
| Changes of $C$, $R$, range | reprogram and clear the map | reprogram and clear the map | free, per frame (H-bins) | – |
| FPGA effort | front end, map engine, arbitration | front end, rise and decay units, scan; an open design exists | front end, formatter | – |

The measurements, and how each moves the choice:
- **M1, block RAM left after the infrastructure,** from the synthesis report of the first own image: the actual size
  of the DMA engine, the ADC capture and, if used, the DDR3 controller. Each BRAM36 freed allows 4096 more map cells
  or a longer FFT.
- **M2, sustained card-to-host DMA rate** into the RK3399's memory with an own image, and its CPU cost. The
  maintainer's test images reached 575 MiB/s on two lanes and 752 MiB/s on four at 5 GT/s (main note Section 6.3);
  every design point here needs less than half of that, and less than the 410–432 MB/s that two lanes leave at the
  2.5 GT/s which Linux and OOS now set (Section 8). The stock image on the same unit gives the baseline: since
  3 December 2026 `:SYSTem:PIPeline:STAGes?` ends with `PAYL,<reads>,<frames>,<bytes>`, summed over all batch reads
  since the start (pull request #811, commit 650bb4fd), so two answers $\Delta t$ apart give the payload it serves,
  $\Delta\text{bytes}/\Delta t$, at 2.5 GT/s ×2.
- **M3, the scattered-increment rate $r_s$** of one A72 core on maps of 256 KiB to 1 MiB (512 × 256 to 1024 × 512
  cells of 16 bits) with realistic row statistics. This can be measured today under OOS, with no own image, by a
  micro-benchmark that replays row pairs with the statistics of Eq. (9) (Step 0 of Section 10).
- **M4, the CPU time OOS's user interface leaves** while it draws at 30–60 frames per second.

The resulting rule (Figure 36): Option H if Eq. (19) holds with margin for the wanted $C$ and $S$ and no spectra are lost in a
long run under full UI load. If not, or if the map sizes of Section 8 are acceptable and the POI must hold whatever
the host does, a map in the FPGA: option P when the brightness of Eq. (21) is an acceptable display, option F when
exact densities or vertical connection are wanted. The work order of Section 10 builds the parts all options share
first, then H, which needs the least FPGA work, then P, and leaves F to be added only if it is needed (Figure 2).

![Figure 36](figures/flow/rt_rule.png)

*Figure 36. The choice between the options as Section 9 states it: option H if Eq. (19) holds with margin for the wanted $C$ and $S$ and no spectra are lost in a long run under full interface load; if not, or if the map sizes of Section 8 are acceptable and the POI must hold whatever the host does, a map in the FPGA, with option P when the brightness of Eq. (21) is an acceptable display and option F when exact densities or vertical connection are wanted. The choice waits for the measurements M1–M4, of which $r_s$ (M3) and the interface's spare CPU time (M4) can be taken now, and the work order of Section 10 builds H first, then P, and F only if needed. Script: `scripts_archive/flow_rtsa.py`.*

## 10. The work, in order, with a check for each step

Why it matters: each step ends in something that can be measured, so a wrong assumption shows up before the next
step builds on it.

**Step 0, now, without an own FPGA image.**
- *Measure $r_s$ (M3) and the UI's spare CPU time (M4)* under OOS (Figure 37): a small program that replays row pairs with the
  statistics of Eq. (9) into difference maps of 512 and 1024 columns on one and on two A72 cores, with and without the UI
  running. Check: the rate per core, and whether Eq. (19) holds for H1 and H2.
- *Prototype the whole chain offline* (Figure 38) on raw records that OOS already reads with the stock FPGA (up to 125 Mpts per
  record, i.e. 0.1 s of contiguous samples at 1.25 GSa/s): mixer, CIC and FIR, window, FFT, Eq. (6), rasterisation,
  Eq. (10), Eqs. (12) and (13). Check: the difference map's running sums equal a direct cell-by-cell count exactly;
  a tone appears at the right frequency and level; the noise floor sits at the level the RBW of Eq. (2) predicts.
  The records need a trigger that travels well past its level. OOS checks each frame in software for its trigger
  edge and leaves out a frame whose trace does not pass the level by a margin near the trigger point, 40 mV at
  200 mV/div or a fifth of a division in the host replay of issue #833 (comment of 4 December 2026, 03:16 UTC). On a
  DHO804 under OOS 0.2.3, a 50 Hz sine of ±150 mV at 200 mV/div gave no record at all at 1 M points and 1 ms/div or
  at 10 M points and 20 µs/div, in Normal and in Auto, although about 34 triggers a second were acquired; a square
  wave or a 10 kHz sine at the same settings gave records. Current main (`1247b85e`), which includes the slow-edge
  search and directional fallback of pull requests #580 and #662 (0.2.3 lacks #662), delivered records in all five reported cases but still left many out:
  at 10 M points and 20 µs/div 91 of 126 records were filtered and 36 used, against 63 of 126 filtered with a square
  wave (comment of 4 December 2026, 13:37 UTC; the issue was closed at 13:46 UTC as a display freeze, on that test).
  Step 0 needs only a few records, so the remaining loss matters little under current main. A tone of a few
  hundredths of a division as its own trigger is another matter: it cannot pass the level by the margin of a fifth of
  a division that the host replay showed, so it may give no record at all. The generator's square wave or sync on
  another channel as the trigger source avoids both.
  The floor for this check is the mean power of the bins outside DC and outside each tone's main lobe and the reach
  of its side lobes, as OOS takes it since pull request #697 (merged with #700 on 1 December 2026). In that pull
  request's host tests (comment of 30
  November, 14:13 UTC), a Hann window read the floor within 0.02 dB of the noise beside a 1 V sine 60, 80 and 100 dB
  above it (8192 samples, an RBW of 8 bins), so the check can hold the floor to a few hundredths of a decibel plus
  the statistical spread of the bins averaged. A low percentile of the bins times a fixed factor
  depends on how many spectra are averaged. With one spectrum the power of a noise bin is exponentially distributed,
  so its lowest tenth ends at $-\ln 0.9 = 0.105$ of the mean, 9.8 dB down, while with many spectra averaged the bins
  crowd towards the mean and that point rises towards it. A fixed factor is therefore right for one averaging only:
  the estimator of that kind that #697 replaced in OOS read 1.7 dB low with one segment and 7.5 dB high with many. These
  outputs become the reference for the FPGA later.
- *Fix the display:* columns, rows, level range and palette within the limits of Section 8, and how the map is scaled
  to the plot area of the 1024 × 600 screen.
- *See where an overdriven input stops* in raw records read with the stock FPGA, if those records carry the ADC codes
  unchanged. Check: whether the codes reach the ends of the range or stop short of them, which decides the threshold
  of the near-rail counter (Section 3).

![Figure 37](figures/flow/rt_bench.png)

*Figure 37. The first measurement of Step 0 (Section 10): a small program under OOS, with no own image, replays row pairs with the statistics of Eq. (9) into difference maps of 512 and 1024 columns (16-bit cells, 256 KiB to 1 MiB) on one and on two A72 cores, with and without the user interface running. It yields $r_s$ (M3) and the spare CPU time (M4) and checks whether Eq. (19) holds for H1 and H2; it is the benchmark of M3 (Section 9). Script: `scripts_archive/flow_rtsa.py`.*

![Figure 38](figures/flow/rt_proto.png)

*Figure 38. The offline prototype of Step 0 (Section 10): raw records read with the stock FPGA, up to 125 Mpts or 0.1 s of contiguous samples at 1.25 GSa/s, pass through the mixer, CIC and FIR, window and FFT, Eq. (6), rasterisation, the difference map of Eq. (10) and Eqs. (12) and (13). The difference map's running sums must equal a direct cell-by-cell count exactly, a tone must appear at the right frequency and level, and the noise floor must sit where the RBW of Eq. (2) predicts; the outputs then become the reference for the FPGA. The plan does not say on which computer the prototype runs, so the legend calls it offline software. Script: `scripts_archive/flow_rtsa.py`.*

**Step 1, the infrastructure of any own image.** This is shared with every other own image and is the subject of the
maintainer's current work (main note Sections 5.3 and 6.3): the pin map, capture of the 28 ADC lanes with their
start-up synchronisation, and the PCIe DMA. Check: the ADC's test patterns arrive error-free after every power cycle;
the sustained DMA rate (M2); the synthesis report (M1).

**Step 2, the front end.** DDC, decimation, FFT, $|X|^2$, levels and columns, with the H-bins stream as its output.
The input snapshot of Section 3 comes first, because it shows the raw samples that everything after it depends on.
Checks:
- the snapshot shows a DC level set with the offset control at the expected code and a sine of known amplitude with
  the expected minimum and maximum, and an overdriven input makes the near-rail counter count;
- a tone at a known frequency lands in the right bin with the right level;
- the noise floor's width per bin matches the equivalent noise bandwidth of 1.50 bins;
- a tone swept across $\pm f_{s,c}$ shows the alias rejection of Section 2;
- the same tone swept across the span reads the same level within a row once the per-column droop table of Section 3
  is applied;
- the spectrum numbers in the stream count $S$ per second without gaps.

**Step 3, the density map.** Option H first: the host's difference map, persistence and colour, fed by H-pairs or
H-bins. Then, only if Step 0 or a long run of Step 3 shows lost spectra or too little CPU time, a map in the FPGA:
first option P, adapted from fosphor's FPGA core once its licence is cleared, and option F only if exact densities
or vertical connection are wanted. Checks:
- *POI:* bursts of known length, from the S models' own generator in burst mode or an external generator (Figure 39), are
  counted against the number sent; the detection probability must reach 1 for bursts longer than $T_\text{100\,\%}$
  of Eq. (4);
- *density:* a tone switched on for a known fraction of the time must show that fraction as $d$ in Eq. (12), or as
  the brightness of Eq. (21) in option P;
- *persistence:* the decay after a signal stops must follow $\alpha$, or $\tau_d$ of Eq. (21) in option P.

![Figure 39](figures/flow/rt_poi.png)

*Figure 39. The POI test of Step 3 (Section 10): bursts of known length, from the S models' own generator in burst mode or an external generator, pass through the analyser, and the bursts it shows are counted against the number sent; the plan does not say how they are counted. The detection probability must reach 1 for bursts longer than $T_\text{100\,\%}$ of Eq. (4), and the same step checks the density of Eq. (12), or the brightness of Eq. (21) in option P, and the persistence. Script: `scripts_archive/flow_rtsa.py`.*

**Step 4, the additions.** Traces (Figure 40), the frequency-mask trigger (Figure 41) or the zone trigger of
Section 14, and the I/Q capture (Figure 42). At $R_\text{tot} = 16$ the I/Q
stream is $4\ \text{B} \times f_{s,c} = 312.5$ MB/s. The acquisition chip that the scope image normally uses holds
512 MiB, but the stock image's memory interface addresses only 256 MiB of it; an own image reaches all of it only if
the board wires the chip's top address line to the FPGA, which is not known (main note Section 6.1). The DHO900 also
carries two DDR3 chips on the processing system's memory controller, unused by the stock image, whose 512 MiB the
maintainer's own image wrote at 2.5 GB/s (main note Section 6.1). With 512 MiB from either source the capture holds
$536.9\times10^{6}\ \text{B} / 312.5\times10^{6}\ \text{B/s} = 1.7$ s, and 0.86 s at $R_\text{tot} = 8$. With the
256 MiB that the stock interface reaches, the only memory a DHO800 is known to offer, it holds
$268.4\times10^{6}\ \text{B} / 312.5\times10^{6}\ \text{B/s} = 0.86$ s, and 0.43 s at $R_\text{tot} = 8$. On a DHO900
the capture could write through the processing system's AXI ports instead of the ×16 controller, which would save
that controller's 4,564 LUTs; that is an inference, and the budget of Section 3 keeps the controller. The
mask trigger can also leave the instrument on `AUX OUT`, which is a single FPGA output behind a 3.3 V buffer (main
note Section 5.12). Checks: the trigger fires on a mask violation within one spectrum, and the captured I/Q around it
matches the pre- and post-trigger lengths set.

![Figure 40](figures/flow/rt_traces.png)

*Figure 40. The traces: the column levels feed a maximum hold and an average, kept at 72 bits per column (600 LUTs and one BRAM36 per 512 columns), and markers on the traces read levels finer than a row at the resolution of Eq. (6) (Sections 3 and 8). In option P, fosphor's `f15_avg.v` and `f15_maxhold.v` do this work on the column levels, in the same 72 bits per column (Section 7); how the traces reach the RK3399 is not stated. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 41](figures/flow/rt_mask.png)

*Figure 41. The frequency-mask trigger: it takes the column levels, costs 500 LUTs, 600 flip-flops and one BRAM36, triggers the I/Q capture, and can also leave the instrument on `AUX OUT`, a single FPGA output behind a 3.3 V buffer (Section 10; main note Section 5.12). Step 4 checks that it fires on a mask violation within one spectrum; what the mask holds and how it is set are not stated. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 42](figures/flow/rt_iq.png)

*Figure 42. The I/Q capture: decimated complex samples, $4\ \text{B} \times f_{s,c} = 312.5$ MB/s at $R_\text{tot} = 16$, pass the capture logic (1,500 LUTs, 4 BRAM36) and the ×16 DDR3 controller (4,564 LUTs, 2 BRAM36) into the acquisition chip the scope image normally uses, or on a DHO900 its two DDR3 chips on the processing system: 1.7 s at $R_\text{tot} = 16$ and 0.86 s at 8 with 512 MiB, half that with the 256 MiB the stock interface reaches, with pre- and post-trigger lengths around the mask trigger (Section 10). With the half-band front end the record keeps the CIC droop, which the RK3399 corrects when it analyses it (Section 3); when the record is read out is not stated. The capture takes 6,064 LUTs and 6 BRAM36, and with it F2 and H1 are tight and the map of option F drops to 512 × 192 (Section 3). Script: `scripts_archive/flow_rtsa.py`.*

**Step 5, integration into OOS.** The mode switch by image swap (main note Section 5.3, about 5–15 s; Figure 43), the settings
(centre, span, RBW, rows, level range, persistence) and the display, with the waterfall and the saving of Section 1.
Checks: a round trip scope → RTSA → scope leaves the scope working as before; a tone switched on at a known time
appears in the waterfall line recorded then, and recalling that line by its start time brings it into the spectrum
window; a saved file, read back on a computer, gives the settings it was taken with and the NCO frequency
$k f_s/2^B$, with $k$ the phase increment of $B$ bits that was used and $f_s$ = 1.25 GSa/s the ADC's rate.

![Figure 43](figures/flow/rt_image_swap.png)

*Figure 43. The analyser as its own image: OOS switches mode by swapping the FPGA image, about 5–15 s (main note Section 5.3), between the stock scope image and the analyser image, which has the whole fabric apart from the infrastructure, and in analyser mode it sets the centre, span, RBW, rows, level range and persistence and draws the results that arrive by DMA. The plan chooses this because "the scope's own functions are not needed at the same time" (Section 1), and Step 5 of Section 10 checks that a round trip scope → RTSA → scope leaves the scope working as before. Script: `scripts_archive/flow_rtsa.py`.*

## 11. Open questions and risks

- **The pin map and the ADC protocol** are not public. Everything after Step 0 waits for them (main note Section 5.3).
- **The ADC's start-up synchronisation** was still open in the maintainer's test images.
- **Timing at 156.25 MHz** with block RAM above 80 % depends on the device's speed grade, which is not known.
- **Where the input clips.** If the analog front end saturates before the ADC reaches its end codes, the near-rail
  counter of Section 3, set at the top 4 bits, misses it. Step 0 can show where the codes stop. A threshold set by the
  host instead would take 16 comparisons of 8 bits, 128 LUTs raw and about 200 with the allowance.
- **The DMA engine's block RAM** (28 BRAM36 in the budget) is the largest fixed cost. A card-to-host-only
  configuration would free some of it; by how much has not been checked.
- **Model differences.** The DHO800 has no second DRAM pair, so its I/Q capture has only the acquisition chip, of
  which the stock interface reaches 256 MiB: 0.86 s at $R_\text{tot} = 16$ instead of 1.7 s, unless the full chip
  proves reachable (Step 4). The front end's bandwidth differs between models.
- **Project rules.** dekajoule/oos accepts nothing derived from the vendor's bitstream (main note Section 5.3). An
  image whose pin map came from the stock bitstream could not go upstream there.
- **Licences of reused code.** OOS is GPL-2.0-or-later; fosphor's FPGA core is LGPL-3.0-or-later, gr-fosphor and
  gr-ettus are GPL-3.0-or-later (Section 7). Reusing the code means distributing the combination under GPL-3.0, which
  the maintainers have to accept, or a licence from Ettus. How the LGPL applies to HDL compiled into a bitstream is a
  further open point. The method itself (rise, decay, dithered rounding, the scan as readout) can be written afresh.

## 12. Later: the MHO900

The same plan carries over with more room (main note Sections 5.8 and 7.2; Figure 44). At 4 GSa/s and a 250 MHz fabric clock
the fabric sees 16 samples per clock. $R_\text{tot} = 16$ then gives $f_{s,c}$ = 250 MSa/s, about 200 MHz of
real-time span, and $T_\text{100\,\%}$ = 6.1 µs at $N$ = 1024. That span needs the 4 GSa/s mode, in which the two
ADCs are interleaved. Under OOS their samples lay 49 to 57 samples apart, by another amount after every start, until
`mho-dev-70` (commit 481e2696, 5 December 2026) began to measure each ADC's alignment word at the start from its
preamble codes, as the stock system does; that step is opt-in and not yet run on an MHO900. The analyser image has
to make the same measurement at every start. An XC7K160T has 2.2 times the XC7Z015's LUTs, 3.4
times its block RAM and 3.75 times its DSP slices, so a map in the FPGA of several times the DHO's size comes within
reach there. The RK3399 is the same, so Option H and its measurements apply unchanged. Images load from a file in
3.0 s (main note Section 5.3), so switching costs no flash write. Boards with the FMK230T need that vendor's tools.

![Figure 44](figures/flow/rt_mho.png)

*Figure 44. The plan on the MHO900 (Section 12): 4 GSa/s at a 250 MHz fabric clock gives 16 samples per clock, and $R_\text{tot} = 16$ gives $f_{s,c}$ = 250 MSa/s, about 200 MHz of real-time span and $T_\text{100\,\%}$ = 6.1 µs at $N$ = 1024. The XC7K160T has 2.2 times the XC7Z015's LUTs, 3.4 times its block RAM and 3.75 times its DSP slices, so a map in the FPGA several times the DHO's size comes within reach, while option H runs unchanged on the same RK3399 and images load from a file in 3.0 s with no flash write. The plan does not give the number of FFT engines there, and boards with the FMK230T need that vendor's tools. Script: `scripts_archive/flow_rtsa.py`.*

## 13. How the numbers were obtained

Why it matters: every verdict in this plan rests on resource counts and rates that nobody has synthesised or
measured yet. This section sorts the numbers into three kinds: read from a document or measurement, derived by
counting, and estimated by judgment. For each kind it says how far the numbers can move and which script recomputes
them, so that each can be checked now and replaced by a synthesis or a measurement later.

**Read from documents and measurements.** These are taken as given:
- the XC7Z015's capacity, 46,200 LUTs, 92,400 flip-flops, 160 DSP48E1 and 95 BRAM36 (AMD DS190, Tables 1 and 2, as
  read in main note Section 5.8);
- the PCIe DMA (XDMA, Gen2 ×4, one channel each way): 14,318 LUTs, 15,453 flip-flops and 26 BRAM36 plus four BRAM18,
  counted as 28 BRAM36. That is the upper of the two 7-series rows in AMD's utilisation tables for the DMA/Bridge
  Subsystem v4.2 (main note Section 5.8);
- the ×16 DDR3 controller of the I/Q capture, 4,564 LUTs, from a user report of about 14 % of an XC7S50; its
  flip-flops are scaled by the ratio in AMD's DS176 (main note Section 5.8);
- the ADC rate of 1.25 GSa/s, the 8 samples per clock at 156.25 MHz, and the noise $N_\text{FS} = -49.2$ dBFS that
  OOS measured (main note Eq. 33 and Section 5.13);
- the DMA rates of 575 and 752 MiB/s that the maintainer's test images reached at 5 GT/s (main note Section 6.3),
  and the payload ceilings at 2.5 GT/s worked out from the link's coding and packet overhead
  (`scripts_archive/pcie_gen1_budget.py`, Section 8);
- for comparison only, the stock display's 256 intensity levels (DHO900 data sheet, p. 19) and Tektronix's DPX bitmap
  of 801 × 201 cells (primer 37W-19638-6, p. 11);
- the structure and primitive counts of fosphor's FPGA core (UHD at `d1be6349`, Section 7), read from its source;
- the front end, counted item by item in the companion note `DDC_and_hires_implementation_plan.md`. For
  $R_\text{tot} = 16$ the figure comes from its script `dhr_budget.py`, blocks "NCO" and "Wideband decimator", without
  the parts this image does not use (the optional half-band, the output FIFO, rounding and the 48-bit sample
  counter). That leaves 3,172 LUTs and 3,794 flip-flops raw, and 4,800 LUTs, 5,700 flip-flops, 40 DSP and 4 BRAM36
  with its allowance of 1.5. For $R_\text{tot} = 8$ it is a hand count by the same rules, listed in `rtsa_budget.py`:
  NCO 574 LUTs, 910 flip-flops, 4 BRAM36; mixer 16 DSP; the five-stage CIC by 4 as two binomial stages
  $(1 + z^{-1})^5$ that each decimate by 2 (Section 2), 84 adders of about 24 bits for I and Q (2,016 LUTs and
  flip-flops); rounding 50 LUTs; the FIR's 48 DSP, delay lines 96 LUTs, coefficients 432 flip-flops, control 100 LUTs
  and 100 flip-flops. That is 2,836 LUTs and 3,458 flip-flops raw, and 4,300 LUTs,
  5,200 flip-flops, 64 DSP and 4 BRAM36 with the allowance. The filters' delay lines sit in shift registers, so the
  front end's only block RAM is the NCO's tables.

**Derived by counting.** Given the architecture of Section 2 (polyphase CIC, symmetric FIR, pipelined radix-2² FFT,
difference map), these follow from arithmetic. They change only if the architecture changes:
- *DSP slices.* The mixer needs two multipliers per sample at eight samples per clock, 16 (main note Eq. 20). The FIR
  needs its 48 taps times its output rate over the clock rate, halved by symmetry, for I and Q: 24 at
  $R_\text{tot} = 16$ and 48 at 8. The FFT needs three slices for each of its $\lceil \log_4 N \rceil - 1$ complex
  multipliers, plus four for window and $|X|^2$. The level logic needs one.
- *Block RAM by bit count.* The FFT's hop buffer, delay lines, twiddle and window tables, plus a quarter for packing
  (Eq. 7). The natural-order buffer, $N$ levels of 16 bits per engine (Section 3). The map in the 4K × 9 shape
  (Eq. 8), one of the aspect ratios of a 7-series 36 kb block RAM. The NCO's eight dual-port tables of 1024 entries,
  4 BRAM36. The traces, 72 bits per column. The $\log_2$ table, half a BRAM36. The input snapshot, three BRAM18 for
  its 96-bit width (Section 3).
- *Every rate:* spectra per second, POI, updates, readout, port load, link and host load, ring buffers (Eqs. 1–5,
  10–11, 14–19, 22 and 25–27).
- *The noise statistics* of Eqs. (9) and (24). They are exact for independent bins and agree within 0.02 dB with
  $2\times10^{5}$ random runs. Eq. (9) ignores the correlation that the Hann window puts between neighbouring bins; white
  noise passed through the chain itself (window, FFT, columns) gives runs 0.4–1.2 dB narrower and lower ends within
  0.1 dB of Eq. (24).

**Estimated by judgment.** The LUT and flip-flop counts of every block except the DMA, the DDR3 controller and the
front end are estimates, and so is part of the block RAM. They were judged from the logic each block holds (adders,
registers, multiplexers, control) at the word widths of Section 2, not taken from synthesis or vendor tables, and each
is given ±30 %. The front end's are counted item by item, but with an allowance, and they are kept on the estimated
side for the uncertainty below. The table lists every block figure the budget uses, with its basis:

| Block | LUTs | Flip-flops | DSP48E1 | BRAM36 | Basis |
|---|---|---|---|---|---|
| PCIe DMA (XDMA, Gen2 ×4) | 14,318 | 15,453 | 0 | 28 | AMD table |
| ADC capture, 28 lanes | 3,000 | 5,000 | 0 | 2 | estimated |
| Registers, clocks | 1,500 | 2,500 | 0 | 1 | estimated |
| Front end, $R_\text{tot}$ = 16: NCO, mixer, CIC by 8, FIR by 2 | 4,800 | 5,700 | 40 | 4 | counted item by item with an allowance of 1.5 (`DDC_and_hires_implementation_plan.md`) |
| Front end, $R_\text{tot}$ = 8: NCO, mixer, CIC by 4, FIR by 2 | 4,300 | 5,200 | 64 | 4 | hand count by the same rules |
| FFT engine of length $N$ | $4500 + 300\log_2(N/1024)$ | $6000 + 400\log_2(N/1024)$ | $3(\lceil\log_4 N\rceil - 1) + 4$ | Eq. (7) | DSP and BRAM counted, the rest estimated |
| Natural-order buffer, one per engine | 150 | 100 | 0 | $\lceil 16N/36{,}864 \rceil$ | BRAM counted, the rest estimated |
| Levels and columns | 800 | 1,000 | 1 | 1 | estimated; the $\log_2$ table is also in Eq. (7), so it is counted twice, one BRAM36 of margin |
| Map engine (option F) | 1,500 | 2,000 | 0 | 1 plus Eq. (8) | estimated; the map counted |
| Map engine (option P) | 1,500 | 2,000 | 3 | 1 plus Eq. (8) | DSP counted from fosphor's rise and decay units and from `f15_avg.v`, which option P takes as its average trace (Section 7); the map counted; the rest estimated |
| Stream formatter (option H) | 500 | 800 | 0 | 2 | estimated |
| Traces | 600 | 800 | 0 | 1 per 512 columns | BRAM counted, the rest estimated |
| Frequency-mask trigger | 500 | 600 | 0 | 1 | estimated |
| I/Q capture: ×16 DDR3 controller and capture logic | 4,564 + 1,500 | 2,937 + 2,000 | 0 | 2 + 4 | controller from a user report, the rest estimated |
| Input snapshot with near-rail counter (Section 3, not in Figure 6 or the first table) | 300, or 850 with the record in distributed RAM | 400 | 0 | 1.5, or 0 | counted item by item with an allowance of 1.5 |

What the ±30 % does to the verdicts: the estimated parts make up 17,650–22,100 of the 32,000–38,000 LUTs of the
design points, so they move a LUT share by ±11–14 % of the device. They hold 5–12 BRAM36, so they move the block RAM
by ±1.5–3.6 BRAM36, i.e. by ±6,100–14,700 map cells, about one step of the shape tables in Section 8. A verdict can
therefore move by one class. The tight points, F1, F2, P1 and H1, and every case near 85 % of the LUTs, such as the
125 MHz span with I/Q capture, can go either way. The 85 % limit is itself a rule of thumb for placement and timing at 156.25 MHz.

**A cross-check against an open design.** fosphor's FPGA core, read in Section 7, holds 65,536 cells of 9 bits in
16 BRAM36, which is what Eq. (8) gives for the same cells. It spends 6 DSP48E1 from $|X|^2$ to rise and decay
(two for the squares, one each for level scaling, rise, decay and the average); option P here gets the same 6 for the
same work (the FFT engine's two for $|X|^2$, one for the level logic, three in option P's engine for rise, decay and
the average trace). The FFT engine's other two go to the window, which fosphor's core does not contain. It adds 3
BRAM36 for its log table and its average, max-hold and waterfall lines, as many as levels, traces and engine get here.
Its LUT count is not published, so the LUT estimates remain unchecked until a synthesis.

**How to recompute them.** `scripts_archive/rtsa_budget.py` holds the block figures of the table as constants. It
prints, in the order of the sections, the signal-chain table, the FFT estimates, the two front ends, the design points, the rates of the three options, the fosphor setups of Section 7, the
noise statistics with their random-run check and the Hann simulation, the limit tables of Section 8, the parts that
rest on judgment for each design point, and every other number quoted here. It also draws Figures 6, 34 and 35.
`scripts_archive/rtsa_block_diagram.py` draws Figure 2. `scripts_archive/rtsa_frontend_merge.py` recomputes the
design points with the front-end variants of Section 3, and prints the 125 MHz span with I/Q capture for options F
and H at every $N$, with option F's largest maps at $N$ = 1024. It takes those variants, the CIC droop, the half-band design
and the CIC in DSP slices from the companion note's `scripts_archive/dhr_merge_options.py`.
`scripts_archive/preview_record_size.py` counts the input snapshot of Section 3, prices the companion note's preview
scope at other record lengths, and adds each to the design points; it imports the counting rules of `dhr_budget.py`
and the preview's items from `preview_scope_budget.py`. The main note's budget
(Section 5.8) uses the same infrastructure figures, in `scripts_archive/fpga_budget_xc7z015.py`.

**What will replace the estimates.** An out-of-context synthesis of each block for the XC7Z015 gives its LUTs,
flip-flops, DSP slices and block RAM without needing the pin map. That covers the FFT at $N$ = 1024–8192, the
decimation filter, the DDC, the map engine and fosphor's core as it stands. The first own image's synthesis report gives the infrastructure (M1).
Both belong to Step 1; neither has been run.

## 14. What Keysight's MXR does, and what to take from it

Why it matters: one oscilloscope already has a real-time spectrum mode, Keysight's Infiniium MXR. Its data sheet
specifies the mode closely enough to set it beside this plan, and working out where its numbers come from shows which
of this plan's limits are set by the method and which by design.

**What the data sheet states.** The MXR B-Series data sheet (Keysight 3123-1557, p. 30, "Real Time Spectrum Analysis
and Digital Down Conversion") gives the following for the RTSA option:
- spans of 40, 80, 160 and 320 MHz, at complex sample rates of 50, 100, 200 and 400 MSa/s; without the option, 40 MHz
  with all channels on one centre frequency;
- a total span of 320 MHz for channels 1–4 and for channels 5–8, for example 320 MHz on channels 1 and 5 or 80 MHz on
  all eight, with one span for all channels but a centre frequency for each;
- for each span, the resolution bandwidth with five windows (rectangular, Hamming, Hanning, Blackman, flat top), for
  example 12.2, 16.7, 18.3, 24.5 and 46.6 kHz at 40 MHz;
- 25,000, 50,000, 100,000 and 200,000 FFTs a second at 100 % POI, with POI durations of 122, 62, 30 and 15 µs;
- 15 µs as the minimum signal duration for full amplitude accuracy, and 10 ns as the minimum detectable duration;
- one view, the colour-graded spectral density; a frequency-mask trigger of up to 8 zones, each "must intersect" or
  "must not intersect", combined with AND; 200 markers; and, for the RTSA, "No data is stored; visualization only".
  Stored I/Q comes from the separate DDC mode, for Keysight's 89600 VSA software or MATLAB.

A frequency-extension option raises the range of both modes to 6 GHz, whatever the scope's analog bandwidth (same
page). The earlier MXR data sheet shows four density panes at once, at four centre frequencies: FM broadcast,
2.4 GHz WLAN, 5 GHz WLAN and Bluetooth (7120-1115, p. 6).

**What follows from it.** The data sheet gives neither the FFT length, nor the hop between frames, nor which chip
computes the transforms. The first two follow from the table in four steps; the third remains Keysight's implication.
1. *Span against rate.* Each span is 0.80 of its sample rate, from 40 MHz at 50 MSa/s to 320 MHz at 400 MSa/s, the
   factor of Eq. (1).
2. *Record length.* A window of $L$ samples at the complex rate $f_{s,c}$ has $\text{RBW} = \text{ENBW}\,f_{s,c}/L$,
   with the equivalent noise bandwidth ENBW in bins. The rectangular window has ENBW = 1, so
   $L = f_{s,c}/\text{RBW}_\text{rect} = 50\ \text{MSa/s}/12.2\ \text{kHz} = 4098$ samples, and the same at every
   span. With the table's three significant figures, the 320 MHz row (400 MSa/s, $97.6 \pm 0.05$ kHz) pins $L$
   between 4096 and 4100, and 4096 is the only power of two that all four rows allow. The other windows show that the
   listed RBWs are equivalent noise bandwidths of the same record. Their ratios to the rectangular RBW are 1.36–1.37
   for Hamming (1.36 bins in theory), 1.50 for Hanning (1.50), 2.00–2.01 for Blackman (2.00 for the four-term
   Blackman–Harris that the data sheet's list of windows names), and 3.81–3.82 for the flat top, within the range of
   flat-top windows. A record of 4096 samples is therefore well established. An FFT of that length is the natural
   reading, but a longer transform of a record padded with zeros would give the same RBWs, and the data sheet does not
   say which it is.
3. *Hop.* At $r$ transforms a second, the frames start $H = f_{s,c}/r$ samples apart:
   $50\ \text{MSa/s}/25{,}000\ \text{s}^{-1} = 2000$ samples, and exactly 2000 at every span, so consecutive frames
   overlap by $1 - 2000/4096 = 51$ %. This takes the listed rates as exact. A hop of 2048, exactly half the record,
   would give 24,414 to 195,313 transforms a second, which the data sheet would then have rounded.
4. *Check against the POI durations.* With $L$ = 4096 and $H$ = 2000, Eq. (4) gives
   $T_\text{100\,\%} = (4096 + 2000 - 1)/f_{s,c}$ = 121.9, 61.0, 30.5 and 15.2 µs, against the data sheet's 122, 62,
   30 and 15 µs. Three of the four agree to rounding, and the 80 MHz value lies 1.7 % above the rule. A hop of 2048
   would give 122.9, 61.4, 30.7 and 15.4 µs, which fits the 80 MHz value a little better and the 40 and 160 MHz values
   worse. The POI durations are an independent check, since they depend on $L + H$, while the RBWs depend on $L$
   alone and the rates on $H$ alone.

Two further points are readings, not statements. The table lists one RBW per span and window and no other choice, so
the record length is most likely fixed. The earlier data sheet places "RTSA's speed of 200,000 FFT plots per second"
in its section on the MXR's 100-million-gate ASIC, taken over from Keysight's UXR, and sets it against about 1,000
plots a second for the scope's ordinary FFT (7120-1115, p. 8); it does not say which chip computes the transforms.

**The same trade-off as this plan.** By Eqs. (2) and (4), the shortest event seen whole and the resolution bandwidth
multiply to a number that depends only on the window and the overlap, not on the span or the record length:

$$
T_\text{100\,\%}\cdot\text{RBW} = \frac{N + H - 1}{f_{s,c}}\cdot\frac{\text{ENBW}\,f_{s,c}}{N}
\approx \text{ENBW}\left(1 + \frac{H}{N}\right) , \tag{28}
$$

i.e. $1.5 \times 1.5 = 2.25$ for a Hann window with 50 % overlap. The MXR's Hanning values give
18.3 kHz × 122 µs = 2.23, 36.6 kHz × 62 µs = 2.27, 73.2 kHz × 30 µs = 2.20 and 146 kHz × 15 µs = 2.19, and every
design point of Section 2 gives 2.25 (Figure 45). The MXR's 15 µs at 320 MHz therefore comes with a 146 kHz RBW,
just as this plan's 19.6 µs comes with 114.4 kHz. What the MXR has beyond this plan is span, 320 MHz against 62.5 or
125 MHz, and eight channels. What this plan can offer that the MXR does not is a choice of $N$ at a given span, i.e.
a choice of RBW and $T_\text{100\,\%}$ along the line of Eq. (28). The MXR moves along that line only with the span,
and off it only by its choice of window.

![Figure 45](figures/rtsa_mxr_compare.png)

*Figure 45. The shortest event seen whole against the resolution bandwidth with a Hann window (Eq. 28): this plan's
design points of Section 2 at 62.5 and 125 MHz span, and Keysight's MXR at 40–320 MHz from its data sheet (3123-1557,
p. 30). All lie on $T_\text{100\,\%}\cdot\text{RBW} = 2.25$, so a wider span raises the rate of spectra but not the
trade-off. Script: `scripts_archive/rtsa_mxr_compare.py`.*

**What "minimum detectable signal duration: 10 ns" means.** An event shorter than $T_\text{100\,\%}$ is still seen,
but weaker. A tone burst of duration $\tau$ inside one frame of length $T = L/f_{s,c}$, weighted by the window
$w(n)$, adds up only its own samples' weights instead of the whole frame's. Its level at the tone's frequency therefore
falls by

$$
\Delta L = 20\log_{10}\frac{\sum_{n\in\text{burst}} w(n)}{\sum_{n=0}^{L-1} w(n)}
\approx 20\log_{10}\left(\frac{w_b}{\bar w}\,\frac{\tau}{T}\right) , \tag{29}
$$

where $w_b$ is the window's value at the burst and $\bar w$ its mean, 0.5 for Hann. With frames every $H \approx L/2$
samples, some frame holds the burst within $L/4$ of its centre, where the Hann window lies between 0.5 and 1. The
burst then shows between $20\log_{10}(\tau/T)$ and $20\log_{10}(2\tau/T)$ relative to its level as a steady tone, and
its energy spreads over about $1/\tau$ in frequency. At 320 MHz, $T = 4096/400\ \text{MSa/s} = 10.24$ µs, so a 10 ns
burst shows $20\log_{10}(10\ \text{ns}/10.24\ \mu\text{s}) = -60.2$ dB to
$20\log_{10}(20\ \text{ns}/10.24\ \mu\text{s}) = -54.2$ dB, spread over about 100 MHz. The data sheet gives a dynamic
range of 108 dB at 1 kHz RBW (3123-1557, p. 29), so the floor at 146 kHz lies about
$108 - 10\log_{10}(146) = 86$ dB below full scale. A full-scale 10 ns burst therefore stands 26–32 dB above it. The
10 ns thus describes a burst near full scale; a burst 20 dB weaker needs about ten times the duration. This plan's
$T = N/f_{s,c}$ obeys the same rule: at 62.5 MHz with $N$ = 2048, $T$ = 26.2 µs, and a 1 µs burst shows 22–28 dB
below its steady level. A display can state this as the level lost at a chosen duration, rather than as one minimum
duration.

**Could this plan use 4096 points, as the MXR does?** Yes; the cost is block RAM, and how much it displaces depends on
where the density map is kept. An FFT engine of 4096 points takes 14 BRAM36 by Eq. (7), against 7 at 2048 and 27 at
8192 (Section 3).
- With the map on the RK3399 (option H), block RAM allows $N$ = 8192 at 62.5 MHz, with or without I/Q capture, and
  $N$ = 4096 at 125 MHz without it. Design point H2, at 125 MHz with $N$ = 4096, takes 78 % of the LUTs and 77 % of
  the block RAM and fits (Section 3). At 125 MHz with I/Q capture, 4096 is the longest FFT only once the CIC adders
  move into DSP slices as well, and then at 85 % of the LUTs, the limit (Section 8).
- With the map in the FPGA (options F and P), $N$ = 4096 leaves room for a smaller map: 384 × 256 cells (or 512 × 192
  or 768 × 128) at 62.5 MHz, 384 × 192 with I/Q capture, and 128 × 256 at 125 MHz (Section 8). The 512 × 256 map of
  F1 and P1 does not fit beside it; that combination needs 92 % of the block RAM (Section 3).

At 62.5 MHz span, $N$ = 4096 gives an RBW of 28.6 kHz and $T_\text{100\,\%}$ = 78.6 µs (Section 2), on the line of
Eq. (28). The MXR runs its 4096 points over spans up to 320 MHz and on up to eight channels; this plan's spans are
62.5 and 125 MHz on one channel (Section 1).

**An MXR-style zone trigger.** The plan's mask trigger takes the column levels and keeps its mask in one BRAM36
(Section 3; Figure 41), and what the mask holds is not yet fixed. The MXR's form fits this FPGA as well: up to eight
rectangles in frequency and level, each marked "must intersect" or "must not intersect", combined with AND
(Figure 46). Tested on every FFT bin rather than on the column levels, the zones also catch a strong signal's
skirt crossing a zone below the column's maximum, which a test on that maximum would miss. Zone $z$ spans the bins
$k_{z,1} \le k \le k_{z,2}$ and the levels $L_{z,1} \le L \le L_{z,2}$. With $L_k$ the level of bin $k$ by Eq. (6) in
one spectrum, the zone is hit, and the spectrum triggers, when

$$
h_z = \bigvee_{k=k_{z,1}}^{k_{z,2}} \left[\,L_{z,1} \le L_k \le L_{z,2}\,\right] ,\qquad
\text{trigger} = \bigwedge_{z\ \text{enabled}} \left[\,h_z = m_z\,\right] , \tag{30}
$$

where $m_z$ is 1 for "must intersect" and 0 for "must not intersect". The host converts each zone's frequency edges
into bin indices and its level edges into the level code; the user draws the zones on the density display, as the
scope's own zone trigger is drawn on the waveform.

![Figure 46](figures/flow/rt_zone.png)

*Figure 46. The MXR-style zone trigger (Section 14): the level of every FFT bin, as a 12-bit copy taken before it is clipped to the map's rows, goes to the zone tests, which compare the bin index with each zone's two bin edges and the level with its two level edges and keep one hit flag per zone until the end of the spectrum. Once per spectrum the trigger forms the AND of Eq. (30) over the enabled zones, each hit for "must intersect" and not hit for "must not intersect", and fires the I/Q capture and, as an option, `AUX OUT`, as the mask trigger of Figure 41 does. The host, OOS on the RK3399, converts the zones the user draws on the density display into bin indices and level codes and writes them into the zone registers, 32-bit host registers like the snapshot's of Section 3. Eight zones cost 700 LUTs at the 62.5 MHz span with one bin per clock (750 at $N$ = 8192) and 1,250–1,300 LUTs at the 125 MHz span with two bins per clock, and no DSP slice or block RAM; the trigger fits in every design point of Section 3. Script: `scripts_archive/flow_rtsa.py`.*

Per bin and zone, the test takes two comparisons of the bin index, two of the level and a flag that stays set until
the end of the spectrum. The level is a 12-bit copy of Eq. (6)'s level (1/32 dB over 128 dB), taken before it is
clipped to the map's rows. Counted with the rules of Section 13 (`scripts_archive/rtsa_zone_trigger.py`):

| Zone trigger, eight zones | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|
| 62.5 MHz, one bin per clock, $N$ = 2048 or 4096 | 700 | 800 | 0 | 0 |
| 62.5 MHz, one bin per clock, $N$ = 8192 | 750 | 850 | 0 | 0 |
| 125 MHz, two bins per clock, $N$ = 2048 or 4096 | 1,250–1,300 | 900–950 | 0 | 0 |

In place of the planned mask trigger (500 LUTs, one BRAM36), the zones cost 200 more LUTs at 62.5 MHz and free one
BRAM36; at 125 MHz they cost 750–800 more LUTs. Beside it, they add their full cost. The design points of Section 3
then come to:

| Design point | Now: LUTs, BRAM36 | Zones in place of the mask trigger | Zones beside it |
|---|---|---|---|
| F1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 69.2 %, 79 (83 %), tight | 69.6 %, 78 (82 %), tight | 70.7 %, 79 (83 %), tight |
| F2: as F1, map 512 × 192, I/Q capture | 82.3 %, 77 (81 %), tight | 82.8 %, 76 (80 %), tight | 83.8 %, 77 (81 %), tight |
| F3: 125 MHz, $N$ = 2048, map 512 × 128 | 78.8 %, 71 (75 %), fits | 80.5 %, 70 (74 %), tight | 81.5 %, 71 (75 %), tight |
| P1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 69.2 %, 79 (83 %), tight | 69.6 %, 78 (82 %), tight | 70.7 %, 79 (83 %), tight |
| H1: 62.5 MHz, $N$ = 8192, I/Q capture | 81.5 %, 78 (82 %), tight | 82.0 %, 77 (81 %), tight | 83.1 %, 78 (82 %), tight |
| H2: 125 MHz, $N$ = 4096 | 78.0 %, 73 (77 %), fits | 79.7 %, 72 (76 %), fits | 80.8 %, 73 (77 %), tight |

The zone trigger fits in every design point. Only F3 moves from "fits" to "tight", and H2 keeps "fits" by
0.3 points of the LUTs when the zones replace the mask trigger. These shares use the counted front end. With the
half-band front end that Section 3 recommends, every LUT share is 0.4 points higher (200 LUTs), and H2 with the
zones in place of the mask trigger comes to 80.1 %, tight by 0.1 point, a difference well inside the ±30 % of the
estimated blocks (Section 13). Keeping both, the zones and a per-bin mask in the
BRAM36 for an emission mask drawn as a line, costs the last column. The trigger decides once per spectrum, every
$H/f_{s,c}$ = 13.1 µs at 62.5 MHz with $N$ = 2048 (26.2 µs at 4096), on a frame of $N/f_{s,c}$ = 26.2 µs (52.4 µs).
Since every spectrum is tested, an event longer than $T_\text{100\,\%}$ of Eq. (4) is judged whole by at least one
frame, so the trigger has the same POI as the display.

**What the MXR's release notes show about its analyser.** Keysight's software release notes for the Infiniium UXR,
MXR and EXR record every fix to the analyser mode since it appeared. Version 11.51.00102 of 19 September 2023 repeats
the notes of every earlier version and is cited below by version and page; it and a reading record are in
`sources/datasheets/keysight_mxr_rtsa/`. The analyser, its frequency-mask trigger, the hardware DDC and a frequency
extension for the DDC arrived together in version 11.05.00514 of 26 June 2020, one line each (p. 40). The fixes of the
following three years show how the mode sits in the scope software:
- *A mode beside the scope's own.* The analyser is entered through the acquisition's sampling-mode control; in April
  2021 the switch could fail with an error saying that this control had not been changed (11.10.00202, p. 35). Only
  from March 2022 did the previous setup come back on a switch between scope and analyser (11.30.00003, p. 22), and
  until October 2022 the analyser's centre-frequency and span controls stayed on screen after a switch back to scope
  mode (11.40.00002, p. 15). In July 2022, start and stop frequency controls that appeared in analyser mode crashed
  the software when selected, and so did switching on a second channel there (11.30.00406, p. 18). Default Setup in
  analyser mode was fixed in December 2021 (11.25.00001, p. 26), and the web control's "Get Image" in analyser mode
  in March 2022 (11.30.00003, p. 22).
- *Frequencies drawn with the time base's machinery.* The mask was drawn in the wrong place whenever the horizontal
  reference was not at 50 % (11.15.00001, May 2021, p. 34), after an earlier fix for a mask not shown at all or shown
  in the wrong place (11.06.00401, November 2020, p. 38). The analyser's horizontal axis sometimes read in seconds
  instead of hertz (11.40.00401, February 2023, p. 10), and the frequency labels of the DDC mode gained a digit in May
  2022 (11.30.00201, p. 20).
- *The mask editor.* The mask trigger's dialog had its OK button off screen with touch enabled (11.25.00202, January
  2022, p. 24), and editing masks crashed the software (11.30.00003, p. 22).
- *The data.* A stale cache of the channels' response-correction filters gave bad data in analyser mode (11.20.00201,
  November 2021, p. 27). The centre frequency handed to Keysight's VSA software was too coarse, which VSA saw as a
  rotation error of up to 50 kHz on the MXR and EXR (11.06.00501, January 2021, p. 38) and of up to 500 kHz on the
  UXR (10.25.01202, December 2020, p. 41). The DDC's data could be read over SCPI as floating-point numbers only from
  June 2023 (11.50.00401, p. 7).
- *What came next.* A zone trigger on the FFT magnitude of the scope's math, run in software (11.10.00105, March 2021,
  p. 36); a trigger on the magnitude of the down-converted signal for the MXR and EXR (11.20.00001, September 2021,
  p. 28); a gated FFT set with the zoom box (11.30.00003, p. 21); and an FFT of a chosen part of a captured record
  (11.51.00102, p. 2).

The notes never mention a choice of RBW, window or FFT length, the POI, persistence or colour controls, a spectrogram,
detectors or saving spectra, in line with the data sheet's single density view and its "No data is stored;
visualization only". The pattern of the fixes suggests that the analyser was built into the oscilloscope application
and shares its setup, axis and dialog machinery, so that most of the defects were one mode's state showing through in
the other. That is an inference from the fixes, not a statement of the notes. This plan's analyser is a separate FPGA
image, but OOS will hold the settings and draw the screens of both modes, so the same risk sits on the host.

**What the programmer's guide adds.** Keysight's programmer's guide for the MXR and EXR (version 11.30.00000, March
2022; in the same folder, with a reading record) describes the analyser mode in a single entry, `:SYSTem:MODE RTSA`,
for the MXR only (p. 1534). In that mode the down-converter's data are acquired continuously on several phase-coherent
channels, transformed and plotted without dead time. Every channel becomes an analyser channel, and the time-domain
functions and their remote commands no longer apply. The analyser therefore runs on the DDC's output, as the release
notes' name "Spectrum Analysis (DDC)" suggested. Its remote control is the span, one for all channels
(`:CHANnel<N>:SPECtral:SPAN`), a centre frequency for each channel (`:CHANnel<N>:SPECtral:CFRequency`), and from
version 11.10 two queries that return their limits (pp. 504–507). No command in the guide sets the RBW, the window,
persistence or colour, or the frequency-mask trigger, or reads a spectrum or the density map; for the mode the guide
refers to the online help. The EXR has no analyser mode at all: a Fault Hunter key takes the place of the MXR's RTSA
key (p. 67). The I/Q capture is a separate signal type that works only in oscilloscope mode (pp. 405, 1534). It
returns I/Q pairs in the ASCii, BINary, BYTE and WORD formats, with accuracy lost in BYTE (p. 1676), and as floating
point only from 11.50.00401 (release notes, p. 7). Its only trigger of its own is the IF magnitude trigger
of version 11.10 (pp. 1599–1604): an edge of the magnitude of the down-converted samples, with a hysteresis in dB, or
a level that fires while the magnitude stays above or below it, both set in dBm. The I/Q waveform itself is not shown
on the scope, and the guide points to the VSA software for seeing the levels to trigger on (p. 1599). On the MXR the
frequency-mask trigger thus lives in a mode that stores nothing, and the mode that stores I/Q triggers on magnitude
only. None of the Keysight documents read here offers a trigger on frequency content that captures I/Q; in this plan
the mask or zone trigger starts the I/Q capture of Step 4 within the same image.

**What a mature analyser offers.** Keysight's signal analysers have a real-time mode as well. Its reference manual
(X-Series Signal Analyzers RTSA Mode User's & Programmer's Reference, 9018-04715; reading record in the same folder)
shows what the MXR leaves out:
- *Views.* Eleven named views, each a fixed layout of windows: the density display alone, a spectrogram under the
  spectrum, the density over a spectrogram, a zoomed trace under the full span, a zone span, and views of power
  against time (pp. 155–175). The spectrogram keeps the last 10,000 traces (p. 165), and Display Trace brings any of
  them, chosen by number or by start time, into the spectrum window with its markers (p. 222).
- *Persistence and colour.* Persistence is finite, from 0 to 10 s with 300 ms preset, or infinite (p. 219). The
  colour scale has a top and a bottom (Highest and Lowest Density Hue), a curvature (Curve Nonlinearity, −100 to
  +100), six palettes, and Auto Adjust, which sets the scale in one press from the highest and the lowest non-zero
  density in the map (pp. 220–221). The density's colour bar sits on the right and the spectrogram's amplitude bar on
  the left, so that the two cannot be confused (p. 157).
- *Resolution bandwidth.* It is one of six values per span and window, RBW1 to RBW6, and a message appears when a
  change of span forces a new value (pp. 215–217).
- *The real-time guarantee on screen.* The minimum signal duration for 100 % POI is shown in the measurement bar and
  follows span, RBW and window. It reads "N/A" in the stepped density mode, whose capture has gaps while the analyser
  retunes (pp. 248–249, 361).
- *Trigger.* The frequency-mask trigger has an upper and a lower mask and six criteria, Enter, Leave, Inside, Outside,
  Enter→Leave and Leave→Enter, which also decide which transforms form the record (pp. 1016–1018); Enter and Leave
  can be qualified by duration (pp. 1007–1010). Masks are edited with a live preview, points are dragged on the
  screen, a mask can be built from the trace shown, its references are fixed or follow the centre frequency and the
  reference level, and named masks are saved as files (pp. 1047–1055).

**How the X-Series sets its resolution bandwidth, and what this plan can do instead.** The manual's tables show the
method, though not in words. For option B1X the rectangular window's ratio of span to RBW is 821 (p. 217), the number
of points the analyser always displays (p. 360). A 1024-point transform therefore spans 821 bins, and the complex
sample rate at the full span of 160 MHz is $1024 \times 160\ \text{MHz}/821 = 199.6$ MSa/s. The ratios of the other
windows halve from RBW1 to RBW6, with window lengths of 1024 down to 32 samples (p. 216). In bins of each length they
come to 1.49–1.51 for the Hanning window, its equivalent noise bandwidth of 1.50 bins rather than its 3 dB width of
1.44, and to 1.95–1.97 for the Kaiser window. The transform length and the 821 points thus stay fixed, and a shorter
window is padded with zeros. The two minimum durations the manual gives (p. 361), 5.97 µs as preset (RBW2 at the
full span, pp. 215 and 248) and 3.57 µs as the least, which belongs to the shortest window, RBW6, then fit Eq. (4)
with the window length $L$ in place of $N$ and one fixed hop:
$5.97\ \mu\text{s} - 512/(199.6\ \text{MSa/s}) = 3.40\ \mu\text{s}$ and
$3.57\ \mu\text{s} - 32/(199.6\ \text{MSa/s}) = 3.41\ \mu\text{s}$, i.e. a hop of about 680 samples, or about
293,000 transforms a second whatever the window. With that hop, Eq. (28) with $L$ for $N$,
$T_\text{100\,\%}\cdot\text{RBW} = \text{ENBW}\,(1 + H/L)$, grows as the window shortens: 3.27 at RBW1, 4.57 at RBW2
and 43.9 at RBW6 with the preset Kaiser window. The shortest window shortens $T_\text{100\,\%}$ 2.4 times, from 8.54
to 3.57 µs, at 32 times the RBW. This reading is an inference from the manual's tables and its two minimum durations:
the X-Series' rate of transforms is fixed, and its list of RBWs is a list of window lengths (Figure 47).

![Figure 47](figures/flow/rt_xs_rbw.png)

*Figure 47. The X-Series' resolution bandwidth as this plan reads its manual's tables (Section 14), an inference rather than a statement of the manual: the transform length and the hop stay fixed, the RBW list is a list of window lengths from 1024 down to 32 samples, and a shorter window is padded with zeros up to the fixed length, so the display keeps its 821 points at every RBW. With a hop of about 680 samples the product $T_\text{100\,\%}\cdot\text{RBW}$ of Eq. (28) grows as the window shortens, from 3.27 at RBW1 to 43.9 at RBW6 with the preset Kaiser window, so the fixed-length engine is the limiting block. This plan's engine lets the hop follow the length (Figure 48) and uses the method only for the half window between its lengths (Figure 49). Script: `scripts_archive/flow_rtsa.py`.*

A pipelined engine has no such constraint. It takes one sample per clock at any length, so the hop follows the
length, $H = N/2$, and the product of Eq. (28) stays at 2.25 for every $N$ with a Hann window. A radix-2² pipeline
built for $N_\text{max}$ computes $N_\text{max}/4^j$ when the samples enter $j$ stage pairs later: the pairs after
the entry point form an engine of that length, twiddles included, and the window table is read at a stride of $4^j$
(Figure 48). Lengths a factor of 2 apart would need twiddles of their own, which this plan has not designed. Between
them the X-Series' method serves: a Hann window over the first half of the frame, padded with zeros, at the same $N$
and hop, doubles the RBW and gives $T_\text{100\,\%} = (N - 1)/f_{s,c}$, a product of $1.5 \times (1 + 1) = 3.0$
(Figure 49). Design point H1, built for $N$ = 8192 at 62.5 MHz span, then offers six RBWs with their shortest events
seen whole (`scripts_archive/rtsa_interface_costs.py`):

| $N$, window | 8192, full | 8192, half | 2048, full | 2048, half | 512, full | 512, half |
|---|---|---|---|---|---|---|
| RBW | 14.3 kHz | 28.6 kHz | 57.2 kHz | 114.4 kHz | 228.9 kHz | 457.8 kHz |
| $T_\text{100\,\%}$ | 157.3 µs | 104.8 µs | 39.3 µs | 26.2 µs | 9.8 µs | 6.5 µs |

The shorter lengths raise the number of spectra a second, to 305,176 at $N$ = 512, so the limits of Section 8 decide
how far down the list each option goes. Per engine, each entry point takes a 2:1 multiplexer on the 40-bit complex
sample, the window address a multiplexer for its strides, and the half window a gate on the 9-bit coefficient. With
the allowance of Section 13 that comes to 150 LUTs for one engine with one entry point (F1, F2, P1), 250 for the two
entry points of H1, and 300–350 for the two engines at 125 MHz (F3, H2).

![Figure 48](figures/flow/rt_runlen.png)

*Figure 48. The run-time FFT length (Section 14): a radix-2² pipeline built for $N_\text{max}$ computes $N_\text{max}/4^j$ when the samples enter $j$ stage pairs later, because the pairs after the entry point form an engine of that length, twiddles included; the window table is read at a stride of $4^j$, and OOS picks the length from the RBW list. The hop follows the length, $H = N/2$, so the product of Eq. (28) stays at 2.25 for every $N$ with a Hann window. Lengths a factor of 2 apart would need twiddles of their own, which the plan has not designed. Each entry point takes a 2:1 multiplexer on the 40-bit complex sample and the window address a multiplexer for its strides: with the half window's gate, 150 LUTs for one engine with one entry point (F1, F2, P1), 250 for the two entry points of H1 and 300–350 for the two engines at 125 MHz (F3, H2). Script: `scripts_archive/flow_rtsa.py`.*

![Figure 49](figures/flow/rt_halfwin.png)

*Figure 49. The half window (Section 14): a Hann window over the first half of the frame, its second half gated to zeros on the 9-bit coefficient, at the same $N$ and hop, doubles the RBW and gives $T_\text{100\,\%} = (N - 1)/f_{s,c}$, a product of $1.5 \times (1 + 1) = 3.0$ in Eq. (28). It fills the factor-2 gaps between the run-time lengths of Figure 48: design point H1, built for $N$ = 8192 at 62.5 MHz span, then offers six RBWs, from 14.3 kHz at 8192 with the full window to 457.8 kHz at 512 with the half window, with $T_\text{100\,\%}$ from 157.3 to 6.5 µs. Its gate is counted with the entry points. Script: `scripts_archive/flow_rtsa.py`.*

**A second persistence law.** The X-Series fades a cell differently from Eq. (12) (p. 219). A cell that is hit shows
the density of the latest capture interval in colour, at full intensity. A cell that is not hit keeps its colour and
loses, at every update, an intensity equal to the update interval over the persistence time, until it is
transparent. With $h_k$ hits of the cell in the $n_k$ spectra of display frame $k$, and $\Delta t$ and $\tau$ as in
Eq. (12),

$$
c_k = \begin{cases} h_k/n_k , & h_k > 0 , \\ c_{k-1} , & h_k = 0 , \end{cases} \qquad
a_k = \begin{cases} 1 , & h_k > 0 , \\ \max\left(0,\ a_{k-1} - \Delta t/\tau\right) , & h_k = 0 , \end{cases} \tag{31}
$$

where $c_k$ is coloured by Eq. (13) with $d = c_k$ and drawn with the opacity $a_k$. Infinite persistence accumulates
the hits of all frames without fading, as Eq. (12) does with $\alpha = 1$. Eq. (12) averages the density over the
persistence time, so a rare signal that is still present and a frequent one that stopped a while ago can show the
same colour. Eq. (31) keeps them apart: the colour tells how often within one frame, the intensity how long ago
(Figure 50). It costs as much per cell and frame as Eq. (12), a comparison, a subtraction and a palette look-up with
opacity, i.e. $3.1\times10^{7}$ operations a second for a 1024 × 512 map at 60 frames per second, plus one byte of
opacity per cell. It runs on the RK3399 in options F and H; in option P the brightness law of Eq. (21) lives in the
FPGA (Section 7).

![Figure 50](figures/flow/rt_persist2.png)

*Figure 50. The second persistence law, Eq. (31), on the RK3399 in options F and H (Section 14): a cell hit in display frame $k$ takes the frame's density $h_k/n_k$ as its colour at full opacity, and a cell not hit keeps its colour and loses $\Delta t/\tau$ of opacity per frame until it is transparent; the colour is drawn by Eq. (13). The colour tells how often within one frame, the opacity how long ago. It costs as much per cell and frame as Eq. (12), $3.1\times10^{7}$ operations a second for a 1024 × 512 map at 60 frames per second, plus one byte of opacity per cell; in option P the brightness law of Eq. (21) lives in the FPGA (Section 7). Script: `scripts_archive/flow_rtsa.py`.*

**Trigger criteria and a level trigger.** Eq. (30) gives one result $t_s$ per spectrum $s$. Triggering on $t_s$ alone
is the X-Series' "Inside", and on its negation its "Outside". The other criteria and a duration qualifier follow from
$t_s$ and its predecessor (Figure 51):

$$
\text{Enter: } t_s \wedge \neg t_{s-1} ,\qquad \text{Leave: } \neg t_s \wedge t_{s-1} ,\qquad
q_s = \begin{cases} q_{s-1} + 1 , & t_s , \\ 0 , & \neg t_s , \end{cases} \tag{32}
$$

where $q_s$ counts the spectra since $t$ last became true. Enter→Leave fires on a Leave that follows an Enter, and
Leave→Enter the other way round. A duration qualifier compares the run with thresholds $Q_1$ and $Q_2$ in spectra,
$Q = T_q f_{s,c}/H$ for a duration $T_q$: "longer than $T_1$" fires when $q_s$ reaches $Q_1$, "shorter than $T_1$"
fires on a Leave with $q_{s-1} < Q_1$, and "between" and "outside" use both thresholds. Its step is the hop,
13.1 µs at 62.5 MHz span with $N$ = 2048. The block takes 100 LUTs and 100 flip-flops with the allowance
(`scripts_archive/rtsa_interface_costs.py`).

![Figure 51](figures/flow/rt_trigcrit.png)

*Figure 51. The trigger criteria and the duration qualifier of Eq. (32) (Section 14): from the zone trigger's result $t_s$ of Eq. (30) and its predecessor come the edges Enter and Leave, and with them the X-Series' six criteria, Inside, Outside, Enter, Leave, Enter→Leave and Leave→Enter; a run counter $q_s$ counts the spectra since $t$ became true, and the qualifier compares it with $Q_1$ and $Q_2$, $Q = T_q f_{s,c}/H$, in steps of the hop, 13.1 µs at 62.5 MHz span with $N$ = 2048. The block takes 100 LUTs and 100 flip-flops with the allowance. Script: `scripts_archive/flow_rtsa.py`.*

The MXR's later trigger on the magnitude of the down-converted signal (11.20.00001, p. 28) has a counterpart here: a
level trigger on the I/Q samples, $I^2 + Q^2$ against a threshold (Figure 52). It decides at every sample, 12.8 ns
apart at 62.5 MHz span, instead of once per spectrum, but it does not select frequencies within the span. Two DSP
slices form the magnitude, and the threshold, comparison, hold-off and selection take 100 LUTs. It can start the I/Q
capture, drive `AUX OUT`, or mark the time of an event in a waterfall. The MXR's version has two modes, both set in
dBm: an edge mode with a hysteresis in dB, and a level mode that fires while the magnitude stays above or below the
level (programmer's guide, pp. 1600–1604). The level mode is the comparison above. The edge mode with a hysteresis
needs a second threshold from the host and a multiplexer that compares with the re-arming threshold while the trigger
is disarmed, 100 LUTs and 100 flip-flops more with the allowance, which the cost table below leaves out
(`scripts_archive/rtsa_interface_costs.py`).

![Figure 52](figures/flow/rt_leveltrig.png)

*Figure 52. The level trigger on the I/Q samples (Section 14), the counterpart of the MXR's trigger on the magnitude of the down-converted signal: $I^2 + Q^2$ from two DSP slices is compared with a threshold at every sample, 12.8 ns apart at 62.5 MHz span, with a hold-off, and the result starts the I/Q capture, drives `AUX OUT` or marks the time of an event in a waterfall. It does not select frequencies within the span. Threshold, comparison, hold-off and selection take 100 LUTs. The MXR's version has two modes, both set in dBm: the level mode is this comparison, and the edge mode (dotted) compares with a second, re-arming threshold while the trigger is disarmed, a hysteresis in dB, for 100 LUTs and 100 flip-flops more with the allowance, which the cost table leaves out (`scripts_archive/rtsa_interface_costs.py`). Script: `scripts_archive/flow_rtsa.py`.*

**What the additions cost.** The run-time length, the trigger criteria, the level trigger and a settings counter in
the stream's header (lesson 5 below, 50 LUTs) add 400–600 LUTs and 2 DSP slices to a design point, and no block RAM
(`scripts_archive/rtsa_interface_costs.py`, counted with the rules of Section 13):

| Design point | Now: LUTs, BRAM36 | With the additions | Also the zones of Eq. (30) in place of the mask trigger |
|---|---|---|---|
| F1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 69.2 %, 79 (83 %), tight | 70.1 %, tight | 70.5 %, 78 (82 %), tight |
| F2: as F1, map 512 × 192, I/Q capture | 82.3 %, 77 (81 %), tight | 83.2 %, tight | 83.6 %, 76 (80 %), tight |
| F3: 125 MHz, $N$ = 2048, map 512 × 128 | 78.8 %, 71 (75 %), fits | 80.0 %, tight | 81.6 %, 70 (74 %), tight |
| P1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 69.2 %, 79 (83 %), tight | 70.1 %, tight | 70.5 %, 78 (82 %), tight |
| H1: 62.5 MHz, $N$ = 8192, I/Q capture | 81.5 %, 78 (82 %), tight | 82.5 %, tight | 83.1 %, 77 (81 %), tight |
| H2: 125 MHz, $N$ = 4096 | 78.0 %, 73 (77 %), fits | 79.3 %, fits | 81.0 %, 72 (76 %), tight |

Of the two design points that fit now, F3 passes 80 % of the LUTs by 0.02 points and H2 stays at 79.3 %. With the
zones as well, both are tight by about one point, well inside the ±30 % of the estimated blocks (Section 13). With
the half-band front end of Section 3 every LUT share is 0.4 points higher, and H2 with the additions comes to 79.7 %.
Every image also carries the clip monitor of `Own_images_organisation_plan.md`, Section 4: 950 LUTs, or 700
without its peak hold. With the half-band front end, the additions and the monitor, F2 comes to 85.7 % of the LUTs
(85.1 % with the lean monitor), over the limit, and H1 to 85.0 %, at it; the other points stay at or below 82.5 %
(`scripts_archive/clip_monitor_budget.py`). F2 then needs the CIC adders in DSP slices of Section 3, which free
7.7 points, or one of the additions left out.

A second input channel, as the MXR shows several at once (7120-1115, p. 6), needs its own front end, FFT engines,
natural-order buffers and level stage (Figure 53): 10,550–16,100 LUTs and 13–39 BRAM36. Every design point then
exceeds the limit. F1, for example, would need 92 of the 95 BRAM36 (97 %) and 92 % of the LUTs. A second channel is
therefore left to the MHO900 (Section 12).

![Figure 53](figures/flow/rt_ch2.png)

*Figure 53. A second input channel (Section 14): it needs its own front end, FFT engines, natural-order buffers and level stage, 10,550–16,100 LUTs and 13–39 BRAM36, so every design point exceeds the limit; F1, for example, would need 92 of the 95 BRAM36 (97 %) and 92 % of the LUTs. The plan leaves a second channel to the MHO900 (Section 12). Script: `scripts_archive/flow_rtsa.py`.*

**The lessons, with a recommendation for each.** Lessons 9 and 10 are targets of Section 1, with their checks in
Step 5 of Section 10. The other recommendations are proposals: Sections 1 and 10 change for them only once they are
decided.

| # | Lesson | Source | Where it lands in this plan | Cost | Recommendation |
|---|---|---|---|---|---|
| 1 | Each mode keeps its own settings and gets them back on return; only the current mode's controls are shown; Default Setup, screenshots and remote commands work in both modes | MXR notes pp. 15, 18, 22, 26, 35 | Step 5: the round trip also checks that the analyser's settings come back (Figure 54) | host only | take |
| 2 | Frequency axis, labels and masks kept in frequency and level, never passed through the scope's time base; the digits of the labels set by span and centre | MXR notes pp. 10, 20, 34, 38 | Step 5 (Figure 54) | host only | take |
| 3 | RBW, $T_\text{100\,\%}$ of Eq. (4) and lost spectra shown on screen, with a warning in place of the POI when the spectrum numbers show a gap | X-Series p. 361 | the spectrum numbers of Step 2; the host (Figure 55) | host only | take |
| 4 | RBW chosen from a short list of valid values, each shown with its $T_\text{100\,\%}$ | X-Series pp. 215–217 | the run-time length and the half window (Figures 48 and 49) | 150–350 LUTs | take |
| 5 | Calibration recomputed at every change of centre, span, $N$, window or input range, and spectra of old settings dropped by a settings counter in the stream's header | MXR notes p. 27 | the droop table of Section 3; the stream formatter (Figure 56) | 50 LUTs | take |
| 6 | The persistence law of Eq. (31) beside Eq. (12), and a colour scale set by its top, bottom and curvature, with one-press auto adjust and a choice of palettes | X-Series pp. 219–221 | Section 4, options F and H (Figure 50) | host only | take, as a second mode |
| 7 | The trigger criteria and duration qualifier of Eq. (32); a level trigger on the I/Q samples | X-Series pp. 1007–1018; MXR notes p. 28 | Step 4 (Figures 51 and 52) | 100 LUTs; 100 LUTs and 2 DSP | take |
| 8 | Masks built from a trace, relative to the centre frequency and to the top of the level range ($L_\text{top}$ of Eq. 6), named and saved; zones drawn on the density display; dialogs that fit the 1024 × 600 touch screen | X-Series pp. 1047–1055; MXR notes pp. 22, 24 | Steps 4 and 5 (Figure 57) | host only | take |
| 9 | A waterfall of the traces, with a history to step back through and markers on the line shown | X-Series pp. 157, 165, 222 | the host; option P can use fosphor's `f15_wf_agg.v` (Section 7; Figure 58) | 10–20 MB of host memory for 10,000 lines of 512–1024 columns | take; a target of Section 1 |
| 10 | Saving what is shown: density map, traces, waterfall and I/Q, with centre, span, RBW, $N$, window and level scale, and the frequency that the NCO's phase increment $k$ of $B$ bits gives, $k f_s/2^B$, not the one asked for | MXR data sheet ("No data is stored"); MXR notes pp. 7, 38, 41 | the host; Step 4 (Figure 59) | host only | take; a target of Section 1 |
| 11 | Several input channels at once | MXR data sheet 7120-1115, p. 6 | nowhere in this plan (Figure 53) | 13–39 BRAM36 a channel, over the limit | not taken; left to the MHO900 (Section 12) |
| 12 | A gated FFT of a chosen part of a captured record, in scope mode | MXR notes pp. 2, 21 | the main note's Section 5.15, whose record co-processor reads the captured record, so a gate is the start and length of the stretch it reads | none here | for the main note |
| 13 | Every setting and every result reachable remotely, with a query for the valid range of each setting; the MXR's analyser offers only its mode, span and centre frequencies | MXR programmer's guide pp. 504–507, 1534 | OOS's SCPI server (main note Section 5.7; Figure 60) | host only | take |
| 14 | The captured I/Q's magnitude shown against time in dBm, so that the level trigger can be set from what the instrument itself shows; the MXR leaves this to the VSA software | MXR programmer's guide p. 1599 | the host, after an I/Q capture of Step 4 (F2, H1; Figure 61) | host only | take |

![Figure 54](figures/flow/rt_modes.png)

*Figure 54. Mode separation in OOS (Section 14, lessons 1 and 2): each mode keeps its own settings and gets them back on return, only the current mode's controls are shown, and the analyser's frequency axis, labels and masks are kept in frequency and level, never passed through the scope's time base. The MXR's release notes show defects of both kinds, which the plan reads as one mode's state showing through in the other, an inference from the fixes. Default Setup, screenshots and remote commands are to work in both modes, and Step 5's round trip checks that the analyser's settings come back. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 55](figures/flow/rt_readout.png)

*Figure 55. The readout of the real-time guarantee (Section 14, lesson 3): OOS shows the RBW and $T_\text{100\,\%}$ of Eq. (4), worked out from the span, length and window, and the number of lost spectra, counted from the spectrum numbers of Step 2, and shows a warning in place of the POI when the numbers show a gap, as the X-Series shows its minimum duration for 100 % POI and reads "N/A" in its stepped mode. Host only. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 56](figures/flow/rt_settings.png)

*Figure 56. The settings counter (Section 14, lesson 5): every change of centre, span, $N$, window or input range advances a counter that the stream formatter writes into every header, and the host drops the spectra that carry an old count. OOS recomputes the calibration, the droop table of Section 3, for the new settings and writes it before the counter advances. 50 LUTs. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 57](figures/flow/rt_maskedit.png)

*Figure 57. Mask editing in OOS (Section 14, lesson 8): a mask is built from the trace shown and edited by dragging points, kept relative to the centre frequency and to the top of the level range, $L_\text{top}$ of Eq. (6), saved and loaded by name, and written as bin indices and level codes to the mask trigger or, as zones drawn on the density display, to the zone trigger of Eq. (30) (Figure 46). Its dialogs have to fit the 1024 × 600 touch screen. Host only. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 58](figures/flow/rt_wf.png)

*Figure 58. A waterfall of the traces (Section 14, lesson 9), one of the targets of Section 1: trace lines are kept in a history on the host, 10–20 MB for 10,000 lines of 512–1024 columns, shown as a waterfall under the spectrum, and any line, chosen by number or start time, is brought into the spectrum window with its markers, as the X-Series' Display Trace does. Option P can use fosphor's `f15_wf_agg.v` (Section 7). Script: `scripts_archive/flow_rtsa.py`.*

![Figure 59](figures/flow/rt_save.png)

*Figure 59. Saving results (Section 14, lesson 10), one of the targets of Section 1: the density map, the traces, the waterfall and the I/Q record are saved with the centre, span, RBW, $N$, window and level scale, and with the frequency that the NCO's phase increment $k$ of $B$ bits gives, $k f_s/2^B$, not the one asked for. Host only. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 60](figures/flow/rt_remote.png)

*Figure 60. Remote access (Section 14, lesson 13): a computer reaches every setting and every result through OOS's SCPI server (main note Section 5.7), which sets and reads the settings, answers for each one a query of its valid range, and returns the results that the FPGA image streams through the PCIe DMA: the density map, the traces, I/Q records and counts. The MXR's analyser offers only its mode, span and centre frequencies remotely (programmer's guide pp. 504–507, 1534). Host only. Script: `scripts_archive/flow_rtsa.py`.*

![Figure 61](figures/flow/rt_iqmag.png)

*Figure 61. The captured I/Q's magnitude against time (Section 14, lesson 14): after an I/Q capture of Step 4 (design points F2 and H1), OOS reads the record through the PCIe DMA and draws $I^2 + Q^2$ in dBm against time, so that the level trigger's threshold (Figure 52) is set from what the instrument itself shows, and the trigger then starts the next record. The MXR leaves this view to the VSA software (programmer's guide p. 1599). Host only. Script: `scripts_archive/flow_rtsa.py`.*
