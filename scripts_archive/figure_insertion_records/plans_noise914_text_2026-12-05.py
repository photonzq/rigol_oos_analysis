"""MCA and DDC plans: the sentences that depended on the ranges between 1 mV/div and 1 V/div, rewritten with the
DHO914S's records on every range (main note Section 5.13, Figures 124 and 125; 5 Dec 2026).

Each old text must occur exactly once in the file whose short hash is given; line endings are kept.
Usage: python plans_noise914_text_2026-12-05.py <folder with the notes> [--apply]
"""

import hashlib
import sys
from pathlib import Path

MCA = [
    (" The measurement covers 1 V/div. Whether the low-frequency part\n"
     "keeps its level in dBFS on the ranges between, as the white part does, needs a third range (Section 3).\n",
     " Records of a DHO914S on all\n"
     "thirteen ranges (main note Section 5.13, Figures 124 and 125) give on 1 V/div, behind the same correction, 0.93 keV\n"
     "at a rise of 1 µs, 1.16 keV at 4.68 µs and 2.10 keV at 25.6 µs, and show that the low-frequency part does not keep\n"
     "its level in dBFS: it is fixed in volts at the input within each of the front end's input paths, absent on 1 to\n"
     "50 mV/div and largest in dBFS on 100 mV/div, 500 mV/div and 5 V/div. At a rise of 1 µs the plain trapezoid then\n"
     "leaves 0.39 keV on 20 mV/div and 0.29 keV on 50 mV/div, at or below the white 0.35 keV, 0.50 keV on 2 V/div and\n"
     "0.66 keV on 10 V/div, but 3.38 keV on 100 mV/div, so pulses belong on the highest range of an input path.\n"),
    ("its corner is not known. Step 0's noise records add\n"
     "the ranges between (Section 8).\n",
     "its corner is not known. On the DHO914S's other ranges\n"
     "(main note Section 5.13) the hump sits only on the input paths from 100 mV/div up; 10 to 50 mV/div keep the input\n"
     "stage's $1/f$ noise, with which the plain trapezoid's line keeps narrowing, to 0.45, 0.21 and 0.14 keV at 25.6 µs on\n"
     "10, 20 and 50 mV/div.\n"),
    ("(`scripts_archive/noise_density_estimates.py`). The same unit's density on 1 V/div is measured too (the paragraph on\n"
     "noise that rises at low frequencies); 0.1 V/div is not.\n",
     "(`scripts_archive/noise_density_estimates.py`). The DHO914S recorded on every range (main note Section 5.13) has\n"
     "2.83 nV/√Hz with a corner of 0.51 to 0.69 MHz and 42.0 µV per sample on 1 mV/div, and through the plain trapezoid\n"
     "11.8 µV FWHM at a rise of 1 µs, 18.2 µV at 0.468 µs and 9.0 µV at 25.6 µs, 15.3 µV behind the pole-zero correction.\n"
     "Its input stage's noise stays at 21 to 27 nV/√Hz at 10 kHz up to 20 mV/div and equals the converter's share per\n"
     "sample at 4.2 mV/div.\n"),
    ("Section 5.13), so the factor of Eq. (7) does not arise there. Records with and without the 20 MHz bandwidth limit would\n"
     "still show whether that limit sits before the noise's source.\n",
     "Section 5.13), so the factor of Eq. (7) does not arise there. On the DHO914S the floor stays white to 625 MHz on every\n"
     "range from 10 mV/div up, while on 1 mV/div the input stage's noise falls off above about 177 MHz (main note Section\n"
     "5.13), so the chip's 125 MHz filter acts on the input stage and not on the floor. Records with and without the\n"
     "20 MHz bandwidth limit would still show whether that limit sits before the floor's source.\n"),
    ("noise lay between −48.7 and −53.6 dBFS on the ranges measured (main note Section 5.13), which would move every DHO\n"
     "entry below by a factor between 1.16 and 0.66.",
     "noise lay between −48.7 and −53.6 dBFS on the ranges measured (main note Section 5.13), which would move every DHO\n"
     "entry below by a factor between 1.16 and 0.66. On the DHO914S the rms per sample is −48.7 to −50.2 dBFS on 10, 20\n"
     "and 50 mV/div and on 1, 2 and 10 V/div, of which the cores' lines at multiples of 156.25 MHz, which no shaper\n"
     "passes, carry −52.5 to −53.8 dBFS (main note Section 5.13)."),
    ("- The scope's noise below 10 MHz on the ranges between 1 mV/div and 1 V/div, and drift. On 1 V/div the measured\n"
     "  density rises below about 10 MHz and has a hump near 10 kHz, which makes the best rise about 1 µs (Section 2); on\n"
     "  1 mV/div it follows the forum's corner near 0.57 MHz (Section 3). Whether the low-frequency part scales with the\n"
     "  range, as noise after the range gain would, needs a density at 0.1 V/div or another range between (Step 0,\n"
     "  check a).\n",
     "- Drift, and the noise of the other channels and units. The noise below 10 MHz is recorded on every range of a\n"
     "  DHO914S's CH1 (main note Section 5.13): the hump near 10 kHz is fixed in volts at the input within each input\n"
     "  path, absent on 1 to 50 mV/div and largest in dBFS on 100 mV/div, 500 mV/div and 5 V/div, and 1 mV/div follows\n"
     "  the forum's corner near 0.57 MHz. Whether the other channels, which a forum user found quieter than CH1 at low\n"
     "  frequencies, and other units match it, and how the offset drifts over seconds, are not measured (Step 0, check a).\n"),
    ("- Whether the 20 MHz bandwidth limit lowers the noise per sample (Step 0, check a); on 1 V/div the measured density\n"
     "  spreads to $f_s/2$ (Eq. 7).\n",
     "- Whether the 20 MHz bandwidth limit lowers the noise per sample (Step 0, check a); on the DHO914S the floor spreads\n"
     "  to $f_s/2$ on every range from 10 mV/div up (Eq. 7).\n"),
    ("- The input noise between 1 mV/div, where forum measurements give 3.16 nV/√Hz with a $1/f$ corner near 0.57 MHz,\n"
     "  and 0.1 V/div, where the −50 dBFS of Eq. (1) was measured: where the input attenuators switch, and so up to which\n"
     "  range the input stage's noise stays the same, which matters for small signals such as X-ray detectors (Section 3).\n",
     "- Whether other units switch their input paths at the same ranges as the DHO914S, between 50 and 100 mV/div, 200 and\n"
     "  500 mV/div, and 2 and 5 V/div (main note Section 5.13), which each unit's calibration record holds; up to 20 mV/div\n"
     "  its input stage's noise stays at 21 to 27 nV/√Hz at 10 kHz.\n"),
    ("to a hump near 10 kHz, which a trapezoid does not filter optimally; if the working ranges carry it (Section 10), the\n"
     "weights of Eq. (23) from Step 0's records on those ranges are the filter for it,",
     "to a hump near 10 kHz, which a trapezoid does not filter optimally. On the DHO914S the ranges from 100 mV/div up\n"
     "carry it and those up to 50 mV/div do not (main note Section 5.13); on ranges that carry it, the\n"
     "weights of Eq. (23) from Step 0's records on those ranges are the filter for it,"),
    ("shows the noise rising below about 10 MHz to a hump of about 17 µV/√Hz near 10 kHz (main note Section 5.13); whether\n"
     "that part is made after the range gain, and so appears on these ranges in proportion, is open (Section 10), and the\n"
     "network's table below gives what it would do here.\n",
     "shows the noise rising below about 10 MHz to a hump of about 17 µV/√Hz near 10 kHz (main note Section 5.13). The\n"
     "DHO914S recorded on every range shows that this part is not made after the range gain: 10 to 50 mV/div carry no\n"
     "hump, and their low-frequency noise is the input stage's $1/f$, 26 to 43 nV/√Hz at 10 kHz (main note Section 5.13).\n"
     "The network's table below gives what the opposite would do here, an upper bound that the DHO914S does not reach.\n"),
    ("a high corner, which Step 0 measures (Section 8). The density measured on 1 V/div is such a case if its low-frequency\n"
     "part is made after the range gain:",
     "a high corner, which Step 0 measures (Section 8). The density measured on 1 V/div would be such a case if its\n"
     "low-frequency part were made after the range gain, which the DHO914S's records rule out (main note Section 5.13):"),
    ("microseconds, with gain if Step 0 finds the scope's low-frequency noise fixed in volts, the correction's $b$",
     "microseconds, with gain where the input stage's noise matters, since on the DHO914S the low-frequency noise of\n"
     "10 to 50 mV/div is fixed in volts (main note Section 5.13), the correction's $b$"),
    ("network's 2 % (the table of the time-constant paragraph above). With the densities measured on the user's unit, if\n"
     "the 1 V/div part is made after the range gain, the gain buys nothing, 96 eV against the passive network's 103 eV in\n"
     "the same table. Whether it is needed is for Step 0's noise spectrum on 10 mV/div to decide (Figure 53).\n",
     "network's 2 % (the table of the time-constant paragraph above). With the densities measured on the user's unit, if\n"
     "the 1 V/div part were made after the range gain, the gain would buy nothing, 96 eV against the passive network's\n"
     "103 eV in the same table; the DHO914S's records rule that case out (main note Section 5.13), and its spectra on 10\n"
     "and 50 mV/div, recorded there, decide whether the board is needed once they are run through this network (Figure 53).\n"),
]

