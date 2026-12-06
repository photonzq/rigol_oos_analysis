"""Build the fix lists that state the worst-case truncation spur of a sine table, 6.02 P - 3.92 dB, in the main note
(Eq. 21 with its derivation, Eq. 29, the captions of Figures 60 and 76, the predistortion paragraph's comparison), the
DDC plan (Section 2, the noise paragraph of Section 2, Step 3) and the lock-in plan (the table of error sources), on
the user's "Yes, all three" of 2026-11-27. The figures are checked by scripts_archive/dds_truncation_spurs.py.

Usage: python build_truncation_spur_fixes.py <notes folder> <out folder>
Writes main_spur.json, ddc_spur.json and lockin_spur.json for apply_text_fixes.py.
"""
import json
import sys
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2])


def read(name):
    return (root / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def fx(text, fid, find, replace, why):
    assert text.count(find) == 1, (fid, text.count(find), find[:70])
    return {"id": fid, "find": find, "replace": replace, "why": why}


WHY = ("worst case of phase truncation, 20 log10(pi / 2^(P+1)) = 3.92 - 6.02 P dB, for an increment halfway between "
       "two addresses; checked by scripts_archive/dds_truncation_spurs.py (P = 10, 12, 13, 14 within 0.002 dB)")

main = read("OOS_lockin_watch.md")
M = [
    fx(main, "S21",
       "in block RAM. Sixteen lookups per clock need eight dual-port tables, i.e. eight BRAM18 for 1024-entry tables. The\n"
       "spurs of a table addressed by $P$ phase bits lie at about\n"
       "\n"
       "$$\n"
       "\\text{SFDR}_\\text{NCO} \\approx 6.02\\,P\\ \\text{dB} = 60\\ \\text{dB for } P = 10,\\quad 72\\ \\text{dB for } P = 12 , \\tag{21}\n"
       "$$\n"
       "\n"
       "which is comparable to a 12-bit ADC's own spurs. ",
       "in block RAM. Sixteen lookups per clock need eight dual-port tables, i.e. eight BRAM18 for 1024-entry tables. A\n"
       "table addressed by $P$ phase bits truncates the accumulator's phase to those bits, and its largest spur appears\n"
       "when the phase increment falls halfway between two addresses. The truncated phase then lags the true one by 0 and by\n"
       "half an address step, $\\pi/2^{P}$ rad, in alternate samples. That alternating lag of $\\pm\\pi/2^{P+1}$ multiplies\n"
       "the slope of the sine and leaves one spur with an amplitude of $\\pi/2^{P+1}$ relative to the carrier, i.e.\n"
       "$20\\log_{10}(\\pi/2^{P+1}) = 3.92 - 6.02\\,P$ dB:\n"
       "\n"
       "$$\n"
       "\\text{SFDR}_\\text{NCO} = 6.02\\,P - 3.92\\ \\text{dB} = 56.3\\ \\text{dB for } P = 10,\\quad 68.3\\ \\text{dB for } P = 12 . \\tag{21}\n"
       "$$\n"
       "\n"
       "A simulation of an ideal table gives these values to 0.002 dB, and spurs 3 dB lower for an increment a quarter step\n"
       "off (`scripts_archive/dds_truncation_spurs.py`). That is comparable to a 12-bit ADC's own spurs.\n",
       WHY),
    fx(main, "F60", "(about 60 dB SFDR for 10 phase bits, Eq. 21)",
       "(56.3 dB SFDR for 10 phase bits in the worst case, Eq. 21)", WHY),
    fx(main, "S29",
       "$3.5\\times10^{-8}$ Hz. Two effects limit the purity of the sine. A table addressed by $P$ phase bits puts its\n"
       "truncation spurs at about $6.02\\,P$ dB below the carrier.\n"
       "The DAC's 14 bits set a quantisation noise floor at $6.02 \\times 14 + 1.76$ dB below full scale:\n"
       "\n"
       "$$\n"
       "\\text{SFDR}_\\text{table} \\approx 6.02\\,P\\ \\text{dB} = 78\\ \\text{dB}\\ (P = 13),\\ 84\\ \\text{dB}\\ (P = 14);\\qquad\n"
       "\\text{SNR}_\\text{DAC} = 86.0\\ \\text{dB} . \\tag{29}\n"
       "$$\n"
       "\n"
       "$P = 13$ is the stock 8192-entry table; $P = 14$ is a 4096-entry quarter-wave table, which fits in one BRAM36. The\n"
       "DAC itself limits before either: its data sheet gives an SFDR of 73–80 dBc for tones of 10–21 MHz and an SNR of\n"
       "70–77 dB at 125–165 MSa/s (Section 5.11).",
       "$3.5\\times10^{-8}$ Hz. Two effects limit the purity of the sine. A table addressed by $P$ phase bits puts its\n"
       "largest truncation spur $6.02\\,P - 3.92$ dB below the carrier, for a phase increment halfway between two addresses\n"
       "(Eq. 21). The DAC's 14 bits set a quantisation noise floor at $6.02 \\times 14 + 1.76$ dB below full scale:\n"
       "\n"
       "$$\n"
       "\\text{SFDR}_\\text{table} = 6.02\\,P - 3.92\\ \\text{dB} = 74.3\\ \\text{dB}\\ (P = 13),\\ 80.4\\ \\text{dB}\\ (P = 14);\\qquad\n"
       "\\text{SNR}_\\text{DAC} = 86.0\\ \\text{dB} . \\tag{29}\n"
       "$$\n"
       "\n"
       "$P = 13$ is the stock 8192-entry table; $P = 14$ is a 4096-entry quarter-wave table, which fits in one BRAM36. On\n"
       "the frequency grid $f = m\\,f_\\text{clk}/2^{P}$ the increment is a whole number of addresses, and the table adds no\n"
       "truncation spur. The DAC's data sheet gives an SFDR of 73–80 dBc for tones of 10–21 MHz and an SNR of 70–77 dB at\n"
       "125–165 MSa/s (Section 5.11). In the worst case the stock table therefore limits about as much as the DAC, and with\n"
       "the quarter-wave table the DAC limits.",
       WHY),
    fx(main, "F76", "a quarter-wave table in one BRAM36 with about 84 dB of table SFDR (Eq. 29)",
       "a quarter-wave table in one BRAM36 with a table SFDR of 80.4 dB in the worst case (Eq. 29)", WHY),
    fx(main, "PRE",
       "It also finds that the stock table's 13-bit address gives spurs, not harmonics, of up to −74 dBc for the worst phase\n"
       "increment, 4 dB above the estimate of Eq. (29), and none on that grid.",
       "It also finds, as Eq. (29) states, that the stock table's 13-bit address gives spurs, not harmonics, of up to −74 dBc\n"
       "for the worst phase increment, and none on that grid.",
       "the comparison with the old Eq. (29) value no longer applies once Eq. (29) states the worst case"),
]

ddc = read("DDC_and_hires_implementation_plan.md")
D = [
    fx(ddc, "D62",
       "Sine and cosine come from quarter-wave tables of 1,024 entries addressed by 12 phase bits, whose spurs lie about\n"
       "$6.02 \\times 12 = 72$ dB down (main note Eq. 21), below the ADC's own core spurs of −68 to −77 dBc (main note Section\n"
       "5.10).",
       "Sine and cosine come from quarter-wave tables of 1,024 entries addressed by 12 phase bits, whose largest truncation\n"
       "spur lies $6.02 \\times 12 - 3.92 = 68.3$ dB down in the worst case (main note Eq. 21), level with the strongest of\n"
       "the ADC's own core spurs, −68 to −77 dBc (main note Section 5.10).",
       WHY),
    fx(ddc, "D133", "the NCO's 72 dB set the spur-free range whenever a strong signal is present.",
       "the NCO's 68 dB in the worst case set the spur-free range whenever a strong signal is present.", WHY),
    fx(ddc, "D1739", "the NCO's\nspurs stay near 72 dB down;",
       "the NCO's\nspurs stay at least 68 dB down, the worst case of main note Eq. (21);", WHY),
]

lockin = read("Lockin_extref_implementation_plan.md")
L = [
    fx(lockin, "L499", "for $n \\ge 2$ spurs at −72 dBc |", "for $n \\ge 2$ spurs of up to −68 dBc |", WHY),
]

for name, items in (("main_spur.json", M), ("ddc_spur.json", D), ("lockin_spur.json", L)):
    (out / name).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(name, len(items), "fixes")
