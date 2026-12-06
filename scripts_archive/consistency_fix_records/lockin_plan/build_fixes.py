"""Build the text fixes for Lockin_extref_implementation_plan.md, apply them to a scratch copy, check them, and write
lockin.json, lockin_figures.json and lockin_scripts.json. Reads the note and scripts; writes only to the scratchpad."""
import difflib
import json
import re
import sys
import textwrap
from pathlib import Path

NOTES = Path(r"<notes folder>")
NOTE = NOTES / "Lockin_extref_implementation_plan.md"
SCRATCH = Path(__file__).resolve().parent
OUT = SCRATCH.parent / "fixjson"
WIDTH = 118


UNITS = r"(?:µs|ns|ms|MHz|kHz|Hz|MSa/s|kSa/s|MB/s|GB/s|LUTs|BRAM36|DSP|dB|%|bit|clocks|samples|flip-flops)"
GLUE = [
    (re.compile(r"(?<=\d) (?=" + UNITS + r"\b|%)"), "\x00"),                 # number and unit
    (re.compile(r"\b(Eqs?\.) (?=[\(\d])"), "\\1\x00"),                        # Eq. (3), Eq. 12
    (re.compile(r"\bAUX OUT\b"), "AUX\x00OUT"),
    (re.compile(r"\b(Sections?|Figure|Step|front|Front) (?=[\dA-Z])"), "\\1\x00"),  # Section 6, front A
    (re.compile(r"\$ = (?=\d)"), "$\x00=\x00"),                               # $x$ = 2.662
]


def wrap(text, initial_indent="", subsequent_indent=""):
    """Hard-wrap at WIDTH without breaking inside $...$, between a number and its unit, or inside 'Eq. (3)',
    'Section 6' and 'front A'."""
    prot, inside = [], False
    for ch in text:
        if ch == "$":
            inside = not inside
        prot.append("\x00" if (ch == " " and inside) else ch)
    s = "".join(prot)
    for pat, rep in GLUE:
        s = pat.sub(rep, s)
    s = textwrap.fill(s, width=WIDTH, initial_indent=initial_indent, subsequent_indent=subsequent_indent,
                      break_long_words=False, break_on_hyphens=False)
    return s.replace("\x00", " ")


E = []  # (id, find, replace, why)

# ---------------------------------------------------------------- item 1
E.append(("L1",
          "- **The resource figures** carry about ±30 %; L2, L4 and L5 depend on the moves of the DDC plan's Section 6.3, "
          "which\n  need the DSP48E1 primitives instantiated by hand.",
          wrap("- **The resource figures** carry about ±30 %; L2 and L5 depend on the moves of the DDC plan's Section 6.3 "
               "with front A, and L4 as well with front B; the moves need the DSP48E1 primitives instantiated by hand.",
               subsequent_indent="  "),
          "lockin_extref_budget.py, as counted, on 46,200 LUTs: front A L2 37,032 (80.16 %, tight), L4 35,718 (77.31 %, "
          "fits), L5 37,668 (81.53 %, tight); front B L2 38,782 (83.94 %, tight), L4 37,018 (80.13 %, tight), L5 40,268 "
          "(87.16 %, over the limit). After the moves every one of them fits (front A L2 33,982 = 73.55 %, L5 30,568 = "
          "66.16 % with 127 of 160 DSP = 79.38 %; front B L2 34,432 = 74.53 %, L4 30,618 = 66.27 %, L5 with two back "
          "ends moved 33,918 = 73 %). So L4 needs the moves only with front B; the old wording listed it for both."))

# ---------------------------------------------------------------- item 2
E.append(("L2",
          "are mixed by one NCO, whose phases at $n f_0$ and $f_0$ start together, and pass through identical decimators; "
          "the",
          "are mixed by NCOs at $n f_0$ and $f_0$, started together (one for $n = 1$), and pass through identical "
          "decimators; the",
          "Figure 1 caption: with the Section 3 wording, $n = 1$ uses one accumulator for both mixers and $n \\ge 2$ a "
          "second one at $n f_0$ (Section 2, 'a second phase accumulator with the step nK'), so 'one NCO whose phases "
          "...' becomes 'NCOs ... (one for n = 1)'. Line stays within 118 characters."))
E.append(("L2",
          "$Y$. The frequency tracking (purple) keeps the NCO near the reference.",
          "$Y$. The frequency tracking (purple) keeps the NCOs near the reference.",
          "Figure 1 caption: plural to match the NCOs of the previous line; the tracking corrects $K$, and the second "
          "accumulator's step $nK$ with it."))
E.append(("L2",
          "$\\hat\\theta_r$ is multiplied by $n$ modulo $2^{32}$ in a DSP slice. Any $n$ from 1 to 1023 costs nothing "
          "extra\nbeyond the accumulator, a mixer and a decimator; on the signal channel's own NCO, which is all that $n$ "
          "changes,\nonly the step differs. Fractions such as $f_r/8$, which the Moku's PLL offers, need the unwrapped "
          "angle, i.e. counted\nturns, and with them the PLL's risk of a cycle slip; they are not budgeted.",
          wrap("$\\hat\\theta_r$ is multiplied by $n$ modulo $2^{32}$ in a DSP slice. With front A any $n$ from 2 to 1023 "
               "costs that accumulator with four lanes of folding and tables of its own (Sections 3 and 6); with front B "
               "it costs nothing, since each back end has its own NCO, on which $n$ changes only the step. Fractions such "
               "as $f_r/8$, which the Moku's PLL offers, need the unwrapped angle, i.e. counted turns, and with them the "
               "PLL's risk of a cycle slip; they are not budgeted."),
          "Section 2's cost sentence was inexact: with front A, $n \\ge 2$ needs no extra mixer or decimator but a whole "
          "four-lane NCO (the budget's nco_items(4): 318 LUTs, 510 FFs, 2 BRAM36 raw), while front B's back ends each "
          "have their own NCO (dhr_shared_front.backend_items_real: 48-bit accumulator, folding, 1,024 x 18 table), so "
          "there only the step changes. Paragraph re-wrapped from this line to its end."))
