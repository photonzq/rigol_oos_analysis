"""Build the reviewed text fixes for DDC_and_hires_implementation_plan.md as JSON, apply them to an in-memory copy of
the note, and check the result. The note itself is only read; the patched copy is written to this work folder.

Checks: every find occurs exactly once when it is applied; CRLF stays CRLF; the numbers of figures and equation tags
do not change; every changed body line holds an even number of single dollar signs and is at most 118 characters;
table rows keep their cell count; no correction-history words in the new text.
"""

import json
import re
import sys
import textwrap
from pathlib import Path

NOTE = Path(r"<notes folder>\DDC_and_hires_implementation_plan.md")
WORK = Path(__file__).resolve().parent
OUT = WORK.parent / "fixjson"
WIDTH = 118
NL = "\r\n"


UNITS = (r"LUTs?|BRAM36|DSP|dB|kHz|MHz|GHz|Hz|MSa/s|kSa/s|GSa/s|bits?|MB/s|MiB/s|MiB|GiB|GB|\u00b5s|ms|s|"
         r"flip-flops|adders|taps|lanes")


def wrap(text, width=WIDTH):
    """Hard-wrap prose at `width`, never inside an inline $...$ span, between a number and its unit, or after
    'Section', 'Eq.', 'Eqs.' or 'Figure'."""
    parts = re.split(r"(\$[^$]+\$)", text)
    keep = "\u2007"
    out = []
    for p in parts:
        if p.startswith("$"):
            out.append(p.replace(" ", keep))
            continue
        p = re.sub(r"(\d[\d,.]*) (?=(?:" + UNITS + r")\b)", lambda m: m.group(1) + keep, p)
        p = re.sub(r"\b(Section|Sections|Eq\.|Eqs\.|Figure|Figures|Step) (?=[\d(])", lambda m: m.group(1) + keep, p)
        out.append(p)
    lines = textwrap.wrap("".join(out), width=width, break_long_words=False, break_on_hyphens=False)
    return NL.join(l.replace(keep, " ") for l in lines)


FIXES = []


def fix(fid, find, replace, why):
    FIXES.append({"id": fid, "find": find, "replace": replace, "why": why})


# ---------------------------------------------------------------- Section 2: Figure 2 caption (item 5, wideband DDC)
fix("D5",
    "the plan does not itemize this block, and Section 6.3 turns its FIR into a half-band in 12 DSP slices.",
    "it has no CIC with a rate change $R_\\text{CIC}$, Section 6.1 lists its items, and Section 6.3 turns its FIR into "
    "a half-band in 12 DSP slices.",
    "Gap 'wideband DDC not itemized, no CIC named'. scripts_archive/dhr_budget.py itemizes it: B['wideband DDC'] = "
    "allowed(NCO + dsp(16) + BLOCKS['Wideband decimator: polyphase CIC N = 5 by 8, FIR 48 taps / 2, half-band']). "
    "The decimator's items are the 98 adders of 24 bit (2,352 LUTs), rounding 50, the 48-tap FIR at 156.25 MSa/s "
    "(24 DSP, delay lines 96 LUTs, coefficients 432 FFs, control 100/100), the optional half-band /2 (6 DSP, 100 LUTs, "
    "200 FFs), rounding 40, output FIFO 1 BRAM36, sample counter 48; there is no CIC with R_CIC. The D2 fix in Section 6.1 "
    "lists these items in the text, so this caption depends on it and points to it.")

# ---------------------------------------------------------------- Section 2: Figure 3 caption (item 4)
fix("D4",
    "Section 2 names this route without numbers.",
    "One halving there already takes the band past what a 16-bit word holds, so outputs meant for further decimation "
    "leave the FPGA as 32+32-bit words (Section 3).",
    "Item 4, the host route of Figure 3. The DDC's lowest output, 19.1 kSa/s, has a complex band of "
    "0.8 x 19.07 = 15.3 kHz and 95.3 dB by Eq. (6) (Section 2 table), under the 98.1 dB of a 16-bit word (Eq. 8). "
    "One halving on the host gives 7.63 kHz: 49.2 + 10 log10(1.25e9/(2 x 7630)) = 49.2 + 49.1 = 98.3 dB "
    "(dhr_signal_chain.py prints 98.3 dB, 16.04 bits for B = 7630 Hz), past 98.1 dB. The caption's gap remark is "
    "replaced by this, matching the new Section 3 text.")

