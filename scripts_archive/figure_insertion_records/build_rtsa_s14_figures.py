"""Build the insertion record for the flow diagrams of the further designs of RTSA_implementation_plan.md, Section 14
(after the zone trigger, Figure 46), for insert_and_renumber_figures.py. One figure per design, placed after the
paragraph that describes it, or after the next complete paragraph when that one ends in a colon before a table or an
equation; the designs that only the table of lessons describes are cited in its column "Where it lands in this plan"
and placed after the table. Every lesson with a figure cites it there, so the table also serves as an index.

Citations inside paragraphs lengthen a line, so each such paragraph is re-wrapped from the cited line to its end at
118 columns (the block's own width), without breaking an inline math span, a code span, a link or a citation; only
line breaks change apart from the citations. No re-wrapped line may start like a Markdown list, heading, quote or
table row.

Usage: python build_rtsa_s14_figures.py <RTSA_implementation_plan.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
assert "\r\n" not in note, "the RTSA plan is LF"
NB = "⁠"
WIDTH = 118
KEEP = r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)|Figures? @\w+@(?: and @\w+@)?)"
BAD_START = re.compile(r"^(?:[-*+] |#|>|\||\d+\. )")


def wrap(text):
    protected = re.sub(KEEP, lambda m: m.group(0).replace(" ", NB), text)
    lines = [ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=WIDTH, break_on_hyphens=False,
                                                          break_long_words=False)]
    for ln in lines:
        assert len(ln) <= WIDTH, (len(ln), ln)
        assert not BAD_START.match(ln), ln
    return "\n".join(lines)


def paragraph_cite(fragments):
    """fragments: [(find, replace), ...] inside one paragraph. Returns one [old, new] pair: the paragraph's lines from
    the first changed line to its end, before and after, the after part re-wrapped."""
    first = min(note.index(f) for f, _ in fragments)
    start = note.rindex("\n", 0, first) + 1          # start of the first changed line
    end = note.index("\n\n", first)                  # end of the paragraph
    old = note[start:end]
    new = old
    for f, r in fragments:
        assert note.count(f) == 1 and old.count(f) == 1, f[:60]
        new = new.replace(f, r)
    return [old, wrap(" ".join(new.split("\n")))]


def row_cite(find, replace):
    assert note.count(find) == 1, find[:60]
    return [find, replace]


SCRIPT = " Script: `scripts_archive/flow_rtsa.py`."
CAP = {
    "xs": "The X-Series' resolution bandwidth as this plan reads its manual's tables (Section 14), an inference rather "
          "than a statement of the manual: the transform length and the hop stay fixed, the RBW list is a list of "
          "window lengths from 1024 down to 32 samples, and a shorter window is padded with zeros up to the fixed "
          "length, so the display keeps its 821 points at every RBW. With a hop of about 680 samples the product "
          "$T_\\text{100\\,\\%}\\cdot\\text{RBW}$ of Eq. (28) grows as the window shortens, from 3.27 at RBW1 to 43.9 "
          "at RBW6 with the preset Kaiser window, so the fixed-length engine is the limiting block. This plan's "
          "engine lets the hop follow the length (Figure @rl@) and uses the method only for the half window between "
          "its lengths (Figure @hw@).",
    "rl": "The run-time FFT length (Section 14): a radix-2² pipeline built for $N_\\text{max}$ computes "
          "$N_\\text{max}/4^j$ when the samples enter $j$ stage pairs later, because the pairs after the entry point "
          "form an engine of that length, twiddles included; the window table is read at a stride of $4^j$, and OOS "
          "picks the length from the RBW list. The hop follows the length, $H = N/2$, so the product of Eq. (28) "
          "stays at 2.25 for every $N$ with a Hann window. Lengths a factor of 2 apart would need twiddles of their "
          "own, which the plan has not designed. Each entry point takes a 2:1 multiplexer on the 40-bit complex "
          "sample and the window address a multiplexer for its strides: with the half window's gate, 150 LUTs for "
          "one engine with one entry point (F1, F2, P1), 250 for the two entry points of H1 and 300–350 for the two "
          "engines at 125 MHz (F3, H2).",
    "hw": "The half window (Section 14): a Hann window over the first half of the frame, its second half gated to "
          "zeros on the 9-bit coefficient, at the same $N$ and hop, doubles the RBW and gives "
          "$T_\\text{100\\,\\%} = (N - 1)/f_{s,c}$, a product of $1.5 \\times (1 + 1) = 3.0$ in Eq. (28). It fills the "
          "factor-2 gaps between the run-time lengths of Figure @rl@: design point H1, built for $N$ = 8192 at "
          "62.5 MHz span, then offers six RBWs, from 14.3 kHz at 8192 with the full window to 457.8 kHz at 512 with "
          "the half window, with $T_\\text{100\\,\\%}$ from 157.3 to 6.5 µs. Its gate is counted with the entry "
          "points.",
    "pl": "The second persistence law, Eq. (31), on the RK3399 in options F and H (Section 14): a cell hit in display "
          "frame $k$ takes the frame's density $h_k/n_k$ as its colour at full opacity, and a cell not hit keeps its "
          "colour and loses $\\Delta t/\\tau$ of opacity per frame until it is transparent; the colour is drawn by "
          "Eq. (13). The colour tells how often within one frame, the opacity how long ago. It costs as much per "
          "cell and frame as Eq. (12), $3.1\\times10^{7}$ operations a second for a 1024 × 512 map at 60 frames per "
          "second, plus one byte of opacity per cell; in option P the brightness law of Eq. (21) lives in the FPGA "
          "(Section 7).",
    "tc": "The trigger criteria and the duration qualifier of Eq. (32) (Section 14): from the zone trigger's result "
          "$t_s$ of Eq. (30) and its predecessor come the edges Enter and Leave, and with them the X-Series' six "
          "criteria, Inside, Outside, Enter, Leave, Enter→Leave and Leave→Enter; a run counter $q_s$ counts the "
          "spectra since $t$ became true, and the qualifier compares it with $Q_1$ and $Q_2$, $Q = T_q f_{s,c}/H$, "
          "in steps of the hop, 13.1 µs at 62.5 MHz span with $N$ = 2048. The block takes 100 LUTs and 100 "
          "flip-flops with the allowance.",
    "lt": "The level trigger on the I/Q samples (Section 14), the counterpart of the MXR's trigger on the magnitude "
          "of the down-converted signal: $I^2 + Q^2$ from two DSP slices is compared with a threshold at every "
          "sample, 12.8 ns apart at 62.5 MHz span, with a hold-off, and the result starts the I/Q capture, drives "
          "`AUX OUT` or marks the time of an event in a waterfall. It does not select frequencies within the span. "
          "Threshold, comparison, hold-off and selection take 100 LUTs.",
    "ch": "A second input channel (Section 14): it needs its own front end, FFT engines, natural-order buffers and "
          "level stage, 10,550–16,100 LUTs and 13–39 BRAM36, so every design point exceeds the limit; F1, for "
          "example, would need 92 of the 95 BRAM36 (97 %) and 92 % of the LUTs. The plan leaves a second channel to "
          "the MHO900 (Section 12).",
    "ms": "Mode separation in OOS (Section 14, lessons 1 and 2): each mode keeps its own settings and gets them back "
          "on return, only the current mode's controls are shown, and the analyser's frequency axis, labels and "
          "masks are kept in frequency and level, never passed through the scope's time base. The MXR's release "
          "notes show defects of both kinds, which the plan reads as one mode's state showing through in the "
          "other, an inference from the fixes. Default Setup, screenshots and remote commands are to work in both "
          "modes, and Step 5's round trip checks that the analyser's settings come back.",
    "ro": "The readout of the real-time guarantee (Section 14, lesson 3): OOS shows the RBW and $T_\\text{100\\,\\%}$ "
          "of Eq. (4), worked out from the span, length and window, and the number of lost spectra, counted from "
          "the spectrum numbers of Step 2, and shows a warning in place of the POI when the numbers show a gap, as "
          "the X-Series shows its minimum duration for 100 % POI and reads \"N/A\" in its stepped mode. Host only.",
    "sc": "The settings counter (Section 14, lesson 5): every change of centre, span, $N$, window or input range "
          "advances a counter that the stream formatter writes into every header, and the host drops the spectra "
          "that carry an old count. The calibration, the droop table of Section 3, is recomputed for the new "
          "settings; the figure draws OOS writing the table, which the plan does not state. 50 LUTs.",
    "me": "Mask editing in OOS (Section 14, lesson 8): a mask is built from the trace shown and edited by dragging "
          "points, kept relative to the centre frequency and to the top of the level range, $L_\\text{top}$ of "
          "Eq. (6), saved and loaded by name, and written as bin indices and level codes to the mask trigger or, as "
          "zones drawn on the density display, to the zone trigger of Eq. (30) (Figure 46). Its dialogs have to fit "
          "the 1024 × 600 touch screen. Host only.",
    "wf": "A waterfall of the traces (Section 14, lesson 9), proposed as an addition to the targets of Section 1 and "
          "not yet decided: trace lines are kept in a history on the host, 10–20 MB for 10,000 lines of 512–1024 "
          "columns, shown as a waterfall under the spectrum, and any line, chosen by number or start time, is "
          "brought into the spectrum window with its markers, as the X-Series' Display Trace does. Option P can use "
          "fosphor's `f15_wf_agg.v` (Section 7).",
    "sv": "Saving results (Section 14, lesson 10), proposed as an addition to the targets of Section 1 and not yet "
          "decided: the density map, the traces, the waterfall and the I/Q record are saved with the centre, span, "
          "RBW, $N$, window and level scale, and with the frequency that the NCO's phase increment $k$ of $B$ bits "
          "gives, $k f_s/2^B$, not the one asked for. Host only.",
}
IMG = {"xs": "rt_xs_rbw", "rl": "rt_runlen", "hw": "rt_halfwin", "pl": "rt_persist2", "tc": "rt_trigcrit",
       "lt": "rt_leveltrig", "ch": "rt_ch2", "ms": "rt_modes", "ro": "rt_readout", "sc": "rt_settings",
       "me": "rt_maskedit", "wf": "rt_wf", "sv": "rt_save"}

# citations in the paragraphs that describe the designs
c_xs = paragraph_cite([("its list of RBWs is a list of window lengths.",
                        "its list of RBWs is a list of window lengths (Figure @xs@).")])
c_rlhw = paragraph_cite([("and the window table is read at a stride of $4^j$.",
                          "and the window table is read at a stride of $4^j$ (Figure @rl@)."),
                         ("a product of $1.5 \\times (1 + 1) = 3.0$.",
                          "a product of $1.5 \\times (1 + 1) = 3.0$ (Figure @hw@).")])
c_pl = paragraph_cite([("the intensity how long ago.", "the intensity how long ago (Figure @pl@).")])
c_tc = paragraph_cite([("$t_s$ and its predecessor:", "$t_s$ and its predecessor (Figure @tc@):")])
c_lt = paragraph_cite([("$I^2 + Q^2$ against a threshold.", "$I^2 + Q^2$ against a threshold (Figure @lt@).")])
c_ch = paragraph_cite([("natural-order buffers and level stage:", "natural-order buffers and level stage (Figure @ch@):")])

# citations in the table of lessons, column "Where it lands in this plan"
rows = [
    row_cite("| Step 5: the round trip also checks that the analyser's settings come back |",
             "| Step 5: the round trip also checks that the analyser's settings come back (Figure @ms@) |"),
    row_cite("| MXR notes pp. 10, 20, 34, 38 | Step 5 |", "| MXR notes pp. 10, 20, 34, 38 | Step 5 (Figure @ms@) |"),
    row_cite("| the spectrum numbers of Step 2; the host |", "| the spectrum numbers of Step 2; the host (Figure @ro@) |"),
    row_cite("| the run-time length and the half window (above) |",
             "| the run-time length and the half window (above; Figures @rl@ and @hw@) |"),
    row_cite("| the droop table of Section 3; the stream formatter |",
             "| the droop table of Section 3; the stream formatter (Figure @sc@) |"),
    row_cite("| Section 4, options F and H |", "| Section 4, options F and H (Figure @pl@) |"),
    row_cite("| X-Series pp. 1007–1018; MXR notes p. 28 | Step 4 |",
             "| X-Series pp. 1007–1018; MXR notes p. 28 | Step 4 (Figures @tc@ and @lt@) |"),
    row_cite("| X-Series pp. 1047–1055; MXR notes pp. 22, 24 | Steps 4 and 5 |",
             "| X-Series pp. 1047–1055; MXR notes pp. 22, 24 | Steps 4 and 5 (Figure @me@) |"),
    row_cite("| the host; option P can use fosphor's `f15_wf_agg.v` (Section 7) |",
             "| the host; option P can use fosphor's `f15_wf_agg.v` (Section 7; Figure @wf@) |"),
    row_cite("| the host; Step 4 |", "| the host; Step 4 (Figure @sv@) |"),
    row_cite("| MXR data sheet 7120-1115, p. 6 | none |", "| MXR data sheet 7120-1115, p. 6 | none (Figure @ch@) |"),
]

PLACE = {  # anchor of the paragraph (or table) after which each figure goes
    "xs": "This reading is an inference from the manual's tables and its two minimum durations:",
    "rl": "The shorter lengths raise the number of spectra a second", "hw": "The shorter lengths raise the number of spectra a second",
    "pl": "It runs on the RK3399 in options F and H; in option P",
    "tc": "where $q_s$ counts the spectra since $t$ last became true.",
    "lt": "drive `AUX OUT`, or mark the time of an event in a waterfall.",
    "ch": "(97 %) and 92 % of the LUTs.",
    "ms": "| 12 | A gated FFT of a chosen part", "ro": "| 12 | A gated FFT of a chosen part",
    "sc": "| 12 | A gated FFT of a chosen part", "me": "| 12 | A gated FFT of a chosen part",
    "wf": "| 12 | A gated FFT of a chosen part", "sv": "| 12 | A gated FFT of a chosen part",
}
for a in set(PLACE.values()):
    assert note.count(a) == 1, a

CITES = {"xs": [c_xs], "rl": [c_rlhw], "pl": [c_pl], "tc": [c_tc], "lt": [c_lt], "ch": [c_ch], "ms": rows}
ins = []
for key in ("xs", "rl", "hw", "pl", "tc", "lt", "ch", "ms", "ro", "sc", "me", "wf", "sv"):
    ins.append({"anchor": PLACE[key], "key": key, "image": f"figures/flow/{IMG[key]}.png",
                "caption": CAP[key] + SCRIPT, "cite": CITES.get(key, [])})
Path(sys.argv[2]).write_text(json.dumps(ins, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(ins), "figures")
for c in (c_xs, c_rlhw, c_pl, c_tc, c_lt, c_ch):
    print("----\n" + c[1])
