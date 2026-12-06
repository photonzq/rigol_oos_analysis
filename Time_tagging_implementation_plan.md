# A gap-free time tagger on the DHO800/DHO900: implementation plan

This note plans FPGA gateware that turns a DHO800/DHO900 into a time tagger: an instrument that records the time of
every threshold crossing on its inputs to a few picoseconds, without blind intervals, and that shows at the same time
what the detected edges look like. It works out how precise the tags can be on the scope's 12-bit samples, what
"gap-free" means on this hardware and where it ends, how a preview of the edges can run beside the tagging, and what
fits into the XC7Z015, with the counting behind every resource figure. It orders the work into steps, each with a
check. No gateware exists; every number is a design estimate or a model result unless a source says otherwise.

The background is in the main note, `OOS_lockin_watch.md`: the ADC and its eight cores (Section 2.2), the stock
FPGA's segmented memory with time stamps (Section 2.3, item 7), how an own image is loaded (Section 5.3), the ports
and their measured rates (Section 5.7), the resource budget of the XC7Z015 (Section 5.8), the wishlist entry for time
tagging (Section 5.12) and the ADC's noise (Section 5.13). Equation numbers here are local to this note.

## 1. What the instrument should do

The targets fix every later number, so they come first.

- Time every crossing of a set threshold on up to four channels, rising, falling or both, with a hysteresis that
  ignores noise near the threshold, and optionally with a constant-fraction discriminator (CFD) for pulses of varying
  height.
- Be gap-free: every sample is examined, all the time. Events are lost only in two stated ways, and both are counted
  in the output: two crossings in the same lane, i.e. closer than two sample intervals (Section 4), and overflow when
  the sustained rate exceeds what the link and the host take.
- Reach a few picoseconds rms for large, fast edges on the 250 MHz models. The ADC's noise and the sample clock set
  this; the clock's jitter is unknown and gets measured first (Section 8, Step 0).
- Deliver a time-ordered stream of 64-bit tags to the RK3399, which keeps them in a RAM ring buffer, writes them to
  files or sends them on.
- Fill histograms in the FPGA that see every detected event whatever the output rate: start–stop intervals and the
  cross-correlation of two channels (a $g^{(2)}$ measurement), with rate counters; Section 4 states where the
  cross-correlation stops counting every pair. The merger, which feeds the histograms, also gives a pulse on AUX OUT
  for each coincidence of events on chosen channels.
- Show a preview of the detected edges at the same time, without taking anything from the tagging: the scope's
  normal display (P3), waveform snippets of selected events (P1) and an equivalent-time map of the edges (P2), all in
  Section 5.
- Run as an image of its own with a basic preview scope in place of the scope's own blocks (design point D2 of
  Section 6), as every feature does in the one-image-per-feature plan of the main note's Section 5.8. Keeping the full
  scope in the same image (T1–T3) remains possible.

## 2. From an edge to a tag

Why it matters: this is what the hardware computes for each event, so it sets both the precision (Section 3) and the
cost (Section 6).

**Samples, clocks and lanes.** The RT8847IQ's eight cores together deliver 1.25 GSa/s in every channel mode, so the
fabric receives eight samples per clock at $f_\text{clk} = 156.25$ MHz, one clock every $T_\text{clk} = 6.4$ ns. With
$m$ = 1, 2 or 4 channels sharing the cores (three channels run as four), each channel gets $8/m$ samples per clock,
spaced by

$$
T_s = \frac{m}{f_\text{ADC}} = 0.8,\ 1.6\ \text{or}\ 3.2\ \text{ns} , \tag{1}
$$

for $m$ = 1, 2 or 4 and $f_\text{ADC} = 1.25$ GSa/s.

The crossing detector (Figure 1) looks at all eight samples of a clock together with the last sample of each channel from the
previous clock. It divides them into four lanes (Figure 2), each covering two consecutive sample intervals of one channel: one
channel has four lanes, two channels have two lanes each, and four channels have one each. A lane reports at most one
crossing per clock and has its own interpolator, to which a pair multiplexer, set by the lane selection, passes the
two samples $v_k$, $v_{k+1}$ that straddle the lane's first crossing. Two crossings at least two sample intervals
apart therefore always
land in different lanes, and both are tagged.

![Figure 1](figures/flow/tt_det_lane4.png)

*Figure 1. The four-lane crossing detector as itemised in Section 6.1: 32 comparators of 12 bits (two thresholds and two re-arm levels per sample), level registers, arming chains and lane selection, with a sample pipeline beside them that feeds the four interpolators. It takes 900 LUTs, 1,400 flip-flops and no DSP slice or block RAM, and crossings at least two sample intervals apart land in different lanes (Section 2). Each lane's pair multiplexer, set by the lane selection, passes the two samples that straddle the lane's first crossing to its interpolator. Script: `scripts_archive/flow_tagging.py`.*

![Figure 2](figures/flow/tt_modes.png)

*Figure 2. How the eight samples of each 6.4 ns clock reach the four lanes in the three channel modes of Eq. (1): one channel with $T_s$ = 0.8 ns feeds all four lanes, two channels with 1.6 ns get two lanes each, and four channels (three run as four) with 3.2 ns get one each. Each lane covers two consecutive sample intervals, counting the last sample of the previous clock, and has its own interpolator, so a channel is tagged at up to 625, 312.5 or 156.25 M events/s (Eq. 15). The plan does not say which intervals go to which lane. Script: `scripts_archive/flow_tagging.py`.*

**Detection with hysteresis.** A rising crossing of the threshold $V$ lies between samples $k$ and $k+1$ of a channel
when $v_k < V \le v_{k+1}$ and the lane is armed. It is armed once the signal has been below a re-arm level $V - H$
since the last rising crossing, so that noise around $V$ does not produce extra events on a slow edge. Falling
crossings have their own threshold and re-arm level (Figure 3). The noise is 4.6 LSB rms per sample (main note Eq. 51), and a
hysteresis $H$ of five times that, about 25 LSB, is a reasonable start.

![Figure 3](figures/flow/tt_det_hyst.png)

*Figure 3. Threshold detection with hysteresis for rising and falling edges, each with its own threshold and re-arm level: a crossing disarms its lane until the signal has been below the re-arm level $V - H$, and with both edges on, the edge bit of the tag records which one fired. A hysteresis $H$ of about 25 LSB, five times the 4.6 LSB rms noise per sample, is the plan's starting value; with both edges, a pulse narrower than $2T_s$ at the threshold can lose one of its two edges (Section 4). Script: `scripts_archive/flow_tagging.py`.*

**Interpolation.** The crossing's position between the two samples follows by linear interpolation,

$$
x = \frac{V - v_k}{v_{k+1} - v_k},\qquad 0 \le x < 1 . \tag{2}
$$

In hardware (Figure 4), the difference $v_{k+1} - v_k$ is normalised by a leading-one shift, its reciprocal is read from a
table of 1,024 entries, and one multiplication forms $x$ to 12 bits. The event time is

$$
t = b\,T_\text{clk} + (k + x)\,T_s , \tag{3}
$$

where $b$ counts clocks from the start and $k$ is the sample's index among the channel's samples in clock $b$ ($-1$
for the last sample of the previous clock). A table indexed by the interval and by the top 9 bits of $x$ then corrects
$t$ for the interpolation's bias and for the cores' timing (Section 3, Eq. 12). As a plain look-up it rounds the
calibrated time to steps of $T_s/512$, 1.56 ps in the one-channel mode or $1.56/\sqrt{12} = 0.45$ ps rms, small beside
the noise term of Section 3.

![Figure 4](figures/flow/tt_interpolator.png)

*Figure 4. The interpolator of one lane as counted in the item table of Section 6.1: the differences, a leading-one shift, a 1,024-entry reciprocal table and one DSP product give $x$ to 12 bits (Eq. 2), and the bias and core table holding $o_c + w_c F_c(x)$ (Eq. 12), loaded by the host, leads to the time word of Eqs. (3) and (4). One lane takes 235 LUTs, 323 flip-flops, 1 DSP slice and 2 BRAM36, and four take 1,450 LUTs and 8 BRAM36; the event data through 8 pipeline stages and the control lump are left out. The top 9 bits of $x$ address the 512 table values per interval, a plain look-up with steps of $T_s/512$ (Section 2); what the 16-bit correction add adds is open (Section 9). Script: `scripts_archive/flow_tagging.py`.*

**The tag.** Times are counted in units of

$$
\tau_0 = \frac{T_\text{clk}}{2^{15}} = \frac{6.4\ \text{ns}}{32{,}768} = 0.195\ \text{ps} , \tag{4}
$$

so that $x$ keeps 12 bits in the one-channel mode, where one sample interval is $2^{12}\tau_0$, and the clock count
fills the upper bits. A 58-bit field rolls over after $2^{58}\tau_0 = 5.6\times10^{4}$ s, i.e. 15.6 hours. Each tag
is one 64-bit word (Figure 5):

| Bits | Field | Meaning |
|---|---|---|
| 63–62 | Type | 00 event; 01 overflow, followed by a word with the number of lost events; 10 heartbeat; 11 marker or status |
| 61–60 | Channel | 1 to 4 |
| 59 | Edge | rising or falling |
| 58 | Snippet | a snippet of this event follows in the preview stream (Section 5) |
| 57–0 | Time | $t/\tau_0$; for an overflow record, the time of the first lost event |

![Figure 5](figures/flow/tt_tag_word.png)

*Figure 5. The 64-bit tag as a row of fields: type, channel, edge and snippet flags and the 58-bit time in units of $\tau_0$ = 0.195 ps (Eq. 4), with the 43-bit clock count in its upper bits. Overflow records are followed by a word with the number of lost events and heartbeats by status words, and the time field rolls over after 15.6 hours. Each tag is 8 B, so the merger's one tag per clock is 156 M tags/s (Section 4). Script: `scripts_archive/flow_tagging.py`.*

Heartbeat records, one per millisecond for example, carry the time even when no events arrive, followed by status
words with each channel's counts of detected and of lost events and the count of dropped snippets (Section 5). They
let the host prove that a quiet interval was quiet and not lost (Section 4).

Figure 6 shows the chain and where the previews branch off.

![Figure 6](figures/tt_block_diagram.png)

*Figure 6. The time tagger and its edge previews. Middle row: the tagging path, which sees every sample; the merger,
which never stalls, also drives the AUX OUT pulse. Top: the scope's own blocks, kept in the same image (preview P3).
Bottom: the delay lines of the raw samples, tapped before the optional CFD, one for the snippets of selected events
(preview P1) and one for the equivalent-time edge map (preview P2); the histograms; and the host. P1 takes each
selected event from the detection and a copy of its tag from the interpolators, and sets the snippet bit in that tag
when its FIFOs have room for the snippet (Section 5). Solid arrows carry samples or tags; the dashed line is read by the host through the DMA. Script:
`scripts_archive/tt_block_diagram.py`.*

## 3. How precise the tags can be

Why it matters: the precision decides what the tagger is good for and how the input should be conditioned. Three
effects set it: the ADC's noise, the bias of the interpolation, and the sample clock.

**The noise term.** Each sample carries noise $n_k$ of rms $\sigma_v$. Differentiating Eq. (2) gives
$\partial x/\partial v_k = -(1-x)/(v_{k+1}-v_k)$ and $\partial x/\partial v_{k+1} = -x/(v_{k+1}-v_k)$. With
$v_{k+1} - v_k = S\,T_s$ for an edge of slope $S$ (in LSB per second), and a correlation $\rho$ between the noise of
neighbouring samples, the timing error $T_s\,\delta x$ has the rms

