"""Build the find/replace list for OOS_lockin_watch.md, check it on an in-memory copy, and write the JSON files.

Usage: python -I build_main_fixes.py <note.md> <out_dir>
The note itself is only read. Each find must occur exactly once at the moment it is applied; the script stops otherwise.
It prints the changed lines with their lengths so the wrapping can be reviewed, and writes main.json.
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
note_path, out_dir = sys.argv[1], sys.argv[2]
orig = open(note_path, encoding="utf-8").read()

F = []  # (id, find, replace, why)


def fix(i, find, rep, why):
    F.append({"id": i, "find": find, "replace": rep, "why": why})


# ------------------------------------------------------------------ M1: stock DDS step
fix("M1", r"""| generator output; the DDS itself is in the FPGA (56-bit phase step at 156.25 MHz, 8192-sample wave RAM) | generator board traced in the hacking thread (Section 5.11); OOS drives it |""",
    r"""| generator output; the DDS itself is in the FPGA (phase step at 156.25 MHz with $2^{52}$ steps per cycle, written as 56 bits; 8192-sample wave RAM) | generator board traced in the hacking thread (Section 5.11); OOS drives it (dekajoule `docs/protocols/afg.md`, section 2) |""",
    "dekajoule docs/protocols/afg.md (snapshot 81158008), Short answer and section 2.3: 'a 56-bit phase increment at a "
    "156.25 MHz DDS clock (2^52 = one cycle)'; inc = trunc(f/156.25 MHz * 2^52), 'written as 56 bits'. hal/src/dho/afg.rs "
    "lines 52-70: increment() multiplies by 4,503,599,627,370,496 = 2^52; set_freq writes 0x3048 (bits 0-15), 0x304c "
    "(16-31), 0x3050 (32-47), 0x3054 (48-55, masked 0xff). Worked example afg.md section 9: 1 kHz -> 28823037615 = "
    "1000/156.25e6 * 2^52. So the register is 56 bits wide but one cycle is 2^52: step = 156.25e6/2^52 = 3.47e-8 Hz, "
    "the value Section 5.9 gives; a true 56-bit cycle would give 2.2e-9 Hz, which no source supports.")
fix("M1", r"""- The frequency is a 56-bit phase increment at the 156.25 MHz DDS clock, and there is a 16-bit start phase.""",
    r"""- The frequency is a phase increment at the 156.25 MHz DDS clock, with $2^{52}$ to one table cycle, so one step is
  $156.25\ \text{MHz}/2^{52} = 3.5\times10^{-8}$ Hz. The register is 56 bits wide and is written in four pieces of
  16, 16, 16 and 8 bits, low bits first (registers 0x3048–0x3054; `afg.md`, sections 2.2 and 2.3). There is also a
  16-bit start phase.""",
    "Same evidence as the table row: afg.md section 2.2 lists 0x3048/0x304c/0x3050/0x3054 = inc bits 0-15/16-31/32-47/"
    "48-55; section 2.3 gives the 2^52 cycle; hal/src/dho/afg.rs set_freq writes them low first. Arithmetic: "
    "156.25e6 / 4.5036e15 = 3.47e-8 Hz -> 3.5e-8 Hz.")
fix("M1", r"""the 56-bit phase increment at 156.25 MHz and the amplitude and offset words;""",
    r"""the phase increment at 156.25 MHz, $2^{52}$ to a cycle and written as 56 bits, and the amplitude and offset words;""",
    "Figure 28 caption follows the text of Section 5.4 (afg.md sections 2.2-2.3: 56-bit register, 2^52 per cycle).")
fix("M1", r"""2. **A software-driven oscillator.** Rewriting the phase increment (six writes) retunes the DDS while the phase
   accumulator keeps running, so the scope can run a slow digital PLL (Figure 30) that tracks a resonance or a drifting beat
   note. The increment is written in 16-bit pieces. Unless the FPGA takes the new value only when the bank is
   closed (unknown), the frequency is briefly wrong between the writes.""",
    r"""2. **A software-driven oscillator.** Rewriting the phase increment retunes the DDS while the phase accumulator keeps
   running, so the scope can run a slow digital PLL (Figure 30) that tracks a resonance or a drifting beat note. An
   update takes six writes: the bank select, the four pieces of the increment and the deselect (`afg.md`,
   section 2.4). By Eq. (12) with $n_w = 6$ that is $1/(6 \times 65\ \mu\text{s}) \approx 2.6$ kHz of updates with
   today's write pause. Unless the FPGA takes the new value only when the bank is closed (unknown), the frequency is
   briefly wrong between the writes.""",
    "afg.md section 2.4: 'Set frequency (f, noise): B=1, 0x3048, 0x304c, 0x3050, 0x3054, B=0' = six 32-bit writes, of "
    "which four carry the increment (16, 16, 16 and 8 bits). So 'six writes' was right and '16-bit pieces' is right "
    "for three of the four; the caption's 'six 16-bit writes' is not. Update rate from the note's own Eq. (12) with "
    "n_w = 6 and t_w = 65 us: 1/(6 x 65e-6 s) = 2564 Hz ~ 2.6 kHz; this also replaces the caption's 'the note gives "
    "no update rate'.")
fix("M1", r"""rewrites the phase increment in six 16-bit writes while the DDS accumulator keeps running""",
    r"""rewrites the phase increment in six register writes, the bank select, four pieces of 16, 16, 16 and 8 bits and the deselect, while the DDS accumulator keeps running""",
    "Figure 30 caption: afg.md section 2.4 (six writes, B=1 ... B=0) and section 2.2 (bits 0-15/16-31/32-47/48-55).")
fix("M1", r"""the frequency is briefly wrong between the writes; the note gives no update rate. Script:""",
    r"""the frequency is briefly wrong between the writes. With today's write pause the six writes allow about 2.6 kHz of updates (Eq. 12). Script:""",
    "Figure 30 caption: the rate now given in Section 5.4 item 2, Eq. (12) with n_w = 6: 1/(6 x 65 us) = 2.6 kHz.")
fix("M1", r"""for $B = 48$; the stock DDS, with $2^{52}$ steps per cycle, has $3.5\times10^{-8}$ Hz. Two effects limit the purity
of the sine. A table addressed by $P$ phase bits puts its truncation spurs at about $6.02\,P$ dB below the carrier.""",
    r"""for $B = 48$; the stock DDS, with $2^{52}$ steps per cycle in a 56-bit register (`afg.md`, section 2.3), has
$3.5\times10^{-8}$ Hz. Two effects limit the purity of the sine. A table addressed by $P$ phase bits puts its
truncation spurs at about $6.02\,P$ dB below the carrier.""",
    "Section 5.9's value was already right (156.25e6/2^52 = 3.47e-8 Hz); the change adds the citation (afg.md section "
    "2.3) and states the 56-bit register so that it matches Sections 2.2 and 5.4. The three lines are re-wrapped.")

# ------------------------------------------------------------------ M2: JTAG
fix("M2", r"""   load, and a power cycle brings back the stock system. On the DHO, the only routes are a flash write through the
   boot monitor, where one malformed command erases the chip, or untested JTAG.""",
    r"""   load, and a power cycle brings back the stock system. On the DHO, an own image needs either a flash write through
   the boot monitor, where one malformed command erases the chip, or JTAG, which loads it into the FPGA alone without
   any flash write but needs a JTAG adapter on the board, as the maintainer uses it (Sections 5.3 and 6.3).""",
    "OOS thread msg6412633 (dj2280, 25 Nov 2026, fetched 26 Nov): 'These are early experiments with test images, all "
    "loaded over JTAG into the FPGA only, without touching the flash'. Sections 5.3 and 6.3 already say so; 'untested' "
    "contradicts them. The MHO900's remaining advantage is that it needs neither flash write nor JTAG adapter.")