E.append(("L2",
          "  in the one-channel mode (main note Eq. 20); one NCO with four lanes feeds both mixers. The sum is a boxcar of "
          "four\n  samples and costs nothing beyond the mixers.",
          wrap("in the one-channel mode (main note Eq. 20). For $n = 1$ one NCO with four lanes feeds both mixers; for "
               "$n \\ge 2$ the signal's mixer takes the second accumulator of Section 2, at $n f_0$ with the step $nK$ and "
               "started with the first, with four lanes of folding and tables of its own (Section 6). The sum is a boxcar "
               "of four samples and costs nothing beyond the mixers.", initial_indent="  ", subsequent_indent="  "),
          "lockin_extref_budget.py counts front A with one NCO 'shared by both mixers' and a reference mixer 'with the "
          "same sine and cosine', which holds only for n = 1; Section 2 makes the signal's NCO for n f0 a second "
          "accumulator with step nK. The bullet now states both cases and points to the cost in Section 6."))
E.append(("L2",
          "| S-L | 37,982 (82 %) | 87 (54 %) | 38,432 (83 %) | 100 (62 %) | tight (tight) |",
          "| S-L | 37,982 (82 %) | 87 (54 %) | 38,432 (83 %) | 100 (62 %) | tight (tight) |\n\n"
          + wrap("Front A's rows count one NCO, which serves both mixers for $n = 1$. For $n \\ge 2$ the signal's "
                 "accumulator at $n f_0$ with its four lanes adds 318 LUTs, 510 flip-flops and 2 BRAM36 before the "
                 "allowance, so that front A takes 5,100 LUTs, 4,800 flip-flops and 7 BRAM36. L1 then takes 32,518 LUTs "
                 "(70 %) and 48 BRAM36 (51 %) and still fits; L2, L3 and S-L take the same 500 LUTs more, 81, 73 and 90 % "
                 "as counted and, for L2 and S-L, 75 and 83 % after the moves, with their verdicts unchanged. L4 as "
                 "counted demodulates $n = 1$ beside one harmonic, whose row carries its own NCO at $n f_0$; L5 needs one "
                 "more NCO for two samples per clock, 300 LUTs and 1 BRAM36, when its three signals share one harmonic "
                 "$n \\ge 2$. Front B needs nothing, since each back end has its own NCO."),
          "Derived with the budget script's own functions. nco_items(4) raw: LUTs 48 (accumulator) + 48 (3 x 16-bit lane "
          "adders) + 184 (folding, mux(2,10) and mux(2,36) on 4 lanes) + 38 (signs, control) = 318; FFs 96 + 144 + 48 + "
          "184 + 38 = 510; 2 BRAM36. Front A two-channel: allowed(raw NCO4 + MIX2 + 2 DEC) = 4,600 / 4,050 / 20 / 5 -> "
          "with a second NCO4 inside the allowance 5,100 / 4,800 / 20 / 7 (+500 LUTs, +750 FFs, +2 BRAM36); the same +500 "
          "/ +750 / +2 with the moves (2,550 -> 3,050). Totals on 46,200 LUTs and 95 BRAM36: L1 32,518 (70.39 %), 35,953 "
          "FFs (38.91 %), 34 DSP, 48 BRAM36 (50.53 %), fits; L2 37,532 (81.24 %, tight), L3 33,518 (72.55 %, fits), S-L "
          "41,532 (89.90 %, over the limit); with the moves L2 34,482 (74.64 %, fits), S-L 38,482 (83.29 %, tight). L4: "
          "its HARM block already holds nco_items(4, 'NCO at n f0'), so 35,718 stays. L5: nco_items(2) raw 190 LUTs, 286 "
          "FFs, 1 BRAM36 -> front A four-channel 7,950 -> 8,250 LUTs (+300), 6,950 -> 7,400 FFs, 7 -> 8 BRAM36; L5 37,968 "
          "(82.18 %, still tight), with the moves 30,868 (66.81 %, fits). Front B: each back end has its own NCO. Placed "
          "under the second design-point table, before Figure 21; the tables themselves are unchanged."))

# ---------------------------------------------------------------- item 3
E.append(("L3",
          "does enter the result unless Eq. (3) is still applied on top. The loop's delay is the chain plus one angle, "
          "2.94 µs +\n0.20 µs at 4.88 MSa/s, which by the main note's Eq. (43), $f_c = 1/(8\\tau)$, allows a loop "
          "bandwidth of about\n40 kHz. The plan therefore takes the reference's phase directly (Eq. 3) with the FLL as the "
          "default, and keeps the PLL\nas a mode of the same hardware.",
          wrap("does enter the result unless Eq. (3) is still applied on top. The loop's delay is the chain's "
               "$13/f_\\text{out}$ = 2.662 µs and its 0.26 µs of pipeline (Eq. 12) plus one angle of 32 clocks, "
               "0.205 µs, together 3.13 µs at 4.88 MSa/s; the output filter's 14 ns in Eq. (12) lies outside the loop. "
               "By the main note's Eq. (43), $f_c = 1/(8\\tau)$, that allows a loop bandwidth of about 40 kHz. The plan "
               "therefore takes the reference's phase directly (Eq. 3) with the FLL as the default, and keeps the PLL as "
               "a mode of the same hardware."),
          "The old 2.94 µs is lockin_extref_numbers.py's 'lat' = 13/f_out + 0.26 µs + 14 ns = 2.6624 + 0.26 + 0.014 = "
          "2.9364 µs, i.e. DDC plan Eq. (15) including the output filter's group delay, which belongs to the DAC path "
          "and not to the PLL loop (NCO -> mixer -> chain -> vectoring CORDIC -> PI -> K). 0.26 µs is the 40-cycle "
          "pipeline of the main note's Eq. (31), carried by DDC plan Eq. (15) and this note's Eq. (12). One angle = "
          "32/156.25 MHz = 0.2048 µs. Loop delay 2.6624 + 0.26 + 0.2048 = 3.1272 µs; shown as 2.662 + 0.26 + 0.205 = "
          "3.127 -> 3.13 µs so the displayed addends sum correctly (2.66 + 0.26 + 0.20 would give 3.12). f_c = 1/(8 x "
          "3.127 µs) = 39.97 kHz; 1/(8 x 3.13 µs) = 39.94 kHz; both round to 40 kHz, so 'about 40 kHz' stays (the old "
          "script value was 39.8 kHz from 3.14 µs)."))
