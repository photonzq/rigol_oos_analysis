# How our own FPGA images for the non-scope functions would be organised: a sketch for the DHO800/DHO900

This note sketches how the FPGA images for the functions other than the oscilloscope would be organised: the DDC
receiver and the high-resolution digitizer, the lock-in amplifier with an external reference, the time tagger, the
real-time spectrum analyser and the multichannel pulse-height analyser (MCA), each planned in a note of its own. It
sets out what each image takes from the mainline own image that the OOS maintainer is developing, what we write once
and share between our images, and what belongs to one feature alone. It fixes the interfaces between these parts, the
clock domains, the packets to the host, the host side and the order of the work. The mass coding waits until the
mainline image is public, so that its ADC capture with the equalization, its DDR path and its PCIe DMA can be merged
and reused rather than written twice. No gateware exists. Every number comes from the plan notes or the main note
unless a source says otherwise, and the parts that no note settles yet are marked as proposals of this sketch.

The note builds on the main note, `OOS_lockin_watch.md`: how an own image is loaded and switched (Section 5.3), the
resource budget and the plan of one image per feature (Section 5.8), the toolchains (Section 5.6), the DDR3 layout
(Section 6.1) and the maintainer's test images (Section 6.3). It collects what the five plan notes count for every
image: `DDC_and_hires_implementation_plan.md` (its shell in Section 6.4 and Step 2 of Section 7, its outputs in
Sections 2, 4 and 6.7), `Time_tagging_implementation_plan.md`, `RTSA_implementation_plan.md`,
`Lockin_extref_implementation_plan.md` and `MCA_implementation_plan.md`. Equation numbers here are local to this
note.

## 1. What the organisation has to achieve

Six images are planned, and most of their logic is the same in each. How that common logic is cut out decides how
much is written once, how an upstream change reaches every image, and whether a feature can move between an image
of its own and an image that keeps the scope.

- **Every image needs the same platform.** The plans count it identically. XDMA Gen2 ×4 takes 14,318 LUTs and 28
  BRAM36, the ADC capture of the 28 lanes 3,000 LUTs and 2 BRAM36, and registers and clocks 1,500 LUTs and 1 BRAM36:
  18,818 LUTs (41 %) and 31 BRAM36 together (RTSA plan Section 3; tagging plan Section 6.1). The main note's
  "about 19,800 LUTs" for the infrastructure of a lock-in image is the same platform with the generator's DDS
  added, 1,000 LUTs, 2 DSP slices and 6 BRAM36 (main note Section 5.8).
- **That platform is what the maintainer is building now.** The maintainer's test images on a DHO924S capture all 28
  lanes and align them, configure the ADC themselves and correct the cores' offsets, which brings the spread of the
  cores' means from about 20 to about 1.3 codes. They stream 575 MiB/s over PCIe Gen2 ×2 and 752 MiB/s over ×4,
  write the DHO900's DDR3 pair on the processing system at 2.5 GB/s, trigger on an edge, and deliver frames that a
  local build of OOS shows (main note Sections 5.3 and 6.3). They are not public and run only on the maintainer's
  bench.
- **Our own blocks recur from plan to plan.** The basic preview scope (1,750 LUTs, 5.5 BRAM36) serves the DDC
  receiver, the digitizer, the lock-in and the tagger; the MCA uses a pulse snapshot of 300 LUTs and 1 BRAM36 instead
  (MCA plan Section 6). The stream formatter (1,000 LUTs, 2 BRAM36) and the DAC output stage (850 LUTs) serve the DDC
  plan's images, the lock-in and the MCA, whose test pulser plays through the DAC stage, and the AUX OUT modulator
  (100 LUTs) serves the DDC plan's images and the lock-in. The NCO, the CIC and half-band chain, the rounding with
  its output FIFO and the sample counter appear in the DDC receiver, the digitizer, the lock-in and the spectrum
  analyser's front end, and the MCA's front is a boxcar of one clock per channel (DDC plan Sections 6.1 and 6.4;
  lock-in plan Section 6; RTSA plan Section 3; MCA plan Sections 5 to 7).
- **Every image must fit, with the same rules.** All plans count with the same rules and allowance, call a design
  "fits" below 80 % of every resource, "tight" from 80 to 85 % and "over the limit" above, and give the counted
  blocks ±30 % (DDC plan Section 6.1; tagging plan Section 6.1; MCA plan Section 7).

## 2. Ways to organise the images

Four organisations were considered, and a fifth question follows from the chosen one: whether a feature core can be
built both beside the scope and into an image of its own. Each is drawn below with the interfaces on its arrows.

**One image per feature on the mainline platform (chosen).** Each non-scope function is a bitstream of its own,
built from three parts: the mainline platform (ADC capture with the equalization, PCIe DMA, DDR path, registers and
clocks), our services written once (stream formatter, clip monitor, preview scope or input snapshot, DAC stage and
AUX OUT), and one feature core (Figure 1). OOS loads the image that belongs to the mode, which costs roughly 5–15 s
per switch, an estimate of the main note (Section 5.3). The plans' dedicated images all fit this way: the tagger's D2
at 60 % of the LUTs, the lock-in's L1 at 69 %, the DDC receiver and the digitizer at 68 % each, the spectrum
analyser's F3 at 79 % and H2 at 78 %, the MCA's M1, four channels with histograms of 4096 channels, at 60 % of the
LUTs and 71 % of the block RAM, and the DDC receiver with the digitizer at 79 % once the digitizer's adders move into
DSP slices (DDC plan Section 6.4; RTSA plan Section 3; lock-in plan Section 6; MCA plan Section 7).

![Figure 1](figures/flow/org_per_feature.png)

