"""Build the list of figure-image changes for the main note's flow diagrams and check each 'old' string.

Usage: python -I build_main_figures.py <scripts_archive dir> <out_dir>
Each 'old' must occur exactly once in its script and inside the named function. The scripts are only read.
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sdir, out_dir = sys.argv[1], sys.argv[2]
FIGS = []


def fig(key, script, function, old, new, why):
    FIGS.append({"key": key, "script": "scripts_archive/" + script, "function": function, "old": old, "new": new,
                 "why": why})


A, B = "flow_main_a.py", "flow_main_b.py"

fig("mn_5_4_a", A, "stock_generator",
    '"56-bit phase", "step at", "156.25 MHz;", "amplitude and", "offset words"]',
    '"phase step,", r"$2^{52}$ a cycle,", "at 156.25 MHz;", "amplitude and", "offset words"]',
    "Item 1 (Figure 28): the increment register is 56 bits but one cycle is 2^52 (afg.md 2.3; hal/src/dho/afg.rs). "
    "Same line count (10), line lengths within the existing ones.")
fig("mn_5_4_a", A, "stock_generator",
    'd.block("bnc", 5, 0, "GI/GO BNC", ["generator", "output"], role="port")',
    'd.block("bnc", 5, 0, "AFG OUT", ["rear-panel", "BNC"], role="port")',
    "Item 11 (Figure 28): panel label from the DHO900 data sheet DSA37101-1110 p. 20; the other generator figures "
    "(dac_stream, dac_preload, dac_outside, s5_11_*) already say AFG OUT.")
fig("mn_5_4_c", A, "soft_oscillator",
    'd.block("wr", 3, 0, "Phase step", ["six 16-bit writes;", "may be briefly", "wrong between them"],',
    'd.block("wr", 3, 0, "Phase step", ["six writes, about", "2.6 kHz; may be", "briefly wrong", "between them"],',
    "Item 1 (Figure 30): six writes = select, four pieces (16/16/16/8 bits), deselect (afg.md 2.4); 1/(6 x 65 us) "
    "= 2.6 kHz by Eq. (12). Four lines fit a 0.84 in cell (as own_ddc's 'cap' block).")
fig("mn_5_1_c", A, "software_lockin_stamps",
    'verdict="Conditional: once the trigger time stamps are verified, short segments can be stitched "\n'
    '                        "phase-continuously", verdict_kind="open")',
    'verdict="Possible: with the time stamps verified in 0.8 ns steps, short segments can be stitched "\n'
    '                        "phase-continuously", verdict_kind="good")',
    "Item 7 (Figure 17): the stamps are verified on the yottabyte unit (03-segmented-timestamps.md section 8), so the "
    "badge is no longer conditional; 107 characters against the 104 of the old badge on the same 7.1 in canvas.")
fig("mn_5_3_b", A, "maintainer_images",
    'd.block("mem", 3, 0, "DDR3", ["512 MiB, unused", "by the stock", "image; 2.5 GB/s"], role="memory")',
    'd.block("mem", 3, 0, "DDR3", ["DHO900\'s extra", "pair, 512 MiB,", "unused by stock;", "2.5 GB/s"], role="memory")',
    "Item 3 (Figure 20): the 512 MiB are the DHO900's two extra chips (msg6412633, msg6410393). Longest line 16 "
    "characters, as '575 MiB/s on ×2,' in the same figure.")
fig("mn_5_3_e", A, "own_boot_image",
    'd.block("ddr", 3, 0, "Zynq-side DDR", ["may be missing:", "then pieces via", "on-chip memory"],',
    'd.block("ddr", 3, 0, "Zynq-side DDR", ["DHO900 only; on a", "DHO800 pieces via", "on-chip memory"],',
    "Item 3 (Figure 25): the PS-side DDR is the DHO900's extra pair; the DHO800 has empty sites (msg4965292, "
    "msg5480500, msg5332838).")
fig("mn_5_5_a", A, "dac_stream",
    'd.block("fifo", 3, 0, "FIFO", ["1 ms: 312.5 kB;", "BRAM holds about", "1 ms, else DDR3"], role="memory")',
    'd.block("fifo", 3, 0, "FIFO", ["1 ms: 312.5 kB;", "BRAM holds about", "1 ms, else DDR3:", "1.7 s in 512 MiB"], role="memory")',
    "Item 3 (Figure 33), optional: the caption no longer says the figure gives no size; 536.9 MB / 312.5 MB/s = 1.7 s.")
fig("mn_5_5_b", A, "dac_preload",
    'd.block("ddr", 1, 0, "FPGA-side DDR3", ["non-repeating", "sequence"], role="memory")',
    'd.block("ddr", 1, 0, "FPGA-side DDR3", ["512 MiB: up to", "1.7 s of a non-", "repeating sequence"], role="memory")',
    "Item 3 (Figure 34), optional: same length as the caption gives (1.7 s, 2.7e8 samples).")
fig("mn_5_4_b", A, "slow_output",
    'verdict="Works for slow outputs: about 5 kHz of updates; not enough for a fast lock such as "\n'
    '                        "Pound–Drever–Hall", verdict_kind="limited")',
    'verdict="Limited: 5 kHz of updates, but the offset path passes about 4 Hz; static offsets and slow "\n'
    '                        "levels only", verdict_kind="limited")',
    "Item 8 (Figure 29): the offset word drives the offset injection, whose 3.96 Hz feedback pole "
    "(40.2 kOhm, 1 uF) sets the output bandwidth (AFG_DHO914S_V2.pdf; afg.md 4.2).")
fig("mn_5_4_b", A, "slow_output",
    'd.block("out", 3, 0, "Output", ["DC mode: ±2 V or", "±5 V by gear"], role="port")',
    'd.block("out", 3, 0, "Offset path", ["U7: about 4 Hz;", "DC mode ±2 V or", "±5 V by gear"], role="port")',
    "Item 8 (Figure 29): shows where the 4 Hz limit sits; three lines as the neighbouring blocks.")
fig("mn_5_4_b", A, "slow_output",
    'd.block("act", 4, 0, "Slow servo", ["temperature,", "piezo drift,", r"or an $X$ output"], role="signal")',
    'd.block("act", 4, 0, "Slow level", ["static offset or", "temperature set", "point"], role="signal")',
    "Item 8 (Figure 29): what a 4 Hz, 40 ms output suits.")
fig("mn_5_3_a", A, "own_ddc",
    'd.block("cap", 1, 0, "ADC capture", ["IDELAY and", "ISERDES per", "lane, about", "625 Mb/s each"], role="own")',
    'd.block("cap", 1, 0, "ADC capture", ["IDELAY and", "ISERDES on", "28 lanes, 536–", "625 Mb/s each"], role="own")',
    "Item 9 (Figure 19): 15 Gb/s over 28 lanes = 536 Mb/s, or 625 Mb/s on 24 lanes; the lane format is unknown.")
fig("mn_5_7_n", A, "gbe_goal",
    'verdict="Recommended: a 2.5GbE-class goal is enough; the 16-bit variant fills 84 % of such a port",',
    'verdict="Recommended: a 2.5GbE-class goal is enough; the 16-bit variant fills 85 % of such a port",',
    "Item 10 (Figure 51): 248.83 MB/s / 294.21 MB/s = 84.6 % -> 85 %.")
fig("mn_5_7_n", A, "gbe_goal",
    'd.block("lan", 3, 1, "One 2.5GbE port", ["at most 294 MB/s;", "248 MB/s is 84 %"], role="port")',
    'd.block("lan", 3, 1, "One 2.5GbE port", ["at most 294 MB/s;", "248.8 MB/s is 85 %"], role="port")',
    "Item 10 (Figure 51): the port carries the board's 248.8 MB/s (status pixels included); 18 characters, as "
    "'writes per update:' in a block of the same width.")
fig("mn_5_8_a", B, "s5_8_a",
    'd.block("c32", 4, 1, "DDR3 ×32", ["controller,", "about 7,300", "LUTs"], role="own")',
    'd.block("c32", 4, 1, "Path to the PS", ["AXI ports; held", "at 7,300 LUTs"], role="own")',
    "Item 3 (Figure 55): the extra pair hangs on the processing system's DDR interface with its own controller "
    "(msg5480500; fpga-image.md 3.4; DS190 pp. 8, 12), so the fabric holds only the path to the AXI ports; the "
    "7,300 LUTs stay as the budget's placeholder.")
fig("mn_5_8_a", B, "s5_8_a",
    'd.block("m32", 5, 1, "Two extra", ["DRAM chips"], role="memory")',
    'd.block("m32", 5, 1, "Two extra", ["DRAM chips:", "DHO900, on the", "PS\'s DDR bus"], role="memory")',
    "Item 3 (Figure 55): which model and which interface (Section 6.1 after the fix).")
fig("mn_5_11_e", B, "s5_11_e",
    'verdict="Works: the module ran on a DHO804 but kept 5–10 mVpp of noise and crosstalk, blamed on its "\n'
    '                        "switching regulators",',
    'verdict="Works: the module ran on a DHO804 but kept 5–10 mVpp of noise and crosstalk; its builder "\n'
    '                        "suspects the regulators",',
    "Item 13 (Figure 77): msg5635515 gives the cause as the builder's suspicion ('i think this is what shot me back').")
fig("mn_5_11_e", B, "s5_11_e",
    'd.block("reg", 1, 1, "Switching regulators", ["of the module"], role="problem")',
    'd.block("reg", 1, 1, "Switching regulators", ["of the module,", "suspected by", "its builder"], role="problem")',
    "Item 13 (Figure 77): same attribution inside the block; three lines fit the 0.8 in cell.")
fig("mn_6_3_c", B, "s6_3_c",
    '("goal", 0, 1, "Goals", ["persistence histogram,",',
    '("goal", 0, 1, "Four features", ["persistence histogram,",',
    "Item 14 (Figure 132): the block lists exactly the board's four feature items; the discussion's fifth goal "
    "(measurements without a round trip) has no board item.")
fig("mn_6_3_c", B, "s6_3_c",
    '("mt", 2, 0, "Memory timing", ["budget"], "own"),',
    '("mt", 2, 0, "Memory timing", ["and bandwidth", "budget"], "own"),',
    "Item 14 (Figure 132): board item title 'Memory timing and bandwidth budget'.")
fig("mn_6_3_c", B, "s6_3_c",
    '("ld", 1, 1, "Safe test loading", ["with a way back"], "soft"),',
    '("ld", 1, 1, "Safe test loading", ["with a documented", "way back"], "soft"),',
    "Item 14 (Figure 132): board item title 'Safe test loading with a documented way back'.")
fig("Figure 64 (figures/fpga_budget_xc7z015.png)", "fpga_budget_xc7z015.py", "main",
    'labels = ["Scope image, both DDR3 controllers", "Lock-in image, 4 demodulators", "Spectrum-analyser image"]',
    'labels = ["Scope image, both DDR3 memories", "Lock-in image, 4 demodulators", "Spectrum-analyser image"]',
    "Item 3: not a flow diagram, but its panel label repeats the table row of Section 5.8. The numbers do not change. "
    "The script's CONFIGS key 'Scope image (both DDR3 controllers)' and component 'DDR3 controller x32 (the two extra "
    "chips)' only label the printed table; rename them too if the printout should match.")

# check
for f in FIGS:
    src = open(os.path.join(sdir, os.path.basename(f["script"])), encoding="utf-8").read()
    n = src.count(f["old"])
    if n != 1:
        raise SystemExit(f"{f['key']}: old occurs {n} times in {f['script']}: {f['old'][:70]!r}")
    i = src.index(f["old"])
    m = list(re.finditer(r"^def (\w+)\(", src[:i], re.M))
    func = m[-1].group(1) if m else None
    if func != f["function"]:
        raise SystemExit(f"{f['key']}: found in {func}, not {f['function']}")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "main_figures.json"), "w", encoding="utf-8") as fh:
    json.dump(FIGS, fh, ensure_ascii=False, indent=1)
print(len(FIGS), "figure changes checked and written")