E.append(("L3",
          "The loop's delay, the chain plus one angle, is 2.94 µs + 0.20 µs at 4.88 MSa/s, which by the main note's "
          "Eq. (43) allows a loop bandwidth of about 40 kHz;",
          "The loop's delay, the chain's 2.662 µs + 0.26 µs plus one angle of 0.205 µs, is 3.13 µs at 4.88 MSa/s, which "
          "by the main note's Eq. (43) allows a loop bandwidth of about 40 kHz;",
          "Figure 9 caption, the same correction as the Section 2 text: 2.662 + 0.26 + 0.205 = 3.127 µs -> 3.13 µs; "
          "1/(8 x 3.127 µs) = 40.0 kHz."))
E.append(("L3",
          "= 2.66 + 0.26 + 0.01 + 0.61\\ \\mu\\text{s} + m\\tau = 3.55\\ \\mu\\text{s} + m\\tau \\tag{12}",
          "= 2.662 + 0.26 + 0.014 + 0.614\\ \\mu\\text{s} + m\\tau = 3.55\\ \\mu\\text{s} + m\\tau \\tag{12}",
          "Eq. (12)'s substitution: 13/f_out = 13/4.8828 MSa/s = 2.6624 µs, tau_filter = 14 ns, 96/156.25 MHz = "
          "0.6144 µs. The displayed 2.66 + 0.26 + 0.01 + 0.61 sums to 3.54, not the stated 3.55; with three decimals "
          "2.662 + 0.26 + 0.014 + 0.614 = 3.550, and the chain's first term matches the 2.662 µs of the PLL sentence. "
          "Equation number and result unchanged; drop this element if the old rounding is preferred."))

# ---------------------------------------------------------------- item 4
E.append(("L4",
          "if it were a first-order filter (a condition, not a measurement). In the four-channel mode it keeps aliasing at "
          "the\nADC out of the signal channels (DDC plan Section 3). Figure 12 shows both modes.",
          wrap("if it were a first-order filter (a condition, not a measurement). In the four-channel mode it keeps "
               "aliasing at the ADC out (DDC plan Section 3), and the reference's channel needs that as much as the "
               "signals': all four channels take the same analog setting, the limit while $f_r$ stays below about "
               "20 MHz and above that an external filter that removes the content above 156.25 MHz. The phase between "
               "the channels then stays one constant, which the calibration of Eq. (18) takes in the same setting. "
               "Figure 12 shows both modes."),
          "Section 4 already requires the reference's content above 156.25 MHz filtered off before the ADC, but Section 3 "
          "and Step 5 applied the limit to the signal channels only. DDC plan Section 3: 'The 20 MHz limit, or an "
          "external filter, is the anti-alias filter there.' The phase table of Section 4 ('The same with the 20 MHz "
          "limit, at 20 and 21 MHz: 14.0 against 13.4 deg, 0.64 deg') already assumes the limit on both sides; with one "
          "setting on every channel the channels differ only by that mismatch, a constant that Eq. (18) removes when it "
          "is taken in the same setting. Design choice: the same analog setting on all four channels, the limit below "
          "about 20 MHz, an external filter above."))
E.append(("L4",
          "In the four-channel mode, at 312.5 MSa/s per channel, it keeps aliasing at the ADC out of the signal channels, "
          "and Step 5 turns it on there (Sections 3 and 7); the reference then has to stay below the channel's Nyquist "
          "frequency of 156.25 MHz, with the front end's content above it filtered off before the ADC (Section 4).",
          "In the four-channel mode, at 312.5 MSa/s per channel, it keeps aliasing at the ADC out of all four channels, "
          "the reference's included, and Step 5 turns it on there while $f_r$ stays below about 20 MHz; above that an "
          "external filter on every channel removes the content above the channel's Nyquist frequency of 156.25 MHz, "
          "below which the reference has to stay, and the calibration of Eq. (18) is taken in the same setting "
          "(Sections 3, 4 and 7).",
          "Figure 12 caption made to agree with Sections 3, 4 and Step 5 as fixed."))