*Figure 1. One image per feature on the mainline platform (Section 2): the ADC capture with lane alignment and equalization and the PCIe DMA come from the mainline image, while the feature core, the stream formatter, the preview scope (or the spectrum analyser's input snapshot) and the DAC stage with AUX OUT's modulator are ours. The arrows carry the interfaces of Section 4: 28 lanes at 536–625 Mb/s, eight 12-bit samples per 156.25 MHz clock, 64-bit words into the formatter, packets of 64-bit words into the DMA, and Gen2 ×4 into the RK3399 at the 752 MiB/s that the maintainer measured. OOS loads one image per mode, at roughly 5–15 s per switch (main note Section 5.3). The clip monitor of Section 4 (Figure 8), also ours, sits between the capture and the feature core and is not drawn here. Script: `scripts_archive/flow_org.py`.*

**Several modes in one image (limited).** All functions sit beside the scope part in one bitstream and switch by a
register write, without reloading (Figure 2). The XC7Z015 does not hold enough of them: the scope part with two
demodulators and a PID servo fits at 79 % of the LUTs, four demodulators reach 92 %, a spectrum analyser with a map
of 512 × 256 counts needs 96 % of the block RAM, and two demodulators with an analyser of 256 × 128 need 97 % of
the LUTs (main note Section 5.8). The organisation of Figure 1 keeps this option open for the combinations that fit,
since the same feature cores can be placed together. The MCA plan's M5 is one: four MCA channels in list mode beside
the time tagger, so that each pulse's energy and arrival time stand on one clock, fit at 71 % of the LUTs and 75 % of
the block RAM (MCA plan Section 7).

![Figure 2](figures/flow/org_modes.png)

*Figure 2. Several modes in one image (Section 2): the mainline capture feeds the scope part, the demodulators and the spectrum analyser at once, all share the DMA, and OOS switches modes by a register write. The device limits it: with the scope part, two demodulators and a PID servo take 79 % of the 46,200 LUTs, four take 92 %, and the analyser's map of 512 × 256 needs 96 % of the block RAM (main note Section 5.8). Script: `scripts_archive/flow_org.py`.*

**Partial reconfiguration (open).** The platform and our services stay in a static region, and only the feature core
is swapped, so the PCIe link stays up and the cold boot is not repeated (Figure 3; main note Section 5.3, route 3).
Nobody has tried it on these scopes, and it needs a floorplan fixed before any feature is built. The chosen
organisation prepares it: the static part is exactly the platform with our services, and the swapped part is exactly
the feature core with its fixed interfaces.

![Figure 3](figures/flow/org_partial.png)

*Figure 3. Partial reconfiguration (Section 2): the ADC capture, the formatter and the PCIe DMA stay in a static region, the feature core alone is swapped from the RK3399, and the link stays up. The floorplan has to be fixed before any feature is built, and nobody has tried the method on these scopes (main note Section 5.3). Script: `scripts_archive/flow_org.py`.*

**Our features patched into a copy of the mainline image (rejected).** A copy of the mainline scope image with our
features written into it would work once, but every upstream fix or new function would have to be merged by hand
into code that has diverged from it (Figure 4). With six images, that work would repeat six times per release.

![Figure 4](figures/flow/org_fork.png)

*Figure 4. Our features patched into a copy of the mainline image (Section 2), rejected: the copy is taken once, and every upstream change has to be merged by hand into code that has diverged from it. Script: `scripts_archive/flow_org.py`.*

**One feature core in two builds (chosen with the first).** Because the feature core meets the rest of the image only
at its interfaces, the same code can be built beside the mainline scope part where it fits, or into a dedicated
image with our preview shell (Figure 5). Beside the scope, the tagger's T1 takes 77 % of the LUTs, the digitizer's S2
76 % and the MCA's M4, with two channels, 73 %, and the high-resolution acquisition modes H1–H4 take 66–75 % (tagging
plan Section 6.2; DDC plan Sections 6.2 and 6.5; MCA plan Section 7). In a dedicated image the tagger's D2 takes
60 %, the lock-in's L1 69 % and the MCA's M1 60 %. Beside the scope, the feature's packets share the DMA's
card-to-host channel with the scope's read path through a packet multiplexer of about 100–200 LUTs, which the tagging
plan leaves uncounted (its Section 6.1).

![Figure 5](figures/flow/org_two_builds.png)

*Figure 5. One feature core in two builds (Section 2): build A puts it beside the mainline scope image (tagger T1 at 77 % of the LUTs, digitizer S2 at 76 %), build B into a dedicated image of the mainline platform with our preview and formatter (tagger D2 at 60 %, lock-in L1 at 69 %). In both, the core takes eight 12-bit samples per clock in and gives 64-bit words out (Section 4). Script: `scripts_archive/flow_org.py`.*

## 3. What comes from mainline and what is ours

The split decides what can be written now and what has to wait. The parts that touch the board's pins, the ADC's
protocol and the PCIe hard block come from mainline. Everything that only processes samples or packets is ours.

| Part | Comes from | What it holds | Cost in the plans |
|---|---|---|---|
| ADC capture | mainline | 28 lanes, alignment, the ADC's set-up, the cores' offset correction | 3,000 LUTs, 2 BRAM36 (estimate) |
| PCIe DMA | mainline | XDMA Gen2 ×4, one channel in each direction | 14,318 LUTs, 28 BRAM36 (published) |
| Registers and clocks | mainline | the register window, clocks derived from the LMX2582's 1.25 GHz | 1,500 LUTs, 1 BRAM36 (estimate) |
| DDR path | mainline | the PS pair through the AXI HP ports, or a ×16 controller for the acquisition chip | AXI paths not estimated; ×16 controller 4,564 LUTs |
| Scope part, in builds beside the scope | mainline | trigger, DDR3 record, read path, the generator's DDS | 10,564 LUTs, 10 DSP, 14 BRAM36 above the platform |
| Stream formatter | ours | arbiter, header, overflow counters, host registers, elastic FIFO | 1,000 LUTs, 2 BRAM36 |
| Preview scope | ours | edge trigger, 16 k samples, decimation | 1,750 LUTs, 5.5 BRAM36 |
| Input snapshot (spectrum analyser) | ours | 1,024 raw samples on request, near-rail counter | 300 LUTs, 1.5 BRAM36 |
| Clip monitor, in every image | ours | every sample against two thresholds per lane, sticky flags, counters and header bits per channel, peak hold, a clip bit per lane to the feature core | 950 LUTs, no BRAM (700 without the peak hold) |
| DAC stage, AUX modulator, stream entry | ours | source selection, interpolation, DDS sum; sigma-delta; host-to-card FIFO | 850, 100 and 850 LUTs; the entry 8 BRAM36 |
| DSP library | ours | NCO, mixers, CIC, half-band and FIR, CORDIC, boxcar | counted inside each feature |
| Feature cores | ours | one per plan note | counted in each plan |
| Host modules | ours, in OOS | loader, ring, parser, one module per feature | software |

The figures are those of the DDC plan (Sections 6.1, 6.4 and 6.7), the RTSA plan (Section 3) and the tagging plan
(Section 6.1). Our code would meet mainline's only at four places: the sample stream, the DMA's packet port, the
register window and the DDR port. Where mainline's own interfaces differ from those of Section 4, a thin adapter on
our side converts them, and mainline's files stay as they are published. Keeping to OOS's register and DMA
conventions also keeps our images close to the open Zynq design that fumingcaps plans to "speak OOS's register and
DMA interface" (main note Section 6.1).

## 4. The interfaces every image uses

