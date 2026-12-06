EDITS_A = [
# ---- Section 1 ----
("T1",
 r"""- Fill histograms in the FPGA that see every detected event whatever the output rate: start–stop intervals and the
  cross-correlation of two channels (a $g^{(2)}$ measurement), with rate counters and a pulse on AUX OUT for
  coincidences.""",
 r"""- Fill histograms in the FPGA that see every detected event whatever the output rate: start–stop intervals and the
  cross-correlation of two channels (a $g^{(2)}$ measurement), with rate counters. The merger, which feeds the
  histograms, also gives a pulse on AUX OUT for each coincidence of events on chosen channels.""",
 "The AUX OUT logic is counted in the merger and time base (tt_budget.py: 'Gate, markers and the AUX OUT pulse', "
 "lump 80/80, in the merger block), not in the histograms. The merger's output is the time-ordered stream of every "
 "detected event, before the elastic FIFO, so it is the stream that can feed a coincidence pulse; this names which "
 "events feed it. 'Chosen channels' is the minimal implied choice (a coincidence needs two channels)."),
("T5",
 r"""- Run as an image of its own with a basic preview scope in place of the full scope part (design point D2 of""",
 r"""- Run as an image of its own with a basic preview scope in place of the scope's own blocks (design point D2 of""",
 "'Scope part' keeps the main note's meaning, the fixed part of an image that keeps the scope (29,382 LUTs). D2 keeps "
 "the DMA, ADC capture and registers (18,818 LUTs), so the preview replaces only the difference, 10,564 LUTs, named "
 "'the scope's own blocks' and defined in Section 6.1."),
# ---- Section 2 ----
("T8",
 r"""crossing per clock and has its own interpolator. Two crossings at least two sample intervals apart therefore always""",
 r"""crossing per clock and has its own interpolator, to which a pair multiplexer, set by the lane selection, passes the
two samples $v_k$, $v_{k+1}$ that straddle the lane's first crossing. Two crossings at least two sample intervals
apart therefore always""",
 "tt_budget.py, detector block: 'Pair multiplexer into each lane, 2:1 of 2 x 12 bit, 4 lanes' (4 x mux(2, 24)) and "
 "'Lane selection: first of two pairs and polarity'. A lane covers two intervals, i.e. two candidate pairs; the 2:1 "
 "selects the pair of the first crossing, which the lane selection decides. The text and table named the item without "
 "its function."),
("T8",
 r"""The plan names the pair multiplexers without describing them; the figure places them where each lane's samples meet its interpolator.""",
 r"""Each lane's pair multiplexer, set by the lane selection, passes the two samples that straddle the lane's first crossing to its interpolator.""",
 "Caption gap closed by the function now stated in Section 2 (from tt_budget.py's detector items)."),
("T8",
 r"""for the last sample of the previous clock). A table indexed by the interval and by $x$ then corrects $t$ for the
interpolation's bias and for the cores' timing (Section 3, Eq. 12).""",
 r"""for the last sample of the previous clock). A table indexed by the interval and by the top 9 bits of $x$ then corrects
$t$ for the interpolation's bias and for the cores' timing (Section 3, Eq. 12). As a plain look-up it rounds the
calibrated time to steps of $T_s/512$, 1.56 ps in the one-channel mode or $1.56/\sqrt{12} = 0.45$ ps rms, small beside
the noise term of Section 3.""",
 "The table holds 2 intervals x 512 values (tt_budget.py: bram(1024, 18), 0.5 BRAM36) and x has 12 bits, so 9 bits "
 "address it. No multiplier or second table read for interpolating between entries is counted (the lane's only DSP "
 "forms x), so plain look-up is the plan's implied choice. Step: 0.8 ns/512 = 1.5625 ps; rms 1.5625/sqrt(12) = "
 "0.451 ps; against 1.4-1.8 ps noise (Section 3 table) it adds sqrt(1.8^2+0.45^2) - 1.8 = 0.06 ps. Two-/four-channel "
 "steps are 3.1/6.25 ps (0.9/1.8 ps rms), small beside 2.6/19 ps."),
("T8",
 r"""The plan does not say how the 12-bit $x$ addresses the 512 table values or what the 16-bit correction add adds.""",
 r"""The top 9 bits of $x$ address the 512 table values per interval, a plain look-up with steps of $T_s/512$ (Section 2); what the 16-bit correction add adds is open (Section 9).""",
 "Caption follows the addressing written into Section 2; the correction add's purpose cannot be settled from the "
 "plan or the scripts and goes to Section 9."),
# ---- Figure 6 caption ----
("T1",
 r"""*Figure 6. The time tagger and its edge previews. Middle row: the tagging path, which sees every sample. Top: the
scope part kept in the same image (preview P3). Bottom: the delay line and the snippets of selected events (preview
P1), the equivalent-time edge map (preview P2), the histograms with the AUX OUT pulse, and the host. Solid arrows
carry samples or tags; the dashed line is read by the host through the DMA. Script:
`scripts_archive/tt_block_diagram.py`.*""",
 r"""*Figure 6. The time tagger and its edge previews. Middle row: the tagging path, which sees every sample; the merger,
which never stalls, also drives the AUX OUT pulse. Top: the scope's own blocks, kept in the same image (preview P3).
Bottom: the delay lines of the raw samples, tapped before the optional CFD, one for the snippets of selected events
(preview P1) and one for the equivalent-time edge map (preview P2); the histograms; and the host. P1 takes each
selected event from the detection and a copy of its tag from the interpolators, and sets the snippet bit in that tag.
Solid arrows carry samples or tags; the dashed line is read by the host through the DMA. Script:
`scripts_archive/tt_block_diagram.py`.*""",
 "Items 1, 3, 4 and 5 together: AUX OUT is in the merger block (tt_budget.py); P1 and P2 each count their own 96-bit "
 "delay line (srl(96, 16) and srl(96, 32)); both need raw v (pulse height, baseline, bias template), so the tap is "
 "at the ADC capture, before the CFD; P1's tag FIFO needs the event's tag, which is assembled in the interpolator "
 "(time assembly item), and P1 sets bit 58 there. The top box shows the trigger, DDR3 record and read path only, "
 "i.e. the scope's own blocks. Matches the tt_block_diagram.py change in tagging_figures.json."),
# ---- Section 3, CFD ----
("T9",
 r"""armed when $v$ exceeds an arming level. This costs one multiplier per sample (Section 6). Alternatively (Figure 14), software can""",
 r"""armed when $v$ exceeds an arming level. This costs one multiplier per sample and a 16:1 selection of the delayed
sample per position (Section 6), which offers 16 delays, $D$ = 1 to 16 samples or 0.8–12.8 ns in the one-channel mode;
the fraction $f$ and the delays used in the two- and four-channel modes are open (Section 9). Alternatively
(Figure 14), software can""",
 "tt_budget.py, CFD block: 'Delayed sample v(k-D): 16:1 selection per position, 8 x 12 bit' and 'Delay and fraction "
 "registers'. 16 inputs give 16 values of D; D = 0 gives y = (f-1)v without a usable zero crossing, so 1-16 is the "
 "implied range: 16 x 0.8 ns = 12.8 ns. In the other modes the 16 inputs span fewer samples of one channel unless "
 "more history is held, and neither f nor the history is given, so both go to Section 9."),
("T9",
 r"""The plan states neither $f$ nor the range of $D$.""",
 r"""The 16:1 selection offers 16 delays, $D$ = 1 to 16 samples (0.8–12.8 ns in the one-channel mode); $f$ and the delays used in the other channel modes are open (Section 9).""",
 "Caption follows Section 3 and the new open item."),
# ---- Section 4 ----
("T6",
 r"""is then lost, and counted. For events""",
 r"""is then lost, and counted by the merger's lost-event counter of that channel, which the heartbeats report
(below). For events""",
 "Two counter sets exist: one 32-bit lost-event counter per lane (interpolator item, feeding the overflow records of "
 "a full lane FIFO) and the merger's 'Counters of detected (48 bit) and lost (32 bit) events, 4 channels' (feeding "
 "the heartbeats). A lane-sharing loss happens in the lane selection, before the interpolator and its FIFO, and is "
 "a single lost event, not a gap, so the per-channel merger counter is the one that can count it without an "
 "overflow record. Design choice named in the reply."),
("T2",
 r"""overflow records from the lanes' lost-event counters, the AUX OUT logic,""",
 r"""overflow records from the lanes' lost-event counters and from the elastic FIFO's drops, the AUX OUT logic,""",
 "Under the chosen behaviour the elastic FIFO also produces overflow records."),
("T2",
 r"""The plan counts the AUX OUT logic here without saying which events feed it, and does not say whether the merger stalls or drops at the elastic FIFO when the link falls behind (Section 4).""",
 r"""The merger never stalls: when the link falls behind, the elastic FIFO drops the event tags it cannot take, the merger counts them per channel and marks them with an overflow record, and the histograms and the AUX OUT logic, which watches the same output for coincidences of chosen channels, still see every tag (Section 4).""",
 "Resolves both caption gaps with the behaviour chosen in the brief and written into Section 4."),
("T2",
 r"""provided the software keeps up. Bursts above the link rate fill the FPGA's FIFOs, 3,072 tags in
all, within 38 µs at the merger's full rate.""",
 r"""provided the software keeps up. The FPGA's FIFOs hold
$4\times512 + 1{,}024 = 3{,}072$ tags in all, but since the merger never stalls, only the elastic FIFO's 1,024 take up
a burst above the link rate. Against the ×2 link, which drains $575 \times 2^{20}\ \text{B/s} / 8\ \text{B} = 75.4$ M
tags/s, the merger's full rate of 156.25 M tags/s fills it at 80.9 M tags/s, i.e. within
$1{,}024 / 80.9\ \text{M/s} = 12.7$ µs. The lane FIFOs fill only when the detected rate exceeds one tag per clock.""",
 "tt_budget.py rates(): fifo = 4*512 + 1024 = 3,072, fill time = 3072/(156.25e6 - 575*2^20/8) = 3072/80.88e6 = "
 "37.98 us, i.e. the 38 us assumes the x2 DMA drain 575 MiB/s / 8 B = 75.37 M tags/s and lets all four lane FIFOs "
 "back up behind the link, which needs a stalling merger. With the merger never stalling, the lane FIFOs drain at "
 "one tag per clock whatever the link does, so only the elastic FIFO buffers the link: 1024/80.88e6 = 12.66 us "
 "(x4 link: 1024/(156.25e6 - 98.57e6) = 17.8 us). The 38 us figure therefore cannot stay; see the tt_budget.py "
 "printout change in tagging_figures.json."),
("T2",
 r"""Buffering from the merger to the destinations (Eq. 17): the FPGA's FIFOs hold 3,072 tags in all, PCIe Gen2 ×2 or ×4 carries""",
 r"""Buffering from the merger to the destinations (Eq. 17): the merger never stalls, so a burst above the link rate fills the elastic FIFO, 1,024 of the FPGA's $4\times512 + 1{,}024 = 3{,}072$ tags, within 12.7 µs at the merger's full rate against the ×2 link's 75.4 M tags/s; PCIe Gen2 ×2 or ×4 carries""",
 "Same arithmetic as the Section 4 sentence; the tt_buffering image change relabels the FIFO block to match."),
("T2",
 r"""**Losses are marked, not hidden.** When a lane's FIFO is full, its lost-event counter runs, and an overflow record
follows as soon as there is room, with the time of the first lost event and the count (Figure 18). Heartbeats carry each
channel's counts of detected and of lost events. For any interval, the host can therefore check that the tags
received plus the losses reported equal the events detected, and so know which intervals are complete. The FPGA's
histograms (Figure 19) are filled at the merger's output, before the elastic FIFO and the DMA, so they see every detected event
up to 156 M events/s even when the link drops tags.""",
 r"""**Losses are marked, not hidden.** The merger never stalls: it takes one tag per clock from the lane FIFOs whatever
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
detected event up to 156 M events/s even when the link drops tags.""",
 "Writes the never-stall behaviour chosen in the brief, which keeps the promise that the histograms see every "
 "detected event up to 156 M events/s when the link drops tags. Counted where: lane FIFO losses in the lane's 32-bit "
 "counter; elastic drops and lane-sharing losses in the merger's per-channel lost counters (tt_budget.py 'Counters "
 "of detected (48 bit) and lost (32 bit) events, 4 channels'); reported: heartbeats for all per-channel counts, "
 "overflow records (merger item 'Overflow records: time of the first lost event and the count') for FIFO losses. "
 "Design choices named in the reply: elastic drops also get overflow records; records wait for room. No item was "
 "added, so the block figures and design points are unchanged."),
("T2",
 r"""and overflow records with the time of the first lost event, followed by a count word, all merged""",
 r"""and overflow records from a full lane FIFO or the full elastic FIFO with the time of the first lost event, followed by a count word, all merged""",
 "Figure 18 caption follows Section 4: overflow records come from both FIFOs."),
("T2",
 r"""The plan gives one heartbeat per millisecond only as an example.""",
 r"""Heartbeats and overflow records wait for room in the elastic FIFO, and the heartbeats' counts include the lane-sharing losses, which have no overflow record. The plan gives one heartbeat per millisecond only as an example.""",
 "Caption states where the lane-sharing losses are reported (item 6) and that records are not dropped (item 2)."),
("T1",
 r"""all fed from the merger's output before the elastic FIFO, plus the AUX OUT pulse for coincidences.""",
 r"""all fed from the merger's output before the elastic FIFO, beside the AUX OUT pulse for coincidences, which reads the same output but is counted in the merger and time base (Figure 16).""",
 "AUX OUT logic is itemised in the merger block of tt_budget.py; the figure draws it here because it reads the "
 "same stream."),
("T1",
 r"""the bin width or the coincidence window, and it counts the AUX OUT logic in the merger and time base block.""",
 r"""the bin width or the coincidence window.""",
 "The AUX OUT placement is no longer a gap; the other gaps in this sentence are outside the listed items and stay."),
]