E.append(("L4",
          "In the four-channel mode the reference has to stay below 156.25 MHz, the channel's Nyquist frequency, with "
          "any\ncontent of the front end above it filtered off before the ADC. The MHO900, which samples at 2 GSa/s per "
          "channel in\nits two-channel mode, and whose MHO98 is rated to 1 GHz (DDC plan Section 9), is the platform for "
          "references of\nhundreds of megahertz.",
          wrap("In the four-channel mode the reference passes through the same chain as each signal, a mixer at $f_0$ "
               "and a decimator of its own with front A, or one of the four back ends with front B. It has to stay below "
               "156.25 MHz, the channel's Nyquist frequency, and every channel, the reference's included, takes the same "
               "filter against aliasing at the ADC: the 20 MHz limit for references below about 20 MHz and an external "
               "filter above (Section 3). The MHO900, which samples at 2 GSa/s per channel in its two-channel mode, and "
               "whose MHO98 is rated to 1 GHz (DDC plan Section 9), is the platform for references of hundreds of "
               "megahertz."),
          "Names what filters the reference channel (the same as the signals', Section 3) instead of leaving 'filtered "
          "off' without a filter. The chain sentence follows the budget: front A's four-channel row is 'NCO for two "
          "samples per clock, four mixers and decimators' (MIX4: four mixers of 4 products each, three signals plus the "
          "reference), front B's 'the real front and four back ends'. Paragraph re-wrapped."))
E.append(("L4",
          "frequency doubler from the reference; three signals with one reference, with the 20 MHz limit on in the "
          "four-channel\nmode to keep aliasing at the ADC out (DDC plan Section 3).",
          wrap("frequency doubler from the reference; three signals with one reference, with the 20 MHz limit on all "
               "four channels, the reference's included, to keep aliasing at the ADC out (DDC plan Section 3), and the "
               "calibration of Eq. (18) taken in that setting."),
          "Step 5 made to agree with Section 3: the limit on the reference's channel as well, and the calibration taken "
          "with it, since the limit's phase (14 deg at 5 MHz for a first-order 20 MHz corner, a condition) enters every "
          "channel."))

# ---------------------------------------------------------------- item 5
E.append(("L5",
          "| Preview scope, 16 k samples (DDC plan Section 6.4) | 1,750 | 1,600 | 0 | 5.5 |",
          "| Preview scope, 16 k samples (DDC plan Section 6.4) | 1,750 | 1,600 | 0 | 5.5 |\n\n"
          + wrap("Beyond their fronts, the further demodulators of L4 and L5 add only their rotations: they share the "
                 "core's vectoring CORDIC and, time-shared, its product $n\\hat\\theta_r$. The time-constant filter makes "
                 "one update per clock, 32 per output sample at 4.88 MSa/s. L4's two pairs of $X$ and $Y$ need "
                 "$2 \\times 2m \\le 32$ updates, so every $m$ up to 8 fits. L5's three pairs need $3 \\times 2m$, which "
                 "allows $m \\le 5$ at 4.88 MSa/s; $m = 8$, 48 updates, needs 48 clocks per sample, i.e. "
                 "$R_\\text{CIC} \\ge 24$ and $f_\\text{out} \\le 3.26$ MSa/s, or a second filter, the core's item of 172 "
                 "LUTs and 4 DSP slices before the allowance, which the tables do not count. Each demodulator is a "
                 "packet source of its own in the stream formatter, so the rate of Eq. (19) multiplies: L4 makes "
                 "39.1 MB/s at 4.88 MSa/s with 16-bit words, which PCIe and the DDR3 carry and the rear USB port only at "
                 "the top of its streaming estimate, and L5 58.6 MB/s, which only PCIe and the DDR3 carry at the full "
                 "rate; USB streaming carries 2.3–3.3 MSa/s and Ethernet 0.98 MSa/s per demodulator. The DAC output "
                 "stage's source selection puts one demodulator's $X$ or $R$ on the DAC, AUX OUT takes one slow signal, "
                 "and the other pairs leave only as streams."),
          "From the plan's own numbers. Section 3: 16 updates per output sample at m = 8 within the 32 clocks per sample "
          "at 4.88 MSa/s, i.e. one update per clock (156.25 MHz / 4.8828 MSa/s = 32). L4: 2 pairs x 2 x 8 = 32 <= 32. "
          "L5: 3 x 2 x 5 = 30 <= 32, 3 x 2 x 6 = 36 > 32, so m <= 5; m = 8 needs 48 clocks per sample, 2 R_CIC >= 48, "
          "R_CIC >= 24, f_out = 156.25 MHz/48 = 3.255 MSa/s. Second filter = the core's time-constant item, 172 LUTs, "
          "140 FFs, 4 DSP raw (258 -> 300 LUTs after the allowance). Rates: Eq. (19) 2 x 2 B x 4.8828 MSa/s = 19.53 MB/s "
          "per pair; x 2 = 39.06 -> 39.1 MB/s (USBTMC 1 MiB 27-38.7 MB/s does not reach it, streaming bulk 27-40 MB/s "
          "only at its top); x 3 = 58.59 -> 58.6 MB/s; per demodulator over USB streaming 27-40 MB/s / 12 B = "
          "2.25-3.33 MSa/s, Ethernet 11.7 MB/s / 12 B = 0.975 MSa/s. The DDC plan's stream formatter tags each packet "
          "with its source (8:1 arbiter); its DAC output stage has 'Source selection, 8 x 16 bit'. Design choices: one "
          "time-shared filter, so L5 at 4.88 MSa/s stops at m = 5 (30 dB/oct) unless a second filter is added; the DAC "
          "carries one selected demodulator."))
E.append(("L5",
          "The plan does not say how the second pair of $X$ and $Y$ is filtered and sent out.",
          "The second pair of $X$ and $Y$ takes the time-constant filter's other 16 updates per sample at $m = 8$ and "
          "leaves as a stream of its own, the two pairs making 39.1 MB/s at 4.88 MSa/s with 16-bit words (Section 6).",
          "Figure 23 caption points to the settled text: 2 x 2 x 8 = 32 updates in 32 clocks; 2 x 19.53 = 39.1 MB/s."))