$$
\sigma_t(x) = \frac{\sigma_v}{S}\sqrt{(1-x)^2 + x^2 + 2\rho\,x(1-x)} . \tag{5}
$$

Events fall at random $x$, uniform on $[0, 1)$. Averaging the variance over $x$, with
$\langle (1-x)^2 + x^2 \rangle = 2/3$ and $\langle 2x(1-x) \rangle = 1/3$, gives the noise term

$$
\sigma_t = \frac{\sigma_v}{S}\sqrt{\frac{2 + \rho}{3}} , \tag{6}
$$

i.e. $0.816\,\sigma_v/S$ for independent samples ($\rho = 0$) and $\sigma_v/S$ for fully correlated ones. Where the
noise lies between the two limits depends on its bandwidth; the main note places its origin after the range gain, in
the ADC or its driver (Section 5.13).

For a front end with a Gaussian step response of bandwidth $B$, the 10–90 % rise time is $t_r = 0.339/B$, and $t_r$
spans 2.563 standard deviations of the Gaussian. The slope at the 50 % point of an edge of height $A$ is then

$$
S = \frac{2.563\,A}{\sqrt{2\pi}\,t_r} = 1.02\,\frac{A}{t_r} . \tag{7}
$$

For $B = 250$ MHz, $t_r = 1.356$ ns. An edge of 80 % of full scale, $A = 0.8 \times 4096 = 3{,}277$ LSB, has
$S = 1.02 \times 3{,}277/1.356\ \text{ns} = 2{,}471$ LSB/ns, and with $\sigma_v = 4.6$ LSB Eq. (6) gives

$$
\sigma_t = 0.816 \times \frac{4.6\ \text{LSB}}{2{,}471\ \text{LSB/ns}} = 1.5\ \text{ps}\quad (\rho = 0),\qquad
1.9\ \text{ps}\quad (\rho = 1) . \tag{8}
$$

Full scale is 8.74 divisions (main note Section 5.10), so this is an edge of about 7 divisions. The interpolation
uses the chord between two samples 0.8 ns apart rather than the tangent; on this edge the chord's slope is 0.912 of
the tangent's, which raises 1.5 ps to 1.7 ps. The numerical model behind Figure 7 samples the edge at every phase and
averages $\sigma_t^2$ over them; it gives 1.8 ps. The table collects the model's results.

| Case | Bias before calibration, max / rms (80 % edge) | Noise term at 100 / 80 / 30 / 10 / 3 % of full scale |
|---|---|---|
| 1 channel, 1.25 GSa/s, 250 MHz | 28.0 / 20.1 ps | 1.4 / 1.8 / 4.8 / 14.5 / 48.2 ps |
| 1 channel, 1.25 GSa/s, 125 MHz model | 7.3 / 5.2 ps | 2.5 / 3.2 / 8.5 / 25.5 / 84.9 ps |
| 2 channels, 625 MSa/s, 250 MHz | 185.6 / 133.0 ps | 2.0 / 2.6 / 6.8 / 20.4 / 68.0 ps |
| 4 channels, 312.5 MSa/s, 20 MHz limit | 12.0 / 8.6 ps | 15.5 / 19.4 / 51.7 / 155.0 / 516.6 ps |

![Figure 7](figures/tt_precision.png)

*Figure 7. Timing precision of interpolated crossings on the DHO's samples, for edges with a Gaussian step response
and the threshold at 50 % of the edge. (a) Systematic error of linear interpolation against the crossing's position
$x$ between two samples, before calibration, for an edge of 80 % of full scale. (b) The noise term of Eq. (6), the
timing noise from the ADC, against the edge's height, rms over $x$, for 4.6 LSB of independent noise per sample.
Script: `scripts_archive/tt_precision.py`.*

What the table shows:
- **The noise term is small for large edges**: 1.4–1.8 ps at 80–100 % of full scale with 250 MHz. It grows as $1/A$,
  to 14.5 ps at 10 % of full scale, so the vertical range should be set for edges that fill most of the screen. On the
  125 MHz model the edge is twice as slow and the noise term twice as large.
- **In the two-channel mode the bias grows tenfold.** The noise term barely changes (2.6 ps at 80 %), but the bias
  reaches 186 ps because the spacing of 1.6 ns exceeds the rise time of 1.36 ns, and the chord no longer follows the
  edge. Calibration removes a bias of that size only as long as the edge's shape stays the same.
- **The four-channel mode needs a slow edge.** With 3.2 ns between samples and the 20 MHz limit, the bias is 12 ps but
  the noise term rises to 19 ps at 80 %. A filter of about 50–60 MHz would sit between the two cases.

The Moku:Pro's time and frequency analyser works on sampled data in the same way. Its specification gives four
analysers, a maximum interval rate of 156.25 MHz, less than 20 ps rms of jitter, interval histograms of up to 1,024
bins at least 0.78 ps wide, and an optimum edge time of 6 ns. It recommends a 60 MHz analog filter in front (Figure 8), since
faster edges bias the result strongly (Moku:Pro specifications v26-0817, p. 64). That is the effect of the second and
third rows; this plan removes the bias by calibration instead of slowing every edge.

![Figure 8](figures/flow/tt_bias_filter.png)

*Figure 8. Two ways to deal with the bias of linear interpolation on fast edges. The Moku:Pro's time and frequency analyser recommends a 60 MHz analog filter in front of its four sampled-data analysers (less than 20 ps rms, histograms of up to 1,024 bins at least 0.78 ps wide, optimum edge time 6 ns), whereas this plan keeps the full bandwidth and removes the bias with code-density tables (Eqs. 9–12). The plan rejects the filter route, since it removes the bias by calibration instead of slowing every edge (Section 3). Script: `scripts_archive/flow_tagging.py`.*

**The bias and its calibration.** Linear interpolation on a curved edge errs by an amount that depends on $x$
(Figure 7a) and on the edge's shape relative to $T_s$. A code-density calibration (Figure 9) removes it, the method used for
tapped-delay-line TDCs. If the events arrive at times unrelated to the sample clock, their true position $u$ within
the interval is uniform on $[0, 1)$. The measured $x$ is a monotonic function of $u$, so the fraction of events with
a measured value below $x$ equals $u$:

$$
u = F(x) = P(X \le x) . \tag{9}
$$

The empirical cumulative distribution of the measured $x$ is thus the correction itself. From $N$ events it has the
standard deviation $\sqrt{F(1-F)/N}$, at most $1/(2\sqrt{N})$ of an interval, so

$$
\sigma_F \le \frac{T_s}{2\sqrt{N}} = \frac{0.8\ \text{ns}}{2\sqrt{10^{6}}} = 0.40\ \text{ps} . \tag{10}
$$

The eight cores add a second effect. In the one-channel mode, the eight intervals of a clock lie between different
pairs of cores. Timing skews between the cores make their true widths $w_c$ unequal, and each interval has its own
bias curve $F_c$. With events unrelated to the clock, interval $c$ receives the fraction $N_c/N = w_c/T_\text{clk}$ of
them. Its width and the standard deviation of that width are

$$
w_c = T_\text{clk}\,\frac{N_c}{N},\qquad \sigma_w = T_\text{clk}\sqrt{\frac{p(1-p)}{N}} =
6.4\ \text{ns}\sqrt{\frac{(1/8)(7/8)}{10^{7}}} = 0.67\ \text{ps} , \tag{11}
$$

with $p = 1/8$; $10^{6}$ events give 2.1 ps. The calibrated time replaces Eq. (3) by

$$
t = b\,T_\text{clk} + o_c + w_c\,F_c(x),\qquad o_c = \sum_{c' < c} w_{c'} , \tag{12}
$$

where $o_c$ is the start of interval $c$ within the clock. Each lane's table stores $o_c + w_c F_c(x)$ for its two
intervals, at 512 values of $x$ each (Section 6). In the two- and four-channel modes each channel's samples come from
four or two cores, and the same holds per channel. The calibration also absorbs the cores' residual offsets, for
edges of the calibrated shape and height. After matching, the cores' means still spread by about 1.3 codes (main
note Section 5.8), which shifts crossings by $1.3/2{,}471$ ns, i.e. 0.5 ps, on the 80 % edge, but by about 4 ps on a
10 % edge.

![Figure 9](figures/flow/tt_code_density.png)

*Figure 9. Code-density calibration (Eqs. 9–12): events unrelated to the sample clock give, per interval, the histogram and cumulative distribution of the measured $x$, which is the bias curve $F_c$, and the counts $N_c$ give the widths $w_c$ and starts $o_c$ of the eight cores' intervals; the host loads $o_c + w_c F_c(x)$ at 512 values of $x$ into each lane's table. $10^{6}$ events bound the curve error by 0.40 ps (Eq. 10), and $10^{7}$ events, 10 s at $10^{6}$ events/s, give 0.13 ps on the curves and 0.67 ps on the widths (Eq. 11; Section 7). The plan does not say whether the histogram of $x$ is built in the FPGA or by the host, or how the uncorrected $x$ reaches it; the figure draws it as software. Script: `scripts_archive/flow_tagging.py`.*

Where events are synchronous to the sample clock, from a source locked to the same reference for example, Eq. (9)
fails because $u$ is no longer uniform. The bias curve can then be computed (Figure 10) from the edge's measured shape in the
preview (Section 5), or the calibration done with an asynchronous source of the same edge shape (Figure 11).

![Figure 10](figures/flow/tt_sync_shape.png)

*Figure 10. Calibration for events synchronous to the sample clock, where Eq. (9) fails because the true positions are no longer uniform: the bias curve is computed from the edge's shape measured in the preview, with the edge map's mean edge as the template (Section 5), and loaded into the lane tables. The plan gives this as one of two alternatives and states no accuracy for it. Script: `scripts_archive/flow_tagging.py`.*

![Figure 11](figures/flow/tt_sync_async_source.png)

*Figure 11. The second alternative for events synchronous to the sample clock: the code-density calibration of Eqs. (9)–(12) is done with an asynchronous source of the same edge shape, and the stored lane tables are then used for the synchronous signal. The calibration holds only for edges of the calibrated shape and height (Section 3). Script: `scripts_archive/flow_tagging.py`.*

**The sample clock.** The 1.25 GHz sample clock comes from the LMX2582 (main note Section 2.2), and its jitter adds
directly. It is not known. The one hint is the noise that appears at 50 MHz in OOS's test with the built-in
generator: about 50 ps rms if read as jitter, but it may come from the generator rather than from the sample clock
(main note Section 5.13). Two channels timed against each other share the clock, so in a start–stop interval
$\Delta t$ only the clock's phase change over $\Delta t$ remains; slow wander cancels. The total (Figure 12) is

$$
\sigma_\text{tot}^2 = \sigma_t^2 + \sigma_\text{clk}^2(\Delta t) + \sigma_\text{cal}^2 , \tag{13}
$$

with $\sigma_\text{clk}(\Delta t)$ the clock's contribution to an interval $\Delta t$ and $\sigma_\text{cal}$ what
remains after Eqs. (10)–(12). Step 0 of Section 8 measures $\sigma_\text{clk}$ before any gateware is written.

![Figure 12](figures/flow/tt_error_budget.png)

