"""Build Sections 11-13 of MCA_implementation_plan.md and their flow diagrams for flow_mca.py (user, 2026-11-27):
- Section 11, pulse-shape methods on one channel at the full rate ("for MCA, think about if more advanced algo can be
  implemented, like pulse shape matching? given the speed of the converter. if needed, support only one channel is all
  good"; "of course write it in, but do consider if doing FPGA side woudl be more efficient"; XIA's Pixie-500 Express
  PSA manual extension, "pulse shape analysis, whether it's possible ... may use similar processing parameters";
  "you can go on search what ppl use for old nuclear electronics labs"; "you said 1/f noise for MCA, consider how this
  matter at all given the 1/f seems not a problem with proper baseline correction?");
- Section 12, an XRF processor with Amptek's PX5 as the target ("another reference, and sth we should aim for, a
  processor for XRF");
- Section 13, a single-channel-analyser mode ("can you also consider a 'single channel analyser' mode or sth. that not
  so useful but might be good, for teaching labs etc.").

Equations and figures are numbered on from the note's last tag and last figure, in order of appearance; the text uses
@eq:key and @fig:key, resolved before the paragraphs are wrapped. Writes into <out folder>: mca_sections.md (appended
after Section 10, so that nothing in the note is renumbered), mca_sections_fixes.json (for apply_text_fixes.py) and
mca_sections_code.json (the drawings, for apply_code_changes.py), and prints the figure map.

Usage: python build_mca_sections.py <MCA_implementation_plan.md> <new_functions.py> <out folder>
"""
import json
import re
import sys
import textwrap
from pathlib import Path

note_path, funcs_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
note = note_path.read_bytes().decode("utf-8")
assert "\r\n" not in note
EQ0 = max(int(n) for n in re.findall(r"\\tag\{(\d+)\}", note)) + 1
FIG0 = max(int(n) for n in re.findall(r"^!\[Figure (\d+)\]", note, flags=re.M)) + 1
NB = "\u2060"
KEEP = (r"(\$[^$]+\$|`[^`]+`|\[[^\]]+\]\([^)]+\)"
        r"|\d[\d.,]*(?:–\d[\d.,]*)? (?:%|(?:MiB/s|MB/s|MSa/s|GSa/s|BRAM36|DSP48E1|LUTs|µs|ns|ps|kHz|MHz|keV|eV|"
        r"mV|kcps|dB|B|Vpp|V)\b)|\d[\d,]* × \d[\d,]*(?: bit)?|Eq\. \(\d+\)|Eqs\. \d+(?:–\d+)?|Figure \d+|"
        r"Section \d+(?:\.\d+)?|p\. \d+)")


def wrap(text, first="", rest=""):
    protected = re.sub(KEEP, lambda m: m.group(0).replace(" ", NB), text)
    lines = [ln.replace(NB, " ") for ln in textwrap.wrap(protected, width=117, initial_indent=first,
                                                          subsequent_indent=rest, break_on_hyphens=False,
                                                          break_long_words=False)]
    for ln in lines:
        assert len(ln) <= 117, (len(ln), ln)
        assert first or not re.match(r"^(?:[-*+] |#|>|\||\d+\. )", ln), ln
    return "\n".join(lines)


# ---- paragraphs: ("w", text) wrapped, ("b", [texts]) a bullet list, ("r", text) verbatim -------------------------
def W(t):
    return ("w", t)


def B(*items):
    return ("b", list(items))


def R(t):
    return ("r", t)


def EQ(body, key):
    return R("$$\n" + body + " \\tag{@eq:" + key + "}\n$$")


def FIG(key, name, caption):
    return R(f"![Figure @fig:{key}](figures/flow/{name}.png)\n\n*Figure @fig:{key}. {caption} "
             f"Script: `scripts_archive/flow_mca.py`.*")


def TABLE(rows):
    head = "| " + " | ".join(rows[0]) + " |"
    sep = "|" + "---|" * len(rows[0])
    return R("\n".join([head, sep] + ["| " + " | ".join(r) + " |" for r in rows[1:]]))


def section13():
    P = [R("## 13. A single-channel-analyser mode for teaching labs and XRF")]
    P.append(W(
        "Why it matters: a counting lab is traditionally built from NIM modules: a single-channel analyser (SCA) that "
        "passes the pulses whose height falls in a window, a counter and timer, a ratemeter, a coincidence unit and a "
        "multichannel scaler. On the analysed pulses of the MCA image these functions cost little logic, so one scope "
        "can stand in for that crate in a lab course; and the PX5 that Section 12 takes as the XRF target has eight SCA "
        "outputs, so the XRF image asks for them as well."))
    P.append(W(
        "**What the gateware adds to an SCA.** An SCA compares each pulse's height with a lower and an upper level, "
        "the lower-level and upper-level discriminators (LLD and ULD), and emits a logic pulse when the height lies "
        "between them; with the upper level open it is an integral discriminator. In the MCA image the heights are "
        "already numbers, so a window is two comparisons on the bin of each analysed pulse, and it can be set on the "
        "spectrum, around a peak. What the gateware has to add is the timing. A height is final only after its "
        "flat-top sample and the end of its pile-up inspection (Section 4), so an output made at that moment would "
        "carry the shaping delay. Each window's hits are therefore queued with the pulse's trigger time, and the logic "
        "pulse leaves at the trigger time plus a fixed delay $D$, which the host sets longer than that analysis, a few "
        "microseconds at a rise time of 1 µs. Every output then carries the trigger's timing, one clock of 6.4 ns "
        "behind the boxcar, or the finer times of the fast filter on the raw samples (Section 3), and the same delay "
        "for every pulse, so a coincidence unit downstream sees them in step. The PX5's own oscilloscope traces show "
        "its SCA pulses after the incoming-count pulses of the same events (data sheet, p. 3)."))
    P.append(W(
        "**T1, SCAs in the FPGA (chosen).** Every function sits beside design B and takes its analysed pulses "
        "(Figure @fig:sca_fpga):"))
    P.append(B(
        "*Windows.* Eight, as on the PX5 (data sheet, p. 2), each on any channel, with its LLD, its ULD and a 32-bit "
        "counter.",
        "*Outputs.* `AUX OUT` on every model, one FPGA output behind a 3.3 V buffer (main note Section 5.12), and on "
        "the S models `AFG OUT` through the DAC stage, whose high gear reaches 7.45 Vpp into 50 Ω (main note Eq. 38): "
        "enough for a TTL level into a high impedance or the −0.8 V of NIM fast logic into 50 Ω, with edges set by the "
        "generator's reconstruction filter, flat to 25 MHz (main note Section 5.11). Each output takes one source, an "
        "SCA, an OR of several, every incoming pulse, pile-up, the scaler's dwell tick, a coincidence or the gate, "
        "like the PX5's two digital outputs with settings such as INCOMING_COUNT, PILEUP and MCS_TIMEBASE (data "
        "sheet, p. 2), and a width that the host sets.",
        "*Counters and presets.* Incoming pulses (the fast trigger), accepted, piled-up and clipped pulses, each "
        "window's hits and an external input, with presets on real or live time and on the counts of a window, as the "
        "PX5 presets time, total counts and the counts in a region or a channel (data sheet, p. 2). OOS shows them as "
        "a counter and timer and as a ratemeter.",
        "*Multichannel scaling (MCS).* The counts of one source in successive dwell times go into the histogram "
        "memory, which then holds counts against time instead of height, for half-lives or a source's decay. A 40-bit "
        "dwell timer at 156.25 MHz reaches $2^{40}/156.25\\ \\text{MHz} = 7{,}037$ s per dwell, against the PX5's "
        "10 ms to 300 s (data sheet, p. 2).",
        "*Inputs.* An external gate and an external count input, as on the PX5 (MCA_GATE and EXTERNAL_COUNTER, data "
        "sheet, p. 2). On the DHO900 they can come from the logic-analyser port, whose 16 inputs D0–D15 the stock "
        "firmware offers as trigger sources (DHO900 data sheet DSA37101-1110, p. 10), if an own image reaches those "
        "pins (Section 10); on a model without that port, from a spare analog channel with a threshold."))
    P.append(W(
        "**Coincidences.** In the two-channel mode, 625 MSa/s on each channel, a coincidence is counted when the "
        "trigger times of two accepted pulses, each in its window, lie within a resolving time $\\tau_c$ that the host "
        "sets from one clock up. A pulse of channel 1 then meets an unrelated pulse of channel 2 within "
        "$\\pm\\tau_c$ with the probability $2\\tau_c n_2$ for $\\tau_c n_2 \\ll 1$, so chance coincidences come at "
        "the rate"))
    P.append(EQ("n_\\text{acc} = 2\\,\\tau_c\\,n_1 n_2 = 2 \\times 100\\ \\text{ns} \\times 10^{3}\\ \\text{s}^{-1} "
                "\\times 10^{3}\\ \\text{s}^{-1} = 0.2\\ \\text{s}^{-1}", "acc"))
    P.append(W(
        "for $\\tau_c$ = 100 ns and $10^{3}$ pulses a second in each window. The same logic with one channel's times "
        "delayed by much more than $\\tau_c$ counts the chance coincidences alongside, as a delayed-coincidence unit "
        "does, so the true rate is the difference. A flag in the list-mode record and a gate on the histogram give "
        "coincidence-gated spectra."))
    P.append(W(
        "**What T1 costs.** By the rules of Section 7 it takes 1,950 LUTs and 1,550 flip-flops, no DSP slice and no "
        "block RAM, since the scaler writes into the histogram memory (`scripts_archive/mca_sca_xrf.py`). M1 with the "
        "clip monitor, the clipped-pulse logic and the streaming snapshot goes from 63.9 % to 68.1 % of the LUTs and "
        "still fits."))
    P.append(FIG("sca_fpga", "mca_sca_fpga",
                 "T1, SCAs in the FPGA, chosen (Section 13): eight windows on design B's analysed heights, each with a "
                 "counter; a queue that releases each hit at the pulse's trigger time plus a fixed delay, as a logic "
                 "pulse on `AUX OUT` (every model) or `AFG OUT` (S models); counters with presets, multichannel "
                 "scaling into the histogram memory, and the coincidence of two channels with its accidentals, read by "
                 "OOS as a counter and timer, a ratemeter and a scaler plot. External gate and count inputs come from "
                 "the DHO900's logic-analyser port or a spare channel. 1,950 LUTs, no DSP slice, no block RAM."))
    P.append(W(
        "**T2, the same on the host (limited).** Every analysed pulse already leaves as a list-mode record with its "
        "time and height (Eq. (20)), so OOS can apply any number of windows, count, scale and find coincidences in "
        "software, with no gateware beyond list mode (Figure @fig:sca_host). Its results arrive only after the "
        "stream's buffering and the DMA, though, so they cannot drive a logic output in step with the pulses. It suits "
        "a lab that only counts, and it checks T1."))
    P.append(FIG("sca_host", "mca_sca_host",
                 "T2, SCAs on the host, limited (Section 13): design B's list-mode records go through the stream "
                 "formatter and the PCIe DMA to OOS, which applies any number of windows, counts, scales and finds "
                 "coincidences in software. No new gateware, but no logic output in step with the pulses."))
    P.append(W(
        "**T3, the shaped pulse on an analog output (open).** On the S models the DAC stage can play the trapezoid, or "
        "a semi-Gaussian computed from the same samples, on `AFG OUT`, so that a lab's own SCAs, MCAs and counters take "
        "the scope's digital shaping as they would a spectroscopy amplifier's output (Figure @fig:sca_shaped). The "
        "PX5's DAC output, 0 to 1 V, does the same for viewing its shaped pulses (data sheet, p. 2). The generator's "
        "filter, flat to 25 MHz (main note Section 5.11), passes shaped pulses of a microsecond unchanged; the design "
        "stays open because it serves only labs that keep their NIM modules, and only the S models."))
    P.append(FIG("sca_shaped", "mca_sca_shaped",
                 "T3, the shaped pulse on `AFG OUT`, open (Section 13): design B's trapezoid, or a semi-Gaussian from "
                 "the same samples, through the DAC stage of the S models to a lab's own SCAs, MCAs and counters, up "
                 "to ±3.7 V into 50 Ω (main note Eq. 38)."))
    P.append(W(
        "**What a lab course gets.** Ortec's classic laboratory manual, AN34 \"Experiments in Nuclear Science\", lists "
        "what such a crate served (its table of contents): a single-channel analyser (Experiment 1.3); counting "
        "statistics, the inverse-square law, absorption, half-lives and resolving-time corrections (2.2–2.6); gamma "
        "spectroscopy with a linear gate, and sum peaks (3.8, 3.9); fast coincidences with a time-to-amplitude "
        "converter and absolute activity by coincidences (9.1–9.3); Compton scattering by coincidence (10.3); X-ray "
        "fluorescence (12); the gamma-gamma coincidences of ²²Na by overlap, by a linear gate and by a time-to-amplitude "
        "converter (13.1–13.3); and nuclear lifetimes by delayed coincidence (14). T1 covers the counting experiments "
        "with its counters, timer and scaler, the gated spectra with its coincidence flag and histogram gate, and the "
        "chance coincidences with Eq. (@eq:acc); the time-to-amplitude converter is the time tagger's histogram of "
        "time differences (tagging plan), and the X-ray fluorescence is Section 12. The pulse-shape methods of "
        "Section 11 add experiments beyond these."))
    P.append(W(
        "**What it adds to the work.** Step 0's pulser (Section 8) checks T2 at once: lines of known height land in "
        "the windows that hold them. T1 then follows Step 3: the pulser's Poisson train at known heights must give the "
        "same window counts on the counters as T2 on the host, an MCS of a pulser whose rate changes in steps must "
        "show the steps, and two independent sources, one per channel, must give the accidental rate of "
        "Eq. (@eq:acc)."))
    return P


def section11():
    P = [R("## 11. Pulse-shape methods on one channel at the full rate")]
    P.append(W(
        "Why it matters: the converter's 1.25 GSa/s invites fitting every pulse with a template and reading the "
        "particle type from the pulse's shape, as digital pulse processors such as XIA's Pixie-500 Express do on "
        "board. With one channel the whole rate of the one-channel mode and most of the device are free for it, and "
        "where the computation runs decides what it costs."))
    P.append(W(
        "**What a template fit changes in the height.** A fit of a pulse to a template is a weighted sum of its "
        "samples, $\\hat a = \\mathbf w^\\mathsf{T}\\mathbf x$. For a template $\\mathbf s$ in noise of covariance "
        "$\\mathbf C$ the least-squares weights and the estimate's variance are"))
    P.append(EQ("\\mathbf w = \\frac{\\mathbf C^{-1}\\mathbf s}{\\mathbf s^\\mathsf{T}\\mathbf C^{-1}\\mathbf s} ,"
                "\\qquad\n\\sigma_{\\hat a}^{2} = \\frac{1}{\\mathbf s^\\mathsf{T}\\mathbf C^{-1}\\mathbf s} .", "gls"))
    P.append(W(
        "For the step into which Eq. (12) turns a preamplifier pulse, white noise, "
        "$\\mathbf C = \\sigma_v^{2}\\mathbf I$, and $L$ samples on either side of the step, with the baseline as a "
        "second unknown, the weights are $-1/L$ before the step and $+1/L$ after it: the trapezoid of Eq. (13), with "
        "$\\sigma_{\\hat a}^{2} = 2\\sigma_v^{2}/L$ (`scripts_archive/mca_shape_methods.py` finds the two weight "
        "vectors equal to within $10^{-12}$). A template fit of a preamplifier pulse therefore reproduces design B, "
        "and the converter's rate is already counted in the 10 dB of Section 3."))
    P.append(W(
        "**Taking the height more directly.** Every way of reading a height from the samples is such a weighted sum, "
        "so the trapezoid is not a stage added to a direct reading. Its value at the flat top, the mean of the "
        "restored step over one window less its mean over an earlier one, is the direct reading: two running sums, "
        "integrals of the kind that a gated integrator forms. The gateware reads it once per pulse, at the flat top "
        "that the fast channel finds; evaluated at every sample it traces the trapezoid, which also feeds the "
        "baseline restorer and the pile-up inspector. The more direct readings that come to mind are other weights, "
        "compared here for white noise at the preamplifier's output, sampled at 156.25 MSa/s behind a high-pass of "
        "3.2 µs, against a trapezoid of 1 µs rise and 0.25 µs flat top (`scripts_archive/mca_direct_estimators.py`). "
        "The footprint is the span of arrival times over which a second X-ray moves the result by more than 1 % of "
        "its own height. The peak sample of the high-passed pulse, less 1 µs of baseline, carries one sample's "
        "noise, 8.9 times the trapezoid's in rms if that noise is white to the Nyquist frequency of 78 MHz, and "
        "3.2 times for a noise bandwidth of 10 MHz. A gated integral of the high-passed pulse, as a "
        "charge-to-digital converter takes it, with a 1 µs gate and 1 µs of baseline, carries 1.15 times as much but "
        "has a footprint of 12.9 µs, because the high-pass's tail of an earlier X-ray still moves it; a trapezoid as "
        "long carries 2.7 times less. A semi-Gaussian CR-(RC)$^4$ shaper read at its peak, the classic analog chain, "
        "carries 1.21 times the noise of a trapezoid with the same footprint at every peaking time tried, 1 to 4 µs. "
        "A gated integral is the right reading for a scintillator's current pulse, whose integral is its charge, as "
        "the next paragraph shows, not for a preamplifier's step."))
    P.append(W(
        "**Noise that is not white.** Eq. (@eq:gls) departs from the trapezoid only for noise that is not white, and "
        "for the scope's own $1/f$ noise only a little. A $1/f$ component, the form of Eq. (6), sits in the band that "
        "the trapezoid itself measures: its two windows lie a rise time apart, and $1/f$ noise changes on every time "
        "scale, so the difference of the two means keeps the term $c\\,f_c S_w$ of Eq. (6) whatever the rise time. "
        "Shorter shaping does not escape it: the trapezoid's band moves up as $1/\\tau_r$ but keeps its width in "
        "octaves, and $1/f$ noise carries the same power, $S_w f_c \\ln 2$, in every octave, so the band collects the "
        "same $1/f$ power at any rise time, while the white power that it collects grows as $1/\\tau_r$. The $1/f$ "
        "share therefore falls with the rise time and the total rises. For the input stage measured on 1 mV/div "
        "(Section 3), the $1/f$ part stays at $\\sqrt{c\\,f_c S_w}$ = 4.35 µV rms, while the white part is 6.32 µV at a "
        "rise time of 0.25 µs and 0.62 µV at 25.6 µs, so that the $1/f$ part is 32 % of the variance at 0.25 µs and "
        "98 % at 25.6 µs (`scripts_archive/mca_prefilter_noise.py`). Without a flat top the trapezoid is the "
        "two-sample difference of the Allan variance, and the term is the flicker floor that an Allan deviation shows "
        "at every averaging time ($c(0) = 4\\ln 2$, Section 3). A "
        "baseline correction cannot take it out, because the trapezoid already is one, a baseline taken just before "
        "the step and subtracted from the level after it. Offsets and drifts slower than the windows do cancel, which "
        "is the part that a baseline correction removes. Weights fitted to the full covariance lower the variance by "
        "only 0.3 % at $f_c\\tau_r = 0.1$, 1.6 % at 0.3 and 5.6 % at 1, against the trapezoid on the same samples, and "
        "a baseline window three times longer helps less the stronger the $1/f$ part: a factor of 1.44 in variance "
        "with nearly white noise, 1.23 at $f_c\\tau_r = 1$ (`scripts_archive/mca_flicker_weights.py`, which also "
        "reproduces $c(0.25) = 3.32$ and the discrete trapezoid's variance of Eq. (6) to $10^{-5}$). Whether the "
        "scope's $1/f$ noise matters is therefore a question of its corner alone, which Step 0 measures (Section 8): "
        "with a corner of 10 kHz it adds 3.3 % to the digitizer's variance at a rise time of 1 µs and 33 % at 10 µs, "
        "on a digitizer share that is itself small against a detector's line (Section 3). At the rise times of tens of "
        "microseconds that Si-PIN and CdTe detectors use, the $1/f$ term is nearly all of the scope's share, and a "
        "prefilter's high-pass multiplies it (Section 12). Where the weights do "
        "change is the detector's parallel noise, a leakage current that the charge-sensitive preamplifier integrates "
        "into a random walk. The least-squares filter is then the cusp, which at the triangle's best rise time "
        "narrows the electronic line by 7.5 %, or by 4.2 % within the triangle's own span; the same script reproduces "
        "the textbook ratio $2/\\sqrt3$ of the two variances. That bounds what the noise-weighted filter below can "
        "win, and it is the reason why XRF processors such as the PX5 offer a cusp (Section 12)."))
    P.append(W(
        "**Current pulses.** For a scintillator's current pulse $h\\,e^{-t/\\tau_s}$, Eq. (@eq:gls) with the pulse as "
        "its own template is the matched filter, whose variance against a gate of $5\\tau_s$ is lower by 2.53 on the "
        "sampled pulse (`scripts_archive/mca_shape_methods.py`), so the electronic noise is $\\sqrt{2.53} = 1.59$ "
        "times lower. That noise is 0.19 % of the area against several per cent of photon statistics (Section 3, "
        "\"What the pulses are assumed to be\"), and the line does not change."))
    P.append(W(
        "**What the rate does buy.** Section 3 (\"Where the DHO's sampling rate helps\") found that for the heights "
        "the rate gives nothing beyond its 10 dB of density, except the flat top's margin and the pile-up that a fast "
        "filter on the raw samples resolves from about 4 ns. The shape and the timing of each pulse give three more "
        "uses, which the Red Pitaya's 125 MSa/s behind a 50 MHz input resolves poorly:"))
    P.append(B(
        "*Pulse-shape discrimination.* Neutrons and gammas in organic scintillators, alphas in LaBr₃, or alphas and "
        "betas in a liquid scintillator differ in the share of light in the slow tail, read as the ratio of a tail sum "
        "to a total sum or by which of two templates fits better. For a peak at half the range whose tail averages "
        "5 % of the peak over 100 ns, 125 samples, the tail sum's electronic spread is "
        "$\\sigma_v\\sqrt{125}/(125 \\times 0.05 \\times 0.5\\,V_\\text{FS}) = 0.40$ % with a noiseless baseline, "
        "against $1/\\sqrt{300} = 5.8$ % of photon statistics with 300 photoelectrons in the tail, and 4.0 % against "
        "18.3 % at a tenth of that height; the baseline's own noise adds to this (Eq. (@eq:qdc)). The analog "
        "bandwidth, 70–250 MHz by model (main note Section 5.8), matters more: 250 MHz keeps the prompt peak, 70 MHz "
        "smears it.",
        "*Timing.* Interpolated crossings reach 1.5–1.8 ps rms of electronic jitter on fast edges (tagging plan "
        "Section 3, Eqs. 5–6), and the cores' timing skew is at most 5.5 ps, the value that their −55.2 dBc spur at "
        "50 MHz (main note Section 5.10) implies if it is all timing. The time then rests on the detector; a "
        "template's time derivative gives it from a fit as well.",
        "*Germanium pulse shapes.* The drift time and the ratio of the current's maximum to the height correct charge "
        "trapping in large crystals and reject events that deposit energy at several sites."))
    P += pixie_paragraphs() + [CLASSIC]
    P += DESIGNS_11
    return P