The interfaces are what lets one feature core go into either build of Figure 5, and they are what the reference
models have to reproduce bit for bit. The table states each as the notes give it, and marks what no note states.

| Interface | Content and rate | Stated in | Not stated yet |
|---|---|---|---|
| ADC lanes | 28 LVDS lanes carrying 15 Gb/s, 536 or 625 Mb/s each | main note 5.3 | which of the two lane rates holds |
| Sample stream | eight samples per 156.25 MHz clock in every channel mode, $8/m$ per channel for $m$ = 1, 2 or 4 channels; 12-bit codes | DDC plan 2; tagging plan 2 | the word format at the capture's output |
| Clip bits | one bit per lane and clock beside the sample stream, set when that sample lies beyond either of the clip monitor's thresholds | this sketch (proposal; clip monitor below) | — |
| Feature words | 64-bit words into the formatter | DDC 6.1, tagging 4, lock-in 6, RTSA 3, MCA 6 | — |
| Packets | numbered, naming their source, with the index of the first sample and the samples lost since the previous packet | DDC plan 4 | the header layout; the DMA's stream width and user clock |
| Preview records, snapshot | one more packet type | DDC plan 6.4; RTSA plan 3 | — |
| To the RK3399 | four lanes, 752 MiB/s measured at 5 GT/s; at the 2.5 GT/s that Linux and, since pull request #793, OOS set, 821–865 MB/s of payload at most with 128-byte payloads, if the image's endpoint advertises four lanes, which the stock image's does not; a ring of 1 GiB chained by descriptors | main note 6.3; DDC plan 4; `scripts_archive/pcie_gen1_budget.py` | the rate at 2.5 GT/s |
| Registers | 32-bit: 24 in the lock-in core and 8 in the stream entry, both with read-back, and 2 for the snapshot; 16 host registers in the tagger's merger | lock-in 6, DDC 6.7, RTSA 3, tagging 6.1 | the register bus and the address map |
| DDR port | PS pair through the AXI HP ports, written at 2.5 GB/s, 512 MiB (DHO900); acquisition chip behind a ×16 controller, 2.4 GB/s peak, 256 MiB for certain | DDC plan 4; main note 6.1 | the cost of the AXI paths; whether A14 is wired |
| DAC | 14-bit samples at 156.25 MSa/s, one per clock; a host stream through a FIFO of 4,096 × 64 bit with a timed start | main note 5.5; DDC plan 6.7 | the DAC's pins and its clock source |
| AUX OUT | one output driven by a second-order sigma-delta modulator at 156.25 MHz | DDC plan 4 | its accuracy |

The sample stream is eight samples wide in every channel mode, so a feature core sees the same port whatever the
channel mode; only the meaning of the eight lanes changes, $8/m$ consecutive samples of each of $m$ channels. The
DDC plan's record path takes them as eight 16-bit words per write, and the plans' raw-sample delay lines are 96 bits
wide (DDC plan Section 6.5; tagging plan Section 5); which of the two forms the mainline capture delivers is open.

The words into the formatter are 64 bits wide in every plan: the DDC chains' output FIFO of 512 × 64 bit (DDC plan
Section 6.1), the tagger's 64-bit tags and its elastic FIFO of 1,024 × 64 bit (tagging plan Section 4), the
lock-in's output FIFO of 512 × 64 bit (lock-in plan Section 6), the MCA's list-mode records of 64 bits, one per pulse
with its time on the clock count, its height and its flags, through a FIFO of 512 × 64 bit, 8 MB/s at a million
pulses a second (MCA plan Sections 6 and 7), and the snapshot's read-out from 96 to 64 bits (RTSA plan Section 3).
This sketch therefore takes the 64-bit word as the unit of the whole packet path (Figure 6).

![Figure 6](figures/flow/org_stream.png)

*Figure 6. The path from the ADC to the RK3399's RAM in every image (Section 4): the mainline capture delivers eight 12-bit samples per 156.25 MHz clock, the feature core writes 64-bit words into the stream formatter (arbiter, header, elastic FIFO), the preview scope's records enter the formatter as packets of their own, and the mainline DMA (XDMA, 14,318 LUTs) carries the packets over Gen2 ×4 into a ring of 1 GiB that one parser reads. The clip monitor (Figure 8) sits between the capture and the feature core, passes the samples on unchanged and is not drawn here. Script: `scripts_archive/flow_org.py`.*

**The packet header (proposal).** The DDC plan asks for numbered packets that name their source and carry the index
of their first sample and the number of samples lost since the previous packet (its Section 4), and the preview
needs the clock count at its trigger (its Section 6.4). Four 64-bit words hold all of it, plus a type and a length:

| Word | Bits 63–48 | Bits 47–32 | Bits 31–0 |
|---|---|---|---|
| 0 | type (8 bits), source (8 bits) | length in 64-bit words | sequence number |
| 1 | flags | first-sample index, at the source's own rate, bits 47–32 | first-sample index, bits 31–0 |
| 2 | reserved | clock count at the first sample, bits 47–32 | clock count, bits 31–0 |
| 3 | reserved | reserved | samples lost since the previous packet |

The tagger's own words keep their format inside the payload (tagging plan Section 2). The type also says what the
samples are, which OOS's analyser now needs. Pull request #697 (dekajoule/oos) found that the spectrum took
minimum/maximum envelopes for evenly spaced samples, so that a 128 Hz sine reduced to 64-sample extrema showed a
false 64 Hz line. Since its fixes were merged with #700 on 1 December 2026 (commit 7c5b9f4f), the analyser's input
carries whether it holds raw samples, an envelope, Peak or HiRes data, and the FFT refuses envelopes. The preview
therefore sends a record of one sample in
$N$ and a record of minima and maxima of $N$ (DDC plan Section 6.4) under different types, and the parser passes the
second on as an envelope; the RTSA plan's input snapshot holds raw samples and goes on as such. A 48-bit clock count at
$f_\text{clk}$ = 156.25 MHz runs for

$$
T_\text{wrap} = \frac{2^{48}}{f_\text{clk}} = \frac{2.815\times10^{14}}{1.5625\times10^{8}\ \text{s}^{-1}}
= 1.80\times10^{6}\ \text{s} = 20.8\ \text{days} \tag{1}
$$

before it wraps, so the host can unwrap it from the sequence numbers without ambiguity. With a payload of $N$ = 512
words, the depth of the output FIFOs above, the header costs a share

$$
\eta_\text{h} = \frac{h}{h+N} = \frac{4}{4 + 512} = 0.78\ \% \tag{2}
$$

of the link, where $h$ is the header's length in words; at 752 MiB/s that is 5.8 MiB/s. Figure 7 shows how the
sources meet in the formatter and leave as one stream.

