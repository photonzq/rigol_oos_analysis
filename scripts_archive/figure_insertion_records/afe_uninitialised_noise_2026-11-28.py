"""What an uninitialised front end says about the noise: main note Sections 5.13 and 6.2, plus index rows (28 Nov 2026).

Run from the folder that holds OOS_lockin_watch.md:
    python afe_uninitialised_noise_2026-11-28.py <expected first 12 hex digits of the main note's SHA-256>
The main note is changed only when its hash matches. Each replaced block and each anchor must occur exactly once. The
new text is wrapped at the note's width (118 characters) without breaking inside $...$ math. Line endings are kept: the
main note and the scripts index use LF, sources/README.md uses CRLF. Prints the new hashes and the new text.
"""
import hashlib
import re
import sys
import textwrap

sys.stdout.reconfigure(encoding="utf-8")
expect = sys.argv[1]
W = 118


def sha12(b):
    return hashlib.sha256(b).hexdigest()[:12]


def wrap(text, first, rest):
    """Wrap one paragraph or list item; spaces inside $...$ do not break."""
    protected = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", "\x07"), text)
    lines = textwrap.wrap(protected, width=W, initial_indent=first, subsequent_indent=rest,
                          break_long_words=False, break_on_hyphens=False)
    lines = [ln.replace("\x07", " ") for ln in lines]
    for ln in lines[1:]:
        body = ln[len(rest):]
        assert not re.match(r"([-*+] |\d+[.)] )", body), f"a wrapped line would start a list: {ln!r}"
    return lines


def block(*parts):
    """parts: ("p", text) for a paragraph inside the list item, ("b", text) for a sub-bullet, ("", None) for a blank."""
    out = []
    for kind, text in parts:
        if kind == "p":
            out += wrap(text, "  ", "  ")
        elif kind == "b":
            out += wrap(text, "  - ", "    ")
        else:
            out.append("")
    return out


MAIN = "OOS_lockin_watch.md"
raw = open(MAIN, "rb").read()
if sha12(raw) != expect:
    sys.exit(f"main note hash {sha12(raw)} differs from {expect}; nothing changed")
lines = raw.decode("utf-8").split("\n")


def replace_span(first_start, last_text, new_lines):
    """Replace the lines from the one starting with first_start to the one equal to last_text (inclusive)."""
    starts = [i for i, s in enumerate(lines) if s.startswith(first_start)]
    assert len(starts) == 1, f"start {first_start!r} found {len(starts)} times"
    i = starts[0]
    ends = [k for k in range(i, min(i + 40, len(lines))) if lines[k] == last_text]
    assert len(ends) == 1, f"end {last_text!r} found {len(ends)} times after line {i + 1}"
    lines[i:ends[0] + 1] = new_lines
    return i


# 1. Section 5.13: the low-frequency bullet of the measured density.
s513 = (
    "*Below about 10 MHz the density rises.* It is 0.52 µV/√Hz at 10 MHz, 0.79 at 1 MHz, 2.0 at 100 kHz and about "
    "17 µV/√Hz at 10 kHz, the middle of a broad hump from 5 to 20 kHz. Whether this part follows the range, as noise "
    "made after the range gain would, needs a third range such as 100 mV/div. At 10 kHz the two ranges lie at −103 and "
    "−105 dBFS/Hz, which fits noise after the range gain, but the front end's $1/f$ noise alone explains the 1 mV/div "
    "value. Across the hump the 1 V/div density is 560 to 920 times the 1 mV/div one, close to the factor of 1000 "
    "between the ranges, but only 140 times at 1 kHz and 360 times at 50 kHz. In read-out codes, 7500 to a division, "
    "the two ranges meet at the hump's peak: "
    "$17.7\\ \\mu\\text{V}/\\sqrt{\\text{Hz}} \\times 7500/1\\ \\text{V} = 0.133$ and "
    "$20.6\\ \\text{nV}/\\sqrt{\\text{Hz}} \\times 7500/1\\ \\text{mV} = 0.155$ codes/√Hz at 10 kHz "
    "(`scripts_archive/density_ratio.py`). The chip's offset DAC is not the hump's source. Noise of a fixed number of "
    "DAC codes scales with the input path's volts per code, 1.70 mV on the path of 1 V/div against 61 µV on that of "
    "1 mV/div (CH3, OOS `docs/fork/afe-offset.md`), 28 times, and would put "
    "$17.7\\ \\mu\\text{V}/\\sqrt{\\text{Hz}}/28 = 0.63\\ \\mu\\text{V}/\\sqrt{\\text{Hz}}$ at 10 kHz on 1 mV/div, "
    "about 30 times the measured value. A capture with the front end left uninitialised would show whether the hump "
    "comes from the ADC side (Section 6.2). The front end also takes a different input path at each of 1 mV/div, "
    "100 mV/div and 1 V/div (Section 6.2), so 10 and 100 mV/div test two further paths. A forum user saw more "
    "low-frequency noise on CH1 than on CH2, nearer the chips' DC-DC converters (Section 6.2), so the channel measured "
    "matters as well."
)
i513 = replace_span(
    "- *Below about 10 MHz the density rises.*",
    "  chips' DC-DC converters (Section 6.2), so the channel measured matters as well.",
    wrap(s513, "- ", "  "),
)