E.append(("L5",
          "The plan does not say how the time-constant filter and the outputs serve the three signals.",
          "The three pairs of $X$ and $Y$ share the time-constant filter's 32 updates per sample at 4.88 MSa/s, enough "
          "for $m \\le 5$, and leave as three streams, 58.6 MB/s with 16-bit words, which only PCIe and the DDR3 carry "
          "at the full rate (Section 6).",
          "Figure 24 caption points to the settled text: 3 x 2 x 5 = 30 <= 32; 3 x 19.53 = 58.6 MB/s against PCIe's "
          "603 MB/s and the DDR3's 2.5 GB/s."))

# ---------------------------------------------------------------- item 6
E.append(("L6",
          "frequency. Slow references take of the order of 10 to 20 periods.",
          wrap("frequency. Slow references take of the order of 10 to 20 periods. A lock indicator reports lock while "
               "$\\lvert R\\rvert$ from the vectoring CORDIC of Section 3 stays above a host-set level and "
               "$\\lvert n\\Delta\\hat f\\rvert$ of Eq. (9) within a host-set range inside the band, both for a host-set "
               "time."),
          "Lock indicator's input, from lockin_extref_budget.py: 'Lock indicator: |R| and the frequency within range' = "
          "two 32-bit comparators + a 20/20 lump = 84 LUTs, 22 FFs. The band is Section 2's |n Delta f| < 0.4 f_out. "
          "Design choice: host-set level, range and hold time (no default value is given, since the plan has none)."))
E.append(("L6",
          "| Lock indicator | 84 | 22 | 0 | 0 |",
          "| Lock indicator: two 32-bit comparators, on $\\lvert R\\rvert$ and on $\\Delta\\hat f$, and control | 84 | 22 "
          "| 0 | 0 |",
          "Names the item's content as the budget counts it: times(2, comparator(32)) + lump(20, 20) = (64 + 20) LUTs, "
          "(2 + 20) FFs."))
E.append(("L6",
          "and 84 LUTs for a lock indicator, whose input the plan does not state.",
          "and 84 LUTs for a lock indicator, which compares $\\lvert R\\rvert$ and $\\Delta\\hat f$ with host-set limits "
          "(Section 2).",
          "Figure 8 caption points to the settled text."))
E.append(("L6",
          "use, at the working frequency, is the practical form. How stable it stays with temperature is not known. The\n"
          "amplitude needs the range's gain and the front end's response at $f_r$; for ratio measurements (Figure 16), "
          "$Z/\\lvert R\\rvert$\nremoves the reference's amplitude as well.",
          wrap("use, at the working frequency, is the practical form. How stable it stays with temperature is not known. "
               "The host runs the two measurements, with the cables swapped by hand between them, forms the halves of "
               "Eq. (18) and keeps the table in a file on the scope; it writes the entry for the ranges and the frequency "
               "in use into the core's phase-offset register (Section 6), as part of $\\varphi_\\text{off}$, which the "
               "FPGA only adds. The amplitude needs the range's gain and the front end's response at $f_r$; for ratio "
               "measurements (Figure 16), dividing $Z$ by the mean of $\\lvert R\\rvert$ removes the reference's "
               "amplitude as well. The core's 48-bit accumulator sums $\\lvert R\\rvert$ over $2^k$ output samples, with "
               "$k$ set by the host so that the block spans at least the time constant, for example $2^{10}$ samples, "
               "0.21 ms at 4.88 MSa/s, and the mean is then a shift; the host forms its reciprocal and writes it as the "
               "gain, so the normalisation lags by one block. A division by $\\lvert R\\rvert$ at every sample would need "
               "a divider, which Section 6 does not count."),
          "Calibration: the swap is manual, so the host runs it; the core holds no table memory (its only BRAM is the "
          "output FIFO and the low-frequency extension, 1.5 BRAM36), and its 'Stagger correction, phase offset' item "
          "with the 24 host registers takes phi_off. Ratio: the budget item is 'Gain to volts or division by the mean "
          "|R| (time-shared product), mean of |R|' = 2 DSP + 30/30 lump + a 48-bit adder, i.e. a product, not a "
          "divider, and an accumulator for the mean; 2^10 / 4.8828 MSa/s = 0.2097 ms -> 0.21 ms. The text's Z/|R| is "
          "made to match the counted item. Design choices: the table in a file on the scope, the block length 2^k set "
          "by the host to at least the time constant, the reciprocal formed by the host."))
E.append(("L6",
          "The plan does not say where the two halves are computed or where the table is kept.",
          "The host computes the two halves and keeps the table in a file on the scope, and writes the entry in use into "
          "the core's phase-offset register (Section 4).",
          "Figure 15 caption points to the settled text."))
E.append(("L6",
          "the text writes $Z/\\lvert R\\rvert$, the resource item divides by the mean of $\\lvert R\\rvert$, and over how "
          "long the mean is taken is not stated.",
          "the mean is summed over $2^k$ output samples, at least the time constant, so that it is a shift, and the host "
          "writes its reciprocal as the gain, which lags by one block (Section 4).",
          "Figure 16 caption points to the settled text; the text and the resource item now agree."))