# ---------------------------------------------------------------- Section 3: Figure 5 caption (item 4)
fix("D4",
    "give 19.1 kSa/s to 4.88 MSa/s in 16-bit words (24 bits below 7.6 kHz) for the formatter, the DMA and a 1 GiB "
    "ring.",
    "give 19.1 kSa/s to 4.88 MSa/s for the formatter, the DMA and a 1 GiB ring, in 16-bit words, or in 24-bit words "
    "for streams that the host decimates further.",
    "Item 4. The FPGA's lowest digitizer rate is 19.1 kSa/s (R_CIC = 4096, Eq. 4), whose passband is 7.63 kHz, so "
    "no FPGA output lies 'below 7.6 kHz'. The 24-bit words are for streams that the host decimates further "
    "(new Section 3 text).")

# ---------------------------------------------------------------- Section 3: the word widths (item 4)
fix("D4",
    "and 16-bit words suffice down to a bandwidth of 7.6 kHz ($f_\\text{out}$ = 19.1 kSa/s). Below that the output "
    "uses" + NL + "24-bit words.",
    wrap("and 16-bit words hold every band the FPGA delivers, the narrowest to within 0.2 dB. The lowest rate, "
         "Eq. (4) with $R_\\text{CIC} = 4096$, is $f_\\text{clk}/8192 = 19.07$ kSa/s, and in its passband of "
         "$0.4 f_\\text{out} = 7.63$ kHz, Eq. (6) gives "
         "$49.2 + 10\\log_{10}\\big(1.25\\ \\text{GSa/s}/(2 \\times 7.63\\ \\text{kHz})\\big) = 49.2 + 49.1 = 98.3$ dB "
         "in the one-channel mode, or 16.0 bits by Eq. (7). Narrower bands come only from further decimation on the "
         "host, where each halving of the band adds 3 dB: 107.2 dB in 1 kHz and 137.2 dB, or 22.5 bits, in 1 Hz. "
         "Streams meant for that decimation therefore leave the FPGA as 24-bit words, which hold 146.2 dB, more than "
         "even the 1 Hz band needs; rounded to 16 bits, they would carry rounding noise about as large as their own "
         "noise. The DDC's 32+32-bit words serve the same purpose: its narrowest band, 15.3 kHz at 19.1 kSa/s, has an "
         "SNR of 95.3 dB (Section 2), which 16+16 bits carry, but one halving on the host takes it to 98.3 dB, past "
         "what a 16-bit word holds."),
    "Item 4. The digitizer's lowest output rate is f_clk/(2 x 4096) = 156.25 MHz/8192 = 19.07 kSa/s (Eq. 4), with a "
    "passband of 0.4 x 19.07 = 7.63 kHz, so the FPGA never delivers a band below 7.6 kHz and 'below that the output "
    "uses 24-bit words' cannot apply to the FPGA's own rates. Eq. (6): 49.2 + 10 log10(1.25e9/(2 x 7630)) = "
    "49.2 + 49.13 = 98.3 dB; Eq. (7): (98.3 - 1.76)/6.02 = 16.04 bits; Eq. (8): a 16-bit word holds 98.1 dB, so the "
    "narrowest FPGA band exceeds it by 0.2 dB (Eq. 6 reaches 98.1 dB at B = 8.1 kHz). Narrower bands exist only "
    "after host decimation: 1 kHz gives 49.2 + 10 log10(1.25e9/2e3) = 49.2 + 58.0 = 107.2 dB (17.5 bits), 1 Hz "
    "gives 49.2 + 88.0 = 137.2 dB (22.5 bits); dhr_signal_chain.py prints these (B = 7630, 1000, 1 Hz) and the "
    "24-bit word's 146.2 dB. Rounding to 16 bits at 19.1 kSa/s would add noise at 98.1 dB, about the band's own "
    "98.3 dB. For the DDC, the Section 2 table gives 95.3 dB in 15.3 kHz at 19.1 kSa/s; one halving adds "
    "10 log10 2 = 3.0 dB, giving 98.3 dB > 98.1 dB, which is where the 32+32-bit output (Sections 1 and 4) is "
    "needed. Consistent with the lock-in plan, which switches to 32-bit words where Eq. (6) passes 98.1 dB.")

