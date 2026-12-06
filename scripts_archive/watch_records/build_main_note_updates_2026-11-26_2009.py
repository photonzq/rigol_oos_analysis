"""Build the fix list that brings the main note's MHO900 status and the own-image status up to the posts of
26 November 2026 (msg6413267) and the release notes of mho-dev-50 to mho-dev-53. Every find is taken from the note's
current text; replacements are wrapped at 117 columns like most of the note."""
import json
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_text(encoding="utf-8")
out = Path(sys.argv[2])
lines = note.split("\n")
W = 117


def wrap(text, first="", rest=None):
    return "\n".join(textwrap.wrap(text, width=W, initial_indent=first,
                                   subsequent_indent=first if rest is None else rest,
                                   break_on_hyphens=False, break_long_words=False))


def line_starting(prefix):
    hits = [ln for ln in lines if ln.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


fixes = []


def fx(fid, find, replace, why):
    assert note.count(find) == 1, (fid, note.count(find), find[:80])
    i = note.index(find)
    assert i == 0 or note[i - 1] == "\n", (fid, "find must start a line")
    fixes.append({"id": fid, "find": find, "replace": replace, "why": why})


SRC_53 = ("mho-dev-53 release notes: verified on hp197's MHO98 'fan, counter, peak detect's picture, 50 and 100 ms/div "
          "with the edge at the trigger point, roll, the generator board found, generator 1's offset'; generator 2 and "
          "every shape of generator 1 verified; 'Bode with the built-in generator: verified on hp197's MHO98 through a "
          "cable (flat within +0.14/-0.05 dB from 100 Hz to 1 MHz)'; 'Still open: the logic analyser on a unit (not yet "
          "tried with this build), 50 Ω (set it on the screen: OOS's SCPI has no :CHANnel<n>:IMPedance yet), extra "
          "counts of the counter on an MHO934'; fixed depth: 'Depths above 1M now record 1 M points over the same span "
          "... Reading more than 1 M points is still to come' (not yet verified on hardware); 'Four channels in step "
          "(found by JimmyPedersen): the read-out delay words now go to every channel's lane (OOS wrote them to one "
          "only). On his MHO934 CH3 lay 6 to 7 samples behind the others with all four on' (from mho-dev-52, not yet "
          "verified); 'Counter: it counts extra edges when a flat part of the signal lies exactly on the screen's centre "
          "line (its comparator's threshold) ... Not fixed yet.'")
SRC_SUM = ("msg6413267 (26 November): 'The test builds mho-dev-1 to mho-dev-53 run on owners' MHO98 and MHO934 units'; "
           "'Verified on owners' units: every channel and channel set, the scales, time bases up to 4 GSa/s with the "
           "edge at the trigger point, offset, AC/GND, the 20 MHz limit, slow time bases and roll, the peak detect "
           "picture, the counter, both generators with every shape, and Bode through a cable.'; 'Not right yet: the "
           "logic analyser, 50 ohm and a fixed depth are not verified; at 4 GSa/s the two ADCs are 12 to 14 ns apart, "
           "so fast edges are not right there yet; on one MHO934, CH3/CH4 read a few per cent low.'; 'The plan is to "
           "bring the MHO900 to main as a preview, with clear criteria for what it must do first.'")
SRC_IMG = ("msg6413267: 'It is experimental, not part of 0.2.2, and so far it runs only on my bench.'; 'All 28 data lanes "
           "are received and aligned, and the ADC is configured from the image.'; 'A first edge trigger and triggered "
           "frames, read by OOS over PCIe, and a first live picture in a local test build.' msg6412633 (25 November): "
           "'Still open: the ADC's start-up synchronisation, since the lane alignment currently changes from one power "
           "cycle to the next. Also, none of this runs in oos-ui yet.'")
SRC_ALIGN = ("mho-dev-50 release notes: 'under OOS the two ADCs are 12-14 ns apart at 4 GSa/s, differently after every "
             "start, so fast edges ... look wrong at 4 GSa/s and can trigger on the other edge'; mho-dev-51 to -53: 'the "
             "alignment word now goes to both ADCs ... On his MHO98 that ended the frames triggered on the wrong edge "
             "... the best one differs from start to start, and measuring it at every start as the stock system does is "
             "still to come'; msg6413267: 'at 4 GSa/s the two ADCs are 12 to 14 ns apart, so fast edges are not right "
             "there yet'")

# U1, Section 2.1
fx("U1",
   "on, the board measures, started by replaying each unit's own recording of the stock system's cold start, and by\n"
   "`mho-dev-53` (24 November) several channels, peak detect, the logic analyser and both generators work on owners'\n"
   "units. The JESD204 link and the ADC set-up are replayed rather than understood (Sections 6.3 and 7.1).",
   wrap("on, the board measures, started by replaying each unit's own recording of the stock system's cold start. By "
        "`mho-dev-53` (24 November) every channel, the time bases up to 4 GSa/s, the picture of peak detect, the "
        "counter, both generators and Bode work on owners' units; the logic analyser, 50 Ω and a fixed memory depth are "
        "not yet verified, and fast edges at 4 GSa/s are not right yet (maintainer's summary of 26 November, "
        "msg6413267). The JESD204 link and the ADC set-up are replayed rather than understood (Sections 6.3 and 7.1)."),
   SRC_SUM)

# U2, Section 5.3
fx("U2a",
   "- **It has been done in part.** The maintainer's test images on a DHO924S (msg6412633; Figure 20) report the "
   "following:\n"
   "  - all 28 ADC lanes captured, with the ADC's test patterns error-free;",
   wrap("- **It has been done in part.** The maintainer's test images on a DHO924S (msg6412633 and msg6413267; Figure "
        "20) report the following:", "", "  ") + "\n"
   + wrap("- all 28 ADC lanes captured and aligned, with the ADC's test patterns error-free, and the ADC configured from "
          "the image itself;", "  ", "    "),
   SRC_IMG)
fx("U2b",
   "  - a first edge trigger with a ring buffer in that memory.\n"
   "\n"
   "  Still open: the ADC's start-up synchronisation (the lane alignment changes from one power cycle to the next) and\n"
   "  any integration with oos-ui. None of it is public. The maintainer's post of 26 November adds that the image now\n"
   "  configures the ADC itself and that a local test build of OOS showed a first live picture from its triggered frames;\n"
   "  whether the start-up synchronisation is solved is not stated (msg6413267; Section 6.3).",
   wrap("- a first edge trigger with a ring buffer in that memory, and triggered frames that OOS reads over PCIe, shown "
        "as a first live picture in a local test build of OOS.", "  ", "    ") + "\n\n"
   + wrap("Still open are the ADC's start-up synchronisation and the integration into OOS beyond that local build. The "
          "post of 25 November reports a lane alignment that changes from one power cycle to the next (msg6412633); the "
          "post of 26 November reports all lanes aligned without saying whether that holds across power cycles "
          "(msg6413267; Section 6.3). None of it is public, and so far it runs only on the maintainer's bench.",
          "  ", "  "),
   SRC_IMG)

# U3, Figure 20 caption (one line)
fx("U3", line_starting("*Figure 20. The maintainer's experimental test images"),
   "*Figure 20. The maintainer's experimental test images on a DHO924S, loaded over JTAG into the FPGA only (Sections "
   "5.3 and 6.3): all 28 ADC lanes captured and aligned, error-free on the ADC's test patterns, with the ADC configured "
   "from the image; two channels decoded with a per-core offset correction that brings the spread of the cores' means "
   "from about 20 to about 1.3 codes; writes at 2.5 GB/s into the 512 MiB of the DHO900's two extra DRAM chips, which "
   "the stock image does not use; a first edge trigger with a ring buffer, and triggered frames that OOS reads over "
   "PCIe, shown as a first live picture in a local test build of OOS; and PCIe streams of 575 MiB/s on two lanes and "
   "752 MiB/s on four. Still open are whether the lane alignment holds from one power cycle to the next and the "
   "integration into OOS beyond that local build; the images are experiments that run only on the maintainer's bench "
   "and are not public. These 512 MiB sit on the Zynq processing system's DDR interface, apart from the acquisition "
   "chip (Section 6.1). Script: `scripts_archive/flow_main_a.py`.*",
   SRC_IMG)

# U4, Section 5.8 table
fx("U4a",
   "**What the maintainer's test images already show** (OOS thread msg6412633, DHO924S, loaded over JTAG):",
   wrap("**What the maintainer's test images already show** (OOS thread msg6412633 and msg6413267, DHO924S, loaded "
        "over JTAG):"),
   SRC_IMG)
fx("U4b",
   "| Edge trigger with a ring buffer, trigger sample placed exactly | A complete minimal acquisition path exists |\n"
   "| Open: ADC start-up synchronisation, integration with oos-ui | The lane alignment still changes from one power "
   "cycle to the next |",
   "| Edge trigger with a ring buffer, trigger sample placed exactly | A complete minimal acquisition path exists |\n"
   "| Triggered frames read by OOS over PCIe, a first live picture in a local test build; the ADC configured from the "
   "image | The path from the ADC to OOS's screen exists end to end on an own image, in a local test build |\n"
   "| Open: ADC start-up synchronisation, integration into OOS beyond a local build | The post of 25 November reports a "
   "lane alignment that changes from one power cycle to the next; the post of 26 November reports the lanes aligned "
   "without saying whether that holds across power cycles |",
   SRC_IMG)

# U5, Section 7.1 list and the paragraph after it
fx("U5",
   "On 2026-11-24 (`mho-dev-31` to `mho-dev-53`) the port added the following, as verified on owners' units:\n"
   "- several channels, offset, AC and GND coupling, the bandwidth limit, 50 Ω;\n"
   "- peak detect, fixed memory depths, the counter, roll mode in software, and the logic analyser at a quarter of the\n"
   "  analog rate;\n"
   "- both generators (generator 1 also verified on a second MHO98).\n"
   "\n"
   "The maintainer's summary of 26 November counts the logic analyser, 50 Ω and a fixed depth as not yet verified, and on\n"
   "one MHO934 CH3 and CH4 read a few per cent low; the plan is to bring the MHO900 into `main` as a preview with stated\n"
   "criteria (msg6413267). The first map of an MHO954 under the stock system (issue #4, 26 November) matches the others:\n"
   "the same FPGA version 0x20260110 and hardware code 3.",
   wrap("By `mho-dev-53` (2026-11-24) the port had the following verified on owners' MHO98 and MHO934 units "
        "(maintainer's summary of 26 November, msg6413267):") + "\n"
   + wrap("- every channel and channel set, the scales, time bases up to 4 GSa/s with the edge at the trigger point, "
          "offset, AC and GND coupling, the 20 MHz limit, slow time bases and roll mode in software;", "", "  ") + "\n"
   + wrap("- the picture of peak detect and the counter;", "", "  ") + "\n"
   + wrap("- both generators with every shape (generator 1 also on a second MHO98), and Bode with the built-in "
          "generator through a cable, flat within +0.14/−0.05 dB from 100 Hz to 1 MHz.", "", "  ") + "\n\n"
   + wrap("Built in but not yet verified on hardware are the logic analyser at a quarter of the analog rate, 50 Ω, "
          "which can be set on the screen but not yet over OOS's SCPI, and a fixed memory depth, which takes at most "
          "1 M points for now. The same holds for the read-out delay words, which go to every channel's lane since "
          "`mho-dev-52`; written to one lane only, they left CH3 of an MHO934 6 to 7 samples behind the others with "
          "all four channels on. On an MHO934 the counter counts extra edges when a flat stretch of the signal lies "
          "exactly on the screen's centre line, its comparator's threshold, and on one MHO934 CH3 and CH4 read a few "
          "per cent low (`mho-dev-53` release notes; msg6413267). The plan is to bring the MHO900 into `main` as a "
          "preview with stated criteria. The first map of an MHO954 under the stock system (issue #4, 26 November) "
          "matches the others: the same FPGA version 0x20260110 and hardware code 3."),
   SRC_53 + " || " + SRC_SUM)

# U6, Section 7.1 alignment paragraph
fx("U6",
   "(ADR 0082). For 4 GSa/s use, the interleaving of the two ADCs is now aligned (Figure 145), with one open point. "
   "At first the two\n"
   "ADCs sat 12 to 14 ns apart at 4 GSa/s. hp197 found that the alignment word 0x1020 is written per ADC (selected by\n"
   "bits 19:12 of 0x1014) and that the replay had written it only to ADC 1. Since `mho-dev-51` it goes to both ADCs\n"
   "after every setting. The frames triggered on the wrong slope disappeared: 50 of 50 frames were right at 100 Hz and\n"
   "1 kHz. The best value differs from start to start, and measuring it at each start, as the stock system does, is\n"
   "still to be done.",
   wrap("(ADR 0082). For 4 GSa/s use, the interleaving of the two ADCs is solved in part (Figure 145). Under OOS the "
        "two ADCs sit 12 to 14 ns apart at 4 GSa/s, differently after every start, so fast edges are not right there "
        "yet (`mho-dev-50` release notes; msg6413267). hp197 found that the alignment word 0x1020 is written per ADC "
        "(selected by bits 19:12 of 0x1014) and that the replay had written it only to ADC 1. Since `mho-dev-51` it "
        "goes to both ADCs after every setting, which ended the frames triggered on the wrong slope: 50 of 50 frames "
        "were right at 100 Hz and 1 kHz. The best value still differs from start to start, and measuring it at each "
        "start, as the stock system does, is still to come."),
   SRC_ALIGN)

# U7, Figure 145 caption (one line)
fx("U7", line_starting("*Figure 145. Aligning the two ADCs for 4 GSa/s"),
   "*Figure 145. Aligning the two ADCs for 4 GSa/s: the alignment word 0x1020 is written per ADC, selected by bits "
   "19:12 of 0x1014, and the replay had written it only to ADC 1. Since `mho-dev-51` it goes to both ADCs after every "
   "setting, which ended the frames triggered on the wrong slope (50 of 50 right at 100 Hz and 1 kHz). The two ADCs "
   "still sit 12 to 14 ns apart at 4 GSa/s, differently after every start, so fast edges there are not right yet; the "
   "best value differs from start to start, and measuring it at each start, as the stock system does, is still to "
   "come (Section 7.1). Script: `scripts_archive/flow_main_b.py`.*",
   SRC_ALIGN)

# U8, Section 8 watch item (whole item, three lines)
u8_find = ("- **The maintainer's own FPGA test images** (msg6412633): whether the sources are published, whether the ADC "
           "start-up\n"
           "  synchronisation is solved, and whether a streaming or DDC path appears. A continuous stream at 575–752 "
           "MiB/s is\n"
           "  301–394 MSa/s of 16-bit samples, which alone would make a gap-free software lock-in possible (Section 5.1; "
           "Figure 155).")
j = note.index(u8_find) + len(u8_find)
assert note[j] == "\n" and note[j + 1:j + 3] == "- ", ("U8 item must end here", note[j:j + 40])
fx("U8", u8_find,
   wrap("- **The maintainer's own FPGA test images** (msg6412633, msg6413267): whether the sources are published, "
        "whether the lane alignment holds across power cycles, when the images reach OOS beyond a local build, and "
        "whether a streaming or DDC path appears. A continuous stream at 575–752 MiB/s is 301–394 MSa/s of 16-bit "
        "samples, which alone would make a gap-free software lock-in possible (Section 5.1; Figure 155).", "", "  "),
   SRC_IMG)

# U9, Section 6.3, the paragraph on the update of 26 November
fx("U9",
   "picture in a local test build. They still run only on the maintainer's bench, loaded over JTAG, and the protocol "
   "and\n"
   "the design are left to the roadmap discussion's question on stock and own FPGA images.",
   wrap("picture in a local test build. The post reports all 28 lanes received and aligned without saying whether the "
        "alignment holds across power cycles. They still run only on the maintainer's bench, loaded over JTAG, and "
        "the protocol and the design are left to the roadmap discussion's question on stock and own FPGA images."),
   SRC_IMG)

out.write_text(json.dumps(fixes, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(fixes), "fixes")