PIX = {"fs": 500,
       "src": "its User's Manual V3.30, December 2014, Section 1, p. 3: 14-bit ADCs at 500 MSPS",
       "hw": (
           "**The module against the scope.** The Pixie-500 Express digitizes at 500 MSa/s with 14 bits and "
           "de-serializes each channel into four samples per 125 MHz clock for its FPGA (User's Manual V3.30, "
           "Sections 1 and 5.2, pp. 3 and 30); its manual gives neither its noise nor its analog bandwidth. On paper "
           "it has two bits more than the DHO's converter, whose noise holds it to about 8 effective bits "
           "(Section 2), and the DHO samples 2.5 times faster on one channel. Three published results say which "
           "matters more for pulse-shape discrimination. On EJ-301 between 455 and 555 keVee, a CAEN DT5751 "
           "(1 GS/s, 10 bit) reached a figure of merit of 2.50, a DT5725 (250 MS/s, 14 bit) 2.17 and a Red Pitaya "
           "1.91 (C. L. Fontana et al., JINST 15 (2020) P06020, Table 2). On the Pixie-500 Express itself, "
           "triggering on every sample instead of every fourth raised the figure of merit for EJ-309 from 0.38 to "
           "0.65, and a trigger two or three samples late lowered it again, which XIA attributes to the first few "
           "samples of the rising edge (S. J. Asztalos, W. Hennig and W. K. Warburton, NIM A 806 (2016) 132, "
           "doi:10.1016/j.nima.2015.08.023, XIA's manuscript pp. 7–8 and Figure 6); its best offline setting was "
           "$L_0/L_1/S_0/S_1$ = 8/40/0/16 with 1.14, and stilbene's alpha/gamma separation reached 1.39 with "
           "12/64/0/32 (pp. 8–9). Where the gates sit on the rising edge matters, and the DHO places them on a "
           "0.8 ns grid against the module's 2 ns. And for alpha/gamma discrimination in LaBr₃ a least-squares "
           "weight vector over the samples reached 1.43 against 1.08 for the best charge comparison, and with an "
           "oscilloscope of 7.5 effective bits at 100 MSa/s 1.01 against 0.73 (J. Wen et al., JINST 15 (2020) "
           "P02004, Section 5.1, p. 14). Such a weight vector is what the engine below applies, so on the DHO the "
           "discriminator need not be two gates at all; the module's two more bits count only at the bottom of the "
           "range, where the example above shows electronic noise competing with photon statistics.")}
XIA_DOC = ("\"Pixie-500 Express Manual Extension: Pulse Shape Analysis Functions\", XIA LLC, V3.21, September 2014, "
           "seven pages")


def pixie_paragraphs():
    assert all(PIX.values()), PIX
    k = 1250 / PIX["fs"]                       # DHO samples per Pixie sample

    def d(n):
        return f"{n * k:.0f}"
    t = 1000 / PIX["fs"]                       # ns per Pixie sample
    P = [W(
        "**Charge comparison as on the Pixie-500 Express.** XIA's manual extension for the module's pulse-shape "
        f"analysis ({XIA_DOC}) describes a digital charge comparison (its Section 3 and Figure 1). The first 8 "
        "samples of each recorded waveform give a baseline $B$, the largest sample $M$ gives the amplitude "
        "$A = M - B$, and two sums QDC0 and QDC1, over $L_0$ and $L_1$ samples that start $S_0$ and $S_1$ samples "
        "after the trigger $T$, are corrected by $B$ scaled to their lengths; their ratio $R$ = QDC1/QDC0 tells the "
        "pulse types apart. The time stamp and an energy $E$ from a trapezoidal filter go into the same list-mode "
        "record (its Table 1, words 10–15 of the channel header). The FPGA forms $B$, $M$ and the raw sums, and the "
        "module's DSP subtracts, scales and divides (its Section 5). The lengths must lie between 4 and 120 samples in "
        "multiples of 4, each sum must end within 380 samples, $S_1 - S_0$ must be a multiple of 4 and QDC1 must end "
        "last; the defaults are $L_0$ = 8, $L_1$ = 40, $S_0$ = 0 and $S_1$ = 16 samples with a threshold of 40 "
        "(its Section 3.1 and Figure 2), and an option, \"compensate for 4-sample coarseness\", finds the rising edge "
        f"more finely than that grid. At the module's {PIX['fs']} MSa/s ({PIX['src']}) one sample is {t:g} ns, and the "
        "engine takes the gates over by their times, not their sample counts:")]
    P.append(TABLE([
        ["Parameter", "Pixie-500 Express default (limits)", "On the DHO at 1.25 GSa/s"],
        ["Baseline $B$", f"first 8 samples, {8 * t:g} ns", f"{d(8)} samples, or any length before the pulse "
                                                             "within the ring's 3.28 µs"],
        ["QDC0 length $L_0$", f"8 samples, {8 * t:g} ns (4 to 120, multiples of 4)", f"{d(8)} samples, any length"],
        ["QDC0 delay $S_0$", "0 (sum ends within 380 samples)", "0, or negative: the gate may start before the "
                                                                 "trigger"],
        ["QDC1 length $L_1$", f"40 samples, {40 * t:g} ns", f"{d(40)} samples"],
        ["QDC1 delay $S_1$", f"16 samples, {16 * t:g} ns ($S_1 - S_0$ a multiple of 4)", f"{d(16)} samples"],
        ["Reach of the sums", f"380 samples, {380 * t:g} ns", f"{d(380)} samples, within the ring's 4,096"],
        ["Steps of the lengths and of $S_1 - S_0$", f"4 samples, {4 * t:g} ns", "1 sample, 0.8 ns"],
    ]))
    P.append(W(
        "Three things differ on the DHO. The gates take any length and position on the 0.8 ns grid, and each window "
        "starts at the pulse's own sample, since the engine aligns it at any of the eight samples of a clock, where "
        "the Pixie's sums step in four samples. Gates may begin before the trigger, "
        "since the ring keeps 3.28 µs of history, so a total gate can hold the whole rise. And the baseline can be "
        "long. For white noise a sum over $L$ samples, corrected by a baseline of $N_B$ samples scaled to $L$, has "
        "the variance"))
    P.append(EQ("\\sigma_Q^{2} = \\sigma_v^{2}\\,L\\left(1 + \\frac{L}{N_B}\\right) ,", "qdc"))
    P.append(W(
        "so the Pixie's default, a baseline of 8 samples under a tail sum of 40, gives the baseline five sixths of the "
        "variance, $1 + 40/8 = 6$ times the sum's own, on the module as on the DHO with the same times, 20 and 100 "
        "samples. A baseline of 256 samples makes the factor $1 + 100/256 = 1.39$ and the tail sum's electronic "
        "spread $\\sqrt{6/1.39} = 2.1$ times smaller. That matters near the threshold, where the tail holds few "
        "photoelectrons: the 4.0 % of the discrimination example above becomes "
        "$4.0\\ \\% \\times \\sqrt{1 + 125/256} = 4.9$ % with a baseline of 256 samples, against 18.3 % of photon "
        "statistics, but $4.0\\ \\% \\times \\sqrt{1 + 125/20} = 10.8$ % with 20. A long baseline window holds the "
        "tail of an earlier pulse more often; the pile-up inspector flags such pulses, or the baseline restorer's "
        "running mean (Section 6) takes the place of $B$. $R$ and any other ratio of the numbers, and the "
        "two-dimensional histogram of $R$ against $E$ that the Pixie Viewer builds with 256 × 256 bins (manual "
        "extension, Section 4), are a few operations per pulse on the host."))
    P.append(W(PIX["hw"]))
    return P


CLASSIC = W(
    "**What the classic modules measured.** Two families of analog modules did pulse-shape discrimination. Charge "
    "comparison integrated a total and a tail gate in two charge-to-digital converters: for BC501A, gates of 150 ns "
    "with the tail gate delayed by 16 ns were optimal (P. Černý et al., NIM A 527 (2004) 512, arXiv:nucl-ex/0311022, "
    "Section 2.3), and the same structure, with fast and slow gates, separates particles in CsI(Tl) and the two layers "
    "of a phoswich. Each is one to three of the engine's vectors below, and gates of microseconds use its long "
    "vectors. The other family measured a time. The Canberra 2160 stops a time-to-amplitude converter, started by a "
    "constant-fraction trigger, at the zero crossing of the shaped pulse, and the Ortec 552, behind a delay-line "
    "amplifier, measures the 10–90 % rise time of the integrated light, about 130 ns for neutrons and 10 ns for "
    "gammas in NE-213 by Ortec's estimate (Ortec, \"Neutron-gamma discrimination with stilbene and liquid "
    "scintillators\", p. 1). With a 2″ × 2″ BC501 the Canberra 2160A reached figures of merit of 1.19, 1.30, 1.45 and "
    "1.65 at 50, 100, 300 and 600 keVee (R. Aryaeinejad, J. K. Hartwell and D. F. Spencer, IEEE NSS 2005, "
    "doi:10.1109/NSSMIC.2005.1596302, Table II), and the digital form of the integrated rise time did better than "
    "charge comparison and an analog unit on a BC-501 above about 100 keVee (P.-A. Söderström, J. Nyberg and "
    "R. Wolters, NIM A 594 (2008) 79, arXiv:0805.0692, Figure 12). A time is not a dot product, so the rise time is "
    "a design of its own below.")
