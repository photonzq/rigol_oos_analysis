"""Build and check the figure list for the DDC plan's flow diagrams (scratchpad helper, not part of the notes)."""
import json
import sys
from pathlib import Path

PLAN = Path(sys.argv[1])
FIGS = Path(sys.argv[2])
OUT = Path(sys.argv[3])
S = " Script: `scripts_archive/flow_ddc.py`."

# key, anchor, find, after (insert point inside find), mode ("paren" or "semi"), caption
E = [
 ("nb_ddc", "turns the FIR into a half-band filter and moves the second into DSP slices",
  "The DSP slices sum their eight products along their cascade, which costs nothing extra.",
  "which costs nothing extra", "paren",
  r"Flow of the narrowband DDC of Section 2: an eight-phase NCO and 16 DSP slices whose cascade sum is the first decimation, the CIC with $R_\text{CIC}$ = 16 to 4096, scaling, the 48-tap FIR by 2 and the output stage, feeding the formatter and, directly, the DAC stage. It takes 3,250 LUTs, 18 DSP slices and 5.5 BRAM36 (Section 6.1); the first stage of Eq. (3) limits the aliases to 63 dB below 266 kSa/s and 38 dB at 4.88 MSa/s."),
 ("wb_ddc", "turns the FIR into a half-band filter and moves the second into DSP slices",
  "At the full 78.1 MSa/s output it still rejects 62 dB at the band edge.", "at the band edge", "paren",
  r"Flow of the wideband DDC of Section 2: the polyphase five-stage CIC by 8 (98 adders) and the 48-tap FIR by 2 at 156.25 MSa/s give 78.1 MSa/s complex, a 62.5 MHz band, with one more half-band budgeted for 39 MSa/s (Section 6.4). It takes 5,050 LUTs and 46 DSP slices and rejects 62 dB at the band edge; the plan does not itemize this block, and Section 6.3 turns its FIR into a half-band in 12 DSP slices."),
 ("host_decimation", "The SNR column is for the one-channel mode; the two- and four-channel modes lose 3 and 6 dB",
  "Lower rates come from further decimation on the RK3399, where the samples are few.", "on the RK3399", "paren",
  r"Rates below 19.1 kSa/s: the narrowband DDC's lowest output reaches the RK3399's RAM through the formatter and the PCIe DMA, and software decimates further. Section 2 names this route without numbers."),
 ("hires_digitizer", "Three time-shared DSP slices run the FIR for all four channels up to",
  "is the DDC's without the mixer, on real samples", "is the DDC's without the mixer", "paren",
  r"The digitizer of Section 3 as a streaming instrument: the polyphase CIC by 8, 4 or 2, a five-stage CIC per channel and the 48-tap FIR on three shared DSP slices give 19.1 kSa/s to 4.88 MSa/s in 16-bit words (24 bits below 7.6 kHz) for the formatter, the DMA and a 1 GiB ring. It takes 4,700 LUTs and fits beside the scope (S2, 76 %, Section 6.2); its bits follow Eqs. (6)–(8) and Figure 2a."),
 ("anti_alias", "20 MHz limit, or an external filter, is the anti-alias filter there.",
  "*Aliasing at the ADC itself* is untouched.", "is untouched", "paren",
  r"Anti-aliasing in the four-channel mode (Section 3): each channel samples at 312.5 MSa/s, so input at 156–250 MHz folds into the band at the ADC, before any digital filter. The plan makes the 20 MHz limit or an external filter the anti-alias filter there (Section 8 lists the risk)."),
 ("ddr3_capture", "15 min of four lock-in outputs at 19.1 kSa/s with 32+32 bits.",
  "The rate is never the limit", "The rate is never the limit", "paren",
  r"Capture into the FPGA-side DDR3 (Section 4): the formatter's packets go through the capture logic (450 LUTs) and the ×16 controller (4,564 LUTs, fixed part) into 512 MiB, read out afterwards through the DMA. Writes reach 2.5 GB/s or more, measured, and by Eq. (10) 512 MiB hold 1.7 s of a wideband DDC: the size is the limit."),
 ("ddr3_elastic", "The capture is read out afterwards at the PCIe rate.",
  "elastic buffer between the decimators and the DMA", "between the decimators and the DMA", "paren",
  r"The FPGA-side DDR3 as an elastic buffer between the decimators and the PCIe DMA (Section 4). It rides out stalls of the host, which the block RAM cannot; Step 5 of Section 7 checks it with deliberate stalls."),
 ("bram_buffer", "about 1 ms at 312.5 MB/s (main note Section 5.5)",
  "since all 95 block RAMs hold 427.5 kB", "hold 427.5 kB", "paren",
  r"Block RAM as the only buffer before the DMA, ruled out in Section 4: all 95 block RAMs hold 427.5 kB, about 1 ms at 312.5 MB/s by Eq. (10), too short for the host's stalls."),
 ("pcie", "therefore streams gap-free on ×2, and two need ×4.",
  "An own image streams 575 MiB/s over the stock ×2 link and 752 MiB/s over ×4", "752 MiB/s over ×4", "paren",
  r"Streaming into the RK3399's RAM (Section 4): the formatter's packets cross the PCIe DMA (XDMA, 14,318 LUTs) over (a) the stock ×2 link, 602.9 MB/s, or (b) ×4, 788.5 MB/s, both measured with the test image, into a 1 GiB ring. One wideband DDC streams gap-free on ×2 and two need ×4; the note does not say how ×4 is obtained."),
 ("front_port", "In bandwidth: about 2.3 MHz of complex band per DDC over Ethernet",
  "A USB stick on the front port takes 35–40 MB/s if the port is USB 2", "if the port is USB 2", "paren",
  r"The front USB-A port's three paths (Section 4): a USB stick, 35–40 MB/s if the port is USB 2 (typical, not measured on the scope); a USB 2 gigabit adapter, 28.5–35.2 MB/s on an MHO900, needing the `r8152` driver on the DHO; and a Wi-Fi 6 stick, about 10.5 MB/s, no faster than the cable. The plan does not describe the software side of these paths."),
 ("usbtmc_today", "as its TransferSize and keeps 16 blocks of 4 KiB in flight",
  "The record of 3.75 MB took 183 round", "The record of 3.75 MB", "paren",
  r"The rear USB port with USBTMC as it is (Section 4): OOS writes 16 KiB blocking pieces with a 1 MiB cap, and pyvisa asks for 20 KiB per request. The measured 14.4 MB/s lies far below 53.2 MB/s; by Eqs. (11)–(12) and Figure 4 the gap lies in how the data were asked for, not in the bus."),
 ("usbtmc_large", "Re-measuring the same record this way also measures",
  "pyvisa's `chunk_size` set to 1 MiB, NI-VISA, or Linux's `/dev/usbtmcN` give", "`/dev/usbtmcN`", "paren",
  r"Step 1 for the rear port (Section 4): 1 MiB requests from the computer, with no change on the scope. Eq. (12) estimates about 27–39 MB/s, still limited by OOS's 16 KiB writes and 1 MiB cap, and the re-measurement fixes $\Gamma_w$ and $t_0$ of Eq. (11)."),
 ("usbtmc_oos", "i.e. it reaches the upper ends of the ranges above.",
  "That removes $t_w$ and the round trips inside a long reply,", "inside a long reply", "paren",
  r"Step 2 for the rear port (Section 4): one write per transfer and no 1 MiB cap in OOS, with 1 MiB requests from the computer. Removing $t_w$ and the round trips inside a long reply reaches the upper ends of the ranges of Eq. (12) and Figure 4."),
 ("usb_bulk", "That needs FunctionFS's asynchronous I/O, which OOS's ADR 0080 avoids.",
  "for the DDC and digitizer streams. A vendor-specific bulk function on", "for the DDC and digitizer streams", "paren",
  r"A streaming bulk interface beside USBTMC (Section 4): a vendor-specific function on FunctionFS writes the formatter's packets, and libusb keeps 8–16 transfers of 256 KiB queued. The estimate is about 27 MB/s with (a) plain large writes, as on the Pluto, and up to about 40 MB/s with (b) queued asynchronous writes, resting on the Pluto and the HackRF, not on the scope (Section 8)."),
 ("usb_network", "costing about 22 % against its own bulk protocol.",
  "for the network over the cable, as OOS's issue #570 proposes for Windows.", "proposes for Windows", "paren",
  r"The network over the rear cable (Section 4): CDC-NCM in place of RNDIS and ECM packs many frames into one USB transfer and gives sockets to any program. Untested on the scope; on the Pluto RNDIS carried 21.4 MB/s, about 22 % below its own bulk protocol."),
 ("packing", "only, so USB 2.0's 53.2 MB/s stays the ceiling and about 40 MB/s the realistic top.",
  "Words sized to the band's SNR (Eq. 8)", "(Eq. 8", "semi",
  r"Fewer bytes per sample (Section 4): words sized to the band's SNR by Eq. (8), 12+12 bits packed or 8+8 bits, raise one DDC's complex rate from 2.9 to 3.9 or 5.85 MSa/s on Ethernet and from 3.6–10.0 to 4.8–13.3 or 7.2–20.0 MSa/s on USB. Not costed in gateware."),
 ("eth_alternatives", "Raw Ethernet frames with an own EtherType",
  "*A leaner protocol gains at most 4–6 %*, 0.4–0.7 MB/s,", "0.4–0.7 MB/s", "paren",
  r"The leaner Ethernet protocols of Section 4 beside TCP with timestamps (11.77 MB/s, Eq. 13): (a) TCP without timestamps, (b) UDP, (c) own EtherType and (d) jumbo frames, 11.87–12.41 MB/s. Not adopted: they gain at most 4–6 % and cost TCP's retransmission or the standard network stack."),
 ("eth_tcp", "sample counters keeps up with 12 MB/s easily; SCPI on port 5555 stays the control channel.",
  "Because the wire, not the protocol, sets the rate, the implementation can stay", "sets the rate", "paren",
  r"The chosen Ethernet stream (Section 4): packets from the ring go through a server thread's plain `send()` on one TCP connection and the 10/100 PHY to a client that checks the sample counters, with SCPI on port 5555 for control. It carries 11.7 MB/s, measured, 99.4 % of Eq. (13), and refuses a 10 Mbit/s link."),
 ("dac_output", "the FIR, near the 0.26 µs of the main note's Eq. (31).",
  "An own image can send it any signal the decimators produce:", "the decimators produce", "paren",
  r"The DAC output on the S models (Section 4): a source selector and the DAC stage (interpolator, CORDIC, IF modulator of Eq. (14); 850 LUTs, 3 DSP slices) drive the AD9744 at 156.25 MSa/s, flat to 25 MHz. The PID and the short CIC are not counted (dotted); the plan lists neither the eight sources nor the CORDIC's job, and the latency follows Eq. (15)."),
 ("aux_out", "a lock-in's magnitude to a chart recorder.",
  "it gives a slow analog output, for example", "a slow analog output", "paren",
  r"A slow analog output on AUX OUT (Section 4): a second-order sigma-delta modulator at 156.25 MHz (100 LUTs) drives the FPGA pin, also on the models without the generator, through an external RC filter. Its accuracy has not been characterised."),
 ("both_at_once", "an image of its own, with a basic preview scope, fits with room to spare (Section 6.4).",
  "The DDCs and the digitizer tap the same eight samples per clock and share", "The DDCs and the digitizer", "paren",
  r"Both instruments at once (Section 5): DDCs and digitizer share only the clock, their rates add by Eq. (9), and the DAC carries one signal. 4.9 MB/s fits Ethernet, 19.5 MB/s a USB stick or USB streaming, 322 MB/s only PCIe or the DDR3; both fit together only in a dedicated image, tightly (D1, 82 %, Section 6.2)."),
] + [
 ("point_" + k, "D4 takes the time tagger's blocks from that plan", f, a, "paren", c) for k, f, a, c in [
  ("s1", "| S1: scope + 2 narrowband DDCs + DAC output | 37,932", "+ DAC output",
   r"Design point S1 (Section 6.2): the scope part (fixed part, 29,382 LUTs), two narrowband DDCs, the formatter, the selector into the record memory and the DAC stage. Tight at 82 % of the LUTs; 77.6 % and fits with the DDCs' integrators in DSP slices (Section 6.3)."),
  ("s2", "| S2: scope + high-resolution digitizer, four channels | 35,282", "four channels",
   r"Design point S2 (Section 6.2): the scope part with the four-channel digitizer, the formatter and the selector into the record memory. It fits at 76 % of the LUTs."),
  ("s3", "| S3: scope + 1 narrowband DDC + digitizer + DAC output | 39,382", "+ DAC output",
   r"Design point S3 (Section 6.2): the scope part with one narrowband DDC, the digitizer and the DAC stage. Over the limit at 85 % of the LUTs; 78.4 % and fits with the digitizer's adders in DSP slices (Section 6.3)."),
  ("d1", "| D1: 2 narrowband DDCs + digitizer + DAC output + DDR3 | 37,982", "+ DDR3",
   r"Design point D1, a dedicated image (Section 6.2): two narrowband DDCs, the digitizer, the formatter, the DDR3, the DAC stage with the DDS and the AUX modulator. Tight at 82 % of the LUTs; the total is 100 LUTs above the blocks the row names, the AUX modulator's count, which the row does not mention."),
  ("d2", "| D2: 4 narrowband DDCs + DAC output | 34,768", "+ DAC output",
   r"Design point D2 (Section 6.2): four narrowband DDCs, the formatter, the DAC stage with the DDS and the AUX modulator. It fits at 75 % of the LUTs; as in D1, the total is 100 LUTs above the named blocks, the AUX modulator's count."),
  ("d3", "| D3: DDC receiver, saving to DDR3 or streaming | 29,882", "or streaming",
   r"Design point D3, the DDC receiver (Section 6.2): the wideband DDC, the formatter, the PCIe DMA and the DDR3 with its controller and logic. It fits at 65 % of the LUTs."),
  ("d4", "| D4: time tagger + 2 narrowband DDCs + digitizer | 36,718", "+ digitizer",
   r"Design point D4 (Section 6.2): the time tagger, whose blocks the time-tagging plan counts, two narrowband DDCs and the digitizer, without the DDR3 and the DAC. It fits at 79 % of the LUTs, at the edge."),
 ]
] + [
 ("droop_downstream", "corrects each column of its display (`RTSA_implementation_plan.md`, Section 3).",
  "That correction can move to wherever the data go", "That correction", "paren",
  r"Handing the droop on (Section 6.3): after the decimating filter the correction of Eq. (20), 2.9 dB at the band edge, moves to where the data go next: a lock-in needs none, a receiver's software corrects with a fixed curve, the spectrum analyser per column."),
 ("no_decimating_filter", "The narrowband DDC's time-shared filter is too small for the change to matter.",
  "The filtering before the decimation by 2 cannot move.", "cannot move", "paren",
  r"Dropping the filter before the last decimation by 2, rejected in Section 6.3: the CIC alone leaves aliases 29.7 dB down at a band edge of 0.4, 52.3 dB at 0.25 and 63.1 dB only at 0.2 (Eq. 21), with half the band thrown away."),
 ("halfband", "The narrowband DDC's time-shared filter is too small for the change to matter.",
  "which a half-band filter does with every other coefficient zero", "every other coefficient zero", "paren",
  r"The half-band decimator of Section 6.3 in place of the 48-tap FIR, the droop corrected downstream: a 47-tap Kaiser design reaches 64 dB with 12 multiplications per output instead of 24. The wideband DDC's filter then takes 12 DSP slices instead of 24."),
 ("adders_in_dsp", "as the spectrum analyser uses it | 98 polyphase additions (49 slices), with the half-band",
  "A DSP48E1 in SIMD mode adds two pairs of 24-bit", "in SIMD mode", "paren",
  r"Moving adders and integrators into DSP slices by Eq. (22) (Section 6.3); the lower row gives each block's LUTs and DSP slices as counted and after the move. The plan calls it a dial, not a switch, up to about 60–75 % of the DSP slices, with placement open until Step 1 (Figure 6)."),
 ("lockin_ddc", "as the spectrum analyser uses it | 98 polyphase additions (49 slices), with the half-band",
  "Narrowband DDC for a lock-in", "for a lock-in", "paren",
  r"The narrowband DDC for a lock-in (Section 6.3): integrators in DSP slices and no compensation FIR, since the time-constant filter never sees the droop, for 2,050 LUTs and 36 DSP slices. The plan does not state what does its final decimation by 2."),
 ("point_s4", "S4: scope + 2 narrowband DDCs + digitizer + DAC output, digitizer moved",
  "Two DDCs with the digitizer still do not (S4).", "(S4", "semi",
  r"Design point S4 (Section 6.3): the scope part with two narrowband DDCs, the digitizer with its adders in DSP slices and the DAC stage. Over the limit at 85.5 % of the LUTs, with 71 % of the DSP slices."),
 ("preview_scope", "so the preview saves 8,814 LUTs, 19 % of the device, and 8.5 BRAM36.",
  "It is the smallest part that still shows the signal:", "still shows the signal", "paren",
  r"The basic preview scope of Section 6.4: an edge trigger on one channel, decimation by one sample in $N$ or minimum and maximum, a 16 k-sample record in block RAM and a read-out through the DMA with the 48-bit clock count; OOS draws about 1 MB/s. By Eq. (19) it takes 1,750 LUTs and 5.5 BRAM36 and saves 8,814 LUTs against the full scope part."),
] + [
 (k, "| The same with the digitizer's adders in DSP slices (Section 6.3) | 36,582 (79 %)", f, a, "paren", c)
 for k, f, a, c in [
  ("lockin_image", "| Lock-in: 4 narrowband DDCs, DAC output, DDS | 36,518", "DDS",
   r"The lock-in image of Section 6.4: four narrowband DDCs, the formatter, the DAC stage with the DDS and the AUX modulator, and the preview scope. It fits at 79 % of the LUTs (variant (a) of Section 6.6)."),
  ("hires_image", "| High-resolution digitizer, 4 channels, DDR3 capture | 31,282", "DDR3 capture",
   r"The digitizer image of Section 6.4: the four-channel digitizer, the formatter, the DDR3 and the preview scope. It fits at 68 % of the LUTs."),
  ("receiver_image", "| DDC receiver, saving to DDR3 or streaming | 31,632", "or streaming",
   r"The DDC receiver image of Section 6.4, D3 with the preview scope: the wideband DDC, the formatter and the DDR3. It fits at 68 % of the LUTs."),
  ("ddc_hires_image", "| DDC and digitizer together: 2 DDCs, digitizer, DAC output, DDR3 | 39,732", "DDR3",
   r"The DDC and digitizer image of Section 6.4, D1 with the preview scope. Over the limit at 86 % of the LUTs; 79 % and fits with the digitizer's adders in DSP slices (Section 6.3)."),
 ]
] + [
 ("rx_routes", "62 MSa/s complex to a computer without end",
  "Its wideband DDC delivers a 62.5 MHz band at 78.1 MSa/s complex,", "Its wideband DDC", "paren",
  r"The DDC receiver image's routes (Section 6.4): (a) through the PCIe DMA into the RK3399, gap-free while the host keeps up, (b) into the DDR3, 1.7 s, read out afterwards, (c) through the DDR3 as buffer, (d) half-bands down to below 9 MSa/s for a USB stick. The untested HDMI route is not drawn."),
 ("shell", "but nobody has tried it on these scopes.",
  "**One shell for every image** keeps the work small", "**One shell for every image**", "paren",
  r"One shell for every image (Section 6.4): ADC capture, formatter, PCIe DMA and preview scope stay, and only the feature differs. The cost is the switch, 5–15 s and a full restart, with JTAG or one flash write on a DHO."),
 ("front_fifth_order", "image of Section 6.4 to 48,718 LUTs, 105 % of the device (variant b below).",
  "In place of the cascade sum, the fifth order", "the fifth order", "paren",
  r"Variant (b) of Section 6.6: a fifth-order first stage in each of four narrowband DDCs, 98 adders by Eq. (30), 6,300 LUTs per DDC. Over the limit: 105 % of the LUTs, as counted in the one-channel mode (Figure 9)."),
 ("front_second_order", "a DDC then takes 5,050 LUTs, and the image reaches 95 % (variant c′).",
  "A second-order first stage costs 28 adders, 3,750 LUTs per DDC (+500)", "(+500", "semi",
  r"Variant (c) of Section 6.6: a second-order first stage, 3,750 LUTs per DDC, 83 % and tight, one-channel mode only; (c′) adds selectors at the 36 tap inputs for every mode, 95 % and over the limit. Both reject 63 dB, the CIC's limit in Eq. (31)."),
 ("front_all_modes", "49 DSP slices by Eq. (22) (variant g).",
  "The same 98 adders can work as one front of eight lanes, two of four or four of two,",
  "two of four or four of two", "paren",
  r"Variant (f) of Section 6.6: one complex front for every channel mode (7,250 LUTs) feeds four back ends mixing at 156.25 MSa/s. Over the limit at 86 %; variant (g), its additions in 49 DSP slices, fits at 78 %, with all inputs within ±22–29.5 MHz of one $f_c$ (Eq. 32)."),
 ("front_real", "but neither a lock-in above about 29 MHz nor the generator between 25",
  "With $f_c = 0$ the front's mixer multiplies by one", "With $f_c = 0$", "paren",
  r"Variant (h) of Section 6.6: the digitizer's polyphase CIC as a real front at 0 Hz (2,150 LUTs) feeds four back ends with their own oscillators (2,100 LUTs each). It fits at 74 % in every channel mode, 71 % as variant (i), for channels from DC to 22–29.5 MHz."),
 ("front_mixed", "Its DDC channels then lie between DC and 22–29.5 MHz.",
  "A real front with three back ends, and one narrowband DDC of Section 2 for a channel above 29 MHz,",
  "above 29 MHz", "paren",
  r"The mixed use of Section 6.6: a real front with three back ends, and one narrowband DDC for a channel above 29 MHz. 35,218 LUTs (76 %); the plan gives no verdict word, and 76 % is below its 80 % line for fits."),
 ("front_ddc_hires", "Its DDC channels then lie between DC and 22–29.5 MHz.",
  "The digitizer already contains the real front, so its two DDCs can be", "contains the real front", "paren",
  r"The DDC and digitizer image with its two DDCs as back ends on the digitizer's CIC (Section 6.6): 81 %, tight, instead of 86 %, or 74 % with the digitizer's adders in DSP slices."),
 ("host_stream", "packet back into the card-to-host stream.",
  "The PCIe DMA of the infrastructure has a host-to-card channel besides its", "of the infrastructure", "paren",
  r"The common path of a stream to the DAC (Section 6.7): the DMA's unused host-to-card channel, the stream entry (32 KiB FIFO, start by Eq. (33); 850 LUTs), an up-converter and the DAC stage, with an optional DDR3 ring and a status packet for underruns. In a lock-in image it costs about 2,200 LUTs and 8.5 BRAM36."),
 ("wb_duc", "packet back into the card-to-host stream.",
  "for 78.125 MSa/s complex: one half-band interpolator by 2 for I and Q", "for 78.125 MSa/s complex", "paren",
  r"The wideband up-converter of Section 6.7: one half-band interpolator by 2 for I and Q (64 dB, 12 DSP slices, 300 LUTs) and the IF modulator put a 62.5 MHz band around $f_\text{IF}$. Part of the transceiver image, which fits at 73 %."),
 ("full_rate", "packet back into the card-to-host stream.",
  "156.25 MSa/s of real 16-bit samples go to the DAC with no interpolator.", "with no interpolator", "paren",
  r"A full-rate stream (Section 6.7): 156.25 MSa/s of real samples need 312.5 MB/s host-to-card, a rate not yet measured. By Eq. (10) the 32 KiB FIFO covers only 105 µs, which the plan calls thin."),
 ("playback_ring", "packet back into the card-to-host stream.",
  "for full-rate streams that must ride out long stalls of the host:", "stalls of the host", "paren",
  r"The DDR3 as playback ring (Section 6.7): 200 LUTs and 2 BRAM36 where the image has the DDR3, 5,014 LUTs and 6 BRAM36 where not; 512 MiB last 1.7 s at 312.5 MB/s. Beside a lock-in the full rate through the DDR3 does not fit (87–89 %)."),
 ("nb_duc", "By Eq. (19) the entry takes 850 LUTs, 1,400 flip-flops and 8 BRAM36",
  "for streams below the full rate: the narrowband DDC's decimator turned around,", "below the full rate", "paren",
  r"The narrowband up-converter of Section 6.7, the DDC's decimator turned around: input select, interpolating 48-tap FIR, CIC combs and 22–66-bit integrators, scaling and the IF modulator. 1,350 LUTs and 2 DSP slices; its images at the band edge are 63 dB down by Eq. (5)."),
 ("stream_sources", "the two directions do not compete.",
  "**What the sources carry**, by Eq. (9) with 16-bit words:", "with 16-bit words", "paren",
  r"The sources of a stream to the DAC (Section 6.7): a computer over USB (4.88 MSa/s, $R_\text{CIC}$ = 16) or Ethernet (2.44 MSa/s, $R_\text{CIC}$ = 32), or the A72 cores, all through the RK3399's RAM and the DMA, or the DDR3 loaded beforehand. The host-to-card rate is unmeasured (Section 8)."),
 ("lockin_h_stream", "The same with the narrowband DUC as well",
  "| Lock-in (h), real front |", "real front", "paren",
  r"The lock-in image (h) of Section 6.6 with a host stream (Section 6.7): real front, four back ends, stream entry and narrowband up-converter. It fits at 79 % of the LUTs, against 84 % and tight with four narrowband DDCs (Figure 10)."),
 ("transceiver", "The same with the narrowband DUC as well",
  "DDC receiver as a transceiver", "as a transceiver", "paren",
  r"The DDC receiver as a transceiver (Section 6.7): the receiving wideband DDC, and the stream entry, DDR3 ring and wideband up-converter sending to the DAC, 312.5 MB/s each way. It fits at 73 %, 76 % with the narrowband up-converter; the DDR3 sees 1.25 GB/s of mixed traffic, unmeasured."),
 ("bram_states", "block RAM, not logic, limits one image to about 512",
  "Beyond 32 frequencies the states move into block RAM", "into block RAM", "paren",
  r"One time-shared back end with its states in block RAM (Section 6.8): 1,360 bits per frequency (Eq. 37) read and written back every clock, a first-order low-pass in place of the FIR. It fits up to 512 frequencies at 71 % of the block RAM; 1,024 take 91 %, over the limit (Figure 11c)."),
 ("software_demod", "or a servo signal would reach the DAC through software, milliseconds late.",
  "For low frequencies the FPGA need not demodulate at all.", "need not demodulate at all", "paren",
  r"Demodulation in software (Section 6.8): the digitizer beside the scope (S2, 76 %) streams to the A72 cores, about 20 operations per frequency and sample. 64 frequencies on 1.22 MSa/s need 1.6 GFLOP/s of unmeasured capacity, and an analog output would come milliseconds late."),
 ("excitation", "streams the excitation through the DAC (Section 6.7).",
  "a multi-tone DDS costs about 150 LUTs and one DSP slice per tone", "a multi-tone DDS", "paren",
  r"Excitation for many frequencies (Section 6.8): a multi-tone DDS, about 150 LUTs and one DSP slice per tone, or a stream from the host (Section 6.7), into the DAC stage. Both are estimates."),
 ("step0_stock", "check 4 of the fork's `02-hires-fir.md` (its Section 5).",
  "Long records at 1.25 GSa/s, transferred and processed in software on the", "Long records at 1.25 GSa/s", "paren",
  r"Step 0 of Section 7 with the stock FPGA: gapped records at 1.25 GSa/s processed in software for the noise against bandwidth down to the $1/f$ corner, bit-true NumPy models, the USB rate with 1 MiB requests, a software boxcar over segments and the dormant FIR's place. Nobody has measured these numbers yet."),
 ("mho900", "On the FMK230T boards the work needs",
  "At a 250 MHz fabric clock", "At a 250 MHz fabric clock", "paren",
  r"The MHO900 of Section 9: 16 samples per 250 MHz clock, a mixer of 32 DSP slices by Eq. (2) and tuning to about 1 GHz; several DDCs and the digitizer fit on the XC7K160T boards, and the LAN and USB limits of Section 4 stay. Not counted."),
 ("mho900_dac", "On the FMK230T boards the work needs",
  "so $I$ and $Q$, or $X$ and $Y$, can leave as", "$X$ and $Y$", "paren",
  r"The MHO900's two-channel generator (Section 9): $I$ and $Q$, or $X$ and $Y$, leave as two analog signals at 1 GSa/s and 100 MHz, and a host stream needs a JESD204B transmitter for the DAC38J82. The plan does not say how the DDC outputs reach that DAC."),
]

