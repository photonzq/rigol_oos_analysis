"""Build the code-change list that adds the flow diagrams of the further designs of RTSA_implementation_plan.md,
Section 14 (after the zone trigger), to flow_rtsa.py: the X-Series' RBW method, the run-time FFT length, the half
window, the second persistence law (Eq. 31), the trigger criteria and duration qualifier (Eq. 32), the level trigger
on the I/Q samples, a second input channel, and, from the table of lessons, the mode separation, the readout of the
real-time guarantee, the settings counter, mask editing, the waterfall of traces and saving results. One figure per
design, in the labelled layout with what each connection carries on its arrow; verdicts as the plan states them.

Usage: python build_rtsa_s14_code.py <out.json>
"""
import json
import sys
from pathlib import Path

S = "scripts_archive/flow_rtsa.py"

DOC_OLD = ("and the traces; the MHO900; the MXR-style zone trigger of Section 14. Drawn with flow_style.py; every figure "
           "passes\nits layout check before it is saved. The zone trigger uses the labelled layout of flow_style.PRESETS, "
           "with the\ninterface of every connection on its arrow (the names of flow_interfaces.py where one applies).\n")
DOC_NEW = ("and the traces; the MHO900; the MXR-style zone trigger of Section 14 and the further designs of that section: "
           "the\nX-Series' RBW method, the run-time FFT length, the half window, the second persistence law, the trigger "
           "criteria,\nthe level trigger, a second input channel, the mode separation, the readout, the settings counter, "
           "mask editing,\nthe waterfall of traces and saving results. Drawn with flow_style.py; every figure passes its "
           "layout check before\nit is saved. The Section 14 figures use the labelled layout of flow_style.PRESETS, with "
           "what each connection\ncarries on its arrow (the names of flow_interfaces.py where one applies).\n")

FN_OLD = (r'''    d.link("trig", "aux", sa="t", sb="b", kind="optional", label="trigger\nper spectrum", label_side="left")
    return d


DIAGRAMS = {
''')