fix("M2", r"""**FPGA.** No post reports a custom bitstream, a decoded or modified stock bitstream, bitstream encryption, Project
X-Ray, or pinout extraction. The only JTAG mention is a plan to check for "JTAG pads".""",
    r"""**FPGA.** Apart from the maintainer's own test images, loaded over JTAG and reported on 25 November (msg6412633;
Section 6.3), no post reports a custom bitstream, a decoded or modified stock bitstream, bitstream encryption, Project
X-Ray, or pinout extraction. The only other JTAG mention is a plan to check for "JTAG pads".""",
    "Same JTAG inconsistency inside Section 6.1: msg6412633 (in this thread) reports own bitstreams loaded over JTAG, so "
    "'no post reports a custom bitstream' and 'the only JTAG mention' no longer hold for the OOS thread. Added to item 2 "
    "because it states the same wrong fact; drop it if only Section 7.2 should change.")

# ------------------------------------------------------------------ M3: which 512 MiB
WHY3 = ("Sources (forum pages fetched 26 Nov 2026; GitHub API): msg6412633 (dj2280, DHO924S): 'The DHO900 has 512 MiB of "
        "DRAM on the FPGA side that the stock image doesn't use. An own image can write to it at the full ADC rate of "
        "2.5 GB/s.' msg6410313 (fumingcaps): 'not the two DDR3 chips on the top tier models that are completely unused'; "
        "msg6410393 (dj2280): 'the 0.1.15 change only touches the acquisition memory behind the FPGA, not the two extra "
        "DDR3 chips on the bigger models. I'm aware of those and already working out possible uses'. DHO800 teardown "
        "msg4965292 (Azusa, 17 Jul 2023): one 4 Gbit GigaDevice DDR3L 'and the two empty dram for DHO900?'. Hacking "
        "thread msg5332838 (13 Feb 2024): a DHO914 has '3* K4B4G1646E-BYMA'; msg5413268 (26 Mar 2024): a DHO814 rebuilt "
        "as a DHO924 with three K4B4G1646E. msg5480500 (aXit, 2 May 2024): the DDR3L on bank 13 is behind a fabric "
        "controller, and 'The DHO800 unpopulated memory devices ... are specifically for the PS / ARM SoC part of the "
        "zynq chip'. dekajoule docs/protocols/fpga-image.md section 3.4: the stock FSBL sets up the PS DDR as 32 bit, "
        "DDR3-1066, 14 row/10 column/8 banks = 512 MiB, and the monitor runs in OCM and does not use it. Issue #532 "
        "(API, created 22 Nov): 'two more DDR3 chips beside the FPGA ... This is not the acquisition memory behind the "
        "FPGA (#488, and #530)'. Conclusion: the maintainer wrote to the DHO900's PS-side pair as the stock FSBL maps "
        "it (512 MiB), not to the acquisition chip, whose upper 256 MiB mirror the lower under the stock interface.")
fix("M3", r"""  - writes into the 512 MiB of DRAM that the stock image does not use, at the full ADC rate of 2.5 GB/s, with a
    64 MiB capture of a test pattern coming back bit-exact;""",
    r"""  - writes at the full ADC rate of 2.5 GB/s into the 512 MiB of DRAM that the DHO900 carries beside the acquisition
    chip and the stock image does not use, the two extra chips of Section 6.1, with a 64 MiB capture of a test
    pattern coming back bit-exact;""", WHY3)
fix("M3", r"""And the yottabyte copy of
   the document doubts that the Zynq-side DDR is fitted on every board; without it, the monitor has to feed the
   bitstream in pieces through on-chip memory.""",
    r"""And the Zynq-side DDR that
   such a monitor would load bitstreams from is the pair of extra chips that only the DHO900 carries (Section 6.1);
   on a DHO800 the monitor has to feed the bitstream in pieces through on-chip memory.""",
    "The yottabyte copy of fpga-image.md calls PS DDR fitting 'open' (footprints empty on DHO800 boards, 'assumed to be "
    "the PS DDR, not checked against the board traces'). msg5480500 (aXit) matched them to the PS pins, msg4965292 "
    "shows them empty on a DHO800, msg5332838 shows them fitted on a DHO914, and msg6412633 reports the DHO900's "
    "512 MiB used by an own image. So the doubt resolves by model.")
fix("M3", r"""No slot is known to be free, and without Zynq-side DDR the monitor has to feed the bitstream in pieces through on-chip memory.""",
    r"""No slot is known to be free, and on a DHO800, which lacks the Zynq-side DDR that the DHO900's two extra chips provide, the monitor has to feed the bitstream in pieces through on-chip memory.""",
    "Figure 25 caption follows the Section 5.3 text (same evidence: msg4965292, msg5480500, msg5332838, msg6412633).")
fix("M3", r"""writes at 2.5 GB/s into 512 MiB of DRAM that the stock image does not use, a first edge trigger""",
    r"""writes at 2.5 GB/s into the 512 MiB of the DHO900's two extra DRAM chips, which the stock image does not use, a first edge trigger""",
    WHY3)
fix("M3", r"""Which DRAM the 512 MiB are is not fully clear in the note (Sections 5.5 and 6.1). Script:""",
    r"""These 512 MiB sit on the Zynq processing system's DDR interface, apart from the acquisition chip (Section 6.1). Script:""",
    "Figure 20 caption: the open point is settled by msg6412633 together with msg6410393, msg5480500 and fpga-image.md "
    "section 3.4 (see the first M3 entry).")
fix("M3", r"""For Linux scheduling latencies of 10 ms or more, the FIFO belongs in the FPGA-side DDR3. Its 512 MiB, per the OOS
0.1.15 measurement, buffers $512\ \text{MiB} / 312.5\ \text{MB/s} \approx 1.7$ s. A non-repeating sequence of up to
about 1.7 s, i.e. $2.7 \times 10^{8}$ samples, could even be preloaded and played without streaming at all (Figure 34). The DDR3
is shared with acquisition if both run at once, so the memory bandwidth budget has to include both. The FIFO has to""",
    r"""For Linux scheduling latencies of 10 ms or more, the FIFO belongs in DRAM on the FPGA side. The S models are DHO900
models, which carry two DDR3 chips beside the acquisition chip; the stock image leaves them unused, and the
maintainer's own image wrote their 512 MiB at 2.5 GB/s (Section 6.1). They buffer
$512\ \text{MiB} / 312.5\ \text{MB/s} = 536.9\ \text{MB} / 312.5\ \text{MB/s} \approx 1.7$ s. A non-repeating
sequence of up to about 1.7 s, i.e. $2.7 \times 10^{8}$ samples, could even be preloaded and played without streaming
at all (Figure 34). The acquisition chip also holds 512 MiB, but the stock memory interface reaches only 256 MiB of
it, 0.86 s at this rate (Section 6.1). If acquisition writes into the same memory as the FIFO, as the maintainer's
ring buffer does, the memory bandwidth budget has to include both. The FIFO has to""",
    "The 0.1.15 '512 MiB' was the acquisition chip, whose upper half mirrors the lower (msg6410313; #533; dekajoule "
    "horizontal-config.md 1.8), so it cannot be the source. The usable 512 MiB on an S model is the PS-side pair "
    "(msg6412633; DHO914S/DHO924S are DHO900 models: DHO900 data sheet DSA37101-1110 p. 23 note [7]). Arithmetic: "
    "512 MiB = 536,870,912 B; 536.87e6/312.5e6 = 1.718 s ~ 1.7 s; samples 536,870,912/2 = 2.68e8 ~ 2.7e8. Acquisition "
    "chip under the stock interface: 256 MiB = 268,435,456 B; /312.5e6 = 0.859 s ~ 0.86 s. The ring buffer 'in that "
    "memory' is from msg6412633.")