*Figure 12. The timing error as three contributions added in quadrature (Eq. 13): the noise term from 4.6 LSB of ADC noise on the edge's slope (Eqs. 5–8), 1.5–1.9 ps for an 80 % edge at 250 MHz; the sample clock's term $\sigma_\text{clk}(\Delta t)$, of which only the change over $\Delta t$ remains when two channels share the clock; and the calibration residual $\sigma_\text{cal}$. The clock's jitter is unknown, and if it were near the 50 ps that the 50 MHz test allows, it would exceed everything else by an order of magnitude; Step 0 (Section 8) settles it. Script: `scripts_archive/flow_tagging.py`.*

**Pulses of varying height.** A fixed threshold crosses a smaller pulse later, which is called walk. A CFD (Figure 13) removes it
by timing the zero crossing of

$$
y_k = f\,v_k - v_{k-D} , \tag{14}
$$

the pulse scaled by a fraction $f$ minus itself delayed by $D$ samples. For pulses of one shape, $y$ crosses zero at
the same point whatever their height. The interpolator then works on $y$ with the threshold at zero, and the lane is
armed when $v$ exceeds an arming level. This costs one multiplier per sample and a history of past samples. With
$P = 8/m$ samples of a channel per clock, the sample $D$ places before position $p$ of a clock lies at position
$(p - D) \bmod P$ of the same channel, $\lceil (D - p)/P \rceil$ clocks back, or in the same clock if $D \le p$. For a
given $D$ this map from $p$ to $(p - D) \bmod P$ is one-to-one, so each position's delayed sample comes from one
position at one fixed delay. A delay line per position of the clock's eight samples, tapped where the host sets it,
and an 8:1 selection per position therefore give $v_{k-D}$ in every channel mode and for every $D$ (Section 6.1).
Delays of $D$ = 1 to 16 samples, i.e. 0.8–12.8, 1.6–25.6 and 3.2–51.2 ns in the one-, two- and four-channel modes,
need 2, 4 and 8 clocks of history besides the current clock, well within the 32 clocks that the delay lines reach.
The fraction $f$ is open (Section 9). Alternatively (Figure 14), software can correct the walk from the pulse height,
which the snippets of Section 5 provide for a subset of events.

![Figure 13](figures/flow/tt_cfd.png)

*Figure 13. The optional constant-fraction discriminator (Eq. 14): a delay line per position of the clock's eight samples, tapped where the host sets it, and an 8:1 selection per position give the delayed samples $v_{k-D}$, eight products in DSP slices form $y_k = f\,v_k - v_{k-D}$, an input switch chooses $v$ or $y$, and the detector times the zero crossing of $y$, with the lane armed when $v$ exceeds an arming level. It takes 650 LUTs, 1,000 flip-flops and 8 DSP slices, one multiplier per sample (Section 6.1), and T2 with it fits at 78 % of the LUTs (Section 6.2). Every delay from $D$ = 1 to 16 samples is available in every channel mode (0.8–12.8, 1.6–25.6 and 3.2–51.2 ns in the one-, two- and four-channel modes); $f$ is open (Section 9). Script: `scripts_archive/flow_tagging.py`.*

![Figure 14](figures/flow/tt_walk_software.png)

*Figure 14. Walk corrected in software instead of by a CFD: the fixed-threshold tags with walk are corrected from the pulse height read off the snippets (Section 5). The plan offers this as the alternative to the CFD, but it covers only the subset of events that have snippets. Script: `scripts_archive/flow_tagging.py`.*

## 4. What gap-free means here, and where it ends

Why it matters: gap-free tagging is the reason to build a tagger in the FPGA at all. The stock scope (Figure 15) records, stops
and then reads (main note Section 2.3, item 1), so it is blind between records.

![Figure 15](figures/flow/tt_stock_cycle.png)

*Figure 15. The stock scope's acquisition cycle: it triggers, records into DDR3, stops and reads the record over PCIe before it re-arms, so it is blind between records (main note Section 2.3, item 1). The plan rules this out as a way to tag without gaps and builds the tagger in the FPGA instead; Step 0 (Section 8) still uses the stock segmented records to measure the precision. Script: `scripts_archive/flow_tagging.py`.*

**Detection never stops.** The detector and the interpolators are pipelines that take a new clock of samples every
6.4 ns and hold no state that needs a pause. Each lane tags one crossing per clock, so a channel can be tagged at up
to

$$
R_\text{det} = \frac{4}{m}\,f_\text{clk} = 625,\ 312.5\ \text{or}\ 156.25\ \text{M events/s} \tag{15}
$$

for $m$ = 1, 2 or 4, far above any rate the output can carry. Two crossings closer than two sample intervals can share a lane; the second
is then lost, and counted by the merger's lost-event counter of that channel, which the heartbeats report
(below). For events arriving at random at a rate $R$ on one channel, a lane's window of $2T_s$
holds a Poisson number of them with mean $\lambda = 2RT_s$, and the fraction lost is

$$
\eta = 1 - \frac{1 - e^{-\lambda}}{\lambda} \approx \frac{\lambda}{2} = R\,T_s . \tag{16}
$$

That is 0.08 % at $10^{6}$ events/s and 0.8 % at $10^{7}$ events/s in the one-channel mode ($T_s = 0.8$ ns), and
0.32 % and 3.1 % in the four-channel mode ($T_s = 3.2$ ns). A detector whose own dead time exceeds $2T_s$, such as a
single-photon avalanche diode with its tens of nanoseconds, loses nothing here. With both edges enabled, a pulse
narrower than $2T_s$ at the threshold can lose one of its two edges in the same way.

**Where it ends: the output.** Tags of 8 bytes leave the merger (Figure 16) at one per clock, i.e. 156 M tags/s, and then pass
the links of the main note's Section 5.7. A link of throughput $\Gamma$ carries

$$
R_\text{tag} = \frac{\Gamma}{8\ \text{B}} \tag{17}
$$

tags per second:

| Stage | Throughput | Tags per second |
|---|---|---|
| Merger in the FPGA | one tag per clock | 156 M |
| PCIe Gen2 ×2 into the RK3399's RAM, at 5 GT/s | 575 MiB/s, measured with the maintainer's test image | 75 M |
| PCIe Gen2 ×4 into the RK3399's RAM, at 5 GT/s | 752 MiB/s, measured likewise | 99 M |
| PCIe ×4 at 2.5 GT/s, the speed set since 3 December 2026 | 821–865 MB/s at most, estimated below from the packet overhead | 103–108 M |
| PCIe ×2 at 2.5 GT/s, the stock image's link | 410–432 MB/s at most, estimated likewise | 51.3–54.1 M |
| Front USB-A to a USB stick | 35–40 MB/s if the port is USB 2, the main note's estimate | 4.4–5.0 M |
| Rear USB device port to a PC | 14.4 MB/s, measured over USBTMC | 1.8 M |
| Ethernet | 11.7 MB/s, measured over SSH | 1.46 M |

![Figure 16](figures/flow/tt_merge_tb.png)

*Figure 16. The merger and time base as itemised in Section 6.1: a time-ordered merge of the four lane FIFOs (512 × 64 bit each) at one tag per clock, heartbeats carrying the 43-bit clock count and the counts of detected and lost events, overflow records from the lanes' lost-event counters and from the elastic FIFO's drops, the AUX OUT logic, an elastic FIFO of 1,024 × 64 bit before the DMA, and 16 host registers. It takes 1,500 LUTs, 2,300 flip-flops and 2 BRAM36, and its 156 M tags/s exceed every link of the table above. The merger never stalls: when the link falls behind, the elastic FIFO drops the event tags it cannot take, the merger counts them per channel and marks them with an overflow record, and the histograms and the AUX OUT logic, which compares the clock counts of chosen channels' events on the same output with a window of $W$ clocks, still see every tag (Section 4). Script: `scripts_archive/flow_tagging.py`.*

The RK3399 has about 4 GB of RAM (main note Section 2.2). A ring buffer of 1 GiB holds $2^{30}/8 = 134$ M tags:
1.8 s at the 575 MiB/s measured on two lanes at 5 GT/s, 1.2–1.3 s at the 103–108 M tags/s that four lanes allow
at 2.5 GT/s (Section 4), or 134 s at $10^{6}$ tags/s. The tagger (Figure 17) is therefore gap-free at any sustained rate
up to what the destination takes, about 1.5–5 M tags/s to a PC or a USB stick, and 75–99 M tags/s into RAM for
bursts of seconds, provided the software keeps up. The FPGA's FIFOs hold
$4\times512 + 1{,}024 = 3{,}072$ tags in all, but since the merger never stalls, only the elastic FIFO's 1,024 take up
a burst above the link rate. Against the ×2 link, which drains $575 \times 2^{20}\ \text{B/s} / 8\ \text{B} = 75.4$ M
tags/s, the merger's full rate of 156.25 M tags/s fills it at 80.9 M tags/s, i.e. within
$1{,}024 / 80.9\ \text{M/s} = 12.7$ µs. The lane FIFOs fill only when the detected rate exceeds one tag per clock.

