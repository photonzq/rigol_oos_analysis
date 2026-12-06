"""Index rows for the measured noise density of 28 Nov 2026: new rows for the digitizer, the estimates and the figure
script, and additions to the rows of mca_model.py, mca_noise_front.py and figure_insertion_records/.

Usage: python readme_rows_noise_density_2026-11-28.py <scripts_archive/README.md>
Each anchor must occur exactly once, or nothing is written. Line endings are kept.
"""
import sys

path = sys.argv[1]
NEW_ROWS = (
    "| `digitize_noise_density.py` | Digitizes a log-log noise-density plot drawn by matplotlib into one curve per pixel "
    "column: finds the axes frame, fits all gridlines of both log axes to position = a + s(m + log10 k) with outliers "
    "(a legend border) dropped, masks the legend by its black text, takes each curve by its colour and writes per column "
    "the band's centre, top and bottom and an 11-column running-median floor; `--check` draws the floors and decade lines "
    "on the image for comparison by eye (the user's plot of 28 Nov 2026, 1 mV/div and 1 V/div; axes fitted to 0.3 px) "
    "| csv per curve and a check image in `../runs/noise_density_digitized/` |\n"
    "| `noise_density_estimates.py` | Estimates from the digitized density for the main note's Sections 5.10, 5.13 and "
    "5.14 and the MCA plan's Sections 2 and 3: noise per sample and in the bands of a 100 MSa/s output in volts, dBFS and "
    "effective bits (floor over 11 and over 41 columns, and the raw band centre as brackets), narrow bands, the SNR in "
    "1 Hz at a lock-in's reference frequency, the boxcars of the high-resolution table through their |H|^2, the MCA "
    "trapezoid against its rise with the plan's white-plus-1/f model, the best rise, the ranges between under a stated "
    "scaling, and the repeat plot; plain checks of the integrators against closed forms; writes the trapezoid's noise "
    "against the rise for the MCA figures | printed list (saved as `../runs/noise_density_digitized/estimates_output.txt`); "
    "`../runs/noise_density_digitized/trapezoid_measured.csv` |\n"
    "| `noise_density_figure.py` | The main note's Figure 120: (a) the digitized densities at 1 mV/div and 1 V/div with "
    "the white level of -49.2 dBFS per sample and the MCA plan's 1 mV/div model, (b) the effective bits of a full-scale "
    "sine in a band from 0 to B against the white model of Eq. (33), with the boxcars of Section 5.14 and the 100 MSa/s "
    "output marked | `../figures/noise_density_measured.png`, `.pdf` |\n"
)
PAIRS = [
    ("| `hires_100msps_bits.py` |", NEW_ROWS + "| `hires_100msps_bits.py` |"),
    ("about a minute of run time; draws that note's Figures 1, 4 and 35 |",
     "about a minute of run time; draws that note's Figures 1, 4 and 35, Figure 1 with the curve of the density "
     "measured on 1 V/div from `../runs/noise_density_digitized/trapezoid_measured.csv` (left out if that file is "
     "missing; `figure_floor()` alone redraws it) |"),
    ("about ten seconds of run time; draws that note's Figures 2, 3, 5 and 6 |",
     "about ten seconds of run time; draws that note's Figures 2, 3, 5 and 6, Figures 2 and 3 with the density "
     "measured on 1 V/div from the same table as `mca_model.py` (in Figure 3 at the quietest rise the rate allows) |"),
    ("| `figure_insertion_records/` | The inputs of the flow-diagram insertion into the five notes,",
     "| `figure_insertion_records/` | The insertion of the main note's Figure 120, the measured noise density, on "
     "28 Nov 2026 (`noise_density_2026-11-28.json`; old Figures 120–159 became 121–160), the matching figure numbers "
     "in this index and two scripts (`renumber_refs_2026-11-28.py`), the MCA plan's citations of it by section in its "
     "running text (`mca_cross_refs_2026-11-28.py`) and these index rows (`readme_rows_noise_density_2026-11-28.py`). "
     "The inputs of the flow-diagram insertion into the five notes,"),
]
raw = open(path, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
text = raw.replace("\r\n", "\n")
for old, new in PAIRS:
    n = text.count(old)
    if n != 1:
        sys.exit(f"{old[:60]!r} found {n} times; nothing written")
    text = text.replace(old, new)
open(path, "wb").write(text.replace("\n", nl).encode("utf-8"))
print("written", path)