# ---------------------------------------------------------------- Section 4: x4 PCIe link (item 5)
fix("D5",
    "therefore streams gap-free on ×2, and two need ×4. The RK3399 has about 4 GB of RAM; a ring buffer of 1 GiB holds"
    + NL + "3.4 s of a wideband DDC, or 110 s of four high-resolution channels at 1.22 MSa/s. What the A72 cores can "
    "compute on" + NL + "the data, for example overlapped FFTs at about $P/100$ complex samples per second for $P$ "
    "floating-point operations" + NL + "per second (main note Eq. 27), has not been measured.",
    wrap("therefore streams gap-free on ×2, and two need ×4. An own image gets ×4 by training all four lanes, which "
         "the board wires and the device tree configures; the stock image trains two (main note Section 5.5). The "
         "RK3399 has about 4 GB of RAM; a ring buffer of 1 GiB holds 3.4 s of a wideband DDC, or 110 s of four "
         "high-resolution channels at 1.22 MSa/s. What the A72 cores can compute on the data, for example overlapped "
         "FFTs at about $P/100$ complex samples per second for $P$ floating-point operations per second (main note "
         "Eq. 27), has not been measured."),
    "Gap 'the x4 PCIe link'. Main note Section 5.5: 'The device tree configures four lanes, and the stock image "
    "trains two. The board wires all four. The maintainer's own test image trained Gen2 x4 on a DHO924S and streamed "
    "752 MiB/s' (msg6412633); its Section 1 summary says the same ('all four lanes, which the board wires'). So x4 "
    "needs only an own image that trains four lanes, and the budgets already count XDMA at Gen2 x4 (14,318 LUTs). "
    "The rest of the paragraph is unchanged, only rewrapped.")

# ---------------------------------------------------------------- Section 4: Figure 12 caption (item 5)
fix("D5",
    "One wideband DDC streams gap-free on ×2 and two need ×4; the note does not say how ×4 is obtained.",
    "One wideband DDC streams gap-free on ×2 and two need ×4, which an own image gets by training all four lanes that "
    "the board wires (main note Section 5.5).",
    "Gap 'the x4 PCIe link', settled from main note Section 5.5 (see the text fix above); the caption points to it.")

# ---------------------------------------------------------------- Section 4: front-port software (item 5)
fix("D5",
    "which needs the `r8152` driver enabled on the DHO (main note Section 5.7).",
    "which needs the `r8152` driver enabled on the DHO (main note Section 5.7)." + NL +
    wrap("In software the front port needs no protocol of its own: the adapter and a Wi-Fi stick are network "
         "interfaces, which the TCP server described below serves as it serves the built-in Ethernet, and for a USB "
         "stick a thread on the RK3399 takes complete packets from the RAM ring and writes them to a file, which the "
         "computer's parser reads later."),
    "Gap 'the front-port software'. Settled from the plan's own design: Section 4 sends the formatter's numbered "
    "packets from the RAM ring with a server thread over one TCP connection, and 'the same packets serve USB, "
    "Ethernet and the DDR3 capture, so one parser on the computer reads them all'. A USB gigabit adapter and a Wi-Fi "
    "stick are network interfaces (main note Section 5.7: the adapter needs CONFIG_USB_RTL8152 and CONFIG_USB_USBNET, "
    "off in OOS; the Wi-Fi 6 stick runs with rtw89, OOS ADR 0027), so the same server serves them; a USB stick "
    "(which 'works' under OOS, main note Section 5.7) takes the same packets as a file. No new number.")