fix("M3", r"""so longer Linux latencies need the FIFO in the FPGA-side DDR3, unless the driver keeps its transfers queued ahead;""",
    r"""so longer Linux latencies need the FIFO in the FPGA-side DDR3, where the 512 MiB of the DHO900's two extra chips, which every S model carries, last 1.7 s, unless the driver keeps its transfers queued ahead;""",
    "Figure 33 caption follows Section 5.5 (512 MiB / 312.5 MB/s = 1.7 s in the PS-side pair; see the M3 entry for "
    "Section 5.5).")
fix("M3", r"""The DAC's pins and clock routing are unknown and the host-to-card rate needs a test design; the note sizes the DDR3 FIFO from a 512 MiB measurement that Section 6.1 reports as a mirror, so the figure gives no size. Script:""",
    r"""The DAC's pins and clock routing are unknown and the host-to-card rate needs a test design. Script:""",
    "Figure 33 caption: the size question is settled (see the previous entry), so the sentence about the mirror goes.")
fix("M3", r"""The note gives up to about 1.7 s for 512 MiB, from the OOS 0.1.15 measurement whose upper half Section 6.1 reports as a mirror, so the figure gives no length. Script:""",
    r"""The 512 MiB of the DHO900's two extra DDR3 chips, which every S model carries, hold up to about 1.7 s, $2.7 \times 10^{8}$ samples. Script:""",
    "Figure 34 caption: 536.87e6 B / 312.5e6 B/s = 1.72 s; 536.87e6/2 = 2.68e8 samples; memory per msg6412633.")
fix("M3", r"""| 512 MiB of unused DRAM written at 2.5 GB/s; 64 MiB captured bit-exact |""",
    r"""| 512 MiB of DRAM unused by the stock image, the DHO900's two extra chips, written at 2.5 GB/s; 64 MiB captured bit-exact |""",
    WHY3 + " The derived column (26.8 ms, 215 ms) is unchanged: 67.1e6/2.5e9 = 26.8 ms, 536.9e6/2.5e9 = 215 ms.")
fix("M3", r"""- *DDR3 controllers.* AMD's DS176 gives 14,016 LUTs and 9,019 flip-flops for a 72-bit DDR3 controller. A user report
  puts a ×16 controller at about 14 % of an XC7S50, i.e. 4,560 LUTs. The ×32 controller for the two extra chips is
  interpolated in data width, giving about 7,300 LUTs.""",
    r"""- *DDR3 memories.* AMD's DS176 gives 14,016 LUTs and 9,019 flip-flops for a 72-bit DDR3 controller. A user report
  puts a ×16 controller at about 14 % of an XC7S50, i.e. 4,560 LUTs, for the acquisition chip. The DHO900's two extra
  chips hang on the processing system's own 32-bit DDR interface, whose controller sits in the processing system with
  dedicated I/Os and shares the memory with the fabric through four high-performance AXI ports (DS190 v1.11.1,
  pp. 8 and 12; Section 6.1). An own image therefore needs no controller for them in the fabric, only write and read
  paths to those ports. What these paths cost has not been estimated; the budget holds their place with the
  7,300 LUTs that a ×32 fabric controller would take, interpolated in data width.""",
    "msg5480500 (aXit): the empty sites are 'specifically for the PS / ARM SoC part of the zynq chip'; fpga-image.md "
    "3.4: the FSBL configures the PS DDR controller for 32 bit. DS190 v1.11.1 p. 8: the PS's DDR controller has 'its "
    "own set of dedicated I/Os' and 'enables the processing system and the programmable logic to have shared access'; "
    "p. 12: 'The high-performance AXI ports provide access from the PL to DDR and OCM in the PS.' A fabric ×32 MIG for "
    "these chips is therefore not possible. No source gives the LUT cost of the HP-port paths, so no number is "
    "invented: the 7,300 LUTs (4,564 + 16/56 x (14,016 - 4,564) = 7,265) stay as a placeholder and every table and "
    "Figure 64 keep their values.")
fix("M3", r"""a ×16 DDR3 controller of about 4,560 LUTs and a ×32 controller of about 7,300 LUTs for the two extra DRAM chips.""",
    r"""a ×16 DDR3 controller of about 4,560 LUTs for the acquisition chip, and 7,300 LUTs, the size of a ×32 fabric controller, held for the path through the processing system to the DHO900's two extra DRAM chips.""",
    "Figure 55 caption follows the Section 5.8 bullet (DS190 pp. 8 and 12; msg5480500).")
fix("M3", r"""| Scope image (PCIe ×4, both DDR3 controllers, ADC, trigger, generator) |""",
    r"""| Scope image (PCIe ×4, both DDR3 memories, ADC, trigger, generator) |""",
    "The second memory is served by the PS's own controller (see the 'DDR3 memories' entry); numbers unchanged.")
fix("M3", r"""stock image drives only one of the two DDR3 controllers counted here;""",
    r"""stock image uses only one of the two DDR3 memories counted here;""",
    "Same wording change; the stock image uses only the acquisition chip (msg6410313, msg6412633).")
fix("M3", r"""Unlike the scope image above, the scope part leaves out the controller for
the two extra DRAM chips.""",
    r"""Unlike the scope image above, the scope part leaves out the path to
the two extra DRAM chips.""",
    "Same wording change (no fabric controller for the PS-side pair).")
fix("M3", r"""fumingcaps also pointed to two further DDR3 chips on the larger models that no
  firmware uses. The maintainer has since written to them with an own test image (Section 6.3).""",
    r"""fumingcaps also pointed to two further DDR3 chips on the larger models that no
  firmware uses, and the maintainer confirmed them as a memory apart from the acquisition chip (msg6410393). They are
  the DHO900's: a DHO800 has two empty sites there, wired to the Zynq's processing system and its built-in DDR
  controller, and a DHO914 carries three DDR3L chips (Section 6.2). The stock boot loader sets that interface up as
  32-bit DDR3-1066 with 14 row bits, i.e. 512 MiB, and the stock image does not use it (dekajoule
  `docs/protocols/fpga-image.md`, short answer item 2 and section 3.4). These are the 512 MiB that the maintainer's
  own test image wrote at 2.5 GB/s (Section 6.3). That rate fits the 32-bit bus, whose peak is
  $2 \times 533.3\ \text{MHz} \times 4\ \text{B} = 4.27$ GB/s, and exceeds the
  $2 \times 600\ \text{MHz} \times 2\ \text{B} = 2.4$ GB/s of the ×16 acquisition chip at the stock image's clock.
  The chips reported are 4 Gbit parts, so the pair holds 1 GiB, within the 1 GB that the processing system's
  controller addresses (DS190 v1.11.1, p. 8); whether an own boot image can reach more than the stock 512 MiB has
  not been tried.""",
    WHY3 + " Arithmetic: PS bus 2 x 533.3e6 x 4 B = 4.27e9 B/s (fpga-image.md 3.1/3.4: DDR_3x 533.3 MHz, 32 bit); "
    "acquisition chip 2 x 600e6 x 2 B = 2.4e9 B/s (600 MHz per fumingcaps msg6404027, as in Section 6.1; x16 per "
    "dekajoule docs/hardware/datasheets.md and the 22-pin interface of msg6410313). Capacity: 2 x 4 Gbit = 8 Gbit "
    "= 1 GiB (K4B4G1646E, msg5332838/msg5413268); DS190 p. 8: '1 GB address space using a single rank'.")