Both PCIe rates were measured at 5 GT/s. Linux drives the RK3399's PCIe controller at 2.5 GT/s only since commit
84d08ff902f1 (written on 16 June and committed on 13 October 2026). Rockchip had warned of a possible "catastrophic failure" at 5 GT/s, and
the RK3399 data sheet (Rev 2.1, 2020) lists only 2.5 GT/s per lane and direction, with four lanes at most (p. 24),
and characterises its PCIe PHY only at that rate (Table 3-15, p. 73). Since 3 December 2026 OOS requests the same speed in the DHO's
device tree on every boot and keeps the request for four lanes (dekajoule/oos pull request #793, commit 0dc97c1e,
which closed issue #769). On a DHO924S the stock FPGA image's endpoint advertised 5.0 GT/s on two lanes at most, so
the stock link trained 2.5 GT/s ×2, as it also did on a DHO804 after a cold start, with no DMA timeouts
(comment on #793, 4 December 2026); the tagger's endpoint has to advertise four lanes to train 2.5 GT/s ×4.
At 2.5 GT/s with 8b/10b coding a lane carries $2.5\ \text{GT/s} \times 8/10 / 8\ \text{bit} = 250$ MB/s in each direction, so four lanes carry
1000 MB/s and two 500 MB/s. Each posted write of $P$ payload bytes adds $h$ = 20–28 bytes of framing, sequence
number, a 3- or 4-word header, LCRC and an optional ECRC, so at most $P/(P + h)$ of that is data. Both ends are set
to $P$ = 128 bytes (main note Section 5.5), which gives 82.1–86.5 % before the acknowledgement and flow-control
packets.
- *Four lanes* leave 821–865 MB/s, i.e. 103–108 M tags/s by Eq. (17). That is only 4–10 % above the 788.5 MB/s
  (752 MiB/s) measured at 5 GT/s, so whether 99 M tags/s survives at 2.5 GT/s needs a measurement.
- *Two lanes* leave 410–432 MB/s, i.e. 51.3–54.1 M tags/s, below the 75 M measured at 5 GT/s. The elastic FIFO
  then fills within $1{,}024 / (156.25 - 51.3)\ \text{M/s} = 9.8$ µs.

With 256-byte payloads, which would need a larger maximum payload size than the stock set-up uses, the ceilings
would rise to 914 and 457 MB/s.

The tagger is the design that would gain most from 5 GT/s, which we shall try when we develop our own fork of OOS
(`Own_images_organisation_plan.md`, Section 10). Its merger delivers up to
$156.25\ \text{M/s} \times 8\ \text{B} = 1250$ MB/s, above the 821–865 MB/s of four lanes at 2.5 GT/s. Four lanes
at 5 GT/s carry 2000 MB/s raw, about 1640–1730 MB/s of data on the same basis, i.e. 205–216 M tags/s. They would
take the merger's full rate only if the RK3399's memory path and our DMA engine both sustain 1250 MB/s. Otherwise
the link carries the lower of 1640–1730 MB/s and what the host side sustains, which so far is known only to be at
least the 788.5 MB/s measured, and the trial is to find it.
Until a soak test at 5 GT/s with a check of every word has passed on the unit, the rates of this plan stay those
of 2.5 GT/s.

The design does not change, since the merger never stalls and the overflow records count what the link drops
(`scripts_archive/pcie_gen1_budget.py`).

![Figure 17](figures/flow/tt_buffering.png)

*Figure 17. Buffering from the merger to the destinations (Eq. 17): the merger never stalls, so a burst above the link rate fills the elastic FIFO, 1,024 of the FPGA's $4\times512 + 1{,}024 = 3{,}072$ tags, within 12.7 µs at the merger's full rate against the ×2 link's 75.4 M tags/s; PCIe Gen2 ×2 or ×4 carries 75 or 99 M tags/s into a 1 GiB ring of 134 M tags in the RK3399's RAM, and the onward routes take 4.4–5.0 M tags/s to a USB stick (if the port is USB 2), 1.8 M tags/s to a PC over the rear USB port and 1.46 M tags/s over Ethernet. The tagger is gap-free at any sustained rate up to what the destination takes, about 1.5–5 M tags/s, and at 75–99 M tags/s for bursts of seconds, provided the software keeps up (Section 4). Script: `scripts_archive/flow_tagging.py`.*

**Losses are marked, not hidden.** The merger never stalls: it takes one tag per clock from the lane FIFOs whatever
the link does. A lane's FIFO therefore fills only when the detected rate exceeds one tag per clock; its lost-event
counter then runs, and an overflow record follows as soon as there is room, with the time of the first lost event and
the count (Figure 18). When the link or the host falls behind and the elastic FIFO is full, the elastic FIFO drops the
event tags it cannot take, and the merger counts them and marks them with an overflow record in the same way;
overflow records and heartbeats wait for room rather than being dropped. The merger's counters, one pair per channel,
count every crossing that the detector finds and every loss: the lane-sharing losses of Eq. (16), the lane FIFOs'
losses and the elastic FIFO's drops. Heartbeats carry these counts. For any interval, the host can therefore check
that the tags received plus the losses reported equal the events detected, and so know which intervals are complete.
The FPGA's histograms (Figure 19) are filled at the merger's output, before the elastic FIFO and the DMA, and so is
the AUX OUT logic of the merger, which pulses for each coincidence of events on chosen channels. Both see every
detected event up to 156 M events/s even when the link drops tags.

**What the histograms count.** Each of the three histogram units takes a start channel and a stop channel, each with
its edge, set by the host, and counts the delays $\tau = t_\text{stop} - t_\text{start}$ of the pairs it forms. The
two start–stop units pair each stop with the most recent start, which each of them holds in a 58-bit register. With a
laser's sync as the start and a detector as the stop, this is the histogram of time-correlated single-photon
counting. They take one stop per clock, the most the merger delivers, and so miss none. The cross-correlation unit
pairs each stop with every earlier start within its range, as a $g^{(2)}$ measurement between two detectors needs. It
keeps the last 64 starts in the history, and for each stop a pair walker reads the history backwards from the newest
start before the stop, one start per clock, and counts each pair until $\tau$ leaves the range. In every unit the bin index is
$\tau/\tau_0$ shifted right by $s$ places, with $s$ = 0 to 15 set by the host, and a pair counts if the index is below
4,096. With $\tau_0$ of Eq. (4), the bin width and the range are

$$
\Delta\tau = 2^{s}\,\tau_0 = 0.195\ \text{ps to}\ 6.4\ \text{ns} ,\qquad
\tau_\text{max} = 4{,}096\,\Delta\tau = 0.8\ \text{ns to}\ 26.2\ \mu\text{s} . \tag{18}
$$

Bins finer than about 1.5 ps ($s < 3$) only sample the timing noise of Section 3 more finely. The range starts at
$\tau = 0$, so a $g^{(2)}$ measurement, which needs both signs of the delay, puts zero delay inside the range with a
longer cable to the stop's input, as is usual in start–stop timing.

The cross-correlation unit counts every pair only while its history holds every start within the range before a stop
and its walker keeps up. For starts and stops arriving at random at the rates $R_\text{start}$ and $R_\text{stop}$, a
stop finds on average $R_\text{start}\,\tau_\text{max}$ starts in range and occupies the walker for that many clocks
plus $c \approx 4$ for the memory read, the difference and the range check, a design estimate. The two conditions are

$$
R_\text{start}\,\tau_\text{max} \ll 64 ,\qquad
R_\text{stop}\left(R_\text{start}\,\tau_\text{max} + c\right) < f_\text{clk} . \tag{19}
$$

For two detectors at $10^{7}$ events/s each and $s = 7$, i.e. bins of 25 ps and a range of 102 ns, a stop finds
$10^{7}\ \text{s}^{-1} \times 102\ \text{ns} = 1.0$ start in range on average, and the walker is busy for
$10^{7}\ \text{s}^{-1} \times (1.0 + 4) = 5.0\times10^{7}$ of its $1.56\times10^{8}$ clocks per second, a fraction
$\rho = 0.32$. A FIFO of $K = 16$ stops in front of the walker takes up the randomness of the arrivals; as an order of
magnitude for a queue with random arrivals, it overflows for about $\rho^{K} \approx 10^{-8}$ of the stops. With
$s = 15$, the full range of 26 µs, the same rates put 262 starts in range, four times what the history holds. Neither
loss is hidden: the unit counts the stops skipped at a full FIFO and the walks that the history cut short, and the
host reads both counts with the histogram.

**The coincidence pulse on AUX OUT.** The merger keeps the clock count of each channel's latest event. When a tag of
a chosen channel arrives, it compares the tag's clock count with those of the other chosen channels, and if each
differs by at most $W$ clocks, with $W$ = 0 to 255 set by the host, it gives a pulse on AUX OUT. Because the test uses
whole clocks, two events $\Delta$ apart always coincide for $\Delta < W\,T_\text{clk}$, never for
$\Delta \ge (W + 1)\,T_\text{clk}$, and in between with a probability of $1 - (\Delta/T_\text{clk} - W)$ that
depends on where the events fall within their clocks. The window thus reaches up to 1.6 µs, and its edges are one
clock, 6.4 ns, wide; exact coincidences come from the tags on the host or from the histograms. The pulse leaves once
the later event has passed the detector, its interpolator, its lane FIFO and the merger, so its latency is that of
the pipelines, longer when tags queue in a burst. Step 4 measures it (Section 8).

![Figure 18](figures/flow/tt_records.png)

*Figure 18. The records that travel beside the event tags (Section 2): heartbeats from the time base, followed by status words, scope-trigger markers in T1–T3, and overflow records from a full lane FIFO or the full elastic FIFO with the time of the first lost event, followed by a count word, all merged into one time-ordered stream. The host checks that the tags received plus the losses reported equal the events detected, so losses are marked, not hidden, and a quiet interval can be proven quiet (Section 4). Heartbeats and overflow records wait for room in the elastic FIFO, and the heartbeats' counts include the lane-sharing losses, which have no overflow record. The plan gives one heartbeat per millisecond only as an example. Script: `scripts_archive/flow_tagging.py`.*

![Figure 19](figures/flow/tt_histograms.png)

*Figure 19. The histograms and the coincidence output as itemised in Section 6.1: three units, each with a 58-bit difference, a binning shifter and a 32-bit increment with forwarding into 4,096 × 32-bit bins, and rate counters, all fed from the merger's output before the elastic FIFO, beside the AUX OUT pulse for coincidences, which reads the same output but is counted in the merger and time base (Figure 16). The two start–stop units pair each stop with the latest start; the cross-correlation unit pairs each stop with every start in range from its history of 64 starts, read by a pair walker behind a FIFO of 16 stops. The bins are $2^{s}\tau_0$ wide, 0.195 ps to 6.4 ns, for ranges of 0.8 ns to 26.2 µs (Eq. 18), and AUX OUT pulses when the clock counts of the chosen channels' latest events lie within $W$ = 0–255 clocks. They take 1,800 LUTs and 13 BRAM36 and see every detected event up to 156 M events/s even when the link drops tags; the cross-correlation counts every pair within the limits of Eq. (19) and counts its losses beyond them (Section 4). Script: `scripts_archive/flow_tagging.py`.*

**A delay generator (option).** The tagger already knows when each edge crossed its threshold, to 0.195 ps of
resolution and a few picoseconds of noise for large fast edges (Eqs. 4 and 8), and the image already drives
`AUX OUT`. Adding a set delay turns it into a digital delay generator: an output edge at a set time after a chosen
input edge, after a coincidence, after every $N$-th trigger, or from an internal rate generator. Pump–probe set-ups,
gated detectors and pulsed lasers use exactly this. The DHO has two outputs that can carry it: `AUX OUT`, one FPGA
output behind a 3.3 V buffer on every model, whose edge speed has not been measured (main note Section 5.12), and
`AFG OUT` on the S models, the AD9744 DAC at 156.25 MSa/s behind a reconstruction filter flat to 60 MHz and 3 dB down
at 91 MHz (main note Sections 5.5 and 5.11).
- *The trigger is taken before the lane FIFOs.* The coincidence pulse above waits for the merger, so its latency grows
  when tags queue. The delay generator instead takes the first event of each clock straight from the selected
  channel's interpolators, so its latency is that of fixed pipelines: the detector's two sample stages and the
  interpolator's eight event stages (Section 6.1), and the delay unit's addition, queue and comparison, about seven
  more, some 17 clocks or $17 \times 6.4\ \text{ns} = 109$ ns. The ADC's own latency, the capture and the output
  stage add to that and are not known. Their sum is the insertion delay, the shortest delay that can be set. For a
  periodic trigger, a shorter delay can be set as the delay plus one period, counted from the previous edge. One
  trigger is taken per clock; further edges in the same clock are counted as skipped.
- *The delay and the queue.* The tag's 58-bit time, a 43-bit clock count and the 15-bit fine time of Eq. (4), plus the
  set delay gives the output time. It waits in a queue of 512 pending times, one BRAM36, and fires when the
  free-running clock count reaches it. Delays run from the insertion delay up to the 43-bit count's wrap,
  $2^{43}/156.25\ \text{MHz} = 56{,}295$ s or 15.6 h. Up to 512 outputs can be pending, so the trigger rate times the
  delay must stay below 512, e.g. 512 k/s at 1 ms; beyond that, triggers are counted as skipped. A prescaler (every
  $N$-th trigger), a burst of $N$ pulses at a set period, a width counter and an internal rate generator complete it.
- *Placing the edge.* The queue says in which clock the edge falls, and the fine time says where within it. There are
  four ways to use that (Figures 20, 21, 22 and 23):
  - *`AUX OUT` on the clock grid.* The edge waits for the next clock. Against an input at a random phase, the error is
    uniform over the grid $\Delta$, so it has the rms value
    $\sigma_q = \Delta/\sqrt{12} = 6.4\ \text{ns}/\sqrt{12} = 1.85$ ns. That is enough for gates and slow triggers.
  - *`AUX OUT` through an output serializer.* Every I/O pin of the Zynq has an 8-bit serializer (AMD DS190, p. 18).
    Run 8:1 at 1.25 Gb/s it places the edge on a grid of 0.8 ns, $\sigma_q$ = 0.23 ns, and run 4:1 on one of 1.6 ns,
    0.46 ns. Finer steps from output delay elements are not available: DS190 offers them for only some outputs
    (p. 18), and the XC7Z015 has only high-range I/O, 150 pins and no high-performance ones (Table 2, p. 4), whereas
    the output delays sit in the high-performance banks (AMD's 7-series SelectIO guide, not re-read here). Whether the
    pin's bank and the unknown speed grade allow the 8:1 rate, and how fast the 3.3 V buffer's edge is, are open.
  - *The AFG DAC with a fractional-delay edge* (S models). The fire starts a pre-computed edge, 8 samples or 51.2 ns
    long and shaped so that its spectrum stays in the filters' flat band, so that it rises in about 10 ns without
    ringing. It is read from a table of 256 sub-clock phases, a grid of $6.4\ \text{ns}/256 = 25$ ps or
    $\sigma_q$ = 7.2 ps, and interpolated between neighbouring phases with one DSP slice, so that the 15-bit fine time
    is used to its last bit. With the slope of Eq. (7), the analog chain's noise $\sigma_a$ moves an edge of amplitude
    $A$ and 10–90 % rise time $t_r$ by $\sigma_\text{out} = \sigma_a t_r/(1.02\,A)$, which stays below 10 ps for
    $A$ = 1 V and $t_r$ = 10 ns if $\sigma_a < 1.0$ mV; that noise has not been measured. The DAC's clock is derived from the sample clock (main note
    Section 5.5), so the output keeps a fixed phase to the input's samples. Amplitude and shape are free, and an
    external fast comparator turns the edge into a sharp logic edge where one is needed.
  - *Both outputs from one queue,* a fast logic edge on `AUX OUT` and a finely placed analog edge on `AFG OUT`.
- *The jitter in total.* The output edge's rms deviation from its set time is
  $\sqrt{\sigma_t^2 + \sigma_q^2 + \sigma_\text{clk}^2 + \sigma_\text{out}^2}$, with the tag's $\sigma_t$ of Eq. (6),
  the grid's $\sigma_q$, the sample
  clock's $\sigma_\text{clk}$ over the delay (Eq. 13) and the output stage's $\sigma_\text{out}$. On `AUX OUT` the
  grid dominates; on the DAC the tag, the clock and the analog noise remain.
- *Timing between channels.* Each path between a connector and the logic has its own delay: $d_c$ for input channel
  $c$ (front end, cable and the ADC core and lane it lands on) and $d_\text{out}$ for the output (the buffer, or the
  DAC chain). The tags give the $d_c$ only up to a common constant: the skew calibration of Section 7 (item 3) gives
  their differences, to the residual $\sigma_\text{cal}$ of Eq. (13).
  - *A delay from connector to connector.* An edge at channel A's connector at $t_A$ is tagged at $t_A + d_A$, and the
    output leaves its connector at $t_A + d_A + D + d_\text{out}$, with $D$ the delay set in the FPGA. The delay at
    the connectors is therefore $D + d_A + d_\text{out}$, so the FPGA must be given
    $D = D_\text{set} - (d_A + d_\text{out})$. The loop-back of Step 4 measures that sum. Tagged on channel B, the output gives
    $t_B - t_A = D + d_\text{out} + d_B$; subtracting the calibrated skew $d_B - d_A$ leaves $D + d_A + d_\text{out}$,
    the delay at the connectors. One loop-back per output and the skews then give the insertion delay
    $d_c + d_\text{out}$ for every trigger channel $c$, and for a trigger from one channel the host folds it into the
    delay it writes, with no logic.
  - *A trigger from two channels,* for example a set time after an edge on B that follows one on A within a window,
    or after the later of two coincident edges. Each channel's time must then be corrected by its own insertion
    delay before the two are compared; otherwise the skew shifts the window. At the interpolators, with fixed latency,
    this takes the two channels' first events of a clock, four host registers of 32 bits for the corrections (an
    insertion delay of about 200 ns is $10^{6}$ steps of $\tau_0$, 20 bits), two 58-bit adders, the latest corrected
    time of each channel, and their difference with a window test: 256 LUTs and 459 flip-flops raw, 400 LUTs and 700
    flip-flops with the allowance. With both outputs it brings T1 to 79.6 % of the LUTs, which still fits, T2 to
    81.0 % (tight) and D2 to 63.2 % (`scripts_archive/ddg_budget.py`). The merger's coincidence pulse remains for
    windows of whole clocks.
  - *Precision between channels.* Two channels share the sample clock, so between two edges only the clock's phase
    change over the interval enters (Eq. 13), beside each edge's tag noise. In the two- and four-channel modes each
    channel is sampled every 1.6 or 3.2 ns (Eq. 1), and its tag noise is that of its own sample interval
    (Section 3). Where the skews of the tags themselves are applied, in the lane tables or by the host, is still open
    (Section 7, item 3).
- *What it costs* (`scripts_archive/ddg_budget.py`, the rules of Section 6.1). The trigger selection, prescaler, delay
  adder, queue with its pointers, the fire comparison, width, burst and rate counters and 8 registers count 521 LUTs
  and 617 flip-flops raw: 800 LUTs, 950 flip-flops and one BRAM36 with the allowance for `AUX OUT` on either grid. The
  DAC's table of $256 \times 8 \times 14$ bits, its addressing, two DSP slices for the interpolation and the amplitude,
  and the sum into the DAC stage bring it to 900 LUTs, 1,000 flip-flops, 2 DSP slices and 2 BRAM36, for one output
  or both.

![Figure 20](figures/flow/tt_ddg_clock.png)

*Figure 20. The delay generator with `AUX OUT` on the clock grid (Section 4): the first event of a clock is taken from the interpolators before the lane FIFOs, the set delay is added to its 58-bit time, the output time waits in a queue of 512 in block RAM and fires when the clock count reaches it; a prescaler, a burst counter, a rate generator or the coincidence logic can trigger it instead. On the 6.4 ns clock grid the output's error against an input at random phase is 1.85 ns rms, enough for gates and slow triggers. Script: `scripts_archive/flow_tagging.py`.*

![Figure 21](figures/flow/tt_ddg_serializer.png)

*Figure 21. The delay generator with `AUX OUT` through the pin's output serializer (Section 4): the same trigger, delay and queue, with the fine time choosing one of 8 (or 4) sub-clock positions, a grid of 0.8 ns (1.6 ns) and 0.23 ns (0.46 ns) rms. Whether the pin's bank and the speed grade allow 1.25 Gb/s, and how fast the 3.3 V buffer's edge is, are open (Section 9). Script: `scripts_archive/flow_tagging.py`.*

![Figure 22](figures/flow/tt_ddg_dac.png)

*Figure 22. The delay generator on the S models' `AFG OUT` (Section 4): the fire starts a pre-computed edge from a table of 256 sub-clock phases, a 25 ps grid made finer by interpolation, scaled in amplitude and played by the AD9744 at 156.25 MSa/s through the generator's filters, so that it rises in about 10 ns; its jitter from the analog chain's noise is not measured. Script: `scripts_archive/flow_tagging.py`.*

![Figure 23](figures/flow/tt_ddg_both.png)

*Figure 23. Both outputs from one queue (Section 4): a fast logic edge on `AUX OUT` through the serializer and a finely placed analog edge on `AFG OUT`, for 900 LUTs, 2 DSP slices and 2 BRAM36 in all (Section 6.2). Script: `scripts_archive/flow_tagging.py`.*


## 5. Previewing the detected edges

Why it matters: a tagger reports numbers only, so it is easy to tag the wrong thing, such as a threshold on a ringing
slope, double crossings, pile-up or a wandering baseline. A view of the edges as the tagger sees them, while it runs,
catches these at once. Such a view costs none of the gap-free tagging: all three previews tap the samples and the
detection results beside the tagging path, never stall it, and skip events when they are busy.

**P3: the scope itself.** In the design points T1–T3 of Section 6 the scope part stays in the image, so the normal
display runs as usual, triggered at the same threshold. It has the scope's usual dead time between records, which
does not matter for a view. Since the scope's trigger time stamps and the tags count the same clock, the scope's
trigger can also be written into the tag stream as a marker, and each displayed record placed on the tags' time line.
In an image of its own (D2), a basic preview scope takes P3's place (Figure 24): an edge trigger on one channel, a record of
16 k samples in block RAM, decimation by keeping one sample in $N$ or the minimum and maximum of $N$, and the clock
count at the trigger, read by the host through the DMA and drawn by OOS (main note Section 5.8; counted in
`scripts_archive/preview_scope_budget.py`). It shows the waveform around the edges as the full scope would, with the
same kind of dead time, for 1,750 LUTs, 1,600 flip-flops, no DSP slice and 5.5 BRAM36 instead of the 10,564 LUTs,
11,137 flip-flops, 10 DSP slices and 14 BRAM36 of the scope's own blocks (Section 6.1).

![Figure 24](figures/flow/ddc_preview_scope.png)

*Figure 24. The basic preview scope that takes P3's place in an image of its own (D2): an edge trigger on one channel, with level, slope and hysteresis, stops a record of 16 k samples in block RAM (2,048 words of 96 bits), written after decimation by one sample in $N$ or the minimum and maximum of $N$, and the read-out sends the record through the DMA with the 48-bit clock count at the trigger, which places it among the tags; OOS draws it. The preview scope takes 1,750 LUTs, 1,600 flip-flops, no DSP slice and 5.5 BRAM36, against the 10,564 LUTs and 14 BRAM36 of the scope's own blocks (Section 6.1). Its items are counted in `scripts_archive/preview_scope_budget.py`, and the same figure stands in `DDC_and_hires_implementation_plan.md`, Section 6.4, which also gives the read-out rate, about 1 MB/s at 30 records per second. Script: `scripts_archive/flow_ddc.py`.*

**P1: snippets.** For selected events (every $n$-th, at most a set number per second, from chosen channels; Figure 25), the
samples around the crossing go into a second FIFO together with a copy of the event's tag. The selection is made on
the detector's crossings, so that the snippet bit can be set in the event's tag when its interpolator assembles it,
and the host knows which events have a snippet. The selection takes an event only if the snippet FIFO and its tag
FIFO have room for the whole snippet, and takes no other while a snippet is being written. An event chosen when there
is no room is dropped: its snippet bit stays clear, and a counter of dropped snippets, carried in the heartbeats,
counts it. A set snippet bit therefore always has its snippet. If the event's own tag is lost later, in a full lane
FIFO or at the elastic FIFO, its snippet still arrives with the copy of the tag, and the lost tag is counted like any
other (Section 4). Whole clocks of the raw samples $v$, taken before the optional CFD
since the pulse height and the baseline need them, come from a delay line of 16 clocks that belongs to the snippets:
four clocks (32 samples, 25.6 ns) in the one-channel mode, eight in the two-channel mode, and sixteen in the
four-channel mode, where each snapshot then holds all four channels. With 16-bit samples, a snippet and its tag take
$4 \times 8 \times 2\ \text{B} + 8\ \text{B} = 72$ B in the one-channel mode,
$8 \times 8 \times 2\ \text{B} + 8\ \text{B} = 136$ B in the two-channel mode and
$16 \times 8 \times 2\ \text{B} + 8\ \text{B} = 264$ B in the four-channel mode, so $10^{4}$ snippets per second use
0.72–2.6 MB/s of the link. The host overlays the snippets on
their own crossing times: sample $j$ of an event whose crossing lies at $(k, x)$ is drawn at

$$
\tau_j = (j - k - x)\,T_s \tag{20}
$$

relative to the crossing. Because $x$ differs from event to event, the overlay fills the time axis between the
samples, as a sampling oscilloscope's equivalent-time mode does, and shows the edge in steps much finer than $T_s$.
The analog bandwidth and the timing noise of Section 3 limit its sharpness, not the sample spacing.

![Figure 25](figures/flow/tt_snippets.png)

*Figure 25. Snippets of selected events (preview P1): the detector's events are selected by every $n$-th, a rate cap and the chosen channels, whole clocks of raw samples from the snippets' own 96-bit-wide delay line, tapped before the optional CFD, go into a snippet FIFO of 512 × 96 bit, a copy of the event's tag from its interpolator goes into a tag FIFO of 512 × 64 bit, and the snippet bit is set in the event's tag; an event chosen when the FIFOs lack room is dropped, with its bit left clear, and counted in the heartbeats. A snippet and its tag take 72 B in the one-channel mode, 136 B in the two-channel mode and 264 B in the four-channel mode, so $10^{4}$ snippets per second use 0.72–2.6 MB/s of the link, and the host overlays them at $\tau_j = (j-k-x)\,T_s$ (Eq. 20). The block takes 450 LUTs and 2.5 BRAM36 and fits beside the scope with the tagger (T1, Section 6.2). Script: `scripts_archive/flow_tagging.py`.*

**P2: an edge map in the FPGA.** The same overlay can be accumulated in block RAM (Figure 26) for every event rather than for
selected ones: a map of 128 time bins by 128 level bins with 16-bit counts, fed from a delay line of its own that
holds 32 clocks of raw samples until the event's $x$ is known. Each sample's time bin follows from
Eq. (20) with $M$ bins per sample interval, and its level bin from its value within a chosen window of the range. A
window of $W$ samples per event takes $W$ read-modify-write cycles on one port, so the map accepts events at

$$
R_\text{map} = \frac{f_\text{clk}}{W} = \frac{156.25\ \text{MHz}}{32} = 4.9\ \text{M events/s} \tag{21}
$$

for $W = 32$ ($M = 4$, bins of 200 ps in the one-channel mode), or 19.5 M events/s for $W = 8$ ($M = 16$, bins of
50 ps). At higher rates it skips events, which is harmless for a preview. The host reads and clears the map a few
times per second and shows it as a persistence display of the edge. The map's mean edge is also the template for the
bias table where Eq. (9) cannot be used.

![Figure 26](figures/flow/tt_edge_map.png)

*Figure 26. The equivalent-time edge map (preview P2) in its counted form: a window of $W$ = 32 samples per event from the map's own 96-bit-wide delay line of raw samples, 32 clocks deep, is serialised 32:1, binned in time by Eq. (20) with the event's $k$ and $x$ and in level within a chosen window, and counted by read-modify-write into a 128 × 128 map of 16-bit counts that the host reads and clears a few times per second; the map's mean edge is the bias template where Eq. (9) cannot be used. The variants are $W$ = 32 with $M$ = 4 (bins of 200 ps in the one-channel mode, 4.9 M events/s by Eq. 21), $W$ = 8 with $M$ = 16 (bins of 50 ps, 19.5 M events/s, not costed) and a map of 128 time bins by 64 level bins, which brings T3 to 75 BRAM36 (79 %, Section 6.2). The counted block takes 600 LUTs, 1 DSP slice and 8 BRAM36; it fits easily in a dedicated image (D1, D2) and makes the scope image tight in block RAM (T3). Script: `scripts_archive/flow_tagging.py`.*

**What fits at the same time.** Snippets cost 2.5 BRAM36 and about 450 LUTs, and they fit beside the scope with the
tagger (T1). The edge map costs 8 BRAM36; it makes the scope image tight in block RAM (T3) and fits easily in a
dedicated image (D1), also with the basic preview scope (D2). Section 6 gives the numbers.

## 6. What fits, and how the figures were estimated

Why it matters: the tagger is only worth planning in detail if it fits into the XC7Z015 beside what it needs. The
figures should also be checkable line by line, since no gateware exists to synthesise yet.

### 6.1 How the figures were estimated without writing the HDL

Nothing here is a synthesis result. The figures come from two sources.

*The fixed parts come from the main note.* The scope part of an image that keeps the scope (main note Section 5.8,
"Several modes in one image") takes 29,382 LUTs, 34,090 flip-flops, 10 DSP48E1 and 45 BRAM36. Of its LUTs, 18,882
(64 %) come from published figures: the PCIe DMA (XDMA, Gen2 ×4, 14,318 LUTs, from AMD's resource-utilization page
for the DMA/Bridge Subsystem v4.2, archived as `sources/web_pages/AMD_XDMA_v4.2_resource_utilization.html`) and a ×16
DDR3 controller (4,564 LUTs from a user report, its flip-flops scaled with AMD's DS176). The other 10,500 LUTs are the
main note's
round estimates for ADC capture with the per-core offset correction (3,000), trigger and read path (5,000), registers
and clocks (1,500) and the generator's DDS (1,000); they were not counted item by item. A dedicated image keeps only
the DMA, ADC capture and registers: 18,818 LUTs, 22,953 flip-flops, no DSP slice and 31 BRAM36. The difference of the
two fixed parts is the scope's own blocks, the ×16 DDR3 controller, the trigger and read path and the generator's
DDS: $29{,}382 - 18{,}818 = 10{,}564$ LUTs, $34{,}090 - 22{,}953 = 11{,}137$ flip-flops, 10 DSP48E1 and
$45 - 31 = 14$ BRAM36.

*The tagger's blocks are counted item by item.* Each block is written down as the operations it performs per clock,
with their widths, and each operation is mapped onto the 7-series fabric with a few rules. A slice holds four
6-input LUTs, eight flip-flops and a 4-bit carry chain, so an adder, subtractor, counter or magnitude comparator of
$n$ bits takes

$$
L = n,\qquad F = n , \tag{22}
$$

where $L$ counts LUTs and $F$ flip-flops; a comparator's registered result takes $F = 1$ instead. A 6-input LUT is a
4:1 multiplexer of one bit, and the slice's wide multiplexers join up to four LUTs without further LUTs, so a
multiplexer of $m$ inputs and $w$ bits takes

$$
L = \begin{cases} w\,\lceil m/4 \rceil , & m \le 16 , \\ w\,\left(\lceil m/4 \rceil + \lceil m/16 \rceil\right) , & 16 < m \le 64 . \end{cases} \tag{23}
$$

A register takes one flip-flop per bit and pipeline stage. A delay line of up to 32 clocks takes one LUT per bit,
configured as a shift register, and no flip-flops. Each product of up to 25 × 18 bits, with or without an added term,
takes one DSP48E1. A memory of depth $D$ and width $W$ takes the fewest block RAMs over the shapes $(D_a, W_a)$ a
RAMB36 offers, from 512 × 72 to 32K × 1, counting a RAMB18 as half a RAMB36 where one suffices:

$$
B = \min_{(D_a,\,W_a)} \left\lceil \frac{D}{D_a} \right\rceil \left\lceil \frac{W}{W_a} \right\rceil . \tag{24}
$$

Control that the items do not cover, such as state machines, enters as a stated lump per block. An item list always
misses some logic (handshake signals, copies of registers that drive many loads, pipeline balancing), so the LUTs and
flip-flops of each block are multiplied by an allowance $k_a = 1.5$ and rounded up to the next 50:

$$
\begin{aligned}
L_\text{block} &= \left\lceil k_a \sum_i L_i \right\rceil_{50} ,\\
F_\text{block} &= \left\lceil k_a \sum_i F_i \right\rceil_{50} ,\qquad k_a = 1.5 .
\end{aligned} \tag{25}
$$

DSP slices and block RAM are not multiplied, since they follow from the chosen multipliers and memory sizes and are
therefore nearly exact for a given design. Equation (22) is on the safe side for comparators, which synthesis often
packs two bits to a LUT, and the allowance is a judgement rather than a measured factor; together they make an
uncertainty of about ±30 % on the LUTs and flip-flops, as in the main note.

The interpolator shows the rules at work. The other blocks are counted the same way, item by item, in the script
`scripts_archive/tt_budget.py`, which prints every item table.

| Item | Rule | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|---|
| Differences $v_{k+1} - v_k$ and $V - v_k$, 13 bit | Eq. (22), twice | 26 | 26 | 0 | 0 |
| Leading-one detection on the difference | lump | 8 | 4 | 0 | 0 |
| Normalising shift of both by 0–12 places: two levels of 4:1, 2 × 13 bit | Eq. (23), four times | 52 | 52 | 0 | 0 |
| Reciprocal table, 1,024 × 18 bit | Eq. (24) | 0 | 0 | 0 | 0.5 |
| $x$ as the product of $V - v_k$ and the reciprocal, 13 × 18 bit; $x$ registered, 12 bit | one DSP48E1 | 0 | 12 | 1 | 0 |
| Bias and core table, 2 intervals × 512 values of $x$ addressed by its top 9 bits, 18 bit | Eq. (24) | 0 | 0 | 0 | 0.5 |
| Correction add, 16 bit; what it adds is open (Section 9) | Eq. (22) | 16 | 16 | 0 | 0 |
| Time assembly: 18-bit add, carry into the 43-bit clock count | Eq. (22) | 61 | 61 | 0 | 0 |
| Event data through the pipeline, 10 bit × 8 stages | register | 0 | 80 | 0 | 0 |
| Output FIFO, 512 × 64 bit, and its control | Eq. (24), lump | 10 | 10 | 0 | 1 |
| Lost-event counter of the lane FIFO, 32 bit, for its overflow records | Eq. (22) | 32 | 32 | 0 | 0 |
| Control | lump | 30 | 30 | 0 | 0 |
| Sum of the items | | 235 | 323 | 1 | 2 |

Four interpolators then take, by Eq. (25), $\lceil 1.5 \times 4 \times 235 \rceil_{50} = 1{,}450$ LUTs and
$\lceil 1.5 \times 4 \times 323 \rceil_{50} = 1{,}950$ flip-flops, with 4 DSP slices and 8 BRAM36. All blocks:

| Block | What was counted | Sum of the items (LUTs, flip-flops) | LUTs | Flip-flops | DSP48E1 | BRAM36 |
|---|---|---|---|---|---|---|
| Crossing detector | 32 comparators of 12 bits (two thresholds and two re-arm levels per sample), level registers per sample, arming chains, lane selection, pair multiplexers that pass each lane's sample pair to its interpolator, sample pipeline | 594, 906 | 900 | 1,400 | 0 | 0 |
| Four interpolators | as in the table above | 940, 1,292 | 1,450 | 1,950 | 4 | 8 |
| Merger and time base | 43-bit clock count, time-ordered merge of four FIFOs that never stalls, heartbeats, counters of detected and lost events per channel (lane sharing, lane FIFOs, elastic FIFO), overflow records, the AUX OUT coincidence test on 16-bit clock counts of each channel's latest event, an elastic FIFO of 1,024 × 64 bit that drops and counts when full, 16 host registers | 991, 1,505 | 1,500 | 2,300 | 0 | 2 |
| Histograms | three units, each a 58-bit difference, a binning shifter, a 32-bit increment with forwarding and 4,096 × 32 bit; the latest start of each start–stop unit; for the cross-correlation a history of 64 starts, a FIFO of 16 stops, the pair walker and two loss counters; rate counters | 1,181, 1,070 | 1,800 | 1,650 | 0 | 13 |
| Snippet preview (P1) | own 96-bit delay line of 16 clocks of raw samples, snippet FIFO of 512 × 96 bit, tag FIFO of 512 × 64 bit, selection, a counter of dropped snippets, read-out | 296, 240 | 450 | 400 | 0 | 2.5 |
| CFD front end (optional) | a delay line of up to 32 clocks per position of the clock's eight samples, tapped where the host sets it, an 8:1 selection of the delayed sample per position, eight products, input switch | 430, 654 | 650 | 1,000 | 8 | 0 |
| Edge map (P2) | own 96-bit delay line of 32 clocks of raw samples, 32-sample window, 32:1 serialiser, bin arithmetic, 16-bit increment, 128 × 128 × 16 bit | 368, 523 | 600 | 800 | 1 | 8 |

Not counted (Figure 27) are a packet multiplexer that would let the tags share the DMA's card-to-host channel with the scope's
read path in T1–T3, probably 100–200 LUTs (a second channel instead would cost more), and any debug logic.

![Figure 27](figures/flow/tt_link_share.png)

*Figure 27. Two ways for the tags to share the DMA with the scope part's record reads in T1–T3, with the tags given priority: a packet multiplexer on one card-to-host channel, probably 100–200 LUTs, or a second card-to-host channel, which would cost more. Neither is counted in the design points (Sections 6.1 and 9). The plan does not discuss how the snippet stream, the histogram and map reads and the preview scope's records share the DMA in D1 and D2. Script: `scripts_archive/flow_tagging.py`.*

### 6.2 The design points

The verdicts follow the main note: "fits" below 80 % of every resource, "tight" from 80 to 85 %, "over the limit"
above 85 %, the practical limit for placement and timing at 156.25 MHz (a rule of thumb, not a property of these
designs).

| Design point | LUTs | Flip-flops | DSP48E1 | BRAM36 | Verdict |
|---|---|---|---|---|---|
| T1: scope + 4-channel tagger + histograms + snippets | 35,482 (77 %) | 41,790 (45 %) | 14 (9 %) | 71 (75 %) | fits |
| T2: T1 + constant-fraction discriminators | 36,132 (78 %) | 42,790 (46 %) | 22 (14 %) | 71 (75 %) | fits |
| T3: T1 + edge map | 36,082 (78 %) | 42,590 (46 %) | 15 (9 %) | 79 (83 %) | tight |
| D1: dedicated tagger with CFD, histograms, snippets, edge map | 26,168 (57 %) | 32,453 (35 %) | 13 (8 %) | 65 (68 %) | fits |
| D2: D1 + a basic preview scope | 27,918 (60 %) | 34,053 (37 %) | 13 (8 %) | 70 (74 %) | fits |

![Figure 28](figures/tt_budget.png)

*Figure 28. Share of the XC7Z015 used by the design points of the table. T1–T3 keep the scope part in the image; D1 and
D2 are dedicated images, D2 with a basic preview scope. The grey dashed line marks the 85 % practical limit, the black
line the device's capacity. Script: `scripts_archive/tt_budget.py`.*

What the table and Figure 28 say:
- **A gap-free tagger with snippets fits beside the scope (T1)** (Figure 29), at 77 % of the LUTs and 75 % of the block RAM. The
  CFD adds LUTs and DSP slices but no block RAM (T2; Figure 30).
- **Block RAM binds once the edge map joins the scope (T3, 83 %; Figure 31).** Histograms of 2,048 bins instead of 4,096 bring it
  to 73 BRAM36 (77 %), and a map with 64 level bins instead of 128, keeping the 128 time bins that $W = 32$ and
  $M = 4$ need, to 75 BRAM36 ($75/95 = 79$ %).
- **A dedicated image holds everything with room to spare (D1)**, at 57 % of the LUTs and 68 % of the block RAM.
- **DSP slices never matter here**: at most 22 of 160.
- **An image of its own with a basic preview scope (D2)** (Figure 32) comes to 60 % of the LUTs and 74 % of the block RAM, with
  every block of the tagger in it. It leaves the most room of the points that show the signal, and it is the point to
  build if each feature gets its own image (main note Section 5.8).
- **The delay generator of Section 4 fits in every point.** It adds 800 LUTs and one BRAM36 for `AUX OUT`, or
  900 LUTs, 2 DSP slices and 2 BRAM36 with the DAC as well. T1 then comes to 78.5 or 78.7 % of the LUTs and still
  fits; T2 with both outputs reaches 80.2 % and becomes tight; T3 stays tight, at 84.7 % of the block RAM with both;
  and D2 comes to 62.4 % of the LUTs and 75.8 % of the block RAM (`scripts_archive/ddg_budget.py`).

![Figure 29](figures/flow/tt_dp_t1.png)

*Figure 29. Design point T1: the tagger with histograms and snippets in an image that keeps the scope part, drawn as the scope's own blocks (trigger, DDR3 record, read path and the normal display as preview P3), the ADC capture and the shared DMA, with the block costs of Section 6.1 in the boxes. The image takes 35,482 LUTs (77 %), 41,790 flip-flops (45 %), 14 DSP slices (9 %) and 71 BRAM36 (75 %) and fits, but the verdict rests on both the scope part's round estimates and the tagger's count: 30 % more on the scope part's estimated 10,500 LUTs, or on the tagger's 6,100, would make it tight. The fixed part of 29,382 LUTs includes the DMA, ADC capture and registers, and sharing the DMA is not counted. Script: `scripts_archive/flow_tagging.py`.*

![Figure 30](figures/flow/tt_dp_t2.png)

*Figure 30. Design point T2: T1 with the constant-fraction discriminators added in front of the detector (650 LUTs, 1,000 flip-flops, 8 DSP slices). The image takes 36,132 LUTs (78 %), 42,790 flip-flops (46 %), 22 DSP slices (14 %) and 71 BRAM36 (75 %) and fits; the CFD adds LUTs and DSP slices but no block RAM (Section 6.2). Script: `scripts_archive/flow_tagging.py`.*

![Figure 31](figures/flow/tt_dp_t3.png)

*Figure 31. Design point T3: T1 with the edge map (preview P2) added (600 LUTs, 800 flip-flops, 1 DSP slice, 8 BRAM36). The image takes 36,082 LUTs (78 %), 42,590 flip-flops (46 %), 15 DSP slices (9 %) and 79 BRAM36 (83 %), so it is tight: block RAM binds once the edge map joins the scope. Histograms of 2,048 bins instead of 4,096 bring it to 73 BRAM36 (77 %), and a map of 128 time bins by 64 level bins to 75 (79 %; Section 6.2). Script: `scripts_archive/flow_tagging.py`.*

![Figure 32](figures/flow/tt_arch_own.png)

*Figure 32. The recommended dedicated image, design point D2: ADC capture, CFD, detector, four interpolators and the merger stream to the DMA, the snippets, edge map and histograms are read by the host through the DMA, and a basic preview scope (1,750 LUTs, 5.5 BRAM36) takes the place of the scope's own blocks. D2 takes 27,918 LUTs (60 %), 34,053 flip-flops (37 %), 13 DSP slices (8 %) and 70 BRAM36 (74 %) and is the point to build if each feature gets its own image; D1, the same image without the preview scope, takes 26,168 LUTs (57 %) and 65 BRAM36 (68 %) and holds everything with room to spare (Section 6.2). The fixed part, the DMA, ADC capture and registers, takes 18,818 LUTs and 31 BRAM36 (Section 6.1). Script: `scripts_archive/flow_tagging.py`.*

How far the estimates may be off before a verdict changes: T1 has 1,478 LUTs of room below 80 %, i.e. 24 % of the
tagger's 6,100 LUTs, and 3,788 below 85 %, i.e. 62 % of them. If the tagger came out 30 % larger, T1 would sit at
80.8 %, just tight. If the scope part's estimated 10,500 LUTs did, it would sit at 83.6 %, tight, and if both did, at
87.6 %, over the limit. T1's verdict thus rests on both the scope part's round estimates and the tagger's count.
Synthesis of the tagger's blocks (Section 8, Step 1) replaces the estimates with real numbers.

## 7. Calibration

Why it matters: the precision of Section 3 holds only after the systematic errors are measured and stored, and most
of them change with the power cycle or the temperature.

1. **Core offsets** are corrected in the ADC capture block, as the maintainer's test images already do, bringing the
   spread of the cores' means from about 20 to about 1.3 codes (main note Section 5.8). Gain differences between the
   cores act on the crossing like offsets that depend on the threshold, and the next step absorbs them in the same
   way.
2. **Interval widths and bias curves** come from code density (Eqs. 9–12), with events unrelated to the sample clock:
   the signal itself if it is random, as in photon counting, or a source with its own oscillator. The built-in
   generator cannot serve: it is clocked from the same source as the ADC, so its square edges land at fixed phases of
   the sample clock and take only one, two or four shapes, depending on the frequency (main note Section 5.4). $10^{7}$ events,
   10 s at $10^{6}$ events/s, give 0.13 ps on the curves and 0.67 ps on the widths. They are repeated after every
   power cycle, since the ADC interface's lane alignment still changes at start-up (main note Section 5.8), and
   whenever the edge's shape, the threshold or the range changes.
3. **Channel skews** (Figure 33) come from one edge split into all channels with matched cables, measured again with the cables
   swapped so that their difference cancels.
4. **The time base.** All tags count the 1.25 GHz clock, so an error of its frequency scales every interval: an error
   of $10^{-5}$ is 10 ps on an interval of 1 µs. No model has a reference input (main note Section 5.12; Figure 34), so the clock
   cannot be locked to a better one. Tagging a 10 MHz signal from a GPS-disciplined oscillator (Figure 35) on one channel
   measures the scale factor instead, and the host applies it.
5. **The threshold against the input offset.** The threshold is a number (Figure 36) and does not drift, but the front end's
   offset does. The baseline seen in the snippets or in the edge map tracks it.

![Figure 33](figures/flow/tt_skews.png)

*Figure 33. Calibration of the channel skews (Section 7, item 3): one edge is split into all channels through matched cables, tagged, and measured again with the cables swapped, so that the cables' difference cancels. The plan does not say where the resulting skews are applied, in the lane tables or by the host. Script: `scripts_archive/flow_tagging.py`.*

![Figure 34](figures/flow/tt_time_base_lock.png)

*Figure 34. Locking the 1.25 GHz sample clock from the LMX2582 to a better external reference, the route the plan rules out: no model has a reference input (main note Section 5.12), so the clock cannot be locked to a better one (Section 7, item 4). Every tag counts this clock, so a frequency error of $10^{-5}$ adds 10 ps to an interval of 1 µs. Script: `scripts_archive/flow_tagging.py`.*

![Figure 35](figures/flow/tt_time_base_gps.png)

*Figure 35. The adopted time-base calibration (Section 7, item 4): one channel tags a 10 MHz signal from a GPS-disciplined oscillator, and the host derives the scale factor of the 1.25 GHz clock from these tags and applies it to every interval. A frequency error of $10^{-5}$ would otherwise be 10 ps on an interval of 1 µs. Script: `scripts_archive/flow_tagging.py`.*

![Figure 36](figures/flow/tt_baseline.png)

*Figure 36. The threshold against the input offset (Section 7, item 5): the threshold is a number and does not drift, but the front end's offset does, and the baseline seen in the snippets or in the edge map tracks it. The plan does not say whether the threshold is then adjusted, by the host or otherwise, so the figure ends at the baseline. Script: `scripts_archive/flow_tagging.py`.*

## 8. The work, in order, with a check for each step

**Step 0: tags from segmented records, with the stock FPGA.** The stock FPGA's segmented memory (Figure 37) stamps each frame with
its trigger time on the free-running 0.8 ns counter (main note Section 2.3, item 7; the 48-bit stamps are verified on
a unit). An edge trigger at the threshold, frames of a few dozen samples, and Eq. (2) applied to each frame in
software give tags of full precision, with the scope's dead time between frames. Rigol's data sheet gives up to
1,000,000 waveforms per second for the stock firmware's segmented UltraAcquire mode (DHO900 data sheet
DSA37101-1110, Jul. 2023, p. 9); what OOS reaches on the same hardware is not reported. This is not gap-free, but it
measures what Section 3 leaves open before any gateware is written.
- *Check (a), noise:* one fast edge split into CH1 and CH2. The rms of the time difference divided by $\sqrt{2}$ is
  each channel's random error, with the common clock jitter cancelled; compare it with Figure 7b.
- *Check (b), the sample clock:* a clean periodic edge timed over increasing intervals $\Delta t$, or one edge against
  a copy delayed by a long cable. The growth of the rms with $\Delta t$ gives $\sigma_\text{clk}(\Delta t)$ of
  Eq. (13).
- *Check (c), the bias:* the histogram of $x$ from an asynchronous source, its cumulative distribution against
  Figure 7a, and the eight interval widths of Eq. (11).

![Figure 37](figures/flow/tt_step0.png)

*Figure 37. Step 0, tags from segmented records with the stock FPGA (Section 8): an edge trigger at the threshold records frames of a few dozen samples, each stamped with its trigger time on the free-running 0.8 ns counter (48-bit stamps, verified on a unit), and software applies Eq. (2) to each frame, with the scope's dead time between frames. The tags have full precision but are not gap-free; the three checks measure the noise with an edge split into CH1 and CH2 (compared with Figure 7b), the sample clock from the growth of the rms with $\Delta t$ or against a copy delayed by a long cable (Eq. 13), and the bias from the histogram of $x$ (compared with Figure 7a) and the eight interval widths (Eq. 11). Rigol's data sheet gives up to 1,000,000 waveforms per second for the stock firmware's segmented mode, and the plan does not say whether the software runs on the RK3399 or on a computer. Script: `scripts_archive/flow_tagging.py`.*

**Step 1: the blocks in HDL, synthesised alone.** Write the crossing detector and one interpolator, simulate them
bit-exactly against the software interpolation of Step 0's recorded frames, and synthesise them out of context with
the toolchain the image will use (main note Section 5.6). *Check:* the LUT and flip-flop counts against Section 6.1;
if they exceed the estimates by more than 30 %, recount the design points before going on.

**Step 2: a one-channel tagger in an image.** ADC capture and DMA as in the maintainer's test images (main note
Section 5.8), plus the detector, four interpolators, the merger, heartbeats and overflow records, streaming into a
ring buffer on the RK3399. *Check:* for every interval, the tags received plus the losses reported equal the events
detected; a burst above the link rate produces overflow records with the right counts.