![Figure 7](figures/flow/org_packets.png)

*Figure 7. Packets and one parser (Section 4): feature words, preview records or the spectrum analyser's snapshot, and status words with counts, losses and heartbeats enter the formatter, whose header names the source and carries the sequence number, the first-sample index, the samples lost and the length; the DMA writes the packets into the RK3399's ring, and one parser dispatches them by type to pages, servers or files. The header layout is this sketch's proposal (Eqs. 1 and 2). Script: `scripts_archive/flow_org.py`.*

**An ADC clipping warning (proposal).** None of our images shows the raw waveform. The DDC, the lock-in and the
digitizer decimate, the spectrum analyser shows only its span, the tagger keeps only timestamps, and the MCA only
pulse heights. A clipped input therefore corrupts their outputs without a visible sign: a strong signal outside the
band that clips folds its harmonics and intermodulation products into the band, a lock-in reads the reduced
fundamental of a clipped sine as a smaller amplitude, a tagger misplaces the edges of clipped pulses, and an MCA puts
a pulse whose peak reaches the rail into its spectrum at a wrong height. The stock scope shows clipping on its
waveform, and its measurements answer 9.9E37 when clipping spoils them. Under OOS 0.2.3, a clipped trace gave
numbers that looked valid instead. OOS issue #663 (dekajoule/oos, 28 November 2026) reports three cases on a DHO804:
- a sine larger than the screen reads 17.476 Vpp at 2 V/div with a 10× probe, i.e. $17.476/2 = 8.74$ divisions, the
  full range, at every frequency;
- a trace clipped on one side reads 15.9 mV peak-to-peak for a signal of 54.5 mV, with its maximum at the edge of the
  range;
- a trace entirely below the range reads 0 V peak-to-peak and a mean at the edge, so a script that autoranges zooms
  in further, the wrong way.

Pull request #727, merged on 1 December 2026 (commit bb68ef62), closes the issue for the scope mode. Each frame now
carries the volts of the read-out words 0 and 65535 of each channel, the ends of the 8.74 divisions, and a measurement
answers 9.9E37 when the trace's maximum or minimum lies within half a code of them and the clipping spoils that
measurement. The rules follow the stock firmware, measured on a DHO804 with a 1 kHz sine clipped at the top, at the
bottom, at both and off the screen. There, the maximum is spoilt by a clip at the top and the minimum by one at the
bottom, peak-to-peak by either, mean and RMS only by both, and the frequency only off the screen. The pull request
also states that under High Res a clip can go undetected, because the filtered samples may stay short of the ends of
the range, so a check on the output of a filter misses them. Pull request #822, first built in the OOS-plus fork and
merged on 5 December 2026 (commit 89676bc3), names a clipping channel in red at the start of the plot's note line and
adds the query `:CHANnel<n>:CLIPping?`, which answers 1 or 0 by the same test, and 0 with no range (demo, replay), in
record mode or for a channel that is off; it was tested on the host only. It reuses #727's test, so the same limit
under High Res applies to it.
Every one of our images filters before anything is shown, which is why they need a clip monitor of their own, in the shared part of every image and upstream of every
feature core, so that it sees every sample before any filter hides it (Figure 8):
- *Every sample, every lane.* On the sample stream, each of the eight lanes is compared with a lower and an upper
  threshold in every clock. The thresholds are host registers of 12 bits per channel, so they can sit a few codes
  inside the ADC's end codes after mainline's offset correction, or lower if the analog front end saturates before
  the ADC does (Section 10). The lanes are grouped into channels by the channel mode: all eight to one channel, four
  to each of two, or two to each of four.
- *Sticky flags and counters.* Per channel, any clipped sample sets a flag that stays set until the host reads it,
  so one clipped sample between two reads is not lost. A 32-bit counter counts the clocks with at least one clipped
  sample. If every clock clips, it wraps after $2^{32}/156.25\ \text{MHz} = 27.5$ s, so the host reads it at least
  every few seconds and keeps a 64-bit total.
- *A peak hold for the headroom.* Per lane, the largest and the smallest code since the last read are kept, on the
  8 most significant bits. The host combines the lanes of each channel and shows the headroom
  $20\log_{10}(2047/c)$, where $c$ is the peak's distance from mid-scale in 12-bit codes: 1.1 dB for $c = 1800$. The
  8 bits resolve steps of 16 codes, i.e. 0.07 dB just below full scale. The headroom warns before clipping starts,
  while the flag only says that it has.
- *Marking the data.* Per channel, a bit that any clipped sample sets and the next header clears goes into the
  header's flags field, beside a bit that collects the feature core's own saturation flags (a CIC, filter, mixer or
  integrator that saturates rather than wraps). Every packet then says whether its data may be affected. For
  decimated outputs the bit appears in the packet after the event, and a filter's delay can carry the effect into
  the next one or two packets, so the host marks those as well. Captures into DDR3 carry the same headers (below),
  and so do the streams to the PC; the HDMI frames of the main note's Section 5.7 can carry the bits in their status
  pixels.
- *Clip bits to the feature core (proposal).* The monitor passes its comparisons on beside the samples: one bit per
  lane and clock, set when that sample lies beyond either threshold. A feature core that must know which of its own
  results a clipped sample touched reads them, and the others leave them unused. The MCA needs them most, since a
  pulse whose peak reaches the rail has a wrong height. It ORs the bits of each channel per clock, and in each
  channel a window timer that every clipped clock reloads with the shaping span marks the pulse sampled at its flat
  top if any sample of its span clipped; the mark keeps the pulse out of the histogram, sets a flag in its list-mode
  record and counts it apart, the role of an upper-level discriminator or an over-range count in other MCAs. The MCA
  plan adopts this in its Section 6 ("Clipped pulses"), where the record's flags are pile-up, clipped, overflow, an
  upper-level discriminator on the digital height with its own count, and the channel.

The proposed use of the flags field in word 1 of the header:

| Bit of the flags field (word 1, bits 63–48) | Meaning |
|---|---|
| 0–3 | input clipped on channel 1, 2, 3 or 4 since the previous header |
| 4 | the feature core saturated since the previous header |
| 5–15 | reserved |

