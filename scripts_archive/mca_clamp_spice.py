"""ngspice simulation of the passive prefilter's clamp (Section 12 of MCA_implementation_plan.md) with the vendors'
models: Nexperia's SPICE models of the BAV99 (extracted week 22/2020), the BAV199 and the MMBT3904 (week 11/2024),
web-archive copies filed in sources/spice_models/. The BAV199 file ends with a stray .ENDS, which the copy used here
leaves out; the BAV99's junction potential, VJ = 0.0001 V, is set to 0.7 V in the copy used here, since ngspice's
temperature adjustment turns the vendor's value negative above 27 C (it enters the capacitance only). Seven clamps:
none; one BAV99 per polarity; two BAV99 in series per polarity; two MMBT3904 with base tied to collector, one per
polarity; one BAV199 per polarity; and a single BAV99 diode or a single BAV199 diode for the reset's polarity only.
The FAST SDD's steps are positive and its resets drive the node negative, so the single diode has its anode on ground
and its cathode on the node: a reset turns it on, and every pulse and the tails bias it in reverse. Copies of the
models without junction capacitance (BAV99NC, BAV199NC, MMBT3904NC) separate the error that conduction causes from
the error that capacitance causes.

Runs, at 25 and 55 C:
- the clamp alone: its current against voltage (DC sweep), compared with R2's current at 0.15 and 0.33 V, and its
  capacitance at 0 V and at +-0.33 V (AC at 1 MHz), and against voltage from -0.35 to +0.35 V (cv.tsv in each
  clamp's folder, for mca_clamp_figure.py);
- reset recovery: the FAST SDD's staircase as a ramp of 21.24 kV/s (10^5 X-rays of 5.9 keV a second, 2.05 V in
  0.965 ms) for 60 us, then a reset of 2.05 V falling in 50 ns or 500 ns, then the ramp again; the node's lowest
  voltage, the clamp's peak current, and the time from the reset until the node stays within 18 mV and 1 mV of its
  level 140 us after the reset;
- heights: steps of 1 mV, 21.24 mV (5.9 keV) and 144 mV (40 keV) at the source, alone or on the ramp of 10^6
  X-rays of 5.9 keV a second; the node interpolated to 156.25 MSa/s, the pole-zero coefficient fitted to the 1 mV
  step's decay and the gain set by its height, both without the ramp at the same temperature, then a trapezoid of
  1 us rise and 0.25 us flat top; the relative errors of the larger heights.
The network: 100 ohm source, 100 pF of cable, R1 1.0 kohm, C1 330 pF, R2 9.09 kohm, the scope's 1 Mohm || 15 pF and
2 pF of the adapter's own. The scope's own overload behaviour is not modelled.
Checks print value, reference, error and tolerance; the height errors also go to heights.tsv in the run folder. The
runs take about a minute.

Usage: python mca_clamp_spice.py [run folder]   (default: the notes folder's runs/mca_clamp)
"""
import math
import re
import sys
from pathlib import Path

import numpy as np

from mca_model import trapezoid
from mca_passive_prefilter import network, pz_mismatch_ev
from ngspice_shared import NgSpice

NOTES = Path(__file__).resolve().parent.parent
MODELS = NOTES / "sources" / "spice_models"
F_S = 156.25e6
R2, RIN = 9.09e3, 1e6
R2P = R2 * RIN / (R2 + RIN)
SLOPE_1E5, SLOPE_1E6 = 1e5 * 21.24e-3, 1e6 * 21.24e-3          # V/s at the source
RESULTS = []

