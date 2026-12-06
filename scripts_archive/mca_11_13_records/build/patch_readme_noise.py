"""One-off: update scripts_archive/README.md for Section 12's revision with the measured noise density: rows for the two
new scripts, and the MCA plan's figure numbers that the new Figure 49 moves up by one. Writes to <out> only if
README.md's SHA-256 starts with the given prefix.

Usage: python patch_readme_noise.py <README.md> <sha prefix> <out>
"""
import hashlib
import sys
from pathlib import Path

src, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
raw = src.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"README.md changed: {sha[:12]}, expected {prefix}; nothing written")
text = raw.decode("utf-8")
crlf = "\r\n" in text
text = text.replace("\r\n", "\n")


def swap(t, old, new):
    assert t.count(old) == 1, (old[:70], t.count(old))
    return t.replace(old, new)


text = swap(text, "for that note's Figures 7–29, 31–34, 36–42, 44–46, 51–55 and 57–61 |",
            "for that note's Figures 7–29, 31–34, 36–42, 44–46, 52–56 and 58–62 |")
for name, old, new in (("mca_clamp_results_figure.py", 49, 50), ("mca_clamp_figure.py", 50, 51),
                       ("mca_rise_histogram_figure.py", 56, 57)):
    text = swap(text, f"| `{name}` | Figure {old} of the MCA plan", f"| `{name}` | Figure {new} of the MCA plan")
ANCHOR = "| `mca_dp5_converter_figure.py` |"
i = text.index(ANCHOR)
j = text.index("\n", i) + 1
ROWS = ("| `mca_xrf_measured_noise.py` | Section 12 with the scope noise density measured on the user's unit (main note "
        "Section 5.13): the passive prefilter's line widths (the PF1 table) and the table of a Si-PIN at 25.6 us behind "
        "high-passes with and without gain, with the plan's model and with the measured densities on the condition "
        "that the 1 V/div density is made after the range gain (the 1 V/div density times V/div added to the 1 mV/div "
        "one, as in the main note's Section 5.14), through the trapezoid, the pole-zero factor of Eq. 31 and the "
        "restorer; also CdTe, the FAST SDD behind the long network, and the rise of least share; reads "
        "`../runs/noise_density_digitized/` and imports `mca_passive_prefilter.py` and "
        "`noise_density_estimates.py` | printed checks |\n"
        "| `mca_xrf_measured_noise_figure.py` | Figure 49 of the MCA plan: the scope's share of an XRF line against the "
        "trapezoid's rise time behind the passive prefilter, with the plan's model and with the measured densities "
        "on that condition, for the FAST SDD on 50 and 20 mV/div and the Si-PIN behind the short and long networks; "
        "imports `mca_xrf_measured_noise.py` | `../figures/mca_xrf_measured_noise.png`, `.pdf` |\n")
text = text[:j] + ROWS + text[j:]
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
