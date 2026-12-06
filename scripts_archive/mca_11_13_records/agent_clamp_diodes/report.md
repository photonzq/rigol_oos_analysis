# Survey of junction diodes as the prefilter's clamp (record)

Research record behind Section 12 of `MCA_implementation_plan.md` ("A wider search for the clamp"). The search
covered production small-signal junction diodes that could replace the BAV199 as the passive prefilter's clamp,
against these targets per diode:
- less than 1 nA at +0.33 V at 25 and 55 °C;
- reverse leakage well below 1 nA at 0.1–0.33 V and 55 °C;
- 2 pF or less at 0 V;
- stored charge or recovery well below 1 µs;
- 0.6–0.8 V at 1 mA;
- a small package with a vendor model.

Spot-checked at source afterwards:
- the SSTPAD10 model (Linear Systems PDF, March 2026);
- the Linear Systems PAD data sheet (Doc 201142 Rev A8, p. 1);
- the Vishay PAD data sheet (Doc 70339 Rev H, p. 4-2), which gives 0.8 V typical at 1 mA where Linear Systems gives it at 5 mA;
- the BAS716 model's values.

## Findings

No production junction diode meets all six targets. The BAV199 die is close to the best available for low conduction
at +0.33 V. The only diode class with plausibly much less stored charge is the JFET-gate picoampere diode (PAD). Its
one vendor model (Linear Systems SSTPAD10) has TT = 10 ns, but it conducts 2–5 times more than the BAV199 model at
+0.33 V. No data sheet supports either that TT or the PAD's forward voltage at low current.

The BAV199 model's IS is 805.84E-18 A, which is 0.806 fA, not 0.81 aA as an early brief stated. The simulated
conduction of 0.0008 % (25 °C) and 0.011 % (55 °C) of the shunt's current at 0.33 V matches the model with ngspice's
default TNOM of 27 °C and the generation factor ((1 − V/VJ)^2 + 0.005)^(M/2) on the ISR term: 0.308 nA and 3.95 nA.

All non-PAD low-leakage diodes found are one of two kinds:
- **The BAV199 class.** These are Nexperia, Diodes Inc., Infineon and Central parts and their clones. trr is 0.6–0.8 µs
  typical and 1.5–3 µs maximum; TT is 0.87–1.02 µs. Nexperia's TT matches its typical trr through
  t_s = τ_T ln(1 + I_F/I_R): 0.71 µs for the BAV199 against 0.8 µs typical, and 0.60 µs for the BAS716 against
  0.6 µs typical.
- **Larger-die low-leakage rectifiers** (Rohm DA228U, Toshiba 1SS412, onsemi MMBD1501A, NXP BAS45A). These have
  3–4 pF and a lower V_F, so they conduct more at +0.33 V.

Every fast diode is lifetime-controlled, with N ≈ 1.75–2.2 and IS of nA. Nexperia's models of the BAS21, BAV23,
BAS321, BAS521, BAV21, BAS316, BAV756S, BAS56 and NUP1301 give 0.5–3 µA at +0.33 V.

Stored charge after a clamp pulse is Q = I_F τ_T (1 − exp(−t_p/τ_T)). With TT = 1.023 µs that is 95 pC at 1 mA for
0.1 µs and 1.98 nC at 5 mA for 0.5 µs. With TT = 0.866 µs (BAS716) it is 94 pC to 1.90 nC. With TT = 10 ns it is
10–50 pC.

## Vendor models: parameters and current at +0.33 V

I(0.33 V) at 25 °C is IS(e^(V/N V_T) − 1) + ISR(e^(V/NR V_T) − 1) with V_T = 25.69 mV and NR = 2 where the model
omits it, plus the D2 and R1 helper elements. The 55 °C column uses the model's own temperature law with TNOM = 25 °C.