CLAMPS = {
    "none": "",
    "one BAV99 per polarity": "Xa n 0 BAV99\nXb 0 n BAV99\n",
    "two BAV99 in series per polarity": "Xa1 n m1 BAV99\nXa2 m1 0 BAV99\nXb1 0 m2 BAV99\nXb2 m2 n BAV99\n",
    "two MMBT3904, base tied to collector": "Xq1 n n 0 MMBT3904\nXq2 0 0 n MMBT3904\n",
    "one BAV199 per polarity": "Da n 0 BAV199\nDb 0 n BAV199\n",
    # one diode for the reset's polarity only: anode on ground, cathode on the node (the FAST SDD's resets are negative)
    "one BAV99 diode, reset polarity only": "Xb 0 n BAV99\n",
    "one BAV199 diode, reset polarity only": "Db 0 n BAV199\n",
    # the wider search: the fastest diode of the BAV199's class, and a JFET-gate picoampere diode
    "one BAS716 per polarity": "Da n 0 BAS716\nDb 0 n BAS716\n",
    "one SSTPAD10 per polarity": "Da n 0 SSTPAD10\nDb 0 n SSTPAD10\n",
    # and small RF transistors' base-emitter junctions
    "two BFU520A, base tied to collector": "Xq1 n n 0 BFU520A\nXq2 0 0 n BFU520A\n",
    "two BFR181, base tied to collector": "Xq1 n n 0 BFR181\nXq2 0 0 n BFR181\n",
    "one BAV99 per polarity, capacitance removed": "Xa n 0 BAV99NC\nXb 0 n BAV99NC\n",
    "two BAV99 in series, capacitance removed": "Xa1 n m1 BAV99NC\nXa2 m1 0 BAV99NC\nXb1 0 m2 BAV99NC\n"
                                                "Xb2 m2 n BAV99NC\n",
    "two MMBT3904, capacitance removed": "Xq1 n n 0 MMBT3904NC\nXq2 0 0 n MMBT3904NC\n",
    "one BAV199 per polarity, capacitance removed": "Da n 0 BAV199NC\nDb 0 n BAV199NC\n",
    "one BAV99 diode, reset polarity, capacitance removed": "Xb 0 n BAV99NC\n",
    "one BAV199 diode, reset polarity, capacitance removed": "Db 0 n BAV199NC\n",
    "one SSTPAD10 per polarity, capacitance removed": "Da n 0 SSTPAD10NC\nDb 0 n SSTPAD10NC\n",
}
VARIANT = "capacitance removed"
NETWORK = ("Rout src a 100\nCcab a 0 100p\nR1 a b 1k\nC1 b n 330p\nR2 n 0 {r2}\nRin n 0 1meg\nCin n 0 15p\n"
           "Cst n 0 2p\n")
OPTIONS = ".options reltol=1e-6 abstol=1e-14 vntol=1e-9 chgtol=1e-17\n"
WR = "set wr_singlescale\nset wr_vecnames\nset numdgt=12\nunset appendwrite\n"   # the shared library keeps settings


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"{name:86s} value {value:11.5g}  reference {reference:11.5g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if ok else 'FAIL'}")


