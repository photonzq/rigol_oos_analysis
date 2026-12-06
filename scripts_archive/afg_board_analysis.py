"""Analysis of the DHO914S generator board as traced in the hacking thread (schematic AFG_DHO914S_V2).

Prints the numbers used in Section 5.11 of the note and draws Figure 83:
- the response of one leg of the differential reconstruction filter and of the output pi filter;
- the full-scale amplitude at the BNC in the two gears;
- the white-noise budget at a 50 ohm load in the two gears.

Component values are those of the traced schematic. The capacitor values there were measured on parts
taken off the board, so they are not nominal values. Amplifier noise figures come from the data sheets:
AD8009 Rev. F p. 2 (V_S = +-5 V, specified at 10 MHz), THS3091/THS3095 SLOS423K Section 7.5 (V_S = +-15 V,
f > 10 kHz), TP1282 Rev. A.2 p. 1 (25 nV/rtHz at 1 kHz). AD9744 Rev. C Table 2 gives the DAC's SNR.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FONT_SIZE = 8.0
COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "highlight": "#EED671",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}
HIGHLIGHT_ALPHA = 0.24
LW = 1.5

K_B = 1.380649e-23
T = 300.0
F_CLK = 156.25e6  # DDS and DAC clock of the stock image


def johnson(r):
    """Thermal noise density of a resistor, V/rtHz."""
    return np.sqrt(4 * K_B * T * r)


def par(*rs):
    return 1.0 / sum(1.0 / r for r in rs)


# ---------------------------------------------------------------- filters
def ladder_response(f, elements, r_s, r_l):
    """V_load / V_source for a ladder of ('shunt_c', C) and ('series_lc', L, C) elements."""
    w = 2 * np.pi * f
    a = np.ones_like(w, dtype=complex)
    b = np.zeros_like(w, dtype=complex)
    c = np.zeros_like(w, dtype=complex)
    d = np.ones_like(w, dtype=complex)
    for el in elements:
        if el[0] == "shunt_c":
            y = 1j * w * el[1]
            m = (np.ones_like(w), np.zeros_like(w), y, np.ones_like(w))
        elif el[0] == "series_lc":  # L in parallel with C, in series with the line
            yl = 1.0 / (1j * w * el[1])
            z = 1.0 / (yl + 1j * w * el[2])
            m = (np.ones_like(w), z, np.zeros_like(w), np.ones_like(w))
        elif el[0] == "series_l":
            z = 1j * w * el[1]
            m = (np.ones_like(w), z, np.zeros_like(w), np.ones_like(w))
        else:
            raise ValueError(el[0])
        a, b, c, d = (a * m[0] + b * m[2], a * m[1] + b * m[3], c * m[0] + d * m[2], c * m[1] + d * m[3])
    return 1.0 / (a + b / r_l + r_s * (c + d / r_l))


# One leg of the differential reconstruction filter, DAC side first (C32..C48, L5..L11, C34..C46).
# The AD9744's 5 pF output capacitance (Rev. C Table 1) is added to the first shunt capacitor.
RECON = [
    ("shunt_c", 21e-12 + 5e-12),
    ("series_lc", 35e-9, 72e-12),
    ("shunt_c", 42.5e-12),
    ("series_lc", 74e-9, 30.5e-12),
    ("shunt_c", 48.6e-12),
    ("series_lc", 90e-9, 17.8e-12),
    ("shunt_c", 72e-12),
    ("series_lc", 108e-9, 7.4e-12),
    ("shunt_c", 48.6e-12),
]
R6 = 49.9  # DAC load per leg (R6, R7), to the servoed common-mode node
# Termination per leg seen by the differential signal at the AD8009 inputs:
R32, R33, R34, R35, R36, R37 = 59.0, 160.0, 120.0, 120.0, 220.0, 220.0
R_TERM_A = par(R32, R34 + R36)  # leg to the non-inverting input
# Leg to the inverting input: R35 into the inverting node, which follows V+ = V_A R36/(R34+R36).
# With V_A = +v/2 and V_B = -v/2 the current in R35 is (V_B - V+)/R35, so Z = V_B / I.
_vp = 0.5 * R36 / (R34 + R36)
Z_IN_B = (-0.5) / ((-0.5 - _vp) / R35)
R_TERM_B = par(R33, Z_IN_B)
R_TERM = 0.5 * (R_TERM_A + R_TERM_B)

# Output pi filter after the output relay: C100 - L25 - C101, between about 50 ohm and the load.
OUT_PI = [("shunt_c", 37e-12), ("series_l", 160e-9), ("shunt_c", 37e-12)]


def crossing(f, mag_db, level):
    """First frequency where mag_db falls below level (linear interpolation)."""
    idx = np.where(mag_db < level)[0]
    if len(idx) == 0:
        return np.nan
    i = idx[0]
    return f[i - 1] + (level - mag_db[i - 1]) * (f[i] - f[i - 1]) / (mag_db[i] - mag_db[i - 1])


def filter_report(f):
    h = ladder_response(f, RECON, R6, R_TERM)
    h0 = R_TERM / (R6 + R_TERM)
    rec_db = 20 * np.log10(np.abs(h) / h0)
    g = ladder_response(f, OUT_PI, 50.0, 50.0)
    out_db = 20 * np.log10(np.abs(g) / 0.5)
    print(f"Termination per leg: A {R_TERM_A:.1f} ohm, B {R_TERM_B:.1f} ohm (Z_in at the inverting input {Z_IN_B:.1f} ohm)")
    for name, f0 in [("L5/C34", (35e-9, 72e-12)), ("L7/C38", (74e-9, 30.5e-12)),
                     ("L9/C42", (90e-9, 17.8e-12)), ("L11/C46", (108e-9, 7.4e-12))]:
        print(f"  tank {name}: zero at {1 / (2 * np.pi * np.sqrt(f0[0] * f0[1])) / 1e6:.1f} MHz")
    pb = f <= 25e6
    pb60 = f <= 60e6
    print(f"Reconstruction filter: ripple 0-25 MHz {rec_db[pb].min():+.2f} to {rec_db[pb].max():+.2f} dB, "
          f"0-60 MHz {rec_db[pb60].min():+.2f} to {rec_db[pb60].max():+.2f} dB")
    for lvl in (-0.5, -1.0, -3.0):
        print(f"  first crossing of {lvl} dB: {crossing(f, rec_db, lvl) / 1e6:.1f} MHz")
    for fx in (60e6, 78.125e6, 89e6, 96.25e6, 131.25e6, 156.25e6, 210e6 - 60e6):
        i = np.argmin(np.abs(f - fx))
        print(f"  at {fx / 1e6:6.2f} MHz: {rec_db[i]:7.1f} dB (output pi {out_db[i]:6.1f} dB)")
    sb = f >= 96.25e6
    print(f"  worst stop band above 96.25 MHz: {rec_db[sb].max():.1f} dB at {f[sb][np.argmax(rec_db[sb])] / 1e6:.1f} MHz")
    sb2 = (f >= 100.3e6) & (f <= 250e6)
    print(f"  stop-band floor 100.3-250 MHz: {rec_db[sb2].max():.1f} dB at {f[sb2][np.argmax(rec_db[sb2])] / 1e6:.1f} MHz")
    pr = (f >= 60e6) & (f <= 92e6)
    print(f"  60-92 MHz: min {rec_db[pr].min():+.2f} dB at {f[pr][np.argmin(rec_db[pr])] / 1e6:.1f} MHz, "
          f"max {rec_db[pr].max():+.2f} dB")
    print(f"Output pi filter: -1 dB {crossing(f, out_db, -1.0) / 1e6:.1f} MHz, -3 dB {crossing(f, out_db, -3.0) / 1e6:.1f} MHz")
    return rec_db, out_db


def group_delay_report():
    """Group delay -d(phase)/d(omega) of both filters at a few frequencies."""
    f = np.linspace(0.1e6, 80e6, 8000)
    for name, h in (("reconstruction filter", ladder_response(f, RECON, R6, R_TERM)),
                    ("output pi filter", ladder_response(f, OUT_PI, 50.0, 50.0))):
        ph = np.unwrap(np.angle(h))
        tg = -np.gradient(ph, 2 * np.pi * f)
        vals = ", ".join(f"{fx / 1e6:.0f} MHz {tg[np.argmin(np.abs(f - fx))] * 1e9:.1f} ns"
                         for fx in (1e6, 10e6, 25e6, 40e6, 60e6))
        print(f"Group delay, {name}: {vals}")


def pads_and_protection_report():
    """Image attenuation and impedance of the relay pi pads, and the protection trip levels."""
    for name, rp, rs in (("K1 (R49/R50/R51)", 121.0, 93.1), ("K2, K3 (R52/R53/R54, R55/R56/R57)", 80.5, 316.0)):
        gamma = np.arccosh(1 + rs / rp)
        z0 = rp * np.sqrt(rs / (rs + 2 * rp))
        print(f"Pad {name}: image attenuation {20 * np.log10(np.e) * gamma:.2f} dB, image impedance {z0:.1f} ohm")
    v_th = 5.0 * 22.6 / (27.4 + 22.6)  # R78/R79 from +5 V, R73/R74 from -5 V
    k1 = 100.0 / (100.0 + 51.0)  # R69 (+R68 = 0) over R70: attenuator output / amplifier input node
    k2 = 24.9 / (51.0 + 51.0 + 24.9)  # R75 + R76 over R77: amplifier output after the back termination
    print(f"Protection: thresholds +-{v_th:.2f} V; trips at +-{v_th / k1:.2f} V on the amplifier input node, "
          f"+-{v_th / k2:.2f} V on the amplifier output node")


def image_report():
    """First image (at f_clk - f_out) relative to the carrier at the BNC: both filters and the hold."""

    def chain(fx, f_clk):
        fx = np.atleast_1d(fx)
        h = np.abs(ladder_response(fx, RECON, R6, R_TERM)) * np.abs(ladder_response(fx, OUT_PI, 50.0, 50.0))
        return h * np.abs(np.sinc(fx / f_clk))

    for f_clk in (F_CLK, 210e6):
        row = []
        for fo in (10e6, 25e6, 40e6, 50e6, 60e6, 70e6):
            ratio = chain(f_clk - fo, f_clk)[0] / chain(fo, f_clk)[0]
            row.append(f"{fo / 1e6:.0f} MHz {20 * np.log10(ratio):.0f} dBc")
        print(f"First image at f_clk = {f_clk / 1e6:.2f} MSa/s: " + ", ".join(row))


# ---------------------------------------------------------------- amplitude
R47, R48 = 13.3, 49.9
R_SRC = R47 + R48  # AD8009 output to the relay attenuators
R_OFS = 10.0 + 249.0  # R45 + R46: offset injection, an AC ground at the far end (11 uF via 5 ohm)
R80, R81, R83 = 95.3, 33.2, 866.0
G_THS = 1 + R83 / R80
R_BACK = 2 * par(49.9, 49.9)  # R84 || R85 in series with R86 || R87


def amplitude_report(i_fs=20e-3):
    v_diff = i_fs * par(R6, R_TERM)  # amplitude at the filter termination
    g_diff = R37 / R35
    v8009 = g_diff * v_diff
    print(f"\nI_FS = {i_fs * 1e3:.1f} mA: differential amplitude {v_diff:.4f} V, AD8009 gain {g_diff:.3f}, "
          f"AD8009 output {v8009:.4f} V peak ({2 * v8009:.3f} Vpp)")
    lo_50 = v8009 * par(R_OFS, 50.0) / (R_SRC + par(R_OFS, 50.0))
    lo_hz = v8009 * R_OFS / (R_SRC + R_OFS)
    node = v8009 * R_OFS / (R_SRC + R_OFS)
    hi_hz = G_THS * node
    hi_50 = hi_hz * 50.0 / (R_BACK + 50.0)
    print(f"  low gear: {2 * lo_50:.3f} Vpp into 50 ohm, {2 * lo_hz:.3f} Vpp open circuit")
    print(f"  high gear (THS gain {G_THS:.3f}): {2 * hi_50:.2f} Vpp into 50 ohm, {2 * hi_hz:.2f} Vpp open circuit")
    return v8009, lo_50, hi_50


# ---------------------------------------------------------------- noise
def noise_report(v8009, lo_50, hi_50):
    # AD8009 difference amplifier, white noise at 10 MHz (Rev. F p. 2)
    en, inp, inn = 1.9e-9, 46e-12, 41e-12
    r_src_a = par(R32, R6)  # passband source impedance of the filter leg seen at the termination
    r_src_b = par(R33, R6)
    rg = R35 + r_src_b
    rp = par(R36, R34 + r_src_a)
    ng = 1 + R37 / rg
    terms = {
        "e_n x NG": en * ng,
        "i_n- x R_F": inn * R37,
        "i_n+ x R_P x NG": inp * rp * ng,
        "R_F thermal": johnson(R37),
        "R_G thermal x R_F/R_G": johnson(rg) * R37 / rg,
        "R_P thermal x NG": johnson(rp) * ng,
    }
    n8009 = np.sqrt(sum(v ** 2 for v in terms.values()))
    print(f"\nAD8009 stage: R_G {rg:.1f} ohm, R_P {rp:.1f} ohm, noise gain {ng:.3f}")
    for k, v in terms.items():
        print(f"  {k:<24s} {v * 1e9:6.2f} nV/rtHz")
    print(f"  total at AD8009 output {n8009 * 1e9:.1f} nV/rtHz")

    # TP1282 offset path, both halves in parallel through 10 ohm each
    n_ofs = 25e-9 / np.sqrt(2)

    # DAC noise relative to a full-scale carrier, from AD9744 Rev. C Table 2 (f_out = 5 MHz, 20 mA),
    # assuming the SNR integrates the noise from 0 to f_clk/2.
    dac = {
        "125 MSa/s, SNR 77 dB": -77 - 10 * np.log10(125e6 / 2),
        "165 MSa/s, SNR 70 dB": -70 - 10 * np.log10(165e6 / 2),
    }
    for k, v in dac.items():
        print(f"  DAC noise {k}: {v:.1f} dBc/Hz")

    # Low gear, 0 dB attenuation, 50 ohm load
    k_lo = par(R_OFS, 50.0) / (R_SRC + par(R_OFS, 50.0))
    lo = {
        "AD8009 stage": n8009 * k_lo,
        "network thermal": johnson(par(R_SRC, R_OFS)) * 50.0 / (50.0 + par(R_SRC, R_OFS)),
        "offset path (< 3 kHz)": n_ofs * par(R_SRC, 50.0) / (R_OFS + par(R_SRC, 50.0)),
    }
    # High gear, 50 ohm load
    k_node = R_OFS / (R_SRC + R_OFS)
    r_sp = R81 + par(R_SRC, R_OFS)
    ths_terms = {
        "e_n x NG": 1.1e-9 * G_THS,
        "i_n- x R_F": 14e-12 * R83,
        "i_n+ x R_S x NG": 15e-12 * r_sp * G_THS,
        "R_F thermal": johnson(R83),
        "R_G thermal x R_F/R_G": johnson(R80) * R83 / R80,
        "R_S thermal x NG": johnson(r_sp) * G_THS,
    }
    n_ths = np.sqrt(sum(v ** 2 for v in ths_terms.values()))
    print(f"\nTHS3095 stage: gain {G_THS:.3f}, source resistance {r_sp:.1f} ohm")
    for k, v in ths_terms.items():
        print(f"  {k:<24s} {v * 1e9:6.2f} nV/rtHz")
    print(f"  total at THS output {n_ths * 1e9:.1f} nV/rtHz")
    hi = {
        "AD8009 stage": n8009 * k_node * G_THS * 0.5,
        "THS3095 stage": n_ths * 0.5,
        "back termination": johnson(R_BACK) * 0.5,
        "offset path (< 3 kHz)": n_ofs * R_SRC / (R_OFS + R_SRC) * G_THS * 0.5,
    }
    out = {}
    for gear, parts, amp in (("low gear", lo, lo_50), ("high gear", hi, hi_50)):
        v_rms = amp / np.sqrt(2)
        print(f"\n{gear}: full-scale carrier {v_rms:.4f} V rms into 50 ohm")
        for k, v in parts.items():
            print(f"  {k:<24s} {v * 1e9:6.2f} nV/rtHz")
        analog = np.sqrt(sum(v ** 2 for k, v in parts.items() if "offset" not in k))
        for k, dbc in dac.items():
            n_dac = v_rms * 10 ** (dbc / 20)
            tot = np.sqrt(analog ** 2 + n_dac ** 2)
            dbc_tot = 20 * np.log10(tot / v_rms)
            snr25 = -(dbc_tot + 10 * np.log10(25e6))
            print(f"  with DAC at {k}: DAC {n_dac * 1e9:.1f}, total {tot * 1e9:.1f} nV/rtHz = "
                  f"{dbc_tot:.1f} dBc/Hz; S/N in 25 MHz {snr25:.1f} dB")
            out[(gear, k)] = (parts, n_dac, tot, dbc_tot, snr25)
    return out


def jitter_report():
    print("\nJitter-limited SNR, -20 log10(2 pi f sigma):")
    for sig in (1e-12, 5e-12, 10e-12, 20e-12):
        vals = [-20 * np.log10(2 * np.pi * fo * sig) for fo in (1e6, 10e6, 25e6)]
        print(f"  sigma {sig * 1e12:4.0f} ps: 1 MHz {vals[0]:.1f} dB, 10 MHz {vals[1]:.1f} dB, 25 MHz {vals[2]:.1f} dB")


# ---------------------------------------------------------------- figure
def configure_plot_style():
    plt.rcParams.update(
        {
            "figure.facecolor": COLORS["background"],
            "axes.facecolor": COLORS["background"],
            "axes.edgecolor": COLORS["axes"],
            "axes.labelcolor": COLORS["text"],
            "text.color": COLORS["text"],
            "xtick.color": COLORS["axes"],
            "ytick.color": COLORS["axes"],
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
            "font.size": FONT_SIZE,
            "axes.labelsize": FONT_SIZE,
            "xtick.labelsize": FONT_SIZE,
            "ytick.labelsize": FONT_SIZE,
            "legend.fontsize": FONT_SIZE,
            "axes.linewidth": 0.8,
            "xtick.top": True,
            "ytick.right": True,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": False,
            "axes.grid": False,
            "text.usetex": False,
            "mathtext.fontset": "cm",
            "axes.formatter.use_mathtext": True,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def draw_figure(f, rec_db, out_db):
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 1.9
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    fm = f / 1e6
    hold_db = 20 * np.log10(np.abs(np.sinc(f / F_CLK)))
    ax.axvspan(0, 25, color=COLORS["highlight"], alpha=HIGHLIGHT_ALPHA, linewidth=0, zorder=0, label="_nolegend_")
    ax.plot(fm, rec_db, color=COLORS["primary"], linewidth=LW, label="Reconstruction filter (one leg)")
    ax.plot(fm, out_db, color=COLORS["cool_accent"], linewidth=LW, linestyle=(0, (5, 2)), label="Output $\\pi$ filter")
    ax.plot(fm, hold_db, color=COLORS["neutral"], linewidth=LW, linestyle=(0, (5, 2)), label="Zero-order hold at 156.25 MSa/s")
    for fx in (96.25, 131.25):
        ax.axvline(fx, color=COLORS["annotation"], linewidth=0.8, linestyle=":")
    ax.set_xlim(0, 250)
    ax.set_ylim(-90, 5)
    ax.set_xlabel("Frequency (MHz)")
    ax.set_ylabel("Response relative to DC (dB)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [
        "Shaded: 0–25 MHz, Rigol's sine range",
        "Dotted: images of 60 MHz and 25 MHz",
        "at 96.25 and 131.25 MHz",
        "Values from the traced schematic;",
        "capacitors as measured off the board",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "afg_filters"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("\nsaved", out.with_suffix(".png").name)


def draw_noise_figure(res):
    """Figure 85: each white-noise source at a 50 ohm load, relative to a full-scale carrier."""
    configure_plot_style()
    width, height, panel = 4.2, 3.24, 1.9
    fig = plt.figure(figsize=(width + panel, height), constrained_layout=True)
    ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel])
    notes_ax.axis("off")
    k125, k165 = "125 MSa/s, SNR 77 dB", "165 MSa/s, SNR 70 dB"
    rows = [
        ("DAC, 125 MSa/s data", lambda g: res[(g, k125)][1]),
        ("DAC, 165 MSa/s data", lambda g: res[(g, k165)][1]),
        ("AD8009 stage", lambda g: res[(g, k125)][0]["AD8009 stage"]),
        ("THS3095 stage", lambda g: res[(g, k125)][0].get("THS3095 stage", np.nan)),
        ("Resistors", lambda g: res[(g, k125)][0].get("network thermal", res[(g, k125)][0].get("back termination"))),
        ("Offset path, below 3 kHz", lambda g: res[(g, k125)][0]["offset path (< 3 kHz)"]),
    ]
    carriers = {"low gear": None, "high gear": None}
    for g in carriers:
        parts, n_dac, tot, dbc, _ = res[(g, k125)]
        carriers[g] = tot / 10 ** (dbc / 20)
    y = np.arange(len(rows))[::-1]
    lo_tot = [res[("low gear", k)][3] for k in (k125, k165)]
    ax.axvspan(min(lo_tot), max(lo_tot), color=COLORS["highlight"], alpha=HIGHLIGHT_ALPHA, linewidth=0, zorder=0,
               label="Total, either DAC figure")
    for g, marker, color, dy in (("low gear", "o", COLORS["primary"], 0.12), ("high gear", "s", COLORS["warm_accent"], -0.12)):
        vals = [20 * np.log10(fn(g) / carriers[g]) if np.isfinite(fn(g)) else np.nan for _, fn in rows]
        ax.plot(vals, y + dy, linestyle="none", marker=marker, markersize=4.5, color=color,
                label="Low gear (amplifier bypassed)" if g == "low gear" else "High gear (THS3095, gain 10)")
    ax.set_yticks(y)
    ax.set_yticklabels([r for r, _ in rows])
    ax.set_xlim(-200, -140)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("Noise at a 50 Ω load relative to a full-scale carrier (dBc/Hz)")
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0)
    notes = [
        "White noise, data-sheet figures",
        "Full scale: 0.73 Vpp (low gear),",
        "7.45 Vpp (high gear) into 50 Ω",
        "Offset path counts only below",
        "its 2.9 kHz smoothing corner",
    ]
    notes_ax.annotate("\n".join(notes), xy=(0.0, 0.0), xycoords=leg, xytext=(0, -10), textcoords="offset points",
                      ha="left", va="top", linespacing=1.5)
    out = Path(__file__).resolve().parent.parent / "figures" / "afg_noise_budget"
    fig.savefig(out.with_suffix(".png"), dpi=600)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("saved", out.with_suffix(".png").name)


def main():
    f = np.linspace(0.05e6, 300e6, 30000)
    rec_db, out_db = filter_report(f)
    image_report()
    group_delay_report()
    pads_and_protection_report()
    v8009, lo_50, hi_50 = amplitude_report()
    res = noise_report(v8009, lo_50, hi_50)
    jitter_report()
    draw_figure(f, rec_db, out_db)
    draw_noise_figure(res)


if __name__ == "__main__":
    main()