fix("M3", r"""- **Parts and architecture.** The teardown thread identified the parts in July 2023: the XC7Z015, one 4 Gbit DDR3L
  with two empty DRAM sites, and the RT8847IQ, the same ADC as in the DHO1000/4000 (Azusa, teardown thread
  msg4965292 and msg4965307). EEVblog's HDO4000 teardown photo shows two chips marked RT8847IQ on that board""",
    r"""- **Parts and architecture.** The teardown thread identified the parts of a DHO800 in July 2023: the XC7Z015, one
  4 Gbit DDR3L with two empty DRAM sites, which the poster guessed were for the DHO900, and the RT8847IQ, the same
  ADC as in the DHO1000/4000 (Azusa, teardown thread msg4965292 and msg4965307). On the DHO900 the sites are filled:
  a DHO914 carries three DDR3L chips, all K4B4G1646E (hacking thread msg5332838, February 2024), and a DHO814
  rebuilt as a DHO924 received three K4B4G1646E among its added parts (msg5413268, March 2024). EEVblog's HDO4000
  teardown photo shows two chips marked RT8847IQ on that board""",
    "msg4965292 (thread 'Rigol's New DHO800 Oscilloscope unbox & teardown', 17 Jul 2023): 'a 4Gbits ddr3l dram from "
    "gigadevice,and the two empty dram for DHO900?'. msg5332838 (13 Feb 2024): DHO914 'yes, 3* K4B4G1646E-BYMA'. "
    "msg5413268 (26 Mar 2024): DHO814 upgraded 'to DHO924 ... The memory chips installed were all three identical "
    "K4B4G1646E', list '3x K4B4G1646E-BMA'. The rest of the bullet is re-wrapped unchanged.")
fix("M3", r"""  - an unpopulated DRAM site seems to belong to the processing system.""",
    r"""  - the DHO800's unpopulated memory sites belong to the processing system, which therefore has no DDR memory on
    that model.""",
    "msg5480500 (aXit, 2 May 2024): 'The DHO800 unpopulated memory devices (orange) are specifically for the PS / ARM "
    "SoC part of the zynq chip' and 'there's no system memory on the DHO800 series'. The note's 'seems to' and the "
    "singular 'site' understate the post.")
fix("M3", r"""- **Memory:** the DHO900's 512 MiB of FPGA-side DRAM that the stock image does not use takes writes at the full ADC
  rate of 2.5 GB/s. A 64 MiB capture of a test pattern came back bit-exact.""",
    r"""- **Memory:** the DHO900's 512 MiB of FPGA-side DRAM that the stock image does not use takes writes at the full ADC
  rate of 2.5 GB/s. A 64 MiB capture of a test pattern came back bit-exact. This memory is the pair of extra DDR3
  chips on the processing system's DDR interface, not the acquisition chip (Section 6.1).""", WHY3)
fix("M3", r"""It first asks which models carry them and how
  they are wired. The MHO900 acquisition preview, pull request #575, carries the label "hold" and waits for the
  maintainer.""",
    r"""It first asks which models carry them and how
  they are wired. The posts of Section 6.2 answer both: the DHO900 models carry them, on the processing system's DDR
  interface. The MHO900 acquisition preview, pull request #575, carries the label "hold" and waits for the
  maintainer.""",
    "Issue #532 (GitHub API, created 2026-11-22, no comments): 'Before anything else: which models have the chips "
    "fitted (not yet verified on hardware); how they are wired to the FPGA.' Answered by msg4965292, msg5332838, "
    "msg5413268 (models) and msg5480500 (PS side). Not archived in sources/; fetched on 26 Nov.")

# ------------------------------------------------------------------ M4: PCIe lanes
fix("M4", r"""**What remains unknown:** the FPGA pins and the clock routing of the DAC, whether four PCIe lanes are routed, and
the actual host-to-card rate of the RK3399 root complex with a streaming driver. The first two can be read from the
unencrypted stock bitstream with a suitable bitstream database. The third needs a test design.""",
    r"""**What remains unknown:** the FPGA pins and the clock routing of the DAC, and the actual host-to-card rate of the
RK3399 root complex with a streaming driver. The first can be read from the unencrypted stock bitstream once a
bitstream database for the XC7Z015 exists (Section 5.6). The second needs a test design. The four lanes it can use
are wired: an own image trained Gen2 ×4 and streamed 752 MiB/s card-to-host (msg6412633).""",
    "msg6412633: 'With all four lanes (the board connects two more than stock uses), it reached Gen2 x4 and 752 MiB/s.' "
    "Sections 5.3, 5.5 (earlier paragraph) and 6.3 already report it, so the lane routing is no longer unknown. "
    "Section 5.6: no XC7Z015 database in openXC7 or F4PGA, hence 'once ... exists'.")

# ------------------------------------------------------------------ M5: XC7Z015 database
fix("M5", r"""Reading it requires a bitstream database for the
  XC7Z015 die of the Project X-Ray kind; I have not checked whether one exists. Tracing a BGA board by hand is not
  realistic.""",
    r"""Reading it requires a bitstream database for the
  XC7Z015 of the Project X-Ray kind. Neither the openXC7 nor the F4PGA database covers the part, and producing one
  means running Project X-Ray's fuzzers with Vivado (Section 5.6). Tracing a BGA board by hand is not realistic.""",
    "Section 5.6 (table read from the two repositories on 2026-11-22): openXC7 zynq7 covers 7z007s, 7z010, 7z020, 7z030, "
    "7z035, 7z045, 7z100; F4PGA 7z010, 7z020; no XC7Z015. Also removes the first person.")

# ------------------------------------------------------------------ M6: MHO900 port status
fix("M6", r"""dekajoule/oos has started a port to the
MHO900 series: the `mho-dev-1` to `mho-dev-7` tags boot and reach the FPGA and both ADCs, but have no acquisition yet.""",
    r"""dekajoule/oos is porting OOS to the
MHO900 series. Its test builds `mho-dev-1` to `mho-dev-7` boot and reach the FPGA and both ADCs. From `mho-dev-14`
on, the board measures, started by replaying each unit's own recording of the stock system's cold start, and by
`mho-dev-53` (24 November) several channels, peak detect, the logic analyser and both generators work on owners'
units. The JESD204 link and the ADC set-up are replayed rather than understood (Sections 6.3 and 7.1).""",
    "Section 7.1, 'State of the port' and the 2026-11-24 list (mho-dev-31 to mho-dev-53: several channels, offset, "
    "AC/GND, bandwidth limit, 50 ohm, peak detect, memory depths, counter, roll, LA, both generators, verified on owners' "
    "units); Section 6.3: first measurement 2026-11-22 (issue #4), mho-dev-29 one channel at every recorded scale. "
    "Section 9: mho-dev-53 dated 2026-11-24 22:06 +0100.")
