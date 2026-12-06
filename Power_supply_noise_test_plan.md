# Supply noise on the DHO914S: how USB-C powers it, and a test plan

This note asks whether the scope's power supply adds noise to its measurements, explains how the USB-C port delivers
power to the DHO, and plans a set of tests with a bench supply on a modified cable that would settle the question.
It starts from the noise records of a DHO914S taken with the USB-PD adapter, a power bank and an alternative supply,
then explains the USB Type-C connector and the USB Power Delivery exchange from their specifications. It then states
what the DHO actually draws, from Rigol's documents, a captured negotiation, forum measurements and the input
regulator's data sheet, and closes with the tests and what each outcome would mean.

## 1. What the records already say

Why it matters: the tests below are worth their effort only where the records leave a question open, and the records
already separate some of the possible causes.

The records are of a DHO914S, CH1 alone, at 1.25 GSa/s with 50 Mpts (40 ms) each, saved as the scope's `.bin`
files: all thirteen ranges from 1 mV/div to 10 V/div with the USB-PD adapter that came with the scope, 1, 50 and
100 mV/div again with a power bank as the supply, and 50 mV/div, 100 mV/div and 1 V/div with an alternative supply.
The files record neither the input termination nor the bandwidth-limit setting. The densities are one-sided, $S(f)$
in V²/Hz, from the PSD viewer's multi-resolution Welch estimator, continued with the same estimator to 625 MHz
(`scripts_archive/noise914_analysis.py`, results in `runs/noise914_dho914s/`). Figure 1 compares the adapter and the
power bank on the three ranges they share.

![Figure 1](figures/noise914_powerbank.png)

