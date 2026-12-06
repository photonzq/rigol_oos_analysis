EDITS_B = [
# ---- Section 5 ----
("T5",
 r"""same kind of dead time, for 1,750 LUTs and 5.5 BRAM36 instead of the scope part's 10,564 LUTs and 14 BRAM36.""",
 r"""same kind of dead time, for 1,750 LUTs, 1,600 flip-flops, no DSP slice and 5.5 BRAM36 instead of the 10,564 LUTs,
11,137 flip-flops, 10 DSP slices and 14 BRAM36 of the scope's own blocks (Section 6.1).""",
 "Item 5 rename and item 9 counts. Preview scope: tt_budget.py block (1144, 1047, 0, 5.5) raw -> LUTs "
 "ceil50(1.5 x 1144 = 1716) = 1,750, FFs ceil50(1.5 x 1047 = 1570.5) = 1,600, 0 DSP, 5.5 BRAM36; also D2 - D1 = "
 "27,668 - 25,918 = 1,750 LUTs, 33,103 - 31,503 = 1,600 FFs, 13 - 13 = 0 DSP (BRAM 70 - 65 = 5 only through the "
 "rounding of 64.5 up to 65). Scope's own blocks: SCOPE_PART - INFRASTRUCTURE = (29,382 - 18,818, 34,090 - 22,953, "
 "10 - 0, 45 - 31) = (10,564, 11,137, 10, 14); the DDC plan's Section 6.4 gives the same 1,750 LUTs and 1,600 FFs."),
("T5",
 r"""The preview scope takes 1,750 LUTs, no DSP slice and 5.5 BRAM36, against the scope part's 10,564 LUTs and 14 BRAM36 (Section 5).""",
 r"""The preview scope takes 1,750 LUTs, 1,600 flip-flops, no DSP slice and 5.5 BRAM36, against the 10,564 LUTs and 14 BRAM36 of the scope's own blocks (Section 6.1).""",
 "Same rename and counts as Section 5. The shared image (flow_ddc.py preview_scope) carries no 'scope part' text, "
 "so no image change."),
("T3",
 r"""samples around the crossing go into a second FIFO together with the event's tag, and the tag's snippet bit tells the
host which events have one. Whole clocks are taken from a delay line: four clocks (32 samples, 25.6 ns) in the
one-channel mode, eight in the two-channel mode, and sixteen in the four-channel mode, where each snapshot then holds
all four channels. With 16-bit samples, a snippet and its tag take 72 B in the one-channel mode and 264 B in the
four-channel mode, so $10^{4}$ snippets per second use 0.72–2.6 MB/s of the link.""",
 r"""samples around the crossing go into a second FIFO together with a copy of the event's tag. The selection is made on
the detector's crossings, so that the snippet bit can be set in the event's tag when its interpolator assembles it,
and the host knows which events have a snippet. Whole clocks of the raw samples $v$, taken before the optional CFD
since the pulse height and the baseline need them, come from a delay line of 16 clocks that belongs to the snippets:
four clocks (32 samples, 25.6 ns) in the one-channel mode, eight in the two-channel mode, and sixteen in the
four-channel mode, where each snapshot then holds all four channels. With 16-bit samples, a snippet and its tag take
$4 \times 8 \times 2\ \text{B} + 8\ \text{B} = 72$ B in the one-channel mode,
$8 \times 8 \times 2\ \text{B} + 8\ \text{B} = 136$ B in the two-channel mode and
$16 \times 8 \times 2\ \text{B} + 8\ \text{B} = 264$ B in the four-channel mode, so $10^{4}$ snippets per second use
0.72–2.6 MB/s of the link.""",
 "Items 3, 4 and 9. Delay line: tt_budget.py P1 item 'Delay line of the sample stream, 96 bit, 16 clocks' (one per "
 "preview; P2 counts its own). Raw v, not the CFD's y: the snippets give pulse height (walk correction, Figure 14) "
 "and baseline (Section 7, item 5). Tag and bit: the tag word is assembled in the interpolator ('Time assembly' "
 "item), and bit 58 must be in the main tag, so the selection has to act before assembly, i.e. on the detector's "
 "crossings (as the tt_snippets figure draws it); design choice named in the reply. Sizes from tt_budget.py rates(): "
 "blocks x 8 x 2 + 8 = 72, 136, 264 B; 136 B x 1e4/s = 1.36 MB/s lies inside 0.72-2.64 MB/s, so the range stands."),
("T4",
 r"""whole clocks from a 96-bit-wide delay line go into a snippet FIFO of 512 × 96 bit with the event's tag in a tag FIFO of 512 × 64 bit, and the tag's snippet bit is set. A snippet and its tag take 72 B in the one-channel mode and 264 B in the four-channel mode,""",
 r"""whole clocks of raw samples from the snippets' own 96-bit-wide delay line, tapped before the optional CFD, go into a snippet FIFO of 512 × 96 bit, a copy of the event's tag from its interpolator goes into a tag FIFO of 512 × 64 bit, and the snippet bit is set in the event's tag. A snippet and its tag take 72 B in the one-channel mode, 136 B in the two-channel mode and 264 B in the four-channel mode,""",
 "Figure 21 caption follows the Section 5 text (items 3, 4, 9); the tt_snippets image change names the tag source."),
("T3",
 r"""selected ones: a map of 128 time bins by 128 level bins with 16-bit counts.""",
 r"""selected ones: a map of 128 time bins by 128 level bins with 16-bit counts, fed from a delay line of its own that
holds 32 clocks of raw samples until the event's $x$ is known.""",
 "tt_budget.py P2 item 'Delay line until x is known, 96 bit, 32 clocks' (srl(96, 32)); separate from P1's 16-clock "
 "line. Raw v: the map's mean edge is the bias template and its baseline tracks the offset (Section 7, item 5)."),
("T3",
 r"""a window of $W$ = 32 samples per event from a 96-bit-wide delay line is serialised 32:1""",
 r"""a window of $W$ = 32 samples per event from the map's own 96-bit-wide delay line of raw samples, 32 clocks deep, is serialised 32:1""",
 "Figure 22 caption: one delay line per preview, as counted."),
("T9",
 r"""and a map of 128 × 64 cells, which brings T3 to 75 BRAM36 (Section 6.2).""",
 r"""and a map of 128 time bins by 64 level bins, which brings T3 to 75 BRAM36 (79 %, Section 6.2).""",
 "Halved axis: the 128 time bins are W x M = 32 x 4 (Eq. 19 and the bin widths), so only the level axis, a chosen "
 "window of the range, is free to halve. Script: 'with a 128 x 64 map {ceil(t3[3]) - 4}': map bram(8192, 16) = 4 "
 "instead of bram(16384, 16) = 8, 79 - 4 = 75; 75/95 = 78.9 % -> 79 %."),
# ---- Section 6.1 ----
("T5",
 r"""the DMA, ADC capture and registers: 18,818 LUTs, 22,953 flip-flops, no DSP slice and 31 BRAM36.""",
 r"""the DMA, ADC capture and registers: 18,818 LUTs, 22,953 flip-flops, no DSP slice and 31 BRAM36. The difference of the
two fixed parts is the scope's own blocks, the ×16 DDR3 controller, the trigger and read path and the generator's
DDS: $29{,}382 - 18{,}818 = 10{,}564$ LUTs, $34{,}090 - 22{,}953 = 11{,}137$ flip-flops, 10 DSP48E1 and
$45 - 31 = 14$ BRAM36.""",
 "Defines the second term and how the two relate. 'Scope part' keeps the main note's meaning (29,382 LUTs; main "
 "note Section 5.8 table row 'Scope part', DDC plan Section 6.1). The 10,564 split: DDR3 4,564 + trigger and read "
 "path 5,000 + DDS 1,000 = 10,564 (tt_budget.py docstring and the 6.1 text)."),
("T8",
 r"""lane selection, pair multiplexers, sample pipeline""",
 r"""lane selection, pair multiplexers that pass each lane's sample pair to its interpolator, sample pipeline""",
 "Function of the item from tt_budget.py (2:1 of 2 x 12 bit per lane)."),
("T8",
 r"""| Bias and core table, 2 intervals × 512 values of $x$, 18 bit |""",
 r"""| Bias and core table, 2 intervals × 512 values of $x$ addressed by its top 9 bits, 18 bit |""",
 "Addressing as written into Section 2."),
("T8",
 r"""| Correction add, 16 bit |""",
 r"""| Correction add, 16 bit; what it adds is open (Section 9) |""",
 "The item is counted (16 LUTs, 16 FFs) but its purpose is not stated anywhere; flagged, not removed, so the "
 "count is unchanged."),
("T6",
 r"""| Lost-event counter, 32 bit |""",
 r"""| Lost-event counter of the lane FIFO, 32 bit, for its overflow records |""",
 "Separates the per-lane counter (FIFO losses, overflow records) from the merger's per-channel counters "
 "(heartbeats)."),
("T2",
 r"""time-ordered merge of four FIFOs, heartbeats, counters of detected and lost events, overflow records, AUX OUT logic, an elastic FIFO of 1,024 × 64 bit, 16 host registers""",
 r"""time-ordered merge of four FIFOs that never stalls, heartbeats, counters of detected and lost events per channel (lane sharing, lane FIFOs, elastic FIFO), overflow records, AUX OUT coincidence logic, an elastic FIFO of 1,024 × 64 bit that drops and counts when full, 16 host registers""",
 "Item table states the chosen behaviour and what the merger's counters count (items 1, 2, 6). Counts unchanged."),
("T3",
 r"""| Snippet preview (P1) | 96-bit delay line, snippet FIFO""",
 r"""| Snippet preview (P1) | own 96-bit delay line of 16 clocks of raw samples, snippet FIFO""",
 "As counted: srl(96, 16)."),
("T3",
 r"""| Edge map (P2) | 96-bit delay line, 32-sample window""",
 r"""| Edge map (P2) | own 96-bit delay line of 32 clocks of raw samples, 32-sample window""",
 "As counted: srl(96, 32)."),
# ---- Section 6.2 ----
("T9",
 r"""  to 73 BRAM36 (77 %), and a map of 128 × 64 cells to 75.""",
 r"""  to 73 BRAM36 (77 %), and a map with 64 level bins instead of 128, keeping the 128 time bins that $W = 32$ and
  $M = 4$ need, to 75 BRAM36 ($75/95 = 79$ %).""",
 "Same derivation as the Figure 22 caption entry."),
("T5",
 r"""Design point T1: the tagger with histograms and snippets beside the full scope part (trigger, DDR3 record, read path and the normal display as preview P3), with the block costs""",
 r"""Design point T1: the tagger with histograms and snippets in an image that keeps the scope part, drawn as the scope's own blocks (trigger, DDR3 record, read path and the normal display as preview P3), the ADC capture and the shared DMA, with the block costs""",
 "The figure's 'Scope part' box holds only the scope's own blocks; the caption's later 'fixed part of 29,382 LUTs' "
 "and 'the scope part's round estimates' keep the main note's meaning."),
("T9",
 r"""and a map of 128 × 64 cells to 75 (Section 6.2).""",
 r"""and a map of 128 time bins by 64 level bins to 75 (79 %; Section 6.2).""",
 "Same as Section 6.2."),
("T5",
 r"""a basic preview scope (1,750 LUTs, 5.5 BRAM36) takes the place of the full scope part.""",
 r"""a basic preview scope (1,750 LUTs, 5.5 BRAM36) takes the place of the scope's own blocks.""",
 "D2 keeps the 18,818-LUT fixed part; the preview replaces only the difference."),
# ---- Section 8 ----
("T7",
 r"""detected; the jitter of Step 0's check (a) is reproduced; a burst above the link rate produces overflow records with
the right counts.""",
 r"""detected; a burst above the link rate produces overflow records with the right counts.""",
 "Step 0's check (a) needs one edge split into CH1 and CH2; Step 2's image tags one channel, so the check cannot run "
 "there."),
("T7",
 r"""run automatically after start-up. *Check:* split edges on all channels; skews
and widths are stable across power cycles once recalibrated.""",
 r"""run automatically after start-up. *Check:*
split edges on all channels reproduce the jitter of Step 0's check (a), and skews and widths are stable across power
cycles once recalibrated.""",
 "Moved to Step 3, the first step with several channels, whose check already uses split edges on all channels."),
("T1",
 r"""**Step 4: histograms and AUX OUT.** *Check:*""",
 r"""**Step 4: histograms and AUX OUT.** The histogram units and the merger's coincidence logic for AUX OUT both take the
merger's output. *Check:*""",
 "Keeps the step but says where the AUX OUT logic lives (merger block) and what feeds both."),
# ---- Section 9 ----
("T8",
 r"""  digitally in the stock image decides which edge an own image sees on them.""",
 r"""  digitally in the stock image decides which edge an own image sees on them.
- **The 16-bit correction add** of each interpolator (Section 6.1) has no stated purpose, and whether it puts back the
  lower 3 bits of $x$ at the nominal slope, which would restore steps of $\tau_0$ beside the plain look-up of
  Section 2, is open.
- **The CFD's settings** (Section 3): the fraction $f$, and which delays the 16:1 selection offers in the two- and
  four-channel modes, are open.""",
 "Two open items for what the plan and scripts cannot settle (items 8 and 9). Steps of tau_0: in the one-channel "
 "mode one x LSB is T_s/2^12 = 2^12 tau_0/2^12 = tau_0 (Eq. 4)."),
]
