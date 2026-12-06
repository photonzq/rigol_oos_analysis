"""One-off: add the README rows of the Sections 11-13 scripts to the script archive's index, after the row of
archive_mca_noise_sources.py, only if the index's SHA-256 starts with the given prefix.

Usage: python readme_rows_mca.py <README.md> <sha prefix>
"""
import hashlib
import sys
from pathlib import Path

path, prefix = Path(sys.argv[1]), sys.argv[2]
data = path.read_bytes()
if not hashlib.sha256(data).hexdigest().startswith(prefix):
    raise SystemExit("index changed")
lines = data.decode("utf-8").split("\n")
anchor = [i for i, ln in enumerate(lines) if ln.startswith("| `archive_mca_noise_sources.py` |")]
assert len(anchor) == 1
P = "`MCA_implementation_plan.md`"
rows = [
    f"| `mca_flicker_weights.py` | Check runner for Section 11 of {P}, \"Noise that is not white\": least-squares weights "
    "from the full covariance of white plus $1/f$ noise against the trapezoid on the same samples (0.3, 1.6, 5.6 and "
    "10.9 % less variance at $f_c\\tau_r$ = 0.1, 0.3, 1 and 3), a baseline window three times longer, and the cusp "
    "against the triangle for a random walk (7.5 %, the ratio $2/\\sqrt3$); reproduces $c(0.25) = 3.32$ and the "
    "discrete trapezoid's variance of Eq. (6) | printed checks |",
    f"| `mca_shape_engine.py` | Resource count of Section 11's triggered dot-product engine, item by item with the rules "
    "of `dhr_budget.py`: the engine, the maximum tracker, gates in adder trees against DSP cascades, the rise-time block "
    "of the integrated pulse, and the one-channel totals with each | printed table and checks |",
    f"| `mca_sca_xrf.py` | Resource counts of Section 13's single-channel-analyser mode and of Section 12's one-channel "
    "XRF image with the pulser, and their totals on the XC7Z015 | printed table and checks |",
    f"| `mca_xrf_numbers.py` | Numbers of Section 12: the Fano limits at Mn Kα (Eq. 28), the DP5 prefilter's time constant "
    "and a reset's decay, the range each way in needs and the scope's share of the line (Eq. 29), resets and their "
    "lockout, the DP5's dead time and the PX5's chart (Eqs. 33-34), the input stage's corner on 50 mV/div | printed "
    "checks |",
    f"| `mca_prefilter_noise.py` | Check runner for Sections 11 and 12: the $1/f$ term against the rise time, a reset "
    "preamplifier's sawtooth through a high-pass (exact periodic solution), the pole-zero correction's factor on noise "
    "added after the high-pass (Eq. 31, also from discrete weights), the high-pass's time constant at high rates, the "
    "input stage's $1/f$ on 50 and 20 mV/div, and a Si-PIN at 25.6 µs behind each prefilter | printed checks |",
    f"| `mca_direct_estimators.py` | Check runner for Section 11, \"Taking the height more directly\": pulse-height "
    "readings as weight vectors (trapezoid, peak sample, gated integral of the high-passed pulse, semi-Gaussian "
    "CR-(RC)$^4$ and CR-RC read at their peaks), their noise for white noise at the preamplifier's output and their "
    "pile-up footprints, and the FAST SDD's line with each | printed table and checks |",
    f"| `mca_passive_prefilter.py` | Numbers of Section 12's passive prefilter (PF1): time constant, attenuation and the "
    "slow pole with the node's capacitance (Eq. 32), the second pole, the noise of its resistors, line widths with the "
    "scope's noise, reset currents and recovery, and the drift of the time constant | printed checks |",
    f"| `mca_clamp_choice.py` | The prefilter's clamp in Section 12: for one BAV99, two BAV99 as series pairs and two "
    "MMBT3904 as diodes, from the data sheets' typical curves, the node's capacitance and the slow pole, the edge, the "
    "conduction below the clamping level, and the height errors at 5.9 and 40 keV with and without the tails of "
    "$10^{6}$/s at 25 and 55 °C (node integrated with a stiff solver) | printed table and checks |",
    "| `mca_prefilter_signals.py` | Figure 46 of the MCA plan: one X-ray's step at a reset preamplifier's output, the "
    "pulse behind the analog high-pass, and the gateware's pole-zero correction and trapezoid with its two windows "
    "(synthetic traces) | `../figures/mca_prefilter_signals.png`, `.pdf` |",
    "| `mca_prefilter_schematic.py` | Figure 47 of the MCA plan: schematic of the passive prefilter on the scope's BNC, "
    "drawn with `schematic_style.py` | `../figures/mca_prefilter_passive.png`, `.pdf` |",
    "| `schematic_style.py` | Shared schematic style (schemdraw on one scale, a 6.5 in canvas, parasitics in grey), "
    "copied from the TIA notes | module |",
    f"| `archive_mca_11_13_sources.py` | Files the sources of Sections 11 to 13 of {P} under `sources/` (Amptek "
    "manuals and notes, XIA manuals, the dead-time paper, data sheets of the prefilter's parts, the PSD and Fano "
    "papers, Ortec's AN34), with their rows in `sources/MANIFEST.tsv` and `sources/README.md` | files under "
    "`../sources/` |",
    f"| `mca_11_13_records/` | The build of Sections 11 to 13 of {P}: the section builder and its diagram functions, the "
    "trial renderer, the dry run, the appliers of the note and of `flow_mca.py`'s changes, a PDF page locator "
    "(`build/`); and the scripts of the research for these sections, by topic (`agent_*`). Local folder paths are "
    "replaced by `<work dir>`, `<notes folder>` and `<home>` | records |",
]
lines[anchor[0] + 1:anchor[0] + 1] = rows
path.write_bytes("\n".join(lines).encode("utf-8"))
print("rows added:", len(rows), "; index now", hashlib.sha256(path.read_bytes()).hexdigest()[:12])
