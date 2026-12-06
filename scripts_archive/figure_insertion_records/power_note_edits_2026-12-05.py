"""Power_supply_noise_test_plan.md: second pass on the first draft (5 Dec 2026).

Cites the records and the forum posts directly instead of other notes, names the PD capture by its attachment,
replaces direct forum quotations by paraphrase, adds the step response of an undamped LC as Eq. (1) for the plug-in
and filter overshoot, and renumbers the later equations. Each old text must occur exactly once.
Usage: python power_note_edits_2026-12-05.py <note.md> [--apply]
"""

import sys
from pathlib import Path

EDITS = [
    ("  different ripple. The hump is fixed in volts at the input within each of the front end's input paths and absent on\n"
     "  1 to 50 mV/div (main note Section 5.13). Its source may still be inside the scope, for example its own\n",
     "  different ripple. In the records the hump is fixed in volts at the input within each of the front end's input\n"
     "  paths and absent on 1 to 50 mV/div (`runs/noise914_dho914s/noise914_table.json`, the density at 10 kHz per\n"
     "  range). Its source may still be inside the scope, for example its own\n"),
    ("40 MHz with a $1/f$ corner of 0.51 to 0.69 MHz, close to the 3.16 nV/√Hz and 0.57 MHz read from forum measurements\n"
     "on DHO804s with other supplies (MCA plan, Section 3). Nothing in the records points to the adapter as a source, but\n",
     "40 MHz with a $1/f$ corner of 0.51 to 0.69 MHz. Forum measurements on DHO804s with other supplies are close to it:\n"
     "−170 dBV/√Hz, 3.16 nV/√Hz, on 1 mV/div (EEVblog, \"Hacking the Rigol DHO800/900 scope\", TheoB, msg5798891), and two\n"
     "AC rms readings that put the $1/f$ corner near 0.6 MHz (EEVblog, \"Rigol DHO804 Test and Compare Thread\", Martin72,\n"
     "msg5241984 and msg5242371). Nothing in the records points to the adapter as a source, but\n"),
    ("adapter with a USB meter's PD listener (EEVblog, \"Powerbanks tested with DHO800/900\", Proxy64, msg5265987, 8 January\n"
     "2024, second attachment). The adapter offered five fixed objects,",
     "adapter with a USB meter's PD listener (EEVblog, \"Powerbanks tested with DHO800/900\", Proxy64, msg5265987, 8 January\n"
     "2024, the capture of the 65 W source, attachment 1974885). The adapter offered five fixed objects,"),
    ("DHO8XX/9XX Anyone?\", SP3TA, msg6062315), and 15 V throughout the boot on another bank (DaneLaw, msg5272560 in the\n"
     "power-bank thread).",
     "DHO8XX/9XX Anyone?\", SP3TA, msg6062315), and a steady 15 V from start to finished boot on another bank (DaneLaw,\n"
     "msg5272560 in the power-bank thread)."),
    ("PA-1600-07, rated 12 V 4 A at its output, whose USB-C plug carried 12 V with no negotiation (EEVblog, \"Rigol's New\n"
     "DHO800 Oscilloscope unbox & teardown\", Azusa, msg4965181, 17 July 2023, photo of the label; Fungus quoted in\n"
     "msg5060053: \"12V directly into a USB connector. No data lines, no negotiation.\"; faveri97, msg5074417). Rigol\n",
     "PA-1600-07, rated 12 V 4 A at its output, whose USB-C plug carried 12 V with no data lines and no negotiation\n"
     "(EEVblog, \"Rigol's New DHO800 Oscilloscope unbox & teardown\", Azusa, msg4965181, 17 July 2023, photo of the label;\n"
     "Fungus, quoted in msg5060053, with a photo of the plug; faveri97, msg5074417). Rigol\n"),
    ("QFN packages between the USB-C connector and the rest of the board, but not their markings. The forum thread in\n"
     "which a user asked about 20 V and 17.4 V batteries ends without anyone having run a DHO above about 16.8 V: \"20V\n"
     "will probably kill them\" (Fungus, msg5741307), \"probably nobody tested this scope with voltage higher than 16 V\"\n"
     "(norbert.kiszka, msg5741573), and one user runs a four-cell lithium-ion pack, at most 16.8 V, with the scope \"not\n"
     "broken at present\" (LEER333, msg5742261). No report of a DHO run at 20 V was found.",
     "QFN packages between the USB-C connector and the rest of the board, but not their markings. The forum thread\n"
     "in which a user asked about 20 V and 17.4 V batteries ends without anyone having run a DHO above about 16.8 V: one\n"
     "reply expects 20 V to kill the scope (Fungus, msg5741307), another doubts that anyone has tested it above 16 V\n"
     "(norbert.kiszka, msg5741573), and one user reports a four-cell lithium-ion pack, at most 16.8 V, without damage so\n"
     "far (LEER333, msg5742261). No report of a DHO run at 20 V was found."),
    ("20 V would put the input module 2 V above its operating range and exactly at its absolute maximum, with nothing\n"
     "left for the ringing of the cable's inductance against the module's ceramic input capacitors when a live supply is\n"
     "plugged in, which can overshoot well above the supply voltage, or for a supply's overshoot when its output is\n"
     "switched. The bench test should therefore run at 15.0 V, the voltage that the scope requests from a PD source, or at\n"
     "12 V, the voltage that Rigol specifies, and plug in with the supply's output off.",
     "20 V would put the input module 2 V above its operating range and exactly at its absolute maximum, with nothing\n"
     "left for overshoot. Plugging a live supply into the scope applies a voltage step $\\Delta V$ to the inductance $L$\n"
     "of the leads and cable in series with the capacitance $C$ at the scope's input. Without damping, the capacitor's\n"
     "voltage follows\n"
     "\n"
     "$$\n"
     "v_C(t) = \\Delta V\\,\\big(1 - \\cos(t/\\sqrt{LC})\\big) , \\tag{1}\n"
     "$$\n"
     "\n"
     "whose first peak is $2\\,\\Delta V$; resistance in the path and the losses of the capacitors lower it, by an amount\n"
     "that depends on parts of the scope's input that are not documented. Even a fraction of that overshoot on top of\n"
     "20 V exceeds the absolute maximum, and at 15 V the full bound of Eq. (1), 30 V, would exceed it too. The bench test\n"
     "should therefore run at 15.0 V, the voltage that the scope requests from a PD source, or at 12 V, the voltage that\n"
     "Rigol specifies, and plug in with the supply's output off, so that the supply's own ramp, over milliseconds, applies\n"
     "the voltage instead of a step."),
    ("V_\\text{th} = V_\\text{BUS}\\,\\frac{R_2}{R_1 + R_2} ,\\qquad R_\\text{th} = \\frac{R_1 R_2}{R_1 + R_2} , \\tag{1}",
     "V_\\text{th} = V_\\text{BUS}\\,\\frac{R_2}{R_1 + R_2} ,\\qquad R_\\text{th} = \\frac{R_1 R_2}{R_1 + R_2} , \\tag{2}"),
    ("V_\\text{CC} = V_\\text{th}\\,\\frac{R_d}{R_\\text{th} + R_d} . \\tag{2}",
     "V_\\text{CC} = V_\\text{th}\\,\\frac{R_d}{R_\\text{th} + R_d} . \\tag{3}"),
    ("For the 3.0 A advertisement, $R_\\text{th} = 10$ kΩ to $V_\\text{th} = 5.0$ V (Table 4-24). At $V_\\text{BUS} = 15.0$ V,\n"
     "Eq. (1) gives",
     "For the 3.0 A advertisement, $R_\\text{th} = 10$ kΩ to $V_\\text{th} = 5.0$ V (Table 4-24). At $V_\\text{BUS} = 15.0$ V,\n"
     "Eq. (2) gives"),
    ("the E24 series. Eq. (2) then gives", "the E24 series. Eq. (3) then gives"),
    ("(Figure 4) A divider", "(Figure 4) A divider"),
    ("(Eqs. 1 and 2), with a switch that leaves CC floating", "(Eqs. 2 and 3), with a switch that leaves CC floating"),
    ("k(f) = \\frac{V_\\text{CH1}(f)}{V_\\text{BUS}(f)} , \\tag{3}", "k(f) = \\frac{V_\\text{CH1}(f)}{V_\\text{BUS}(f)} , \\tag{4}"),
    ("S_\\text{pred}^{1/2}(f) = |k(f)|\\,S_\\text{BUS}^{1/2}(f) . \\tag{4}", "S_\\text{pred}^{1/2}(f) = |k(f)|\\,S_\\text{BUS}^{1/2}(f) . \\tag{5}"),
    ("If Eq. (4) accounts for the power bank's excess", "If Eq. (5) accounts for the power bank's excess"),
    ("a known ripple into VBUS through a coupling network; the ratio of the two tones is the coupling coefficient of\n"
     "Eq. (3).",
     "a known ripple into VBUS through a coupling network; the ratio of the two tones is the coupling coefficient of\n"
     "Eq. (4)."),
    ("but it needs care: the source steps VBUS from 5 V to 15 V during the negotiation, and an undamped LC rings on that\n"
     "step and can overshoot towards twice the step. The filter therefore needs a damping network",
     "but it needs care: the source steps VBUS from 5 V to 15 V during the negotiation, and an undamped LC rings on that\n"
     "step as Eq. (1) describes, up to $5\\ \\text{V} + 2 \\times 10\\ \\text{V} = 25$ V at its first peak, above the input\n"
     "module's absolute maximum. The filter therefore needs a damping network"),
    ("and the power bank with the earth link on and off, followed by the injection test of Eqs. (3) and (4) if the link\n"
     "changes nothing.",
     "and the power bank with the earth link on and off, followed by the injection test of Eqs. (4) and (5) if the link\n"
     "changes nothing."),
]


def main():
    p = Path(sys.argv[1])
    raw = p.read_bytes()
    text = raw.decode("utf-8")
    for old, new in EDITS:
        if old == new:
            continue
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"found {n} times: {old[:90]!r}")
        text = text.replace(old, new)
    print(f"{len(EDITS)} edits checked")
    if "--apply" in sys.argv:
        p.write_bytes(text.encode("utf-8"))
        print("written")


if __name__ == "__main__":
    main()