FUNCS = r'''

def s14_xseries():
    """Section 14: the X-Series' resolution bandwidth as the plan reads its manual's tables (an inference): a fixed
    transform length and hop, the RBW list a list of window lengths, shorter windows padded with zeros."""
    d = _labelled(4, 2, "Not the main RBW list: with a fixed hop the POI product grows as the window shortens; "
                        "used for the half window", "limited", legend_rows=2)
    d.block("fe", 0, 0, "Front end", ["complex samples"], role="own")
    d.block("win", 1, 0, "Window", ["one length from", "the RBW list"], role="own")
    d.block("pad", 2, 0, "Zero padding", ["up to the", "fixed length"], role="own")
    d.block("fft", 3, 0, "FFT engine", ["fixed length,", "fixed hop"], role="problem")
    d.block("oos", 1, 1, "OOS", ["picks the RBW"], role="soft")
    d.block("map", 3, 1, "Levels, map", ["the same points", "for every RBW"], role="own")
    d.link("fe", "win", label="complex\nsamples")
    d.link("win", "pad", label="short\nframe")
    d.link("pad", "fft", label="padded\nframe")
    d.link("fft", "map", sa="b", sb="t", label="bins\nper hop")
    d.link("oos", "win", sa="t", sb="b", kind="control", label="window\nlength")
    return d


def s14_runlen():
    """Section 14: a run-time FFT length. A radix-2^2 pipeline built for N_max computes N_max/4^j when the samples
    enter j stage pairs later; the window table is read at a stride of 4^j. The host picks the length."""
    d = _labelled(4, 2, r"Take: one engine computes $N_\mathrm{max}/4^j$ at run time; the hop follows the length, so "
                        "every length keeps the same POI product", "good", legend_rows=2)
    d.block("fe", 0, 0, "Front end", ["complex samples"], role="own")
    d.block("entry", 1, 0, "Entry point", ["samples enter", r"$j$ stage pairs", "later"], role="own")
    d.block("fft", 2, 0, "FFT engine", [r"built for $N_\mathrm{max}$;", "the pairs after", "the entry point"],
            role="own")
    d.block("map", 3, 0, "Levels, map", ["hop of half", "the length"], role="own")
    d.block("oos", 1, 1, "OOS", ["length from", "the RBW list"], role="soft")
    d.block("tab", 2, 1, "Window table", ["read at a", r"stride of $4^j$"], role="memory")
    d.link("fe", "entry", label="complex\nsamples")
    d.link("entry", "fft", label="into stage\n" r"pair $j$")
    d.link("fft", "map", label="bins of\nthe length")
    d.link("oos", "entry", sa="t", sb="b", kind="control", label="entry\npoint")
    d.link("oos", "tab", kind="control", label="stride")
    d.link("tab", "fft", sa="t", sb="b", label="window\nvalues")
    return d


def s14_halfwin():
    """Section 14: the half window. A Hann window over the first half of the frame, zeros after it, at the same N
    and hop: twice the RBW; it fills the factor-2 gaps between the run-time lengths."""
    d = _labelled(4, 2, "Take: twice the RBW at the same length and hop, filling the gaps between the run-time "
                        "lengths", "good", legend_rows=2, legend_ncol=2)
    d.block("fe", 0, 0, "Front end", ["complex samples"], role="own")
    d.block("win", 1, 0, "Window", ["Hann over the", "first half,", "zeros after it"], role="own")
    d.block("fft", 2, 0, "FFT engine", ["same length,", "same hop"], role="own")
    d.block("map", 3, 0, "Levels, map", ["twice the RBW"], role="own")
    d.block("oos", 0, 1, "OOS", ["full or half", "window"], role="soft")
    d.block("gate", 1, 1, "Gate", ["zeros the", "coefficients of", "the second half"], role="own")
    d.link("fe", "win", label="complex\nsamples")
    d.link("win", "fft", label="windowed\nframe")
    d.link("fft", "map", label="bins\nper hop")
    d.link("oos", "gate", kind="control", label="half\nmode")
    d.link("gate", "win", sa="t", sb="b", kind="control", label="gated\ncoefficients")
    return d


def s14_persist():
    """Section 14, Eq. (31): the X-Series' persistence law on the RK3399 in options F and H. A hit cell takes the
    latest frame's density as its colour at full opacity; a cell not hit keeps its colour and fades."""
    d = _labelled(4, 2, "Take, as a second mode: the colour tells how often within a frame, the opacity how long ago",
                  "good", legend_rows=1)
    d.block("hits", 0, 0, "Hit counts", ["per cell, from", "option F or H"], role="soft")
    d.block("test", 1, 0, "Cell hit?", ["in this frame"], role="soft")
    d.block("new", 2, 0, "New colour", [r"$c_k = h_k/n_k$,", r"$a_k = 1$"], role="soft")
    d.block("fade", 2, 1, "Fade", [r"$c_k = c_{k-1}$;", r"$a_k$ drops by", r"$\Delta t/\tau$"], role="soft")
    d.block("draw", 3, 0, "Draw", ["palette and", "opacity"], role="soft")
    d.link("hits", "test", label=r"$h_k$ of $n_k$" "\nspectra")
    d.link("test", "new", label="hit")
    d.link("test", "fade", sa="b", sb="l", label="no hit")
    d.link("new", "draw", label="colour,\nopacity")
    d.link("fade", "draw", sb="b", label="colour,\nopacity")
    return d


def s14_trigcrit():
    """Section 14, Eq. (32): the trigger criteria and the duration qualifier from the zone trigger's result t_s:
    the edges Enter and Leave, a run counter q_s, and thresholds Q1 and Q2 counted in spectra."""
    d = _labelled(4, 2, "Take: all six criteria and the duration qualifiers come from one result per spectrum",
                  "good", legend_rows=1)
    d.block("zt", 0, 0, "Zone trigger", ["one result", r"$t_s$ per spectrum"], role="own")
    d.block("edge", 1, 0, "Edges", ["Enter and", "Leave"], role="own")
    d.block("crit", 2, 0, "Criteria", ["Inside, Outside,", "Enter, Leave and", "their sequences"], role="own")
    d.block("iq", 3, 0, "I/Q capture", ["or AUX OUT"], role="own")
    d.block("run", 1, 1, "Run counter", [r"$q_s$: spectra", r"since $t$ became", "true"], role="own")
    d.block("qual", 2, 1, "Qualifier", ["the run against", r"$Q_1$ and $Q_2$"], role="own")
    d.link("zt", "edge", label=r"$t_s$ and" "\n" r"$t_{s-1}$")
    d.link("edge", "crit", label="Enter,\nLeave")
    d.link("crit", "iq", kind="control", label="trigger")
    d.link("zt", "run", sa="b", sb="l", label=r"$t_s$")
    d.link("run", "qual", label=r"$q_s$")
    d.link("qual", "crit", sa="t", sb="b", kind="control", label="duration\nmet")
    return d


def s14_leveltrig():
    """Section 14: a level trigger on the I/Q samples, I^2 + Q^2 against a threshold at every sample; it starts the
    I/Q capture, drives AUX OUT or marks the time of an event in the waterfall. It does not select frequencies."""
    d = _labelled(4, 3, "Take: decides at every sample instead of once per spectrum, but cannot pick frequencies "
                        "within the span", "good", legend_rows=2)
    d.block("fe", 0, 1, "Front end", ["I/Q samples"], role="own")
    d.block("mag", 1, 1, "Magnitude", [r"$I^2 + Q^2$", "in DSP slices"], role="own")
    d.block("cmp", 2, 1, "Compare", ["against the", "threshold;", "hold-off"], role="own")
    d.block("reg", 2, 0, "Registers", ["threshold and", "output choice"], role="own")
    d.block("iq", 3, 0, "I/Q capture", ["starts the", "record"], role="own")
    d.block("aux", 3, 1, "AUX OUT", ["leaves the", "instrument"], role="port")
    d.block("wf", 3, 2, "Waterfall", ["marks the time", "of the event"], role="soft")
    d.link("fe", "mag", label="I/Q per\nsample")
    d.link("mag", "cmp", label="magnitude\nper sample")
    d.link("reg", "cmp", sa="b", sb="t", kind="control", label="threshold")
    d.link("cmp", "iq", fa=0.8, kind="control", label="start", label_at=2)
    d.link("cmp", "aux", kind="optional", label="trigger")
    d.link("cmp", "wf", fa=0.2, kind="optional", label="event\ntime", label_at=1)
    return d


def s14_ch2():
    """Section 14: a second input channel needs its own front end, FFT engines, natural-order buffers and level
    stage; every design point then exceeds the limit, so the plan leaves it to the MHO900."""
    d = _labelled(4, 2, "Not taken: a second front end, engines and buffers exceed the limit in every design point; "
                        "left to the MHO900", "bad", legend_rows=1)
    d.block("adc", 0, 0, "ADC capture", ["two channels"], role="own")
    d.block("fe1", 1, 0, "Front end", ["first channel"], role="own")
    d.block("fft1", 2, 0, "FFT engines", ["and their", "natural-order", "buffers"], role="own")
    d.block("lev1", 3, 0, "Level stage", ["to the map"], role="own")
    d.block("fe2", 1, 1, "Front end", ["second channel"], role="problem")
    d.block("fft2", 2, 1, "FFT engines", ["and their", "natural-order", "buffers"], role="problem")
    d.block("lev2", 3, 1, "Level stage", ["a second map"], role="problem")
    d.link("adc", "fe1", label="first\nchannel")
    d.link("adc", "fe2", sa="b", sb="l", label="second\nchannel")
    d.link("fe1", "fft1", label="complex\nsamples")
    d.link("fft1", "lev1", label="bins")
    d.link("fe2", "fft2", label="complex\nsamples")
    d.link("fft2", "lev2", label="bins")
    return d


def s14_modes():
    """Section 14, lessons 1 and 2: OOS keeps the two modes apart. Each mode keeps its own settings and gets them back
    on return, only the current mode's controls are shown, and frequencies never pass through the time base."""
    d = _labelled(4, 2, "Take: each mode keeps its own settings and controls, and frequencies never pass through "
                        "the time base", "good", legend_rows=1)
    d.block("sw", 0, 0, "Mode switch", ["scope or", "analyser image"], role="soft")
    d.block("ss", 1, 0, "Settings", ["of the scope,", "kept meanwhile"], role="memory")
    d.block("tb", 2, 0, "Time base", ["scope screens"], role="soft")
    d.block("scr", 3, 0, "Screen", ["only the current", "mode's controls"], role="soft")
    d.block("as", 1, 1, "Settings", ["of the analyser,", "back on return"], role="memory")
    d.block("fx", 2, 1, "Frequency axis", ["labels and masks", "in Hz and dB"], role="soft")
    d.link("sw", "ss", label="scope\nmode")
    d.link("sw", "as", sa="b", sb="l", label="analyser\nmode")
    d.link("ss", "tb", label="time and\nvolts")
    d.link("tb", "scr", label="scope\nscreens")
    d.link("as", "fx", label="frequency\nand level")
    d.link("fx", "scr", sb="b", label="analyser\nscreens")
    return d


def s14_readout():
    """Section 14, lesson 3: RBW, T_100% and lost spectra on screen, with a warning in place of the POI when the
    spectrum numbers show a gap."""
    d = _labelled(4, 2, "Take: the real-time guarantee is shown on screen, and a gap in the spectrum numbers "
                        "turns it into a warning", "good", legend_rows=1)
    d.block("fmt", 0, 0, "Stream formatter", ["numbered", "spectra"], role="own")
    d.block("par", 1, 0, "Host parser", ["counts missing", "numbers"], role="soft")
    d.block("ro", 2, 0, "Readout", ["RBW, shortest", "whole event,", "lost spectra"], role="soft")
    d.block("scr", 3, 0, "Screen", ["readout, or a", "warning on a gap"], role="soft")
    d.block("set", 2, 1, "Settings", ["span, length,", "window"], role="soft")
    d.link("fmt", "par", label="spectra with\nnumbers")
    d.link("par", "ro", label="lost\nspectra")
    d.link("ro", "scr", label="readout")
    d.link("set", "ro", sa="t", sb="b", label="span, length,\nwindow")
    return d


def s14_settings():
    """Section 14, lesson 5: a settings counter in the stream's header. Every change of centre, span, N, window or
    input range advances it and brings a recomputed droop table; the host drops spectra of old settings."""
    d = _labelled(4, 2, "Take: calibration follows every change of settings, and the host drops spectra of old "
                        "settings by their count", "good", legend_rows=2)
    d.block("oos", 0, 0, "OOS", ["a setting", "changes"], role="soft")
    d.block("reg", 1, 0, "Registers", ["centre, span,", "length, window,", "input range"], role="own")
    d.block("cnt", 2, 0, "Settings counter", ["advances on", "every change"], role="own")
    d.block("fmt", 3, 0, "Stream formatter", ["the count in", "every header"], role="own")
    d.block("tab", 1, 1, "Droop table", ["for the new", "settings"], role="memory")
    d.block("host", 2, 1, "Host parser", ["drops spectra", "of old settings"], role="soft")
    d.block("dma", 3, 1, "PCIe DMA", ["spectra to", "the RK3399"], role="port")
    d.iface("oos", "reg", I.REGS)
    d.link("reg", "cnt", kind="control", label="any\nchange")
    d.link("cnt", "fmt", label="settings\ncount")
    d.iface("fmt", "dma", I.PACKETS, sa="b", sb="t", label_side="left")
    d.link("dma", "host", sa="l", sb="r", label="spectra\nand counts")
    d.link("oos", "tab", sa="b", sb="l", kind="control", label="recomputed\ntable")
    return d


def s14_maskedit():
    """Section 14, lesson 8: masks built from a trace, kept relative to the centre and the top of the level range,
    saved by name; zones drawn on the density display; both written as bin indices and level codes."""
    d = _labelled(4, 2, "Take: masks come from a trace, stay relative to the centre and the top level, and are saved "
                        "by name", "good", legend_rows=2)
    d.block("tr", 0, 0, "Trace", ["on the screen"], role="soft")
    d.block("ed", 1, 0, "Mask editor", ["from a trace;", "points dragged"], role="soft")
    d.block("mk", 2, 0, "Mask", ["relative to the", "centre and the", "top level"], role="soft")
    d.block("reg", 3, 0, "Registers", ["bins and", "level codes"], role="own")
    d.block("den", 0, 1, "Density display", ["zones drawn", "on it"], role="soft")
    d.block("nm", 2, 1, "Named masks", ["saved and", "loaded by name"], role="memory")
    d.block("trig", 3, 1, "Mask trigger", ["or the zone", "trigger"], role="own")
    d.link("tr", "ed", label="trace\npoints")
    d.link("ed", "mk", label="mask\npoints")
    d.iface("mk", "reg", I.REGS)
    d.link("reg", "trig", sa="b", sb="t", kind="control", label="mask or\nzones")
    d.link("den", "ed", sb="b", label="drawn\nzones")
    d.link("mk", "nm", sa="b", sb="t", both=True, label="files")
    return d


def s14_waterfall():
    """Section 14, lesson 9: a waterfall of the traces with a history to step back through and markers on the line
    shown, on the host; option P can use fosphor's waterfall module."""
    d = _labelled(4, 2, "Open: proposed as a new target, to decide; a history in host memory and markers on the line "
                        "shown", "open", legend_rows=2)
    d.block("tr", 0, 0, "Traces", ["maximum hold", "or average"], role="own")
    d.block("hist", 1, 0, "History", ["lines to step", "back through"], role="memory")
    d.block("wf", 2, 0, "Waterfall", ["lines in time,", "level in colour"], role="soft")
    d.block("scr", 3, 0, "Screen", ["waterfall under", "the spectrum"], role="soft")
    d.block("p", 0, 1, "Option P", ["fosphor's", "waterfall module"], role="own")
    d.block("ln", 2, 1, "Line shown", ["by number or", "start time"], role="soft")
    d.block("mk", 3, 1, "Markers", ["on the line", "shown"], role="soft")
    d.link("tr", "hist", label="lines via\nthe DMA")
    d.link("hist", "wf", label="lines in\ntime")
    d.link("wf", "scr", label="image")
    d.link("p", "hist", sb="b", fb=0.3, kind="optional", label="aggregated\nlines")
    d.link("hist", "ln", sa="b", sb="l", fa=0.7, label="chosen\nline")
    d.link("ln", "mk", label="levels")
    d.link("mk", "scr", sa="t", sb="b", label="readings")
    return d


def s14_save():
    """Section 14, lesson 10: saving what is shown, with its settings and the frequency the NCO's phase increment
    gives, not the one asked for."""
    d = _labelled(4, 2, "Open: proposed as a new target, to decide; each file carries its settings and the frequency "
                        "the NCO realises", "open", legend_rows=2, legend_ncol=2)
    d.block("res", 0, 0, "Results", ["map, traces,", "waterfall, I/Q"], role="soft")
    d.block("wr", 1, 0, "File writer", ["each result with", "its settings"], role="soft")
    d.block("fl", 2, 0, "Files", ["on the scope or", "a computer"], role="memory")
    d.block("pc", 3, 0, "Computer", ["opens results", "with settings"], role="host")
    d.block("set", 0, 1, "Settings", ["centre, span,", "RBW, length,", "window, scale"], role="soft")
    d.block("nco", 2, 1, "NCO frequency", ["as the phase", "increment", "realises it"], role="soft")
    d.link("res", "wr", label="what is\nshown")
    d.link("wr", "fl", label="files")
    d.link("fl", "pc", label="files")
    d.link("set", "wr", sb="b", fb=0.3, label="settings")
    d.link("nco", "wr", sa="l", sb="b", fb=0.7, label="frequency")
    return d


DIAGRAMS = {
'''

