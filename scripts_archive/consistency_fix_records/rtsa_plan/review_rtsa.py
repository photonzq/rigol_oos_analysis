"""Reviewed RTSA fix list: the width of the squares is settled from the plan's own noise numbers (the author's check of
26 Nov 2026) instead of being left as an open item. 20-bit FFT outputs carry 17.4, 12.3 and 6.1 LSB of noise per I or Q
at N = 1024, 2048 and 8192 (16 times Section 7's 1.09, 0.77 and 0.38 LSB at 16 bits); their 18 most significant bits
carry 4.36, 3.08 and 1.52 LSB of that LSB, against 0.29 LSB of rounding, so the floor rises by at most
10 log10(1 + 0.29^2/1.52^2) = 0.16 dB, and one DSP48E1 (25 x 18) per square suffices, as Section 3 counts."""
import json
import math
from pathlib import Path

sp = Path(__file__).parent
fixes = json.loads((sp / "fixjson" / "rtsa.json").read_text(encoding="utf-8"))
figs = json.loads((sp / "fixjson" / "rtsa_figures.json").read_text(encoding="utf-8"))

worst = 10 * math.log10(1 + 0.29 ** 2 / (0.38 * 16 / 4) ** 2)
best = 10 * math.log10(1 + 0.29 ** 2 / (1.09 * 16 / 4) ** 2)
print(f"floor rise: {best:.2f} dB at N = 1024, {worst:.2f} dB at N = 8192")

OLD14 = ("Section 3\n  counts one DSP48E1 per square, as for outputs of up to 18 bits; squares of 20-bit outputs take two each, two more\n"
         "  per engine (Section 11).")
NEW14 = ("The squares\n  take the 18 most significant bits of the 20-bit outputs, one DSP48E1 each as Section 3 counts: those bits carry\n"
         "  4.36, 3.08 and 1.52 LSB of noise per I or Q against the 0.29 LSB of their rounding, which raises the floor by at\n"
         "  most $10\\log_{10}(1 + 0.29^2/1.52^2) = 0.16$ dB, at $N$ = 8192.")
OLD17 = ("squares of 20-bit values take two DSP slices each, two more per engine than Section 3 counts, and the width is an "
         "open question (Section 11).")
NEW17 = ("the squares take the 18 most significant bits of the 20-bit values, one DSP slice each, which raises the noise floor "
         "by at most 0.16 dB (Section 7).")
out, hits = [], {14: 0, 17: 0}
for fx in fixes:
    fx = dict(fx)
    if fx["find"].startswith("- **Model differences.** The DHO800 has no second DRAM pair") and \
            "The width of the squares" in fx["replace"]:
        continue  # the open item is no longer needed
    if OLD14 in fx["replace"]:
        fx["replace"] = fx["replace"].replace(OLD14, NEW14)
        hits[14] += 1
    if OLD17 in fx["replace"]:
        fx["replace"] = fx["replace"].replace(OLD17, NEW17)
        hits[17] += 1
    out.append(fx)
assert hits == {14: 1, 17: 1}, hits
assert len(out) == len(fixes) - 1

for f in figs:
    if f.get("function") == "p_log20" and "verdict" in f["new"]:
        f["new"] = ('                verdict=r"Required: $|X|^2$ from the FFT engine, squares on the top 18 bits, one more "\n'
                    '                        "normaliser stage", verdict_kind="good")')
    if f.get("function") == "p_log20" and '"sq20"' in f["new"]:
        f["new"] = ('    d.block("sq20", 1, 1, "Squares", ["in the FFT engine:", "top 18 bits,", "one DSP each"], '
                    'role="own")')
(sp / "fixjson" / "rtsa_reviewed.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
(sp / "fixjson" / "rtsa_figures_reviewed.json").write_text(json.dumps(figs, ensure_ascii=False, indent=1),
                                                            encoding="utf-8")
print(len(out), "text fixes;", len(figs), "figure changes")