# ---------------------------------------------------------------- Section 4: Figure 13 caption (item 5)
fix("D5",
    "The plan does not describe the software side of these paths.",
    "In software the adapter and the Wi-Fi stick carry the TCP stream of Section 4, and a thread writes the packets "
    "from the RAM ring to a file on the USB stick.",
    "Gap 'the front-port software', settled in the Section 4 text (fix above); the caption follows it.")

# ---------------------------------------------------------------- Section 4: the DAC output stage (item 5)
fix("D5",
    "  cost Section 6.7 works out.",
    "  cost Section 6.7 works out." + NL + NL +
    wrap("These are the eight sources among which the DAC output stage selects, with a demodulator's $X$, $Y$, "
         "magnitude and phase counted separately. The stage's time-shared CORDIC computes the magnitude and phase from a DDC's "
         "$I$ and $Q$; its other items are a third-order interpolator that brings a slow source such as $X$ to "
         "156.25 MSa/s, scaling and offset, the IF modulator of Eq. (14) and the sum with the generator's DDS "
         "(Section 6.1)."),
    "Gap 'the DAC output stage's eight sources and the CORDIC's job'. dhr_budget.py, block 'DAC output stage (S "
    "models)': 'Source selection, 8 x 16 bit' (mux(8, 16)); 'CIC interpolator N = 3 to 156.25 MSa/s'; 'Scale and "
    "offset' (1 DSP); 'Magnitude and phase by a time-shared CORDIC'; 'IF modulator: accumulator, quarter-wave table, "
    "two products' (2 DSP, 1 BRAM36); 'Sum with the generator's DDS, saturation'; DAC register; control: 850 LUTs, "
    "3 DSP, 1 BRAM36 (Section 6.1). The list just above names X, Y, magnitude or phase (4), the IF band (1), the "
    "digitizer's signal (1), a PID's output (1) and a host stream (1): 4 + 1 + 1 + 1 + 1 = 8, the selector's width "
    "and the count of Section 6.7 ('selects among eight sources'); Figure 23 draws the same mapping. Section 6.7 "
    "('the DAC output stage's own third-order interpolator serves slow signals such as X') matches the interpolator.")

# ---------------------------------------------------------------- Section 4: Figure 23 caption (item 5)
fix("D5",
    "the plan lists neither the eight sources nor the CORDIC's job, and the latency follows Eq. (15).",
    "the eight sources are the signals of Section 4, with $X$, $Y$, magnitude and phase counted separately, the "
    "CORDIC computes the magnitude and phase from $I$ and $Q$, and the latency follows Eq. (15).",
    "Gap 'eight sources and the CORDIC's job', settled in the Section 4 text (fix above); the caption follows it.")

