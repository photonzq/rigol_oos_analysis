# Survey of transistor and JFET junctions as the prefilter's clamp (record)

This is a research record behind Section 12 of `MCA_implementation_plan.md`. It asks which small-signal BJT
base–emitter junctions (base tied to collector) and JFET gate junctions could replace the BAV199 as the passive
prefilter's clamp. The targets are the same as in the diode survey.

The following were later checked at source:
- NXP discontinuation notice 202504001DN, p. 2: every BFU520 variant has a last-time-buy date of 30 Jun 2026.
- BFU520A data sheet, Rev. 1 (13 Jan 2014), p. 8:
  - Fig. 5: I_C is about 16 nA at V_BE = 0.5 V.
  - Fig. 7: the reverse base current is about 15 nA at V_EB = 1 V, nearly the same from −40 to 125 °C. That marks it
    as tunnelling, and the figure has no data below 1 V.
- The NXP BFU520A and Infineon BFR181 model files.

## Method

No circuit simulation was run. The single-junction Gummel–Poon equations were evaluated with V_BC = 0 and SPICE's
temperature laws:

I(V,T) = I_S(T)/q1 · e^(V/N_F V_T) + I_S(T)/β_F(T) · e^(V/N_F V_T) + I_SE(T) · e^(V/N_E V_T),
with q1 = 1/(1 − V/V_AR).

Check: Nexperia's MMBT3904 model with T_nom = 27 °C gives 1.318 nA (0.0036 %) at 25 °C and 33.3 nA (0.0909 %) at
55 °C. These match the ngspice results of `mca_clamp_spice.py`.

Ideal-junction limit: I(0.33 V) = 1 mA × exp[−(V_1mA − 0.33)/V_T]. At 25 °C this is 0.56 nA for V_1mA = 0.70 V,
79 pA for 0.75 V, 25 pA for 0.78 V and 1.6 pA for 0.85 V. The factor from 25 to 55 °C is about 21.

## Vendor models

The column definitions are:
- I_user is the brief's formula, with the model values taken as valid at 25 °C.
- I25 and I55 include the temperature laws and q1, at T_nom = 27 °C unless the row says otherwise.
- C0 is CJE plus the emitter's package capacitances at 0 V, per device.
- ΔC pair is the anti-parallel pair's change from 0 to 0.18 V.

| Part (model) | I_user | I25 | I55 | V at 1 mA / 5 mA | C0 | ΔC pair | TF |
|---|---|---|---|---|---|---|---|
| BFU520A, SOT23 (NXP die BFU520D, v1.0 Nov 2013) | 42.5 pA | 30.8 pA | 0.42 nA | 0.796 / 0.841 V | 0.90 pF | 8 fF | 10 ps |
| BFU520W, SOT323 (same die) | same | same | same | same | 0.83 pF | 8 fF | 10 ps |
| BFR181, SOT23 (Infineon v3.0, Aug 2013), T_nom 25 °C | 39.8 pA | 36.8 pA | 1.03 nA | 0.777 / 0.823 V | 0.52 pF | 5 fF | 17 ps |
| BFT25A, SOT23 (Philips 1992) | 9.1 pA | 6.3 pA | 0.10 nA | 0.830 / 0.906 V | 0.30 pF | 1 fF | 5 ps |
| BFR505, SOT23 (Philips 1992) | 74 pA | 50 pA | 0.86 nA | 0.771 / 0.819 V | 0.36 pF | 11 fF | 7 ps |
| BFU530A, SOT23 (NXP) | 57 pA | 41 pA | 0.55 nA | 0.789 V | 1.09 pF | — | 10 ps |
| BFU550A, SOT23 (NXP) | 71 pA | 51 pA | 0.69 nA | 0.783 V | 1.27 pF | — | 10 ps |
| MMBTH10 (Fairchild Process-42 model) | 29.5 pA | 21.8 pA | 0.44 nA | 0.787 / 0.833 V | 1.52 pF | 39 fF | 136 ps |
| MMBTH10 (Diodes Inc. model) | 0.84 nA | 0.72 nA | 3.5 nA | 0.775 V | 6.27 pF | 128 fF | 130 ps |
| BFR92A (Philips 1995) | 177 pA | 120 pA | 2.4 nA | 0.746 V | 0.96 pF | 28 fF | 15 ps |
| BAV199 (ngspice, reference) | — | 0.29 nA | 4.0 nA | ≈0.78 V | 1.9 pF | — | TT 1.02 µs |