Counted with the DDC plan's rules (`scripts_archive/clip_monitor_budget.py`), the monitor takes 16 comparisons of
12 bits for the thresholds (192 LUTs raw), 16 of 8 bits for the peak hold (128), four 32-bit counters (128), the
lane grouping, flags and header bits (32) and a read-back of 14 words (128): 608 LUTs and 464 flip-flops raw, i.e.
950 LUTs, 700 flip-flops, no DSP slice and no block RAM with the allowance, 2.1 % of the XC7Z015's LUTs. Without the
peak hold it is 700 LUTs, 1.5 %. Every image carries it, so it adds 1.5–2.1 points to every design point of the
plan notes. The tight ones come close to the 85 % limit: the spectrum analyser's F2, at 82.8 % of the LUTs with the
half-band front end, reaches 84.9 % (RTSA plan Section 3), and with the additions of the RTSA plan's Section 14
it comes to 85.7 %, over the limit, unless the CIC adders move into DSP slices (RTSA plan Sections 3 and 14). The spectrum analyser's near-rail counter then becomes
part of this monitor and can be dropped from its input snapshot.

Passing the clip bits on takes one OR of each lane's two comparisons and a register of 8 bits that keeps them in step
with the samples, 8 LUTs and 8 flip-flops raw: $1.5 \times (608 + 8) = 924$ LUTs, rounded up to 950 as before, or 700
without the peak hold, and $1.5 \times (464 + 8) = 708$, i.e. 750 flip-flops. The MCA's detection of clipped pulses,
the OR of each channel's lanes and per channel the window timer, its span register, the histogram gate and a 32-bit
counter of clipped pulses, adds 550 LUTs and 500 flip-flops for four channels and 300 LUTs and 300 flip-flops for
two. With the monitor and the detection the MCA's design point M1 comes to 63.6 % of the LUTs and M5 to 74.1 %, and
no verdict changes (`scripts_archive/clip_monitor_budget.py`).

The monitor can be checked with an overdriven sine. For $x = A\sin\varphi$ with the phase $\varphi$ uniform over a
period, $|x| > T$ wherever $|\sin\varphi| > T/A$, so a sine of amplitude $A$ exceeds a threshold $T < A$ for the
fraction

$$
p = 1 - \frac{2}{\pi}\arcsin\frac{T}{A} = \frac{2}{\pi}\arccos\frac{T}{A} \tag{3}
$$

of the time. For $A = 1.1\,T$ that is $p = (2/\pi)\arccos(0.909) = (2/\pi) \times 0.430 = 0.274$. A slow sine from
the generator, e.g. at 1 kHz so that the eight samples of a clock agree, with $T$ set to a known code, must then make
the counter grow by $p \times 156.25\ \text{MHz} = 42.7$ million clocks per second, and the peak hold must read the
sine's amplitude.

![Figure 8](figures/flow/org_clip.png)

*Figure 8. The ADC clipping warning (Section 4): a clip monitor in the shared part of every image takes the eight 12-bit samples of every clock straight from the mainline capture and passes them on unchanged to the feature core, with one clip bit per lane and clock beside them as a proposal, which the MCA would use to keep pulses that reach the rail out of its spectrum; it compares each lane with a lower and an upper threshold, keeps a peak hold, and sets per channel a sticky flag, a counter of clipped clocks and a bit for the next packet header, beside the feature core's own saturation flags. The host reads and clears the registers about ten times a second and shows per channel a clip mark held for a second, the count and the headroom, and every packet, record and stream keeps the clip bits. The thresholds' codes, the ADC's code format and where the analog front end saturates are open (Section 10). Script: `scripts_archive/flow_org.py`.*

**Captures into DDR3.** The digitizer, the receiver and the spectrum analyser's I/Q capture write the same packets
into DDR3 and read them out through the DMA afterwards, so one parser serves both routes (DDC plan Section 4). On
the DHO900 the pair of DDR3 chips on the processing system takes them through the AXI HP ports, without a
controller in the fabric, at the 2.5 GB/s the maintainer's image wrote into its 512 MiB (Figure 9). Every model has
the acquisition chip behind a ×16 controller, 4,564 LUTs by a user's report, with 256 MiB reachable for certain and
512 MiB only if its address line A14 is wired (Figure 10; DDC plan Section 4; main note Section 6.1). Beside the scope
part, the scope's record path owns the acquisition chip.

![Figure 9](figures/flow/org_ddr_ps.png)

*Figure 9. Capture into the DHO900's processing-system DDR3 pair (Section 4): the formatter's packets go through write and read paths to the AXI HP ports, with no controller in the fabric, into 512 MiB at the 2.5 GB/s that the maintainer's image measured, and the DMA reads the capture out afterwards. The cost of the AXI paths has not been estimated (DDC plan Section 4). Script: `scripts_archive/flow_org.py`.*

![Figure 10](figures/flow/org_ddr_x16.png)

*Figure 10. Capture into the acquisition DDR3 chip on every model (Section 4): a ×16 controller of 4,564 LUTs, a user's report, with 450 LUTs of capture logic, reaches 256 MiB for certain and 512 MiB only if A14 is wired, at 2.4 GB/s peak; beside the scope part the scope's record path owns the chip (DDC plan Section 4). Script: `scripts_archive/flow_org.py`.*

**The analog outputs.** Each image that drives the generator's connector has one DAC stage (Figure 11). It selects
among eight sources, rotates with a time-shared CORDIC, interpolates to 156.25 MSa/s and adds the DDS, and it can
also take a stream from the host through the stream entry, a clock-crossing FIFO of 32 KiB with a timed start (DDC
plan Sections 4 and 6.7). AUX OUT is driven by its own sigma-delta modulator. Both are ours, and both are needed only
on the models with a generator for the DAC and in the images that use AUX OUT. The MCA's test pulser plays its pulses
through the same DAC stage (MCA plan Section 6).

![Figure 11](figures/flow/org_outputs.png)

*Figure 11. The analog outputs (Section 4): the feature core's outputs at their own rates, or a host stream through the stream entry (32 KiB FIFO, timed start), go to the DAC stage, which feeds the AD9744 with 14-bit samples at 156.25 MSa/s (S models only, flat to 25 MHz at AFG OUT); the DAC stage also feeds the second-order AUX modulator of 100 LUTs, whose 1-bit output at 156.25 MHz is filtered outside to AUX OUT (DDC plan Sections 4 and 6.7). Script: `scripts_archive/flow_org.py`.*

## 5. Clocks and where they cross

Data are lost where clock domains meet, so the crossings belong in the shared services, where they are written and
tested once, and not in each feature.