# ---------------------------------------------------------------- Section 6.1: the wideband DDC's items (items 2 and 5)
fix("D2",
    "The spectrum-analyser plan now uses this count for its front end, without the half-band, the output FIFO, the"
    + NL + "rounding and the sample counter: 4,800 LUTs, 40 DSP slices and 4 BRAM36, against its earlier round 3,000 "
    "LUTs. The" + NL + "polyphase CIC alone has 98 adders of about 24 bits, 2,352 LUTs before the allowance.",
    wrap("The wideband DDC has no CIC with a rate change $R_\\text{CIC}$: its 48-tap FIR takes the polyphase CIC's "
         "156.25 MSa/s straight down to 78.1 MSa/s, Eq. (4) with $R_\\text{CIC} = 1$. Its items are the NCO of the "
         "narrowband DDC (574 LUTs, 4 BRAM36), the 16 products on 16 DSP slices, the polyphase CIC's 98 adders of "
         "about 24 bits (2,352 LUTs) with 50 LUTs of rounding between its stages, the FIR on 24 DSP slices with its "
         "delay lines and control (196 LUTs), an optional half-band by 2 to 39 MSa/s on 6 DSP slices (100 LUTs), "
         "and the rounding, the output FIFO and the sample counter (88 LUTs, 1 BRAM36): 3,360 LUTs, 46 DSP slices "
         "and 5 BRAM36 before the allowance, 5,050 LUTs by Eq. (19). The spectrum-analyser plan uses this count for "
         "its front end, without the half-band to 39 MSa/s, the rounding, the output FIFO and the sample counter: "
         "4,800 LUTs, 40 DSP slices and 4 BRAM36 with the 48-tap FIR, and the same LUTs with 28 DSP slices when the "
         "half-band of Section 6.3 replaces the FIR."),
    "Items 2 and 5. (a) Which form: this sentence's 40 DSP slices are the 48-tap FIR form: 16 mixer + 24 FIR = 40; "
    "its 'half-band' is the optional half-band to 39 MSa/s (6 DSP), not the 47-tap half-band of Section 6.3. "
    "dhr_merge_options.py prints 'RTSA front end, R_tot = 16, as counted (48-tap FIR): 4,800 LUT, 40 DSP, 4 BRAM36' "
    "(raw 574 + 2352 + 50 + 96 + 100 = 3,172 LUTs; x 1.5 = 4,758 -> 4,800) and '... with a half-band and the droop "
    "per bin: 4,800 LUT, 28 DSP' (16 + 12; the half-band keeps the FIR's 96 + 100 LUTs of delay lines and control); "
    "dhr_shared_front.py 'front, one input' = (4800, 5550, 28, 4.0). The RTSA plan quotes the FIR form "
    "(4,800 LUTs, 5,700 FFs, 40 DSP, 4 BRAM36) and recommends the half-band. (b) Gap 'wideband DDC not itemized, no "
    "CIC named': dhr_budget.py items, NCO 574 LUTs (48 + 112 + 80 + 288 + 16 + 30) and 4 BRAM36; mixer 16 DSP; adders "
    "98 x 24 = 2,352; rounding 50; FIR 24 DSP + delay lines 96 + control 100 = 196 LUTs; optional half-band 6 DSP, "
    "100 LUTs; rounding 40 + counter 48 = 88 LUTs and FIFO 1 BRAM36. Sum 574 + 2352 + 50 + 196 + 100 + 88 = 3,360 "
    "LUTs (= 574 + 2,786 as printed), 16 + 24 + 6 = 46 DSP, 4 + 1 = 5 BRAM36; 1.5 x 3,360 = 5,040 -> 5,050 (Eq. 19), "
    "the table's figure. There is no CIC with R_CIC; Eq. (4) with R_CIC = 1 gives 156.25/2 = 78.125 MSa/s "
    "(dhr_signal_chain.py prints R_CIC = 1). (c) 'now' and 'against its earlier round 3,000 LUTs' are correction "
    "history and are dropped; the 2,352 LUTs of the adders stay in the new text.")

# ---------------------------------------------------------------- Section 6.2: D1 and D2 (item 1)
fix("D1",
    "carry their own DDR3 controller, and D1 and D2 the generator's DDS. D4 takes the time tagger's blocks from that "
    "plan" + NL + "(`scripts_archive/tt_budget.py`).",
    wrap("carry their own DDR3 controller, and D1 and D2 the generator's DDS and the AUX OUT modulator (100 LUTs). D4 "
         "takes the time tagger's blocks from that plan (`scripts_archive/tt_budget.py`)."),
    "Item 1. dhr_budget.py POINTS: D1 = INFRASTRUCTURE + DDS + DDR3_X16 + 2 x narrowband DDC + hi-res + DAC output "
    "stage + ('AUX OUT sigma-delta', 1) + stream formatter + DDR3 capture logic; D2 = INFRASTRUCTURE + DDS + 4 x "
    "narrowband DDC + DAC output stage + ('AUX OUT sigma-delta', 1) + stream formatter. Without the AUX item: D1 "
    "18,818 + 1,000 + 4,564 + 6,500 + 4,700 + 850 + 1,000 + 450 = 37,882 against 37,982; D2 18,818 + 1,000 + 13,000 "
    "+ 850 + 1,000 = 34,668 against 34,768; the difference is the AUX modulator's 100 LUTs (and 100 FFs) in both. "
    "Named in the sentence that already names the formatter, the DDR3 and the DDS of these points; the rows stay.")