DDC = [
    ("  white noise by Eq. (6), are upper bounds below about 10 MHz on that range. The ranges between and the offset drift\n"
     "  are not measured; Step 0 of Section 7 adds them.\n",
     "  white noise by Eq. (6), are upper bounds below about 10 MHz on that range. On a DHO914S recorded on every range\n"
     "  (main note Section 5.13) the hump is fixed in volts at the input within each input path, absent up to 50 mV/div and\n"
     "  largest in dBFS on 100 mV/div, 500 mV/div and 5 V/div, so the highest range of a path is the quietest; the offset\n"
     "  drift is not measured, and Step 0 of Section 7 adds it.\n"),
]

FILES = [("MCA_implementation_plan.md", "d1be4520a29f", MCA), ("DDC_and_hires_implementation_plan.md", "bcc6dd9bb7fb", DDC)]


def main():
    folder = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    for name, expected, pairs in FILES:
        p = folder / name
        raw = p.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()[:12]
        if digest != expected:
            raise SystemExit(f"{name} is {digest}, expected {expected}: stop")
        crlf = b"\r\n" in raw
        text = raw.decode("utf-8").replace("\r\n", "\n")
        for old, new in pairs:
            n = text.count(old)
            if n != 1:
                raise SystemExit(f"{name}: found {n} times: {old[:80]!r}")
            text = text.replace(old, new)
        out = (text.replace("\n", "\r\n") if crlf else text).encode("utf-8")
        print(f"{name}: {len(pairs)} replacements, {'CRLF' if crlf else 'LF'}; new sha {hashlib.sha256(out).hexdigest()[:12]}")
        if apply:
            p.write_bytes(out)


if __name__ == "__main__":
    main()
