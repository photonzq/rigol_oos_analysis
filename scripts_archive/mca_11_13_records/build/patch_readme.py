"""One-off: update scripts_archive/README.md for Section 12's rise-time histograms: the flow diagrams' row (Sections 11
to 13 and the new numbers), the XRF budget's row, the equation numbers of mca_xrf_numbers.py, the records' row, and a
row for the new figure script. Writes to <out> only if README.md's SHA-256 starts with the given prefix.

Usage: python patch_readme.py <README.md> <sha prefix> <out>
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


text = swap(text,
            "and noise records of the terminated input without a pulser; for that note's Figures 7–29, 31–34, 36 and 37 |",
            "and noise records of the terminated input without a pulser; and, in the labelled layout with what each "
            "connection carries on its arrow, Section 11's pulse-shape methods (a template filter at every sample, a "
            "snippet stream to the host, the triggered dot-product engine, a noise-weighted energy filter, the rise time "
            "of the integrated pulse), Section 12's XRF inputs, the prefilter's designs PF1–PF4, rise-time "
            "discrimination with rise histograms in OOS (chosen) and a rise histogram in the gateware (rejected), the "
            "one-channel XRF image X1, and Section 13's single-channel analysers T1–T3; for that note's Figures 7–29, "
            "31–34, 36–45, 50–54 and 56–60 |")
text = swap(text,
            "| `mca_sca_xrf.py` | Resource counts of Section 13's single-channel-analyser mode and of Section 12's "
            "one-channel XRF image with the pulser, and their totals on the XC7Z015 |",
            "| `mca_sca_xrf.py` | Resource counts of Section 13's single-channel-analyser mode, of Section 12's "
            "one-channel XRF image with the pulser (its rise-time discrimination by the ratio of the height to the fast "
            "peak, with the peak in a second list-mode word for rise histograms), and of the rise histogram in the "
            "gateware that Section 12 rejects, and their totals on the XC7Z015 |")
text = swap(text, "the DP5's dead time and the PX5's chart (Eqs. 34-35)", "the DP5's dead time and the PX5's chart (Eqs. 35-36)")
text = swap(text,
            "the appliers of the note and of `flow_mca.py`'s changes, a PDF page locator (`build/`);",
            "the appliers of the note and of the changes to `flow_mca.py`, `mca_sca_xrf.py` and this index, a PDF page "
            "locator (`build/`);")
ANCHOR = "| `mca_clamp_figure.py` |"
i = text.index(ANCHOR)
j = text.index("\n", i) + 1
ROW = ("| `mca_rise_histogram_figure.py` | Figure 55 of the MCA plan: the ratio of design B's height to the fast filter's "
       "peak against the time over which the charge arrives (Eq. 33 without a flat top), for fast filters of 35 and "
       "100 ns, and the rms spread of the rise read back from that ratio (Eq. 34) for a step 30 times the fast "
       "filter's noise, with the best filter at each rise; checks of the text's examples, the inversion's round trip, "
       "the two regions' continuity and the least spread at a fast filter of half the rise | "
       "`../figures/mca_rise_ratio.png`, `.pdf` |\n")
text = text[:j] + ROW + text[j:]
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