fix("D1",
    "Tight at 82 % of the LUTs; the total is 100 LUTs above the blocks the row names, the AUX modulator's count, which "
    "the row does not mention.",
    "Tight at 82 % of the LUTs, the AUX modulator's 100 LUTs included.",
    "Item 1: the text below the table now names the AUX OUT modulator in D1 and D2, so the caption no longer reports a "
    "gap; 37,982 LUTs includes its 100 LUTs (dhr_budget.py POINTS).")

fix("D1",
    "It fits at 75 % of the LUTs; as in D1, the total is 100 LUTs above the named blocks, the AUX modulator's count.",
    "It fits at 75 % of the LUTs, the AUX modulator's 100 LUTs included.",
    "Item 1, as for Figure 29: 34,768 LUTs includes the AUX modulator's 100 LUTs (dhr_budget.py POINTS).")

# ---------------------------------------------------------------- Section 6.3: the lock-in DDC's last decimation (item 5)
fix("D5",
    "The narrowband DDC's time-shared filter is too small for the change to matter.",
    wrap("The narrowband DDC's time-shared filter is too small for the change to matter. A lock-in needs neither of "
         "the FIR's jobs. Its time-constant filter keeps a band far narrower than the DDC's, and within a fifth of "
         "the CIC's output rate the CIC alone rejects the aliases by 63.1 dB or more (Eq. 21). The lock-in DDC below "
         "therefore has no FIR and no decimation by 2: the CIC's output, at $f_\\text{clk}/R_\\text{CIC}$, goes "
         "straight to the time-constant filter, as in Section 6.8."),
    "Gap 'what does the lock-in DDC's final /2'. dhr_merge_options.py counts the lock-in DDC as "
    "nb_lockin = (2134 - 680 - 120, 1994 - 680 - 120, 18 - 2 + 20, 5.0): the FIR's 2 DSP, its control (120/120) and "
    "its 0.5 BRAM36 removed and nothing added, the CIC unchanged (integrators 84/76/68/60/52 bit for R_CIC up to "
    "4096). So nothing decimates by 2 after the CIC, and its output stays at f_clk/R_CIC; a CIC taking 2 R_CIC "
    "would need wider registers that are not counted. Eq. (21) with beta = 0.2 gives |sin(0.8 pi)/(0.8 pi)|^5 = "
    "-63.1 dB (dhr_merge_options.py prints 'beta = 0.20: ... -63.1 dB'), and it applies at any CIC's own output "
    "rate, so a band within a fifth of f_clk/R_CIC is protected as well as Eq. (5) protects the plan's DDC. Section "
    "6.3 already states that the time-constant filter is far narrower than the band, and Section 6.8 makes the same "
    "choice ('a first-order low-pass per frequency, the lock-in's time constant, replaces the compensation FIR'; "
    "fastest output f_clk/(5M), the comb's rate). Numbers unchanged: 2,050 LUTs, 36 DSP.")

# ---------------------------------------------------------------- Section 6.3: the wideband front's row (item 2)
fix("D2",
    "| Wideband front end at 78.1 MSa/s, as the spectrum analyser uses it | 98 polyphase additions (49 slices), with "
    "the half-band | 4,800 LUTs, 40 DSP | 1,250 LUTs, 77 DSP |",
    "| Wideband front end at 78.1 MSa/s with the half-band, as the spectrum analyser uses it | 98 polyphase additions "
    "(49 slices) | 4,800 LUTs, 28 DSP (40 with the 48-tap FIR) | 1,250 LUTs, 77 DSP |",
    "Item 2. The row's 'after the move' is the half-band form with the adders in DSP slices: dhr_merge_options.py "
    "fe16_hb_dsp = (574 + 50 + 196, 910 + 316, 16 + 49 + 12, 4) -> 1,250 LUTs, 1,850 FFs, 77 DSP; 77 = 28 + 49 by "
    "Eq. (22) (98 additions / 2). Its 'as counted' 40 DSP was the 48-tap FIR form (16 + 24), from which the move "
    "would give 89, not 77. The half-band form as counted is 4,800 LUTs, 28 DSP (fe16_hb_lut: raw 3,172 LUTs -> "
    "4,800; 16 + 12 DSP; dhr_shared_front.py 'front, one input' (4800, 5550, 28, 4)). 'with the half-band' moves "
    "to the block's name so that it covers both columns; the FIR form stays in brackets. Four cells as before.")