PIXIE_AND_CLASSIC = []      # filled after the surveys: pixie_paragraphs() and CLASSIC
DESIGNS_11 = [
    W("**A template filter at every sample (rejected).** A filter of $L$ taps needs one DSP48E1 per tap and output, "
      "and the one-channel mode delivers eight samples per clock, so $K$ templates take"),
    EQ("N_\\text{DSP} = 8LK ,", "fir"),
    W("128 slices for one template of 16 taps, 12.8 ns, against the device's 160, and 16,384 for four templates of "
      "512 taps (Figure @fig:fir). Behind the boxcar one slice per tap suffices, but on the 6.4 ns grid, where the "
      "height is design B's again."),
    FIG("fir", "mca_shape_fir",
        "A template filter at every sample (Section 11), rejected: at the full rate each tap needs a DSP48E1 for each "
        "of the eight outputs of a clock (Eq. @eq:fir), so the device's 160 slices hold one template of 16 taps, "
        "12.8 ns, and four templates of 512 taps would take 16,384; behind the boxcar a slice per tap suffices, on a "
        "6.4 ns grid where the height is design B's."),
    W("**Snippets to the host (limited).** The FPGA sends each pulse's raw samples with its tag, as the tagger's "
      "snippets do for previews (tagging plan Section 5), and OOS fits them (Figure @fig:snip). With 16-bit samples "
      "and an 8-byte tag the link carries"),
    EQ("\\Gamma = (2L + 8)\\ \\text{B} \\times n = 520\\ \\text{B} \\times 10^{5}\\ \\text{s}^{-1} = "
       "52\\ \\text{MB/s}", "snip"),
    W("for $L$ = 256 samples at $10^{5}$ pulses a second, and the host does $KLn = 1.0\\times10^{8}$ multiply-adds a "
      "second for $K$ = 4 templates; at $10^{6}$ pulses a second it is 520 MB/s and $10^{9}$ multiply-adds. The "
      "RK3399 is specified for 2.5 GT/s only, which Linux commit 84d08ff902f1 enforces, and since OOS pull request #793 "
      "was merged on 3 December 2026 OOS's device tree for the DHO requests that speed while it still configures four "
      "lanes. The FPGA's PCIe endpoint in the stock image advertises at most two lanes, so under OOS the stock image's "
      "link trains 2.5 GT/s on two lanes; with OOS's earlier request it trained 5.0 GT/s on two (the OOS maintainer's "
      "cold-boot readings on a "
      "DHO924S in that pull request, 2 December 2026). With 8b/10b coding, 2.5 GT/s is "
      "$2.5\\ \\text{GT/s} \\times 8/10 / 8 = 250$ MB/s per lane before the packets' headers and framing, so two lanes "
      "carry at most 500 MB/s, less than the 520 MB/s even before that overhead, and four lanes at most 1000 MB/s. "
      "The rates measured so far were all at 5.0 GT/s: the maintainer's own test images streamed up to 575 MiB/s, "
      "$575 \\times 1.048576 = 602.9$ MB/s, to the RK3399 on two lanes, and 752 MiB/s, 788.5 MB/s, when they trained "
      "all four lanes that the board wires; from there the limit seemed to lie on the RK3399's side (EEVblog OOS "
      "thread, post msg6412633, 25 November 2026). Snippets at $10^{6}$ pulses a second therefore need an own image "
      "whose endpoint trains all four lanes, which the root port's four-lane configuration allows; at 2.5 GT/s they "
      "would use $520/1000 = 52$ % of that link's raw rate, a throughput not yet measured at that speed. Our own OOS "
      "fork will try 5 GT/s again, with the device tree requesting it and commit 84d08ff902f1 reverted where the "
      "kernel carries it, and will run a soak test before that speed carries any measurement; if the trial passes, two "
      "lanes at 5 GT/s, on which the maintainer's test images streamed 602.9 MB/s, would also carry the snippets, at "
      "$520/602.9 = 86$ % of that measured rate. At $10^{5}$ "
      "pulses a second the 52 MB/s fit the stock two lanes. Ethernet carries 11.7 MB/s, measured over SSH "
      "on the scope's "
      "100 Mbit link (EEVblog post msg6405947). This is the most "
      "flexible place, and the right one for learning templates, for rare events and for Step 0, but at high rates "
      "it moves 32.5 times the data of the next design and keeps a host core busy. XIA gives the same reason for "
      "computing its pulse-shape values on the Pixie-500 Express itself: only a few values per pulse leave the "
      "module instead of full waveforms (manual extension, Section 1)."),
    FIG("snip", "mca_shape_snip",
        "Snippets to the host (Section 11), limited: the fast filter marks each pulse, its raw samples and tag go "
        "through the stream formatter and the PCIe DMA, and OOS fits amplitude, time, shape and pile-up in software. "
        "A 256-sample snippet is 520 B, 52 MB/s at $10^{5}$ pulses a second (Eq. @eq:snip), with $10^{8}$ "
        "multiply-adds a second on the host for four templates; the route suits learning templates, rare events and "
        "Step 0."),
    W("**A triggered dot-product engine (chosen).** A ring buffer holds the last 512 clocks of raw samples, 3.28 µs "
      "in 1.5 BRAM36. When the fast filter finds a pulse, its start enters a queue, and the engine reads the window "
      "from the ring, eight samples per clock aligned to the start, and forms $K$ dot products with weight vectors "
      "that OOS loads, each in a cascade of eight DSP48E1 that sums a clock's products, with a 48-bit accumulator "
      "over the window (Figure @fig:engine). A window of $L$ samples takes"),
    EQ("t_\\text{p} = \\frac{L/8 + 4}{f_\\text{clk}} = \\frac{512/8 + 4}{156.25\\ \\text{MHz}} = "
       "0.435\\ \\mu\\text{s} ,", "engine"),
    W("up to 2.30 million pulses a second at $L$ = 512 and 4.34 million at 256. With four vectors each pulse gets "
      "four numbers and a sum of squares for the residual, in two more 64-bit words of its list-mode record: 16 B "
      "against the 520 B of a 256-sample snippet. For pulse-shape discrimination the vectors are the gates of the "
      "charge comparison above, each with its baseline folded in as negative weights over samples before the pulse, "
      "so that every dot product leaves the engine baseline-subtracted, or a discriminant vector fitted on pulses of "
      "known type, the least-squares weights that beat the gates above; for energy and time they are a template and "
      "its time derivative, whose ratio gives the time. A tracker of the window's largest sample adds the maximum "
      "$M$. Counted with the rules of Section 7, the engine takes 1,900 LUTs, 1,050 flip-flops, 40 DSP48E1 and "
      "1.5 BRAM36, and the maximum 350 LUTs more (`scripts_archive/mca_shape_engine.py`); Eq. (@eq:fir) would ask "
      "16,384 slices for four vectors of 512 taps. Gates of ones need no multipliers, but three of them summed in "
      "adder trees instead of the DSP cascades take 1,800 LUTs, only 5 % less than the engine, and give up the "
      "templates and the folded baseline, so the engine is also the cheapest general way to the gate sums. For "
      "piled-up pulses it projects the window on the template at each of the fast filter's pulse times, and OOS "
      "solves the small linear system with the template's autocorrelation, so both heights come back without a "
      "snippet. OOS learns the templates from snippets taken at a low rate and loads them as weights. The cores' "
      "residual offsets, about 1.3 codes after mainline's correction (main note Section 5.8), add to each dot "
      "product a constant that depends on where the window starts within the clock; OOS subtracts it from a table "
      "of eight values per vector, measured on the baseline."),
    FIG("engine", "mca_shape_engine",
        "The triggered dot-product engine (Section 11), chosen: a ring buffer keeps the last 512 clocks of raw samples "
        "(3.28 µs, 1.5 BRAM36); the fast filter queues each pulse's start; the engine reads the window eight samples "
        "per clock and forms four dot products with weight vectors that OOS loads, gates with their baselines folded "
        "in or a template and its slope, in cascades of eight DSP48E1, with a sum of squares and the window's largest "
        "sample. Four numbers per pulse leave as two more 64-bit words of the list-mode record, and a 512-sample "
        "window takes 0.435 µs (Eq. @eq:engine). It takes 2,250 LUTs with the maximum, 40 DSP48E1 and 1.5 BRAM36."),
    W("**The rise time of the integrated pulse (open).** The classic modules' quantity needs the running integral of "
      "the pulse and the times at which it passes two fractions of its total, 10 and 90 % as the Ortec 552 uses them, "
      "or 0.8 to 0.9 as the optimum that Ortec's note quotes from Kuchnir and Lynch (p. 1). It fits behind the engine "
      "as a second pass over the same window (Figure @fig:risetime): the engine's first pass gives the total charge "
      "and the baseline, and the second re-reads the window from the ring, subtracts the baseline, forms the running "
      "sum within each clock and across clocks, and finds the first sample past each fraction of the total, latching "
      "the two sums around each crossing for OOS to interpolate on the 0.8 ns grid. Counted with the rules of "
      "Section 7 it takes 1,500 LUTs, 1,050 flip-flops and 2 DSP48E1, no block RAM, and the two passes over a "
      "512-sample window take 136 clocks, up to 1.15 million pulses a second (`scripts_archive/mca_shape_engine.py`). "
      "It stays open because the engine's gates and fitted vectors already discriminate; it earns its LUTs where a "
      "lab wants the classic modules' numbers, or where the rise time discriminates better, as Söderström et al. "
      "found above 100 keVee."),
    FIG("risetime", "mca_shape_risetime",
        "The rise time of the integrated pulse (Section 11), open: the engine's first pass gives the total charge and "
        "the baseline; a second pass re-reads the window from the ring, forms the running sum less the baseline, and "
        "finds the first samples past two fractions of the total, which OOS interpolates into a rise time to plot "
        "against energy, the quantity of the Ortec 552 and the classic zero-crossing modules. 1,500 LUTs and 2 DSP48E1; "
        "1.15 million pulses a second at 512 samples."),
    W("**A noise-weighted energy filter (open).** With the noise covariance measured on the baselines between "
      "pulses, with the detector connected, Eq. (@eq:gls) gives weights that the engine applies as one long vector of "
      "4,096 taps, 3.28 µs, in block RAM: 4 BRAM36 more and 516 clocks per pulse, 0.30 million pulses a second "
      "(Figure @fig:noise). By the paragraph on noise that is not white, it pays only where the detector's leakage "
      "noise matters, by at most the 7.5 % of the electronic line that the cusp gains, and hardly against the scope's "
      "own $1/f$ noise of the form of Eq. (6). The density measured on the user's unit on 1 V/div (main note Section "
      "5.13) has another form, rising below about 10 MHz to a hump near 10 kHz, which a trapezoid does not filter "
      "optimally; if the working ranges carry it (Section 10), the weights of Eq. (@eq:gls) from Step 0's records on "
      "those ranges are the filter for it, and what they gain over the trapezoid stays open until then. The long rise times of XRF and germanium need it behind the second boxcar of Eq. (18) rather "
      "than on the raw samples (Section 12)."),
    FIG("noise", "mca_shape_noise",
        "A noise-weighted energy filter (Section 11), open: baselines recorded between pulses, with the detector "
        "connected, give the noise covariance, Eq. (@eq:gls) the weights, and the engine applies them as one long "
        "vector of 4,096 taps in block RAM (4 BRAM36 more, 0.30 million pulses a second). It pays only where the "
        "detector's leakage noise matters, by at most the cusp's 7.5 % of the electronic line."),
    W("**One channel.** The MCA of design point M1 reduced to one channel, with design B and a 4096-channel "
      "histogram, list mode, the pulse snapshot, the pulser, the DAC stage, the clip monitor and the clipped-pulse "
      "logic, takes 24,368 LUTs (52.7 %), 7 DSP48E1 (4.4 %) and 46 BRAM36 (48.4 %). With the engine and the maximum "
      "it comes to 26,618 LUTs (57.6 %), 47 DSP48E1 (29.4 %) and 47.5 BRAM36 (50.0 %), with the rise time as well to "
      "28,118 LUTs (60.9 %) and 49 DSP48E1 (30.6 %), and with one of the engine's vectors made long for the "
      "noise-weighted filter to 51.5 BRAM36 (54.2 %); every variant fits "
      "(`scripts_archive/mca_shape_engine.py`). The one-channel mode is what gives 1.25 GSa/s; in the two-channel "
      "mode each channel has 625 MSa/s, and the engine's eight lanes then hold four samples of each."),
    W("**What it adds to the work.** Step 0 (Section 8) can already run all of this in software on the stock FPGA's "
      "frames: the Pixie's charge comparison with its default gates and with longer baselines, the rise time of the "
      "integrated pulse, templates averaged from clean pulses, the discrimination by gate sums, by fitted vectors and "
      "by templates, and the number of fits a second that the "
      "RK3399 manages. Step 1 then simulates the engine bit-exactly against that software and synthesises it alone, "
      "as for the other blocks (Section 9)."),
]


PX5_DOC = "PX5 data sheet (`sources/datasheets/Amptek_PX5_DataSheet.pdf`)"
PX5_TABLE = TABLE([
    ["Function", "PX5 and DP5 (Amptek)", "DHO MCA image (this plan)"],
    ["Converter", "an AD9236 (board photograph, DP5 User Manual, p. 2), 12 bit at 20 or 80 MHz behind an analog "
     "prefilter (PX5 data sheet, p. 2)",
     "12 bit at 1.25 GSa/s on one channel, one sample per 6.4 ns behind the boxcar (Section 5)"],
    ["Gain and range", "×0.75 to ×516, 1000 mV full scale at ×1 (PX5 data sheet, p. 2); the DP5's analog gains "
     "are switched in its prefilter (DP5 User Manual, p. 10)", "200 µV/div to 10 V/div, 8.74 divisions full scale "
     "(DHO900 data sheet, p. 7; main note Section 5.13), a digital gain trim (Section 6)"],
    ["Peaking time and flat top", "0.05–25.6 µs at 80 MHz in steps from 25 ns, 0.8–102.4 µs at 20 MHz, flat tops "
     "from 12.5 ns (Programmer's Guide B3, p. 209); trapezoid or cusp", "any multiple of 6.4 ns up to 6.6 µs, "
     "longer behind the second boxcar of Eq. (18) up to 105 µs; cusp open (Section 11)"],
    ["Fast channel", "50–800 ns at 80 MHz (Programmer's Guide B3, p. 210); pulse pairs resolved from 120 ns (PX5 "
     "data sheet, p. 2), at a fast peaking time of 100 ns (dead-time paper below, Figure 3)",
     "behind the boxcar at 6.4 ns, or on the raw samples at 0.8 ns (Section 3)"],
    ["Pile-up", "rejection over 1.05 peaking times; a secondary rejection by the rise of a four-clock average of the "
     "raw input (Programmer's Guide B3, p. 185)", "the inspector over the span of Eq. (14); the rise from the raw "
     "fast filter (this section)"],
    ["Baseline", "asymmetric restoration with set slew rates, and a symmetric mode", "baseline restorer "
     "(Section 6)"],
    ["Rise-time discrimination", "rejects a pulse whose slow peak exceeds its fast peak by a set ratio (Programmer's "
     "Guide B3, p. 190)", "the same ratio from design B's height and the fast filter's peak, or the rise itself"],
    ["Spectrum", "256 to 8192 channels of 24 bit", "4096 channels (16,384 in M3), 8192 in X1; list mode for any "
     "size (Section 6)"],
    ["Presets, scaler, counters", "time, counts, counts in a region or channel; MCS from 10 ms per channel",
     "Section 13"],
    ["Logic I/O", "8 SCA outputs, 2 digital outputs, 2 digital inputs, LVCMOS 3.3 V", "`AUX OUT`, and `AFG OUT` on "
     "the S models; inputs from the logic-analyser port (Section 13)"],
    ["Viewing the pulses", "DAC output of 0 to 1 V; oscilloscope traces on the computer", "the pulse snapshot with "
     "persistence (Section 6), and the scope itself"],
    ["Detector power", "bias ±100 V to ±1.5 kV, cooler with feedback, ±8.5 V or ±5 V", "none: an external supply"],
    ["Links", "USB 2.0 full speed, 10BASE-T Ethernet, RS-232", "100 Mbit Ethernet, USB 2.0 (main note Section 5.7)"],
])

DET_TABLE = TABLE([
    ["Detector (Amptek)", "Sensitivity", "Polarity", "Reset range", "Rise time", "Line", "Input rate"],
    ["FAST SDD, 25 mm²", "3.6 mV/keV", "positive", "−0.05 to 2 V", "below 35 ns", "126 eV at 1 µs, 122–129 eV "
     "at 4 µs, 134 eV at 0.2 µs (5.9 keV)", "above 1 Mcps"],
    ["Si-PIN, 6–25 mm²", "1 mV/keV", "negative", "−5 to +5 V", "not stated", "139–225 eV at 32 µs by area "
     "(5.9 keV)", "above 50 kcps"],
    ["CdTe, 25 mm²", "0.8 mV/keV", "positive", "−5 to +5 V", "up to 300 ns", "1.2 keV at 122 keV, below 0.8 keV "
     "at 59.5 keV", "about 50 kcps"],
])

SHARE_TABLE = TABLE([
    ["Detector, way in", "Range", "Full scale", "Scope's share at 1 µs", "at 4 µs"],
    ["FAST SDD, straight in", "500 mV/div", "1214 keV", "127 eV", "64 eV"],
    ["FAST SDD, behind the prefilter", "50 mV/div", "121 keV", "12.7 eV", "6.4 eV"],
    ["Si-PIN, straight in", "2 V/div", "17,480 keV", "1.8 keV", "0.9 keV"],
    ["Si-PIN, behind the prefilter", "10 mV/div", "87 keV", "9.2 eV", "4.6 eV"],
    ["CdTe, behind the prefilter", "50 mV/div", "546 keV", "57 eV", "29 eV"],
])

