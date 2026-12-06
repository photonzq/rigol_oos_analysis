"""One-off: update scripts_archive/README.md for Section 12's converter comparison: rows for the two new scripts, the
MCA plan's figure numbers that the new Figure 43 moves up by one, and the records' row. Writes to <out> only if
README.md's SHA-256 starts with the given prefix.

Usage: python patch_readme_adc.py <README.md> <sha prefix> <out>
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


text = swap(text, "for that note's Figures 7–29, 31–34, 36–45, 50–54 and 56–60 |",
            "for that note's Figures 7–29, 31–34, 36–42, 44–46, 51–55 and 57–61 |")
for name, old, new in (("mca_prefilter_signals.py", 46, 47), ("mca_prefilter_schematic.py", 47, 48),
                       ("mca_clamp_results_figure.py", 48, 49), ("mca_clamp_figure.py", 49, 50),
                       ("mca_rise_histogram_figure.py", 55, 56)):
    text = swap(text, f"| `{name}` | Figure {old} of the MCA plan", f"| `{name}` | Figure {new} of the MCA plan")
text = swap(text,
            "the appliers of the note and of the changes to `flow_mca.py`, `mca_sca_xrf.py` and this index, a PDF page "
            "locator (`build/`);",
            "the appliers of the note and of the changes to `flow_mca.py`, `mca_sca_xrf.py` and this index, a PDF page "
            "locator (`build/`); the reading of the converters' and the Spartan-II's data sheets for the comparison "
            "with the DP5 and the DP4, with its report and the readers' helper scripts (`agent_converters/`);")
ANCHOR = "| `mca_rise_histogram_figure.py` |"
i = text.index(ANCHOR)
j = text.index("\n", i) + 1
ROWS = ("| `mca_dp5_converter_noise.py` | Numbers of Section 12, \"The DP5's converter against the scope's\": the noise "
        "per sample and the noise density per full scale (Eq. 9) of the AD9236 in the DP5 at 80 and 20 MSa/s, the "
        "AD9235-20 in the DP4 and the AD9238 for reference, from the data sheets' SNR at -0.5 dBFS, against the DHO "
        "and the Red Pitaya; the line relative to the DHO at equal use of the range, and the converter's share for "
        "the detectors of the Eq. 29 table | printed checks |\n"
        "| `mca_dp5_converter_figure.py` | Figure 43 of the MCA plan: the noise density per full scale of the DHO in "
        "its three channel modes, the Red Pitaya, and the converters of the DP4 and DP5 with a bar to each data "
        "sheet's minimum over temperature, and the line relative to the DHO's one-channel mode on the top axis; "
        "imports `mca_dp5_converter_noise.py` | `../figures/mca_dp5_converter.png`, `.pdf` |\n")
text = text[:j] + ROWS + text[j:]
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