# ---------------------------------------------------------------- Section 6.3: Figure 38 caption (item 5)
fix("D5",
    "The plan does not state what does its final decimation by 2.",
    "It has no decimation by 2 after the CIC either: the CIC's output, at $f_\\text{clk}/R_\\text{CIC}$, goes "
    "straight to the time-constant filter, and within a fifth of that rate the CIC alone rejects the aliases by "
    "63.1 dB or more (Eq. 21).",
    "Gap 'the lock-in DDC's final /2', settled in the Section 6.3 text (fix above); the caption follows it.")

# ---------------------------------------------------------------- Section 6.6: 23,518 LUTs (item 3)
fix("D3",
    "Every variant (Figure 60) includes the generator's DDS, the DAC output stage, the AUX OUT modulator, the stream "
    "formatter and the" + NL + "basic preview scope, 23,518 LUTs, 5 DSP slices and 45.5 BRAM36 without the DDCs. The "
    "script",
    wrap("Besides its DDCs, every variant (Figure 60) carries the infrastructure of a dedicated image (18,818 LUTs, "
         "31 BRAM36), the generator's DDS, the DAC output stage, the AUX OUT modulator, the stream formatter and the "
         "basic preview scope, 23,518 LUTs, 5 DSP slices and 45.5 BRAM36 in all. The script"),
    "Item 3. dhr_shared_front.py lockin_base() = INFRASTRUCTURE + DDS + DAC output stage + AUX OUT sigma-delta + "
    "stream formatter + PREVIEW = (23518, 28453, 5, 45.5). LUTs 18,818 + 1,000 + 850 + 100 + 1,000 + 1,750 = 23,518; "
    "DSP 0 + 2 + 3 + 0 + 0 + 0 = 5; BRAM36 31 + 6 + 1 + 0 + 2 + 5.5 = 45.5. The five listed blocks alone are "
    "4,700 LUTs, 5 DSP, 14.5 BRAM36, so the sentence has to name the infrastructure; variant (a) = 23,518 + 4 x 3,250 "
    "= 36,518 confirms the base.")

# ---------------------------------------------------------------- Section 9: the MHO900's DAC (item 5)
fix("D5",
    "two analog signals. The DAC38J82 takes its data over JESD204B, so the own image needs a JESD204B transmitter for"
    + NL + "them, as for a stream from the host (main note Section 5.9)." + NL + "It uses the same main board as the "
    "DHO" + NL + "(main note Section 5.7), so the LAN and USB limits of Section 4 are the same. On the FMK230T boards "
    "the work needs" + NL + "Fudan's tools (main note Section 5.6).",
    wrap("two analog signals. The DAC38J82 takes its data over JESD204B, so an own image needs a JESD204B transmitter "
         "for them, as for its own DDS or a stream from the host; LiteJESD204B is one candidate (main note Section "
         "5.9). The MHO900 uses the same main board as the DHO (main note Section 5.7), so the LAN and USB limits of "
         "Section 4 are the same. On the FMK230T boards the work needs Fudan's tools (main note Section 5.6)."),
    "Gap 'how the MHO900's DDC outputs reach the DAC38J82': settled; Section 9 already says that a JESD204B "
    "transmitter is needed, and Figure 79's caption and image agree. Exactness only: main note Section 5.9 says this "
    "for an own generator DDS ('The DAC38J82 takes its data over JESD204B, so an own image needs a JESD204B "
    "transmitter (Figure 73). LiteJESD204B ... is one candidate'), not for a host stream, so the citation now covers "
    "the DDS and the candidate the caption names; 'the own image' becomes 'an own image'; 'It' becomes 'The MHO900', "
    "since the sentence before now ends on LiteJESD204B; the irregular wrap left by an insertion (lines of 60 and 38 "
    "characters) is rewrapped.")

