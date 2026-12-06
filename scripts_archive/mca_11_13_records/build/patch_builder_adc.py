"""One-off: make build_r7.py from build_r6.py by adding Section 12's comparison of the DP5's and DP4's converters with
the scope's (a paragraph pair and a figure after the scope's share of the line), and the AD9236 in the PX5 table's
converter row.

Usage: python patch_builder_adc.py <build_r6.py> <build_r7.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text


def swap(t, old, new):
    assert t.count(old) == 1, (old[:80], t.count(old))
    return t.replace(old, new)


text = swap(text,
            r'''    ["Converter", "12 bit at 20 or 80 MHz behind an analog prefilter (PX5 data sheet, p. 2)",''',
            r'''    ["Converter", "an AD9236 (board photograph, DP5 User Manual, p. 2), 12 bit at 20 or 80 MHz behind an analog "
     "prefilter (PX5 data sheet, p. 2)",''')

ANCHOR = r'''        f"{NOISE_SENTENCE}"))
    P.append(W(
        "**XR1, straight into an input, DC coupled (limited).**'''
NEW = r'''        f"{NOISE_SENTENCE}"))
    P.append(W(
        "**The DP5's converter against the scope's.** The DP5 digitizes with an AD9236BRUZ-80, a 12-bit converter "
        "for 80 MSPS: the board photograph in the DP5 User Manual (p. 2; board DP5-Z01 Rev B0, dated 03/08 on its "
        "silkscreen) shows it marked AD9236 BRUZ-80 and #0724, and the PX5 has the DP5's converter and FPGA (PX5 User "
        "Manual Rev B2, p. 8). It runs at 80 MHz for the short peaking times, or at 20 MHz, the clock of the DP4 and "
        "the PX4 before it (the DP5 Product Migration Guide Rev B4 (2009), pp. 5 and 23). The DP4 carries an "
        "AD9235BRU-20, the 20 MSPS grade of the same family, and a Spartan-II XC2S150 marked 5C, the slower −5 speed "
        "grade in the commercial range of 0 to 85 °C junction temperature (Xilinx DS001 v2.9, p. 5), with 3,888 logic "
        "cells and 48 kbit of block RAM (its Table 1, p. 2), as read on a photograph of the DP4's board, which is not "
        "on file. The data sheets "
        "give the SNR at a −0.5 dBFS input: for the AD9236, 70.9 dB typical at 2.4 MHz and 25 °C and 68.6 dB "
        "guaranteed over temperature (Rev. C, Table 2, p. 4); for the AD9235-20, 70.8 dB typical and 70.0 dB "
        "guaranteed (Rev. D, Table 4, p. 5); both on the 2 V span that the DP5's 0–2 V uses. Referred to a "
        "full-scale sine, as the plan's dBFS are (Eq. (1)), the AD9236's noise per sample is "
        "$L_\\text{FS} = -(70.9 + 0.5) = -71.4$ dBFS, 0.39 LSB rms, or 11.6 bits of noise alone. Its Figure 12 "
        "(p. 11) keeps the SNR in dBFS flat from −30 to −0.5 dBFS, so the 0.5 dB carries over, and its input-referred "
        "noise of 0.28 LSB rms (Table 1, p. 3) with the quantization's $1/\\sqrt{12}$ LSB gives 71.1 dBFS, within "
        "0.3 dB. Its Figure 14 keeps the SNR within 0.4 dB from 1 to 80 MSPS, so the 20 MHz clock keeps the noise per "
        "sample and spreads it over a quarter of the band. By Eq. (9) that is "
        "$-71.4 - 10\\log_{10}(4\\times10^{7}) = -147.4$ dBFS/Hz at 80 MHz and "
        "$-71.4 - 10\\log_{10}(10^{7}) = -141.4$ dBFS/Hz at 20 MHz, and the AD9235-20 gives −141.3 dBFS/Hz. The four "
        "data sheets are filed in `sources/datasheets/`."))
    P.append(W(
        "By Eqs. (3) and (9) the line per full scale goes as $10^{L_d/20}$, so at equal use of the range two "
        "converters' shares of the line stand in the ratio $10^{\\Delta L_d/20}$. Against the DHO's −138.0 dBFS/Hz in "
        "the one-channel mode that is $10^{-9.4/20} = 0.34$ for the DP5 at 80 MHz, 0.44 at its guaranteed minimum, "
        "0.67 at 20 MHz and 0.68 for the DP4, with the Red Pitaya's −141.9 dBFS/Hz at 0.64 (Figure @fig:dp5adc). Per "
        "sample the DHO's channel is 21.4 dB noisier, 8.0 against 11.6 bits, and its 15.6 times faster sampling gives "
        "back $10\\log_{10}(1250/80) = 11.9$ dB of that against 80 MHz and 18.0 dB against 20 MHz. Both instruments "
        "put the largest X-ray at half the range, so the table's shares scale by these ratios: the FAST SDD's 12.7 eV "
        "at 1 µs on 50 mV/div would be 4.3 eV with the DP5's converter at 80 MHz, 0.06 % on the 126 eV line instead "
        "of 0.5 %, the Si-PIN's 9.2 eV would be 3.1 eV and the CdTe's 57 eV 19 eV "
        "(`scripts_archive/mca_dp5_converter_noise.py`). Two things flatter the DP5 here. The data sheets' figures "
        "are the converters' alone, and the DP5's prefilter, gain and offset amplifiers add noise that Amptek does "
        "not state, while the DHO's −50 dBFS per sample is measured on the whole channel, input stage included. And "
        "the ENOB of 11.5 bits that the AD9236's data sheet gives (Table 2, p. 4) counts harmonic distortion too, "
        "which in a spectrometer bends the energy scale, a fixed error that a calibration with several lines removes "
        "(Section 3), rather than widening the line. The dual AD9238, built on the AD9235's core (Rev. D, p. 16), "
        "gives the same 70.3 to 70.4 dB at 20, 40 and 65 MSPS (Table 2, p. 5). The DP5's converter is thus 9.4 dB "
        "quieter per hertz than the scope's channel, yet the scope's share adds 0.5 % to the FAST SDD's line at 1 µs "
        "and less to the others, so where the detector sets the line the better converter buys little."))
    P.append(R("![Figure @fig:dp5adc](figures/mca_dp5_converter.png)\n\n*Figure @fig:dp5adc. The noise density per "
               "full scale of the DHO in its three channel modes, the Red Pitaya and the converters of Amptek's DP4 "
               "and DP5 (Section 12), by Eq. (9), with the line each gives relative to the DHO's one-channel mode at "
               "equal use of the range on the top axis. The DHO and the Red Pitaya are measured (Section 3); the "
               "converters are the data sheets' typical SNR at −0.5 dBFS referred to full scale, with a bar to the "
               "minimum guaranteed over temperature (AD9236 Rev. C, Table 2, p. 4; AD9235 Rev. D, Table 4, p. 5); the "
               "noise of the DP4's and DP5's analog stages is not included. "
               "Script: `scripts_archive/mca_dp5_converter_figure.py`.*"))
    P.append(W(
        "**XR1, straight into an input, DC coupled (limited).**'''
text = swap(text, ANCHOR, NEW)
out.write_text(text, encoding="utf-8")
print("written", out)