E.append(("L6",
          "to 625 MSa/s (OOS `docs/protocols/la.md`; Figure 10), which would leave all four analog channels for signals. "
          "A 1-bit edge,\nhowever, is only placed to within 1.6 ns, 2.9° at 5 MHz, and averaging helps only while the "
          "reference drifts against\nthe sample clock; a reference that is a simple fraction of 625 MHz, such as "
          "5.000 MHz, keeps the same error. It also\nneeds the logic inputs' pins. It is an option for coarse phase, not "
          "a substitute for an analog channel.",
          wrap("to 625 MSa/s (OOS `docs/protocols/la.md`; Figure 10), which would leave all four analog channels for "
               "signals. Each rising edge takes the NCO's phase at its sample, and the unit phasor "
               "$e^{-i\\theta_0(t_e)}$ at the edge's time $t_e$ replaces the reference mixer's output, zero between "
               "edges. The reference's decimator averages these pulses, and Eq. (3) takes their angle less $\\pi/2$, "
               "since the edge marks the phase $-\\pi/2$ of the reference's fundamental written as a cosine; the pulses "
               "carry every harmonic of $f_r$, so the column of Eq. (7) for even harmonics applies. A 1-bit edge, "
               "however, is only placed to within 1.6 ns, 2.9° at 5 MHz, and averaging helps only while the reference "
               "drifts against the sample clock; a reference that is a simple fraction of 625 MHz, such as 5.000 MHz, "
               "keeps the same error. It also needs the logic inputs' pins. It is an option for coarse phase, not a "
               "substitute for an analog channel."),
          "How the edges set the phase. A pulse train at the rising edges t_k, where 2 pi f_r t_k + phi_r = -pi/2, has "
          "the Fourier series f_r sum_m exp(i 2 pi m f_r (t - t_0)); its m = 1 term mixed with exp(-i 2 pi f_0 t) gives "
          "f_r exp(i(2 pi Delta f t + phi_r + pi/2)), so arg R = phi_r + pi/2 and the reference's phase is arg R - pi/2 "
          "(the analog chain gives arg R = phi_r, Eq. 2). The m = 0 term lands at -f_0 and m = 2 at +f_r, both f_r from "
          "zero, hence the even-harmonics column of Eq. (7) (f_r >= 0.6 f_out). Design choice: the edge's phasor in "
          "place of the reference mixer's output, so the decimator, the vectoring CORDIC and Eq. (3) are reused. "
          "Paragraph re-wrapped from this line."))
E.append(("L6",
          "how the edges would set the lock-in's phase is not stated.",
          "each rising edge takes the NCO's phase at its sample, and the reference's decimator averages the unit phasors, "
          "whose angle less $\\pi/2$ is the reference's phase (Section 2).",
          "Figure 10 caption points to the settled text."))
E.append(("L6",
          "  only as streams, since there is one DAC.",
          wrap("only as streams, since there is one DAC. The DDS takes the NCO's 48-bit phase every clock, from the "
               "accumulator at $n f_0$ for $n \\ge 2$, adds a host-set offset that also takes up the output's fixed "
               "delay, and addresses its table. In the PLL mode the loop holds $\\hat\\theta_r$ near zero, so the sine "
               "follows the reference within the loop's bandwidth; in the FLL mode the reference's phase would have to "
               "enter as $n\\hat\\theta_r$, in steps at $f_\\text{out}$ that make spurs.",
               initial_indent="  ", subsequent_indent="  "),
          "The generator's DDS runs one sample per 156.25 MHz clock (main note Section 5.9), so it can take the NCO's "
          "48-bit phase word of each clock directly, as the main note's Section 5.9 shares one phase accumulator between "
          "DDS and demodulator. The offset absorbs the constant delay of DAC and output stage (2 pi n f_r tau). In the "
          "PLL mode the PI path drives theta_r to zero, so the NCO follows the reference within the loop's bandwidth; in "
          "the FLL mode the NCO is only near f_r and the reference's phase would have to be added as n theta_r, updated "
          "at f_out. Design choice: the DDS addressed by the NCO's phase plus a host-set offset."))
E.append(("L6",
          "and how the DDS takes the NCO's phase is not stated.",
          "and the DDS takes the NCO's phase every clock and adds a host-set offset (Section 5).",
          "Figure 20 caption points to the settled text."))
E.append(("L6",
          "constant, fit every path: the MFLI streams 200 kSa/s for all its demodulators together. Streaming $S$ and $R$ "
          "raw\ninstead, for a lock-in computed on the computer (Figure 18), doubles the rate.",
          wrap("constant, fit every path: the MFLI streams 200 kSa/s for all its demodulators together. Streaming $S$ "
               "and $R$ raw instead, for a lock-in computed on the computer (Figure 18), doubles the rate: the two "
               "chains, whose decimators carry the DDC plan's rounding, output FIFO and sample counter (its Section "
               "6.1), become two more packet sources of the stream formatter on the same paths, 39.1 MB/s at 4.88 MSa/s "
               "with 16-bit words, which hold their 68 dB, and Ethernet carries 1.46 MSa/s of them."),
          "Path of raw S and R. The DDC plan's narrowband decimator (its Section 6.1 table, and dhr_budget's items) ends "
          "in 'Rounding, output FIFO of 512 x 64 bit, 48-bit sample counter', and front B's back ends carry the same; "
          "the stream formatter's 8:1 arbiter tags each packet with its source. Rate: two complex streams x (2 + 2) B x "
          "4.8828 MSa/s = 39.06 -> 39.1 MB/s; Ethernet 11.7 MB/s / 8 B = 1.4625 -> 1.46 MSa/s. A 16-bit word holds "
          "98.1 dB (DDC plan Eq. 8) against the 68.2 dB SNR of the 3.9 MHz band (Section 3 table). Design choice: the "
          "decimators' own outputs as packet sources, within L1 as counted."))
E.append(("L6",
          "The plan notes only that this doubles the rate, against 19.5 MB/s for $X$ and $Y$ with 16-bit words at "
          "4.88 MSa/s (Eq. 19, Section 5), and gives it no resource count, design point or path.",
          "The two chains, whose decimators carry their own rounding, output FIFO and sample counter, become two more "
          "packet sources of the stream formatter on the paths of Figure 17, within L1 as counted: twice the rate of $X$ "
          "and $Y$, 39.1 MB/s at 4.88 MSa/s with 16-bit words, which hold their 68 dB, and 1.46 MSa/s over Ethernet "
          "(Section 5).",
          "Figure 18 caption points to the settled text."))

