"""Build the find/replace list that adds the multichannel pulse-height analyser (MCA) of MCA_implementation_plan.md to
Own_images_organisation_plan.md as a feature image (user, 2026-11-27, through the lock-in session: "Yes, add it"):
the count of images and plan notes, the shared blocks it uses, its design points in the organisations of Section 2,
its 64-bit list-mode records, its test pulser on the DAC stage, its answer to the cores' offset pattern, its host
module, its directory in the code layout and its first steps. Every number is the MCA plan's (Sections 5 to 9).

Paragraphs whose lines grow are re-wrapped from the first changed line to their end at 117 columns, without breaking
an inline math span or a code span; list items are wrapped by hand. Only line breaks change besides the additions.

Usage: python build_org_mca.py <Own_images_organisation_plan.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_bytes().decode("utf-8")
assert "\r\n" not in note
NB = "⁠"
WIDTH = 117
KEEP = (r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)"
        r"|\d[\d.,]*(?:–\d[\d.,]*)? (?:%|MB/s)|\d[\d,]* × \d[\d,]*(?: bit)?)")
BAD_START = re.compile(r"^(?:[-*+] |#|>|\||\d+\. )")
WHY = "MCA added as a feature image (user: \"Yes, add it\"); numbers from MCA_implementation_plan.md Sections 5-9"


def wrap(text, indent=""):
    protected = re.sub(KEEP, lambda m: m.group(0).replace(" ", NB), text)
    lines = [ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=WIDTH, initial_indent=indent,
                                                          subsequent_indent=indent, break_on_hyphens=False,
                                                          break_long_words=False)]
    for ln in lines:
        assert len(ln) <= WIDTH + 1, (len(ln), ln)
        assert indent or not BAD_START.match(ln), ln
    return "\n".join(lines)


def para(fid, fragments):
    """Re-wrap a plain paragraph from the line of its first change to its end."""
    first = min(note.index(f) for f, _ in fragments)
    start = note.rindex("\n", 0, first) + 1
    end = note.index("\n\n", first)
    old = note[start:end]
    new = old
    for f, r in fragments:
        assert note.count(f) == 1 and old.count(f) == 1, (fid, f[:60])
        new = new.replace(f, r)
    return {"id": fid, "find": old, "replace": wrap(" ".join(new.split("\n"))), "why": WHY}


def fx(fid, find, replace):
    assert note.count(find) == 1, (fid, note.count(find), find[:60])
    for ln in replace.split("\n"):
        assert len(ln) <= WIDTH + 1, (fid, len(ln), ln)
    return {"id": fid, "find": find, "replace": replace, "why": WHY}


F = []
F.append(para("INTRO", [("the time tagger and the\nreal-time spectrum analyser, each planned in a note of its own.",
                          "the time tagger, the\nreal-time spectrum analyser and the multichannel pulse-height analyser "
                          "(MCA), each planned in a note of its own.")]))
F.append(para("NOTES", [("It collects what the four plan notes count for every",
                          "It collects what the five plan notes count for every"),
                         ("`RTSA_implementation_plan.md` and\n`Lockin_extref_implementation_plan.md`.",
                          "`RTSA_implementation_plan.md`,\n`Lockin_extref_implementation_plan.md` and "
                          "`MCA_implementation_plan.md`.")]))
F.append(fx("SIX", "Five images are planned, and most of their logic is the same in each.",
            "Six images are planned, and most of their logic is the same in each."))
F.append(fx("BLOCKS",
            "- **Our own blocks recur from plan to plan.** The basic preview scope (1,750 LUTs, 5.5 BRAM36) serves the DDC\n"
            "  receiver, the digitizer, the lock-in and the tagger. The stream formatter (1,000 LUTs, 2 BRAM36), the DAC output\n"
            "  stage (850 LUTs) and the AUX OUT modulator (100 LUTs) serve the DDC plan's images and the lock-in. The NCO, the\n"
            "  CIC and half-band chain, the rounding with its output FIFO and the sample counter appear in the DDC receiver, the\n"
            "  digitizer, the lock-in and the spectrum analyser's front end (DDC plan Sections 6.1 and 6.4; lock-in plan\n"
            "  Section 6; RTSA plan Section 3).\n",
            "- **Our own blocks recur from plan to plan.** The basic preview scope (1,750 LUTs, 5.5 BRAM36) serves the DDC\n"
            "  receiver, the digitizer, the lock-in, the tagger and the MCA, which counts it with 1,024 samples per channel\n"
            "  and 1.5 BRAM36. The stream formatter (1,000 LUTs, 2 BRAM36) and the DAC output stage (850 LUTs) serve the DDC\n"
            "  plan's images, the lock-in and the MCA, whose test pulser plays through the DAC stage, and the AUX OUT\n"
            "  modulator (100 LUTs) serves the DDC plan's images and the lock-in. The NCO, the CIC and half-band chain, the\n"
            "  rounding with its output FIFO and the sample counter appear in the DDC receiver, the digitizer, the lock-in\n"
            "  and the spectrum analyser's front end, and the MCA's front is a boxcar of one clock per channel (DDC plan\n"
            "  Sections 6.1 and 6.4; lock-in plan Section 6; RTSA plan Section 3; MCA plan Sections 5 and 7).\n"))
F.append(fx("RULES", "blocks ±30 % (DDC plan Section 6.1; tagging plan Section 6.1).",
            "blocks ±30 % (DDC plan Section 6.1; tagging plan Section 6.1; MCA plan Section 7)."))
F.append(para("FIT", [("and H2 at 78 %, and the DDC receiver with the digitizer",
                        "and H2 at 78 %, the MCA's M1, four channels with histograms of 4096 channels, at 63 % of the "
                        "LUTs and 71 % of the block RAM, and the DDC receiver with the digitizer"),
                       ("(DDC plan Section 6.4; RTSA plan Section 3; lock-in plan Section 6).",
                        "(DDC plan Section 6.4; RTSA plan Section 3; lock-in plan Section 6; MCA plan Section 7)."),
                       ("clocks), our services written once", "clocks), our services written once")]))
F.append(para("M5", [("keeps this option open for the combinations that fit, since the same\nfeature cores can be placed "
                       "together.",
                       "keeps this option open for the combinations that fit, since the same\nfeature cores can be placed "
                       "together. The MCA plan's M5 is one: four MCA channels in list mode beside the time tagger, so "
                       "that each pulse's energy and arrival time stand on one clock, fit at 74 % of the LUTs and 76 % "
                       "of the block RAM (MCA plan Section 7).")]))
F.append(fx("SIXREL", "With five images, that work would repeat five times per release.",
            "With six images, that work would repeat six times per release."))
F.append(para("BUILDS", [("Beside the scope, the tagger's T1 takes 77 % of the LUTs and the digitizer's\nS2 76 %, and",
                           "Beside the scope, the tagger's T1 takes 77 % of the LUTs, the digitizer's\nS2 76 % and the "
                           "MCA's M4, with two channels, 73 %, and"),
                          ("(tagging plan Section 6.2; DDC plan Sections\n6.2 and 6.5).",
                           "(tagging plan Section 6.2; DDC plan Sections\n6.2 and 6.5; MCA plan Section 7)."),
                          ("In a dedicated image the tagger's D2 takes 60 % and the lock-in's L1 69 %.",
                           "In a dedicated image the tagger's D2 takes 60 %, the lock-in's L1 69 % and the MCA's M1 63 %.")]))
F.append(fx("WORDSROW", "| Feature words | 64-bit words into the formatter | DDC 6.1, tagging 4, lock-in 6, RTSA 3 | — |",
            "| Feature words | 64-bit words into the formatter | DDC 6.1, tagging 4, lock-in 6, RTSA 3, MCA 6 | — |"))
F.append(para("WORDS", [("lock-in's output FIFO of 512 × 64 bit (lock-in plan Section 6) and the snapshot's",
                          "lock-in's output FIFO of 512 × 64 bit (lock-in plan Section 6), the MCA's list-mode records "
                          "of 64 bits, one per pulse with its time on the clock count, its height and its flags, through "
                          "a FIFO of 512 × 64 bit, 8 MB/s at a million pulses a second (MCA plan Sections 6 and 7), and "
                          "the snapshot's")]))
F.append(para("PULSER", [("on the models with a generator for the DAC and in the images that use AUX OUT.",
                           "on the models with a generator for the DAC and in the images that use AUX OUT. The MCA's "
                           "test pulser plays its pulses through the same DAC stage (MCA plan Section 6).")]))
F.append(para("CORES", [("The DDC chains place the offset pattern on the nulls of\ntheir first stage (DDC plan Section "
                          "3), and the tagger's code-density calibration\nabsorbs the cores' gains (tagging plan Section 7).",
                          "The DDC chains place the offset pattern on the nulls of\ntheir first stage (DDC plan Section "
                          "3), the tagger's code-density calibration\nabsorbs the cores' gains (tagging plan Section 7), "
                          "and the MCA's boxcar of one clock holds each of a channel's cores once per sample, so that what "
                          "the correction leaves of the offset pattern cancels in its trapezoid for any rise time and the "
                          "cores' gains average to one (Eq. 16 of the MCA plan, its Section 5).")]))
F.append(para("HOST", [("It only warns and never changes a range by itself.",
                         "It only warns and never changes a range by itself. The MCA's module builds histograms of any "
                         "size from the list-mode records, gates spectra by time and finds coincidences between "
                         "channels, and in its design point M5 with the tagger's tags, all in software (MCA plan "
                         "Sections 6 and 7).")]))
F.append(fx("LAYOUT",
            "features/rtsa/     front end, FFT engines, map engines, H formatter, traces, mask trigger\n"
            "images/            one top level per design point, e.g. tagger D2, lock-in L1, DDC receiver\n",
            "features/rtsa/     front end, FFT engines, map engines, H formatter, traces, mask trigger\n"
            "features/mca/      front boxcar, pole-zero corrected trapezoid, fast filter and pile-up, flat-top sample,\n"
            "                   baseline restorer, timers, histograms, list mode, test pulser\n"
            "images/            one top level per design point, e.g. tagger D2, lock-in L1, DDC receiver, MCA M1\n"))
F.append(fx("STEP1",
            "  the DDC plan's Step 1, the lock-in plan's Step 1 and the tagging plan's Step 1.\n",
            "  the DDC plan's Step 1, the lock-in plan's Step 1, the tagging plan's Step 1 and the MCA plan's Step 1.\n"))
F.append(fx("STEP0",
            "  - Bit-true NumPy models of every filter, run on records taken with the stock FPGA (DDC plan Step 0; tagging plan\n"
            "    Step 0; RTSA plan Step 0; lock-in plan Step 0).\n",
            "  - Bit-true NumPy models of every filter, run on records taken with the stock FPGA (DDC plan Step 0; tagging plan\n"
            "    Step 0; RTSA plan Step 0; lock-in plan Step 0; MCA plan Step 0, a software MCA on the stock FPGA's\n"
            "    frames, against which its blocks are simulated bit-exactly in its Step 1).\n"))

Path(sys.argv[2]).write_text(json.dumps(F, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(F), "fixes")
for f in F:
    if f["id"] in ("INTRO", "NOTES", "FIT", "M5", "BUILDS", "WORDS", "PULSER", "CORES", "HOST"):
        print(f"---- {f['id']}\n{f['replace']}")