**Step 3: four channels and the calibration.** Add the channel modes, the per-lane tables loaded by the host, and the
code-density calibration of Section 7, run automatically after start-up. *Check:*
split edges on all channels reproduce the jitter of Step 0's check (a), and skews and widths are stable across power
cycles once recalibrated.

**Step 4: histograms and AUX OUT.** The histogram units and the merger's coincidence logic for AUX OUT both take the
merger's output.
- *Check (a), histograms:* the FPGA's histograms agree with histograms built on the host from the same tag stream at
  rates the link carries; above those rates only the FPGA's stay complete, and the overflow records say by how much
  the host's fall short. The cross-correlation unit's two loss counters stay at zero while Eq. (19) holds and rise
  when the rates or the range are pushed past it.
- *Check (b), AUX OUT:* one edge from a generator with its own oscillator is split into two channels through cables
  that differ by a known delay $\Delta$, and AUX OUT is looped back into a third channel and tagged with the others.
  Every edge gives a pulse for $W\,T_\text{clk} > \Delta$ and none for $(W + 1)\,T_\text{clk} \le \Delta$, and for
  the $W$ in between, the fraction of edges with a pulse is $1 - (\Delta/T_\text{clk} - W)$ (Section 4). The number
  of looped-back pulses equals the number of coincidences that the host finds in the same tag stream by the same
  rule, and their tags give the pulse's latency after the later edge and its spread.