fix("M6", r"""- **The MHO900 port** (dekajoule `mho-dev-*` tags, issues #4, #248, #491): the JESD204 link, the first record, the
  measured read rate over ×4, the identity of the "FMK230T" part and its tools, and anything on the Bode block at
  0x5000 (Section 7).""",
    r"""- **The MHO900 port** (dekajoule `mho-dev-*` tags, issues #4, #248, #491, pull request #575): the JESD204 link and the
  ADC set-up, which are replayed rather than understood, the ADC alignment measured at each start, the measured read
  rate over ×4, the identity of the "FMK230T" part and its tools, and anything on the Bode block at 0x5000
  (Section 7).""",
    "Section 8 still watched for 'the first record', which Sections 6.3 and 7.1 report (2026-11-22 onwards). The open "
    "points are those of Section 7.1: the XOR mask of the JESD204/ADC set-up and the per-start ADC alignment (0x1020). "
    "Same wrong fact as Section 2.1, so included in item 6.")

# ------------------------------------------------------------------ M7: segment time stamps
fix("M7", r"""Or it can come from the trigger timestamps of segmented memory, once those
are verified, which would allow phase-continuous stitching of short segments (Figure 17).""",
    r"""Or it can come from the trigger timestamps of segmented memory,
which count in 0.8 ns steps and are verified on the yottabyte unit (Section 2.3, item 7). They place every short
segment on one time axis, so that its phase follows from its time stamp and short segments can be stitched
phase-continuously (Figure 17). One step of 0.8 ns is $360° \times 1\ \text{MHz} \times 0.8\ \text{ns} = 0.29°$ of
a 1 MHz reference.""",
    "yottabyte docs/fork/specs/03-segmented-timestamps.md section 8 (unit 2026-11-13): 'the latch counts 0.8 ns ... the "
    "header stamp of segment k is the latch of segment k - 1 ... the unit captured all segments at N = 10, 100 and 1000 "
    "... The steps were 1.000 ms'; yottabyte docs/hardware/fpga.md: '1 ms trigger spacing read as 1 250 000 ticks', "
    "'Verified on the unit'. Arithmetic: 360 x 1e6 x 0.8e-9 = 0.288 deg.")
fix("M7", r"""which would allow phase-continuous stitching of short segments. Section 5.1 makes this conditional on the time stamps being verified, while Section 2.3 reports the 48-bit time stamp as verified on the yottabyte unit. Script:""",
    r"""which count in 0.8 ns steps and are verified on the yottabyte unit (Section 2.3, item 7), so that short segments can be stitched phase-continuously. Script:""",
    "Figure 17 caption follows the Section 5.1 text (03-segmented-timestamps.md section 8).")
fix("M7", r"""- **Hardware tests of the stock FPGA units:** the Bode I/Q unit (`09-bode-iq.md`), the position of the FIR relative
  to the decimator (`02-hires-fir.md`, test 4), hardware averaging (`01-hw-averaging.md`) and segmented memory with
  timestamps (`03-segmented-timestamps.md`). The yottabyte tree tracks the verification of FPGA units in its issue #121.""",
    r"""- **Hardware tests of the stock FPGA units:** the Bode I/Q unit (`09-bode-iq.md`), the position of the FIR relative
  to the decimator (`02-hires-fir.md`, test 4) and hardware averaging (`01-hw-averaging.md`). Segmented memory with
  timestamps (`03-segmented-timestamps.md`) works on the yottabyte unit (its section 8; Section 2.3, item 7). The
  yottabyte tree tracks the verification of FPGA units in its issue #121.""",
    "Section 8 listed the segmented time stamps among open hardware tests, the same conditional as Section 5.1; the "
    "spec's section 8 reports them run on the unit on 2026-11-13.")

# ------------------------------------------------------------------ M8: slow analog output
fix("M8", r"""   with today's write pause. Without the pause, the limit is the raw MMIO write time and the settling of the control
   DAC, neither of which is measured. The output gear must not change, because relay switching glitches and needs
   3 ms. This is enough for an $X$ output, or a slow servo (temperature, piezo drift; Figure 29), driven from the I/Q unit's
   roughly 1 kHz readings or from the software lock-in. It is not enough for a fast lock such as Pound–Drever–Hall.""",
    r"""   with today's write pause. The output cannot follow at that rate. The offset word sets the control voltage
   `Offsets` on the generator board's connector J1; OOS computes it with a factor of 0.11 instead of 1.1 when the ×10
   stage after the injection is in the path (`afg.md`, section 4.2). That voltage passes the offset injection of
   Section 5.11 (item 7), whose feedback pole at 3.96 Hz limits the output to about 4 Hz. A step of the word appears
   within about a millisecond at a fifth of its size, since U7's gain well above that pole is one instead of 5.02,
   and the rest follows with the time constant $40.2\ \text{k}\Omega \times 1\ \mu\text{F} = 40$ ms. The output gear
   must not change, because relay switching glitches and needs 3 ms. With the stock FPGA this output suits static
   offsets and levels that change slowly against 40 ms, such as a temperature set point (Figure 29) or an $X$ output
   with a time constant long against 40 ms, driven from the I/Q unit's readings or from the software lock-in. It is
   too slow for faster outputs and for a lock such as Pound–Drever–Hall. With own gateware the DAC codes carry such
   signals at full speed, and the offset path is best left to static offsets (Section 5.11).""",
    "Does the word drive that path? afg.md 4.2: 'The x10 stage sits after the offset injection: with bit 2 set the "
    "offset DAC is scaled by 0.11 instead of 1.1'; 5.2: offset_code from O' x (h ? 0.11 : 1.1); the generator board has "
    "one offset input, J1 pin 28 'Offsets' (AFG_DHO914S_V2.pdf). So yes. Circuit read from AFG_DHO914S_V2.pdf: R38 1 k "
    "and C62 1 uF at U7's + inputs; U7.1/U7.2 TP1282 non-inverting with R39/R40 10 k to ground, R41/R42 40.2 k and "
    "C63/C64 1 uF in feedback; R43/R44 10 ohm each into C65 10 uF + C66 1 uF; R45 10 + R46 249 ohm to the node. "
    "Arithmetic: DC gain 1 + 40.2/10 = 5.02; feedback pole 1/(2 pi x 40.2e3 x 1e-6) = 3.96 Hz, zero at 5.02 x 3.96 = "
    "19.9 Hz (gain -> 1 above it); input RC 1/(2 pi x 1e3 x 1e-6) = 159 Hz; smoothing 1/(2 pi x 5 x 11e-6) = 2.89 kHz. "
    "-3 dB of the whole path ~4.1 Hz; step: 1/5.02 = 20 % at once (settling with the 1 ms input RC), the rest with "
    "tau = R41 x C63 = 40.2 ms. Eq. (12)'s 5 kHz is the update rate only. The 'raw MMIO write time' sentence is dropped "
    "because the analog path, not the write rate, sets the bandwidth.")
