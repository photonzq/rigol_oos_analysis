FT = "scripts_archive/flow_tagging.py"
TB = "scripts_archive/tt_budget.py"

FIGS_B = [
 ("tt_det_lane4 (Figure 1)", FT, "det_lane4",
  '    d.block("mux", 4, 1, "Pair multiplexers", ["function not", "described"])', None,
  '    d.block("mux", 4, 1, "Pair multiplexers", ["the pair around", "the first crossing"])',
  "Item 8: function from tt_budget.py (2:1 of 2 x 12 bit per lane, set by the lane selection). 'the first "
  "crossing' is about 0.81 in against 0.90 in inside the block; Diagram.check() flags it if not."),
 ("tt_merge_tb (Figure 16)", FT, "merge_tb",
  '''    d.block("mrg", 1, 1, "Merge", ["time-ordered,", "one tag", "per clock"])
    d.block("el", 2, 1, "Elastic FIFO", ["1,024 × 64 bit"], role="memory")''', None,
  '''    d.block("mrg", 1, 1, "Merge", ["time-ordered,", "one tag a clock,", "never stalls"])
    d.block("el", 2, 1, "Elastic FIFO", ["1,024 × 64 bit;", "drops and", "counts when full"], role="memory")''',
  "Item 2: the merger never stalls and the elastic FIFO drops and counts. Title plus three lines as in the other "
  "blocks of this figure (cell height 0.72 in)."),
 ("tt_buffering (Figure 17)", FT, "buffering",
  '    d.block("ff", 1, 0, "FPGA FIFOs", ["3,072 tags in", "all, full within", "38 µs"], role="memory")', None,
  '    d.block("ff", 1, 0, "Elastic FIFO", ["1,024 tags, full", "within 12.7 µs,", "then drops"], role="memory")',
  "Item 2: with a merger that never stalls only the elastic FIFO buffers the link: 1,024/(156.25 - 75.37) M tags/s "
  "= 12.7 us; the 3,072 total and the 38 us held only for a stalling merger."),
 ("tt_records (Figure 18)", FT, "records",
  '    d.block("full", 0, 3, "Full lane FIFO", ["the lost-event", "counter runs"], role="problem")', None,
  '    d.block("full", 0, 3, "Full FIFO", ["lane or elastic:", "losses counted"], role="problem")',
  "Item 2: overflow records come from a full lane FIFO or the full elastic FIFO."),
 ("tt_histograms (Figure 19)", FT, "histograms",
  '    d.block("aux", 1, 2, "AUX OUT logic", ["coincidences"])', None,
  '    d.block("aux", 1, 2, "AUX OUT logic", ["coincidences;", "in the merger", "block"])',
  "Item 1: the block stays because it reads the same output, but says where it is counted. Four lines fit the "
  "0.70 in cell as in the 'Merger output' block."),
 ("tt_snippets (Figure 21)", FT, "snippets",
  '    d.block("cr", 0, 1, "Crossings", ["from the", "detector"])', None,
  '    d.block("cr", 0, 1, "Events", ["crossings and", "their tags from", "the lanes"])',
  "Item 4: the tag FIFO needs the event's tag, assembled in the lane's interpolator; the selection still acts on "
  "the detector's crossings."),
 ("tt_dp_t1, tt_dp_t2, tt_dp_t3 (Figures 25-27)", FT, "_scope_image",
  '''    d.block("scope", 1, 0, "Scope part", ["trigger, DDR3 record and read path;", "the normal display (preview P3)"],
            colspan=3)
    d.block("dma", 5, 0, "PCIe DMA", ["shared by the", "scope part", "and the tags"], role="port", rowspan=2)''', None,
  '''    d.block("scope", 1, 0, "Scope's own blocks",
            ["trigger, DDR3 record and read path;", "the normal display (preview P3)"], colspan=3)
    d.block("dma", 5, 0, "PCIe DMA", ["shared by the", "scope and", "the tags"], role="port", rowspan=2)''',
  "Item 5: 'scope part' keeps the main note's meaning (29,382 LUTs, DMA and ADC capture included), so the block "
  "holding only trigger, DDR3 record and read path is the scope's own blocks, and the DMA is shared by the scope "
  "and the tags."),
 ("none (printout of rates(), no image)", TB, "rates",
  '''    fifo = 4 * 512 + 1024
    print(f"  FPGA FIFOs: {fifo} tags; filled in {fifo / (F_CLK - 575 * 2 ** 20 / 8) * 1e6:.0f} us at the merger's "
          f"rate against the x2 DMA")''', None,
  '''    fifo, elastic = 4 * 512 + 1024, 1024
    drain = 575 * 2 ** 20 / 8
    print(f"  FPGA FIFOs: {fifo} tags in all; the merger never stalls, so the elastic FIFO's {elastic} take up a burst "
          f"above the link rate: drained at {drain / 1e6:.1f} M tags/s by the x2 DMA, filled in "
          f"{elastic / (F_CLK - drain) * 1e6:.1f} us at the merger's rate")''',
  "Keeps the script's printout in step with the Section 4 text (12.7 us instead of 38 us); it changes no figure. "
  "Prints 75.4 M tags/s and 12.7 us."),
]