The LMX2582 makes the 1.25 GHz sample clock, and the fabric clock $f_\text{clk} = f_\text{ADC}/8$ = 156.25 MHz is
derived from it (main note Section 2.2). The plans run everything on that clock: capture, the features, the
formatter, the DAC stage and the AUX modulator (DDC plan Section 1). The DAC takes one sample per clock at the same
rate; whether the FPGA drives the DAC's clock pin is not documented (main note Section 5.5). Two clocks are not stated
in any note: the user clock on the DMA's side and the clock of the processing system's AXI ports. The only crossing
the plans name is the stream entry's FIFO in front of the DAC (DDC plan Section 6.7). Unless mainline runs the DMA's
stream and the AXI ports at 156.25 MHz, two more crossings are needed: card to host in front of the DMA, and into the
processing system's clock in front of the AXI ports. They sit in the formatter and the DDR path, so that a feature
core never sees a second clock (Figure 12).

![Figure 12](figures/flow/org_clocks.png)

*Figure 12. The clock domains (Section 5): the capture, the feature core with the formatter and preview, and the DAC stage with AUX OUT run on 156.25 MHz, derived from the LMX2582's 1.25 GHz; crossings lead into the DMA's user clock (card to host, and host to card through 4,096 × 64 bit) and into the processing system's clock in front of the AXI HP ports. The DMA's and the AXI ports' clocks are not stated in any note; only the host-to-card crossing is named in the plans (DDC plan Section 6.7). Script: `scripts_archive/flow_org.py`.*

## 6. Where the equalization sits

The equalization is one of the parts we would take from mainline, and every feature depends on it, so where it sits
shapes the features' filters. The notes use the word for two different corrections.

**Matching the eight interleaved cores.** The maintainer's images correct the cores' offsets in the capture, which
brings the spread of their means from about 20 to about 1.3 codes and the offset spurs at multiples of $f_s/8$ down
by 23.7 dB (main note Section 5.8). The gain and timing mismatches that remain leave core spurs of −67.9 dBc at
1 MHz, −69.0 dBc at 10 MHz and −55.2 dBc at 50 MHz (main note Section 5.10), and correcting gain and timing would add
at most 0.1 dB of SINAD up to 10 MHz (main note Section 5.13). The DDC chains place the offset pattern on the nulls
of their first stage (DDC plan Section 3), the tagger's code-density calibration absorbs the cores' gains (tagging
plan Section 7), and the MCA's boxcar of one clock holds each of a channel's cores once per sample, so that what the
correction leaves of the offset pattern cancels in its trapezoid for any rise time and the cores' gains average to
one (Eq. 16 of the MCA plan, its Section 5). The core matching therefore belongs to the mainline capture, and our
features need nothing beyond what it delivers.

**Correcting the analog front end's response.** Three places were considered:
- **In the platform, at the full rate (open; Figure 13).** One correction would serve the scope and every feature,
  if mainline builds it. At eight samples per clock a FIR needs eight times its taps in multipliers, and the stock
  DHO image's dormant FIR of 16 taps in 4 branches, whose place in the data path is unknown, suggests that the stock
  design runs it at twice the clock or behind a decimator (main note Sections 2.3 and 5.3). On the MHO900 the stock
  image uses this FIR to set the model's bandwidth, by forum reports (main note Section 7).
- **In each feature's compensation filter (planned; Figure 14).** After decimation the samples are far fewer, and the
  analog response goes into the coefficients of the filter that already corrects the CIC's droop, with no block of
  its own. This is what the plans do: the RTSA plan puts the analog equalising into the compensation filter's
  coefficients for time-domain outputs and corrects spectra per column with a table of $C$ × 16 bits, about 200
  LUTs, for $C$ columns (RTSA plan Section 3). The response is measured on our own unit and loaded through the
  registers.
- **On the host (limited; Figure 15).** Receiver software can correct a stream with a fixed curve, as the DDC plan
  does for the droop of its chains (DDC plan Section 6.3), but outputs and decisions made in the FPGA see the
  uncorrected response: the DAC, AUX OUT, triggers and the tagger's thresholds.

The organisation takes the second place now and keeps the first open: if the mainline image equalizes at the full
rate, our compensation filters drop the analog part and keep the droop.

![Figure 13](figures/flow/org_eq_platform.png)

*Figure 13. Equalization in the platform (Section 6): a full-rate FIR after the mainline capture would correct every sample for the scope and each feature; its cost at eight samples per clock is not known, and the stock DHO image's dormant FIR (16 taps in 4 branches) sits at a place in the data path that is unknown (main note Sections 2.3 and 5.3). Script: `scripts_archive/flow_org.py`.*

![Figure 14](figures/flow/org_eq_feature.png)

*Figure 14. Equalization in each feature's compensation filter (Section 6): after the NCO and the CIC the samples are far fewer, and the filter that corrects the droop also takes the analog response, measured on our own unit, into its coefficients, as the RTSA plan does for time-domain outputs (its Section 3). Script: `scripts_archive/flow_org.py`.*

![Figure 15](figures/flow/org_eq_host.png)

*Figure 15. Equalization on the host (Section 6): software corrects the received stream with a fixed curve, as the DDC plan does for its droop (its Section 6.3), but the DAC, AUX OUT, triggers and the tagger's thresholds act on the uncorrected response. Script: `scripts_archive/flow_org.py`.*

## 7. The host side

One loader, one ring and one parser serve every image, so a new feature adds only its own module. OOS loads the
image for the mode: over JTAG today, as the maintainer does; later from a flash slot with an own boot monitor, or on
the MHO900 as a file at every start, 3.0 s (main note Section 5.3). A switch unbinds the PCIe drivers, loads the
image and rebinds them, roughly 5–15 s by the main note's estimate; four cold starts were measured at about 4 s extra
each (main note Section 5.3). The DMA writes into a ring of 1 GiB, mapped once and chained by descriptors (DDC plan
Section 4). The parser hands each packet to the module of its type, which sets the feature's registers, draws its
page and accounts for losses; streams leave through a TCP server beside SCPI on port 5555, a USB bulk interface
estimated at 27–40 MB/s, or files (DDC plan Section 4). Register writes take 60–70 µs each under OOS today (main
note Sections 4.1 and 5.4). OOS is written in Rust, with the GPU helper `oos-gpu` in C (RTSA plan Section 7), so the
host modules would be Rust modules in OOS's tree (Figure 16). The clip monitor of Section 4 is read with the other
registers, about ten times a second. OOS shows per channel a red clip mark, held for at least a second after the
last event so that short events stay visible, the count since the run started and the headroom; it answers a SCPI
query and writes the state into each file's metadata. The SCPI side follows the scope mode since pull request #727,
so that a script behaves alike in every mode: a value that OOS derives from flagged data, a lock-in amplitude or a
band power, answers 9.9E37 as the stock firmware's measurements do. Issue #663 proposed a query per channel,
which #727 did not add; pull request #822 added it to the scope mode on 5 December 2026 as
`:CHANnel<n>:CLIPping?`, answering 1 or 0. Our images answer the same query from the clip monitor, so that a script reads it alike in every mode, and a second query per channel returns the count and
the headroom for scripts that still want the number.
The peak hold tells apart the cases the issue shows
to be misread: a trace clipped on one side has one extreme beyond a threshold, and a trace entirely outside the range
has its largest and its smallest code beyond the same threshold, where a peak-to-peak value would read 0. It only
warns and never changes a range by itself. The MCA
plan's autorange runs in OOS on request before a spectrum, from the monitor's peak hold and flags and the MCA's
baseline mean and clipped count, and keeps the range fixed during the run (MCA plan Section 6). The MCA's module
builds histograms of any size from the list-mode records, gates spectra by time and finds coincidences between
channels, and in its design point M5 with the tagger's tags, all in software (MCA plan Sections 6 and 7).