FPGA_NOTE = ""              # Amptek's documents at hand do not name the DP5's FPGA
PREAMP_PARAS = [
    W("**The prefilter's circuit.** The prefilter has four jobs: take the staircase's level away with a high-pass, "
      "keep each reset from driving the scope far out of its range, load the preamplifier no more than it allows, "
      "and add gain where the signal is small. Amptek's boards put an op-amp follower ahead of the high-pass, an "
      "ADA4841-1 on the DP5 (DP5 User Manual, Section 6.3, p. 14) and an ADA4898-1 on the PX5 (PX5 User Manual "
      "Rev B2, p. 7), because their converters sit behind gain stages and a 0–2 V input. The DP5's prefilter is the "
      "whole chain that the scope replaces (DP5 User Manual, Section 6.3, p. 14): the follower; a high-pass of 6.8 nF "
      "into 360 + 110 Ω, 3.2 µs, whose pole \"is zeroed in the digital logic\" as design B's $b$ zeroes ours; two "
      "switched gain stages, 1.1 to 102 in all; and an offset amplifier with a low-pass of 2.5 kΩ and 3 pF against "
      "aliasing, into a 0–2 V converter. The scope's ranges and vertical offset take the gain and offset stages' "
      "places, and the passive network's own second pole of 19 ns (PF1 below) the low-pass's. Amptek's older analog "
      "shaper for the XR-100CR, the PX2CR, has no follower: 4.7 nF and 1.74 kΩ, 8.2 µs, sit straight on the "
      "preamplifier and feed an AD844 at up to ×20, with a pole-zero resistor and capacitor drawn but marked \"do not "
      "install\" for the reset preamplifier (XR-100CR and PX2CR manual, revision of 13 October 2003, p. 30). The "
      "scope's input of 1 MΩ "
      "in parallel with 15 pF ± 3 pF (DHO900 data sheet, p. 7) allows a simpler way: the high-pass can be passive, "
      "a capacitor and resistors of a few kilohms that the input hardly loads, where a 50 Ω input would need a shunt "
      "of 50 Ω or less that the preamplifier would have to drive. Six designs were considered."),
    W("**PF1, a passive network on the scope's input (chosen).** Figure @fig:pfschem shows it with the FAST SDD's "
      "values. Each part has one job. $R_1$, 1.0 kΩ in series, keeps the load that the preamplifier sees at 1 kΩ or "
      "more at every frequency, which the FAST SDD's output requires (\"1 kΩ max. load\", FAST SDD specifications, "
      "p. 2), and limits the current at a reset. $C_1$, 330 pF C0G, is the high-pass's capacitor and blocks the "
      "staircase's level. $R_2$, 9.09 kΩ thin film, sets with $C_1$, the source and the scope's 1 MΩ the time "
      "constant and the attenuation $a$ of a step:"),
    EQ("\\tau_d = \\left(R_\\text{out} + R_1 + R_2 \\parallel R_\\text{in}\\right) C_1 = (0.1 + 1.0 + 9.01)\\ "
       "\\text{k}\\Omega \\times 330\\ \\text{pF} = 3.34\\ \\mu\\text{s} ,\\qquad a = \\frac{R_2 \\parallel "
       "R_\\text{in}}{R_\\text{out} + R_1 + R_2 \\parallel R_\\text{in}} = 0.891 ,", "pfnet"),
    W("with $R_\\text{out}$ = 100 Ω, the XR100's output resistor (DP5 User Manual, p. 16). A BAV199, a low-leakage "
      "double diode whose two diodes serve one polarity each, holds the node within about ±0.72 V at a reset, so that "
      "the scope recovers from a small overdrive instead of 1.7 V. It is there for the resets alone: normal pulses "
      "stay below 0.2 V at the node and never reach it, and the paragraphs from \"The clamp and the node's "
      "capacitance\" below show what it still does to them and argue the choice. At high "
      "frequencies $C_1$ is a short, and the node's resistance, $(R_\\text{out} + R_1) \\parallel R_2$ = 0.98 kΩ, "
      "forms with the node's capacitance $C_n$, the scope's 15 pF, the clamp's 3.8 pF and about 2 pF of the "
      "adapter's own, a second pole of 19 ns, 43 ns from 10 to 90 %: the network is a CR-RC shaper whose RC is the "
      "scope's input capacitance. It belongs on the BNC itself, with the cable before it, where the preamplifier's "
      "100 Ω drives the cable's 100 pF per metre; a metre of cable after it would slow the node to a time constant "
      "of about 0.12 µs (`scripts_archive/mca_passive_prefilter.py`)."),
    R("![Figure @fig:pfschem](figures/mca_prefilter_passive.png)\n\n*Figure @fig:pfschem. The passive prefilter on "
      "the scope's BNC, PF1 (Section 12), with the FAST SDD's default values: $R_1$ keeps the preamplifier's load at "
      "or above 1 kΩ and limits the current at a reset; $C_1$ and $R_2$, with the source and the scope's 1 MΩ, set "
      "$\\tau_d$ = 3.34 µs, 3.50 µs with the node's capacitance; a BAV199, its two diodes one per polarity, holds "
      "the node within about ±0.72 V at a reset; the scope's 15 pF, the clamp's 3.8 pF and the node's 0.98 kΩ form a "
      "second pole of 19 ns. Grey: the cable's capacitance, which the preamplifier's 100 Ω drives before the network. The variants "
      "change $C_1$ to 150 pF, or $R_1$ to 2.2 kΩ with $C_1$ of 330 pF or 1.8 nF. "
      "Script: `scripts_archive/mca_prefilter_schematic.py`.*"),
    W("**What the network adds.** Its resistors add little noise. $R_\\text{out} + R_1$ is white noise in series "
      "with the preamplifier, $4kT(R_\\text{out} + R_1)$, which a trapezoid reads as "
      "$\\sigma^{2} = 4kT(R_\\text{out} + R_1)/\\tau_r$. $R_2$'s current noise, $4kT/R_2$, reaches the step as a "
      "random walk on $C_1$, $\\sigma^{2} = (4kT/R_2)(\\tau_r/3 + \\tau_f/2)/C_1^{2}$, through the same step response "
      "as Eq. (@eq:pzk). For the FAST SDD at 1 µs they are 4.2 and 3.1 µV rms at 295 K, 3.4 eV FWHM together. With "
      "the scope's noise of Eqs. (1) and (6) added, divided by $a$ and by the factor of Eq. (@eq:pzk), and the "
      "input stage's corner of 0.57 MHz taken as a condition on these ranges, the variants give, with "
      "$R_2$ = 9.09 kΩ throughout and a restorer's corner of 100 Hz (`scripts_archive/mca_passive_prefilter.py`); "
      "the last column takes instead the densities measured on the user's unit, on the condition that the 1 V/div "
      "part is made after the range gain (`scripts_archive/mca_xrf_measured_noise.py`):"),
    TABLE([
        ["Network", "$R_1$", "$C_1$", "$\\tau_d$, Eq. (@eq:pfnet)", "Slow pole with the node", "$a$", "Second pole",
         "Network's noise", "Line with the scope", "Line, measured density, if made after the range gain"],
        ["FAST SDD, default", "1.0 kΩ", "330 pF", "3.34 µs", "3.50 µs", "0.891", "19 ns", "3.4 eV at 1 µs",
         "126 eV becomes 127.0 eV on 50 mV/div, 126.3 eV on 20 mV/div",
         "139.1 eV on 50 mV/div, 128.3 eV on 20 mV/div"],
        ["FAST SDD, high rates", "1.0 kΩ", "150 pF", "1.52 µs", "1.69 µs", "0.891", "18 ns", "4.9 eV at 1 µs",
         "127.2 eV on 50 mV/div, 126.4 eV on 20 mV/div", "155.4 eV on 50 mV/div, 131.3 eV on 20 mV/div"],
        ["Si-PIN or CdTe", "2.2 kΩ", "330 pF", "3.73 µs", "3.88 µs", "0.797", "37 ns", "32.9 eV at 25.6 µs",
         "Si-PIN: 139 eV becomes 193.7 eV on 10 mV/div", "Si-PIN: 434.5 eV on 10 mV/div"],
        ["Si-PIN or CdTe, long peaking", "2.2 kΩ", "1.8 nF", "20.4 µs", "20.5 µs", "0.797", "38 ns",
         "6.8 eV at 25.6 µs", "Si-PIN: 141.8 eV on 10 mV/div", "Si-PIN: 179.9 eV on 10 mV/div"],
    ]),
    W("On the plan's model the network therefore serves the FAST SDD at every peaking time, within 1 % of its line, and the Si-PIN and "
      "CdTe with the long time constant within 2 %, most of it the scope's input stage if its corner on 10 mV/div is "
      "that of 1 mV/div. At a reset the clamp holds the node near 0.72 V and $C_1$ recharges through "
      "$R_\\text{out} + R_1$: 1.2 mA for the FAST SDD's 2.05 V within 0.36 µs, and 4.0 mA for a Si-PIN's reset of up "
      "to 10 V through 2.2 kΩ, which is why $R_1$ is larger there; the DP5 manual loads an XR100 with 900 Ω to ground "
      "behind its 100 Ω when it attenuates its swing, 5 mA at 5 V (resistors R140 and R50, pp. 14 and 16), and the "
      "preamplifiers' own current limits are not documented. After the clamp releases, the node returns from 0.72 V "
      "to 18 mV in $\\tau_s \\ln(0.72/0.018) = 3.7\\,\\tau_s$ on the slow pole $\\tau_s$ of the clamp's paragraph below, "
      "12.9 µs with 3.50 µs, and the clamp's stored charge adds about 2 µs, 14.8 µs in the simulation below; that "
      "locks out 1.5 % of the time at $10^{5}$ X-rays of 5.9 keV a second and 15.3 % at $10^{6}$, about Amptek's "
      "15 µs, and the high-rate network's 6.2 µs, with the same stored charge, about half as much. "
      "C0G capacitors, within 30 ppm/K, and thin-film resistors, within 25 ppm/K, move $\\tau_d$ by 55 ppm/K at "
      "most; 10 K then moves a corrected height by 92 ppm at 1 µs, 0.5 eV at 5.9 keV, and by 283 ppm on the long "
      "network at 25.6 µs, until $b$ is recalibrated at the working temperature, as the DP5's Firmware Manager does "
      "(DP5 User Manual, p. 16)."),
    W("**What the measured density does behind the prefilter.** With the densities measured on the user's unit, if the "
      "part measured on 1 V/div is made after the range gain, the scope's share grows severalfold, because the "
      "pole-zero correction raises the low frequencies, where that density rises, by "
      "$|P|^{2} = 1 + 1/(2\\pi f\\tau_d)^{2}$ (Eq. (@eq:pzk)), about 24 at 10 kHz with 3.34 µs. The FAST SDD's line "
      "at 1 µs then becomes 139 eV on 50 mV/div and 128 eV on 20 mV/div, 10 and 1.8 % more, and at 4 µs 193 and "
      "139 eV; the Si-PIN's at 25.6 µs becomes 180 eV behind the long network and 435 eV behind the short one "
      "(Figure @fig:xrfmeas). The share is least at short rises, near 0.5 µs for the FAST SDD, 53 eV on 50 mV/div, "
      "and near 1.2 µs for the Si-PIN, 41 eV, and three things lower it: the smallest range that holds the pulses, "
      "a longer network, whose pole-zero factor boosts the hump less, and a shorter peaking time. Behind the long "
      "network, 1.8 nF and 18.2 µs, the FAST SDD gives 135 eV at 1 µs and 142 eV at 4 µs on 50 mV/div, and 127.5 "
      "and 128.8 eV on 20 mV/div, but its tails' mean, "
      "$10^{6}\\ \\text{s}^{-1} \\times 21.2\\ \\text{mV} \\times 18.2\\ \\mu\\text{s} = 0.39$ V, keeps it to rates "
      "well below $10^{6}\\ \\text{s}^{-1}$ on those ranges. CdTe, whose line is 1.2 keV at 122 keV, widens by 3.7 % "
      "at 4 µs and 16 % at 25.6 µs behind the long network on 50 mV/div, and by 0.6 and 2.7 % on 20 mV/div "
      "(`scripts_archive/mca_xrf_measured_noise.py`). Which column applies is for a density recorded on 10 and "
      "50 mV/div, the ranges of this section, to decide (Section 10)."),
    R("![Figure @fig:xrfmeas](figures/mca_xrf_measured_noise.png)\n\n*Figure @fig:xrfmeas. The scope's share of "
      "an XRF line behind the passive prefilter and design B's pole-zero correction (Section 12), against the "
      "trapezoid's rise time, with a flat top of a quarter of the rise: dashed, the plan's model, the white floor of "
      "Eq. (1) after the range gain and the input stage with its corner of 0.57 MHz; solid, the densities measured on "
      "the user's unit (main note Section 5.13), on the condition that the 1 V/div part is made after the range gain. "
      "(a) FAST SDD behind the 3.3 µs network on 50 and 20 mV/div; (b) Si-PIN on 10 mV/div behind the 20 µs and the "
      "3.7 µs networks. Grey dotted: the shares that widen the detector's line by 1 % and by 10 %. "
      "Script: `scripts_archive/mca_xrf_measured_noise_figure.py`.*"),
    W("**The clamp and the node's capacitance.** The clamp is there for the resets alone. A FAST SDD's reset of "
      "2.05 V would drive the node to −1.7 V, far outside the ranges of 10 to 50 mV/div, and the clamp holds it at "
      "about −0.72 V, so that the scope's input is overdriven by 0.72 V instead of 1.7 V. Normal pulses never reach "
      "the clamping level: a 40 keV X-ray, the largest of interest, gives 0.12 V at the node, and at $10^{6}$ X-rays "
      "of 5.9 keV a second the tails lift the node by 0.063 V on average, to 0.18 V at the top of such a pulse. The "
      "clamp's diodes nevertheless stay on the node during every pulse, and two of their properties reach the pulses. "
      "Their capacitance adds to $C_n$, and $C_n$ is part of the high-pass: the network has a second pole, and the "
      "slow pole that $b$ must match is $\\tau_s \\approx \\tau_d + a R_2' C_n$ to first order, with "
      "$R_2' = R_2 \\parallel R_\\text{in}$, 3.50 µs with the clamp chosen below instead of the 3.34 µs of "
      "Eq. (@eq:pfnet), while the gain falls from $a$ to $R_2' C_1/\\tau_s$ = 0.848. Each picofarad at the node "
      "moves $\\tau_s$ by 0.23 %, so $b$ is calibrated with the adapter on the scope that it serves, whose input "
      "capacitance varies by ±3 pF, and a capacitance that changes with the node's voltage moves $\\tau_s$, and with "
      "it the gain, with each pulse's height and with the rate. Their conduction below the clamping level competes "
      "with $R_2$'s current during each pulse and bends the energy scale, and a junction's conduction grows with "
      "temperature. A third property reaches only the resets: the diodes' stored charge after carrying a reset's "
      "current adds to the lockout. ngspice with the vendor's models of six candidates (Nexperia's SPICE models, "
      "filed in `sources/spice_models/`; `scripts_archive/mca_clamp_spice.py`) gives these, with $b$ and the gain "
      "calibrated on a step of 1 mV at the working temperature, for a FAST SDD's steps and a trapezoid of 1 µs rise; "
      "the last two rows keep only the diode that a reset turns on (the paragraph \"One diode for the reset's "
      "polarity only\" below), and Figure @fig:clampres draws the height errors and the recoveries:"),
    TABLE([
        ["Clamp", "Capacitance at 0 V and at +0.33 V, the pulses' side", "Conduction against $R_2$'s current at "
         "+0.33 V, 25 / 55 °C", "Height error at 40 keV, 25 / 55 °C", "The same on the tails of $10^{6}$/s",
         "Reset: lowest node, back to 18 mV"],
        ["One BAV99, a diode per polarity", "1.20 pF, 1.20 pF", "7.7 % / 41 %", "−276 / −1901 ppm",
         "−1546 / −9702 ppm (−62 / −388 eV)", "−0.61 V, 12.5 µs"],
        ["Two BAV99, two diodes in series per polarity", "0.60 pF, 0.60 pF", "0.24 % / 1.7 %", "−28 / −204 ppm",
         "−119 / −833 ppm (−4.8 / −33 eV)", "−1.15 V, 14.6 µs"],
        ["Two MMBT3904, base tied to collector, one per polarity", "12.8 pF, 13.5 pF", "0.004 % / 0.09 %",
         "−32 / −40 ppm", "−139 / −175 ppm (−5.6 / −7.0 eV)", "−0.69 V, 13.8 µs"],
        ["One BAV199, a diode per polarity (chosen)", "3.80 pF, 3.87 pF", "0.0008 % / 0.011 %", "−2.8 / −3.0 ppm",
         "−13 / −14 ppm (−0.5 / −0.6 eV)", "−0.72 V, 14.8 µs"],
        ["One BAV99 diode, for the reset's polarity only", "0.60 pF, 0.60 pF", "0.008 % / 0.07 %, its reverse "
         "current", "+75 / +617 ppm", "+112 / +942 ppm (+4.5 / +38 eV)", "−0.61 V, 12.5 µs"],
        ["One BAV199 diode, for the reset's polarity only", "1.90 pF, 1.75 pF", "below $10^{-5}$ %",
         "+47 / +47 ppm", "+107 / +107 ppm (+4.3 / +4.3 eV)", "−0.72 V, 14.7 µs"],
    ]),
    R("![Figure @fig:clampres](figures/mca_clamp_results.png)\n\n*Figure @fig:clampres. The ngspice results of the "
      "table above (Section 12), with the vendors' models. (a) Each clamp's height error at 40 keV in eV, where 1 eV "
      "is 25 ppm, for the pulse alone (open circles) and on the tails of $10^{6}$ X-rays of 5.9 keV a second (filled "
      "squares), at 25 and 55 °C, with $b$ and the gain calibrated on a step of 1 mV at each temperature; the axis is "
      "linear within ±0.1 eV and logarithmic beyond. (b) The node after a FAST SDD's reset of 2.05 V falling in "
      "50 ns, at 25 °C, as its distance from the level that it settles to, for no clamp and the four clamps with a "
      "diode per polarity; each curve starts near the node's lowest voltage, 1.7 V without a clamp and 0.72 V with "
      "the BAV199, whose short plateau is the 2 µs that its stored charge adds, and the grey lines at 18 mV and 1 mV "
      "mark the recovery. The single diodes for the reset's polarity reach 18 mV within 0.1 µs of their pairs. "
      "Script: `scripts_archive/mca_clamp_results_figure.py`.*"),
    W("Copies of the models with their junction capacitances set to zero tell the causes apart, and "
      "Figure @fig:clampcv shows the clamps' conduction and capacitance at the voltages that the pulses reach. The "
      "BAV99s' errors do not change without capacitance, so conduction makes them: a single BAV99 conducts 7.7 % "
      "of $R_2$'s current at 0.33 V at 25 °C and 41 % at 55 °C, and bends a 40 keV line on the tails by 62 eV at "
      "25 °C and by 388 eV at 55 °C; diodes in series share the voltage and conduct far less, but still bend it by "
      "33 eV at 55 °C. The transistors' errors vanish without capacitance, so their capacitance makes them: 12.8 pF "
      "that rises by 0.7 pF at ±0.33 V moves $\\tau_s$ with each pulse, the same at both temperatures, and moves the "
      "slow pole by 3 % besides. The BAV199's errors also fall without capacitance, to 2 ppm or less, near the "
      "0.5 ppm that the same calculation gives with no clamp at all, so its capacitance makes them too, but much "
      "less. It conducts almost nothing below 0.4 V, and its two junctions face opposite ways, so that a pulse "
      "biases one forward, whose capacitance rises, and the other in reverse, whose capacitance falls by as much to "
      "first order. The pair's capacitance therefore changes only with the square of the voltage, from 3.80 to "
      "3.87 pF at ±0.33 V, and it moves the line at 40 keV by 0.5 eV on the tails at either temperature. Its stored "
      "charge, the model's transit time of 1 µs, adds about 2 µs to a reset's recovery, about three times as much "
      "for a part at the data sheet's 3 µs at most (Nexperia BAV199 data sheet, Table 7)."),
    R("![Figure @fig:clampcv](figures/mca_clamp_curves.png)\n\n*Figure @fig:clampcv. What the candidate clamps of "
      "the passive prefilter do at the node's voltages (Section 12), at 25 °C with the vendors' models in ngspice: "
      "top, the clamp's current against the current in $R_2' = R_2 \\parallel R_\\text{in}$ at the same voltage; "
      "bottom, the change of the clamp's capacitance from its value at 0 V. Shaded: the voltages that the FAST SDD's "
      "pulses reach, up to 0.18 V at 40 keV on the tails of $10^{6}$ X-rays of 5.9 keV a second; dashed: the tails' "
      "mean, 0.063 V. The BAV199 conducts least, and its two junctions, facing opposite ways, cancel each other's "
      "change of capacitance to first order, which one junction alone does not; the BAV99s conduct, the single one "
      "through its reverse current. Script: `scripts_archive/mca_clamp_figure.py`.*"),
    W("**One diode for the reset's polarity only.** Resets always go the other way from the pulses: the FAST SDD's "
      "steps are positive and its resets drive the node negative, so only the diode with its anode on ground and its "
      "cathode on the node ever clamps, and the other diode touches only the pulses. Leaving that one out, as the "
      "last two rows of the table do, means that every pulse and the tails bias the remaining junction in reverse, so "
      "that it carries no forward current during a pulse, and that the node loses half of the clamp's capacitance: "
      "39 ns from 10 to 90 % instead of 43 ns with the BAV199. The reset is clamped as before, at −0.72 V and back to "
      "18 mV in 14.7 µs. Both parts nevertheless lose by it, each for its own reason. For the BAV199 the loss is its "
      "capacitance. A single junction's capacitance falls with the reverse voltage at first order, as "
      "$C_{j0}/(1 + V/V_J)^{M}$ with the model's $C_{j0}$ = 1.90 pF, $V_J$ = 1.27 V and $M$ = 0.352, by 0.53 pF/V "
      "at 0 V, from 1.90 to 1.75 pF at 0.33 V, and no second junction cancels it (Figure @fig:clampcv, bottom); the "
      "model follows the data sheet's typical curve, 1.91 pF at 0 V, 1.29 pF at 2.5 V and 0.70 pF at 20 V against "
      "the model's 1.90, 1.30 and 0.71 pF (Nexperia BAV199 data sheet, Figure 5). Each pulse then shortens "
      "$\\tau_s$ while it lasts, the more the higher it is, and comes out +6.8 ppm high at 5.9 keV and +47 ppm high "
      "at 40 keV alone, in proportion to its height, which puts a quadratic term into the energy scale. On the tails "
      "the node sits 0.063 V up, where the junction has 0.032 pF less and $\\tau_s$ is 75 ppm shorter; since a "
      "step's amplitude at the node is $R_2' C_1 h/\\tau_s$, every pulse comes out 75 ppm larger, less the 12 ppm "
      "that the mismatched correction takes back: +70 ppm at 5.9 keV and +107 ppm, +4.3 eV, at 40 keV, eight times "
      "the pair's error and a gain that moves with the rate. For the BAV99 the loss is its leakage. Its junction's "
      "0.60 pF barely changes with voltage, since the model's $M$ is 0.02, but its reverse current, 2.4 nA near 1 V "
      "at 25 °C and 26 nA at 55 °C in the data sheet's typical curve (onsemi BAV99L, Figure 2), which the model "
      "reproduces with its saturation current of 3.2 nA at 27 °C, is reached in the model within about 0.1 V. Near "
      "0 V it therefore acts as a conductance of 0.06 % of $R_2$'s at 25 °C, which the pulses switch off: +75 ppm at "
      "40 keV alone at 25 °C and +617 ppm at 55 °C, and +942 ppm, +38 eV, on the tails at 55 °C. The data sheet does "
      "not show how the leakage grows below 1 V, so that shape is the model's, while its size is the data sheet's. "
      "With one diode the adapter would also serve one polarity only, the Si-PIN's negative pulses needing the diode "
      "the other way round, and overloads in the pulses' direction would go unclamped."),
    W("**The clamp chosen, and what it does to normal pulses.** The design therefore takes one BAV199 with both of "
      "its diodes, one per polarity in one package, and only resets make it conduct. What it does to normal pulses "
      "is small and known. Its 3.8 pF slow the node's edge, 10 to 90 %, from 35 to 43 ns, against 36 ns with the "
      "series pairs, which the fast channel and the pile-up inspector see and the trapezoid does not, and move the "
      "slow pole from 3.47 to 3.50 µs, which $b$ takes up when it is calibrated with the adapter in place. The "
      "change of its capacitance with voltage, from 3.80 to 3.87 pF at 0.33 V, moves the line at 40 keV by "
      "−2.8 ppm alone and by −13 ppm, −0.5 eV, on the tails of $10^{6}$/s, at 25 and 55 °C alike "
      "(Figure @fig:clampres). Its conduction "
      "below the clamping level, 0.0008 % of $R_2$'s current at 0.33 V at 25 °C and 0.011 % at 55 °C, moves no line "
      "by more than 2 ppm, and its noise is nothing beside $R_2$'s: near 0 V the pair is a resistance of about "
      "$10^{11}$ Ω, against 9.09 kΩ. It clamps at 0.72 V against the series pairs' 1.15 V. The vendor's BAV99 model "
      "reproduces the onsemi BAV99L curve at 0.1 mA, 0.110 mA at 0.50 V (Figure 1 there), and conducts about twice "
      "that curve's extrapolation at 0.15 V; its junction potential, 0.0001 V, is set to 0.7 V in the copy used, "
      "since ngspice's temperature adjustment turns it negative above 27 °C, which changes only its capacitance. "
      "These are simulations with the vendor's models, which are least tied to measurement below 0.1 mA; Step 0 "
      "checks the clamp on the bench (Section 10)."),
    W("**What an energy calibration removes.** The table's errors are what is left after the calibration that a "
      "pulser's step gives, $b$ and the gain at the working temperature. Lines of known energy can take out more, but "
      "only the part of an error that stays put, and each clamp's error has three parts "
      "(`scripts_archive/mca_clamp_calibration.py`). The first is the error of a pulse alone, a fixed bend of the "
      "energy scale at one temperature, which a calibration with several lines removes as it removes the converter's "
      "bend (Section 3): −0.11 eV at 40 keV with the BAV199 pair, a cubic term since the error grows with the square "
      "of the height, and +1.9 eV with the single BAV199, a quadratic term. The second is the shift that the tails "
      "add. They hold the node at a mean level of $\\bar v = n h \\tau_s$ by Campbell's theorem (Section 6), with "
      "$n = 10^{6}\\ \\text{s}^{-1}$, the node's step $h$ = 18.0 mV for 5.9 keV and $\\tau_s$ = 3.50 µs, so "
      "$\\bar v$ = 63 mV, and that level follows the count rate and the energies in the spectrum. The trapezoid subtracts the level itself; what it "
      "cannot subtract is the level's effect on the clamp, and so on the gain. A calibration made at one rate "
      "therefore moves the lines when the sample or the rate changes, by the difference between the table's two "
      "columns: from no tails to $10^{6}$/s the 40 keV line moves by −0.41 eV with the BAV199 pair, +2.4 eV with the "
      "single BAV199, −3.6 eV with the series pairs, −4.3 eV with the transistors and −51 eV with one BAV99 per "
      "polarity at 25 °C, −312 eV at 55 °C, against 315 eV, the narrowest line that silicon gives at 40 keV by "
      "Eq. (@eq:fano). The gateware could correct this part with a gain that follows the node's level before each "
      "pulse, read from the raw samples, but only after that gain has been calibrated against the level for each clamp "
      "and temperature; applied pulse by pulse, the same correction would also take out most of the third part."),
    W("The third part varies from pulse to pulse, and no calibration of the energy scale removes it. Each pulse lands "
      "on its own sum of earlier tails, spread about the mean with an rms of $\\sigma_V = h\\sqrt{n\\tau_s/2}$, "
      "24 mV with the same values, so each pulse's gain differs from the next one's by "
      "$\\sigma_G = \\lvert \\mathrm{d}G/\\mathrm{d}V \\rvert\\, \\sigma_V$, the slope of the gain against the node's "
      "level times that spread. The slope at the mean follows from the table's shift with the shape of each "
      "mechanism: a parabola for a symmetric pair's capacitance, so that for the BAV199 pair "
      "$\\mathrm{d}G/\\mathrm{d}V = 2 \\times 5.1\\ \\text{ppm}/63\\ \\text{mV} = 0.16\\ \\text{ppm/mV}$ and "
      "$\\sigma_G$ = 3.9 ppm, 0.15 eV at 40 keV; a straight line for one junction's capacitance, 1.0 ppm/mV and "
      "24 ppm, 0.96 eV, for the single BAV199; and $\\cosh\\left(V/(mNV_T)\\right) - 1$ for the conduction of a pair "
      "with $m$ junctions in series per polarity, $N$ = 1.85 in the BAV99 model and $V_T = kT/q$, which gives 284 ppm "
      "for one BAV99 per polarity at 25 °C and about 1900 ppm, 76 eV, at 55 °C. Added in quadrature to the 315 eV "
      "line, as $\\sqrt{(315\\ \\text{eV})^{2} + (2.355\\,\\sigma_E)^{2}}$ with $\\sigma_E$ the spread in eV, the "
      "BAV199s widen it by less than 0.003 %, and one BAV99 per polarity by 0.4 % at 25 °C and about 15 % at 55 °C, "
      "where the exponential also makes the line lopsided. Conduction grows with temperature besides, so a clamp that "
      "conducts needs its calibration redone whenever the temperature moves: one BAV99 per polarity bends the 40 keV "
      "line by −11 eV alone at 25 °C and −76 eV at 55 °C, while the BAV199 pair's bend changes by less than 0.01 eV. "
      "The chosen clamp therefore needs nothing beyond the pulser's step; the single BAV199 would also serve after a "
      "calibration with several lines; and no calibration makes the BAV99s fit for changing rates or temperatures."),
    W("**How low a passive clamp can hold a reset.** A junction's current grows by a decade for every "
      "$N V_T \\ln 10$, 59 mV at 25 °C and 65 mV at 55 °C for an ideal junction ($N = 1$), so its knee cannot be "
      "sharp. At the largest voltage that a normal pulse puts on the node, $V_\\text{max}$, its differential "
      "conductance $I/(N V_T)$ must stay below a small fraction $\\varepsilon$ of the shunt's $1/R_2'$, and at the "
      "clamping level $V_c$ it must carry the reset's current $I_c$. Between the two lie"),
    EQ("V_c - V_\\text{max} = N V_T \\ln\\frac{I_c R_2'}{\\varepsilon\\, N V_T} ,", "clampfloor"),
    W("which for $N = 1$, $I_c$ = 1 mA and $\\varepsilon = 10^{-5}$ is 0.45 V at 25 °C and 0.49 V at 55 °C, and for "
      "5 mA and $\\varepsilon = 10^{-6}$ 0.55 and 0.60 V (`scripts_archive/mca_clamp_floor.py`). With "
      "$V_\\text{max}$ = 0.18 V, the top of a 40 keV pulse on the tails of $10^{6}$/s, the clamping level is at least "
      "0.63 to 0.73 V at 25 °C and 0.67 to 0.78 V at 55 °C, and higher for real junctions, whose recombination "
      "current, with $N$ near 2, dominates at low currents. The BAV199's 0.72 V sits on that floor. A Schottky diode "
      "or a germanium junction shifts the whole curve down, and a bias voltage moves the knee, but neither makes it "
      "steeper: a junction that passes 1 mA at 0.25 V passes 59 nA at rest, with 2 % of the shunt's conductance, and "
      "bends every pulse. A lower clamp needs gain. What it would buy is a smaller overdrive of the scope, whose "
      "recovery Step 0 measures (Section 10), and a shorter return of the node, but only with the logarithm of the "
      "level: from $V_c$ the node reaches 18 mV after $\\tau_s \\ln(V_c/18\\ \\text{mV})$, 12.9 µs from 0.72 V, "
      "9.2 µs from 0.25 V and 6.0 µs from 0.1 V, against about 2 µs with the switch of PF5 below."),
    W("**Why the passive network stops at its high-pass.** A passive shaper of more RC stages is easy to add at the "
      "1 MΩ input, a low-pass of the same time constant behind the high-pass, and the gateware would then read the "
      "pulse's peak as an analog multichannel analyser did. Read at its peak, a single CR-RC with equal time "
      "constants carries 1.77 times the noise of a trapezoid with the same footprint, and the four-pole "
      "semi-Gaussian 1.21 times (`scripts_archive/mca_direct_estimators.py`, and the paragraph \"Taking the height "
      "more directly\" in Section 11). An RC before the scope would also not lower the scope's own noise, which "
      "enters after it, would fix the shaping time in components and would slow the edge that the fast channel and "
      "the pile-up inspector use. The network's only RC is therefore its second pole of 18 to 38 ns, and the shaping "
      "stays in the gateware (Figure @fig:pf_passive)."),
    FIG("pf_passive", "mca_pf_passive",
        "PF1, a passive network on the scope's BNC, chosen (Section 12): a series resistor and capacitor, a shunt "
        "resistor and a clamp take the staircase's level away and pass the steps at 0.89, loading the preamplifier "
        "with 1 kΩ or more; the 1 MΩ input lets the shunt be 9.09 kΩ."),
    W("**PF2, a board with gain after the high-pass (open).** Gain between the high-pass and the scope divides the "
      "scope's input-stage noise, which is fixed in volts, so that it matters only where that noise does: at rise "
      "times of tens of microseconds, and for detectors of less than about 0.5 mV/keV. A design study of such a board "
      "took Amptek's layout with parts checked against their data sheets: a follower, an ADA4898-1 on ±8.5 V for "
      "preamplifiers that swing ±5 V, as on the PX5, or an ADA4841-1 on ±5 V, as on the DP5; a high-pass of 6.8 nF "
      "with switched shunt resistors for 1.6, 3.2 and 20 µs and a pole-zero trimmer; a clamp; an ADA4897-1 at ×3, "
      "1 nV/√Hz at 100 kHz and 81 ns to recover from an overdriven output (ADA4896-2/ADA4897-1 data sheet Rev. B, "
      "p. 3); and an OPA698 at ×1, ×2 or ×4, an amplifier that limits its output at set levels and recovers from "
      "the limit in 1 ns (TI SBOS258E, p. 5). With the high-pass's attenuation the board's gain is 2.4, 4.7 or 9.4. "
      "It needs linear supplies of its own; the OPA698 alone draws 15.5 mA. With the 20 µs high-pass and a gain of "
      "4.7, the Si-PIN's line at 25.6 µs widens by 0.1 % instead of the passive network's 2 % (the table of the "
      "time-constant paragraph above). With the densities measured on the user's unit, if the 1 V/div part is made "
      "after the range gain, the gain buys nothing, 96 eV against the passive network's 103 eV in the same table. "
      "Whether it is needed is for Step 0's noise spectrum on 10 mV/div to decide "
      "(Figure @fig:pf_gain)."),
    FIG("pf_gain", "mca_pf_gain",
        "PF2, a board with gain after the high-pass, open (Section 12): a follower, a high-pass of 1.6, 3.2 or 20 µs "
        "with a clamp, and a gain stage with a limiter, ×2.4 to ×9.4, on linear supplies of its own; it divides the "
        "scope's input-stage noise at long peaking times, if Step 0 finds that noise high on 10 mV/div."),
    W("**PF3, a DC-coupled amplifier with an offset servo (limited).** An integrator can hold an amplifier's output "
      "level at a set point instead of a high-pass. For a resistive-feedback preamplifier, whose steps decay and "
      "whose level stays bounded, that gives gain without a second pole, and the gateware's correction removes the "
      "preamplifier's own tail. For a reset preamplifier the servo would have to follow the staircase, which makes it "
      "a high-pass with the servo's time constant: with 0.1 ms the FAST SDD's tails at $10^{5}$ X-rays of 5.9 keV a "
      "second would sit $n h \\tau_s$ = 0.21 V above the set point (Figure @fig:pf_servo)."),
    FIG("pf_servo", "mca_pf_servo",
        "PF3, a DC-coupled amplifier with an offset servo, limited (Section 12): it suits resistive-feedback "
        "preamplifiers, whose level stays bounded; for a reset preamplifier the servo becomes a slow high-pass."),
    W("**PF4, a step-up transformer (rejected).** A pulse transformer would give gain without supplies, $N$ in "
      "voltage for a winding of 1 to $N$, and its magnetizing inductance with the source's resistance would itself be "
      "the high-pass. That time constant is the one that the gateware's correction must match, and it moves with the "
      "core's permeability, which changes with temperature and with the flux that the staircase leaves, while the "
      "leakage inductance and the winding capacitance ring on each edge. The FAST SDD needs no gain, and where gain "
      "helps, PF2 gives it with a time constant set by a C0G capacitor (Figure @fig:pf_transformer)."),
    FIG("pf_transformer", "mca_pf_transformer",
        "PF4, a step-up transformer, rejected (Section 12): gain without supplies, but its magnetizing inductance is "
        "the high-pass, and that time constant moves with the core's temperature and flux, while the edges ring."),
    W("**PF5, a switch that restores the node after each reset (open, lower priority).** The reset's lockout can be "
      "cut at its root "
      "instead of at its level. On a FAST SDD, whose pulses are positive, a reset is the only excursion of the node "
      "below about −0.3 V. A comparator there fires a one-shot that closes a switch from the node to ground for about "
      "2 µs. While it is closed, $C_1$ recharges through $R_\\text{out} + R_1 + R_\\text{on}$, with a time constant "
      "of 0.37 µs for $R_\\text{on}$ = 10 Ω, and the node stays within $R_\\text{on}$ times the 1.85 mA peak of "
      "ground, 18 mV. When it opens, the charge still missing on $C_1$ appears at the node as "
      "$0.891 \\times 2.05\\ \\text{V} \\times e^{-t/0.37\\ \\mu\\text{s}}$, below 18 mV after 1.7 µs and below 1 mV "
      "after 2.8 µs. With about 0.1 µs for the comparator and the switch to act, during which the BAV199 holds the "
      "edge, a reset then locks out about 1.9 µs instead of 14.8 µs: 2 % of the time at $10^{6}$ X-rays of 5.9 keV a "
      "second instead of 15 %, while the scope sees 0.72 V for 0.1 µs instead of a decay over 15 µs "
      "(`scripts_archive/mca_clamp_floor.py`). Between resets the open switch sits on the node like the clamp, so its "
      "off capacitance and leakage must meet the clamp's limits: a few picofarads that change little with voltage, "
      "and well below a nanoampere. Its charge injection lands on $C_1 + C_n$ when it opens, 0.86 mV for 0.3 pC and "
      "2.9 mV for 1 pC, and decays on $\\tau_s$. @PARTS@It needs a supply and a polarity setting, since the "
      "Si-PIN's resets are positive, and the bench must show that the scope's input recovers from the brief "
      "overdrive. It pays where the lockout does, above about $10^{5}$ X-rays a second. It also turns a passive "
      "adapter into a powered board with a comparator, a one-shot and a switch, each of which must leave the pulses "
      "alone, so it ranks below PF1 for its complexity and waits until Step 0 shows what the lockout and the scope's "
      "overdrive cost in practice (Figure @fig:pf_reset_switch)."),
    FIG("pf_reset_switch", "mca_pf_reset_switch",
        "PF5, a switch that restores the node after each reset, open with lower priority for its complexity "
        "(Section 12): a comparator on the node fires a "
        "one-shot at each reset, and a switch with little charge and capacitance holds the node at ground while the "
        "high-pass capacitor recharges, so that a reset costs about 2 µs instead of 15 µs; it needs a supply and a "
        "polarity setting, and the bench must show the scope's recovery from the brief overdrive."),
    W("**PF6, an op-amp precision clamp on the node (limited).** An op-amp that compares the node with ±0.25 V and "
      "sinks the reset's current through a diode inside its loop sharpens the knee by its gain and clamps at "
      "0.25 V. Between resets, though, its output waits against a rail, and it must come out of saturation before it "
      "can take the edge, which the passive clamp still has to hold; its input adds capacitance and leakage at the "
      "node; and the node still returns on $\\tau_s$, in 9.2 µs from 0.25 V instead of 12.9 µs from 0.72 V. PF2's "
      "limiting amplifier clamps the scope's own input in the same way, recovering in 1 ns, and does not hasten the "
      "node's return either. On the same kind of active board, PF5 gives about 2 µs per reset and PF6 about 9 µs "
      "(Figure @fig:pf_precision_clamp)."),
    FIG("pf_precision_clamp", "mca_pf_precision_clamp",
        "PF6, an op-amp precision clamp on the node, limited (Section 12): gain sharpens the clamp's knee to ±0.25 V, "
        "but the op-amp waits saturated between resets, loads the node, and the node still returns on the slow pole, "
        "in about 9 µs instead of 13 µs."),
]
NOISE_SENTENCE = (
    "On the most sensitive range, 1 mV/div, measurements posted on the EEVblog forum give a white floor of 3.2 nV/√Hz "
    "and a $1/f$ corner of 0.57 MHz, which Section 3 (\"What has been measured on the most sensitive range\") derives "
    "and checks. On 50 mV/div the noise made after the range gain, 489 µV rms per sample by Eq. (1) or 19.5 nV/√Hz "
    "by Eq. (5), has 38 times the input stage's white density, and on 20 mV/div, at 7.8 nV/√Hz, 6 times. With the "
    "input stage and its $1/f$ part added by Eq. (6), the FAST SDD's 12.7 eV at 1 µs becomes 13.2 eV on 50 mV/div, "
    "and its 5.1 eV on 20 mV/div becomes 6.2 eV (`scripts_archive/mca_prefilter_noise.py`). On 1 V/div the user's "
    "measurement shows the noise rising below about 10 MHz to a hump of about 17 µV/√Hz near 10 kHz (main note "
    "Section 5.13); whether that part is made after the range gain, and so appears on these ranges in proportion, "
    "is open (Section 10), and the network's table below gives what it would do here.")
