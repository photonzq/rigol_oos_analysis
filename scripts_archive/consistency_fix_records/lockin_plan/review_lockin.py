"""Reviewed lock-in fix list: the agent's list plus the plan author's two precision additions."""
import json
from pathlib import Path

sp = Path(__file__).parent
fixes = json.loads((sp / "fixjson" / "lockin.json").read_text(encoding="utf-8"))

OLD_A = ("The core's 48-bit accumulator sums $\\lvert R\\rvert$ over\n"
         "$2^k$ output samples, with $k$ set by the host so that the block spans at least the time constant, for example\n"
         "$2^{10}$ samples, 0.21 ms at 4.88 MSa/s, and the mean is then a shift;")
NEW_A = ("The core's 48-bit accumulator sums the top 24 bits of\n"
         "the CORDIC's 30-bit $\\lvert R\\rvert$ over $2^k$ output samples, so that $k$ reaches 24, the $2^{24}$ samples of the\n"
         "longest time constant; the host sets $k$ so that the block spans at least the time constant, for example $2^{10}$\n"
         "samples, 0.21 ms at 4.88 MSa/s, and the mean is then a shift;")
OLD_B = "It also needs the logic inputs' pins. It is an option for coarse phase, not a substitute for an analog channel."
NEW_B = ("It also needs the logic inputs' pins. It is an option for coarse phase, not a substitute for an analog channel.\n"
         "Its own delay against CH1 is measured once with the same TTL on the logic input and on CH2, and goes into\n"
         "$\\varphi_\\text{off}$.")
hit_a = hit_b = 0
for fx in fixes:
    if OLD_A in fx["replace"]:
        fx["replace"] = fx["replace"].replace(OLD_A, NEW_A)
        hit_a += 1
    if OLD_B in fx["replace"]:
        fx["replace"] = fx["replace"].replace(OLD_B, NEW_B)
        hit_b += 1
print("addition (a) placed", hit_a, "time(s); addition (b) placed", hit_b, "time(s)")
assert hit_a == 1 and hit_b == 1
(sp / "fixjson" / "lockin_reviewed.json").write_text(json.dumps(fixes, ensure_ascii=False, indent=1), encoding="utf-8")