**Upstream's rule for such modules.** OOS's ADR 0083, accepted on 27 November 2026, makes every loop that runs over
each sample of a frame a kernel from a small, named set: unpacking the FPGA's words into codes, the minimum and maximum
per screen column, deposits into the phosphor map, sums of samples and of their squares over a range. Each kernel has
one portable reference in `oos-dsp`, in safe Rust that names no register and no board. A board family, or the backend
of a family's own FPGA image, may register faster versions for its native data layout, and the record names "an
acquisition image of our own with its own record format" as one such case. The family fills one table at start-up,
every kernel it leaves out falls back to its reference, and each registered kernel must give the same output as its
reference on the family's recorded frames and on generated edge cases, or stay within a stated bound for floating
point. `libc` stays the only dependency, so vector code goes through `core::arch` (main note Sections 6.3 and 9). For
our images this fixes the shape of the host side: each image's backend registers the kernels for its packet layouts,
for example the unpacking of its 64-bit words, and an image whose backend registers none is still correct, only
slower.

![Figure 16](figures/flow/org_host.png)

*Figure 16. The host side (Section 7): the image loader (JTAG now; a flash slot, or a file on the MHO900) and the driver reload, roughly 5–15 s per switch, prepare the DMA ring of 1 GiB with chained descriptors; one packet parser serves every image, a feature module sets the FPGA's 32-bit registers (60–70 µs per write today), shows the feature and accounts for losses, and streams leave through a TCP server beside SCPI, USB bulk or files. Under OOS's ADR 0083 the module's per-sample loops are kernels with portable references in `oos-dsp`, and each image's backend registers faster versions for its packet layouts (Section 7). Script: `scripts_archive/flow_org.py`.*

## 8. How the code would be laid out

The layout keeps mainline's files untouched and lets each feature build into both kinds of image. As a sketch, one
repository:

```
mainline/          the mainline image's sources as published, never edited
shell/             our services: stream formatter, clip monitor, time base, preview scope, input snapshot,
                   DAC stage, AUX modulator, stream entry, register pages, adapters to mainline
dsp/               shared blocks: NCO, mixers, CIC, half-band and FIR, CORDIC, boxcar
features/ddc/      narrowband and wideband DDC, digitizer
features/lockin/   reference chain, FLL and PLL, rotation, time-constant filter, outputs
features/tagger/   detector lanes, interpolators, merger, histograms, snippets, edge map
features/rtsa/     front end, FFT engines, map engines, H formatter, traces, mask trigger
features/mca/      front boxcar, pole-zero corrected trapezoid, fast filter and pile-up, flat-top sample,
                   baseline restorer, timers, histograms, list mode, test pulser
images/            one top level per design point, e.g. tagger D2, lock-in L1, DDC receiver, MCA M1
models/            bit-true NumPy models and test vectors, one per block
host/              the OOS side: loader, ring, parser, and per image a backend module that
                   registers the kernels for its packet layouts (OOS ADR 0083)
```

Five rules go with it.
- **A block is done when its HDL matches its model bit for bit.** Every plan already asks for this in its first step:
  the DDC plan's Step 1, the lock-in plan's Step 1, the tagging plan's Step 1 and the MCA plan's Step 1.
- **The toolchain follows mainline's, and for the XC7Z015 that means Vivado.** Neither the openXC7 nor the F4PGA
  database covers the part, while Vivado's free ML Standard Edition lists it, and the MHO900's XC7K160T, among its
  supported devices (AMD UG973, 2024.2, "Supported Devices", Table 1), needs no licence since 2016.x (same page)
  and runs only on x86-64 hosts (UG973, "Supported Operating Systems"). The same page notes that some devices may
  have bitstream generation under licence control, so the first build of an image for either part settles that.
  The XDMA core, AMD's DMA/Bridge Subsystem for PCI Express, comes at no additional cost with Vivado under its end
  user licence (PG195 v4.2, "Licensing and Ordering"). The moves of adders into DSP
  slices need the DSP48E1 primitives instantiated by hand (DDC plan Section 6.3).
- **Each feature reads only the interfaces of Section 4.** Through them a feature is built into either kind of image
  of Figure 5.
- **Host code follows OOS's ADR 0083.** Every per-sample loop on the host is a kernel with a portable reference in
  `oos-dsp`, and a faster version for one of our layouts goes in only with its proof of equal output (Section 7).
- **No vendor-derived material.** OOS accepts nothing derived from the vendor's bitstream or files (main note Section
  5.3, ADR 0030), and the same must hold for our blocks if they are to be merged. The licences are open: OOS is
  GPL-2.0-or-later, fosphor's FPGA core, which the spectrum analyser would reuse, is LGPL-3.0-or-later (RTSA plan
  Section 7), and the licence of the mainline image is not known.

## 9. What can be done now, and what waits for mainline

Everything that does not touch the board can start now; everything that does waits for the mainline image
(Figure 17).
- **Now.**
  - Bit-true NumPy models of every filter, run on records taken with the stock FPGA (DDC plan Step 0; tagging plan
    Step 0; RTSA plan Step 0; lock-in plan Step 0; MCA plan Step 0, a software MCA on the stock FPGA's
    frames, against which its blocks are simulated bit-exactly in its Step 1).
  - The interfaces and the packet header of Section 4.
  - The feature cores written alone and simulated bit-exactly against those models (Step 1 of each plan).
  - The host's parser and the kernels for our packet layouts, each proven equal to its portable reference on
    recorded or synthetic packets, as ADR 0083 asks (Section 7).
- **After the mainline image is public.**
  - The first image: the digitizer on the shell of ADC capture, DMA, formatter and preview, which every later image
    keeps (DDC plan Step 2).
  - Then the feature images one by one, each with the checks its plan lists.
  - Then the OOS pages and servers.