| Model | IS / N | ISR / NR or D2 | CJO, VJ, M | TT | I(0.33 V), 25 °C | % of 36.6 µA | 55 °C | V_F at 1 µA / 1 mA |
|---|---|---|---|---|---|---|---|---|
| Nexperia BAV199, BAV170, BAW156, BAS116, BAS416, BAS116H, BAV199W (PSPICE) | 805.84 aA / 1.0246; RS 50 mΩ; IKF 362 µA | 298.95 fA / (2) | 1.90 pF, 1.272, 0.352 | 1.023 µs | 0.41 nA | 0.0011 | 5.3 nA | 0.551 / 0.763 V |
| Nexperia BAS716 | 3.519 fA / 1.093; RS 0.74 Ω | — | 1.817 pF, 0.651, 0.369 | 0.866 µs | 0.45 nA | 0.0012 | 7.4 nA | 0.547 / 0.741 V |
| Nexperia BAS116L, BAS116LS, BAS116QA, BAV170M, BAV170QA, BAS116GW (SPICE3, 2016–2022) | 0.2 fA / 1.00 | D2: 50 fA / 1.6, RS 200 Ω; R1 10 TΩ | 1.57–2.0 pF | 0 (unphysical) | 0.23 nA | 0.0006 | 2.6 nA | 0.574 / 0.752 V |
| Nexperia BAS116DY, BAS116VY (2023) | 0.7 fA / 1.11 | D2: 50 fA / 1.4 | 2.0 pF, 0.7, 0.3 | 0 | 0.56 nA | 0.0015 | 5.4 nA | 0.601 / ≈0.80 V |
| Nexperia BAS116T | 1.472 fA / 1.05 | — | 1.82 pF | 0; EG 0.69, XTI 2 (Schottky values) | 0.30 nA | 0.0008 | (unphysical law) | 0.549 / 0.735 V |
| Nexperia BAV199QC, BAV199S-Q (2022–23) | 2 nA / 2.12 | D2: 0.2 pA / 1.2 | 1.9 pF | 0 | 0.86 µA | 2.4 | — | fitted at high current only |
| Nexperia BAS45A, BAS45AL | 7 nA / 2.27 | 10 zA / 4.99 | 2.93 pF | 1.75 µs | 2.0 µA | 5.5 | — | unusable below about 1 mA |
| Linear Systems SSTPAD10 (March 2026, T_MEAS 21.11 °C) | 5.878 fA / 1.113; RS 18.11 Ω | 0.4 pA / 2.0 | 1.34 pF, 0.977, 0.33 | 10 ns (no basis stated) | 0.85 nA | 0.0023 | 11 nA | 0.541 / 0.757 V |

Notes on these files:
- **TT = 0 models show no stored charge.** For BAV199-die parts, use the PSPICE model with TT = 1.023 µs instead.
- **Same-die scatter is about two times** (0.23–0.56 nA) and sets the uncertainty floor on these comparisons.
- **The BAS716 model sits about 30 mV below its data-sheet V_F** (0.741 V at 1 mA against 0.77 V typical), so it
  probably overstates conduction about three times.
- **Two files are mislabeled.** `BAV199S-Q.txt` is headed BAV99S-Q and names its subcircuit `Zener`.
  `BAS116-Q.txt` contains the BAS116LS-Q model.
- **SSTPAD10 needs care.** Its model is published as a PDF and must be retyped. It uses `CJ0` and `T_MEAS=21.11`, so
  set TNOM = 21.11 in ngspice. With TNOM = 21.11 it gives 1.35 nA at 25 °C (0.0037 %) and 18.7 nA at 55 °C
  (0.051 %). With the default TNOM of 27 °C it gives 0.64 nA and 8.4 nA.

## Data-sheet values

