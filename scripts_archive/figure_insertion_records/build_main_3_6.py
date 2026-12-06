"""Build the insertion of the main note's Section 3.6 (the built-in generator as the stimulus of a frequency-response
analyser) as a find/replace list for apply_text_fixes.py. Paragraphs are wrapped at 117 columns without breaking an
inline math span or a code span; figures are written with @key@ placeholders for insert_and_renumber_figures.py.

Usage: python build_fra_section.py <note.md> <out.json>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_text(encoding="utf-8")
out = Path(sys.argv[2])
W = 117
NB = "\u2060"  # placeholder for a space that must not break


def wrap(text, first="", rest=""):
    protected = re.sub(r"(\$[^$]+\$|`[^`]+`)", lambda m: m.group(0).replace(" ", NB), text)
    lines = textwrap.wrap(protected, width=W, initial_indent=first, subsequent_indent=rest,
                          break_on_hyphens=False, break_long_words=False)
    return "\n".join(ln.replace(NB, " ") for ln in lines)


INS = []
ANCHORS = {"fra_ext": "**An external generator has to be estimated.**",
           "fra_coh": "**The built-in generator is exact by construction.**",
           "fra_ms": "**One record for all frequencies.**",
           "fra_bank": "**What own gateware adds is the demodulation, not the generator.**"}


def fig(key, image, caption):
    INS.append({"anchor": ANCHORS[key], "key": key, "image": f"figures/flow/{image}.png",
                "caption": f"{caption} Script: `scripts_archive/flow_main_a.py`.", "cite": []})
    return None


P = []
P.append("### 3.6 The built-in generator as the stimulus of a frequency-response analyser")
P.append(wrap(
    "Whether the S models' generator is worth using for frequency-response measurements, and whether direct access "
    "to it from own gateware would add much, decides where the work on a proper analyser should go. The analyser needs "
    "three things from its stimulus: a frequency that the analysis knows, a level that holds during the fit, and a "
    "reference channel that records what reaches the device. With the ratio of the two channels (`gain_phase`, "
    "Section 3.1), the generator's flatness, its harmonics and most of its noise drop out for a linear device: a fit "
    "over whole periods rejects the harmonics, and the stimulus's level and noise near the test frequency appear in "
    "both channels alike. What the generator does decide is whether the frequency is known exactly."))
P.append(wrap(
    "**An external generator has to be estimated.** Since 0.1.11 the stepped sweep can drive an external generator "
    "over USB on every model (Section 3.3). Such a generator runs on its own clock, and no DHO800/900 or MHO900 has a "
    "10 MHz reference input or output (Section 5.7), so in the scope's time base the stimulus sits at "
    "$f(1+\\varepsilon)$ for an unknown $\\varepsilon$. A fit at the set frequency $f$ then carries the common factor "
    "of Eq. (5) with $\\Delta = \\varepsilon f$. The ratio stays exact, but the signal shrinks by "
    "$\\lvert\\operatorname{sinc}(\\pi\\varepsilon fT)\\rvert$, which costs 0.14 dB at $\\varepsilon fT = 0.1$, since "
    "$\\sin(0.1\\pi)/(0.1\\pi) = 0.984$, and the whole signal at $\\varepsilon fT = 1$. Today's five-period window, "
    "$T = 5/f$, tolerates $\\lvert\\varepsilon\\rvert \\le 0.1/5 = 0.02$. The long fits of Section 3.4 do not: a loss "
    "below 0.14 dB needs $\\lvert\\varepsilon\\rvert \\le 0.1/(fT)$, which for $T$ = 0.1 s is "
    "$0.1/(10^{6}\\ \\text{Hz} \\times 0.1\\ \\text{s}) = 1\\times10^{-6}$ at 1 MHz and $1\\times10^{-7}$ at 10 MHz. "
    "Unless the two clocks are measured against each other, nothing guarantees that agreement, so the analysis has to "
    "estimate the frequency from the rotation of CH1's fit, as Section 4 proposes for the I/Q unit (Figure @fra_ext@). "
    "A multisine from such a generator leaks for the same reason, because its period is not a whole number of the "
    "scope's samples."))
P.append(fig("fra_ext", "mn_3_6_a",
             "An external generator with long fits (Section 3.6): OOS steps the generator over SCPI on the front USB-A "
             "port, the device's input and output go to CH1 and CH2, and the records are fitted as a ratio. Neither "
             "instrument can take the other's reference, so the stimulus frequency in the scope's time base is off by "
             "the unknown ratio of the two clocks, and a fit of length $T$ at frequency $f$ needs it to within "
             "$0.1/(fT)$ for a loss below 0.14 dB, $10^{-6}$ at 1 MHz with $T$ = 0.1 s; the analysis has to estimate "
             "it from CH1, and a multisine from such a generator leaks. The stepped sweep itself is Figure 133."))
P.append(wrap(
    "**The built-in generator is exact by construction.** The stock DDS runs on the 156.25 MHz clock that the LMX2582 "
    "derives from the ADC's 1.25 GHz sample clock (Section 2.2), and its frequency is a phase increment with "
    "$2^{52}$ steps per cycle, $3.5\\times10^{-8}$ Hz each (Section 5.4). In the ADC's time base the stimulus is "
    "therefore exactly at the frequency that was set, for any fit length and with no estimate: a fit may run over a "
    "whole deep record, and records can be averaged as complex ratios at the known frequency (Figure @fra_coh@). A new "
    "frequency takes the six register writes of Section 5.4, 0.36–0.42 ms at today's 60–70 µs per write, which is "
    "short against the integration and settling of a useful point. Because the frequency is exact, it can also be "
    "chosen so that the record holds a whole number of periods, and the stimulus's harmonics are then rejected "
    "exactly."))
P.append(fig("fra_coh", "mn_3_6_b",
             "A coherent stepped sweep with the built-in generator (Section 3.6): the stock DDS runs on the 156.25 MHz "
             "clock that the LMX2582 derives for the ADC, with $2^{52}$ steps per cycle, so the stimulus frequency is "
             "exact in the ADC's time base; OOS sets each frequency in six register writes, about 0.4 ms, and fits "
             "records of any length, averaged as complex ratios, at the exact frequency over whole periods, with no "
             "estimate. S models only."))
P.append(wrap(
    "**One record for all frequencies.** The same coherence lets the stock generator play a multisine that the scope "
    "samples without leakage. The carrier table holds 8192 samples of 16 bits (Section 5.4). With the phase increment "
    "set to $2^{39-p}$, the table advances one entry every $2^p$ clocks, so the output repeats exactly every "
    "$8192 \\cdot 2^p$ clocks, with no phase-truncation error, at the fundamental "
    "$f_0 = 156.25\\ \\text{MHz}/(8192 \\cdot 2^{p}) = 19{,}073.5\\ \\text{Hz}/2^{p}$. A table filled with tones at "
    "chosen multiples $k f_0$, $k \\le 4095$, is a multisine whose period is "
    "$4 \\cdot 8192 \\cdot 2^p = 32{,}768 \\cdot 2^p$ samples of each channel at 625 MSa/s; at a record rate divided "
    "by $D$, every $D/\\gcd(D, 32{,}768 \\cdot 2^p)$ periods hold a whole number of samples. The FFT bins of both "
    "channels at the tone frequencies then give the ratio at every tone from one record, without a window and without "
    "an estimate (Figure @fra_ms@). Holding each entry shapes the tones by "
    "$\\lvert\\operatorname{sinc}(\\pi k/8192)\\rvert$, $-3.9$ dB at $k = 4095$, which cancels in the ratio. Writing "
    "the table takes 8192 writes, 0.49–0.57 s, once. For $p = 10$, $f_0$ = 18.63 Hz, the tones reach "
    "$4095 f_0$ = 76.3 kHz, and ten periods take 0.537 s; a record at, for example, 62.5 MSa/s holds them in 33.6 Mpts "
    "per channel, within the 62.5 Mpts of the two-channel mode (Section 2.2). About ten points per decade over these "
    "3.6 decades, 36 tones, would take a stepped sweep of ten periods per point "
    "$(10/f_0)/(1 - 10^{-0.1}) = 0.537\\ \\text{s} \\times 4.86 = 2.61$ s, plus a settling and a read per point; the "
    "multisine needs one settling and one record. It does not gain noise: each of $K$ tones carries about $1/K$ of the "
    "power, 15.6 dB less for $K = 36$, which the $K$ times longer integration per tone gives back, apart from the "
    "multisine's larger crest factor."))
P.append(fig("fra_ms", "mn_3_6_c",
             "A coherent multisine from the stock table (Section 3.6): OOS writes a multisine into the 8192-entry "
             "carrier table once, about 0.5 s, and sets the increment to $2^{39-p}$, so each entry is held $2^p$ "
             "clocks and the output repeats exactly every $8192 \\cdot 2^p$ clocks, at "
             "$f_0 = 19{,}073.5\\ \\text{Hz}/2^p$; records of whole periods, $32{,}768 \\cdot 2^p$ samples of each "
             "channel at 625 MSa/s, give the ratio at every tone from the FFT bins of both channels, without a window "
             "or an estimate, and the device settles only once. S models only."))
P.append(wrap(
    "**What own gateware adds is the demodulation, not the generator.** An own image could put its own DDS on the "
    "AD9744 (Section 5.9), but the stock DDS already gives what the stimulus needs: a frequency exact in the ADC's "
    "time base, steps of $3.5\\times10^{-8}$ Hz, a retune in 0.4 ms and an arbitrary period of 8192 samples. Direct "
    "access would add phase-continuous steps timed by the FPGA, longer tables for finer multisine grids, and sweeps "
    "without register traffic. None of these changes the accuracy or the noise floor, which come from the fit "
    "length, the ratio and the calibrations of Section 3.4. The gain of an own image lies in its demodulators. The "
    "stock path records, stops and reads (Section 2.3, item 1). Two channels of 2-byte samples at a record rate $R$ "
    "need $4R/\\Gamma$ of reading per unit of recording, with $\\Gamma$ = 280–340 MB/s, so the records cover at most "
    "a share $1/(1 + 4R/\\Gamma)$ of the time. At the full $R$ = 625 MSa/s of the two-channel mode that is "
    "$1/(1 + 2.5\\ \\text{GB/s} / (0.28\\text{–}0.34\\ \\text{GB/s}))$ = 10–12 %, and at $R$ = 62.5 MSa/s, which "
    "the 20 MHz bandwidth limit allows without folding the front end's noise (Section 3.4, item 4), 53–58 %. For the "
    "same measurement time, a gap-free demodulator at the full rate therefore lowers the noise floor by "
    "$10\\log_{10}$ of the inverse share: 2.4–2.8 dB in the second case, and 9.2–10.0 dB in the first, which applies "
    "when the noise is white up to the ADC's Nyquist frequency, since the rate divider does not filter (Section 2.3, "
    "item 3). Short points gain more. A straight line through the two measured reads of Section 2.3 (80 MB in "
    "236–283 ms, 775 kB in 8.6 ms) gives about 6 ms per read before the data. At $T$ = 1 ms a point then costs about "
    "1 + 0.8 + 6 + 0.4 + 0.2 = 8.4 ms on the stock path (fit, reading, the read's fixed cost, retune, settling), and "
    "200 points about 1.7 s, against 0.24 s for the coherent analyser of Section 5.9. A multisine gains in the same "
    "way once the demodulators sit in the FPGA: the time-shared back ends of the DDC plan's Section 6.8 demodulate "
    "many frequencies of one input at once, and one such bank per channel gives the ratio at every tone without gaps "
    "(Figure @fra_bank@)."))
P.append(fig("fra_bank", "mn_3_6_d",
             "A gap-free multisine analyser in an own image (Section 3.6): an own DDS plays a multisine from a longer "
             "table, the ADC capture of the maintainer's own image (mainline, as `Own_images_organisation_plan.md` "
             "calls it) delivers eight samples per 156.25 MHz clock, and a bank of demodulators on both channels, the "
             "time-shared back ends of the DDC plan's Section 6.8, sends I/Q per tone through the formatter and the "
             "DMA, so OOS forms the ratio at every tone without gaps. Its gain over Figure @fra_ms@ lies in the "
             "demodulators, not in the DDS; the stepped version is Figure 69."))
P.append(wrap(
    "**The verdict.** The built-in generator is worth using whenever the scope has one. It is the only stimulus whose "
    "frequency the analysis knows exactly, which is what long fits, averaged records and multisines need, and it costs "
    "no gateware. Its −40 dBc harmonics and 40 dB S/N, Rigol's typical figures (Section 5.9), do not limit a ratio "
    "measurement of a linear device, and its range, flat within 0.3 dB to 25 MHz and capped by OOS at 60 MHz "
    "(Sections 5.4 and 5.11), covers most uses of these scopes. Above it, or on the models without a generator, the "
    "external generator over USB remains, with its frequency estimated. Direct access to the generator from own "
    "gateware adds little to this. What own gateware adds to frequency-response measurements is gap-free "
    "demodulation in the FPGA, and that comes with the lock-in image, whose point L3 already drives the generator's "
    "DDS at 71 % of the LUTs (lock-in plan Section 6). The analyser is then a mode of that image rather than an image "
    "of its own. Until then, the software changes of Section 3.4 matter more than any of this, and with the built-in "
    "generator they need no frequency estimate."))

section = "\n\n".join(p for p in P if p is not None)
anchor = "## 4. The demodulator that already sits in the stock FPGA"
for it in INS:
    assert note.count(it["anchor"]) == 0 and section.count(it["anchor"]) == 1, it["anchor"]
Path(str(out).replace(".json", "_ins.json")).write_text(json.dumps(INS, ensure_ascii=False, indent=1),
                                                        encoding="utf-8")
assert note.count(anchor) == 1
fixes = [{"id": "FRA1", "find": anchor, "replace": section + "\n\n" + anchor,
          "why": "user, 2026-11-27: 'consider whether if it's useful to use the built-in generator for FRA? or "
                 "havign direct access to the awg actually adds little'; numbers from main note Sections 2.2, 2.3, "
                 "3.1-3.4, 4, 5.4, 5.7, 5.9, 5.11; DDC plan 6.8; lock-in plan 6"}]
out.write_text(json.dumps(fixes, ensure_ascii=False, indent=1), encoding="utf-8")
print("section:", section.count("\n") + 1, "lines;", len(re.findall(r"@fra_[a-z]+@", section)), "placeholders")
