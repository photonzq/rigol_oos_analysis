"""Build rtsa_scripts.json and rtsa_figures.json, check that every `old` string occurs once in its script, and run the
changed scripts' printing parts in memory (modified source, never written to disk; no plotting, no figure build)."""

import io
import json
import sys
import types
from contextlib import redirect_stdout
from pathlib import Path

ARCH = Path(r"<notes folder>/scripts_archive")
OUT_DIR = Path(r"<work folder>/"
               r"scratchpad/fixjson")

SCRIPTS = [
    {
        "script": "scripts_archive/rtsa_frontend_merge.py",
        "old": ("    for n in (2048, 8192):\n"
                "        before = ceil(9 * n * 1.25 / rb.BRAM_BITS) + rb.reorder(n)[3]\n"
                "        after = ceil(40 * n / rb.BRAM_BITS)\n"
                "        print(f\"  N {n}: window table and level buffer about {before} BRAM36 -> complex buffer "
                "{after} BRAM36\")\n"),
        "new": ("    for n in (2048, 8192):\n"
                "        table = ceil(9 * n * 1.25 / rb.BRAM_BITS)  # window table with the quarter for packing of "
                "Eq. (7)\n"
                "        before = rb.reorder(n)[3] + table\n"
                "        after = ceil(40 * n / rb.BRAM_BITS)\n"
                "        print(f\"  N {n}: level buffer {rb.reorder(n)[3]} + window table {table} = {before} BRAM36 "
                "-> complex buffer \"\n"
                "              f\"{after} BRAM36 ({after - before:+} per engine)\")\n"),
        "why": ("R1. Section 3 now quotes the split 1 + 1 and 4 + 3 of the 16-bit buffer and the window table and the "
                "net +1 and +2 BRAM36 per engine; the script printed only the sums (\"about 2\", \"about 7\"). The new "
                "print gives \"N 2048: level buffer 1 + window table 1 = 2 BRAM36 -> complex buffer 3 BRAM36 (+1 per "
                "engine)\" and \"N 8192: level buffer 4 + window table 3 = 7 BRAM36 -> complex buffer 9 BRAM36 (+2 "
                "per engine)\" (run in memory). The numbers are unchanged."),
    },
    {
        "script": "scripts_archive/rtsa_budget.py",
        "old": ("# option P: rise and decay pipelines (one DSP48E1 each, as in fosphor's f15_rise_decay), LFSR, scan, "
                "row output\n"
                "MAP_ENGINE_P = (1500, 2000, 2, 1)\n"),
        "new": ("# option P: rise and decay pipelines (one DSP48E1 each, as in fosphor's f15_rise_decay), LFSR, scan, "
                "row output,\n"
                "# and the one DSP48E1 of fosphor's f15_avg, which option P takes as its average trace (Section 7)\n"
                "MAP_ENGINE_P = (1500, 2000, 3, 1)\n"),
        "why": ("R3. Section 7 takes fosphor's f15_avg.v (one DSP48E1) as option P's average trace, and the traces "
                "block has no DSP slice, so P1 was one slice short. With the change rtsa_budget.py gives P1 63 DSP48E1 "
                "(39 %), and rtsa_frontend_merge.py, which builds its points with rb.design(), gives P1 51 (32 %) "
                "with the half-band and 100 (62 %) with the CIC adders in DSP slices (run in memory). No other design "
                "point, limit table or figure except Figure 6's P1 bar changes: the limit tables call other_lut() and "
                "other_bram() with option \"F\", and MAP_ENGINE_P adds no LUTs or block RAM."),
    },
    {
        "script": "scripts_archive/rtsa_budget.py",
        "old": ("    out.append(f\"Morris counter a {a}: error {np.sqrt((2 ** (1 / a) - 1) / 2):.3f}, range \"\n"
                "               f\"{(2 ** (v / a) - 1) / (2 ** (1 / a) - 1):,.0f} hits; spectra per frame at 30 "
                "frames/s, N 2048: \"\n"
                "               f\"{chain(16, 2048)['spectra'] / 30:,.0f}\")\n"),
        "new": ("    out.append(f\"Morris counter a {a}: error {np.sqrt((2 ** (1 / a) - 1) / 2):.3f}, range \"\n"
                "               f\"{(2 ** (v / a) - 1) / (2 ** (1 / a) - 1):,.0f} hits; spectra per frame at 30 "
                "frames/s, 125 MHz, \"\n"
                "               f\"N 1024: {chain(8, 1024)['spectra'] / 30:,.0f}\")\n"),
        "why": ("R6. Section 5's F-log example moves to the case its premise names, 125 MHz and N = 1024: "
                "305,176/30 = 10,173 spectra per frame. The line now prints \"Morris counter a 64: error 0.074, "
                "range 23,164 hits; spectra per frame at 30 frames/s, 125 MHz, N 1024: 10,173\" (run in memory); the "
                "2,543 of N = 2048 is no longer quoted in the plan."),
    },
]