# 2. Section 6.2: OOS's bus code, the two uninitialised states, norbert.kiszka's experiment, the tests.
p_bus = (
    "OOS drives the bus with its own code, `hal/src/dho/afe.rs`, described in `docs/protocols/afe-spi.md`, "
    "`afe-settings.md` and `cold-boot.md` (the same at commits 81158008 and 30b668a9, 25 and 28 November). It "
    "bit-bangs SPI mode 0 at about 100 kHz on seven RK3399 GPIOs, the pins of the SPI2 controller, with one chip select "
    "per channel. A write is 24 bits, an 8-bit register address followed by a 16-bit value. Only register 0 answers a "
    "read, with comparator and efuse bits, so OOS keeps a shadow copy of every register and always writes whole words. "
    "The init of a chip writes a 24-word table to registers 0x20 to 0x37, switches the chip's offset DAC on at "
    "mid-code (r27 bits 15 and 7, r28 = 0x8000), reads six factory trim words bit by bit from the chip's efuse and "
    "writes them to registers 0x2f to 0x34. The cold boot runs this init on all four chips and later their \"Hz "
    "enable\" (`cold-boot.md` section 4, steps 3 and 20). Everything else comes with the configuration of an enabled "
    "channel (`afe-settings.md` 3.1 and 5.1): the filter, the stage codes of the calibration record for the V/div, the "
    "outputs, the gear line, the zero and bandwidth trims and the offset DAC code. `oos-fpgad run` and `oos-ui --hw` "
    "configure the chips only with `--afe`, which the normal start-up passes (`boot/build-dev-image.sh`); without it, "
    "and on a channel that is switched off, a chip keeps whatever it was last given."
)
p_states = (
    "A chip that is not initialised can therefore be in one of two states. Before any write it holds its power-on "
    "values, which are unknown, since its registers cannot be read back. After the init and the Hz enable but without "
    "a configuration, its shadows are known (`afe-settings.md` 1.1): the mode bits are those of input paths 1 to 3, but "
    "r20 carries none of the codes that select one of them; the stage codes resemble the 100 mV/div row; the filter "
    "field holds (3, 3, 57), almost as open as OFF; no zero or bandwidth trims are applied; and OOS has not yet driven "
    "the gear line. In neither state is the gain from the BNC to the ADC known, and most likely it is low. A lower "
    "noise reading in such a state can therefore simply be a lower gain, whether it is read in codes or in volts "
    "converted with a V/div the chip is not set to. Only the noise referred to the input compares, that is the noise "
    "divided by the gain measured with a known signal in the same state."
)
b_norbert = (
    "With the stock driver of the bus not loaded (the `insmod spi2afe_gpio` line commented out), so that the chips "
    "stay in their power-on state, the noise became \"about 5 times smaller\" (msg5753905, 19 December 2024). He "
    "concluded that about 80 % of the noise comes from the front end and almost all of it from the chips' supply, and "
    "later put most of it in the chip's first stages and almost none in the ADC (msg6149721). A front end that passes "
    "little or nothing gives that factor: the ADC and its driver lie about 20 dB under the configured front end at "
    "0.5 mV/div and 8 dB under at 2 mV/div (OOS `docs/bandwidth-test.md`, Test A). On the user's unit the noise in "
    "read-out codes at 1 V/div, where the gain from the BNC is 1000 times lower, bounds that floor from above, and "
    "1 mV/div has 8 times as much at 30 MHz, "
    "$3.11\\ \\text{nV}/\\sqrt{\\text{Hz}} \\times 7500/1\\ \\text{mV} = 0.023$ against "
    "$0.385\\ \\mu\\text{V}/\\sqrt{\\text{Hz}} \\times 7500/1\\ \\text{V} = 0.0029$ codes/√Hz, and 7.8 times per sample, "
    "540 against 70 codes rms. The experiment thus shows that the front end dominates at small V/div. It cannot show "
    "which part of the front end, nor that the supply is the source, because without the gain the chip's own noise and "
    "the noise it takes from its supply go away together."
)
b_ch1 = (
    "CH1, nearer the two DC-DC converters that feed the chips through four inductors under the heatsink, shows much "
    "more low-frequency noise than CH2 (msg6150253)."
)
p_tests = (
    "Two measurements would settle what the uninitialised state says. A known sine through the uninitialised chip "
    "gives its gain, and with it the noise referred to the input. A capture with the chip uninitialised shows where "
    "the 5 to 20 kHz hump enters (Section 5.13): with the gain gone, it stays at the same number of codes only if it "
    "enters after the chip, at the ADC, its driver or their supply. Under OOS the second state is `oos-fpgad run` "
    "without `--afe` after a cold boot. The power-on state needs a boot without the init, which OOS always runs, or "
    "the stock system without the driver. OOS has `oos-hw afe-init` and `oos-hw afe-rd` but no command that writes "
    "one register, so stepping through the init needs a small addition."
)
new62 = ["  switch points, which every unit's `cal_vertical.hex` holds."] + block(
    ("", None), ("p", p_bus), ("", None), ("p", p_states), ("", None),
    ("p", "Two noise findings are norbert.kiszka's:"), ("b", b_norbert), ("b", b_ch1), ("", None), ("p", p_tests),
)
i62 = replace_span(
    "  switch points, which every unit's `cal_vertical.hex` holds. Two noise findings are norbert.kiszka's:",
    "    more low-frequency noise than CH2 (msg6150253).",
    new62,
)
out = "\n".join(lines).encode("utf-8")
open(MAIN, "wb").write(out)
print(MAIN, sha12(raw), "->", sha12(out), "| Section 5.13 bullet at line", i513 + 1, "| Section 6.2 block at line", i62 + 1)
print("\n".join(wrap(s513, "- ", "  ")))
print("\n".join(new62))