**Not included above: the reverse current of the partner junction.** In the pair, one junction is always biased in
reverse. SPICE gives femtoamps for it, but the real current is tunnelling through the heavily doped base–emitter
junction. Only NXP publishes it (BFU520A and BFU520Y, Fig. 7, p. 8): 15 nA at V_EB = 1.0 V, about 0.26 µA at 1.5 V.
Extrapolated to 0.33 V, that is 28 pA to 0.3 nA, about the forward current at 25 °C. It needs measuring at 0.1–0.33 V
and 55 °C.

**Stored charge is negligible.** At 5 mA it is about 0.06 pC (BFU520), 0.09 pC (BFR181) and 0.07 pC (BFT25A),
against about 5 nC for the BAV199.

## Per part

### NXP BFU520A, BFU520W, BFU520Y, BFU520
- Discontinued under DN 202504001DN, with last-time-buy 30 Jun 2026 for all versions, BFU530 to BFU590 included.
- C_e is 0.64 pF typical at V_EB = 0.5 V (Table 9, p. 4).
- V_EB is 3 V maximum (2 V recommended). ESD rating is only ±150 V HBM (BFU520Y Rev. 1, Tables 6–7, p. 3).
- f_T is 10 GHz.
- The model zip is BFU5XX_family_SPICE_GP_v2.zip from nxp.com, with no BFU520Y file. The SOT23 package network has
  bond-wire and lead inductances of 0.06–1.3 nH.

### Infineon BFR181, BFR181W, BFS481 (dual)
- The low-noise RF transistor line is marked discontinued, with an EOL notice of 2026-06-03. The last-time-buy date of
  about May 2027 comes from distributor snippets only and is unverified.
- V_EBO is 2 V. I_EBO is at most 1 µA at 1 V. C_eb is 0.35 pF (0.4 pF for the BFS481) at V_EB = 0.5 V. f_T is 8 GHz.
- The v3.0 model comments out ".OPTION TNOM=25". The BFS481's own 1996 model is not physical (CJE 1.8 fF).

### NXP BFT25A, BFS25A
- Obsolete. V_EBO is 2 V, I_C at most 6.5 mA, f_T 5 GHz.
- The 1992 model has NF = 0.98, which is not physical, so the model is about 1.45 times optimistic.

### NXP BFR505, BFS505, BFM505 (dual)
- Obsolete. V_EBO is 2.5 V. C_e is 0.4 pF.

### onsemi MMBTH10LT1G, MMBT918LT1G
- Active. MMBT918's C_ibo is at most 2.0 pF.
- onsemi has no SPICE model. The two proxy models for the MMBTH10 differ by about 30 times.

### JFETs and PAD diodes
- The gate junction into a lightly doped channel has a large forward saturation current, so it fails target 1.
- The SSTPAD10 model gives 1.35 nA at 25 °C and 18.7 nA at 55 °C at +0.33 V.
- The 2N4117A and MMBF4117 have I_GSS of 1–10 pA in reverse and C_iss of at most 3 pF. Their models are fitted to
  reverse leakage only.
- No measured gate recovery was found.

## Ranking

1. **BFU520Y, BFU520W, BFU520A.** About ten times less current than the BAV199, 0.83–0.90 pF and TF 10 ps. The
   last-time-buy date has passed, and ESD is ±150 V.
2. **BFS481, BFR181W, BFR181.** 0.52 pF and TF 17 ps; 0.74–1.03 nA at 55 °C; orderable for a while.
3. **BFT25A, BFS25A.** The best electrically, but obsolete.
4. **BFM505, BFR505.** Obsolete.
5. **BFU530.**
6. **MMBTH10LT1G.** Active, but has no model.
7. **BFU550.**
8. **BFR92A.** About the limit for ordinary RF dies.

## Unsuitable families

- **General-purpose transistors and matched pairs** (BC847, BCM847, BCV61/62, MMBT3904): their capacitance is too
  large.
- **Switching transistors** (PMBT2369): 3.8 pF, and 10.8 nA at 55 °C.
- **Larger NXP RF dies** (BFR93A, BFR520, PBR94x, PBR951, BFS17): more current.
- **Substrate-isolated SiGe parts** (Infineon BFP4xx–7xx, NXP BFU6xx/7xx): with the substrate tied to the emitter,
  each carries a forward-biased collector–substrate diode in the pair.
- **Active onsemi parts without models**, and Rohm and Toshiba RF parts at end of life.

## Not verified

- Reverse base–emitter leakage below 1 V for any part.
- The BFS481's last-time-buy date, and stock of the obsolete parts.
- The die and IS of the active onsemi parts.
- The forward gate current of any JFET.