FN_NEW = FN_OLD.replace("\n\n\nDIAGRAMS = {\n", FUNCS)

REG_OLD = '    "rt_zone": zone_trigger,\n}\n'
REG_NEW = ('    "rt_zone": zone_trigger,\n'
           '    "rt_xs_rbw": s14_xseries,\n'
           '    "rt_runlen": s14_runlen,\n'
           '    "rt_halfwin": s14_halfwin,\n'
           '    "rt_persist2": s14_persist,\n'
           '    "rt_trigcrit": s14_trigcrit,\n'
           '    "rt_leveltrig": s14_leveltrig,\n'
           '    "rt_ch2": s14_ch2,\n'
           '    "rt_modes": s14_modes,\n'
           '    "rt_readout": s14_readout,\n'
           '    "rt_settings": s14_settings,\n'
           '    "rt_maskedit": s14_maskedit,\n'
           '    "rt_wf": s14_waterfall,\n'
           '    "rt_save": s14_save,\n'
           '}\n')

assert FN_NEW != FN_OLD
changes = [
    {"script": S, "old": DOC_OLD, "new": DOC_NEW, "why": "docstring lists the Section 14 figures"},
    {"script": S, "old": FN_OLD, "new": FN_NEW, "why": "the further designs of RTSA plan Section 14, one figure each"},
    {"script": S, "old": REG_OLD, "new": REG_NEW, "why": "register the Section 14 figures"},
]
Path(sys.argv[1]).write_text(json.dumps(changes, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(changes), "changes")