fix("M8", r"""which gives about 5 kHz with today's write pause (Eq. 12); in DC mode the output spans ±2 V on the offset-only gear or ±5 V on the high gear, and the gear must not change, because relay switching glitches and needs 3 ms. The note finds it enough for an $X$ output or a slow servo, but not for a fast lock such as Pound–Drever–Hall. Sections 5.9 and 5.11 put a 4 Hz pole in the analog offset path; the note does not say whether that limits this output, so the figure leaves it out. Script:""",
    r"""which gives about 5 kHz of updates with today's write pause (Eq. 12). The word sets the generator board's `Offsets` voltage, and the offset injection's feedback pole at 3.96 Hz limits the output to about 4 Hz: a step appears at once at a fifth of its size and settles with a 40 ms time constant (Section 5.11). In DC mode the output spans ±2 V on the offset-only gear or ±5 V on the high gear, and the gear must not change, because relay switching glitches and needs 3 ms. It suits static offsets and slowly changing levels such as a temperature set point, not faster outputs or a lock such as Pound–Drever–Hall. Script:""",
    "Figure 29 caption follows the new Section 5.4 item 1 (same circuit values and arithmetic).")
fix("M8", r"""7. **The offset injection.** The `Offsets` voltage is filtered and amplified 5.02 times by both halves of a second
   TP1282 working in parallel (U7). Their feedback capacitors put a pole at 4 Hz. The result is smoothed by 11 µF
   behind 5 Ω and fed through 259 Ω (R45 + R46) into the node after the attenuators.""",
    r"""7. **The offset injection.** The `Offsets` voltage passes a low-pass of 1 kΩ and 1 µF (R38, C62), with its corner at
   $1/(2\pi \times 1\ \text{k}\Omega \times 1\ \mu\text{F}) = 159$ Hz, and is amplified $1 + 40.2/10 = 5.02$ times by
   both halves of a second TP1282 working in parallel (U7). Their feedback capacitors of 1 µF across 40.2 kΩ put a
   pole at $1/(2\pi \times 40.2\ \text{k}\Omega \times 1\ \mu\text{F}) = 3.96$ Hz, above which the gain falls from
   5.02 towards one. The result is smoothed by 11 µF behind 5 Ω, a corner at
   $1/(2\pi \times 5\ \Omega \times 11\ \mu\text{F}) = 2.9$ kHz, and fed through 259 Ω (R45 + R46) into the node
   after the attenuators.""",
    "Gives the component values behind the 4 Hz and 2.9 kHz that Sections 5.4, 5.9 and 5.11 use, read from "
    "AFG_DHO914S_V2.pdf (R38 1k, C62 1uF, R39 10k, R41 40.2k, C63 1uF, R43/R44 10 ohm, C65 10uF + C66 1uF, R45 10, R46 "
    "249). Arithmetic as in the Section 5.4 entry. 'falls towards one': non-inverting gain 1 + Z_f/R_g with "
    "Z_f = R41 || C63, so the gain is 5.02 at DC and 1 well above 19.9 Hz.")

# ------------------------------------------------------------------ M9: lanes per clock
fix("M9", r"""- **The resources suffice.** The stock data path processes several samples per clock: 4 lanes per clock according to
  the FIR's polyphase layout. A DDC at 1.25 GSa/s therefore needs a polyphase NCO and mixer. The mixer multiplies a""",
    r"""- **The resources suffice.** The FPGA receives several samples per clock: at 1.25 GSa/s the eight ADC cores deliver
  8 samples per 156.25 MHz clock. The stock FIR's polyphase layout has 4 branches (yottabyte `02-hires-fir.md`,
  section 1.3), so it either runs at twice that clock, 312.5 MHz, or sees at most half the full rate, for example
  behind the decimator; which of the two holds is not known. A DDC at 1.25 GSa/s therefore needs a polyphase NCO and
  mixer. The mixer multiplies a""",
    "02-hires-fir.md 1.3: 0x109c bits 31:30 'lane (polyphase branch) 0..3', 'the polyphase split of the 4-lane SPU data "
    "path (4 samples per clock)'. 1.25 GSa/s / 156.25 MHz = 8 samples per clock (Eq. 20; Section 5.14; yottabyte "
    "fpga.md: 156.25 MSa/s per core, one sample per core per 156.25 MHz clock). 4 per clock carries 1.25 GSa/s only at "
    "312.5 MHz (4 x 312.5e6 = 1.25e9); otherwise the FIR sees 625 MSa/s, e.g. after the decimator, whose position "
    "Section 2.3 item 5 calls unknown.")
fix("M9", r"""- **Clocking and deserialising** about 24 data lanes at an estimated 625 Mb/s each (15 Gb/s of 12-bit data spread
  over the lanes) with IDELAY and ISERDES calibration per lane. That is standard work for an FPGA engineer, but it is
  work.""",
    r"""- **Clocking and deserialising** the 28 LVDS lanes with IDELAY and ISERDES calibration per lane (`adc-spu-init.md`).
  The samples carry $1.25\ \text{GSa/s} \times 12\ \text{bit} = 15$ Gb/s. Spread over all 28 lanes that is
  $15\ \text{Gb/s}/28 = 536$ Mb/s each; at 625 Mb/s, four bits per 156.25 MHz clock, the samples fill 24 lanes and
  leave four for framing or extra bits. Which of the two holds is part of the lane protocol that has to be worked out.
  That is standard work for an FPGA engineer, but it is work.""",
    "dekajoule docs/protocols/adc-spu-init.md: 'Eye scan of the 28 LVDS lanes', delays buf[28], lanes 0-13 and 14-27; "
    "msg6412633: 'All 28 ADC lanes are captured'. No source gives the lane rate or format. Arithmetic: 1.25e9 x 12 = "
    "15e9 b/s; 15e9/28 = 535.7e6 -> 536 Mb/s; 4 bit x 156.25 MHz = 625 Mb/s; 15e9/625e6 = 24 lanes, leaving 4 of 28.")
fix("M9", r"""lanes deserialised with IDELAY and ISERDES at an estimated 625 Mb/s each,""",
    r"""the 28 lanes deserialised with IDELAY and ISERDES at 536–625 Mb/s each, by the unknown lane format,""",
    "Figure 19 caption follows the Section 5.3 bullet (536-625 Mb/s, 28 lanes).")
fix("M9", r"""analysis than Vivado. For links at 625 Mb/s per lane (DHO) or JESD204 at several Gb/s (MHO), that is the practical
risk. LiteScope, an open logic analyser that runs over PCIe or a UART, would take the place of Vivado's integrated
logic analyzer.""",
    r"""analysis than Vivado. For links at 536–625 Mb/s per lane (DHO) or JESD204 at several Gb/s (MHO), that is the
practical risk. LiteScope, an open logic analyser that runs over PCIe or a UART, would take the place of Vivado's
integrated logic analyzer.""",
    "Section 5.6 used the same 625 Mb/s; made to agree with Section 5.3 (15 Gb/s over 28 lanes = 536 Mb/s, or 625 Mb/s "
    "on 24 lanes).")

# ------------------------------------------------------------------ M10: 2.5GbE share
fix("M10", r"""port: its 248 MB/s of payload is 84 % of it. Two ways deliver it (Figure 51):""",
    r"""port: its 248.8 MB/s of frame data, status pixels included, is 85 % of it. Two ways deliver it (Figure 51):""",
    "What crosses the 2.5GbE port is the whole 16-bit frame data, status pixels included: 1920 x 1080 x 60 = "
    "124.416e6 pixel/s x 2 B = 248.83 MB/s (the RK3588 board 'drops the unused byte' of 373.2 MB/s BGR24 -> 248.8 MB/s). "
    "Port: 312.5 MB/s x 1448/1538 = 294.21 MB/s. 248.83/294.21 = 0.8458 -> 85 %. The 84 % came from the payload net of "
    "the 8 status pixels: 248.83 x 1912/1920 = 247.80 MB/s, /294.21 = 0.842. Section 5.7's RK3588 list already says "
    "'248.8 MB/s, 85 % of the port'.")
