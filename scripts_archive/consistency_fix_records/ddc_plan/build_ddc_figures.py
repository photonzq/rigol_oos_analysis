"""Write the flow-diagram text changes that go with the DDC plan's text fixes, after checking that every old string
occurs exactly once in scripts_archive/flow_ddc.py (which is only read) and that the new strings keep its line length.
Also writes the (empty) list of other script changes."""

import json
import re
from pathlib import Path

FLOW = Path(r"<notes folder>\scripts_archive\flow_ddc.py")
OUT = Path(__file__).resolve().parent.parent / "fixjson"

FIGS = [
    {
        "key": "ddc_hires_digitizer (Figure 5)",
        "script": "scripts_archive/flow_ddc.py",
        "function": "hires_digitizer",
        "old": '    d.block("words", 5, 0, "Output words", ["16 bit down to", "19.1 kSa/s,", "24 bit below"], role="own")',
        "new": '    d.block("words", 5, 0, "Output words", ["16 bit; 24 bit", "for further", "host decimation"], role="own")',
        "why": "Item 4. The digitizer's lowest FPGA rate is 19.1 kSa/s (Eq. 4, R_CIC = 4096) with a 7.63 kHz "
               "passband, so no FPGA output lies below it; 16-bit words hold every FPGA band (98.3 dB against 98.1 dB "
               "at the narrowest, Eqs. 6 and 8), and 24-bit words serve streams that the host decimates further (fix "
               "D4 in Section 3 and in the Figure 5 caption). Three lines of at most 15 characters, as before.",
    },
    {
        "key": "ddc_adders_in_dsp (Figure 37)",
        "script": "scripts_archive/flow_ddc.py",
        "function": "adders_in_dsp",
        "old": '    d.block("wb", 2, 1, "Wideband front", ["4,800 → 1,250 LUTs,", "40 → 77 DSP slices"], role="own")',
        "new": '    d.block("wb", 2, 1, "Wideband front", ["with the half-band:", "4,800 → 1,250 LUTs,", '
               '"28 → 77 DSP slices"],\n            role="own")',
        "why": "Item 2. The 77 DSP slices after the move are the half-band form, 28 + 49 (dhr_merge_options.py: "
               "fe16_hb_lut 4,800 LUT, 28 DSP; fe16_hb_dsp 1,250 LUT, 77 DSP); 40 is the 48-tap FIR form (16 + 24), "
               "from which the move would give 89. Matches the Section 6.3 table row of fix D2. Three lines, like "
               "the 'Lock-in DDC' block beside it; the call is split over two lines to stay within 120 characters.",
    },
    {
        "key": "ddc_front_fifth_order, ddc_front_second_order, ddc_front_all_modes, ddc_front_real, ddc_front_mixed, "
               "ddc_lockin_h_stream (Figures 56, 57, 58, 59, 61 and 70)",
        "script": "scripts_archive/flow_ddc.py",
        "function": "module constant COMMON (used by _front_in_ddc, _shared_front, front_mixed and lockin_h_stream)",
        "old": 'COMMON = ["DDS, DAC stage,", "AUX, formatter,", "preview; image", "without DDCs:", "23,518 LUTs"]',
        "new": 'COMMON = ["infrastructure,", "DDS, DAC stage,", "AUX, formatter,", "preview: 23,518", "LUTs in all"]',
        "why": "Item 3. The 23,518 LUTs of the common part include the 18,818-LUT infrastructure: dhr_shared_front.py "
               "lockin_base() = 18,818 + 1,000 (DDS) + 850 (DAC stage) + 100 (AUX) + 1,000 (formatter) + 1,750 "
               "(preview) = 23,518; the five listed blocks alone are 4,700. Same five lines of at most 15 characters, "
               "so the blocks keep their size.",
    },
]


def main():
    src = FLOW.read_text(encoding="utf-8")
    for f in FIGS:
        n = src.count(f["old"])
        assert n == 1, (f["key"], n)
        for ln in f["new"].split("\n"):
            assert len(ln) <= 120, (f["key"], len(ln))
        for q in re.findall(r'"([^"]*)"', f["new"]):
            pass
        print(f["key"], "old found once; longest new line", max(len(l) for l in f["new"].split("\n")))
    OUT.mkdir(exist_ok=True)
    (OUT / "ddc_figures.json").write_text(json.dumps(FIGS, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "ddc_scripts.json").write_text("[]\n", encoding="utf-8")
    print("wrote", OUT / "ddc_figures.json", "and", OUT / "ddc_scripts.json")


if __name__ == "__main__":
    main()