fix("D5",
    "the DDC outputs as well as a stream from the host (main note Section 5.9); LiteJESD204B is one candidate.",
    "the DDC outputs as well as its own DDS or a stream from the host; LiteJESD204B is one candidate (main note "
    "Section 5.9).",
    "Same gap: the caption's attribution follows the text fix above (main note Section 5.9 covers the DDS and "
    "LiteJESD204B).")


# ------------------------------------------------------------------------------------------------- apply and check
def odd_dollars(line):
    return len(re.findall(r"(?<![\\$])\$(?!\$)", line)) % 2 == 1


def cells(row):
    out, cur, in_math = [], "", False
    for i, ch in enumerate(row):
        if ch == "$" and (i == 0 or row[i - 1] != "\\"):
            in_math = not in_math
        if ch == "|" and not in_math and (i == 0 or row[i - 1] != "\\"):
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return len(out)


def main():
    raw = NOTE.read_bytes().decode("utf-8")
    assert "\r\n" in raw and raw.replace("\r\n", "").count("\n") == 0, "note is not pure CRLF"
    text = raw
    n_fig0, n_tag0 = text.count("![Figure"), text.count("\\tag{")
    bad = 0
    forbidden = re.compile(r"\b(earlier|now|previously|corrected|revised|correction|we|our|my|me|us)\b", re.I)
    for k, fx in enumerate(FIXES, 1):
        find, repl = fx["find"], fx["replace"]
        n = text.count(find)
        if n != 1:
            print(f"[{k} {fx['id']}] find occurs {n} times: {find[:80]!r}")
            bad += 1
            continue
        if "\n" in repl.replace("\r\n", ""):
            print(f"[{k} {fx['id']}] bare LF in replacement")
            bad += 1
        for w in set(forbidden.findall(repl)):
            print(f"[{k} {fx['id']}] word {w!r} in the replacement")
            bad += 1
        at = text.index(find)
        line_no = text.count("\r\n", 0, at) + 1
        text = text.replace(find, repl)
        # check the changed lines
        start = text.rfind("\r\n", 0, at) + 2 if text.rfind("\r\n", 0, at) >= 0 else 0
        end = text.find("\r\n", at + len(repl))
        seg = text[start:end if end >= 0 else len(text)]
        for j, ln in enumerate(seg.split("\r\n")):
            caption = ln.startswith("*Figure")
            table = ln.startswith("|")
            if odd_dollars(ln):
                print(f"[{k} {fx['id']}] odd $ count on line {line_no + j}: {ln[:90]!r}")
                bad += 1
            if not caption and not table and len(ln) > WIDTH and ln != find:
                print(f"[{k} {fx['id']}] line {line_no + j} has {len(ln)} characters: {ln[:60]!r}")
            if table:
                print(f"[{k} {fx['id']}] table row cells: {cells(ln)} (find row had {cells(find)})")
        print(f"[{k} {fx['id']}] applied at line {line_no}")
    assert text.replace("\r\n", "").count("\n") == 0, "bare LF after the fixes"
    assert text.count("![Figure") == n_fig0 and text.count("\\tag{") == n_tag0, "figure or tag count changed"
    print(f"figures {n_fig0}, tags {n_tag0}, lines {raw.count(chr(10))} -> {text.count(chr(10))}; problems: {bad}")
    (WORK / "DDC_copy_patched.md").write_bytes(text.encode("utf-8"))
    (WORK / "DDC_copy_patched_LF.md").write_bytes(text.replace("\r\n", "\n").encode("utf-8"))
    (WORK / "DDC_copy_original.md").write_bytes(raw.encode("utf-8"))
    OUT.mkdir(exist_ok=True)
    (OUT / "ddc.json").write_text(json.dumps(FIXES, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT / "ddc.json", len(FIXES), "fixes")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