fix("M10", r"""the 16-bit variant's 248 MB/s is 84 % of the 294 MB/s that a 2.5GbE port carries,""",
    r"""the 16-bit variant's 248.8 MB/s, status pixels included, is 85 % of the 294 MB/s that a 2.5GbE port carries,""",
    "Figure 51 caption: same arithmetic, 248.83/294.21 = 84.6 % -> 85 %.")

# ------------------------------------------------------------------ M11: connector name
fix("M11", r"""**It is not a digital data path.** The generator only makes a voltage at the GI/GO BNC. To get data off the scope,
the paths are the 100 Mbit Ethernet (about 11.7 MB/s measured over SSH) and the USB ports. The front USB-A port sits
on the RK3399's DWC3 controller at fe900000, and its link speed is not documented. The OOS kernel has no driver for
USB network adapters (`CONFIG_USB_RTL8152` and `CONFIG_USB_USBNET` are off in `kernel/config`), so a gigabit USB
Ethernet adapter would need a kernel change.""",
    r"""**It is not a digital data path.** The generator only makes a voltage at the BNC `AFG OUT` on the rear panel (DHO900
data sheet DSA37101-1110, p. 20), which OOS's documents call GI/GO. To get data off the scope, the paths are the
100 Mbit Ethernet (about 11.7 MB/s measured over SSH) and the USB ports. The front USB-A port sits on the RK3399's
DWC3 controller at fe900000, and its link speed is not documented. The OOS kernel has no driver for USB network
adapters (`CONFIG_USB_RTL8152` and `CONFIG_USB_USBNET` are off in `kernel/config`), so a gigabit USB Ethernet adapter
would need a kernel change.""",
    "DHO900 data sheet DSA37101-1110, printed p. 20 (PDF p. 23), I/O table: 'AFG OUT[7] | Waveform Output | 1 on the "
    "rear panel, BNC connector'; note [7] (printed p. 23): only DHO914S and DHO924S have the AFG. OOS's 'GI/GO' is its "
    "own name: dekajoule afg.md title 'Built-in generator (AFG, \"GI/GO\" BNC, DHO924S)', the front key is 'GI' "
    "(frontpanel.md: 0x03 'GI (generator, AFG)', 'G1 (GI)'), the UI page 'Generator (GI/GO)'; no OOS document says the "
    "panel is printed GI/GO. Section 5.12 already uses `AFG OUT`. Paragraph re-wrapped, rest unchanged.")

# ------------------------------------------------------------------ M12: OOS read rate
fix("M12", r"""- **PCIe:** an own design trains Gen2 ×2 like stock and streams up to 575 MiB/s to the RK3399, against about
  200 MB/s for OOS today. With all four lanes, which the board wires although the stock image uses two, it trained
  Gen2 ×4 and reached 752 MiB/s. The limit then seems to lie on the RK3399's side.""",
    r"""- **PCIe:** an own design trains Gen2 ×2 like stock and streams up to 575 MiB/s to the RK3399. For comparison the
  post says that OOS reads "about 200 MB/s today", with no record size or method; the deep reads of 80 MB that the
  yottabyte fork measured on its DHO804 reach 280–340 MB/s (Section 2.3). With all four lanes, which the board wires
  although the stock image uses two, it trained Gen2 ×4 and reached 752 MiB/s. The limit then seems to lie on the
  RK3399's side.""",
    "msg6412633: 'Streaming to the RK3399 reached up to 575 MiB/s. For comparison, OOS reads about 200 MB/s today.' The "
    "post gives no record size or method. Section 2.3's 280-340 MB/s is yottabyte docs/hardware/fpga.md 'Throughput "
    "and what limits it': 4 ch, 10 M points, 80 MB per read, p50 236-283 ms, 'Measured on the unit (2026-11-15 and "
    "2026-11-16)'; that document's unit is 'a DHO804 with the stock FPGA image ... unless named otherwise'. "
    "80e6/0.283 = 283 MB/s, 80e6/0.236 = 339 MB/s.")
fix("M12", r"""   on the unit, i.e. 280 to 340 MB/s. Small batches are dominated by per-read cost: 775 kB took 8.6 ms. The link
   is not the limit: the rate is the same at 2.5 and 5 GT/s, and the authors attribute it to the XDMA driver pinning
   and mapping the user pages of every read. A persistent DMA mapping is an open improvement that could raise the
   rate (yottabyte `docs/hardware/fpga.md`, section "Throughput and what limits it").""",
    r"""   on the yottabyte fork's DHO804, i.e. 280 to 340 MB/s. Small batches are dominated by per-read cost: 775 kB took
   8.6 ms. The link is not the limit: the rate is the same at 2.5 and 5 GT/s, and the authors attribute it to the XDMA
   driver pinning and mapping the user pages of every read. A persistent DMA mapping is an open improvement that could
   raise the rate (yottabyte `docs/hardware/fpga.md`, section "Throughput and what limits it"). The maintainer's
   "about 200 MB/s" for OOS's reads comes without a record size or method (Section 6.3).""",
    "Names the unit of the 280-340 MB/s (yottabyte fpga.md header: 'Unless named otherwise the unit is a DHO804') and "
    "points to the other figure, so each number says what it is. Lines re-wrapped.")

# ------------------------------------------------------------------ M13: DHO804 module noise
fix("M13", r"""the work. It followed Mechatrommer's attempt to build a generator module for his DHO804 (Figure 77): the module worked but kept
5–10 mVpp of noise and crosstalk, which he blamed on his own switching regulators
([msg5635515](https://www.eevblog.com/forum/testgear/hacking-the-rigol-dho800900-scope/msg5635515/#msg5635515),
9 September 2024).""",
    r"""the work. It followed Mechatrommer's attempt to build a generator module for a DHO804 (Figure 77): the module worked
but kept 5–10 mVpp of noise and crosstalk, which Mechatrommer suspects comes from economising on the module's
switching regulators
([msg5635515](https://www.eevblog.com/forum/testgear/hacking-the-rigol-dho800900-scope/msg5635515/#msg5635515),
9 September 2024).""",
    "msg5635515 (Mechatrommer, 9 Sep 2024, fetched 26 Nov): 'yes its working but noise spec is not really nice ... "
    "i'm still at 5-10mVpp noise/crosstalk ... i might need to do total components reshuffling to move away smps noise "
    "... (i tried to be cheap on smps i think this is what shot me back)'. So it is the builder's suspicion ('i "
    "think'), about the module's own SMPS. DHO804 confirmed on the same page ('the aim is an upgrade from DHO804 to "
    "DHO924S'; ebastler: 'added the logic analyser port to his 804'). No gendered pronoun for the forum user.")
fix("M13", r"""It came during Mechatrommer's own generator module for a DHO804, which
  worked but kept 5–10 mVpp of noise and crosstalk from its switching regulators (msg5635515, 9 September 2024).""",
    r"""It came during Mechatrommer's work on a generator module for a DHO804,
  which worked but kept 5–10 mVpp of noise and crosstalk; Mechatrommer suspects the module's inexpensive switching
  regulators (msg5635515, 9 September 2024).""",
    "Section 6.2 stated the cause as fact; msg5635515 gives it as the builder's suspicion (see the previous entry).")
fix("M13", r"""which its builder blamed on the module's own switching regulators (Sections 5.11 and 6.2).""",
    r"""which its builder suspects comes from the module's inexpensive switching regulators (Sections 5.11 and 6.2).""",
    "Figure 77 caption attributed the same way (msg5635515).")