def models(run):
    """Include lines for the vendor models, the BAV199 card without its stray .ENDS, and copies of the BAV99 and
    MMBT3904 models with their junction capacitances set to zero (BAV99NC, MMBT3904NC), which separate the error
    that conduction causes from the error that capacitance causes."""
    bav199 = (MODELS / "nexperia_BAV199.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
    bav199 = "\n".join(ln for ln in bav199.split("\n") if ln.strip().upper() != ".ENDS")
    (run / "nexperia_BAV199_card.txt").write_text(bav199, encoding="utf-8")
    assert bav199.count("+ CJO=1.9002E-12") == 1 and bav199.count(".MODEL BAV199 D") == 1
    bav199nc = bav199.replace(".MODEL BAV199 D", ".MODEL BAV199NC D").replace("+ CJO=1.9002E-12", "+ CJO=0")
    (run / "nexperia_BAV199_nocap.txt").write_text(bav199nc, encoding="utf-8")
    # The BAS716, the fastest member of the BAV199's class (TT 0.866 us); its file also ends with a stray .ENDS.
    bas716 = (MODELS / "nexperia_BAS716.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
    bas716 = "\n".join(ln for ln in bas716.split("\n") if ln.strip().upper() != ".ENDS")
    assert bas716.count(".MODEL BAS716 D") == 1 and bas716.count("+ TT = 8.656E-7") == 1
    (run / "nexperia_BAS716_card.txt").write_text(bas716, encoding="utf-8")
    # Linear Systems publishes the SSTPAD10 model only as a PDF (sources/spice_models/linearsystems_SSTPAD10_spice.pdf,
    # "Created: March 2026 | Temp: 70F (21.11C)"), typed here with its CJ0 as CJO and its T_MEAS as ngspice's TNOM; a
    # copy without junction capacitance separates conduction from capacitance.
    pad = (".MODEL SSTPAD10 D (IS=5.878f N=1.113 RS=18.11 VJ=0.977 BV=64.42 IBV=1u ISR=0.4p NR=2.0 CJO=1.34p "
           "M=0.33 TT=10n EG=1.125 XTI=3 TNOM=21.11)\n")
    pad_nc = pad.replace("SSTPAD10 D", "SSTPAD10NC D").replace("CJO=1.34p", "CJO=0")
    assert pad_nc.count("CJO=0") == 1
    (run / "linearsystems_SSTPAD10_card.txt").write_text(pad + pad_nc, encoding="utf-8")
    # Small RF transistors with base tied to collector: NXP's BFU520A (SOT23; die BFU520D in its package network,
    # pins collector, base, emitter; the file's IMAX is PSpice's and ngspice has no such parameter) and Infineon's
    # BFR181 (v3.0, August 2013, pins collector, base, emitter), whose file comments out ".OPTION TNOM=25": its
    # extraction temperature, set here on the model.
    # Both package networks carry bond-wire and lead inductances of 0.6-1.3 nH, which ring with their femtofarads at
    # gigahertz and stall ngspice's timestep at the 1 ns steps and the 50 ns resets; below 100 MHz a nanohenry is
    # 0.6 ohm, so the copies used here replace each inductor by a 0 V source, the short that SPICE makes of it at DC,
    # and keep every capacitance (a 1 mohm resistor instead upset the DC sweeps' convergence).
    def no_inductors(text, n_expected):
        out, n = re.subn(r"^L(\S+)[ \t]+(\S+)[ \t]+(\S+)[ \t]+\S+[ \t]*$", r"VL\1 \2 \3 0", text, flags=re.M)
        assert n == n_expected, n
        return out
    bfu = (MODELS / "nxp_BFU520A_SPICE_GP.PRM").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert bfu.count("+IMAX\t\t2.00\n") == 1 and ".SUBCKT BFU520A 1 2 3" in bfu
    (run / "nxp_BFU520A_card.txt").write_text(no_inductors(bfu.replace("+IMAX\t\t2.00\n", ""), 6), encoding="utf-8")
    bfr = (MODELS / "infineon_BFR181_spice_v2.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert bfr.count("+\tAF\t=\t1)") == 1 and ".SUBCKT BFR181 11 22 33" in bfr
    (run / "infineon_BFR181_card.txt").write_text(
        no_inductors(bfr.replace("+\tAF\t=\t1)", "+\tAF\t=\t1\n+\tTNOM\t=\t25)"), 5), encoding="utf-8")
    bav99 = (MODELS / "nexperia_BAV99.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
    # The vendor's junction potential VJ = 0.0001 V turns negative in ngspice's temperature adjustment above the
    # model's 27 C, and no operating point is found at 55 C. VJ enters only the depletion capacitance; 0.7 V with the
    # vendor's M = 0.02 keeps the reverse capacitance nearly flat, as the onsemi BAV99L data sheet's Figure 3 shows.
    assert bav99.count("+ VJ = 0.0001") == 1
    bav99 = bav99.replace("+ VJ = 0.0001", "+ VJ = 0.7")
    (run / "nexperia_BAV99_vj.txt").write_text(bav99, encoding="utf-8")
    nc = (bav99.replace(".SUBCKT BAV99 ", ".SUBCKT BAV99NC ").replace("DIODE1", "DIODE1NC")
          .replace("DIODE2", "DIODE2NC").replace("+ CJO = 6E-013", "+ CJO = 0"))
    assert nc.count("CJO = 0") == 1 and ".SUBCKT BAV99NC" in nc
    (run / "nexperia_BAV99_nocap.txt").write_text(nc, encoding="utf-8")
    q = (MODELS / "nexperia_MMBT3904.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
    qn = (q.replace(".SUBCKT MMBT3904 ", ".SUBCKT MMBT3904NC ").replace("MAIN", "MAINNC")
          .replace(".MODEL DIODE D", ".MODEL DIODENC D").replace("D1 2 1 DIODE", "D1 2 1 DIODENC")
          .replace("+ CJE = 6.407E-12", "+ CJE = 0").replace("+ CJC = 2.51E-12", "+ CJC = 0"))
    assert qn.count("CJE = 0") == 1 and qn.count("CJC = 0") == 1 and "DIODENC" in qn
    (run / "nexperia_MMBT3904_nocap.txt").write_text(qn, encoding="utf-8")
    return "".join(f'.include "{p.as_posix()}"\n' for p in (
        run / "nexperia_BAV99_vj.txt", MODELS / "nexperia_MMBT3904.txt", run / "nexperia_BAV199_card.txt",
        run / "nexperia_BAV99_nocap.txt", run / "nexperia_MMBT3904_nocap.txt", run / "nexperia_BAV199_nocap.txt",
        run / "nexperia_BAS716_card.txt", run / "linearsystems_SSTPAD10_card.txt", run / "nxp_BFU520A_card.txt",
        run / "infineon_BFR181_card.txt"))


def run_deck(ng, folder, body, out_name, deck_name="deck.cir"):
    folder.mkdir(parents=True, exist_ok=True)
    deck = folder / deck_name
    out = folder / out_name
    if out.exists():
        out.unlink()          # appended output (set appendwrite) must start empty
    deck.write_text(body, encoding="utf-8")
    log = ng.run_deck(deck)
    log_path = folder / deck_name.replace("deck", "log").replace(".cir", ".txt")
    log_path.write_text(log, encoding="utf-8")
    if not out.exists():
        raise SystemExit(f"{folder.name}: no output; see {log_path}")
    return out


def clamp_alone(ng, run, inc, name, lines, temp):
    """DC current and capacitance of the clamp between n and ground."""
    span = 1.6 if "series" in name else 1.0          # enough for 1 mA; wider sweeps fail to converge at 55 C
    body = (f"* clamp alone: {name}, {temp} C\n{inc}{OPTIONS}.temp {temp}\nVn s 0 DC 0 AC 1\nRsw s n 2\n{lines}"
            f".control\n{WR}dc Vn 0 {span} 0.005\nwrdata iv.txt v(n) i(Vn)\n"
            f"dc Vn 0 {-span} -0.005\nwrdata ivneg.txt v(n) i(Vn)\n"
            f"alter Vn dc=0\nac lin 1 1meg 1meg\nwrdata c0.txt imag(-i(Vn))\n"
            f"alter Vn dc=0.33\nac lin 1 1meg 1meg\nwrdata cp.txt imag(-i(Vn))\n"
            f"alter Vn dc=-0.33\nac lin 1 1meg 1meg\nwrdata cm.txt imag(-i(Vn))\n.endc\n.end\n")
    folder = run / f"alone_{slug(name)}_{temp}C"
    iv = np.loadtxt(run_deck(ng, folder, body, "iv.txt"), skiprows=1)
    # ngspice's i(Vn) flows into the source's + node, so -i(Vn) = -j w C V: the capacitance is minus its imaginary part
    # (the 2 ohm series resistor changes it by less than 1e-7 at 1 MHz)
    caps = [abs(np.atleast_2d(np.loadtxt(folder / f, skiprows=1))[0, 1]) / (2 * math.pi * 1e6) for f in
            ("c0.txt", "cp.txt", "cm.txt")]
    neg = np.loadtxt(folder / "ivneg.txt", skiprows=1)[::-1]
    iv = np.vstack([neg[:-1], iv])          # both sweeps start at 0 V, where the operating point is easy
    return iv[:, 1], -iv[:, 2], caps        # wrdata reads "v(n) -i(Vn)" as a difference, so negate here


def clamp_cv(ng, run, inc, name, lines, temp):
    """The clamp's capacitance against its DC voltage, -0.35 to +0.35 V in steps of 10 mV, from an AC analysis at
    1 MHz at each point; written to cv.tsv in the clamp's folder (volts, picofarads) for mca_clamp_figure.py."""
    volts = np.round(np.arange(-0.35, 0.3501, 0.01), 3)
    steps = "".join(f"alter Vn dc={x}\nac lin 1 1meg 1meg\nwrdata cv.txt imag(-i(Vn))\n" for x in volts)
    body = (f"* clamp capacitance against voltage: {name}, {temp} C\n{inc}{OPTIONS}.temp {temp}\nVn s 0 DC 0 AC 1\n"
            f"Rsw s n 2\n{lines}.control\n{WR}set appendwrite\n{steps}unset appendwrite\n.endc\n.end\n")
    folder = run / f"alone_{slug(name)}_{temp}C"
    out = run_deck(ng, folder, body, "cv.txt", deck_name="deck_cv.cir")
    rows = []
    for ln in out.read_text(encoding="utf-8").splitlines():
        parts = ln.split()
        try:
            rows.append([float(p) for p in parts])
        except ValueError:
            continue          # the header that each appended write repeats
    caps = np.abs(np.array(rows)[:, 1]) / (2 * math.pi * 1e6)
    assert len(caps) == len(volts), (name, temp, len(caps))
    (folder / "cv.tsv").write_text("volts\tpF\n" + "".join(f"{v:.3f}\t{c * 1e12:.5f}\n" for v, c in
                                                             zip(volts, caps)), encoding="utf-8")
    return volts, caps


def slug(name):
    return "".join(c if c.isalnum() else "_" for c in name)[:40]


def reset_run(ng, run, inc, name, lines, t_fall, temp=25):
    t_reset = 60e-6
    v_top = 2.05
    v0 = v_top - SLOPE_1E5 * t_reset
    t_end = t_reset + 160e-6
    after = SLOPE_1E5 * (t_end - t_reset - t_fall)
    src = (f"Vs src 0 PWL(0 {v0:.6f} {t_reset:.9e} {v_top} {t_reset + t_fall:.9e} 0 "
           f"{t_end:.9e} {after:.6f})\n")
    body = (f"* reset recovery: {name}, fall {t_fall * 1e9:.0f} ns, {temp} C\n{inc}{OPTIONS}.temp {temp}\n{src}"
            f"{NETWORK.format(r2=R2)}{lines}.control\n{WR}tran 1n {t_end:.9e} 0 2n\n"
            f"wrdata out.txt v(n) v(src) v(a)\n.endc\n.end\n")
    d = np.loadtxt(run_deck(ng, run / f"reset_{slug(name)}_{t_fall * 1e9:.0f}ns_{temp}C", body, "out.txt"),
                   skiprows=1)
    t, v, i_src = d[:, 0], d[:, 1], (d[:, 2] - d[:, 3]) / 100.0
    k = t >= t_reset
    t_after, v_after = t[k] - t_reset, v[k]
    v_end = np.interp(140e-6, t_after, v_after)
    res = {}
    for tol in (0.018, 0.001):
        out = np.nonzero(np.abs(v_after - v_end) > tol)[0]
        res[tol] = t_after[out[-1] + 1] if len(out) and out[-1] + 1 < len(t_after) else 0.0
    return dict(v_min=v_after.min(), i_peak=np.abs(i_src[k]).max(), t18=res[0.018], t1=res[0.001], v_end=v_end)


def heights_run(ng, run, inc, name, lines, temp, slope):
    """Steps of 1 mV, 21.24 mV and 144 mV on three copies of the network, and a fourth copy with the ramp alone,
    whose response is subtracted sample by sample: exact for the linear part, and what a baseline restorer removes.
    Both step times, 10.24 and 40 us, fall on a sample of the 156.25 MSa/s grid, so that the trapezoid's flat-top
    sample has the same phase to the step in the calibration and in the measurement: the node's fast pole has not
    quite settled 0.12 us into the flat top, and half a sample of difference read as about 2 ppm with no clamp and
    more with a slower fast pole."""
    t_step = 40e-6 if slope else 10.24e-6
    t_end = t_step + 30e-6
    sub = (".subckt NET src n\n" + NETWORK.format(r2=R2) + lines + ".ends NET\n")
    srcs = ""
    for j, h in enumerate((1e-3, 21.24e-3, 144e-3, 0.0)):
        srcs += (f"V{j} s{j} 0 PWL(0 0 {t_step:.9e} {slope * t_step:.9e} {t_step + 1e-9:.9e} "
                 f"{slope * t_step + h:.9e} {t_end:.9e} {slope * t_end + h:.9e})\n"
                 f"X{j} s{j} n{j} NET\n")
    body = (f"* heights: {name}, {temp} C, ramp {slope:.0f} V/s\n{inc}{OPTIONS}.temp {temp}\n{sub}{srcs}"
            f".control\n{WR}tran 1n {t_end:.9e} 0 2n\nwrdata out.txt v(n0) v(n1) v(n2) v(n3)\n.endc\n.end\n")
    d = np.loadtxt(run_deck(ng, run / f"heights_{slug(name)}_{temp}C_{'ramp' if slope else 'flat'}", body,
                            "out.txt"), skiprows=1)
    t = d[:, 0]
    grid = np.arange(int(round((t_step - 8e-6) * F_S)), int(round(t_end * F_S))) / F_S
    base = np.interp(grid, t, d[:, 4])
    return t_step, grid, [np.interp(grid, t, d[:, j]) - base for j in (1, 2, 3)]


def fit_tau(grid, v, t_step):
    k = (grid > t_step + 2e-6) & (grid < t_step + 15e-6)
    p = np.polyfit(grid[k] - t_step, np.log(np.abs(v[k])), 1)
    return -1.0 / p[0]


def trap_height(grid, v, t_step, tau):
    kk, mm = int(round(1e-6 * F_S)), int(round(0.25e-6 * F_S))
    tr = trapezoid(v, kk, mm, b=math.exp(-1.0 / (tau * F_S)))
    i0 = int(np.searchsorted(grid, t_step))
    return tr[i0 + kk + mm // 2] - tr[i0 - 2]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else NOTES / "runs" / "mca_clamp"
    run.mkdir(parents=True, exist_ok=True)
    ng = NgSpice()
    print(next((ln.replace("stdout ", "").strip(" *") for ln in ng.version().splitlines() if "ngspice-" in ln),
               "ngspice"))
    inc = models(run)

    print("\nThe clamps alone (vendor models): conduction against R2's current at the same voltage on the pulses' side,"
          " the voltage at which each side carries 1 mA, capacitance, and the network's poles with that capacitance at"
          " 0 V (mca_passive_prefilter.network, FAST SDD default)")
    n = network(1.0e3, R2, 330e-12, c_clamp=0.0)
    print(f"  {'none':54s}       network: slow pole {n['tau_slow'] * 1e6:.3f} us, fast pole "
          f"{n['tau_fast'] * 1e9:.1f} ns, 10-90 % {2.197 * n['tau_fast'] * 1e9:.0f} ns")
    for name, lines in CLAMPS.items():
        if not lines:
            continue
        for temp in (25, 55):
            v, i, caps = clamp_alone(ng, run, inc, name, lines, temp)
            g = [np.interp(x, v, i) / (x / R2P) for x in (0.15, 0.33)]
            ends = []
            for side in (1, -1):          # each side's voltage at 1 mA, where the clamp reaches it within the sweep
                k = side * v > 0
                o = np.argsort(np.abs(v[k]))
                ii, vv = side * i[k][o], v[k][o]
                ends.append(f"{np.interp(1e-3, ii, vv):+.3f} V" if ii.max() >= 1e-3 else "not reached")
            n = network(1.0e3, R2, 330e-12, c_clamp=caps[0])
            print(f"  {name:54s} {temp} C: conduction {100 * g[0]:.2g} % at +0.15 V, {100 * g[1]:.2g} % at +0.33 V; "
                  f"1 mA at {ends[0]} and {ends[1]}; capacitance {caps[0] * 1e12:5.3f} pF at 0 V, "
                  f"{caps[1] * 1e12:5.3f} pF at +0.33 V, {caps[2] * 1e12:5.3f} pF at -0.33 V; network: slow pole "
                  f"{n['tau_slow'] * 1e6:.3f} us, fast pole {n['tau_fast'] * 1e9:.1f} ns, 10-90 % "
                  f"{2.197 * n['tau_fast'] * 1e9:.0f} ns")
            if name == "one BAV99 per polarity" and temp == 25:
                i_05 = np.interp(0.50, v, i)
                check("one BAV99's model: current at 0.50 V (mA), the onsemi BAV99L curve's 0.1 mA (Figure 1)",
                      i_05 * 1e3, 0.1, 0.05)
            if name == "one BAV199 diode, reset polarity only" and temp == 25:
                check("one BAV199 diode: capacitance at 0 V (pF), the model's CJO", caps[0] * 1e12, 1.9002, 0.005)
                check("one BAV199 diode: capacitance at +0.33 V, in reverse (pF), CJO / (1 + 0.33 V / VJ)^M",
                      caps[1] * 1e12, 1.9002 / (1 + 0.33 / 1.2722) ** 0.35193, 0.005)
            if VARIANT not in name:
                volts, cv = clamp_cv(ng, run, inc, name, lines, temp)
                if name == "one BAV199 per polarity" and temp == 25:
                    check("one BAV199 per polarity: swept capacitance at +0.33 V (pF), the single AC point's",
                          np.interp(0.33, volts, cv) * 1e12, caps[1] * 1e12, 0.002)

    print("\nReset recovery at 25 C (10^5 X-rays of 5.9 keV a second, reset of 2.05 V):")
    for name, lines in CLAMPS.items():
        if VARIANT in name:
            continue
        for t_fall in (50e-9, 500e-9):
            r = reset_run(ng, run, inc, name, lines, t_fall)
            print(f"  {name:54s} fall {t_fall * 1e9:4.0f} ns: node down to {r['v_min']:+.3f} V, source current "
                  f"{r['i_peak'] * 1e3:5.2f} mA peak; within 18 mV after {r['t18'] * 1e6:5.1f} us, within 1 mV after "
                  f"{r['t1'] * 1e6:5.1f} us (level {r['v_end'] * 1e3:5.2f} mV)")
            if name == "none" and t_fall == 50e-9:
                tau_s = 3.484e-6
                check("no clamp: time to 18 mV (us), tau_s ln(1.83 V / 18 mV) for the unclamped node",
                      r["t18"] * 1e6, tau_s * math.log(2.05 * 0.891 / 0.018) * 1e6, 1.0)

    print("\nHeight errors, calibrated at 1 mV without tails at the same temperature (ppm, and eV at that energy):")
    table = ["clamp\ttemp_C\ttau_us\tgain\tppm_5.9keV_alone\tppm_40keV_alone\tppm_5.9keV_tails\tppm_40keV_tails"]
    errs = {}
    for name, lines in CLAMPS.items():
        for temp in (25, 55):
            t_step, grid, vs = heights_run(ng, run, inc, name, lines, temp, 0.0)
            tau = fit_tau(grid, vs[0], t_step)
            g1 = trap_height(grid, vs[0], t_step, tau) / 1e-3
            row, rels = [f"tau {tau * 1e6:.4f} us, gain {g1:.4f}"], []
            for slope, lab in ((0.0, "alone"), (SLOPE_1E6, "on 10^6/s tails")):
                if slope:
                    t_step, grid, vs = heights_run(ng, run, inc, name, lines, temp, slope)
                for j, (h, e_kev) in enumerate(((21.24e-3, 5.9), (144e-3, 40.0)), start=1):
                    rel = trap_height(grid, vs[j], t_step, tau) / (g1 * h) - 1
                    rels.append(rel)
                    row.append(f"{e_kev:4.1f} keV {lab}: {rel * 1e6:+8.1f} ppm ({rel * e_kev * 1e3:+7.2f} eV)")
            print(f"  {name:54s} {temp} C: " + "; ".join(row))
            table.append("\t".join([name, str(temp), f"{tau * 1e6:.5f}", f"{g1:.5f}"] +
                                   [f"{r * 1e6:.2f}" for r in rels]))
            errs[(name, temp)] = rels
            if name == "none" and temp == 25:
                check("no clamp: fitted slow pole (us), the two-pole network's with 17 pF at the node (3.473 us)",
                      tau * 1e6, 3.473, 0.005)
                check("no clamp: 5.9 keV on the tails (ppm), zero for a linear network but for the solver's own time "
                      "points", rels[2] * 1e6, 0.0, 1.0)
    (run / "heights.tsv").write_text("\n".join(table) + "\n", encoding="utf-8")

    # The single BAV199's gain on the tails, from its capacitance at the tails' mean: the node sits at C1 times the
    # ramp's slope through R2', where the reverse-biased junction has less capacitance; the slow pole shortens, a
    # step's amplitude at the node, R2' C1 h / tau_s, grows by as much, and the mismatched pole-zero correction takes
    # part of it back.
    single = "one BAV199 diode, reset polarity only"
    v0 = R2P * 330e-12 * SLOPE_1E6
    cv = np.loadtxt(run / f"alone_{slug(single)}_25C" / "cv.tsv", skiprows=1)
    c_0, c_t = (np.interp(x, cv[:, 0], cv[:, 1]) * 1e-12 for x in (0.0, v0))
    t_0 = network(1.0e3, R2, 330e-12, c_clamp=c_0)["tau_slow"]
    delta = network(1.0e3, R2, 330e-12, c_clamp=c_t)["tau_slow"] / t_0 - 1
    pz = pz_mismatch_ev(t_0, delta, 1e-6, 0.25e-6)[1]
    print(f"\nOne BAV199 diode on the tails: node at {v0 * 1e3:.1f} mV, capacitance {c_0 * 1e12:.4f} -> "
          f"{c_t * 1e12:.4f} pF, slow pole {delta * 1e6:+.1f} ppm, pole-zero mismatch {pz * 1e6:+.1f} ppm")
    e = errs[(single, 25)]
    check("one BAV199 diode: rise of the 5.9 keV height on the tails (ppm), -delta(tau_s) plus the mismatch",
          (e[2] - e[0]) * 1e6, (-delta + pz) * 1e6, 5.0)
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