def edit_lines(path, eol, fn):
    data = open(path, "rb").read().decode("utf-8")
    ls = data.split(eol)
    fn(ls)
    new = eol.join(ls).encode("utf-8")
    open(path, "wb").write(new)
    print(path, sha12(data.encode("utf-8")), "->", sha12(new))


def snapshot_row(ls):
    hits = [i for i, s in enumerate(ls) if s.startswith("| `oos_dekajoule_81158008.zip` |")]
    assert len(hits) == 1
    old = "read for Sections 5.3 and 5.13 |"
    assert ls[hits[0]].count(old) == 1
    ls[hits[0]] = ls[hits[0]].replace(
        old, "read for Sections 5.3, 5.13 and 6.2 (its front-end files are unchanged at `30b668a9`, 28 Nov 2026) |")


edit_lines("sources/README.md", "\r\n", snapshot_row)


def script_rows(ls):
    def after(anchor, row):
        hits = [i for i, s in enumerate(ls) if s.startswith(anchor)]
        assert len(hits) == 1, f"anchor {anchor!r} found {len(hits)} times"
        assert row not in ls
        ls.insert(hits[0] + 1, row)

    after("| `noise_density_figure.py` |",
          "| `density_ratio.py` | Ratio of the digitized 1 V/div and 1 mV/div densities at chosen frequencies, against "
          "the ratios a noise source gives when it is the same in volts at the input (1), a fixed number of offset-DAC "
          "codes behind the input path (27.9) or a fixed fraction of full scale (1000); used for the main note's "
          "Sections 5.13 and 6.2 on 28 Nov 2026 | printed table |")
    after("| `survey_helpers/pdf_pages.py`, `survey_helpers/pdf_clip.py`, `survey_helpers/pdf_locate.py` |",
          "| `survey_helpers/zip_grep.py` | Searches the text members of a saved source archive for a regular "
          "expression without extracting it, with context lines (used on 28 Nov 2026 for OOS's front-end code behind "
          "Section 6.2) | printed matches |")
    after("| `figure_insertion_records/dho900_memory_chips_2026-11-28.py` |",
          "| `figure_insertion_records/afe_uninitialised_noise_2026-11-28.py` | Writes what an uninitialised front end "
          "says about the noise into the main note (Section 5.13, the low-frequency bullet; Section 6.2, OOS's bus code, "
          "the two uninitialised states, norbert.kiszka's experiment and the tests), with a hash guard and math kept on "
          "one line, and the matching index rows (28 Nov 2026) | edited note and indexes |")


edit_lines("scripts_archive/README.md", "\n", script_rows)
