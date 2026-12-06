"""Schematic of the passive prefilter on the scope's input, for Section 12 of MCA_implementation_plan.md: the reset
preamplifier's 100 ohm output, the cable to the scope, and on the scope's BNC the series resistor R1, the
differentiating capacitor C1, the shunt resistor R2 and a BAV199 clamp, into the scope's 1 Mohm || 15 pF input. The
cable's capacitance and the clamp's and adapter's own capacitance are drawn in grey as parasitics. Values are those
of the FAST SDD's default network; the variants are in the plan's text. Drawn with schematic_style.py, the shared
schematic style copied from the TIA notes.

Usage: python mca_prefilter_schematic.py [output folder]   (default: the plan's figures folder)
"""
import sys
from pathlib import Path

import schematic_style as ss

OUT = Path(__file__).resolve().parent.parent / "figures"


def sheet():
    ss.configure()
    S = ss.Sheet()
    y0, yg = 0.0, -3.0
    # the preamplifier and its output resistor
    S.box(-3.4, -0.8, -0.7, 0.8, "Reset\npreamplifier")
    S.res((-0.7, y0), (1.3, y0), r"$R_\mathrm{out}$ 100 Ω", side="top")
    # the cable, with its capacitance as a parasitic
    S.wire((1.3, y0), (3.1, y0))
    S.dot((2.2, y0))
    S.cap((2.2, y0), (2.2, yg), "cable,\n100 pF/m", side="left", color=ss.PARASITIC)
    S.ground((2.2, yg), color=ss.PARASITIC)
    # the adapter on the BNC
    S.box(2.9, -4.05, 11.9, 1.25, color=ss.OPTIONAL, dashed=True)
    S.text((7.4, 1.37), "on the scope's BNC", ha="center", va="bottom", color=ss.OPTIONAL)
    S.res((3.1, y0), (5.1, y0), r"$R_1$ 1.0 kΩ", side="top")
    S.cap((5.1, y0), (7.1, y0), r"$C_1$ 330 pF", side="top")
    S.wire((7.1, y0), (12.4, y0))
    S.dot((7.9, y0))
    S.res((7.9, y0), (7.9, yg), r"$R_2$" + "\n9.09 kΩ", side="left")
    S.ground((7.9, yg))
    S.dot((9.1, y0))
    S.diode((9.1, y0), (9.1, yg))
    S.ground((9.1, yg))
    S.dot((9.9, y0))
    S.diode((9.9, yg), (9.9, y0))
    S.ground((9.9, yg))
    S.text((9.5, y0 + 0.42), "BAV199", ha="center", va="bottom")
    # the scope's input
    S.terminal((12.4, y0))
    S.box(12.8, -4.05, 17.5, 1.25)
    S.text((15.15, 1.37), "scope input", ha="center", va="bottom")
    S.wire((12.5, y0), (16.8, y0))
    S.dot((13.5, y0))
    S.res((13.5, y0), (13.5, yg), "1 MΩ", side="right")
    S.ground((13.5, yg))
    S.cap((16.8, y0), (16.8, yg), "15 pF", side="left")
    S.ground((16.8, yg))
    return S


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    S = sheet()
    w, h = S.save(out / "mca_prefilter_passive")
    print(f"saved {out / 'mca_prefilter_passive.png'}: drawing {w:.2f} in wide, canvas height {h:.2f} in")


if __name__ == "__main__":
    main()