![Figure 17](figures/flow/org_order.png)

*Figure 17. The order of the work (Section 9): bit-true models on stock recordings, the interfaces, the feature cores simulated alone against the models and the host parser can be done now; the first image (the digitizer on the shell), the feature images and the OOS pages and servers wait for the mainline image with its capture, equalization, DMA and DDR path. Script: `scripts_archive/flow_org.py`.*

## 10. Open questions

- **The mainline image's interfaces.** Open are the word format at the capture's output, the DMA's stream width and
  user clock, the register window's layout, and whether the lane alignment holds across power cycles (main note
  Section 6.3).
- **Whether mainline equalizes at the full rate.** It matters which corrections it applies and at what cost
  (Section 6).
- **The packet header.** The layout above is a proposal to settle with the parser.
- **The link at 2.5 GT/s.** The 575 and 752 MiB/s were measured at 5 GT/s. Linux drives the RK3399's PCIe at
  2.5 GT/s only since commit 84d08ff902f1, after Rockchip warned of a possible "catastrophic failure" at 5 GT/s.
  2.5 GT/s is the only rate that the RK3399 data sheet lists (Rev 2.1, 2020, p. 24) and the only one at which it
  characterises the PCIe PHY (Table 3-15, p. 73). Since 3 December 2026 OOS requests the same in the DHO's device tree on every boot, keeping the request for four
  lanes (pull request #793, commit 0dc97c1e, which closed issue #769). On a DHO924S the stock FPGA image's endpoint
  advertised 5.0 GT/s on two lanes at most, so the stock link trained 2.5 GT/s ×2, as it also did on a DHO804 after a
  cold start, with no DMA timeouts (comment on #793, 4 December 2026); our images' endpoints have to
  advertise four lanes to train 2.5 GT/s ×4. A lane then carries $2.5\ \text{GT/s} \times 8/10 / 8\ \text{bit} = 250$ MB/s, and posted writes with the 128-byte
  payloads both ends are set to (main note Section 5.5) and 20–28 bytes of overhead each leave 82–86 % of it as
  data. Four lanes give 821–865 MB/s, only 4–10 % above the 788.5 MB/s measured, and two give 410–432 MB/s, below
  the 575 MiB/s measured on two lanes (`scripts_archive/pcie_gen1_budget.py`). 256-byte payloads would raise this
  to 914 and 457 MB/s, but would need a larger maximum payload size than the stock set-up uses. The streams of the
  RTSA, tagging and MCA plans fit four lanes, while the DDC plan's widest streams run at whatever the link carries
  and shrink with it. Whether 752 MiB/s holds at 2.5 GT/s needs a measurement. The stock image's served payload, the
  baseline on the same unit, can be read since 3 December 2026 from the `PAYL,<reads>,<frames>,<bytes>` field that
  ends `:SYSTem:PIPeline:STAGes?` (pull request #811): two answers $\Delta t$ apart give
  $\Delta\text{bytes}/\Delta t$.
- **A trial at 5 GT/s in our fork.** We shall try 5 GT/s when we develop our own fork of OOS, so that its risk is
  measured rather than assumed. The case against it is a specification and a warning, not a failure seen on a DHO:
  the RK3399 data sheet lists and characterises only 2.5 GT/s and names no other rate (Rev 2.1, 2020, p. 24;
  Table 3-15, p. 73), and the Linux commit 84d08ff902f1 says that Rockchip gave its warning "informally without
  issuing a proper errata, and the particulars are thus unknown". The stock link ran at 5.0 GT/s ×2 on a DHO924S
  until pull request #793 requested 2.5 GT/s. Rigol's own stock system asks for 5 GT/s too: the probe archive of a
  DHO1074 filed with issue #619 (Linux 4.4.126) has `max-link-speed = <2>` and `num-lanes = <4>` in its device tree,
  and its kernel log holds "current link width is x2" but not "gen2 timeout, fall back to gen1!". In Rockchip's 4.4
  driver (`pcie-rockchip.c`, branches develop-4.4 and release-4.4) both messages are debug messages of
  `rockchip_pcie_init_port`, the second printed when the retrain to 5 GT/s times out after 500 ms, so the link most
  likely reached 5 GT/s on that unit, and its log of about 19 minutes shows no PCIe error. That is a reading of the
  log, not of the link registers, and it assumes that Rigol's kernel carries that driver, whose messages it prints
  word for word. The fork has to request 5 GT/s again in the device tree
  (`max-link-speed = <2>`) and, on a kernel that carries 84d08ff902f1, revert that commit, which is marked for the
  stable series and otherwise forces 2.5 GT/s whatever the device tree asks. For our images the trial runs the same
  ×4 image at 2.5 and at 5 GT/s. At 5 GT/s four lanes carry 2000 MB/s raw, about $2000 \times 128/156$ to
  $2000 \times 128/148$, i.e. 1640–1730 MB/s of data with the overhead above, so a rate above the 821–865 MB/s of
  2.5 GT/s would show both that the RK3399 takes more than the 788.5 MB/s measured and that 5 GT/s pays for that
  image. Before any measurement of ours rests on 5 GT/s, the image writes a known sequence at full rate for hours,
  cold and warm, and the host checks every word and logs every retraining. The link's own CRC and replay detect and
  resend errors on the wire, so only such a data check sees a fault that passes them. For the stock ×2 endpoint the same
  comparison uses the `PAYL` counter of pull request #811 at both speeds.
- **Where the input clips, and in which code.** Not known are whether the ADC delivers offset-binary or
  two's-complement codes, whether it marks over-range samples on its lanes itself, and whether the analog front end
  saturates before the ADC reaches its end codes. The clip monitor's thresholds and the signedness of its comparisons
  follow from them. The RTSA plan's Step 0 finds where an overdriven input stops, from raw records of the stock
  scope. Issue #663 gives three settings measured on a DHO804 under OOS 0.2.3: 2 V/div with a 10× probe, 10 mV/div
  and 20 mV/div. In each, the clipped readings sit at the edge of OOS's range, $\pm 4.37$ divisions from the centre,
  which the issue reads as the ADC's limit. At those settings the front end therefore does not stop the signal
  visibly short of the last codes; whether it compresses the last part of the range, and how the other ranges behave,
  needs the raw codes.
- **The DAC.** Its pins and clock source are undocumented (main note Section 5.5).
- **The licences.** They are open for our blocks and unknown for the mainline image.
- **The MHO900.** It needs a platform of its own: a 250 MHz fabric clock with 16 samples per clock, and on the boards
  with the FMK230T, Fudan's tools. The organisation carries over, the platform does not (main note Sections 5.8 and
  7).