FIGURES = [
    {
        "key": "rt_fe_e (Figure 10)",
        "script": "scripts_archive/flow_rtsa.py",
        "function": "fe_e",
        "old": ("verdict=r\"Rejected: does not pay; about 3 instead of 2 BRAM36 at $N$ = 2048, 9 instead of 7 at "
                "8192\","),
        "new": ("verdict=r\"Rejected: does not pay; 3 and 9 BRAM36 at $N$ = 2048 and 8192, against 2 and 7 for "
                "buffer and table\","),
        "why": ("R1. The verdict line repeated the old comparison. The 40-bit buffer takes 3 and 9 BRAM36; the "
                "16-bit buffer and the window table it replaces take 2 and 7 together (rtsa_frontend_merge.py). The "
                "new line is 97 characters as rendered, against 99 for the longest verdict already drawn on a canvas "
                "of the same width (hbins)."),
    },
    {
        "key": "rt_p_log20 (Figure 30)",
        "script": "scripts_archive/flow_rtsa.py",
        "function": "p_log20",
        "old": ("verdict=\"Required: widen the input to 20 bits, at about two more DSP slices and one more "
                "normaliser \"\n"
                "                        \"stage\", verdict_kind=\"good\")"),
        "new": ("verdict=r\"Required: $|X|^2$ from the FFT engine, one more normaliser stage; the squares' width is \"\n"
                "                        \"open\", verdict_kind=\"good\")"),
        "why": ("R3. Option P no longer widens f15_logpwr.v's own squares: it takes |X|^2 from the FFT engine and "
                "keeps the normaliser (one more stage) and the table; the width of the squares is an open question "
                "in Section 11. Shorter than the old verdict."),
    },
    {
        "key": "rt_p_log20 (Figure 30)",
        "script": "scripts_archive/flow_rtsa.py",
        "function": "p_log20",
        "old": "    d.block(\"sq20\", 1, 1, \"Squares\", [\"about two more\", \"DSP slices\"], role=\"own\")",
        "new": ("    d.block(\"sq20\", 1, 1, \"Squares\", [\"in the FFT engine,\", \"for every option;\", \"two DSP each\", "
                "\"at 20 bits\"], role=\"own\")"),
        "why": ("R3. The lower row's squares are the FFT engine's |X|^2, shared by all options; at 20 bits each square "
                "takes two DSP slices. Four lines of at most 18 characters, as in option_f's 4-line blocks in cells "
                "of the same 0.86 in height and the 18-character line \"0.38–1.09 LSB rms;\" of this figure."),
    },
    {
        "key": "rt_flog (Figure 23)",
        "script": "scripts_archive/flow_rtsa.py",
        "function": "flog",
        "old": "    d.block(\"dma\", 4, 0, \"PCIe DMA\", [\"shared with\", \"the I/Q\"], role=\"port\")",
        "new": "    d.block(\"dma\", 4, 0, \"PCIe DMA\", [\"to the\", \"RK3399\"], role=\"port\")",
        "why": ("R6. The plan never streams I/Q over the link (it captures into the DDR3); F-log's premise is now a "
                "read-and-clear stream close to the link budget, and the map goes to the RK3399 at the display rate "
                "(the \"Read\" block already says \"at the display rate only\")."),
    },
    {
        "key": "Figure 6 (figures/rtsa_budget.png)",
        "script": "scripts_archive/rtsa_budget.py",
        "function": "main (bars of DESIGNS, built by design())",
        "old": "MAP_ENGINE_P = (1500, 2000, 2, 1)",
        "new": "MAP_ENGINE_P = (1500, 2000, 3, 1)",
        "why": ("R3. No drawing code changes; the P1 bar for DSP48E1 moves from 62/160 = 38.8 % to 63/160 = 39.4 % "
                "once the constant changes (rtsa_scripts.json), so Figure 6 is to be redrawn with that script. "
                "Figures 34 and 35, drawn by the same run, do not change."),
    },
]


def check_once(rel, old):
    text = (ARCH.parent / rel).read_text(encoding="utf-8")
    n = text.count(old)
    assert n == 1, (rel, n, old[:60])
    return text


def load_module(name, source):
    mod = types.ModuleType(name)
    mod.__file__ = str(ARCH / f"{name}.py")
    sys.modules[name] = mod
    exec(compile(source, mod.__file__, "exec"), mod.__dict__)
    return mod


def main():
    for e in SCRIPTS + FIGURES:
        check_once(e["script"], e["old"])
    sys.path.insert(0, str(ARCH))
    # rtsa_budget.py with both changes, imported as a module (main() and its plotting are not run)
    src = (ARCH / "rtsa_budget.py").read_text(encoding="utf-8")
    for e in SCRIPTS[1:]:
        src = src.replace(e["old"], e["new"], 1)
    rb = load_module("rtsa_budget", src)
    d = rb.design("P1", 16, 2048, "P", 512, 256)
    print("P1:", d["tot"], [f"{x:.1f}" for x in d["pct"]], d["verdict"])
    for line in rb.side_numbers():
        if line.startswith("Morris"):
            print(line)
    # rtsa_frontend_merge.py with its change, against the changed rtsa_budget module
    msrc = (ARCH / "rtsa_frontend_merge.py").read_text(encoding="utf-8").replace(SCRIPTS[0]["old"],
                                                                                SCRIPTS[0]["new"], 1)
    m = load_module("rtsa_frontend_merge", msrc)
    buf = io.StringIO()
    with redirect_stdout(buf):
        m.main()
    for line in buf.getvalue().splitlines():
        if line.startswith("| P1") or "level buffer" in line or line.startswith("V"):
            print(line)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "rtsa_scripts.json").write_text(json.dumps(SCRIPTS, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8")
    (OUT_DIR / "rtsa_figures.json").write_text(json.dumps(FIGURES, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8")
    print("wrote rtsa_scripts.json and rtsa_figures.json")


if __name__ == "__main__":
    main()
