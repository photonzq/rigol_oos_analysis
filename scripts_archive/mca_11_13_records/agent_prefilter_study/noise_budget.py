"""Arithmetic for the XRF prefilter noise budget (closed-form formulas only).

Model: noise added after a CR high-pass of time constant tau_d is referred
back to the preamp output (step domain) through the inverse high-pass
(1 + 1/(j w tau_d)), as a digital pole-zero deconvolution does, then passed
through a trapezoid of rise tau_r and flat top tau_f whose step-domain
response is |H|^2 = (4 sin^2(w tr/2)/(w tr)^2) * 4 sin^2(w (tr+tf)/2).
White noise of one-sided density S gives S/tr (Parseval check below).
A low cutoff f_lo stands for the baseline restorer for 1/f terms.
"""
import numpy as np

kB, T, q = 1.380649e-23, 295.0, 1.602176634e-19
FOURKT = 4 * kB * T

def H2(f, tr, tf):
    w = 2 * np.pi * f
    a = 4 * np.sin(w * tr / 2) ** 2 / (w * tr) ** 2
    b = 4 * np.sin(w * (tr + tf) / 2) ** 2
    return a * b

def sigma_post(e_w, f_c, tr, tf, td, G=1.0, f_lo=1e3, f_hi=2e8, deconv=True):
    """rms step-domain noise from e(f)^2 = e_w^2 (1 + f_c/f) added after the CR."""
    f = np.logspace(np.log10(f_lo), np.log10(f_hi), 400000)
    S = e_w ** 2 * (1 + f_c / f) / G ** 2
    if deconv:
        S = S * (1 + 1 / (2 * np.pi * f * td) ** 2)
    return np.sqrt(np.trapezoid(S * H2(f, tr, tf), f))

def K(tr, tf, td):
    return 1 / tr + (tr / 3 + tf / 2) / td ** 2

# Parseval check
for tr in (1e-6, 4e-6, 25.6e-6):
    s = sigma_post(1e-9, 0, tr, 0.2e-6, 3.2e-6, f_lo=10, deconv=False)
    print(f"check white: tr={tr*1e6:5.1f} us  numeric {s*1e6:.4f} uV  formula {1e-9/np.sqrt(tr)*1e6:.4f} uV")
for tr, td in ((1e-6, 3.2e-6), (25.6e-6, 3.2e-6), (25.6e-6, 20e-6)):
    s = sigma_post(1e-9, 0, tr, 0.2e-6, td, f_lo=10)
    print(f"check K:     tr={tr*1e6:5.1f} td={td*1e6:4.1f}  numeric {s*1e6:.4f} uV  formula {1e-9*np.sqrt(K(tr,0.2e-6,td))*1e6:.4f} uV")

# Fano line and ENC from Amptek's 126 eV at 1 us
E = 5895.0
print("\nFano FWHM and electronic ENC implied by 126 eV (1 us) and 124 eV (4 us):")
for F, w in ((0.115, 3.65), (0.119, 3.65), (0.119, 3.749), (0.128, 3.65)):
    fw = 2.355 * np.sqrt(F * w * E)
    for tot, lab in ((126.0, "1 us"), (124.0, "4 us")):
        e2 = tot ** 2 - fw ** 2
        fe = np.sqrt(e2) if e2 > 0 else float('nan')
        print(f"  F={F:.3f} w={w:.3f}: Fano {fw:6.1f} eV; {lab}: elec {fe:5.1f} eV FWHM = {fe/2.355/w:4.2f} e- rms")

# detectors: sensitivity [V/eV], electronic sigma_E [eV rms] at the peaking time used
w = 3.65
dets = {
    "FAST SDD 3.6 mV/keV, 4 e- @1us": (3.6e-6, 4 * w, 1e-6),
    "FAST SDD 3.6 mV/keV, ~3 e- @4us": (3.6e-6, 3.1 * w, 4e-6),
    "0.05 pF CSA (0.878 mV/keV), 4 e- @1us": (q / 0.05e-12 / w, 4 * w, 1e-6),
    "Si-PIN 1 mV/keV, 10 e- @25.6us": (1e-6, 10 * w, 25.6e-6),
    "CdTe 0.8 mV/keV, 30 e- @9.6us (CdTe w=4.43)": (0.8e-6, 30 * 4.43, 9.6e-6),
}
print("\nPreamp-output noise in step units and white-equivalent density:")
for name, (S, sE, tr) in dets.items():
    sV = S * sE
    print(f"  {name:45s} sigma_E={sE:5.1f} eV  sigma_V={sV*1e6:6.2f} uV  e_eq={sV*np.sqrt(tr)*1e9:6.1f} nV/rtHz")

