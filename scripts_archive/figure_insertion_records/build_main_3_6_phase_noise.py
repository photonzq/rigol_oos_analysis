"""Build the paragraph on the stimulus's phase noise for the main note's Section 3.6 (user, 2026-11-27: 'but for FRA
use the phase noise is usually not any issue, right? as the ref signal is also sampled'), as a find/replace list for
apply_text_fixes.py. Wrapped at 117 columns without breaking an inline math span.

Usage: python build_fra_phase_noise.py <note.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_text(encoding="utf-8")
NB = "⁠"


def wrap(text):
    protected = re.sub(r"(\$[^$]+\$|`[^`]+`)", lambda m: m.group(0).replace(" ", NB), text)
    return "\n".join(ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=117, break_on_hyphens=False,
                                                                     break_long_words=False))


para = wrap(
    "**The stimulus's phase noise cancels as well, up to the device's delay.** Write the stimulus as "
    "$A\\cos(\\omega t + \\varphi(t))$ with phase noise $\\varphi(t)$. CH1 samples it at the device's input at the "
    "same instants at which CH2 samples the output, and a linear device passes the same $\\varphi$, delayed by its "
    "group delay $\\tau_g$. The ratio of the two fits therefore sees only $\\varphi(t) - \\varphi(t - \\tau_g)$, whose "
    "spectrum is the generator's phase noise at offset $f_m$ weighted by "
    "$\\lvert 1 - e^{-i2\\pi f_m \\tau_g}\\rvert^2 = 4\\sin^2(\\pi f_m \\tau_g)$, and only offsets inside the fit's "
    "bandwidth of about $1/T$ reach the result. For $\\pi f_m \\tau_g \\ll 1$ the weight is "
    "$(2\\pi f_m \\tau_g)^2$: with $\\tau_g$ = 1 µs and $f_m$ = 10 Hz it is "
    "$(2\\pi \\times 10\\ \\text{Hz} \\times 10^{-6}\\ \\text{s})^2 = 3.9\\times10^{-9}$, a suppression by 84 dB. Only "
    "long delays let some through. A resonance of quality factor $Q$ at $f_0$ delays by $\\tau_g = Q/(\\pi f_0)$, "
    "which is $10^{4}/(\\pi \\times 10^{6}\\ \\text{Hz}) = 3.2$ ms for $Q = 10^4$ at 1 MHz, and there the weight at "
    "10 Hz is $4\\sin^2(\\pi \\times 10\\ \\text{Hz} \\times 3.2\\ \\text{ms}) = 0.040$, i.e. −14 dB. The same holds "
    "for an external generator, whose phase noise is unrelated to the scope's clock but common to both channels, "
    "and for the scope's own sampling jitter, since one clock samples both channels. What does not cancel is the "
    "independent additive noise of each channel, which sets the floor of Eq. (3), and phase noise whenever the "
    "reference is not sampled at the same time, as in a one-channel measurement against the generator's set "
    "phase. A deterministic error of the sampling remains as well: by OOS's reading of the ADC's core mapping, the "
    "two channels of the two-channel mode sample 0.8 ns apart (lock-in plan Section 2), which shifts the measured "
    "phase by $2\\pi f \\times 0.8\\ \\text{ns}$, 0.29° at 1 MHz and 14.4° at 50 MHz, until a through measurement "
    "(Section 3.4, item 4) removes it.")
find = "**An external generator has to be estimated.**"
assert note.count(find) == 1
i = note.index(find)
assert note[i - 1] == "\n"
fix = [{"id": "FRA2", "find": find, "replace": para + "\n\n" + find,
        "why": "user, 2026-11-27: 'but for FRA use the phase noise is usually not any issue, right? as the ref signal "
               "is also sampled'; group delay of a resonance tau_g = 2Q/omega_0 = Q/(pi f_0); stagger from the "
               "lock-in plan Section 2; through measurement from main note Section 3.4 item 4"}]
Path(sys.argv[2]).write_text(json.dumps(fix, ensure_ascii=False, indent=1), encoding="utf-8")
print(para.count("\n") + 1, "lines")