B4 = "the DP5 Product Migration Guide Rev B4 (2009)"
PARITY_EXTRA = [
    "*The noise Gaussian and the spectrum's zero.* The DP5 can histogram the minima of the shaped stream as well as "
    f"its maxima, which records the noise peak and the true zero of the spectrum, and it adds a spectrum offset in "
    f"steps of 1/32768 of full scale ({B4}, pp. 22, 31 and 36). Design B's restorer samples the trapezoid between "
    "pulses, so a histogram of those samples gives the noise peak, and its bin selection takes an offset.",
    "*One clock instead of two.* The DP5 runs at 20 or 80 MHz and every time setting scales by four with the choice "
    f"({B4}, pp. 9 and 23); the image keeps its clock and lengthens the shaping behind the second boxcar.",
    "*Readout without a pause.* The DP5 stops its MCA while a sequencer copies the spectrum to SRAM, 2.50 ms for "
    f"8192 channels at 80 MHz ({B4}, pp. 20–21), and its list mode was still announced for a later firmware "
    "(pp. 2 and 9); the image's list mode builds spectra on the host with no pause at all.",
    "*The detector supply's interlock.* With the DP5, the PC5 board sets the bias and the cooler in software, and the "
    f"DP5 refuses to power it when the bias polarity set on the PC5 does not match its own setting ({B4}, pp. 18, "
    "22 and 36). An external supply beside the scope should keep such an interlock.",
]


