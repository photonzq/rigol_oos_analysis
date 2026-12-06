"""One-off: make build_r8.py from build_r7.py by adding the Red Pitaya's converter, the LTC2145-14, to Section 12's
comparison of converters (user, 28 Nov 2026: "compare with this on red pitaya", with the LTC2145-14 data sheet).

Usage: python patch_builder_ltc.py <build_r7.py> <build_r8.py>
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
            r'''-141.4$ dBFS/Hz at 20 MHz, and the AD9235-20 gives −141.3 dBFS/Hz. The four "
        "data sheets are filed in `sources/datasheets/`."))''',
            r'''-141.4$ dBFS/Hz at 20 MHz, and the AD9235-20 gives −141.3 dBFS/Hz. The data "
        "sheets are filed in `sources/datasheets/`."))''')
text = swap(text,
            r'''"back $10\\log_{10}(1250/80) = 11.9$ dB of that against 80 MHz and 18.0 dB against 20 MHz. Both instruments "
        "put the largest X-ray at half the range, so the table's shares scale by these ratios: the FAST SDD's 12.7 eV "''',
            r'''"back $10\\log_{10}(1250/80) = 11.9$ dB of that against 80 MHz and 18.0 dB against 20 MHz. The Red "
        "Pitaya's converter alone is quieter still. Red Pitaya names it as an LTC2145-14 (the STEMlab 125-14 hardware "
        "page, filed in `sources/web_pages/`), whose data sheet gives 73.1 dBFS typical at 5 MHz and 71.4 dBFS "
        "guaranteed at 70 MHz over temperature, at 125 MSa/s on the 2 V range (Rev. A, p. 5), the value that its "
        "transition noise of 1.25 LSB rms of 14 bits gives with the quantization (p. 4). By Eq. (9) that is "
        "$-73.1 - 10\\log_{10}(6.25\\times10^{7}) = -151.1$ dBFS/Hz, a line 0.22 times the DHO's and 0.66 times the "
        "DP5's at 80 MHz. The board measures 3.5 codes against the converter's 1.28, 8.7 dB more, or 9.2 dB by the "
        "0.45 mV reading of Section 3, so the Red Pitaya's input stage, not its converter, sets its −141.9 dBFS/Hz. "
        "The DP5 and the scope both put the largest X-ray at half the range, so the table's shares scale by these "
        "ratios: the FAST SDD's 12.7 eV "''')
text = swap(text,
            r'''"full scale of the DHO in its three channel modes, the Red Pitaya and the converters of Amptek's DP4 "
               "and DP5 (Section 12), by Eq. (9), with the line each gives relative to the DHO's one-channel mode at "
               "equal use of the range on the top axis. The DHO and the Red Pitaya are measured (Section 3); the "
               "converters are the data sheets' typical SNR at −0.5 dBFS referred to full scale, with a bar to the "
               "minimum guaranteed over temperature (AD9236 Rev. C, Table 2, p. 4; AD9235 Rev. D, Table 4, p. 5); the "
               "noise of the DP4's and DP5's analog stages is not included. "''',
            r'''"full scale of the DHO in its three channel modes, the Red Pitaya as measured and its converter alone, "
               "and the converters of Amptek's DP4 and DP5 (Section 12), by Eq. (9), with the line each gives "
               "relative to the DHO's one-channel mode at equal use of the range on the top axis. The DHO and the Red "
               "Pitaya are measured (Section 3); the converters are the data sheets' typical SNR referred to full "
               "scale, with a bar to the minimum guaranteed over temperature (AD9236 Rev. C, Table 2, p. 4; AD9235 "
               "Rev. D, Table 4, p. 5; LTC2145-14 Rev. A, p. 5, whose minimum is given at 70 MHz); the noise of the "
               "DP4's and DP5's analog stages is not included. "''')
out.write_text(text, encoding="utf-8")
print("written", out)
