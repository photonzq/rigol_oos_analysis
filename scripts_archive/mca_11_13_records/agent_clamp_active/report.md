# Survey of parts and prior art for an active reset clamp (record)

This is the research record behind the drafted PF5 (a reset-triggered switch) and PF6 (an op-amp precision clamp) for
Section 12 of `MCA_implementation_plan.md`. Neither draft is applied; both are in `pending_overdrive/`.

The search was stopped early, at the user's wrap-up. Values were read from data-sheet page images at 100–160 dpi.
Values that came only from search text are marked as such. Nothing here has yet been checked at source by the main
session.

## The node

The numbers below use these values:
- R_s = 1.1 kΩ (the 1.0 kΩ series resistor plus the preamplifier's 100 Ω output);
- C = 330 pF;
- R_sh = 9.09 kΩ ∥ 1 MΩ ≈ 9.0 kΩ;
- a reset step of 2.05 V;
- τ_HP ≈ 3.4–3.5 µs.

**On-resistance and hold time.** While the switch holds the node, the capacitor's error decays as
2.05 V · exp(−t/τ_on), with τ_on = (R_s + R_on)C. When the switch opens, the node steps to about 0.891 times that
error.

| R_on | τ_on | after 2.0 µs | after 2.5 µs | after 3.0 µs |
|---|---|---|---|---|
| 0 Ω | 0.363 µs | 7.4 mV | 1.9 mV | 0.47 mV |
| 100 Ω | 0.396 µs | 11.7 mV | 3.3 mV | 0.93 mV |
| 400 Ω | 0.495 µs | 32 mV | 11.7 mV | 4.3 mV |
| 600 Ω | 0.561 µs | 52 mV | 21 mV | 8.7 mV |

**Charge injection.** At opening, the injected charge Q first lands on C_f ≈ 20 pF, then spreads to C with a time
constant of about 21 ns. That leaves a step of Q/(C_f + C), about 2.9 mV per pC, which then decays on τ_HP.

**Leakage.** 1 ppm of the shunt's 36.6 µA at 0.33 V is 36.6 pA. The shortlisted switches leak picoamps to tens of
picoamps at 25–55 °C.

**A clamp outside the signal window.** A clamp level anywhere outside the signal window still leaves the node to
decay on τ_HP. From −0.72 V that is about 14 µs; from −0.30 V it is about 11.2 µs. Only holding the node at the
baseline removes that decay. For the same reason, a limiting amplifier protects the scope but leaves the node's
recovery unchanged.

**Comparator threshold.** A threshold of −0.3 V lies inside the ±0.33 V design margin. About −0.45 to −0.5 V lies
between that margin and the clamp's −0.72 V. Sensing the preamplifier's output avoids the question entirely.

## Analog switches

1. **Vishay DG611E or DG612E** (quad SPST; S20-0209 Rev. C, 20 Apr 2020, p. 4, specified at ±5 V).
   - C_S(off) and C_D(off) 3 pF typical.
   - Charge injection 1.4 pC typical (about 1.2–1.45 pC across ±5 V, p. 7).
   - Leakage ±0.5–8 pA typical; ±0.1 nA maximum at room temperature and ±0.25 nA from −40 to 85 °C.
   - R_on 72 Ω typical, 115 Ω maximum.
   - Turn-on 23/50 ns (typ/max).
2. **TI TMUX6111 or TMUX6112** (quad SPST; SCDS383F, specified at ±15 V and usable down to ±5 V).
   - C_D(off) 2.4/3.1 pF (typ/max).
   - Charge injection 0.6 pC (Fig. 6-7/6-8; put the drain on the node).
   - Leakage 5 pA typical, ±20 pA maximum at 25 °C.
   - R_on 120 Ω at ±15 V; about 0.5–0.6 kΩ at ±5 V is inferred, not specified.
   - Turn-on 66/78 ns (typ/max).
3. **ADI ADG1201** (SPST, SOT-23-6; Rev. A, Table 1, p. 3; Figs. 4, 9, 12, 17).
   - C_S(off) 2.4 pF, flat within ±0.05 pF over ±5 V.
   - Charge injection about −0.3 to −0.4 pC at ±5 V.
   - R_on about 340–410 Ω at ±5.5 V.
   - Turn-on 140/170 ns (typ/max).

Also read:
- TMUX6119: 1.9 pF and about 0.7 pC with the source on the node, or 4.3 pF and 0.19 pC with the drain there.
- ADG611/612/613: 5 pF and −0.5 pC at ±5 V.
- MAX4503: 3 pF and 1 pC typical, but 10 pC maximum.

Rejected:
- TMUX1101 and TMUX1121, which are single 5 V parts;
- ADG701, DG9421E and 74HC4316;
- discrete DMOS (SST210, an estimated 1.4–7.5 pC);
- JFETs (about 35 pC).

## Comparators

1. **TI TLV3501** (SOT-23-6; SBOS321E). Delay 4.5/6.4 ns at 20 mV overdrive; input bias ±2 pA; input capacitance
   2 pF common-mode.
2. **ST TS3011** (DS8604 Rev 9). Delay 8–9 ns; input bias 1 pA typical, 20 pA maximum.

Neither reaches −0.3 V on a single 5 V supply, so both need a split supply, for example ±2.5 V, and a level shift for
ground-referenced logic. When sensing the 100 Ω preamplifier output, the TLV3601 or LTC6752, with microamp bias, also
work.

## Limiting amplifiers

1. **TI OPA698** (SBOS258E, §6.5, pp. 4–5, ±5 V).
   - Recovery 1 ns; limiter offset ±5 mV typical, ±30 mV maximum; linear to within 20–30 mV of the limit.
   - Input bias 0.2 µA typical, ±10 µA maximum; common-mode input 33 MΩ ∥ 1.4 pF.
   - Supply current 15.5 mA.
2. **ADI AD8036** (Rev. B, p. 2). Recovery 1.5 ns and clamp accuracy ±3 mV, but a 100 mV soft knee and 4 µA input
   bias.

## Precision clamp

Nothing read contradicts its verdict, limited. A clamp level outside the signal window leaves the τ_HP decay.

## Prior art

- **Landis, Goulding and Jaklevic, UCRL-19796 (LBL, June 1970), printed p. 3.** The preamplifier's Schmitt trigger
  fires an inhibit one-shot that "controls a clamp across the amplifier differentiator" and also inhibits the DC
  restorer (https://escholarship.org/uc/item/9d92x7wk).
- **Landis, Goulding, Pehl et al., UCRL-20151 (LBL, Nov 1970), printed pp. 11–13 and Fig. 9.** The inhibit is placed
  ahead of the reset transient and extended after it.
- **Goulding, "Signal processing for semiconductor detectors" (LBL, 1982), printed pp. 13–14, Figs. 19–20.** Harwell's
  processor switches the coupling network to a very low resistance to discharge the coupling capacitor.
- **Landis, Madden and Goulding, IEEE Trans. Nucl. Sci. 45(3) 805 (1998), p. 806.** The reset circuit provides an
  inhibit output for later stages.
- **US 7,858,946 B2 (Bruker AXS Microanalysis, 2010), col. 9 lines 15–25 and claims 9–10.** A switch clamps a
  capacitively coupled network once per detector reset.
- **US 3,944,920 (1976).** A differentiator node is switched to ground, with its charge injection cancelled by an
  opposite pulse.
- **Amptek DP5 Programmer's Guide Rev B1, §5.1.50, p. 155.** A programmable reset lockout of 1–3226 µs.

## Not verified

- ADI and Maxim product status and models (search text only).
- On-resistance of the TI parts at ±5 V.
- The ORTEC 673 and 671 manuals.
- Several downloaded papers and data sheets that were not read.