def xrf_paragraphs():
    assert NOISE_SENTENCE is not None
    P = [W(
        "**What the PX5 and the DP5 offer, against the MCA image.** The PX5 digitizes the preamplifier's output behind "
        "an analog prefilter, shapes it in an FPGA with a fast channel for pulse selection beside the shaping, and "
        "supplies the detector's bias and cooler (PX5 data sheet, block diagram on p. 4, filed as "
        "`sources/datasheets/Amptek_PX5_DataSheet.pdf`). Inside it is the DP5, which "
        "Amptek also sells as a board, with the PC5 board for the detector's supplies, and as the DP5-X; Amptek's "
        "FAST SDD, Si-PIN and CdTe detectors run on any of them (their user manuals, p. 6). The table sets the "
        "family's specifications against what the plan already has:")]
    P.append(PX5_TABLE)
    P.append(W(
        "The sources are the PX5 data sheet, Amptek's \"Digital Products Programmer's Guide\" Rev B3 (February 2020) "
        "and the DP5 User Manual (PDF of December 2016), all in `sources/datasheets/`. Nothing in the table needs "
        "more than the XC7Z015 offers; how each function maps onto the gateware follows below."))
    P.append(W(
        "**The detectors, and the line the scope must not widen.** Amptek's three detector families use reset "
        "preamplifiers, with steps of 0.8 to 3.6 mV per keV (their user manuals, p. 6 each). A reset preamplifier has "
        "no feedback resistor, so each X-ray's step stays on its feedback capacitor and the next one stacks on top: "
        "the output climbs as a staircase, at the count rate times the mean step plus the slope of the leakage "
        "current, through the reset range in the table, until the preamplifier resets it. On the time scale of one "
        "pulse each X-ray is a clean step, rising in less than 35 ns on the FAST SDD; over many steps the staircase is "
        "a ramp, a sawtooth with one tooth per reset, about 1 ms long at $10^{5}$ X-rays of 5.9 keV a second on a "
        "FAST SDD. A resistive-feedback preamplifier instead lets each step decay with its own time constant, so its "
        "output stays near the baseline:"))
    P.append(DET_TABLE)
    P.append(W(
        "The narrowest line a silicon detector can give is the Fano limit, set by the statistics of the "
        "$E/\\varepsilon$ electron–hole pairs that an X-ray of energy $E$ frees, $\\varepsilon$ each, with the Fano "
        "factor $F$:"))
    P.append(EQ("\\text{FWHM}_F = 2.355\\sqrt{F\\,\\varepsilon\\,E} = 2.355\\sqrt{0.119 \\times 3.749\\ \\text{eV} "
                "\\times 5895\\ \\text{eV}} = 120.8\\ \\text{eV}", "fano"))
    P.append(W(
        "at Mn Kα, with $F$ = 0.119 and $\\varepsilon$ = 3.749 eV measured with a Skipper-CCD at 123 K (D. Rodrigues "
        "et al., \"Absolute measurement of the Fano factor using a Skipper-CCD\", arXiv:2004.11499v3, Table III), or "
        "123.6 eV with $F$ = 0.128 and $\\varepsilon$ = 3.650 eV measured at 185 K (I. V. Kotov, H. Neal and P. "
        "O'Connor, \"Pair creation energy and Fano factor of silicon measured at 185 K using ⁵⁵Fe X-rays\", accepted "
        "manuscript BNL-205790-2018-JAAM, abstract). The FAST SDD's 126 eV at 1 µs therefore holds 25 to 36 eV of "
        "electronic noise in quadrature. The scope's share follows from Eq. (3), since its noise sits at a fixed level "
        "per full scale: with a sensitivity $S$ in mV/keV, a range of $V_\\text{div}$ and a rise time $\\tau_r$,"))
    P.append(EQ("\\text{FWHM}_\\text{scope} = 1.05\\times10^{-4}\\,\\frac{8.74\\,V_\\text{div}}{S}\\,"
                "\\sqrt{\\frac{1\\ \\mu\\text{s}}{\\tau_r}} = 1.05\\times10^{-4} \\times "
                "\\frac{437\\ \\text{mV}}{3.6\\ \\text{mV/keV}} = 12.7\\ \\text{eV}", "xrfshare"))
    P.append(W(
        "for the FAST SDD on 50 mV/div at 1 µs, with the white −50 dBFS per sample of Eq. (1). In quadrature with "
        "126 eV that is 0.5 % more. That is the white floor alone: the density measured on the user's unit on 1 V/div "
        "rises toward low frequencies (main note Section 5.13), which the prefilter's pole-zero correction raises "
        "further, and the network's table below gives the lines with it."))
    P.append(W(
        "**Why the preamplifier cannot go straight in.** Straight into the scope, the converter sees the staircase's "
        "absolute level, which on a FAST SDD can be anywhere between −0.05 and 2 V, so the window must be over 2 V "
        "wide to measure steps of 21 mV, those of Mn Kα. The staircase does the processing no harm: a trapezoid "
        "answers a ramp of slope $s$ with the constant $s(\\tau_r + \\tau_f)$, which the baseline restorer removes, "
        "and the resets are locked out. It costs range, and the range decides the share: the scope's noise is a fixed "
        "fraction of the full scale (Eq. 1), so by Eq. (@eq:xrfshare) its share follows the energy that the full "
        "scale spans. The table gives the range that each way in needs (`scripts_archive/mca_xrf_numbers.py`):"))
    P.append(SHARE_TABLE)
    P.append(W(
        "Straight in, the FAST SDD's window of over 2 V needs 500 mV/div in the ranges' steps of 1, 2 and 5, a full "
        "scale of 1214 keV for X-rays below 40 keV, whose largest step, 0.14 V, uses 3 % of it, and the scope then "
        "adds as much as the detector's whole line at 1 µs; a Si-PIN's or a CdTe's ±5 V cannot be used at all. Even "
        "a range set between the steps of 1, 2 and 5, if the front end's gain allows it, would need 270 mV/div and "
        "leave 69 eV at 1 µs and 34 eV at 4 µs (`scripts_archive/mca_prefilter_noise.py`). Behind a prefilter whose "
        "high-pass takes the staircase's level away, the steps alone set the range, with the largest X-ray at half "
        "of it, as the DP5 places its largest steps at 1 V of its converter's 0–2 V to leave room for pile-up (DP5 "
        "User Manual, Section 6.3, p. 14), and the white floor's share falls below 1 % of every line. "
        f"{NOISE_SENTENCE}"))
    P.append(W(
        "**The DP5's converter against the scope's.** The DP5 digitizes with an AD9236BRUZ-80, a 12-bit converter "
        "for 80 MSPS: the board photograph in the DP5 User Manual (p. 2; board DP5-Z01 Rev B0, dated 03/08 on its "
        "silkscreen) shows it marked AD9236 BRUZ-80 and #0724, and the PX5 has the DP5's converter and FPGA (PX5 User "
        "Manual Rev B2, p. 8). It runs at 80 MHz for the short peaking times, or at 20 MHz, the clock of the DP4 and "
        "the PX4 before it (the DP5 Product Migration Guide Rev B4 (2009), pp. 5 and 23). The DP4 carries an "
        "AD9235BRU-20, the 20 MSPS grade of the same family, and a Spartan-II XC2S150 marked 5C, the slower −5 speed "
        "grade in the commercial range of 0 to 85 °C junction temperature (Xilinx DS001 v2.9, p. 5), with 3,888 logic "
        "cells and 48 kbit of block RAM (its Table 1, p. 2), as read on a photograph of the DP4's board, which is not "
        "on file. The data sheets "
        "give the SNR at a −0.5 dBFS input: for the AD9236, 70.9 dB typical at 2.4 MHz and 25 °C and 68.6 dB "
        "guaranteed over temperature (Rev. C, Table 2, p. 4); for the AD9235-20, 70.8 dB typical and 70.0 dB "
        "guaranteed (Rev. D, Table 4, p. 5); both on the 2 V span that the DP5's 0–2 V uses. Referred to a "
        "full-scale sine, as the plan's dBFS are (Eq. (1)), the AD9236's noise per sample is "
        "$L_\\text{FS} = -(70.9 + 0.5) = -71.4$ dBFS, 0.39 LSB rms, or 11.6 bits of noise alone. Its Figure 12 "
        "(p. 11) keeps the SNR in dBFS flat from −30 to −0.5 dBFS, so the 0.5 dB carries over, and its input-referred "
        "noise of 0.28 LSB rms (Table 1, p. 3) with the quantization's $1/\\sqrt{12}$ LSB gives 71.1 dBFS, within "
        "0.3 dB. Its Figure 14 keeps the SNR within 0.4 dB from 1 to 80 MSPS, so the 20 MHz clock keeps the noise per "
        "sample and spreads it over a quarter of the band. By Eq. (9) that is "
        "$-71.4 - 10\\log_{10}(4\\times10^{7}) = -147.4$ dBFS/Hz at 80 MHz and "
        "$-71.4 - 10\\log_{10}(10^{7}) = -141.4$ dBFS/Hz at 20 MHz, and the AD9235-20 gives −141.3 dBFS/Hz. The data "
        "sheets are filed in `sources/datasheets/`."))
    P.append(W(
        "By Eqs. (3) and (9) the line per full scale goes as $10^{L_d/20}$, so at equal use of the range two "
        "converters' shares of the line stand in the ratio $10^{\\Delta L_d/20}$. Against the DHO's −138.0 dBFS/Hz in "
        "the one-channel mode that is $10^{-9.4/20} = 0.34$ for the DP5 at 80 MHz, 0.44 at its guaranteed minimum, "
        "0.67 at 20 MHz and 0.68 for the DP4, with the Red Pitaya's −141.9 dBFS/Hz at 0.64 (Figure @fig:dp5adc). Per "
        "sample the DHO's channel is 21.4 dB noisier, 8.0 against 11.6 bits, and its 15.6 times faster sampling gives "
        "back $10\\log_{10}(1250/80) = 11.9$ dB of that against 80 MHz and 18.0 dB against 20 MHz. The Red "
        "Pitaya's converter alone is quieter still. Red Pitaya names it as an LTC2145-14 (the STEMlab 125-14 hardware "
        "page, filed in `sources/web_pages/`), whose data sheet gives 73.1 dBFS typical at 5 MHz and 71.4 dBFS "
        "guaranteed at 70 MHz over temperature, at 125 MSa/s on the 2 V range (Rev. A, p. 5), the value that its "
        "transition noise of 1.25 LSB rms of 14 bits gives with the quantization (p. 4). By Eq. (9) that is "
        "$-73.1 - 10\\log_{10}(6.25\\times10^{7}) = -151.1$ dBFS/Hz, a line 0.22 times the DHO's and 0.66 times the "
        "DP5's at 80 MHz. The board measures 3.5 codes against the converter's 1.28, 8.7 dB more, or 9.2 dB by the "
        "0.45 mV reading of Section 3, so the Red Pitaya's input stage, not its converter, sets its −141.9 dBFS/Hz. "
        "The DP5 and the scope both put the largest X-ray at half the range, so the table's shares scale by these "
        "ratios: the FAST SDD's 12.7 eV "
        "at 1 µs on 50 mV/div would be 4.3 eV with the DP5's converter at 80 MHz, 0.06 % on the 126 eV line instead "
        "of 0.5 %, the Si-PIN's 9.2 eV would be 3.1 eV and the CdTe's 57 eV 19 eV "
        "(`scripts_archive/mca_dp5_converter_noise.py`). Two things flatter the DP5 here. The data sheets' figures "
        "are the converters' alone, and the DP5's prefilter, gain and offset amplifiers add noise that Amptek does "
        "not state, while the DHO's −50 dBFS per sample is measured on the whole channel, input stage included. And "
        "the ENOB of 11.5 bits that the AD9236's data sheet gives (Table 2, p. 4) counts harmonic distortion too, "
        "which in a spectrometer bends the energy scale, a fixed error that a calibration with several lines removes "
        "(Section 3), rather than widening the line. The dual AD9238, built on the AD9235's core (Rev. D, p. 16), "
        "gives the same 70.3 to 70.4 dB at 20, 40 and 65 MSPS (Table 2, p. 5). The DP5's converter is thus 9.4 dB "
        "quieter per hertz than the scope's channel, yet with the white floor the scope's share adds 0.5 % to the "
        "FAST SDD's line at 1 µs and less to the others, so where the detector sets the line the better converter "
        "buys little. With the density measured on 1 V/div, if its low-frequency part is made after the range gain, "
        "the scope's share behind the prefilter at 1 µs is 59 eV on 50 mV/div, 10 % on the line (the network's table "
        "below), and that part, not the white floor, sets what the scope adds; the data sheets give no low-frequency "
        "noise for the DP5's converter or the Red Pitaya's to set beside it."))
    P.append(R("![Figure @fig:dp5adc](figures/mca_dp5_converter.png)\n\n*Figure @fig:dp5adc. The noise density per "
               "full scale of the DHO in its three channel modes, the Red Pitaya as measured and its converter alone, "
               "and the converters of Amptek's DP4 and DP5 (Section 12), by Eq. (9), with the line each gives "
               "relative to the DHO's one-channel mode at equal use of the range on the top axis. The DHO and the Red "
               "Pitaya are measured (Section 3); the converters are the data sheets' typical SNR referred to full "
               "scale, with a bar to the minimum guaranteed over temperature (AD9236 Rev. C, Table 2, p. 4; AD9235 "
               "Rev. D, Table 4, p. 5; LTC2145-14 Rev. A, p. 5, whose minimum is given at 70 MHz); the noise of the "
               "DP4's and DP5's analog stages is not included. "
               "Script: `scripts_archive/mca_dp5_converter_figure.py`.*"))
    P.append(W(
        "**XR1, straight into an input, DC coupled (limited).** For a reset preamplifier, $b$ = 1 in Eq. (12): the "
        "steps need no correction, but the range has to hold the staircase up to the reset level, since the offset, "
        "±1 V up to 65 mV/div and ±8 V up to 270 mV/div (DHO900 data sheet, p. 7), sets a level and cannot follow a "
        "ramp (Figure @fig:xrf_direct). It suits resistive-feedback preamplifiers, whose tails the correction of "
        "Eq. (12) removes as for germanium (Section 4), at the range that the autorange of Section 6 picks."))
    P.append(FIG("xrf_direct", "mca_xrf_direct",
                 "XR1, the preamplifier straight into an input, DC coupled, limited (Section 12): the converter sees "
                 "the staircase's absolute level, anywhere between −0.05 and 2 V on a FAST SDD, which the offset "
                 "cannot follow, so the window must be over 2 V wide for steps of 21 mV, 500 mV/div, where the "
                 "scope's share equals the detector's line at 1 µs. Right for resistive-feedback preamplifiers."))
    P.append(W(
        "**XR2, through the input's AC coupling (rejected).** The coupling is slow against the ramp. At $10^{5}$ "
        "X-rays of 5.9 keV a second a FAST SDD's ramp climbs "
        "$s = 10^{5}\\ \\text{s}^{-1} \\times 5.9\\ \\text{keV} \\times 3.6\\ \\text{mV/keV} = 2.1$ kV/s and resets "
        "after $T = 2.05\\ \\text{V}/s = 0.97$ ms, while a coupling corner of 10 Hz has a time constant of 16 ms. A "
        "high-pass that slow removes only the sawtooth's mean: its exact periodic output runs from −1.04 V after each "
        "reset to +1.01 V before the next, the whole 2.05 V, so the range must hold as much as in XR1 "
        "(`scripts_archive/mca_prefilter_noise.py`). A high-pass takes the ramp away only with a time constant short "
        "against $T$, and then leaves the offset $s\\tau$ of Eq. (@eq:pf) below; holding that under 0.5 V takes a "
        "time constant below 0.24 ms, a corner above 680 Hz. The DHO900 data sheet does not specify its coupling's "
        "corner (it lists DC, AC and GND coupling only, p. 7); the fast high-pass is XR3's (Figure @fig:xrf_ac)."))
    P.append(FIG("xrf_ac", "mca_xrf_ac",
                 "XR2, through the input's AC coupling, rejected (Section 12): a coupling corner of hertz is slow "
                 "against the reset interval of about a millisecond, so it removes only the sawtooth's mean, and the "
                 "range must still hold the whole 2 V swing, as in XR1."))
    P.append(W(
        "**XR3, behind a prefilter as in the DP5 (chosen).** The DP5's own front end shows what such a board needs "
        "(DP5 User Manual, Section 5.1, p. 10): an ADA4841 as a unity-gain buffer for the preamplifier's output, a "
        "high-pass of C69 = 6.8 nF into R23 + R26 = 360 + 110 Ω that removes the preamplifier's offset, and an AD829 "
        "gain stage with switched gains, 16 on the DP5, for an input range of ±4.5 V; board revision D adds a "
        "pole-zero network across the capacitor for resistive-feedback preamplifiers. Its high-pass turns a step $h$ "
        "and a ramp of slope $s$ into"))
    P.append(EQ("v(t) = h\\,e^{-t/\\tau_d} ,\\qquad v_\\text{ramp} = s\\,\\tau_d ,\\qquad \\tau_d = 6.8\\ \\text{nF} "
                "\\times 470\\ \\Omega = 3.2\\ \\mu\\text{s} ,", "pf"))
    P.append(W(
        "a pulse that the correction of Eq. (12), with $b = e^{-1/(\\tau_d f)} = 0.998$ at the front's "
        "156.25 MSa/s, turns back into a step, on an offset of $s\\tau_d$ = 6.8 mV at the 2.1 kV/s above, which the "
        "baseline restorer follows. The prefilter does no shaping: the high-pass only takes the staircase's level "
        "away, and the pole-zero correction and the trapezoid run in the gateware, as in the DP5, whose manual has the "
        "digital logic zero the high-pass's time constant (DP5 User Manual, Section 6.3, p. 14). A reset of 2 V decays through the same high-pass to 18 mV in 15 µs, the lockout "
        "that Amptek recommends for the FAST SDD at high rates (\"FAQ: High rate performance in Amptek FAST SDD "
        "detectors\", p. 4), and a clamp after the high-pass keeps it from overloading the scope's range. The FAST "
        "SDD's 3.6 mV/keV need no gain, as the table shows; the Si-PIN's 1 mV/keV fit 10 mV/div for X-rays up to "
        "40 keV and the CdTe's 0.8 mV/keV fit 20 mV/div up to about 137 keV and 50 mV/div up to 150 keV, without "
        "gain, and gain after the high-pass helps them only at long peaking times, and only while the scope's "
        "low-frequency noise is not made after the range gain, as the prefilter's designs below show "
        "(Figure @fig:xrf_prefilter)."))
    P.append(FIG("xrf_prefilter", "mca_xrf_prefilter",
                 "XR3, a prefilter as in the DP5, chosen (Section 12): a CR high-pass of about 3.2 µs that takes the "
                 "staircase's level away, and a clamp, passive on the scope's BNC or on a board with gain, between "
                 "the preamplifier and the scope; the autorange sets the range, and design B's pole-zero correction on "
                 "the high-pass restores the steps. The detector's bias, cooler and preamplifier rails come from an "
                 "external supply, which the PX5 and the PC5 board contain."))
    P.append(W(
        "**The signals along the chain.** Figure @fig:signals follows one X-ray of Mn Kα on a FAST SDD through it. "
        "At the preamplifier's output the step of 21.2 mV sits on whatever level the staircase has reached, here "
        "1.234 V. Behind the high-pass that level is gone, and the step is a pulse of the same height that decays with "
        "$\\tau_d$, which a range of 50 mV/div holds. In the gateware the pole-zero correction of Eq. (12) restores "
        "the step, and the trapezoid takes the mean of the corrected signal over one window minus its mean over an "
        "earlier one, so that its flat top is the step's height. The prefilter itself does no shaping."))
    P.append(R(
        "![Figure @fig:signals](figures/mca_prefilter_signals.png)\n\n*Figure @fig:signals. The signals along the "
        "prefilter chain for one X-ray, synthetic traces (Section 12): (a) the preamplifier's step of 21.2 mV for "
        "Mn Kα on a FAST SDD, on the staircase's level of 1.234 V; (b) the pulse behind the analog high-pass of "
        "3.2 µs, which the scope samples at 156.25 MSa/s; (c) in the gateware, the pole-zero-corrected step and the "
        "trapezoid of 4 µs rise and 1 µs flat top, whose value at the dot is the mean over the right yellow window "
        "minus the mean over the left one. White noise of 0.17 mV rms per sample, the scope's on 50 mV/div behind "
        "the boxcar, is added at the preamplifier's output and at the scope's input. Script: "
        "`scripts_archive/mca_prefilter_signals.py`.*"))
    P.append(W(
        "**The amplitudes behind the network.** The network passes each step at its gain, 0.848 for the FAST SDD's "
        "network with the clamp (below) and about 0.80 for the Si-PIN's and the CdTe's, and the autorange of Section 6 "
        "sets the range with the largest X-ray of interest at about half of it, as the DP5 does. For the FAST SDD, "
        "Mn Kα gives $21.2\\ \\text{mV} \\times 0.848 = 18.0$ mV at the node and 40 keV gives 0.122 V, which 50 mV/div, "
        "$8.74 \\times 50\\ \\text{mV} = 437$ mV full scale, holds at 28 %; at $10^{6}$ X-rays of 5.9 keV a second the "
        "tails add 0.063 V on average (the clamp's paragraph below). 20 mV/div, 175 mV, holds FAST SDD lines up to "
        "$0.5 \\times 175\\ \\text{mV}/(3.6 \\times 0.848\\ \\text{mV/keV}) = 29$ keV at half its range where the "
        "tails are small. A Si-PIN's 40 keV gives $40 \\times 1.0 \\times 0.80 = 32$ mV, 37 % of 10 mV/div's 87 mV. "
        "A CdTe's 122 keV gives $122 \\times 0.8 \\times 0.80 = 78$ mV, which 20 mV/div holds at 45 %, and 150 keV "
        "gives 96 mV, which takes 50 mV/div. Resets leave every range far behind: the clamp holds a FAST SDD's at "
        "about −0.72 V instead of −1.7 V, about 14 divisions from the baseline on 50 mV/div and 72 on 10 mV/div."))
    P.append(W(
        "**The high-pass's time constant.** Its choice is a trade that the count rate and the peaking time decide. At "
        "high rates a short time constant keeps range and live time: the tails of Eq. (@eq:pf) pile up to a mean of "
        "$n h \\tau_d$ with an rms of $h\\sqrt{n\\tau_d/2}$ (Campbell's theorem), 68 and 27 mV at $10^{6}\\ \\text{s}^{-1}$ of "
        "5.9 keV on a FAST SDD with 3.2 µs, 34 and 19 mV with 1.6 µs, and a reset of 2 V falls to 18 mV in 15.0 or "
        "7.5 µs, 15.5 or 7.8 % of the time at that rate (`scripts_archive/mca_prefilter_noise.py`). For that reason "
        "Amptek sets the DP5's high-pass to 1.6 µs at rates where the peaking time is 1 µs or below, and has the "
        "FPGA's time constant recalibrated, since a mismatch leaves an undershoot or overshoot after each trapezoid "
        "(DP5 User Manual, p. 16). A long peaking time wants the opposite. The pole-zero correction is the inverse of "
        "the high-pass, $|P(f)|^{2} = 1 + 1/(2\\pi f\\tau_d)^{2}$, so noise of density $S$ added after the high-pass, "
        "which includes all of the scope's, reaches the trapezoid multiplied by it. For white noise the added part is "
        "$(S/2)\\int g^{2}\\,dt/\\tau_d^{2}$, with $g(t)$ the trapezoid's step response, of height one, for which "
        "$\\int g^{2}\\,dt = 2\\tau_r/3 + \\tau_f$:"))
    P.append(EQ("\\sigma_h^{2} = \\frac{S}{\\tau_r}\\left[1 + \\frac{\\tau_r\\,(\\tau_r/3 + \\tau_f/2)}{\\tau_d^{2}}"
                "\\right] ,", "pzk"))
    P.append(W(
        "a factor of 1.04 at $\\tau_r$ = 1 µs, $\\tau_f$ = 0.25 µs and $\\tau_d$ = 3.2 µs and 1.18 with 1.6 µs, but "
        "30.3 at $\\tau_r$ = 25.6 µs and $\\tau_f$ = 6.4 µs with 3.2 µs, and 1.75 there with 20 µs; the discrete "
        "weights at 156.25 MSa/s reproduce Eq. (@eq:pzk) to 0.6 %. For $1/f$ noise the added part grows without bound "
        "toward low frequencies, since the trapezoid's $|H|^{2}$ falls there only as $f^{2}$, against the $f^{-3}$ of "
        "$1/f$ noise through $|P|^{2}$. The baseline restorer's corner $f_B$ ends it, at about "
        "$S_w f_c\\,[(\\tau_r + \\tau_f)/\\tau_d]^{2}\\ln\\big(1/(2\\pi f_B(\\tau_r + \\tau_f))\\big)$ beside the "
        "$c\\,f_c S_w$ of Eq. (6). At the rise times of tens of microseconds that Si-PIN and CdTe detectors use, this "
        "is the term that counts. With the input stage's corner of 0.57 MHz from Section 3 and the converter's floor "
        "of Eq. (1), the full integral gives, for a Si-PIN at a rise time of 25.6 µs, these shares in eV FWHM for a "
        "restorer's corner of 100 Hz and of 1 kHz, and in the last column for the densities measured on the user's "
        "unit, scaled as in the main note's Section 5.14 on the condition that the 1 V/div part is made after the range "
        "gain (`scripts_archive/mca_xrf_measured_noise.py`):"))
    P.append(TABLE([
        ["Prefilter for a Si-PIN (1 mV/keV), rise 25.6 µs, flat top 6.4 µs", "Range", "Converter's floor",
         "Input stage", "Both", "Both, if the floor had a 0.57 MHz corner",
         "Measured densities, if made after the range gain"],
        ["High-pass 3.3 µs, gain 0.89", "10 mV/div", "10.7 / 10.1", "130 / 93", "131 / 93", "207 / 148", "409 / 396"],
        ["High-pass 20 µs, gain 0.89", "10 mV/div", "2.7 / 2.6", "25 / 19", "25 / 19", "39 / 31", "103 / 101"],
        ["High-pass 3.2 µs, gain 4.7", "50 mV/div", "10.6 / 10.0", "26 / 18", "28 / 21", "161 / 115", "395 / 385"],
        ["High-pass 20 µs, gain 4.7", "50 mV/div", "2.6 / 2.5", "4.7 / 3.6", "5.3 / 4.4", "29 / 23", "96 / 95"],
        ["No high-pass, for comparison", "10 mV/div", "1.8", "10.3", "10.5", "–", "69"],
    ]))
    P.append(W(
        "Against the Si-PIN's line of 139–225 eV at 32 µs, the short high-pass without gain adds as much as the line's "
        "own electronic part, while a long one with gain after it keeps the scope near 5 eV, unless the converter's "
        "own noise has a high corner, which Step 0 measures (Section 8). The density measured on 1 V/div is such a "
        "case if its low-frequency part is made after the range gain: the last column puts every variant near 100 eV "
        "or above, 96 eV with the gain and 103 eV without it behind 20 µs, since the gain lifts the pulses and the "
        "range together, and with the range the noise; the long high-pass then does the work, and the gain stage no "
        "longer pays for its board. The input stage's $1/f$ noise is fixed in "
        "volts, so gain between the high-pass and the scope divides it; the floor of Eq. (1) is a fixed fraction of "
        "the range, which gain does not divide. The time constant should therefore follow the peaking time: about "
        "1.6 µs at high rates with rise times of 1 µs or less, 3.2 µs as the default, and 20 µs or longer for rise "
        "times of tens of microseconds, with gain if Step 0 finds the scope's low-frequency noise fixed in volts, the "
        "correction's $b$ calibrated for each, as the DP5's is."))
    P += PREAMP_PARAS
    P.append(W(
        "**Resets.** A FAST SDD fills its reset range of 2.05 V with $N = 2.05\\ \\text{V}/(5.9\\ \\text{keV} \\times "
        "3.6\\ \\text{mV/keV})$ = 97 photons of 5.9 keV, so it resets every 0.97 ms at $10^{5}\\ \\text{s}^{-1}$ and every "
        "97 µs at $10^{6}\\ \\text{s}^{-1}$, neglecting its leakage current; a lockout of 15 µs then takes 1.6 % and 15.5 % of "
        "the time, which the live time counts. Neither of Amptek's prefilters clamps. The DP5 lets a reset drive its "
        "converter below zero, where \"only resets should go\" (DP5 User Manual, p. 14), and locks it out; the PX2CR "
        "lets its AD844 saturate, and the saturated output fires a one-shot of about 2 ms, 2.2 nF and 1 MΩ, that gates "
        "the multichannel analyser and holds the baseline restorer (XR-100CR and PX2CR manual, pp. 10, 12 and 30). That "
        "suits a Si-PIN, whose 10 V range at 1 mV/keV holds about 1,700 X-rays of 5.9 keV, a few resets a second at "
        "$10^{4}\\ \\text{s}^{-1}$; a FAST SDD resets every 0.97 ms at $10^{5}\\ \\text{s}^{-1}$, inside such a gate, which "
        "would then never open. Behind a scope, whose own recovery from an overdrive Step 0 still has to measure "
        "(Section 10), PF1's clamp keeps that overdrive at 0.72 V."))
    P.append(W(
        "**The gateware, function by function, against the DP5 family.** The image does in the gateware what the DP5 "
        "family does, on the blocks of Sections 6 and 13 and a few new ones, which the image X1 below puts together:"))
    P.append(B(
        "*Shaping.* Design B's trapezoid, with any multiple of 6.4 ns as its rise and flat top up to 6.6 µs and steps "
        "of 6.4 ns times the second boxcar's factor up to 105 µs, against the DP5's 0.05–25.6 µs in steps from 25 ns at "
        "80 MHz and 0.8–102.4 µs at 20 MHz (Programmer's Guide B3, p. 209). The DP5 switches its clock from 80 to "
        "20 MHz at 5 µs for the long peaking times, the role that the second boxcar plays here.",
        "*Fast channel and pile-up.* The fast filter behind the boxcar or on the raw samples, and the inspector over "
        "the span of Eq. (14), for the DP5's fast channel of 50–800 ns with its pair resolution of 120 ns at 100 ns. "
        "Amptek recommends 100 ns for SDDs: shorter gains little, since the SDD's charge collection sets the rise, "
        "and raises the fast channel's noise (its FAQ, p. 4). The DP5's secondary rejection measures the rise of a "
        "four-clock average of the raw input and rejects pulses that rise slower than a set time, 0–393 ns at 80 MHz "
        "(Programmer's Guide B3, p. 185); the raw fast filter measures that rise on the 0.8 ns grid.",
        "*Rise-time discrimination.* A pulse that rises slowly is one whose charge arrives slowly or incompletely, from "
        "a CdTe crystal's slow holes or a diode's low-field edges, and it falls short in height, into a peak's tail or "
        "the background. The DP5 shapes each pulse twice and rejects it when its slow-channel peak exceeds its "
        "fast-channel peak by more than a set ratio, from 1.5 to 3187 %, since a slow rise lowers the fast peak more "
        "than the slow one. Pulses whose slow peak lies below a threshold, set in per cent of full scale, pass "
        "unchecked, because near the noise the fast peak is too uncertain for the ratio, and a one-shot window, which "
        "the user can delay and widen, brackets where the peak should fall (Programmer's Guide B3, pp. 188–192). The "
        "PX2CR had an analog discriminator on a board of its own, not drawn in its manual, which gates the shaped "
        "output and has an internal threshold of about 2 keV, below which the manual says not to use it (XR-100CR and "
        "PX2CR manual, p. 10). The image forms the same ratio from design B's height and the fast filter's peak (the "
        "paragraph \"Rise-time discrimination in the image\" below); CdTe, with rises up to 300 ns, is where it matters "
        "most.",
        "*Reset lockout,* as above, with the live time stopped.",
        "*Baseline restoration, gain, offset, polarity.* Design B's restorer; the scope's ranges and design B's gain "
        "trim for the DP5's analog and fine gains; the offset; a sign in the front.",
        "*Spectrum, presets, scaler, SCAs, gate, logic outputs:* Section 13, with 8192 channels in 8 BRAM36 "
        "(Eq. (21)).",
        "*A cusp,* the noise-weighted filter of Section 11 behind the second boxcar, which stays open: it gains at "
        "most the 7.5 % of the electronic line that the cusp gains over the triangle.",
        *PARITY_EXTRA))
    P.append(W(
        "**Rise-time discrimination in the image.** The test needs two numbers per pulse that the image already forms: "
        "design B's height $h_s$, read late in its flat top, and the fast filter's peak $h_f$. A maximum register "
        "takes $h_f$ over a window that the fast filter's own trigger opens and that lasts the fast filter's span plus "
        "the slowest rise to be judged, the role of the DP5's one-shot window. With a gain trim that makes $h_f = h_s$ "
        "for a sharp step, the two part only when the charge arrives slowly. If it arrives at a steady rate over a time "
        "$T$, the fast filter's output is its response to a sharp step averaged over a window $T$ long, and its peak is "
        "that average over the window centred on the flat top. For a fast filter of rise $\\tau_r'$ and flat top "
        "$\\tau_f'$ that gives"))
    P.append(EQ("\\begin{aligned} \\frac{h_s}{h_f} &= \\left[1 - \\frac{(T - \\tau_f')^{2}}{4\\,\\tau_r'\\,T}\\right]^{-1} "
                "&& \\text{for } \\tau_f' \\le T \\le \\tau_f' + 2\\tau_r' , \\\\ \\frac{h_s}{h_f} &= "
                "\\frac{T}{\\tau_r' + \\tau_f'} && \\text{for } T \\ge \\tau_f' + 2\\tau_r' , \\end{aligned}", "rtd"))
    P.append(W(
        "while design B, whose flat top of 0.25 µs outlasts such rises, keeps the whole step. A fast filter of 35 ns "
        "without a flat top, the FAST SDD's own rise, gives $[1 - 30^{2}/(4 \\times 35 \\times 30)]^{-1}$ = 1.27 for a "
        "rise of 30 ns and $300/35$ = 8.6 for a CdTe pulse whose holes arrive over 300 ns; Amptek's 100 ns gives 1.33 "
        "at 100 ns and 3.0 at 300 ns. The gateware compares $h_s$ with $k\\,h_f$ in one DSP48E1, with the sensitivity "
        "$k$ in fixed point, so that no division is needed. It does so only when $h_s$ exceeds a threshold a few times "
        "the fast filter's noise, below which the fast peak is too uncertain, as with the DP5's. $k$ sits above the "
        "ratio of the detector's ordinary pulses, which a histogram of $h_s/h_f$ from list mode shows. A pulse that "
        "fails stays out of the histogram but in the input count, increments a counter, and carries a flag in its "
        "list-mode record (Figure @fig:risehost). For the host to cut again with other settings, a register adds "
        "$h_f$ in a second 64-bit "
        "word: 16 B a pulse, 16 MB/s at $10^{6}\\ \\text{s}^{-1}$, within the PCIe path but above Ethernet's 11.7 MB/s "
        "(Eq. (20)). Counted by the rules of Section 7, the maximum register's comparison (16 LUTs), the window counter "
        "and its comparison (16), the product's 24-bit comparison (24), the threshold's comparison (16), a counter of "
        "the rejected pulses (32) and the registers' interface (20) come to 124 LUTs and 90 flip-flops. Times 1.5 that "
        "is about 200 LUTs and 150 flip-flops, with one DSP48E1 and no block RAM, 0.4 % of the XC7Z015's LUTs; the "
        "second word adds about 100 LUTs and 200 flip-flops, and X1 below counts both. Where the rise itself "
        "discriminates better, the second pass of Section 11's "
        "engine measures it on the integrated pulse (Figure @fig:risetime)."))
    P.append(W(
        "**Rise-time histograms.** A histogram of the rise, alone or against the energy, shows how a detector "
        "collects its charge: the slow pulses that the discrimination rejects, from a CdTe crystal's holes or a "
        "diode's low-field edges, are the ones that fall short, so a two-dimensional histogram of energy against rise "
        "shows them below each line, in its tail, and shows where a cut belongs. The image already sends what it "
        "needs: each list-mode record carries $h_s$ and, in the second word of the paragraph above, $h_f$, and OOS on "
        "the RK3399 builds histograms of any size from the records without block RAM (Section 6, Figure 15). It "
        "histograms the ratio, or the rise that Eq. (@eq:rtdinv) below reads from it, alone, gated on a line, or "
        "against the energy, with any binning and with cuts chosen after the run. At $10^{6}$ pulses a second the "
        "two words are 16 MB/s, within the PCIe path to the RK3399 (Eq. (20)); a computer on Ethernet takes them up "
        "to its 11.7 MB/s, about 730,000 pulses a second, far above a CdTe detector's input rate of about 50 kcps, "
        "or takes the RK3399's histograms instead. Rise histograms therefore cost no gateware beyond the second word "
        "(Figure @fig:risehost). The engine's rise of Figure @fig:risetime, where the engine is fitted, reaches OOS "
        "in the same records and needs no assumption about how the charge arrives."))
    P.append(FIG("risehost", "mca_rise_host",
                 "Rise-time discrimination and rise histograms (Section 12), chosen: the raw fast filter triggers and "
                 "a maximum register takes its peak; one DSP48E1 compares design B's height with $k$ times that peak "
                 "and flags the slow pulses; the stream formatter sends the height, the peak and the flag in two "
                 "64-bit words, from which OOS histograms the ratio or the rise of Eq. (@eq:rtdinv), alone, gated on "
                 "a line or against the energy. About 300 LUTs and one DSP48E1, with the second word."))
    P.append(W(
        "For the fast filters of this section, which have no flat top ($\\tau_f' = 0$), Eq. (@eq:rtd) inverts in "
        "closed form: its first line becomes $h_s/h_f = [1 - T/(4\\tau_r')]^{-1}$, which holds up to "
        "$T = 2\\tau_r'$, where the ratio reaches 2, and its second $h_s/h_f = T/\\tau_r'$ beyond. Design B's height "
        "is far less noisy than the fast peak, since its filter is tens to hundreds of times longer, so the rise's "
        "spread $\\sigma_T$ is the fast peak's rms noise $\\sigma_f$ times the slope $|\\partial T/\\partial h_f|$. "
        "The slope is $4\\tau_r'/h_s$ in the first region, and $\\tau_r' h_s/h_f^{2} = T^{2}/(\\tau_r' h_s)$ in the "
        "second, where $h_f = \\tau_r' h_s/T$. Together,"))
    P.append(EQ("\\begin{aligned} T &= 4\\tau_r'\\left(1 - \\frac{h_f}{h_s}\\right) , & \\sigma_T &= "
                "\\frac{4\\,\\tau_r'\\,\\sigma_f}{h_s} && \\text{for } \\frac{h_s}{h_f} \\le 2 , \\\\ T &= "
                "\\tau_r'\\,\\frac{h_s}{h_f} , & \\sigma_T &= \\frac{T^{2}\\,\\sigma_f}{\\tau_r'\\,h_s} && "
                "\\text{for } \\frac{h_s}{h_f} \\ge 2 . \\end{aligned}", "rtdinv"))
    P.append(W(
        "Below $T = 2\\tau_r'$ the spread does not depend on the rise; beyond, it grows as $T^{2}$, because the fast "
        "peak itself falls as $1/T$. For a pulse whose sharp step would peak 30 times above the fast filter's noise, "
        "$h_s = 30\\,\\sigma_f$, the FAST SDD's 35 ns filter gives $\\sigma_T = 4 \\times 35/30$ = 4.7 ns for rises "
        "up to 70 ns, so a rise of 30 ns lies more than six spreads from a sharp step, and "
        "$300^{2}/(35 \\times 30)$ = 86 ns at CdTe's 300 ns. Amptek's 100 ns gives 13 ns up to 200 ns and "
        "$300^{2}/(100 \\times 30)$ = 30 ns at 300 ns at the same noise, and its noise is lower besides (Figure "
        "@fig:riseratio). For a given rise the spread is least at $\\tau_r' = T/2$, where "
        "$\\sigma_T = 2T\\sigma_f/h_s$: a longer filter lowers the second line's $T^{2}\\sigma_f/\\tau_r'$ until "
        "the rise falls into the first region, whose $\\tau_r'\\sigma_f$ grows again, for any noise whose "
        "$\\sigma_f$ changes more slowly than $\\tau_r'$ and $1/\\tau_r'$, as series, $1/f$ and parallel noise do. "
        "A CdTe crystal's rises of up to 300 ns are therefore read best with a fast filter near 150 ns, and the "
        "FAST SDD's, below 35 ns, with one below 18 ns. Two effects of the noise come on top: below the threshold "
        "of a few $\\sigma_f$ a pulse carries no useful ratio, as for the discrimination; and the maximum register, "
        "which takes the largest of the noisy samples near the peak, reads $h_f$ slightly high, so small pulses "
        "read slightly fast."))
    P.append(R("![Figure @fig:riseratio](figures/mca_rise_ratio.png)\n\n*Figure @fig:riseratio. What the ratio of "
               "design B's height to the fast filter's peak says about the rise, for fast filters without a flat top "
               "(Section 12). (a) The ratio $h_s/h_f$ against the time $T$ over which the charge arrives at a steady "
               "rate, Eq. (@eq:rtd) with $\\tau_f' = 0$, for the FAST SDD's 35 ns and Amptek's 100 ns. (b) The rms "
               "spread of the rise read back from the ratio, Eq. (@eq:rtdinv), for a pulse whose sharp step would "
               "peak 30 times above the fast filter's noise, for the same two filters and, dashed, for the best "
               "filter at each rise, $\\tau_r' = T/2$, at the same noise. Open circles: the examples in the text. "
               "Script: `scripts_archive/mca_rise_histogram_figure.py`.*"))
    P.append(W(
        "**A rise histogram in the gateware.** It is possible, and would matter only for an image without list mode, "
        "which X1 is not (Figure @fig:risefpga). A sequential divider would form $h_s/h_f$ one quotient bit per "
        "clock, ten clocks for ten bits, against the 156 clocks between pulses at $10^{6}\\ \\text{s}^{-1}$ on "
        "average; a window would pick 1,024 bins of it; and a second histogram engine would fill a second memory, as "
        "the multichannel scaler of Section 13 fills the histogram memory by time instead of height. Counted by the "
        "rules of Section 7, the divider's 24-bit adder with its divisor, quotient and 4-bit counter (32 LUTs, "
        "63 flip-flops), the window's 10-bit offset and range comparison (20 LUTs), the second engine as in "
        "design B (94 LUTs), a 2:1 read-back of 32 bit (32) and the registers' interface (20) come to 198 LUTs and "
        "213 flip-flops; times 1.5 that is 300 LUTs and 350 flip-flops, with one BRAM36 by Eq. (21) and no DSP48E1 "
        "(`scripts_archive/mca_sca_xrf.py`). It buys only the one-dimensional histogram that OOS builds from the "
        "records at no cost, and a two-dimensional one of 256 energies by 64 rises would take 16 BRAM36, so it "
        "stays out of X1."))
    P.append(FIG("risefpga", "mca_rise_fpga",
                 "A rise histogram in the gateware (Section 12), rejected: a sequential divider forms the ratio of "
                 "the height to the fast peak one bit per clock, a window selects 1,024 bins, and a second histogram "
                 "engine fills a second BRAM36 that OOS reads. About 300 LUTs and one BRAM36 for a one-dimensional "
                 "histogram that OOS builds from the list-mode records at no cost."))
    P.append(W(
        "**The DP5G, the family's processor for scintillators.** The DP5G takes a photomultiplier's anode current "
        "itself, not a preamplifier's output (DP5G User Manual, Rev A1, March 2016, Sections 4.1 and 5.1, p. 6): its "
        "first stage is a charge amplifier, C48 = 6800 pF in parallel with R24 = 453 Ω behind 100 Ω and a clamp "
        "diode, which integrates each current pulse into a step of $Q/C_F$ that decays with 3.2 µs by the manual's "
        "text ($R_{24}C_{48}$ = 3.08 µs), or 1.6 µs as a "
        "build option, followed by coarse gains from 1.6 to 6.5, a narrower range than the DP5's since the "
        "photomultiplier's voltage covers the rest. Its example gives 18 mV for 662 keV in NaI(Tl) at a "
        "photomultiplier gain of $10^{5}$ (p. 7). The processing is the DP5's, with two additions for "
        "scintillators (p. 15): a correction of the scintillator's own exponential decay, one time constant, 230 ns "
        "for NaI(Tl), which brings the slow output closer to a trapezoid and narrows and raises the fast pulse; and a "
        "pile-up inspection interval that the user extends beyond $T_P + T_\\text{flat}$ to cover the scintillator's "
        "tail, about 2 µs longer for NaI(Tl)'s slow component. Both come from blocks that design B already has. The "
        "anode current into 50 Ω through a feed-through, with the correction of Eq. (12) set to the scintillator's "
        "decay instead of a preamplifier's, turns each current pulse into a step of its charge, which the trapezoid "
        "measures; or the DP5G's integrator copied in front of the input, with Eq. (12) set to its decay, measured on "
        "the pulses as Step 1 sets $b$ (Section 9). The "
        "pile-up inspector's span is a register that the host sets. The DP5G's settings carry over in time, not in "
        "samples, since 1.25 GSa/s is 62.5 times its 20 MHz."))
    P.append(W(
        "Counted with the rules of Section 7, the one-channel image with these blocks, the streaming pulse snapshot "
        "and the pulser, X1, takes 25,668 LUTs (55.6 %), 8 DSP48E1 (5.0 %) and 51 BRAM36 (53.7 %), and 27,618 LUTs "
        "(59.8 %) with the SCA mode (Figure @fig:xrf_image; `scripts_archive/mca_sca_xrf.py`)."))
    P.append(FIG("xrf_image", "mca_xrf_image",
                 "X1, the XRF image on one channel (Section 12): the front and design B with rises up to 105 µs into "
                 "8192 channels and list mode, the fast filter on the raw samples for pile-up and rise times, the "
                 "pulse selection with the reset lockout, and the SCA mode on each analysed pulse. 56 % of the LUTs "
                 "and 54 % of the block RAM with the pulser, 60 % of the LUTs with the SCA mode."))
    P.append(W(
        "**Dead time and live time, as in the DP5.** Amptek describes the DP5's dead time with the paralyzable model "
        "(R. H. Redus, A. C. Huber and D. J. Sperry, \"Dead time correction in the DP5 digital pulse processor\", 2008 "
        "IEEE Nuclear Science Symposium Conference Record, pp. 3416–3420, "
        "[doi:10.1109/NSSMIC.2008.4775075](https://doi.org/10.1109/NSSMIC.2008.4775075), its Eq. 1)"))
    P.append(EQ("R_\\text{out} = R_\\text{in}\\,e^{-R_\\text{in}T_\\text{dead}} ,\\qquad "
                "T_\\text{dead} = N\\,(1 + F)\\,(T_P + T_\\text{flat}) ,", "dp5dt"))
    P.append(W(
        "with $N$ = 1 without pile-up rejection and 2 with it, and $F$ the threshold over the mean pulse height, the "
        "time that the peak detection needs: 0.05 in the slow channel and 0.1 in the fast one (p. 3418). With $F$ = "
        "0.05 and $N$ = 2 that is the PX5's rejection of pulses closer than 1.05 peaking times (PX5 data sheet, p. 2), "
        "and the output rate peaks at"))
    P.append(EQ("R_\\text{out,max} = \\frac{1}{e\\,T_\\text{dead}} = \\frac{1}{2.1\\,e\\,T_P} = 219\\ \\text{kcps}\\ "
                "(T_P = 0.8\\ \\mu\\text{s}) ,\\qquad 6.8\\ \\text{kcps}\\ (T_P = 25.6\\ \\mu\\text{s})", "px5rate"))
    P.append(W(
        "for short flat tops, which matches the peaks of the PX5's throughput chart, near 200 and 6 to 7 kcps (PX5 "
        "data sheet, p. 4), and the paper's Figure 4. Design B's window, the span $T_s = 2\\tau_r + \\tau_f$ of "
        "Eq. (14), is the same within the factor $1 + F$, so the two reach about the same output rates at the same "
        "peaking time. The paper compares four ways of recovering the input rate against a reference detector "
        "(pp. 3419–3420, Figures 5 and 6): a live-time clock on the slow channel is right to 1 % for losses below "
        "40 %; the fast channel's raw count $R_\\text{fast}$ to 1 % up to 100 kcps; $R_\\text{fast}$ corrected with "
        "the non-paralyzable model to 1 % up to about 1 Mcps; and corrected with Eq. (@eq:dp5dt) inverted numerically "
        "to 1 % up to 1.5 Mcps and 2 % at 2.2 Mcps, provided both channels count the same events, with thresholds at "
        "about the same energy above the noise. Design B counts real, live and dead time and the fast filter's "
        "triggers (Section 6), so all four are available, the corrections on the host. A fast channel of dead time "
        "$t_f$ loses the fraction $1 - e^{-R_\\text{in}t_f}$ of the pulses, 1 % at $R_\\text{in} = 0.01/t_f$: 91 kcps "
        "for the DP5's 110 ns, its 0.1 µs peaking time with $F$ = 0.1, which is the paper's limit of the raw count, "
        "and 286 kcps for a fast filter of 35 ns, the FAST SDD's rise, where its noise allows. List mode keeps each "
        "event's time, height and flags for the event-by-event analysis that the paper looks forward to (p. 3420)."))
    P.append(W(
        "**The detector's supply.** The PX5 also powers the detector: a bias from ±100 V to ±1.5 kV, the cooler with "
        "feedback on the detector's temperature, and the preamplifier's ±8.5 V or ±5 V, through one 6-pin connector "
        "(PX5 data sheet, pp. 1–2); with the DP5 board the PC5 board does the same. The scope cannot, so an XRF setup "
        "needs a detector supply beside it."))
    P.append(W(
        "**What it adds to the work.** Step 0 (Section 8) measures the input noise on the ranges of the table above, "
        "and records the pulses of an ⁵⁵Fe source through the prefilter; their line width against the rise time, set "
        "against the detector's own specification, shows the scope's share directly. The XRF image then follows Step 2 "
        "on one channel, with the reset lockout and the rise-time window checked on recorded resets and slow pulses."))
    return P


