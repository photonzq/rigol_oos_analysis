"""Main note, Section 5.13: the records of a DHO914S on every range (5 Dec 2026).

Step 1 (this script): checks that the note is the expected version, rewrites the three sentences that left the
ranges between and the hump's origin open, inserts noise914_block_2026-12-05.md after Figure 120's caption, and
writes ins_noise914_2026-12-05.json for insert_and_renumber_figures.py (step 2), which places the five figures after
the block's closing paragraph in the order of their first citation and renumbers the note's figures.

Usage: python build_noise914_2026-12-05.py <note.md> [--apply]
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = "66fec7b8cf37"

REPLACE = [
    ("  µV/√Hz at 10 kHz, the middle of a broad hump from 5 to 20 kHz. Whether this part follows the range, as noise made\n"
     "  after the range gain would, needs a third range such as 100 mV/div. At 10 kHz the two ranges lie at −103 and −105\n"
     "  dBFS/Hz, which fits noise after the range gain, but the front end's $1/f$ noise alone explains the 1 mV/div value.\n",
     "  µV/√Hz at 10 kHz, the middle of a broad hump from 5 to 20 kHz. At 10 kHz the two ranges lie at −103 and −105\n"
     "  dBFS/Hz, which would fit noise after the range gain, but the front end's $1/f$ noise alone explains the 1 mV/div\n"
     "  value, and the records on every range below show that this part does not follow the range: it is fixed in volts\n"
     "  at the input within each input path.\n"),
    ("  the measured value. A capture with the front end left uninitialised would show whether the hump comes from the ADC\n"
     "  side (Section 6.2). The front end also takes a different input path at each of 1 mV/div, 100 mV/div and 1 V/div\n"
     "  (Section 6.2), so 10 and 100 mV/div test two further paths. A forum user saw more low-frequency noise on CH1 than on\n"
     "  CH2, nearer the chips' DC-DC converters (Section 6.2), so the channel measured matters as well.\n",
     "  the measured value. The front end takes a different input path at each of 1 mV/div, 100 mV/div and 1 V/div\n"
     "  (Section 6.2), and the records below show the hump only on the paths from 100 mV/div up, scaled with each path, so\n"
     "  it does not come from the ADC side. A forum user saw more low-frequency noise on CH1 than on CH2, nearer the chips'\n"
     "  DC-DC converters (Section 6.2), so the channel measured matters as well; the records below are of CH1.\n"),
    ("  Two measurements would settle what the uninitialised state says. A known sine through the uninitialised chip gives\n"
     "  its gain, and with it the noise referred to the input. A capture with the chip uninitialised shows where the 5 to 20\n"
     "  kHz hump enters (Section 5.13): with the gain gone, it stays at the same number of codes only if it enters after the\n"
     "  chip, at the ADC, its driver or their supply. Under OOS the second state is `oos-fpgad run` without `--afe` after a\n",
     "  One measurement would settle what the uninitialised state says: a known sine through the uninitialised chip gives\n"
     "  its gain, and with it the noise referred to the input. Where the 5 to 20 kHz hump enters is already settled: the\n"
     "  records on every range in Section 5.13 show it only on the input paths from 100 mV/div up, fixed in volts at the\n"
     "  input within each path, so it enters in the front end, behind each path's divider, and not after the chip at the\n"
     "  ADC, its driver or their supply. Under OOS the second state is `oos-fpgad run` without `--afe` after a\n"),
]

CAPTIONS = {
    "n914dens": ("noise914_density_dbfs.png",
                 "Noise density per full scale of a DHO914S (CH1, 1.25 GSa/s, 50 Mpts, USB-PD supply) on 1 mV/div, "
                 "10 mV/div, 100 mV/div, 1 V/div and 10 V/div (Section 5.13), from the user's PSD viewer up to the "
                 "125 MHz bandwidth (dotted) and from the same estimator above it, against the −138.0 dBFS/Hz of "
                 "−50 dBFS per sample spread white to 625 MHz (dashed). The converter's floor near −143 dBFS/Hz is the "
                 "same on every range from 10 mV/div up and stays white to 625 MHz, with the cores' lines at multiples "
                 "of 156.25 MHz on it; the hump near 10 kHz is largest on 100 mV/div, the lowest range of its input "
                 "path, and absent on 10 mV/div; on 1 mV/div the input stage's 2.83 nV/√Hz falls off from about "
                 "177 MHz. Script: `scripts_archive/noise914_analysis.py`."),
    "n914ps": ("noise914_per_sample.png",
               "Noise per sample of the same DHO914S against the vertical scale (Section 5.13): the rms of the samples "
               "about their mean (circles), the density integrated from 1.79 kHz to 625 MHz (squares) and only to the "
               "125 MHz bandwidth (diamonds), and −50 dBFS per sample (dashed); triangles, the rms with a power bank as "
               "the supply on 1, 50 and 100 mV/div. The density accounts for the rms, and 53 to 88 % of it lies above "
               "125 MHz on the ranges from 10 mV/div up; below 5 mV/div the input stage's 40.9 µV rules. Script: "
               "`scripts_archive/noise914_analysis.py`."),
    "n914pb": ("noise914_powerbank.png",
               "Noise density of the same DHO914S with its USB-PD supply and with a power bank, on 1, 50 and 100 mV/div "
               "(Section 5.13). The power bank adds the same excess in volts, about 0.3 µV/√Hz from 3 to 10 kHz, on "
               "1 and 50 mV/div, which hides under the hump of 100 mV/div; above 10 MHz the two supplies agree to "
               "within 0.7 dB. Script: `scripts_archive/noise914_analysis.py`."),
    "n914lwr": ("noise914_linewidth_vs_range.png",
                "Line width that the DHO914S's noise leaves after the MCA plan's plain trapezoid (flat top a quarter "
                "of the rise, 3 MeV over 90 % of the range, USB-PD supply), from the trapezoid run over each record, "
                "against the vertical scale at rises of 0.468, 1 and 4.68 µs, the rises for 100 k/s and 10 k/s by "
                "the MCA plan's Eq. (10) and one between; dashed, −50 dBFS of white noise at the same rise (Section "
                "5.13). The highest range of input path 0, 50 mV/div, beats the white model at 0.468 and 1 µs and "
                "comes within 12 % of it at 4.68 µs; the lowest ranges of paths 1 to 3, 100 mV/div, 500 mV/div and 5 V/div, carry the hump. "
                "Script: `scripts_archive/noise914_analysis.py`."),
    "n914lwt": ("noise914_mca_linewidth.png",
                "Line width against the rise time of the MCA plan's plain trapezoid on five ranges of the DHO914S "
                "(flat top a quarter of the rise, 3 MeV over 90 % of the range, USB-PD supply), from the density "
                "times $|H|^{2}$ (lines) and from the trapezoid run over the records (circles at 0.1, 0.468, 1, 4.68 "
                "and 25.6 µs, within 1.6 % of the lines), against −50 dBFS of white noise (dashed) (Section 5.13). "
                "On 10 mV/div the line keeps narrowing; on 100 mV/div, 1 V/div and 10 V/div it widens beyond 0.3 to "
                "1.3 µs as the trapezoid reaches the hump near 10 kHz. Script: `scripts_archive/noise914_analysis.py`."),
}

ANCHOR = "at 100 kHz 138, 135 and 114 dB."


def main():
    note = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    text = raw.decode("utf-8")
    if "\r\n" in text:
        raise SystemExit("expected LF line endings")
    for old, new in REPLACE:
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"replacement found {n} times: {old[:80]!r}")
        text = text.replace(old, new)
    block = (HERE / "noise914_block_2026-12-05.md").read_text(encoding="utf-8")
    lines = text.split("\n")
    caps = [i for i, ln in enumerate(lines) if ln.startswith("*Figure 120. ")]
    if len(caps) != 1:
        raise SystemExit(f"Figure 120 caption found {len(caps)} times")
    i = caps[0]
    if lines[i + 1] != "" or not lines[i + 2].startswith("### 5.14"):
        raise SystemExit("unexpected text after Figure 120's caption")
    lines[i + 1:i + 1] = [""] + block.rstrip("\n").split("\n")
    text = "\n".join(lines)
    if text.count(ANCHOR) != 1:
        raise SystemExit("anchor not unique")
    items = [{"anchor": ANCHOR, "key": k, "image": f"figures/{img}", "caption": cap}
             for k, (img, cap) in CAPTIONS.items()]
    (HERE / "ins_noise914_2026-12-05.json").write_text(json.dumps(items, indent=1, ensure_ascii=False),
                                                      encoding="utf-8")
    for k, (img, _) in CAPTIONS.items():
        if not (note.parent / "figures" / img).exists():
            raise SystemExit(f"missing image {img}")
    print(f"three sentences rewritten; block of {len(block.splitlines())} lines inserted after line {i + 1}")
    if apply:
        note.write_bytes(text.encode("utf-8"))
        print("written; new sha", hashlib.sha256(text.encode("utf-8")).hexdigest()[:12])


if __name__ == "__main__":
    main()