fix("M13", r"""the stock DDS and its 8192-entry table (Section 5.4), the DAC clock, and the layout and supplies, the problem that
stopped Mechatrommer's module. Rigol's figures may also just be cautious. The generator-to-ADC test of OOS already
shows −49 dBc harmonics and −46.5 dBc noise for generator and ADC together (Section 5.10), better than Rigol's figures
for the generator alone. Only a measurement with a spectrum analyser can settle it.""",
    r"""the stock DDS and its 8192-entry table (Section 5.4), the DAC clock, and the layout and supplies, which Mechatrommer
suspects in the home-built module of Figure 77. Rigol's figures may also just be cautious. The generator-to-ADC test
of OOS already shows −49 dBc harmonics and −46.5 dBc noise for generator and ADC together (Section 5.10), better
than Rigol's figures for the generator alone. Only a measurement with a spectrum analyser can settle it.""",
    "Same attribution in Section 5.11's conclusion: the post does not say the module was stopped (it 'is working', a "
    "third PCB revision waits to be populated) and gives the supplies as a suspicion. Lines re-wrapped.")

# ------------------------------------------------------------------ M14: project board
fix("M14", r"""  rules exclude vendor bitstreams, decompiled code, netlists and copied tables from pull requests and the thread. The
  goals are a persistence histogram in the FPGA, hardware min/max decimation, triggers evaluated on every sample,
  hardware averaging and high-resolution modes, and measurements without a round trip.
- *Its project board.* The [FPGA firmware](https://github.com/orgs/yottabytesolutions/projects/1) board lists ten
  items, all "Todo": the interface model, the memory timing budget, a capture-path simulation harness, the toolchain
  choice (vendor free edition or open toolchain), a reproducible bitstream build in CI, safe test loading with a way
  back, and then the four features.""",
    r"""  rules exclude vendor bitstreams, decompiled code, netlists and copied tables from pull requests and the thread. It
  lists what an open design could change: a persistence histogram in the FPGA, hardware min/max decimation, triggers
  evaluated on every sample, hardware averaging and high-resolution modes, measurements per acquisition without a
  round trip, and a clean, documented interface between FPGA and software. Its plan ends with the features one by
  one, "histogram first, then decimation, triggers, averaging".
- *Its project board.* The [FPGA firmware](https://github.com/orgs/yottabytesolutions/projects/1) board lists ten
  items, all "Todo": the interface model, the memory timing and bandwidth budget, a capture-path simulation harness,
  the toolchain choice (vendor free edition or open toolchain), a reproducible bitstream build in CI, safe test
  loading with a documented way back, and four features: the persistence histogram, min/max decimation for deep
  memory, trigger evaluation on every sample, and hardware averaging and high-resolution modes. The measurements
  without a round trip have no item of their own.""",
    "Not archived in sources/; fetched 26 Nov 2026 (public pages). Discussion #2 (ichnograph, Nov 17, 2026, 0 comments), "
    "'What an open FPGA design could change': persistence histogram; min/max decimation; triggers on every sample; "
    "'Averaging and high-resolution modes in hardware'; 'Measurements per acquisition without a round trip'; 'A clean, "
    "documented interface between FPGA and software'. Plan stage 4: 'Feature by feature: histogram first, then "
    "decimation, triggers, averaging.' Project board (embedded memex data, totalCount 10, all status 'Todo'): Model "
    "the FPGA interface the software uses today; Memory timing and bandwidth budget; Simulation harness for the capture "
    "path; Choose the FPGA toolchain; Reproducible bitstream build in CI; Safe test loading with a documented way back; "
    "Persistence histogram on the FPGA; Min/max decimation for deep memory; Trigger evaluation on every sample; "
    "Hardware averaging and high-resolution modes. So four board features = the first four goals; the round-trip "
    "measurements have no item.")
fix("M14", r"""its project board lists the interface model, the memory timing budget, a capture-path simulation harness, the toolchain choice, a reproducible bitstream build in CI and safe test loading with a way back, and then the features. The goals are a persistence histogram, hardware min/max decimation, triggers on every sample, hardware averaging and high-resolution modes, and measurements without a round trip; all ten items are Todo and no HDL is public (Section 6.3).""",
    r"""its project board lists the interface model, the memory timing and bandwidth budget, a capture-path simulation harness, the toolchain choice, a reproducible bitstream build in CI and safe test loading with a documented way back, and then four features: a persistence histogram, hardware min/max decimation, triggers on every sample, and hardware averaging and high-resolution modes. The discussion's further goal of measurements without a round trip has no item on the board; all ten items are Todo and no HDL is public (Section 6.3).""",
    "Figure 132 caption made exact with the board's ten item titles (see the previous entry).")


# ------------------------------------------------------------------ apply to a copy
text = orig
for k, f in enumerate(F):
    n = text.count(f["find"])
    if n != 1:
        raise SystemExit(f"entry {k} ({f['id']}): find occurs {n} times: {f['find'][:80]!r}")
    text = text.replace(f["find"], f["replace"], 1)

# every find must also have been unique in the original note (so the order does not matter for uniqueness)
for k, f in enumerate(F):
    if orig.count(f["find"]) != 1:
        raise SystemExit(f"entry {k}: not unique in the original")

# nothing else changed: rebuild by locating each find in the original and splicing
pos = []
for f in F:
    i = orig.index(f["find"])
    pos.append((i, i + len(f["find"]), f["replace"]))
pos.sort()
for (a0, a1, _), (b0, b1, _) in zip(pos, pos[1:]):
    assert a1 <= b0, "overlapping finds"
rebuilt, last = [], 0
for a, b, rep in pos:
    rebuilt.append(orig[last:a])
    rebuilt.append(rep)
    last = b
rebuilt.append(orig[last:])
assert "".join(rebuilt) == text, "sequential result differs from splice result"

# banned words and characters in the replacements
banned = ["earlier", " now ", "previously", "was wrong", "corrected", "revised", "the note does not say", " I ", " my ",
          "\\(", "\\)", "\\[", "\\]"]
for f in F:
    for w in banned:
        if w in f["replace"] and w not in f["find"]:
            print(f"WARNING {f['id']}: '{w}' in replacement")

# line lengths of the changed body lines (captions are single long lines and skipped)
new_lines = text.split("\n")
changed = set()
for f in F:
    for ln in f["replace"].split("\n"):
        changed.add(ln)
print("longest changed body lines:")
for ln in sorted((l for l in new_lines if l in changed and not l.startswith("*Figure") and not l.startswith("|")),
                 key=len, reverse=True)[:12]:
    print(len(ln), ln[:100])
import difflib
for l in difflib.unified_diff(orig.split("\n"), text.split("\n"), lineterm="", n=0):
    if l.startswith("+") and not l.startswith("+++") and not l.startswith("+*Figure") and not l.startswith("+|"):
        if len(l) - 1 > 119:
            print("LONG", len(l) - 1, l[:90])
print(len(F), "entries; note length", len(orig), "->", len(text), "; lines", orig.count("\n"), "->", text.count("\n"))

import os
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "main.json"), "w", encoding="utf-8") as fh:
    json.dump(F, fh, ensure_ascii=False, indent=1)
with open(os.path.join(os.path.dirname(os.path.abspath(out_dir)), "preview_main_after_fixes.md"), "w",
          encoding="utf-8") as fh:
    fh.write(text)
print("written")