# scope cases
scope = {
    "100 mV/div, 39 nV white": (39e-9, 0.0),
    "sensitive, 3 nV + 100 kHz 1/f": (3e-9, 1e5),
    "10 mV/div if 0.07 mV over 625 MHz": (0.07e-3 / np.sqrt(625e6), 0.0),
    "10 mV/div if 0.07 mV over 20 MHz BWL": (0.07e-3 / np.sqrt(20e6 * np.pi / 2), 0.0),
    "20 mV/div at -50 dBFS": (39e-9 * 0.2, 0.0),
    "50 mV/div at -50 dBFS": (39e-9 * 0.5, 0.0),
}
tf = 0.2e-6
print("\nScope contribution at G=1, in eV rms for each detector, and G for <=10 % variance:")
for sname, (ew, fc) in scope.items():
    print(f"  scope: {sname} (e_w = {ew*1e9:.2f} nV/rtHz)")
    for name, (S, sE, tr) in dets.items():
        for td in (3.2e-6, 20e-6):
            sv = sigma_post(ew, fc, tr, tf, td)
            sEs = sv / S
            Gneed = sEs / (np.sqrt(0.1) * sE)
            print(f"     {name:45s} td={td*1e6:4.1f}us: {sv*1e6:7.2f} uV = {sEs:6.2f} eV; G_min={Gneed:5.2f}")

# constant-dBFS law: sigma_E = (e/FS) * E_FS * sqrt(K)
alpha = 39e-9 / 0.874
print("\nConstant -50 dBFS ranges (alpha = 39 nV/rtHz per 0.874 V FS):")
for tr, td in ((1e-6, 3.2e-6), (4e-6, 3.2e-6), (25.6e-6, 3.2e-6), (25.6e-6, 20e-6)):
    for EFS in (40e3, 60e3):
        print(f"  tr={tr*1e6:5.1f} td={td*1e6:4.1f} E_FS={EFS/1e3:3.0f} keV -> sigma_E = {alpha*EFS*np.sqrt(K(tr,tf,td)):5.2f} eV rms")

# board components
print("\nBoard component noise (step-referred, uV rms):")
def rw_current(i_n, C, tr, tf):
    return i_n / C * np.sqrt(tr / 3 + tf / 2)
for tr in (1e-6, 4e-6, 25.6e-6):
    # Circuit A: R1=221 series, C1=330p, R2=9.31k; follower ADA4841 (2.1 nV, 1.4 pA) or OPA828 (4 nV, 1.2 fA)
    C1, R1, R2, td = 330e-12, 221.0, 9.31e3, 3.15e-6
    sR1 = np.sqrt(FOURKT * R1 / tr)
    sR2 = rw_current(np.sqrt(FOURKT / R2), C1, tr, tf)
    for op, en, inn in (("ADA4841", 2.1e-9, 1.4e-12), ("OPA828", 4e-9, 1.2e-15), ("ADA4897", 1e-9, 2.8e-12)):
        sen = en * np.sqrt(K(tr, tf, td))
        sin_ = rw_current(inn, C1, tr, tf)
        tot = np.sqrt(sR1**2 + sR2**2 + sen**2 + sin_**2)
        print(f"  A tr={tr*1e6:5.1f}us {op:8s}: R1 {sR1*1e6:5.2f} R2 {sR2*1e6:5.2f} en {sen*1e6:5.2f} in {sin_*1e6:5.2f} -> {tot*1e6:5.2f} uV")
    # Circuit B: buffer U1 e_n white before CR; R3=100 series; C1=6.8n; R2=374 (3.2us) or 2.87k (20us); U2 ADA4897 (1 nV,2.8 pA), Rf||Rg
    for R2b, tdb in ((374.0, 3.2e-6), (2.87e3, 20e-6)):
        C1b, R3 = 6.8e-9, 100.0
        att = R2b / (R2b + R3)
        sU1 = 0.9e-9 / np.sqrt(tr)            # ADA4898 follower, white
        sR3 = np.sqrt(FOURKT * R3 / tr)
        sR2 = rw_current(np.sqrt(FOURKT / R2b), C1b, tr, tf) / att
        sen2 = np.sqrt(1e-9**2 + FOURKT * 80.0) * np.sqrt(K(tr, tf, tdb)) / att
        sin2 = rw_current(2.8e-12, C1b, tr, tf) / att
        tot = np.sqrt(sU1**2 + sR3**2 + sR2**2 + sen2**2 + sin2**2)
        print(f"  B tr={tr*1e6:5.1f}us td={tdb*1e6:4.1f}: U1 {sU1*1e6:5.2f} R3 {sR3*1e6:5.2f} R2 {sR2*1e6:5.2f} U2 en {sen2*1e6:5.2f} U2 in {sin2*1e6:5.2f} -> {tot*1e6:5.2f} uV")

# line width at Mn Ka
print("\nMn Ka FWHM (Fano part fixed so that 4.0 e- gives 126.0 eV):")
fe0 = 4.0 * w * 2.355
fano = np.sqrt(126.0**2 - fe0**2)
for add in (0.0, 0.5, 1.0, 2.0, 2.7, 5.4, 10.8):
    sE = np.sqrt((4.0 * w) ** 2 + add ** 2)
    print(f"  added {add:5.2f} eV rms -> elec {2.355*sE:5.1f} eV FWHM, total {np.sqrt(fano**2 + (2.355*sE)**2):6.2f} eV")