- *Check (c), the delay generator* (if built; Section 4): the trigger edge goes into one channel, and `AUX OUT`, or
  `AFG OUT` on an S model, is looped back into another and tagged with it. The mean of the output tag minus the input
  tag minus the set delay, less the skew between the two channels (Section 7, item 3), is the insertion delay, and its
  spread is the output's jitter. Stepping the set delay finer
  than the grid shows the grid of `AUX OUT` as steps, and the linearity of the DAC's edge.

**Step 5: the previews.** Snippets first, then the edge map. *Check:* the equivalent-time edge of a known source, a
pulse through a filter of known response, matches its expected shape; the snippet bits in the tags match the
snippets received; and with the snippets' read-out held back, every further event chosen for a snippet appears in
the count of dropped snippets instead, with its bit clear.

**Step 6: integration.** Add the CFD if needed and the basic preview scope (D2), or merge the tagger with the full
scope part (T1–T3); give it a user interface in OOS. *Check:* the preview shows the waveform around the tagged edges,
the scope part's functions are unaffected where it is kept, and timing closes at 156.25 MHz.

**Step 7: the MHO900** (Section 10).

## 9. Open questions and risks

- **The sample clock's jitter** (Section 3). If it were near the 50 ps that the 50 MHz test allows, it would exceed
  everything else by an order of magnitude. Step 0 settles it.