# ---------------------------------------------------------------- apply and check
text = NOTE.read_bytes().decode("utf-8")
assert "\r" not in text, "note is not LF"
orig = text
bad = []
for i, (eid, f, r, why) in enumerate(E):
    n = text.count(f)
    if n != 1:
        bad.append(f"element {i} ({eid}): find occurs {n} times: {f[:70]!r}")
        continue
    text = text.replace(f, r)
if bad:
    print("\n".join(bad))
    sys.exit(1)

# style checks on the replacements
for i, (eid, f, r, why) in enumerate(E):
    for pat in (r"\\\(", r"\\\)", r"\\\[", r"\\\]"):
        if re.search(pat, r):
            print(f"element {i}: forbidden math delimiter {pat}")
    for w in ("earlier", "now", "previously", "corrected", "revised", "I ", " we ", " our ", "my "):
        if re.search(r"\b" + w.strip() + r"\b", r) and w.strip():
            print(f"element {i} ({eid}): word '{w.strip()}' in replacement")
    if r.count("$") % 2:
        print(f"element {i} ({eid}): odd number of $")

old_lines = set(orig.split("\n"))
for k, ln in enumerate(text.split("\n"), 1):
    if ln in old_lines or ln.startswith("*Figure") or ln.startswith("|"):
        continue
    flag = "  <-- over 118" if len(ln) > WIDTH else ""
    print(f"   new line {k:4d} ({len(ln):3d}): {ln[:70]}{flag}")
    # inline math must open and close on the same line
    if ln.count("$") % 2:
        print(f"   ^ odd number of $ on line {k}")
    # a wrapped line must not start like a list item or heading (the bullet of item 1 is meant)
    if re.match(r"^\s*([*+] |\d+[.)] |#)", ln) or (re.match(r"^\s*- ", ln) and "resource figures" not in ln):
        print(f"   ^ line {k} starts like a Markdown list item or heading")
    if ln.rstrip().endswith(("=", "Eq.", "Eqs.")):
        print(f"   ^ line {k} ends in '{ln.rstrip()[-4:]}'")

(SCRATCH / "note_patched.md").write_bytes(text.encode("utf-8"))
diff = difflib.unified_diff(orig.split("\n"), text.split("\n"), "note", "patched", lineterm="", n=0)
(SCRATCH / "note_patched.diff").write_text("\n".join(diff), encoding="utf-8")
print(f"{len(E)} elements applied; note {len(orig.splitlines())} -> {len(text.splitlines())} lines")

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "lockin.json", "w", encoding="utf-8", newline="\n") as fh:
    json.dump([{"id": e, "find": f, "replace": r, "why": w} for e, f, r, w in E], fh, ensure_ascii=False, indent=1)
    fh.write("\n")