*Figure 1. Noise density of the DHO914S, CH1, with its USB-PD adapter and with a power bank, on 1, 50 and 100 mV/div
(records of the user's unit, Welch densities). The power bank adds the same excess in volts, about 0.3 µV/√Hz from 3
to 10 kHz, on 1 and 50 mV/div, which hides under the hump of 100 mV/div; above 10 MHz the two supplies agree to
within 0.7 dB. Script: `scripts_archive/noise914_analysis.py`.*

Three findings bear on the supply:

- *The power bank adds noise on the sensitive ranges.* The excess is the difference of the two densities in power,
  $\sqrt{S_\text{bank} - S_\text{adapter}}$. It is 288 and 329 nV/√Hz at 3 kHz on 1 and 50 mV/div, 325 and 265
  nV/√Hz at 10 kHz, 99 and 96 nV/√Hz at 30 kHz and 32 and 28 nV/√Hz at 100 kHz. Integrated from 1.8 to 100 kHz, the
  noise rises from 4.17 to 45.5 µV rms on 1 mV/div, $10\log_{10}\big((45.5/4.17)^{2}\big) = +20.8$ dB, and from 9.14
  to 40.3 µV rms on 50 mV/div, +12.9 dB. Per sample, 1 mV/div goes from 42.0 to 69.2 µV rms. For a trapezoidal
  shaper with a rise of 1 µs and 3 MeV over 90 % of the range (the MCA plan's measure), the line on 1 mV/div widens
  from 4.49 to 13.5 keV, and on 50 mV/div from 0.29 to 0.37 keV, or from 0.18 to 0.49 keV at a rise of 4.68 µs.
- *It enters ahead of the gain of the most sensitive input path.* The excess is the same in volts at the BNC on
  1 and 50 mV/div, two ranges of the same input path whose gains differ by a factor of 50. Noise made after that gain
  would differ by the same factor. It therefore enters at the input stage of that path: through its supply or
  reference, or as a common-mode current through the input connection. The records cannot tell these apart.
- *The low-frequency hump of the larger ranges does not come from the external supply.* On 100 mV/div the two
  supplies give the same density to 0.14 dB from 1.8 to 100 kHz, although a power bank and a mains adapter make very
  different ripple. In the records the hump is fixed in volts at the input within each of the front end's input
  paths and absent on 1 to 50 mV/div (`runs/noise914_dho914s/noise914_table.json`, the density at 10 kHz per
  range). Its source may still be inside the scope, for example its own
  converters; a forum user found CH1, the channel recorded here, noisier at low frequencies than CH2 and nearer the
  chips' DC-DC converters (EEVblog, "Hacking the Rigol DHO800/900 scope", msg6150253).

With the adapter, the most sensitive path shows what an input stage alone would give: 2.83 nV/√Hz from 20 to
40 MHz with a $1/f$ corner of 0.51 to 0.69 MHz. Forum measurements on DHO804s with other supplies are close to it:
−170 dBV/√Hz, 3.16 nV/√Hz, on 1 mV/div (EEVblog, "Hacking the Rigol DHO800/900 scope", TheoB, msg5798891), and two
AC rms readings that put the $1/f$ corner near 0.6 MHz (EEVblog, "Rigol DHO804 Test and Compare Thread", Martin72,
msg5241984 and msg5242371). Nothing in the records points to the adapter as a source, and two comparisons argue
against it. The alternative supply, which the user recorded for this comparison, gives the adapter's density on all
three of its ranges (band powers over 16 segments of 2.5 ms per record, ± one standard error,
`scripts_archive/noise914_supply_compare.py`). From 1.8 to 100 kHz it lies +0.39 ± 0.14 dB from the adapter on
50 mV/div, where the power bank adds +12.8 dB, and +0.04 ± 0.19 and +0.43 ± 0.24 dB on 100 mV/div and 1 V/div; at
10 kHz on 50 mV/div it gives 42.4 against 44.0 nV/√Hz. From 0.1 to 125 MHz the two agree to within 0.6 dB on all
three ranges. These differences are significant within the records, but they are of the size by which the
converter's own noise differs from one power-up to the next: on 50 mV/div its noisiest core carries 1.62 times the
median core's rms noise in the record with the alternative supply and 1.45 times in the record with the adapter.
Above 125 MHz the band power follows the lines of the converter's eight cores, whose offsets every power-up moves
anew (dekajoule `docs/fork/core-offset.md`, round 17; on 1 V/div the offset pattern carries −53.4 dBFS in the record
with the alternative supply against −52.1 dBFS with the adapter, `scripts_archive/noise914_cal_compare.py`), so it
differs by −0.38 to −1.24 dB, while the floor between the lines agrees to within 0.5 dB. The adapter and the power
bank, supplies of different construction, one fed from the mains and one from a battery, likewise give the same
density wherever the bank adds nothing of its own: within 0.14 dB from 1.8 to 100 kHz on 100 mV/div, and within
0.7 dB above 10 MHz on all three ranges. If ripple from the adapter set the noise, the other two supplies would have
to deliver the same ripple spectrum wherever they agree with it; similar converters could do so, but it is unlikely.
Noise coupled from the adapter is therefore probably not the dominant part of what the records show. The bench
supply of T1 settles the remaining doubt,
including the noise below a few kilohertz on the sensitive ranges, which the records cannot exclude. So the coupling
is significant for the power bank, on the sensitive ranges below about 1 MHz, and probably minor for the adapter;
whether the bank acts through ripple on VBUS or through the ground and common-mode path is the question that the
tests of Section 5 answer.

## 2. How a USB-C port carries power

Why it matters: the modified cable has to present to the scope what a USB-C source presents, or at least what the
scope needs to start, and the explanation below says which pins and signals that involves.

**The connector and the cable.** The USB Type-C receptacle has 24 pins. Power uses four VBUS pins (A4, A9, B4, B9)
and four ground return pins (A1, A12, B1, B12), which are connected together within the plug and bussed together on
the board at the receptacle; the configuration channel uses CC1 (A5) and CC2 (B5) (USB Type-C Cable and Connector
Specification Release 2.0, August 2019, Table 3-4 and its notes 2 and 3, p. 68). In the cable the power travels on
the wires GND_PWRrt1 and PWR_VBUS1, with an optional second pair GND_PWRrt2 and PWR_VBUS2, beside one CC wire, the
optional VCONN wire for powered cables and the braid (same specification, Table 3-6, p. 71). The cable may drop at
most 500 mV on VBUS and 250 mV on ground at its rated current, contacts included (Section 4.4.1 and Figure 4-1,
p. 140). A source keeps its VBUS pin unpowered until a sink is attached (Section 4.4.2, p. 141), so a USB-C source
socket is "cold". A 15 V or 20 V supply travels on exactly the same pins and wires as 5 V; nothing in the cable
changes, and any cable that contains electronics must tolerate 21 V on VBUS (Section 4.6.2, p. 218). Figure 2 shows
the power path of the DHO on its adapter.

![Figure 2](figures/flow/pw_power_path.png)

*Figure 2. The DHO on its USB-PD adapter (Section 2): the adapter's output and its PD controller, the cable's power
wires and CC wire, and inside the scope the PD sink controller on CC and the step-down modules that take VBUS
directly, followed by further converters for the front end, ADC, FPGA and RK3399. The adapter's controller sets its
output to the voltage that the scope requests. Script: `scripts_archive/flow_power_test.py`.*

**Detecting the other side on CC.** A source pulls CC up through a resistor $R_p$, or a current source, and a sink
pulls it down through $R_d = 5.1$ kΩ (Tables 4-24 and 4-25, pp. 235–236). The value of $R_p$ advertises the current
that the source offers at 5 V: 56 kΩ to 4.75–5.5 V for default USB power, 22 kΩ for 1.5 A and 10 kΩ for 3.0 A, or
36, 12 and 4.7 kΩ to 3.3 V, or 80, 180 and 330 µA from a current source (Table 4-24, p. 235). Other pull-up voltages
are allowed if they stay below 5.5 V and put the sink's CC voltage in the right window (Section 4.11.1, p. 235). The
sink reads the advertisement as the voltage across its $R_d$: 0.25–0.61 V for default power, 0.70–1.16 V for
1.5 A and 1.31–2.04 V for 3.0 A (Table 4-36, p. 241). The CC pin that sees the pull-down also tells the source the
plug's orientation.

**Above 5 V only by contract.** USB Type-C current alone gives 1.5 A or 3.0 A at 5 V, and USB PD, with a
configurable voltage and up to 5 A, takes precedence over every other method (Table 4-17, p. 217, and Section
4.6.2.1, p. 218). Any voltage above 5 V therefore needs a USB PD contract (TI, "USB PD Power Negotiations", SLVA842,
November 2016, Section 1, p. 3).

**The USB PD exchange.** The messages travel on the CC wire, biphase-mark coded at 300 kbit/s (270 to 330 kbit/s;
USB Power Delivery Specification Revision 3.0, Version 1.1, Table 5-17, p. 87). After attach, the source turns VBUS
on at 5 V and sends Source_Capabilities, a list of 32-bit power data objects. In a fixed-supply object, bits 19 to 10
give the voltage in units of 50 mV and bits 9 to 0 the maximum current in units of 10 mA (Table 6-9, p. 117). The
sink answers with a Request whose bits 30 to 28 give the position of the chosen object in the list, bits 19 to 10
the operating current and bits 9 to 0 the maximum operating current, both in units of 10 mA (Table 6-18, p. 123).
The source answers Accept, moves VBUS to the new voltage and sends PS_RDY when it has settled; every message is
acknowledged with GoodCRC (SLVA842, Figure 5, p. 10, and its eight steps, p. 11). Figure 3 shows the exchange.

![Figure 3](figures/flow/pw_pd_exchange.png)

*Figure 3. The USB PD exchange (Section 2): attach on CC, VBUS at the default 5 V, Source_Capabilities with the
offered voltages, the sink's Request naming one of them by position, Accept and the move of VBUS, PS_RDY, and the
contract that holds until detach, a hard reset or a new request; the GoodCRC acknowledgements are left out (USB PD
Revision 3.0, Tables 6-9 and 6-18; SLVA842, Figure 5). Script: `scripts_archive/flow_power_test.py`.*

**Which voltages a source must offer.** A source with a power rating of $x$ watts must offer 5 V; above 15 W also
9 V; above 27 W also 15 V; and above 45 W also 20 V, at 3 A for 5, 9 and 15 V and at $x/20$ V for 20 V, which above
60 W needs a 5 A cable (USB PD Revision 3.0, Table 10-2, p. 529). 12 V is not one of these normative voltages, so a
source may leave it out.

## 3. What the DHO draws

Why it matters: the bench supply has to be set to a voltage that the scope's input is built for, and the forum
recollection that "20 V without PD works" has to be checked before it is tried.

**Rigol's figures.** The DHO900 data sheet gives the power supply interface as Type-C, the power voltage as DC 12 V,
4 A, and the power as 48 W at most (DHO900 data sheet DSA37101-1110, July 2023, "Power Supply", p. 21). The DHO800
quick guide gives DC 12 V, 3 A, with the adapter provided (DHO800 quick guide QGA36100-1110, May 2023, Section 5.2,
p. 14). The rear panel carries the USB Type-C power connector and a ground terminal (same guide, Figure 4.5, items 5
and 7, p. 12).

**What it requests over USB PD.** A forum user captured the negotiation between a DHO and Rigol's LiteON 65 W
adapter with a USB meter's PD listener (EEVblog, "Powerbanks tested with DHO800/900", Proxy64, msg5265987, 8 January
2024, the capture of the 65 W source, attachment 1974885). The adapter offered five fixed objects, 5 V 3 A,
9 V 3 A, 12 V 3 A, 15 V 3 A and 20 V 3.25 A, and the scope sent a Request with the data object 0x400320C8. By Table 6-18 of USB PD Revision 3.0 its
object position is bits 30 to 28, $\lfloor \texttt{0x400320C8}/2^{28} \rfloor \bmod 8 = 4$, the fourth object,
15 V; its operating current is bits 19 to 10,
$\big(\lfloor \texttt{0x400320C8}/2^{10} \rfloor \bmod 2^{10}\big) \times 10\ \text{mA} = 200 \times 10\ \text{mA} = 2.00$ A;
and its maximum operating current is bits 9 to 0, $\texttt{0xC8} \times 10\ \text{mA} = 2.00$ A. The meter itself
decoded the target as 15.00 V, 2.00 A, 30.00 W and read 15.02 V on the bus. Power-bank users report the same
voltage: 2.2 to 2.3 A at 15 V after start-up on a bank's own display (EEVblog, "Recommended USB C Power Bank for Rigol
DHO8XX/9XX Anyone?", SP3TA, msg6062315), and a steady 15 V from start to finished boot on another bank (DaneLaw,
msg5272560 in the power-bank thread). So on a PD source the DHO runs on 15 V.