**Nexperia BAV199, BAV199W, BAS416, BAS116 (same die, in production).** BAV199 v.4 (1 Apr 2023), BAV199W
(1 Oct 2022), BAS416 (8 Oct 2024) and BAS116 (5 Aug 2020), each p. 3, Table 7:
- V_F at most 0.9 V at 1 mA;
- I_R 3 pA typical and 5 nA maximum at 75 V at 25 °C; 3 nA typical and 80 nA maximum at 150 °C;
- C_d 2 pF typical at 0 V;
- trr 0.8 µs typical and 3 µs maximum (I_F = I_R = 10 mA, measured at 1 mA, R_L = 100 Ω).

BAV199, p. 4:
- Fig. 5 reads about 1.9 pF at 0 V and 1.5 pF at 1 V.
- Fig. 4 gives typical I_R at 75 V of about 0.015–0.02 nA at 55 °C. Scaled by depletion width, that is about 5 pA
  at 0.33 V.

For the anti-parallel pair, wire pins 1 and 2 to ground and pin 3 to the node.

**Nexperia BAS716 (SOD-523, in production, 2 Oct 2020).**
- p. 3, Table 7: V_F 0.77 V typical and 0.9 V maximum at 1 mA (0.85 V and 1.0 V at 10 mA); I_R 0.2 nA typical and
  5 nA maximum at 75 V; C_d 2 pF typical; trr 0.6 µs typical and 3 µs maximum.
- p. 4: Fig. 4 shows I_R at 75 V of about 0.15 nA at 25 °C and 0.3 nA at 55 °C. Fig. 5 shows about 1.8 pF at 0 V
  and 1.3 pF at 1 V.

**Diodes Inc. BAV199 (DS30232 Rev. 12-2).**
- p. 2: V_F at most 0.90 V at 1 mA; I_R at most 5.0 nA at 75 V (80 nA at 150 °C); C_T 2 pF typical; trr at most
  3.0 µs.
- p. 3: Fig. 2 reads about 0.67–0.69 V at 0.1 mA and 0.75–0.76 V at 1 mA. Fig. 4 reads about 1.6 pF at 0 V and
  1.2 pF at 1 V. Fig. 3's flat 0.5–1 nA across temperature is a test floor, not the device.
- The vendor models could not be retrieved because the site serves a bot check.

**Infineon BAS116 (2007-04-19).**
- p. 2: I_R at most 5 nA at 75 V; V_F at most 900 mV at 1 mA; C_T 2 pF typical; trr 0.6 µs typical and 1.5 µs
  maximum, the best guaranteed value in the class.
- p. 3: V_F about 0.69 V at 0.1 mA and 0.765 V at 1 mA; I_R about 1 pA at 25 °C and 10 pA at 55 °C.
- End of life; a distributor gives last order on 2026-12-31.

**Central CMPD6001 family (SOT-23, SOD-523, SOT-563 opposing pair, SOD-323).**
- CMDD6001 data sheet R5 (2011), p. 1: I_R at most 500 pA at 75 V; V_F at most 0.85 V at 1 mA; C_T at most 2.0 pF
  at 0 V; trr at most 3.0 µs. These are maximum values only, with no curves.
- The SOD-323 part is being discontinued in favour of the CMDD6001F (PDN01277, 14 Jan 2026).
- No SPICE model was found.

**Linear Systems SSTPAD5 to SSTPAD100 (SOT-23, JFET-gate picoampere diodes; Doc 201142 Rev A8, 07/23/2025, p. 1).**
- BV at least 30 V.
- V_F 0.8 V typical and 1.5 V maximum at 5 mA.
- C_rss 1.5 pF typical and 2 pF maximum at −5 V; only the PAD1 and PAD5 in TO-72 are 0.5/0.8 pF.
- I_R at most 5 pA (SSTPAD5) or 10 pA (SSTPAD10) at −20 V.
- Forward current at most 10 mA.
- p. 2, Fig. 1 shows anti-parallel JPAD20s limiting an op-amp input to 0.8 V typical.

**InterFET SMPPAD1, SMPPAD2, SMPPAD5 (SOT-23, PAD1 die; IF35301.R01, Nov 2021).**
- p. 2: I_R at most 1, 2 and 5 pA at −20 V; V_F 0.8 V typical and 1.5 V maximum at 5 mA; C_R at most 0.8 pF at
  −5 V.