XRF_DETAILS = []            # filled once the surveys are in: xrf_paragraphs()


def section12():
    P = [R("## 12. An XRF processor, with Amptek's PX5 and DP5 as the target")]
    P.append(W(
        "Why it matters: X-ray fluorescence (XRF) with silicon drift detectors (SDD), Si-PIN or CdTe diodes is the "
        "commonest use of a digital pulse processor outside nuclear physics, and Amptek's PX5, with the DP5 inside it, "
        f"is the reference that the image should match: everything the DP5 family does in its gateware{FPGA_NOTE}. "
        "Whether the scope can serve as such a processor is decided at its input, more than by its noise or its "
        "gateware: straight into the scope, the converter would see the absolute level of a reset preamplifier's "
        "stacked steps, which on a FAST SDD can be anywhere between −0.05 and 2 V, so the window must be over 2 V wide "
        "to measure steps of 21 mV. A high-pass before the scope takes that level away, and the steps alone then set "
        "the range."))
    P += xrf_paragraphs()
    return P


SECTIONS = [section11, section12, section13]


def resolve(paras):
    eqs, figs = {}, {}
    for kind, t in paras:
        texts = t if kind == "b" else [t]
        for s in texts:
            for k in re.findall(r"\\tag\{@eq:([a-z0-9_]+)\}", s):
                assert k not in eqs, k
                eqs[k] = EQ0 + len(eqs)
            for k in re.findall(r"^!\[Figure @fig:([a-z0-9_]+)\]", s, flags=re.M):
                assert k not in figs, k
                figs[k] = FIG0 + len(figs)

    def sub(s):
        s = re.sub(r"@eq:([a-z0-9_]+)", lambda m: str(eqs[m.group(1)]), s)
        s = re.sub(r"@fig:([a-z0-9_]+)", lambda m: str(figs[m.group(1)]), s)
        assert "@" not in s.replace("@{", ""), s[:120]
        return s

    out_paras = []
    for kind, t in paras:
        out_paras.append((kind, [sub(x) for x in t] if kind == "b" else sub(t)))
    return out_paras, eqs, figs