**Running without PD.** The DHO does not need a contract to run. Early units shipped with a Rigol adapter, model
PA-1600-07, rated 12 V 4 A at its output, whose USB-C plug carried 12 V with no data lines and no negotiation
(EEVblog, "Rigol's New DHO800 Oscilloscope unbox & teardown", Azusa, msg4965181, 17 July 2023, photo of the label;
Fungus, quoted in msg5060053, with a photo of the plug; faveri97, msg5074417). Rigol replaced them with Lenovo or
LiteON PD adapters from about September 2023 (faveri97, msg5074417). A forum user ran a
DHO from a laboratory supply and found it working from 9 to 16.8 V, at the verge of shutting down at 8.5 V, drawing
about 36.5 W with the scope application running and 31.2 W with it closed (EEVblog, "Hacking the Rigol DHO800/900
scope", AndyBig, msg5248413, 29 December 2023). Neither post documents how CC was wired, so whether the scope needs a
pull-up on CC to start is not known.

**The input regulator and 20 V.** The step-down regulator on the DHO's VBUS is an MPS MPM3630, as a forum user
identified it (same thread, LEER333, msg5741225, 9 December 2024). Its data sheet gives a recommended supply range
of 4.5 to 18 V and an absolute maximum of 20 V on $V_\text{IN}$, and states that the device is not guaranteed to
function outside its operating conditions (MPS, MPM3630 data sheet Rev. 1.02, May 2020, "Absolute Maximum Ratings"
and "Recommended Operating Conditions", p. 3). The identification rests on that post: the teardown photographs at
the resolution that could be opened (EEVblog's teardown album, photo 53165527859, at 1024 pixels) show modules in
QFN packages between the USB-C connector and the rest of the board, but not their markings. The forum thread
in which a user asked about 20 V and 17.4 V batteries ends without anyone having run a DHO above about 16.8 V: one
reply expects 20 V to kill the scope (Fungus, msg5741307), another doubts that anyone has tested it above 16 V
(norbert.kiszka, msg5741573), and one user reports a four-cell lithium-ion pack, at most 16.8 V, without damage so
far (LEER333, msg5742261). No report of a DHO run at 20 V was found. The recollection that it works without PD is
right, but for 12 V and for up to 16.8 V, not for 20 V.

20 V would put the input module 2 V above its operating range and exactly at its absolute maximum, with nothing
left for overshoot. Plugging a live supply into the scope applies a voltage step $\Delta V$ to the inductance $L$
of the leads and cable in series with the capacitance $C$ at the scope's input. Without damping, the capacitor's
voltage follows

$$
v_C(t) = \Delta V\,\big(1 - \cos(t/\sqrt{LC})\big) , \tag{1}
$$

whose first peak is $2\,\Delta V$; resistance in the path and the losses of the capacitors lower it, by an amount
that depends on parts of the scope's input that are not documented. The early 12 V adapter was live when plugged in,
and the forum reports no damage from it, although the undamped bound of Eq. (1) would have been 24 V; the real input
is therefore damped well below that bound, by an amount that nobody has measured. On top of 20 V even a small
overshoot exceeds the absolute maximum, while at 15 V the margin to 20 V is a third of the step. The bench test
should therefore run at 15.0 V, the voltage that the scope requests from a PD source, or at 12 V, the voltage that
Rigol specifies, and should never apply the voltage as a step: plug in with the output off and the voltage set low,
switch the output on, then turn the voltage up to its value, since some bench supplies switch their output on with
a relay at the full set voltage.

## 4. The cable for a bench supply

Why it matters: the cable decides whether the test measures the bench supply or adds a new noise source, and
whether the scope starts at all.

**The chosen design.** A linear bench supply set to 15.0 V feeds a USB-C plug breakout through a short twisted pair:
the supply's positive output on the breakout's VBUS pins, its negative output on the ground pins (Figure 4). A
divider from VBUS presents a pull-up on CC that looks to the scope like a 3.0 A advertisement, through a switch, so
that the test can also show whether the scope starts without it. The divider replaces a pull-up resistor to a 5 V
rail by its Thevenin equivalent. With $R_1$ from VBUS to the CC tap and $R_2$ from the tap to ground,

$$
V_\text{th} = V_\text{BUS}\,\frac{R_2}{R_1 + R_2} ,\qquad R_\text{th} = \frac{R_1 R_2}{R_1 + R_2} , \tag{2}
$$

and with the scope's $R_d$ on the other side the CC pin sits at

$$
V_\text{CC} = V_\text{th}\,\frac{R_d}{R_\text{th} + R_d} . \tag{3}
$$

For the 3.0 A advertisement, $R_\text{th} = 10$ kΩ to $V_\text{th} = 5.0$ V (Table 4-24). At $V_\text{BUS} = 15.0$ V,
Eq. (2) gives $R_2/(R_1 + R_2) = 1/3$ and $R_1 R_2/(R_1 + R_2) = 10$ kΩ, so $R_1 = 30$ kΩ and $R_2 = 15$ kΩ, both in
the E24 series. Eq. (3) then gives $V_\text{CC} = 5.0\ \text{V} \times 5.1/(10 + 5.1) = 1.69$ V, inside the
1.31–2.04 V window for 3.0 A (Table 4-36). Without the scope the CC pin sits at 5.0 V, below the 5.5 V limit for a
pull-up (Section 4.11.1). The divider dissipates $(15\ \text{V})^{2}/45\ \text{kΩ} = 5$ mW. At 12 V the same
resistors give $V_\text{th} = 4.0$ V and $V_\text{CC} = 1.35$ V, still inside the window, but at 20 V they would give
6.7 V open-circuit, above the 5.5 V limit, one more reason to stay at 15 V.

| Wire or part | From | To | Value or note |
|---|---|---|---|
| Positive lead | Bench supply, positive | Breakout VBUS pins (A4, A9, B4, B9, bussed) | twisted with the negative lead, as short as practical |
| Negative lead | Bench supply, negative | Breakout ground pins (A1, A12, B1, B12, bussed) | supply output floating for the first test |
| $R_1$ | Breakout VBUS | CC tap | 30 kΩ |
| $R_2$ | CC tap | Breakout ground | 15 kΩ |
| Switch S1 | CC tap | Breakout CC pin (A5 of the plug) | closed: pull-up present; open: CC left floating |
| D+, D−, SBU, VCONN | – | – | not connected |

The supply's settings follow from Section 3:

- 15.0 V measured at the breakout under load, or with remote sense at the breakout.
- A current limit of 3.5 A: AndyBig's 36.5 W at 15 V is $36.5/15 = 2.43$ A, and the start-up draws less (about
  1.3 A before the relays switch, SP3TA, msg6062315).
- Over-voltage protection at 16 V, if the supply has it.
- Polarity and the 5.0 V open-circuit CC voltage checked with a meter at 15.0 V before the plug goes in; then the
  voltage set low, the plug inserted with the output off, the output switched on and the voltage turned up to
  15.0 V (Section 3, Eq. 1).

![Figure 4](figures/flow/pw_cable_chosen.png)

*Figure 4. The chosen cable (Section 4): a linear bench supply at the voltage the scope requests, a short twisted
pair, a USB-C plug breakout on VBUS and ground, and a divider from VBUS that pulls CC up like a 3.0 A advertisement
(Eqs. 2 and 3), with a switch that leaves CC floating for the second variant. Script:
`scripts_archive/flow_power_test.py`.*

**Two rejected designs.** A bench supply at 20 V on the same cable is rejected for the reasons of Section 3
(Figure 5). A USB PD source module powered from the bench supply would let the scope negotiate as usual, but it puts
a switching converter back between the supply and the scope, which is what the test is meant to remove (Figure 6). A
USB PD trigger board does not apply: it asks a PD source for a voltage and delivers it to a load without PD, the
opposite direction.

![Figure 5](figures/flow/pw_cable_20v.png)

*Figure 5. A bench supply at 20 V, rejected (Section 4): the input step-down modules would run 2 V above their
recommended range and at their absolute maximum (MPM3630 data sheet, p. 3), with no margin for ringing at plug-in.
Script: `scripts_archive/flow_power_test.py`.*

![Figure 6](figures/flow/pw_cable_pd_module.png)

*Figure 6. A USB PD source module between the bench supply and the scope, rejected for these tests (Section 4): the
scope would negotiate as usual, but the module's switching converter would add its own ripple. Script:
`scripts_archive/flow_power_test.py`.*

## 5. The tests

Why it matters: the comparison of Section 1 shows that the supply arrangement can change the noise by 20 dB on the
sensitive ranges; the tests below find out whether it acts through ripple on VBUS or through the ground path, and
how much the adapter itself contributes.

**Common settings.** Every record repeats the settings of the existing ones: CH1 alone, 1.25 GSa/s, 50 Mpts,
bandwidth limit off, the same terminator on the CH1 BNC, which the log records (a 50 Ω feed-through or a shorting
cap). The ranges are 1 and 50 mV/div (the most sensitive input path), 100 mV/div (the path with the largest hump in
dBFS) and 1 V/div, with 5 V/div where time allows. Nothing else is connected to the scope during a record: no USB to
a computer, no HDMI, no LAN, since each of them can tie the scope's ground to something else; the log records it if
one has to stay. The log also records whether the adapter's mains plug has two or three pins, which decides whether
the adapter ties the scope's ground to protective earth, and that the power bank's model is the one used before.
File names can carry the supply and the earth link, for example `RigolDS1mVLS0.bin` for the bench supply and
`RigolDS1mVPBE0.bin` for the power bank with the earth link.

**The test bench.** One bench serves the first four tests (Figure 7):

- *T0, the adapter again.* The four ranges with the USB-PD adapter, twice, at the start and the end of the session.
  The two records give the run-to-run spread, against which every later difference is judged.
- *T1, the bench supply, floating.* The chosen cable with S1 closed, the supply's output not tied to its earth
  terminal. Against T0, a lower density on 1 and 50 mV/div below a few kilohertz means that the adapter adds noise
  there; the same density means that it does not. The hump on 100 mV/div and 1 V/div is expected to stay.
  Then S1 opened: if the scope starts, the records repeat on one range, to see whether CC changes anything.
- *T2, the bench supply with the earth link.* The scope's rear ground terminal tied to the bench's protective earth.
  A change against T1 shows how much the ground path matters with a clean supply.
- *T3, the power bank, without and with the earth link.* The existing excess should reappear without the link. If
  it disappears with the link, it travels through the ground and common-mode path; if it stays, ripple on VBUS is
  the suspect, and T4 and T5 size it.
- *CH2 for the channel question.* With the bench supply, 100 mV/div and 1 V/div are also recorded on CH2 alone, to
  test the forum report that CH2 is quieter at low frequencies than CH1.

![Figure 7](figures/flow/pw_bench.png)

*Figure 7. The test bench for T0 to T3 (Section 5): the adapter, the power bank or the bench supply on its cable,
the DHO914S with CH1 terminated and the same record settings, and the rear ground terminal linked to the bench's
protective earth or not; each record goes to the same analysis. Script: `scripts_archive/flow_power_test.py`.*

**T4, the ripple each supply delivers.** A pass-through breakout, a USB-C receptacle wired pin for pin to a plug with
CC passed through and a test point on VBUS, sits between each supply and the scope, so that the adapter and the power
bank still negotiate. CH2, AC coupled, takes VBUS at the test point against the scope's ground at the breakout, on
its most sensitive ranges, while CH1 records as before (Figure 8). This gives each supply's ripple density
$S_\text{BUS}(f)$ at the scope's input under the scope's own load.

**T5, the scope's response to a known ripple.** The scope's built-in generator drives a sine through a coupling
capacitor into VBUS at the breakout, stepped over 1, 3, 10, 30 and 100 kHz, with the bench supply behind a series
inductor (about 100 µH, rated for 3 A) so that the generator can move VBUS at all. CH2 measures the ripple at the
test point and CH1, terminated, the tone that reaches the input. Their ratio is the coupling coefficient

$$
k(f) = \frac{V_\text{CH1}(f)}{V_\text{BUS}(f)} , \tag{4}
$$

in volts at the input per volt on VBUS, from the two tones' amplitudes on 1 mV/div and 50 mV/div. The ripple of each
supply from T4 then predicts its contribution to the input density,

$$
S_\text{pred}^{1/2}(f) = |k(f)|\,S_\text{BUS}^{1/2}(f) . \tag{5}
$$

If Eq. (5) accounts for the power bank's excess of Section 1, about 0.3 µV/√Hz at 3 to 10 kHz, the bank acts through
its ripple; if it falls far short, the ground path does. The coupling capacitor must be rated above 15 V with its
positive side on VBUS, for example 1000 µF at 35 V, whose reactance is 0.16 Ω at 1 kHz. Because the injected tone
adds to VBUS, its amplitude should stay below a few hundred millivolts, far from the 18 V limit of the input module.

![Figure 8](figures/flow/pw_ripple_injection.png)

*Figure 8. Ripple measurement and injection, T4 and T5 (Section 5): a pass-through breakout with CC passed through
and a test point on VBUS, CH2 AC coupled at the test point, CH1 terminated, and for T5 the built-in generator driving
a known ripple into VBUS through a coupling network; the ratio of the two tones is the coupling coefficient of
Eq. (4). Script: `scripts_archive/flow_power_test.py`.*

**T6, a filter on VBUS (optional).** An LC low-pass on VBUS between the power bank and the scope, with CC and ground
passed through, removes the ripple and leaves the ground path (Figure 9). It confirms T3 and T5 from the other side,
but it needs care: the source steps VBUS from 5 V to 15 V during the negotiation, and an undamped LC rings on that
step as Eq. (1) describes, up to $5\ \text{V} + 2 \times 10\ \text{V} = 25$ V at its first peak, above the input
module's absolute maximum. The filter therefore needs a damping network and should be tried on a
dummy load through a full negotiation before it goes in front of the scope.

![Figure 9](figures/flow/pw_filter.png)

*Figure 9. An LC filter on VBUS between the power bank and the scope, optional (Section 5): it removes ripple on VBUS
and leaves the common-mode paths, and it has to be damped for the negotiation's voltage step. Script:
`scripts_archive/flow_power_test.py`.*

**What decides.** Two comparisons carry the result (Figure 10). The bench supply against the adapter decides whether
the adapter adds noise on the sensitive ranges. The power bank with and without the earth link decides whether its
excess travels through the ground path; if it does not, T5 sizes the ripple coupling. Each record goes through the
same analysis as the existing ones: the density per full scale at 3, 10, 30 and 100 kHz, the band power from 1.8 to
100 kHz and from 0.1 to 10 MHz in decibels against T0, and the trapezoid's line widths at rises of 1 and 4.68 µs. A
difference counts when it exceeds the spread of the two T0 records.

![Figure 10](figures/flow/pw_decisions.png)

*Figure 10. What each comparison decides (Section 5): the bench supply against the adapter on the sensitive ranges,
and the power bank with the earth link on and off, followed by the injection test of Eqs. (4) and (5) if the link
changes nothing. Script: `scripts_archive/flow_power_test.py`.*

## Appendix 1. Open points

- Whether the scope starts with CC floating (switch S1 open) on a bench supply; neither of the two no-PD reports
  documents its CC wiring.
- The markings of the modules beside the USB-C connector, which would confirm the MPM3630 on the board; a higher
  resolution photograph or a look at the user's own board would settle it.
- Whether the user's adapter has a two-pin or a three-pin mains plug, and the power bank's model.
- What the alternative supply is (its kind and model), which the records' names do not say.
- The input termination of the existing records.