- No SPICE model and no trr specification.

**Vishay Siliconix PAD, JPAD, SSTPAD (Doc 70339 Rev. H, 04-Jun-01; the original design and the only curves).**
- p. 4-2: V_F 0.8 V typical and 1.5 V maximum at 1 mA. C_R at −5 V is 0.5/0.8 pF for PAD1 and PAD5 and 1.5/2 pF
  for the others. I_R at −20 V is 0.3 pA typical (PAD1) and 1 pA typical (PAD5, SSTPAD5).
- The I_R-against-temperature figure reads about 1.6 pA (PAD1, PAD5) and about 5 pA (other grades) at 55 °C.

The disagreement on whether 0.8 V is reached at 1 mA or at 5 mA leaves the PAD's current at +0.33 V uncertain by about
8 times.

## Ranking against the targets

1. **InterFET SMPPAD1.** It has the lowest guaranteed C and I_R, and the class may have a short TT. There is no model
   and no recovery data.
2. **Linear Systems SSTPAD5 or SSTPAD10.** In production, with the only vendor model with a short TT; per that model
   it conducts 2–5 times more than the BAV199.
3. **Nexperia BAS716.** trr 0.6 µs typical (TT 0.87 µs) against 0.8 µs, a gain of about 15–25 %.
4. **Central CMPD6001 family.** It has the best guaranteed leakage, but is in the 3 µs trr class and has no model.
5. **Nexperia BAV199W, BAS416, BAS116.** The reference die in other packages.
6. **Infineon BAS116.** It has the best guaranteed trr, 1.5 µs maximum, but is end of life.
7. **Diodes Inc. BAV199, BAV199W, BAV199T.** Same class.
8. **Nexperia BAS116DY or BAV199S-Q.** Pairs in one package, but their models must not be used.

## Unsuitable families

- **Fast switching diodes and ESD steering arrays.** BAV99, BAS16, BAS316 and BAV756S have IS of 2.6–3.9 nA with
  N 1.85–1.93. The NUP1301 (onsemi) is rated at most 2.5 µA at 70 V. Vishay's SOT-23 range has nothing below 25 nA
  maximum I_R.
- **High-voltage switching diodes rated about 50 ns** (BAS19/20/21, BAV21, BAV103, BAV23, BAS321, BAS521, GSD2004).
  IS is 0.8–22 nA with N 1.75–2.2, giving about 1–3 µA at +0.33 V.
- **Larger-die low-leakage rectifiers.**
  - onsemi MMBD1501A family: C_T at most 4 pF, and about 0.3 µA at +0.33 V by extrapolation.
  - Rohm DA228U: about 3.3–3.8 pF, with no trr specification.
  - Toshiba 1SS412: 3 pF, and not recommended for new designs.
  - NXP BAS45A: 2.9 pF, trr 1.5 µs typical, in a DO-34 package.
- **Picoampere diodes in through-hole or larger packages.** These are the PAD in TO-72/TO-18, the JPAD in TO-92, the
  DPAD and the FJT1100. The 1N3595 and FJH1100 were not read, because of their packages.
- **Schottky, PIN, Zener and TVS parts**, excluded by the brief.

## Not verified

- No data sheet gives a trr or stored charge for any PAD-type diode; a bench recovery test decides.
- The PAD's V_F between 1 µA and 1 mA is unknown, because the data sheets conflict.
- InterFET SMPPAD1 has no model.
- The Diodes Inc. models could not be retrieved, because of the bot check. The Toshiba 1SS412 model download was refused.
- Whether Central has models is unknown.
- onsemi's own BAS116LT1G and BAV199LT1G data sheets were not read.
- The Infineon and Central production statuses come from distributor listings.
- All 55 °C currents come from the models' temperature laws.