# ---------------------------------------------------------------- figure-image changes
FL = "scripts_archive/flow_lockin.py"
BD = "scripts_archive/lockin_extref_block_diagram.py"
FIG = [
    ("lockin_block_diagram", BD, "main",
     '    nco = box(ax, xs[1], yb, w, h, "NCO, 48 bit:\\n$f_0$ and $n f_0$,\\nstarted\\ntogether", c_n)',
     '    nco = box(ax, xs[1], yb, w, h, "NCOs, 48 bit:\\n$f_0$ and $n f_0$,\\nstarted\\ntogether", c_n)',
     "Figure 1: two accumulators, at f0 and n f0, for n >= 2 (Sections 2 and 3), as the flow figures' 'NCOs' blocks "
     "say; one character longer, the box is 1.02 in wide and the widest line measures 0.67 in."),
    ("lockin_acq_fll", FL, "acquisition_tracking",
     '    d.block("lock", 4, 1, "Lock indicator", ["84 LUTs,", "22 flip-flops"], role="own")',
     '    d.block("lock", 4, 1, "Lock indicator", [r"$|R|$ and $\\Delta\\hat f$", "against host-set", "limits"], '
     'role="own")',
     "Figure 8: the block names its inputs, |R| and the offset of Eq. (9), against host-set limits (Section 2). "
     "Measured at Arial 8 pt: widest text 0.78 in of the block's 1.04 in inner width, title plus three lines as in the "
     "'Comparators' block of the same figure."),
    ("lockin_acq_fll", FL, "acquisition_tracking",
     '    d.link("ang", "fll")',
     '    d.link("ang", "fll")\n    d.link("fll", "lock")',
     "Figure 8: the lock indicator had no input arrow. A straight data arrow from the FLL block (offset) to the "
     "adjacent lock block on row 1; it crosses the vertical dashed 'K at the start' line in the column gap, which the "
     "layout check does not flag (it flags overlaps, not crossings), and passes no label."),
    ("lockin_logic", FL, "logic_reference",
     '    d.block("edge", 3, 0, "Edge", ["placed to within", "1.6 ns: 2.9°", "at 5 MHz"], role="problem")',
     '    d.block("edge", 3, 0, "Edge phasor", ["NCO\'s phase at the", "edge, to 1.6 ns:", "2.9° at 5 MHz"], '
     'role="problem")',
     "Figure 10: the edge sets the phase through the NCO's phase at its sample (Section 2). Widest text 0.97 in of "
     "1.04 in."),
    ("lockin_bwl", FL, "limit_20mhz",
     '    d.block("s4", 0, 2, "CH1 to CH4", ["four-channel mode:", "three signals"], role="signal")',
     '    d.block("s4", 0, 2, "CH1 to CH4", ["four-channel mode:", "three signals and", "the reference"], '
     'role="signal")',
     "Figure 12: the reference is one of the four channels behind the limit (Sections 3 and 4). Widest text 0.96 in of "
     "1.33 in; three lines as in the 'Front end' block above it."),
    ("lockin_bwl", FL, "limit_20mhz",
     '    d.block("lim4", 1, 2, "20 MHz limit", ["on: keeps aliasing", "at the ADC out of", "the signal channels"],',
     '    d.block("lim4", 1, 2, "20 MHz limit", ["on all four channels", "below 20 MHz; an", "external filter above"],',
     "Figure 12: the limit on all four channels below about 20 MHz, an external filter above (Section 3). Widest text "
     "0.97 in of 1.33 in."),
    ("lockin_cal", FL, "calibration",
     '    d.block("tab", 4, 0, "Table", [r"$(\\Delta_1 + \\Delta_2)/2$", "for each pair of", "ranges at the",\n'
     '                                   "working frequency"], role="memory", rowspan=2)',
     '    d.block("tab", 4, 0, "Host\'s table", [r"$(\\Delta_1 + \\Delta_2)/2$", "for each pair of", "ranges and the",\n'
     '                                          "working frequency,", "in a file on", "the scope"], role="soft", '
     'rowspan=2)',
     "Figure 15: the host forms the halves and keeps the table in a file on the scope (Section 4); role 'soft' "
     "(software on the scope) in place of 'memory', which swaps one legend entry for another. Seven texts in the "
     "1.72 in tall block; widest 0.92 in of 1.04 in."),
    ("lockin_norm", FL, "ratio_output",
     '    d.block("mean", 2, 1, r"Mean of $|R|$", [], role="own")',
     '    d.block("mean", 2, 1, r"Mean of $|R|$", [r"over $2^k$ output", "samples: a shift"], role="own")',
     "Figure 16: how long the mean is taken (Section 4). Widest text 0.77 in of 1.33 in."),
    ("lockin_plo", FL, "phase_locked_output",
     '    d.block("dds", 1, 2, "Generator\'s DDS", [r"sine at $nf_r$"], role="own")',
     '    d.block("dds", 1, 2, "Generator\'s DDS", ["the NCO\'s phase", "plus an offset:", r"sine at $nf_r$"], '
     'role="own")',
     "Figure 20: how the DDS takes the NCO's phase (Section 5). Title plus three lines in the 0.62 in cell, as the "
     "'Front end' block of Figure 12 at the same cell height; widest 0.88 in of 1.04 in."),
    ("lockin_rawsr", FL, "raw_streams",
     '                verdict="Not budgeted: twice the data rate of $X$ and $Y$", verdict_kind="open")',
     '                verdict="Within L1 as counted: two more packet sources, at twice the data rate of $X$ and $Y$",\n'
     '                verdict_kind="good")',
     "Figure 18: raw S and R use the decimators' own rounding, FIFO and counter and two inputs of the formatter's 8:1 "
     "arbiter, so they cost nothing beyond L1 as counted (Section 5). Badge measures 4.2 in on the 7.16 in canvas."),
]
fig_out = []
for key, script, func, old, new, why in FIG:
    src = (NOTES / script).read_text(encoding="utf-8")
    n = src.count(old)
    if n != 1:
        print(f"figure change {key}: old string occurs {n} times in {script}")
        sys.exit(1)
    fig_out.append({"key": key, "script": script, "function": func, "old": old, "new": new, "why": why})
with open(OUT / "lockin_figures.json", "w", encoding="utf-8", newline="\n") as fh:
    json.dump(fig_out, fh, ensure_ascii=False, indent=1)
    fh.write("\n")

# ---------------------------------------------------------------- script (non-figure) change
NS = "scripts_archive/lockin_extref_numbers.py"
old_ns = ('    tl = lat + 32 / F_CLK\n'
          '    print(f"  PLL loop delay chain + angle {tl * 1e6:.2f} us -> f_c = 1/(8 tau) = {1 / (8 * tl) / 1e3:.1f} '
          'kHz")')
new_ns = ('    tl = 13 / f_out(16) + 0.26e-6 + 32 / F_CLK  # chain and one angle; the output filter is outside the loop\n'
          '    print(f"  PLL loop delay, the chain without the output filter plus one angle: {tl * 1e6:.2f} us -> "\n'
          '          f"f_c = 1/(8 tau) = {1 / (8 * tl) / 1e3:.1f} kHz")')
src = (NOTES / NS).read_text(encoding="utf-8")
assert src.count(old_ns) == 1, "numbers-script old string not unique"
for ln in new_ns.split("\n"):
    assert len(ln) <= 120, f"script line too long: {len(ln)}"
scripts_out = [{"script": NS, "old": old_ns, "new": new_ns,
                "why": "'lat' is the DAC path's latency, 13/f_out + 0.26 µs + 14 ns (DDC plan Eq. 15), so 'lat + 32 "
                       "clocks' put the output filter's 14 ns into the PLL loop: 3.14 µs and 39.8 kHz. The loop is "
                       "13/f_out + 0.26 µs + 32/f_clk = 2.6624 + 0.26 + 0.2048 = 3.1272 µs; the new lines print "
                       "'3.13 us -> f_c = 1/(8 tau) = 40.0 kHz', matching Section 2 and Figure 9. The latency line "
                       "above it (3.55 µs to the DAC) is unchanged."}]
with open(OUT / "lockin_scripts.json", "w", encoding="utf-8", newline="\n") as fh:
    json.dump(scripts_out, fh, ensure_ascii=False, indent=1)
    fh.write("\n")
print("wrote", ", ".join(p.name for p in sorted(OUT.glob("lockin*.json"))))