paras = []
for s in SECTIONS:
    paras += s()
paras, eqs, figs = resolve(paras)
blocks = []
for kind, t in paras:
    if kind == "w":
        blocks.append(wrap(t))
    elif kind == "b":
        blocks.append("\n".join(wrap(x, first="- ", rest="  ") for x in t))
    else:
        blocks.append(t)
text = "\n\n".join(blocks) + "\n"
(out / "mca_sections.md").write_text(text, encoding="utf-8")
print(f"sections: {text.count(chr(10))} lines; equations {min(eqs.values(), default=0)}-{max(eqs.values(), default=0)}"
      f"; figures {min(figs.values(), default=0)}-{max(figs.values(), default=0)}")
for k, v in figs.items():
    print(f"  Figure {v}: {k}")
for k, v in eqs.items():
    print(f"  Eq. ({v}): {k}")

# ---- pointers into the existing text, for apply_text_fixes.py --------------------------------------------------
INTRO_OLD = ("XC7Z015, and plans a first step with the stock FPGA. No gateware exists; every number is a design estimate or a "
             "model\nresult unless a source says otherwise.\n")
assert note.count(INTRO_OLD) == 1
INTRO_NEW = ("XC7Z015, and plans a first step with the stock FPGA. No gateware exists; every number is a design estimate or a "
             "model\n" + wrap("result unless a source says otherwise. Sections 11 to 13 add pulse-shape methods on one "
                              "channel, an XRF processor with Amptek's PX5 as the target, and a single-channel-analyser "
                              "mode for teaching labs.") + "\n")
WHY6 = "Why it matters: each design takes a different part of MCPHA and adds what Sections 2 to 5 ask for.\n"
assert note.count(WHY6) == 1
WHY6_NEW = wrap("Why it matters: each design takes a different part of MCPHA and adds what Sections 2 to 5 ask for. "
                "Sections 11 to 13 add designs that read each pulse's shape, serve an XRF detector and work as "
                "single-channel analysers.") + "\n"
last = note.rstrip("\n").split("\n")
TAIL = "\n".join(last[-3:]) + "\n"
assert note.endswith(TAIL) and last[-3].startswith("- Whether OOS can set the gain"), last[-3:]
S10_NEW = TAIL + "\n".join(wrap(x, first="- ", rest="  ") for x in [
    "How much leakage noise a detector brings at long rise times, which decides whether the noise-weighted filter "
    "of Section 11 pays, and how many template fits a second the RK3399 manages on snippets.",
    "How fast the ranges of 10 to 50 mV/div recover from the 0.72 V that the prefilter's clamp lets through at a "
    "reset, and from 2 V without it; the input's noise from 1 kHz to 10 MHz on those ranges, which decides whether "
    "long peaking times need the prefilter board with gain (Section 12); how much current the detectors' "
    "preamplifiers can give at a reset; and the BAV199 clamp's conduction below 0.4 V, its capacitance against "
    "voltage and its recovery after a reset, which the vendor's model gives and its data sheet does not show.",
    "Whether an own image reaches the DHO900's logic-analyser pins, which would give the SCA mode its gate and count "
    "inputs (Section 13), and how fast the buffer of `AUX OUT` switches.",
]) + "\n"
FIXES = [
    {"id": "INTRO", "find": INTRO_OLD, "replace": INTRO_NEW, "why": "the introduction names Sections 11 to 13"},
    {"id": "S6", "find": WHY6, "replace": WHY6_NEW, "why": "pointer from the designs to Sections 11 to 13"},
    {"id": "S10", "find": TAIL, "replace": S10_NEW, "why": "open questions of Sections 11 to 13"},
]
(out / "mca_sections_fixes.json").write_text(json.dumps(FIXES, ensure_ascii=False, indent=1), encoding="utf-8")

# ---- the drawings, for apply_code_changes.py ----------------------------------------------------------------------
flow = (note_path.parent / "scripts_archive" / "flow_mca.py").read_text(encoding="utf-8")
DOC_OLD = ("the MCA beside the scope part, and the MCA with the time\ntagger. Drawn with flow_style.py; every figure passes "
           "its layout check before it is saved.\n")
assert flow.count(DOC_OLD) == 1
DOC_NEW = ("the MCA beside the scope part, and the MCA with the time\ntagger; and, in the labelled layout with what each "
           "connection carries on its arrow, Section 11's pulse-shape\nmethods (a template filter at every sample, "
           "rejected; snippets to the host, limited; a triggered dot-product engine,\nchosen; a noise-weighted energy "
           "filter, open; the rise time of the integrated pulse, open), Section 12's XRF\ninputs (straight in, limited; "
           "AC coupled, rejected; behind a prefilter, chosen), the prefilter's designs (a\npassive network on the BNC, "
           "chosen; a board with gain, open; a DC-coupled servo, limited; a transformer,\nrejected) and the one-channel "
           "XRF image, and Section 13's single-channel analysers (in the FPGA, chosen; on\nthe host, limited; the shaped "
           "pulse on an analog output, open). Drawn with flow_style.py; every figure passes\nits layout check before it "
           "is saved.\n")
for ln in DOC_NEW.split("\n"):
    assert len(ln) <= 117, ln
IMP_OLD = "from flow_style import Diagram, preview  # noqa: E402\n"
assert flow.count(IMP_OLD) == 1
IMP_NEW = "import flow_interfaces as I  # noqa: E402\nfrom flow_style import PRESETS, Diagram, preview  # noqa: E402\n"
FUNCS = funcs_path.read_text(encoding="utf-8").split("# MARKER\n", 1)[1]
REG_OLD = '    "mca_stock_pulser": stock_pulser,\n}\n'
assert flow.count(REG_OLD) == 1
KEYS = {"fir": ("mca_shape_fir", "shape_fir"), "snip": ("mca_shape_snip", "shape_snip"),
        "engine": ("mca_shape_engine", "shape_engine"), "noise": ("mca_shape_noise", "shape_noise"),
        "risetime": ("mca_shape_risetime", "shape_risetime"),
        "xrf_direct": ("mca_xrf_direct", "xrf_direct"), "xrf_ac": ("mca_xrf_ac", "xrf_ac"),
        "xrf_prefilter": ("mca_xrf_prefilter", "xrf_prefilter"), "xrf_image": ("mca_xrf_image", "xrf_image"),
        "pf_passive": ("mca_pf_passive", "pf_passive"), "pf_gain": ("mca_pf_gain", "pf_gain"),
        "pf_servo": ("mca_pf_servo", "pf_servo"), "pf_transformer": ("mca_pf_transformer", "pf_transformer"),
        "sca_fpga": ("mca_sca_fpga", "sca_fpga"), "sca_host": ("mca_sca_host", "sca_host"),
        "sca_shaped": ("mca_sca_shaped", "sca_shaped")}
used = [k for k in figs if k in KEYS]          # flow diagrams only; data figures have scripts of their own
REG_NEW = '    "mca_stock_pulser": stock_pulser,\n' + "".join(f'    "{KEYS[k][0]}": {KEYS[k][1]},\n' for k in used) + "}\n"
S = "scripts_archive/flow_mca.py"
CODE = [{"script": S, "old": DOC_OLD, "new": DOC_NEW, "why": "docstring lists Sections 11 to 13's figures"},
        {"script": S, "old": IMP_OLD, "new": IMP_NEW, "why": "labelled layout and named interfaces"},
        {"script": S, "old": "DIAGRAMS = {\n", "new": FUNCS + "DIAGRAMS = {\n", "why": "the designs of Sections 11 to 13"},
        {"script": S, "old": REG_OLD, "new": REG_NEW, "why": "register the new figures"}]
(out / "mca_sections_code.json").write_text(json.dumps(CODE, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(FIXES), "fixes;", len(CODE), "code changes;", len(used), "figures registered")

# ---- the lock-in session's request: a pointer from Section 3's restorer sentence to Section 11 ----------------------
s3_start = note.index("band. Quadrature gives $c(0.25) = 3.32$")
s3_end = note.index("Step 0 measures the DHO's (Section 8).\n", s3_start) + len("Step 0 measures the DHO's (Section 8).\n")
S3_OLD = note[s3_start:s3_end]
assert note.count(S3_OLD) == 1 and "inside the trapezoid's own\nband. Quadrature" in note
S3_NEW = wrap(" ".join(S3_OLD.split("\n")).replace("band. Quadrature", "band (Section 11). Quadrature", 1).strip()) + "\n"
assert S3_NEW.startswith("band (Section 11). Quadrature")
assert S3_NEW.replace("\n", " ").replace(" (Section 11)", "").split() == S3_OLD.replace("\n", " ").split()
FIXES.insert(0, {"id": "S3", "find": S3_OLD, "replace": S3_NEW,
                 "why": "pointer from Section 3's restorer sentence to Section 11, at the lock-in session's request"})
(out / "mca_sections_fixes.json").write_text(json.dumps(FIXES, ensure_ascii=False, indent=1), encoding="utf-8")
print("S3 pointer fix added;", len(FIXES), "fixes")