- **Where the channel skews are applied** (Section 7, item 3): in the lane tables, so that the FPGA's histograms
  between channels and a two-channel trigger see corrected times, or by the host, which suits the tag stream but
  leaves the histograms shifted by the skew. The delay generator needs them only for triggers from two channels
  (Section 4).
- **The delay generator's outputs** (Section 4). Not known are the ADC's own latency, which sets the shortest
  delay; the edge speed of `AUX OUT`'s 3.3 V buffer; whether its pin's bank and the speed grade allow the serializer
  at 1.25 Gb/s; and the noise of the generator's analog chain, which sets the DAC edge's jitter. Step 4's check (c)
  measures the first and the last.
- **Start-up alignment.** The ADC interface's lane alignment still changes between power cycles (main note
  Section 5.8). Until that is fixed, every start needs the calibration of Section 7.
- **Timing of the arming chains.** The re-arm state passes through eight samples within one clock (Figure 38), eight logic levels
  in series. At 156.25 MHz this may need a second pipeline stage in parallel-prefix form, which costs latency, not
  resources.
- **The resource figures** carry about ±30 % (Section 6.1), and T1's verdict rests on both the scope part's round
  estimates and the tagger's count: 30 % more on either makes it tight.
- **Sharing the link with the scope** in T1–T3. The tags need priority over the scope's record reads, through a packet
  multiplexer or a second card-to-host channel; neither is counted.