text = PLAN.read_text(encoding="utf-8")
lines = text.replace("\r\n", "\n").split("\n")
flat = "\n".join(lines)
out, errors = [], []


def where(s):
    n = flat.count(s)
    i = flat.find(s)
    return n, i, flat[:i].count("\n") + 1 if i >= 0 else None


for k, anchor, find, after, mode, cap in E:
    key = "ddc_" + k
    for name, s in (("anchor", anchor), ("find", find)):
        if "\n" in s:
            errors.append(f"{key}: {name} spans lines")
        n, i, ln = where(s)
        if n != 1:
            errors.append(f"{key}: {name} found {n} times: {s!r}")
    na, ia, la = where(anchor)
    nf, i_f, lf = where(find)
    if na == 1 and nf == 1 and not (ia + len(anchor) <= i_f or i_f + len(find) <= ia):
        errors.append(f"{key}: anchor and find overlap")
    if find.count(after) != 1:
        errors.append(f"{key}: insert point not unique in find")
    ins = f" (Figure @{key}@)" if mode == "paren" else f"; Figure @{key}@"
    rep = find.replace(after, after + ins, 1)
    if not (FIGS / f"{key}.png").exists():
        errors.append(f"{key}: image missing")
    out.append(dict(key=key, anchor=anchor, image=f"figures/flow/{key}.png", caption=cap + S,
                    cite=[[find, rep]], _line=la))

prev = 0
for o in out:
    if o["_line"] is not None and o["_line"] < prev:
        errors.append(f"{o['key']}: out of reading order (line {o['_line']} after {prev})")
    prev = max(prev, o["_line"] or 0)
for o in out:
    del o["_line"]
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n]\n", encoding="utf-8")
json.loads(OUT.read_text(encoding="utf-8"))
print(len(out), "objects;", len(errors), "problems")
for e in errors:
    print("  ", e)
