"""One-off: make build_r6.py from build_r5.py by adding Section 12's rise-time histograms (the inversion of the ratio
with its spread as a new equation, a figure of both, the two designs' flow diagrams) and X1's budget with the ratio
test and the peak's list-mode word.

Usage: python patch_builder.py <build_r5.py> <build_r6.py>
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
assert "\r\n" not in text


def swap(t, old, new):
    assert t.count(old) == 1, (old[:80], t.count(old))
    return t.replace(old, new)


# 1. the discrimination paragraph cites the flow diagram, and the second word's flip-flops and X1 are named
text = swap(text,
            r'''"list-mode record. For the host to cut again with other settings, a register adds $h_f$ in a second 64-bit "''',
            r'''"list-mode record (Figure @fig:risehost). For the host to cut again with other settings, a register adds "
        "$h_f$ in a second 64-bit "''')
text = swap(text,
            r'''"second word adds about 100 LUTs. Where the rise itself discriminates better, the second pass of Section 11's "''',
            r'''"second word adds about 100 LUTs and 200 flip-flops, and X1 below counts both. Where the rise itself "
        "discriminates better, the second pass of Section 11's "''')

# 2. the rise-time histograms, after the discrimination paragraph
ANCHOR = r'''        "engine measures it on the integrated pulse (Figure @fig:risetime)."))
    P.append(W(
        "**The DP5G, the family's processor for scintillators.**'''
NEW = r'''        "engine measures it on the integrated pulse (Figure @fig:risetime)."))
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
        "**The DP5G, the family's processor for scintillators.**'''
text = swap(text, ANCHOR, NEW)

# 3. X1's budget with the ratio test and the second word (mca_sca_xrf.py)
text = swap(text,
            r'''"and the pulser, X1, takes 25,468 LUTs (55.1 %), 7 DSP48E1 (4.4 %) and 51 BRAM36 (53.7 %), and 27,418 LUTs "
        "(59.3 %) with the SCA mode (`scripts_archive/mca_sca_xrf.py`)."))''',
            r'''"and the pulser, X1, takes 25,668 LUTs (55.6 %), 8 DSP48E1 (5.0 %) and 51 BRAM36 (53.7 %), and 27,618 LUTs "
        "(59.8 %) with the SCA mode (`scripts_archive/mca_sca_xrf.py`)."))''')
text = swap(text,
            r'''"pulse selection with the reset lockout, and the SCA mode on each analysed pulse. 55 % of the LUTs "
                 "and 54 % of the block RAM with the pulser, 59 % of the LUTs with the SCA mode."))''',
            r'''"pulse selection with the reset lockout, and the SCA mode on each analysed pulse. 56 % of the LUTs "
                 "and 54 % of the block RAM with the pulser, 60 % of the LUTs with the SCA mode."))''')
out.write_text(text, encoding="utf-8")
print("written", out)
