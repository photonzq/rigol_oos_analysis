"""Build the find/replace list for RTSA_implementation_plan.md, apply it in order to a copy of the note (never to the
note itself), check that each find occurs exactly once when it is applied, and write the JSON list.

Entries: (id, find, new_text, mode, cont_prefix, why). mode "wrap": new_text is one unwrapped paragraph piece that
replaces `find` and is hard-wrapped at 118 characters, continuing the line on which the find starts; mode "raw":
new_text replaces `find` as it is (table rows, one-line captions)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wraptool import check_starts, wrap  # noqa: E402

NOTE = Path(r"<notes folder>/RTSA_implementation_plan.md")
OUT_DIR = Path(r"<work folder>/"
               r"scratchpad/fixjson")
WORK = Path(__file__).resolve().parent

E = []


def add(id_, find, new, mode, cont, why):
    E.append((id_, find, new, mode, cont, why))


# ---------------------------------------------------------------- item 2, Section 2
add("R2",
    "A five-stage CIC filter, built polyphase so that it takes 8 samples per\n"
    "clock, decimates by 8 (by 4 for $R_\\text{tot} = 8$). A 48-tap FIR decimates by 2 and flattens the passband; "
    "Section 3\n"
    "shows that the flattening can move after the FFT, which turns the FIR into a cheaper half-band filter.",
    "A five-stage, i.e. fifth-order, CIC filter decimates by 8 (by 4 for $R_\\text{tot} = 8$). It is built polyphase "
    "so that it takes 8 samples per clock, as three binomial stages $(1 + z^{-1})^5$ that each decimate by 2, or two "
    "of them for $R_\\text{tot} = 8$; their cascade has the response of the five-stage CIC. A 48-tap FIR decimates by "
    "2 and flattens the passband; Section 3 shows that the flattening can move after the FFT, which turns the FIR "
    "into a cheaper half-band filter.",
    "wrap", "",
    "Section 2's \"five-stage CIC ... by 4\" and Section 13's \"CIC by 4 in two binomial stages, 84 adders\" are the "
    "same filter, but the two texts did not say so. Two binomial stages (1 + z^-1)^5, each followed by a decimation "
    "by 2, equal by the noble identity (1 + z^-1)^5 (1 + z^-2)^5 = [(1 - z^-4)/(1 - z^-1)]^5 followed by a "
    "decimation by 4, i.e. the five-stage (fifth-order) CIC by 4; three stages give [(1 - z^-8)/(1 - z^-1)]^5, the "
    "CIC by 8. The counts agree: the companion note's Eq. (30), n_add = 2a(P - 1) with a = 7 additions per output, "
    "gives 2 x 7 x (4 + 2) = 84 adders for two stages and 2 x 7 x (4 + 2 + 1) = 98 for three, as dhr_budget.py "
    "(\"Three binomial (1 + z^-1)^5 stages with / 2 each: 49 adds of 24 bit, I and Q\"), dhr_merge_options.py "
    "(\"polyphase CIC of 4, 84 adds\") and rtsa_budget.py's comments (\"CIC by 4 in two binomial stages\") count it. "
    "The new sentence names the order and the binomial build together, in the companion note's own wording (\"A "
    "five-stage CIC of P samples, built polyphase as three stages of (1 + z^{-1})^5, each followed by a decimation "
    "by 2\"). \"Five-stage\" is kept because the next bullet (\"There five stages attenuate by ...^5\") and Section 3 "
    "(\"Five CIC stages fall by\") use it in the same sense. No number changes; the lines are re-wrapped.")

# ---------------------------------------------------------------- item 3, Section 3 map bullet
add("R3",
    "  plus two DSP slices. The H points carry a stream formatter (500 LUTs, 2 BRAM36) instead.",
    "plus three DSP slices, for rise, decay and the average trace it takes from fosphor (Section 7). The H points "
    "carry a stream formatter (500 LUTs, 2 BRAM36) instead.",
    "wrap_indent", "  ",
    "Checking P1's DSP total with |X|^2 computed once, in the FFT engine (see the Section 7 entries), shows one "
    "slice missing. Section 7 takes fosphor's `f15_avg.v` and `f15_maxhold.v` \"as it is\" as option P's average and "
    "max-hold traces (and Figure 28's script draws \"Traces: f15_avg.v and f15_maxhold.v\"), and f15_avg.v "
    "instantiates one DSP48E1 (\"Main DSP Instance\", f15_avg.v in sources/code/uhd_fosphor_fpga_d1be6349.zip; "
    "f15_maxhold.v has none), while rtsa_budget.py gives the traces no DSP (TRACE_LUT_FF = (600, 800, 0)) and "
    "MAP_ENGINE_P only the two slices of rise and decay. So P1 = 40 (front end) + 19 (FFT engine at N = 2048, "
    "3 x (ceil(log4 2048) - 1) + 4 = 3 x 5 + 4) + 1 (levels) + 2 (rise, decay) + 1 (average) = 63. The matching "
    "script change (MAP_ENGINE_P DSP 2 -> 3) is in rtsa_scripts.json.")

add("R3",
    "| P1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 31,968 (69 %) | 39,553 (43 %) | 62 (39 %) | 79 (83 %) | tight |",
    "| P1: 62.5 MHz, $N$ = 2048, map 512 × 256 | 31,968 (69 %) | 39,553 (43 %) | 63 (39 %) | 79 (83 %) | tight |",
    "raw", "",
    "P1's DSP total with fosphor's average trace counted: 40 + 19 + 1 + 2 + 1 = 63, i.e. 63/160 = 39.4 %, still "
    "\"39 %\". rtsa_budget.py with MAP_ENGINE_P = (1500, 2000, 3, 1) gives 63 (checked by importing the module and "
    "calling design() with the constant changed in memory, no plotting). LUTs, flip-flops, block RAM and the verdict "
    "are unchanged.")

add("R3",
    "so P1 is F1 plus the two DSP slices of its\n  rise and decay units (Section 7).",
    "so P1 is F1 plus three DSP slices, for its rise and decay units and for the average trace of fosphor's "
    "`f15_avg.v` (Section 7).",
    "wrap", "  ",
    "Follows from the P1 count above: F1 has 60 DSP48E1, P1 63, the difference being rise, decay (f15_rise_decay.v, "
    "one DSP48E1 each) and the average (f15_avg.v, one DSP48E1).")

# ---------------------------------------------------------------- item 1, Section 3
add("R1",
    "so the buffer above holds 40-bit instead of 16-bit words: about 3\n"
    "  instead of 2 BRAM36 at $N$ = 2048, and 9 instead of 7 at 8192 (Figure 10).",
    "so the buffer above holds 40-bit instead of 16-bit words. That buffer alone takes $\\lceil 40N/36{,}864 \\rceil$ "
    "= 3 BRAM36 at $N$ = 2048 and 9 at 8192. The 16-bit buffer and the window table that it replaces take 2 and 7 "
    "together (1 + 1 and 4 + 3, the table with the quarter for packing of Eq. 7), so the variant costs one BRAM36 "
    "more per engine at 2048 and two more at 8192 (Figure 10).",
    "wrap", "  ",
    "rtsa_frontend_merge.py (run without plotting) prints \"N 2048: window table and level buffer about 2 BRAM36 -> "
    "complex buffer 3 BRAM36\" and \"N 8192: window table and level buffer about 7 BRAM36 -> complex buffer 9 "
    "BRAM36\". Its code: before = ceil(9N x 1.25 / 36,864) + ceil(16N / 36,864) = 1 + 1 = 2 at N = 2048 (0.625 and "
    "0.889 rounded up) and 3 + 4 = 7 at 8192 (2.5 and 3.56); after = ceil(40N / 36,864) = ceil(2.22) = 3 and "
    "ceil(8.89) = 9. So the old sentence compared the 40-bit buffer alone with the 16-bit buffer plus the window "
    "table it saves, as the item suspected; the variant's net cost is +1 BRAM36 per engine at 2048 and +2 at 8192. "
    "The 1 and 4 of the 16-bit buffer are Section 3's own ceil(16N/36,864); the window table's 1 and 3 are printed "
    "after the small print change in rtsa_scripts.json. \"(Figure 10)\" stays at the end. No number in the plan "
    "changes.")

add("R1",
    "so the buffer holds 40-bit instead of 16-bit words, about 3 instead of 2 BRAM36 at $N$ = 2048 and 9 instead of 7 "
    "at 8192.",
    "so the buffer holds 40-bit instead of 16-bit words: 3 BRAM36 at $N$ = 2048 and 9 at 8192, against 2 and 7 for "
    "the 16-bit buffer and the window table together, one BRAM36 more per engine at 2048 and two more at 8192.",
    "raw", "",
    "Figure 10's caption repeated the old comparison; it now says which totals are compared, with the same "
    "numbers as the text (rtsa_frontend_merge.py: 2 -> 3 at N = 2048, 7 -> 9 at 8192). The image's verdict line is "
    "changed to match in rtsa_figures.json.")

# ---------------------------------------------------------------- item 3, Section 3 merge table
add("R3",
    "| P1 | 69 % / 39 % / 83 %, tight | 70 % / 31 % / 83 %, tight | 62 % / 62 % / 83 %, tight |",
    "| P1 | 69 % / 39 % / 83 %, tight | 70 % / 32 % / 83 %, tight | 62 % / 62 % / 83 %, tight |",
    "raw", "",
    "With fosphor's average counted, rtsa_frontend_merge.py gives P1 63 DSP (39.4 %, \"39 %\") as counted, 51 "
    "(31.9 %, \"32 %\") with the half-band, and 100 (62.5 %, printed \"62 %\" because Python rounds half to even) "
    "with the CIC adders in DSP slices; checked by running its main() with MAP_ENGINE_P changed in memory. Only the "
    "half-band cell changes. \"The price is 61-76 % of the DSP slices\" and Figure 11's caption still hold.")

# ---------------------------------------------------------------- item 6, Section 5
add("R6",
    "If the PCIe link must carry I/Q at the same time, the map can be read\n"
    "only at the display rate. Each 9-bit cell then holds an approximate counter of the Morris kind: it is "
    "incremented with\n"
    "probability $2^{-v/a}$ (a pseudo-random number compared with a table), and stands for\n"
    "$\\hat n = (2^{v/a} - 1)/(2^{1/a} - 1)$ hits. Its relative error and range are",
    "Where the read-and-clear stream of Eq. (15) comes close to the link budget, as at 125 MHz and $N$ = 1024, where "
    "it needs 294 MB/s of the 300 MB/s budget (Section 8), the map can instead be read only at the display rate. "
    "Each 9-bit cell then holds an approximate counter of the Morris kind: it is incremented with probability "
    "$2^{-v/a}$ (a pseudo-random number compared with a table), and stands for $\\hat n = (2^{v/a} - 1)/(2^{1/a} - 1)$ "
    "hits. Its relative error and range are",
    "wrap", "",
    "The plan's I/Q capture writes into the FPGA-side DDR3 (Step 4, Figure 42; Figure 2's \"I/Q ring buffer in DDR3 "
    "(optional)\") and never streams I/Q over the link; a live stream would need 4 B x 78.125 MSa/s = 312.5 MB/s at "
    "R_tot = 16 (625 MB/s at 8), above the 300 MB/s planning budget of Section 8 on its own, so the old premise was "
    "a case the plan does not have. The case it has is in Section 8's option-F table: 125 MHz, N = 1024, 640 x 192, "
    "read and clear at S/255 = 1197 Hz, 2 B x 640 x 192 x 1197 Hz = 294 MB/s (rtsa_budget.py prints \"PCIe 294 "
    "MB/s\"), which Section 8 calls \"close to the 300 MB/s link budget at 125 MHz\". The premise now names that "
    "case. The following two lines are only re-wrapped.")

add("R6",
    "enough for the $76{,}294/30 = 2{,}543$ spectra of one\n"
    "frame at 30 frames per second. The cell value is already a logarithm, so it maps to colour almost directly, and "
    "an\n"
    "exponential decay becomes a subtraction of $a\\log_2(e)\\,\\Delta t/\\tau$ per frame. The price is that runs "
    "must be\n"
    "written cell by cell (Eq. 9), so the map stays at one hit per column, without vertical connection.",
    "enough for the $305{,}176/30 = 10{,}173$ spectra of one frame at 30 frames per second in that case. The cell "
    "value is already a logarithm, so it maps to colour almost directly, and an exponential decay becomes a "
    "subtraction of $a\\log_2(e)\\,\\Delta t/\\tau$ per frame. The price is that runs must be written cell by cell "
    "(Eq. 9), so the map stays at one hit per column, without vertical connection.",
    "wrap", "",
    "The example moves to the premise's case: S = 2 f_sc/N = 2 x 156.25 MSa/s / 1024 = 305,176 spectra/s (Section "
    "8's table), 305,176/30 = 10,172.5, i.e. 10,173 spectra per frame at 30 frames/s, still below the 23,000-hit "
    "range of Eq. (17) for a = 64 and v_max = 511 ((2^(511/64) - 1)/(2^(1/64) - 1) = 23,164). The 2,543 of N = 2048 "
    "(76,294/30) belonged to F1/F2, whose read-and-clear stream is only 59-78 MB/s, and is no longer quoted; the "
    "print change in rtsa_scripts.json makes rtsa_budget.py print 10,173 instead. The rest is re-wrapped.")

add("R6",
    "for when the PCIe link must carry I/Q at the same time and the map can be read only at the display rate:",
    "for when the read-and-clear stream of Eq. (15) comes close to the link budget, as at 125 MHz and $N$ = 1024, "
    "where it needs 294 MB/s of the 300 MB/s budget (Section 8), and the map is read only at the display rate "
    "instead:",
    "raw", "",
    "Figure 23's caption repeated the old premise; it now names the same case as the text. The image's DMA block "
    "(\"shared with the I/Q\") is changed in rtsa_figures.json.")

add("R6",
    "enough for the 2,543 spectra of one frame at 30 frames per second,",
    "enough for the 10,173 spectra of one frame at 30 frames per second in that case,",
    "raw", "",
    "Same example as the text: 305,176/30 = 10,173 spectra per frame at 125 MHz and N = 1024.")

# ---------------------------------------------------------------- item 7, Section 7
add("R7",
    "Writing every\n"
    "bin as its own point, as fosphor does with one column per bin, raises the hits to $0.8NS$ per second (Figure "
    "27). The decay scan\n"
    "is also the readout, so there is no read-and-clear and no cell can overflow, and the host only draws the 8-bit "
    "map. The\n"
    "cells are those of option F, so Eq. (8) and the largest maps of Section 8 hold unchanged; for those shapes, "
    "with\n"
    "$m = 1$, $\\tau_d$ = 1 s and 30 frames per second:",
    "Writing every bin of the span as its own point, as fosphor does with one column per bin, raises the hits to "
    "$0.8NS$ per second (Figure 27). The decay scan is also the readout, so there is no read-and-clear and no cell "
    "can overflow, and the host only draws the 8-bit map. The cells are those of option F, so Eq. (8) and the "
    "largest maps of Section 8 hold unchanged; for those shapes, with $m = 1$, $\\tau_d$ = 1 s and 30 frames per "
    "second:",
    "wrap", "",
    "The table's \"every bin\" load counts only the bins of the span: rtsa_budget.py phosphor() has rho_bins = "
    "(0.8 n s + c s / m) / F_CLK, i.e. 0.8N hits per spectrum, while fosphor writes all N bins (Section 7: \"writes "
    "one point per FFT bin\", 1024 columns at N = 1024). \"of the span\" says which bins the plan's variant draws. "
    "The rest of the paragraph is only re-wrapped; one of its lines was 131 characters long.")

add("R7",
    "*Figure 27. One point per bin, so that the columns are the bins, as gr-fosphor and fosphor's FPGA core write "
    "their maps (Section 7).",
    "*Figure 27. One point per bin of the span, so that the columns are its $0.8N$ bins; gr-fosphor and fosphor's "
    "FPGA core write their maps by the same rule from all $N$ bins (Section 7).",
    "raw", "",
    "The caption gave the hits as 0.8NS, i.e. for the span's bins only, but said the columns are \"the bins\" as in "
    "fosphor, whose maps take all N (gr-fosphor: an FFT of 1024 points and 1024 columns, Section 7). The image "
    "already shows \"0.8N bins in the span\" and needs no change.")

# ---------------------------------------------------------------- item 3, Section 7
add("R3",
    "| the method of Eq. (6); widen the input (below) |",
    "| its normaliser and table, the method of Eq. (6); $\\lvert X\\rvert^2$ comes from the FFT engine (below) |",
    "raw", "",
    "Decision for item 3: option P computes |X|^2 once, in the FFT engine, as every other part of the plan already "
    "has it: rtsa_budget.py fft_engine() (dsp = 3(ceil(log4 N) - 1) + 4, \"One pipelined radix-2^2 engine with "
    "window and |X|^2\"), Section 3 (\"An FFT engine (pipelined radix-2², window, |X|^2)\"), Figure 2's caption and "
    "rtsa_block_diagram.py (\"Hann window, FFT of length N, |X|^2\"), Figure 28's script (FFT engine \"window, FFT, "
    "|X|^2\"; levels \"leading zeros and a log2 table, as in f15_logpwr.v\") and Section 13's DSP count and "
    "cross-check. Only this row, the bullet below and Figure 30 kept f15_logpwr.v's own two squares (its two "
    "DSP48E1, dsp_real_sq_I and dsp_imag_sq_I). This choice changes no budget figure; computing |X|^2 in "
    "f15_logpwr.v instead would take the squares out of option P's FFT engine and add f15_logpwr.v's, against "
    "Figure 2 and Section 13. From f15_logpwr.v option P keeps the leading-zero normaliser with random fill and the "
    "2048-entry table in one RAMB36E1, which is the method of Eq. (6).")

add("R3",
    "At 20 bits it is 17, 12 and 6 LSB. The squares then need about two\n"
    "  more DSPs and the normaliser one more stage; the table stays (Figure 30).",
    "At 20 bits it is 17, 12 and 6 LSB. Option P takes $|X|^2$ from the FFT engine, which computes it for every "
    "option (Section 3), and uses only the normaliser and the table of `f15_logpwr.v`; the normaliser needs one more "
    "stage for the wider power, and the table stays (Figure 30). Section 3 counts one DSP48E1 per square, as for "
    "outputs of up to 18 bits; squares of 20-bit outputs take two each, two more per engine (Section 11).",
    "wrap", "  ",
    "With |X|^2 in the FFT engine, the old \"the squares then need about two more DSPs\" applies to the engine's "
    "squares. A DSP48E1 multiplies 25 x 18 bits; f15_logpwr.v already fills the 18-bit B port with the 16 data bits "
    "and two random ones (.B({in_real_0, rng_lsb[5:4]})), so one slice per square holds for values of up to 18 bits, "
    "and a 20-bit square needs two (the \"about two more\" of the old text), i.e. four for |X|^2 instead of the two "
    "in fft_engine()'s \"+ 4\" for window and |X|^2. The plan does not fix the FFT's output width (its delay lines "
    "are 2 x 20 bits, Section 3), so the cost is stated and the width goes to Section 11 instead of a new budget: "
    "re-running design() and the merge points with two more DSP per engine changes no verdict (largest: F3 and H2 "
    "with the CIC adders in DSP, 121 -> 125, 78 %). \"One more stage\" holds for either width: fosphor's normaliser "
    "takes 32 bits (pwr_4 = dsp_pout_4[35:4]) in five stages of 16/8/4/2/1, and 18- or 20-bit squares sum to 36 or "
    "40 bits, which need a sixth.")

# ---------------------------------------------------------------- item 9, Section 7
add("R9",
    "- *Bins in natural order,* as Section 3 now budgets.",
    "- *Bins in natural order,* from the buffer that Section 3 budgets for each engine.",
    "raw", "",
    "\"now budgets\" reads as revision history. Section 3 gives each engine one natural-order buffer (\"Each engine "
    "therefore gets a buffer of N levels of 16 bits after the level stage\"), and the bullet now says that.")

# ---------------------------------------------------------------- item 3, Figure 30
add("R3",
    "*Figure 30. Fosphor's log-power stage as it is (upper row) and widened (lower row):",
    "*Figure 30. Fosphor's log-power stage as it is (upper row) and as option P uses it (lower row):",
    "raw", "",
    "The lower row of Figure 30 showed f15_logpwr.v's own squares widened; with |X|^2 from the FFT engine it shows "
    "the stage as option P uses it (image change in rtsa_figures.json).")

add("R3",
    "At 20 bits it is 17, 12 and 6 LSB; the squares then need about two more DSP slices and the normaliser one more "
    "stage, while the table of 2048 entries in one BRAM36 stays (Section 7).",
    "At 20 bits it is 17, 12 and 6 LSB. Option P takes $|X|^2$ from the FFT engine, which computes it for every "
    "option, and of `f15_logpwr.v` keeps only the normaliser, with one more stage, and the table of 2048 entries in "
    "one BRAM36 (Section 7); squares of 20-bit values take two DSP slices each, two more per engine than Section 3 "
    "counts, and the width is an open question (Section 11).",
    "raw", "",
    "Same content as the rewritten Section 7 bullet: |X|^2 once, in the FFT engine; the normaliser's extra stage "
    "and the unchanged table; the cost of 20-bit squares and the pointer to Section 11.")

# ---------------------------------------------------------------- item 7, Section 7 setups
add("R7",
    "**Setups that need the fewest changes,** counted with this plan's rules. fosphor's own log table and lines take "
    "about\nthe 3 BRAM36 that the levels, traces and engine get here:",
    "**Setups that need the fewest changes,** counted with this plan's rules. fosphor's own log table and lines take "
    "about the 3 BRAM36 that the levels, traces and engine get here. The setups keep fosphor's column for every FFT "
    "bin, $C = N$, beyond the $C \\le 0.8N$ of Eq. (23), so the outer tenth of the columns at each edge shows bins "
    "outside the span, in the decimation filter's transition band:",
    "wrap", "",
    "The setups (rtsa_budget.py main(): 1024 x 64 and 1024 x 128 at N = 1024, 2048 x 64 at N = 2048) are fosphor as "
    "it runs, one column per FFT bin (Section 7: the core \"counts 1024 columns\" and \"writes one point per FFT "
    "bin\"), so C = N against Eq. (23)'s C <= 0.8N. The span is 0.8 f_sc wide and centred (Eq. 1), so 0.8N bins lie "
    "in it (int(0.8N) = 819 of 1024, 1638 of 2048) and 0.1N at each edge lie outside, 205 and 410 columns in all, "
    "in the transition band that Section 2's factor 0.8 leaves room for. The setups stay as fosphor runs them; the "
    "sentence says what their extra columns show. No new number in the text (\"tenth\" = 0.1N).")

# ---------------------------------------------------------------- item 4, Section 7
add("R4",
    "spans from min/max pairs (`compress::deposit_pairs`). The palettes of gr-ettus are GPL-3.0 tables; the "
    "cubehelix\n"
    "scheme it also offers is a published formula (`https://www.mrao.cam.ac.uk/~dag/CUBEHELIX/`) and can be computed"
    "\nafresh.",
    "spans from min/max pairs (`compress::deposit_pairs`). Option H would take over their code but not their cores: "
    "Eq. (19) budgets its updates on A72 cores, while OOS runs these workers on the four A53 cores and keeps both "
    "A72 cores for its frame loop, GPU helper and acquisition thread (`ui/system/src/placement.rs`). The palettes of "
    "gr-ettus are GPL-3.0 tables; the cubehelix scheme it also offers is a published formula "
    "(`https://www.mrao.cam.ac.uk/~dag/CUBEHELIX/`) and can be computed afresh.",
    "wrap", "",
    "OOS at 2ef7ea13 (sources/code/oos_dekajoule_2ef7ea13.zip): ui/src/drawpipe.rs hands frames \"to the deposit "
    "workers, one per little core\" and each worker calls placement::to_little_cores(), i.e. the four A53 of the "
    "RK3399; ui/system/src/placement.rs: \"the frame loop, the GPU helper and the acquisition thread share both A72 "
    "of the RK3399 (pin_to_big_cores)\"; ui/src/main.rs: \"the frame loop and the acquisition thread ... keep the "
    "two A72 for themselves\". The plan budgets option H's updates on an A72 core everywhere (Eq. 19, Section 6's "
    "\"a quarter of the A72 cluster's 1 MiB L2 cache\", Figure 35's axis, M3, Step 0, Figure 37). The smallest "
    "consistent statement keeps that budget and says that option H reuses the deposit code but runs it on A72 "
    "cores, so M3 needs no change. The other way, reusing the workers on the A53 cores as they are, would need r_s "
    "measured on an A53 and Section 6's cache figure changed (OOS's docs/fork/perf-plan.md gives the A53 cluster "
    "512 kB of L2); it is not taken. The paragraph's tail is re-wrapped.")

add("R4",
    "gives no verdict, does not say outright that the maps `oos-gpu` colours are these phosphor maps, and budgets "
    "the host's updates on A72 cores (Eq. 19).",
    "gives no verdict and does not say outright that the maps `oos-gpu` colours are these phosphor maps; option H "
    "would take over the workers' code but run it on A72 cores, where Eq. (19) budgets its updates (Section 7).",
    "raw", "",
    "Figure 31's caption pointed at the A53/A72 mismatch; it now states the resolution of the text. The image shows "
    "OOS as it is (workers on the A53 cores) and stays.")

# ---------------------------------------------------------------- item 8, Section 8
add("R8",
    "At 125 MHz with I/Q capture the image needs 91–95 % of the LUTs before any map, so that case is out at every "
    "$N$.",
    "At 125 MHz with I/Q capture the image needs 91–95 % of the LUTs before any map with the counted front end, and "
    "as much with the half-band, so that case is out at every $N$; with the CIC adders in DSP slices as well it "
    "still needs 86 % at $N$ = 2048, over the limit (Section 3).",
    "wrap", "",
    "Section 8 quoted only the counted front end. rtsa_budget.py limits_fpga() prints \"LUT % without map\" 91, 92, "
    "93, 95 for R_tot = 8 with I/Q at N = 1024-8192 (other_lut: 90.7, 92.0, 93.3, 94.5 %); with the half-band the "
    "same function gives 91.1-95.0 %, so \"91-95 %\" holds for both. For the CIC adders in DSP slices the figure is "
    "taken from rtsa_frontend_merge.py's row \"F, 125 MHz, N 2048, 384 x 192, I/Q capture\": 39,632 LUTs, 86 %, "
    "over the limit, matching Section 3's \"option F there stays out\". No new count enters the text.")

add("R8",
    "missing because it exceeds 85 % of the LUTs. Script: `scripts_archive/rtsa_budget.py`.*",
    "missing because it exceeds 85 % of the LUTs with the counted front end (Section 3). Script: "
    "`scripts_archive/rtsa_budget.py`.*",
    "wrap", "",
    "Figure 34 is drawn by rtsa_budget.py with FRONT_END = the counted front end (4,300 LUTs at R_tot = 8). The "
    "caption's \"exceeds 85 % of the LUTs\" holds for that front end and the half-band, not for every front-end "
    "variant of Section 3, so it names the one the figure uses. The image's own note (\"125 MHz with I/Q capture is "
    "over 85 % of the LUTs\") describes the same drawing and stays.")

add("R8",
    "At 125 MHz with I/Q capture\nthe LUTs reach 88 % or more at every $N$, just over the limit.",
    "At 125 MHz with I/Q capture the LUTs reach 88 % or more at every $N$ with the counted front end and with the "
    "half-band, just over the limit. With the CIC adders in DSP slices as well they come to 84 % at $N$ = 2048 and "
    "85 % at 4096 (Section 3), so $N$ = 4096 is then the longest FFT there, at the limit.",
    "wrap", "",
    "rtsa_frontend_merge.py prints for option H at 125 MHz with I/Q capture: N = 2048 90 % / 90 % / 84 % and "
    "N = 4096 91 % / 92 % / 85 % (counted / half-band / CIC adders in DSP), the last two \"tight\", as in Section "
    "3's merge table. The old \"88 % or more\" is the counted front end (other_lut: 88.5 % at N = 1024 up to 92.4 % "
    "at 8192) and still holds with the half-band (88.9-92.8 %). N = 8192 at 125 MHz is out on block RAM whatever "
    "the front end (Section 8 already gives N = 4096 as the longest at 125 MHz without I/Q; Section 3: \"Block RAM "
    "does not change in any variant\"), so N = 4096 is then the longest FFT there. The shares come from the merge "
    "rows only.")

# ---------------------------------------------------------------- item 5, Section 9 and Figure 37
add("R5",
    "  micro-benchmark that replays recorded spectra.",
    "  micro-benchmark that replays row pairs with the statistics of Eq. (9) (Step 0 of Section 10).",
    "raw", "",
    "Step 0 (Section 10) replays \"row pairs with the statistics of Eq. (9)\", and Figure 37's script draws "
    "\"Replayed rows: row pairs with the statistics of the noise floor\". \"Recorded spectra\" would need spectra "
    "recorded first, from Step 0's offline prototype or an own image, whereas M3 says the rate \"can be measured "
    "today under OOS, with no own image\". Row pairs drawn with Eq. (9)'s statistics (exponential bin powers, n = "
    "k + 1 bins per run) can be generated on the RK3399 before any prototype exists, so M3 now names that input.")

add("R5",
    "; Section 9 describes the same benchmark as one that \"replays recorded spectra\", so what is replayed is not "
    "fixed.",
    "; it is the benchmark of M3 (Section 9).",
    "raw", "",
    "With M3 and Step 0 naming the same input, the caption's remark that they differ no longer applies.")

# ---------------------------------------------------------------- item 3, Section 11
add("R3",
    "- **Model differences.** The DHO800 has no second DRAM pair",
    "- **The width of the squares.** Section 3 counts one DSP48E1 per square of $|X|^2$, which holds for FFT outputs "
    "of up to 18 bits, while at the 20 bits of Section 7 each square takes two, i.e. two more slices per engine, "
    "which change no verdict; whether 18 bits suffice for the levels has not been checked.",
    "insert_bullet", "  ",
    "The open question behind the Section 7 bullet, as one sentence. \"Change no verdict\": rtsa_budget.design() and "
    "the nine points of rtsa_frontend_merge.py were re-run with fft_engine() returning two more DSP slices "
    "(in memory, no plotting); no verdict changes, the largest DSP share being 125/160 = 78 % (F3, H2 and the two "
    "125 MHz H points with the CIC adders in DSP). The plan gives noise figures for 16 and 20 bits only, so whether "
    "18 bits are enough is stated as unchecked, not answered.")

# ---------------------------------------------------------------- item 2, Section 13
add("R2",
    "a CIC by 4 in two binomial stages, 84 adders of about 24 bits\n"
    "  for I and Q (2,016 LUTs and flip-flops); rounding 50 LUTs; the FIR's 48 DSP, delay lines 96 LUTs, "
    "coefficients 432\n"
    "  flip-flops, control 100 LUTs and 100 flip-flops. That is 2,836 LUTs and 3,458 flip-flops raw, and 4,300 LUTs,",
    "the five-stage CIC by 4 as two binomial stages $(1 + z^{-1})^5$ that each decimate by 2 (Section 2), 84 adders "
    "of about 24 bits for I and Q (2,016 LUTs and flip-flops); rounding 50 LUTs; the FIR's 48 DSP, delay lines 96 "
    "LUTs, coefficients 432 flip-flops, control 100 LUTs and 100 flip-flops. That is 2,836 LUTs and 3,458 flip-flops "
    "raw, and 4,300 LUTs,",
    "wrap", "  ",
    "Same filter as Section 2 (see that entry): two binomial stages (1 + z^-1)^5 with a decimation by 2 after each "
    "are the five-stage CIC by 4, and Eq. (30) of the companion note gives 2 x 7 x (4 + 2) = 84 adders. The phrase "
    "now names the order, the stages and the pointer to Section 2; the item list is unchanged and only re-wrapped.")

# ---------------------------------------------------------------- item 3, Section 13 table and cross-check
add("R3",
    "| Map engine (option P) | 1,500 | 2,000 | 2 | 1 plus Eq. (8) | DSP counted from fosphor's rise and decay units; "
    "the map counted; the rest estimated |",
    "| Map engine (option P) | 1,500 | 2,000 | 3 | 1 plus Eq. (8) | DSP counted from fosphor's rise and decay units "
    "and from `f15_avg.v`, which option P takes as its average trace (Section 7); the map counted; the rest "
    "estimated |",
    "raw", "",
    "The table lists rtsa_budget.py's block constants; with MAP_ENGINE_P = (1500, 2000, 3, 1) the option-P engine "
    "carries the average's DSP48E1 (f15_avg.v), as the P1 entries explain.")

add("R3",
    "(squares, level scaling, rise, decay, average); here the same work gets 7 (the FFT engine's four for window "
    "and\n"
    "$|X|^2$, one for the level logic, two in option P's engine). It adds 3 BRAM36 for its log table and its "
    "average,\n"
    "max-hold and waterfall lines, as many as levels, traces and engine get here. Its LUT count is not published, so "
    "the\nLUT estimates remain unchecked until a synthesis.",
    "(two for the squares, one each for level scaling, rise, decay and the average); option P here gets the same 6 "
    "for the same work (the FFT engine's two for $|X|^2$, one for the level logic, three in option P's engine for "
    "rise, decay and the average trace). The FFT engine's other two go to the window, which fosphor's core does not "
    "contain. It adds 3 BRAM36 for its log table and its average, max-hold and waterfall lines, as many as levels, "
    "traces and engine get here. Its LUT count is not published, so the LUT estimates remain unchecked until a "
    "synthesis.",
    "wrap", "",
    "fosphor's 6 DSP48E1, counted in the archived sources: f15_logpwr.v 2 (the squares), f15_binmap.v 1, "
    "f15_rise_decay.v 1 per instance and f15_core.v instantiates it twice (rise_I, decay_I), f15_avg.v 1; "
    "f15_maxhold.v and f15_wf_agg.v none. The old 7 included the window's 2 and left out the average, so it compared "
    "different work. With |X|^2 computed once in the FFT engine and the average counted, option P spends 2 + 1 + 3 = "
    "6 on the same steps; the FFT engine's remaining 2 of its \"four for window and |X|^2\" are the window, and "
    "f15_core.v has no window (its chain is f15_logpwr, f15_eoseq, f15_binmap, f15_rise_decay, f15_histo_mem, "
    "f15_line_mem, f15_avg, f15_maxhold, f15_wf_agg, f15_packetizer). The last two sentences are only re-wrapped.")


# ----------------------------------------------------------------------------------------------------------------
def column_of(text, pos):
    return pos - (text.rfind("\n", 0, pos) + 1)


def main():
    note = NOTE.read_text(encoding="utf-8")
    assert "\r\n" not in note, "the note should have LF line endings"
    work = note
    out, problems = [], []
    for i, (id_, find, new, mode, cont, why) in enumerate(E, 1):
        n = work.count(find)
        if n != 1:
            problems.append(f"entry {i} ({id_}): find occurs {n} times")
            continue
        pos = work.index(find)
        if mode == "raw":
            rep = new
        elif mode == "wrap":
            rep = wrap(new, cont_prefix=cont, first_used=column_of(work, pos))
        elif mode == "wrap_indent":  # the find starts with the bullet's own indent
            rep = wrap(new, first_prefix=cont, cont_prefix=cont, first_used=column_of(work, pos))
        elif mode == "insert_bullet":
            rep = wrap(new, cont_prefix=cont) + "\n" + find
        else:
            raise ValueError(mode)
        bad = check_starts(rep[: len(rep) - len(find) - 1] if mode == "insert_bullet" else rep)
        if bad:
            problems.append(f"entry {i} ({id_}): continuation lines start with a marker: {bad}")
        work = work.replace(find, rep, 1)
        out.append({"id": id_, "find": find, "replace": rep, "why": why})
    if problems:
        print("\n".join(problems))
        raise SystemExit(1)
    # second pass: apply the JSON as written, from the original, and compare
    check = note
    for k, e in enumerate(out, 1):
        c = check.count(e["find"])
        assert c == 1, (k, c)
        check = check.replace(e["find"], e["replace"], 1)
    assert check == work
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "rtsa.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (WORK / "RTSA_after.md").write_text(work, encoding="utf-8", newline="\n")
    print(f"{len(out)} entries applied to a copy; each find occurred once when applied")


if __name__ == "__main__":
    main()
