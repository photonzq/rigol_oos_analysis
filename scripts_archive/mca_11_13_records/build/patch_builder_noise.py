"""One-off: make build_r9.py from build_r8.py by revising Sections 11 and 12 for the scope noise density measured on the
user's unit (main note Section 5.13), on the condition that its 1 V/div part is made after the range gain, with the
plan's model kept beside it; and by stating the amplitudes and ranges behind the prefilter (user, 28 Nov 2026: "in the
rc preshaping filter design, what amplitude range is planned", then "revise the note").

Usage: python patch_builder_noise.py <build_r8.py> <build_r9.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text


def swap(t, old, new):
    assert t.count(old) == 1, (old[:90], t.count(old))
    return t.replace(old, new)


# Section 11: the noise-weighted filter against the measured density
text = swap(text,
            r'''"noise matters, by at most the 7.5 % of the electronic line that the cusp gains, and hardly against the scope's "
      "own $1/f$ noise. The long rise times''',
            r'''"noise matters, by at most the 7.5 % of the electronic line that the cusp gains, and hardly against the scope's "
      "own $1/f$ noise of the form of Eq. (6). The density measured on the user's unit on 1 V/div (main note Section "
      "5.13) has another form, rising below about 10 MHz to a hump near 10 kHz, which a trapezoid does not filter "
      "optimally; if the working ranges carry it (Section 10), the weights of Eq. (@eq:gls) from Step 0's records on "
      "those ranges are the filter for it, and what they gain over the trapezoid stays open until then. The long rise times''')

# Section 12: the white floor's share, with a pointer to the measured case
text = swap(text,
            r'''"for the FAST SDD on 50 mV/div at 1 µs, with the white −50 dBFS per sample of Eq. (1). In quadrature with "
        "126 eV that is 0.5 % more."))''',
            r'''"for the FAST SDD on 50 mV/div at 1 µs, with the white −50 dBFS per sample of Eq. (1). In quadrature with "
        "126 eV that is 0.5 % more. That is the white floor alone: the density measured on the user's unit on 1 V/div "
        "rises toward low frequencies (main note Section 5.13), which the prefilter's pole-zero correction raises "
        "further, and the network's table below gives the lines with it."))''')
text = swap(text,
            r'''"User Manual, Section 6.3, p. 14), and the share falls below 1 % of every line. "''',
            r'''"User Manual, Section 6.3, p. 14), and the white floor's share falls below 1 % of every line. "''')
text = swap(text,
            r'''"and its 5.1 eV on 20 mV/div becomes 6.2 eV (`scripts_archive/mca_prefilter_noise.py`). Whether the noise made "
    "after the range gain has a corner of its own is not known; with the same 0.57 MHz, the 12.7 eV would become "
    "21.7 eV, 1.5 % on the line.")''',
            r'''"and its 5.1 eV on 20 mV/div becomes 6.2 eV (`scripts_archive/mca_prefilter_noise.py`). On 1 V/div the user's "
    "measurement shows the noise rising below about 10 MHz to a hump of about 17 µV/√Hz near 10 kHz (main note "
    "Section 5.13); whether that part is made after the range gain, and so appears on these ranges in proportion, "
    "is open (Section 10), and the network's table below gives what it would do here.")''')

# the converter comparison's conclusion
text = swap(text,
            r'''"quieter per hertz than the scope's channel, yet the scope's share adds 0.5 % to the FAST SDD's line at 1 µs "
        "and less to the others, so where the detector sets the line the better converter buys little."))''',
            r'''"quieter per hertz than the scope's channel, yet with the white floor the scope's share adds 0.5 % to the "
        "FAST SDD's line at 1 µs and less to the others, so where the detector sets the line the better converter "
        "buys little. With the density measured on 1 V/div, if its low-frequency part is made after the range gain, "
        "the scope's share behind the prefilter at 1 µs is 59 eV on 50 mV/div, 10 % on the line (the network's table "
        "below), and that part, not the white floor, sets what the scope adds; the data sheets give no low-frequency "
        "noise for the DP5's converter or the Red Pitaya's to set beside it."))''')

# XR3: the detectors' ranges without gain
text = swap(text,
            r'''"SDD's 3.6 mV/keV need no gain, as the table shows; the Si-PIN's 1 mV/keV and the CdTe's 0.8 mV/keV fit "
        "10 mV/div without gain, and gain after the high-pass helps them only at long peaking times, as the "
        "prefilter's designs below show (Figure @fig:xrf_prefilter)."))''',
            r'''"SDD's 3.6 mV/keV need no gain, as the table shows; the Si-PIN's 1 mV/keV fit 10 mV/div for X-rays up to "
        "40 keV and the CdTe's 0.8 mV/keV fit 20 mV/div up to about 137 keV and 50 mV/div up to 150 keV, without "
        "gain, and gain after the high-pass helps them only at long peaking times, and only while the scope's "
        "low-frequency noise is not made after the range gain, as the prefilter's designs below show "
        "(Figure @fig:xrf_prefilter)."))''')

# the amplitudes and ranges behind the network, after the signals' figure
text = swap(text,
            r'''"`scripts_archive/mca_prefilter_signals.py`.*"))
    P.append(W(
        "**The high-pass's time constant.**''',
            r'''"`scripts_archive/mca_prefilter_signals.py`.*"))
    P.append(W(
        "**The amplitudes behind the network.** The network passes each step at its gain, 0.848 for the FAST SDD's "
        "network with the clamp (below) and about 0.80 for the Si-PIN's and the CdTe's, and the autorange of Section 6 "
        "sets the range with the largest X-ray of interest at about half of it, as the DP5 does. For the FAST SDD, "
        "Mn Kα gives $21.2\\ \\text{mV} \\times 0.848 = 18.0$ mV at the node and 40 keV gives 0.122 V, which 50 mV/div, "
        "$8.74 \\times 50\\ \\text{mV} = 437$ mV full scale, holds at 28 %; at $10^{6}$ X-rays of 5.9 keV a second the "
        "tails add 0.063 V on average (the clamp's paragraph below). 20 mV/div, 175 mV, holds FAST SDD lines up to "
        "$0.5 \\times 175\\ \\text{mV}/(3.6 \\times 0.848\\ \\text{mV/keV}) = 29$ keV at half its range where the "
        "tails are small. A Si-PIN's 40 keV gives $40 \\times 1.0 \\times 0.80 = 32$ mV, 37 % of 10 mV/div's 87 mV. "
        "A CdTe's 122 keV gives $122 \\times 0.8 \\times 0.80 = 78$ mV, which 20 mV/div holds at 45 %, and 150 keV "
        "gives 96 mV, which takes 50 mV/div. Resets leave every range far behind: the clamp holds a FAST SDD's at "
        "about −0.72 V instead of −1.7 V, about 14 divisions from the baseline on 50 mV/div and 72 on 10 mV/div."))
    P.append(W(
        "**The high-pass's time constant.**''')

# the Si-PIN table at 25.6 us: its introduction, a column for the measured density, and what follows it
text = swap(text,
            r'''"restorer's corner of 100 Hz and of 1 kHz:"))''',
            r'''"restorer's corner of 100 Hz and of 1 kHz, and in the last column for the densities measured on the user's "
        "unit, scaled as in the main note's Section 5.14 on the condition that the 1 V/div part is made after the range "
        "gain (`scripts_archive/mca_xrf_measured_noise.py`):"))''')
text = swap(text, r'''"Input stage", "Both", "Both, if the floor had a 0.57 MHz corner"],''',
            r'''"Input stage", "Both", "Both, if the floor had a 0.57 MHz corner",
         "Measured densities, if made after the range gain"],''')
for old, new in (('"131 / 93", "207 / 148"]', '"131 / 93", "207 / 148", "409 / 396"]'),
                 ('"25 / 19", "39 / 31"]', '"25 / 19", "39 / 31", "103 / 101"]'),
                 ('"28 / 21", "161 / 115"]', '"28 / 21", "161 / 115", "395 / 385"]'),
                 ('"5.3 / 4.4", "29 / 23"]', '"5.3 / 4.4", "29 / 23", "96 / 95"]'),
                 ('"10.5", "–"]', '"10.5", "–", "69"]')):
    text = swap(text, old, new)
text = swap(text,
            r'''"own noise has a high corner, which Step 0 measures (Section 8). The input stage's $1/f$ noise is fixed in "''',
            r'''"own noise has a high corner, which Step 0 measures (Section 8). The density measured on 1 V/div is such a "
        "case if its low-frequency part is made after the range gain: the last column puts every variant near 100 eV "
        "or above, 96 eV with the gain and 103 eV without it behind 20 µs, since the gain lifts the pulses and the "
        "range together, and with the range the noise; the long high-pass then does the work, and the gain stage no "
        "longer pays for its board. The input stage's $1/f$ noise is fixed in "''')
text = swap(text,
            r'''"1.6 µs at high rates with rise times of 1 µs or less, 3.2 µs as the default, and 20 µs or longer, with gain, "
        "for rise times of tens of microseconds, the correction's $b$ calibrated for each, as the DP5's is."))''',
            r'''"1.6 µs at high rates with rise times of 1 µs or less, 3.2 µs as the default, and 20 µs or longer for rise "
        "times of tens of microseconds, with gain if Step 0 finds the scope's low-frequency noise fixed in volts, the "
        "correction's $b$ calibrated for each, as the DP5's is."))''')

# PF2: the gain board under the measured density
text = swap(text,
            r'''"time-constant paragraph above). Whether it is needed is for Step 0's noise spectrum on 10 mV/div to decide "''',
            r'''"time-constant paragraph above). With the densities measured on the user's unit, if the 1 V/div part is made "
      "after the range gain, the gain buys nothing, 96 eV against the passive network's 103 eV in the same table. "
      "Whether it is needed is for Step 0's noise spectrum on 10 mV/div to decide "''')

# PF1: the network table with the measured density, the model named, and what it does
text = swap(text,
            r'''"$R_2$ = 9.09 kΩ throughout and a restorer's corner of 100 Hz (`scripts_archive/mca_passive_prefilter.py`):"),''',
            r'''"$R_2$ = 9.09 kΩ throughout and a restorer's corner of 100 Hz (`scripts_archive/mca_passive_prefilter.py`); "
      "the last column takes instead the densities measured on the user's unit, on the condition that the 1 V/div "
      "part is made after the range gain (`scripts_archive/mca_xrf_measured_noise.py`):"),''')
text = swap(text, r'''"Network's noise", "Line with the scope"],''',
            r'''"Network's noise", "Line with the scope", "Line, measured density, if made after the range gain"],''')
text = swap(text, r'''"126 eV becomes 127.0 eV on 50 mV/div, 126.3 eV on 20 mV/div"],''',
            r'''"126 eV becomes 127.0 eV on 50 mV/div, 126.3 eV on 20 mV/div",
         "139.1 eV on 50 mV/div, 128.3 eV on 20 mV/div"],''')
text = swap(text, r'''"127.2 eV on 50 mV/div, 126.4 eV on 20 mV/div"],''',
            r'''"127.2 eV on 50 mV/div, 126.4 eV on 20 mV/div", "155.4 eV on 50 mV/div, 131.3 eV on 20 mV/div"],''')
text = swap(text, r'''"139 eV becomes 193.7 eV on 10 mV/div"],''',
            r'''"Si-PIN: 139 eV becomes 193.7 eV on 10 mV/div", "Si-PIN: 434.5 eV on 10 mV/div"],''')
text = swap(text, r'''"6.8 eV at 25.6 µs", "141.8 eV on 10 mV/div"],''',
            r'''"6.8 eV at 25.6 µs", "Si-PIN: 141.8 eV on 10 mV/div", "Si-PIN: 179.9 eV on 10 mV/div"],''')
text = swap(text, r'''W("The network therefore serves the FAST SDD at every peaking time,''',
            r'''W("On the plan's model the network therefore serves the FAST SDD at every peaking time,''')
text = swap(text, r'''"to 18 mV in $\\tau_s \\ln(0.72/0.018) = 3.7\\,\\tau_s$ on the slow pole $\\tau_s$ of the next paragraph, "''',
            r'''"to 18 mV in $\\tau_s \\ln(0.72/0.018) = 3.7\\,\\tau_s$ on the slow pole $\\tau_s$ of the clamp's paragraph below, "''')
text = swap(text,
            r'''"(DP5 User Manual, p. 16)."),
    W("**The clamp and the node's capacitance.**''',
            r'''"(DP5 User Manual, p. 16)."),
    W("**What the measured density does behind the prefilter.** With the densities measured on the user's unit, if the "
      "part measured on 1 V/div is made after the range gain, the scope's share grows severalfold, because the "
      "pole-zero correction raises the low frequencies, where that density rises, by "
      "$|P|^{2} = 1 + 1/(2\\pi f\\tau_d)^{2}$ (Eq. (@eq:pzk)), about 24 at 10 kHz with 3.34 µs. The FAST SDD's line "
      "at 1 µs then becomes 139 eV on 50 mV/div and 128 eV on 20 mV/div, 10 and 1.8 % more, and at 4 µs 193 and "
      "139 eV; the Si-PIN's at 25.6 µs becomes 180 eV behind the long network and 435 eV behind the short one "
      "(Figure @fig:xrfmeas). The share is least at short rises, near 0.5 µs for the FAST SDD, 53 eV on 50 mV/div, "
      "and near 1.2 µs for the Si-PIN, 41 eV, and three things lower it: the smallest range that holds the pulses, "
      "a longer network, whose pole-zero factor boosts the hump less, and a shorter peaking time. Behind the long "
      "network, 1.8 nF and 18.2 µs, the FAST SDD gives 135 eV at 1 µs and 142 eV at 4 µs on 50 mV/div, and 127.5 "
      "and 128.8 eV on 20 mV/div, but its tails' mean, "
      "$10^{6}\\ \\text{s}^{-1} \\times 21.2\\ \\text{mV} \\times 18.2\\ \\mu\\text{s} = 0.39$ V, keeps it to rates "
      "well below $10^{6}\\ \\text{s}^{-1}$ on those ranges. CdTe, whose line is 1.2 keV at 122 keV, widens by 3.7 % "
      "at 4 µs and 16 % at 25.6 µs behind the long network on 50 mV/div, and by 0.6 and 2.7 % on 20 mV/div "
      "(`scripts_archive/mca_xrf_measured_noise.py`). Which column applies is for a density recorded on 10 and "
      "50 mV/div, the ranges of this section, to decide (Section 10)."),
    R("![Figure @fig:xrfmeas](figures/mca_xrf_measured_noise.png)\n\n*Figure @fig:xrfmeas. The scope's share of "
      "an XRF line behind the passive prefilter and design B's pole-zero correction (Section 12), against the "
      "trapezoid's rise time, with a flat top of a quarter of the rise: dashed, the plan's model, the white floor of "
      "Eq. (1) after the range gain and the input stage with its corner of 0.57 MHz; solid, the densities measured on "
      "the user's unit (main note Section 5.13), on the condition that the 1 V/div part is made after the range gain. "
      "(a) FAST SDD behind the 3.3 µs network on 50 and 20 mV/div; (b) Si-PIN on 10 mV/div behind the 20 µs and the "
      "3.7 µs networks. Grey dotted: the shares that widen the detector's line by 1 % and by 10 %. "
      "Script: `scripts_archive/mca_xrf_measured_noise_figure.py`.*"),
    W("**The clamp and the node's capacitance.**''')
out.write_text(text, encoding="utf-8")
print("written", out)