- **The host.** The 575–752 MiB/s were measured with test images writing into RAM at 5 GT/s; at the 2.5 GT/s that
  Linux and OOS now set, four lanes leave 821–865 MB/s of payload and two lanes 410–432 MB/s (Section 4). Whether software on the RK3399
  can do more than store tens of millions of tags per second is open; the FPGA's histograms do not depend on it.
- **The four-channel mode needs slow edges** (Section 3): a filter in front or the 20 MHz limit, at a cost in
  precision.
- **The bandwidth of the lower models.** Whether the 70–125 MHz models limit their bandwidth in the front end or
  digitally in the stock image decides which edge an own image sees on them.
- **The 16-bit correction add** of each interpolator (Section 6.1) has no stated purpose, and whether it puts back the
  lower 3 bits of $x$ at the nominal slope, which would restore steps of $\tau_0$ beside the plain look-up of
  Section 2, is open.
- **The CFD's fraction** $f$ (Section 3) is open. It depends on the shape of the pulses to be timed, and the delay
  $D$ is chosen with it.

![Figure 38](figures/flow/tt_arm_chain.png)

*Figure 38. The arming chain of the crossing detector as planned and its fallback: the re-arm state passes through the eight samples of a clock, eight logic levels in series, and at 156.25 MHz this may need a second pipeline stage in parallel-prefix form, which costs latency, not resources (Section 9). The plan does not detail the prefix structure, so the figure shows only the extra stage and the clock of latency it adds. Script: `scripts_archive/flow_tagging.py`.*

## 10. Later: the MHO900

The MHO900 samples at 4 GSa/s with one channel, 2 GSa/s with two and 1 GSa/s with three or four, from two RT8847IQ
interleaved, and the MHO98 is rated 1 GHz with one channel at 50 Ω (main note Section 7.3). On the boards with the
XC7K160T the fabric has 2.2 times the XC7Z015's LUTs and 3.4 times its block RAM (main note Section 5.8). At 4 GSa/s
and a 250 MHz fabric clock there are 16 samples per clock (Figure 39): eight lanes, eight interpolators, and a resolving time of
$2T_s = 0.5$ ns. With 1 GHz, $t_r = 0.34$ ns, and Eq. (7) gives four times the DHO's slope at 250 MHz. If the noise
per sample is the same 4.6 LSB, the noise term of Eq. (6) falls to about 0.4 ps for an 80 % edge, and the sample
clock alone would set the precision. The ratio $t_r/T_s = 1.4$ is close to the DHO's 1.7 at 250 MHz, so the bias
needs the same calibration, now over 16 intervals from two ADCs. Their relative timing has to be set at every start:
under OOS at 4 GSa/s the two ADCs' samples lay 49 to 57 samples apart, 12.3–14.3 ns, by another amount after every
start, and with fast edges part of the frames triggered on the wrong slope. The stock system measures each ADC's
alignment word at the start from its preamble codes, and OOS does the same since `mho-dev-70` (commit 481e2696,
5 December 2026), opt-in and not yet run on an MHO900. A tagger image has to make that measurement at every start
before its edge times can be trusted. The FPGA is loaded from a file, and an MHO98 raised DONE after 3.0 s (main note Section 5.3), so
switching to a tagger image costs seconds. On the FMK230T boards the work needs Fudan's tools (main note
Section 5.6).

![Figure 39](figures/flow/tt_mho.png)

*Figure 39. The tagger on the MHO900 (Section 10), on the boards with the XC7K160T: two interleaved RT8847IQ sample at 4 GSa/s with one channel, a 250 MHz fabric clock gives 16 samples per clock, eight lanes and eight interpolators, and the resolving time is $2T_s$ = 0.5 ns. With the MHO98's 1 GHz, $t_r$ = 0.34 ns and the noise term falls to about 0.4 ps for an 80 % edge (Eqs. 6 and 7), so the sample clock alone would set the precision; the bias needs the same calibration over 16 intervals from two ADCs whose relative timing has one point still open. The plan gives no resource estimate and no lane mapping for the two- and four-channel modes, and on the FMK230T boards the work needs Fudan's tools. Script: `scripts_archive/flow_tagging.py`.*
