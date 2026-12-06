"""Final closed-form numbers for the report (arithmetic only, no simulation)."""
import numpy as np

FOURKT = 4 * 1.380649e-23 * 295.0
tf = 0.2e-6
w = 3.65
fano = np.sqrt(126.0 ** 2 - (2.355 * 4.0 * w) ** 2)   # Fano part so that 4.0 e- gives 126 eV

def K(tr, td):
    return 1 / tr + (tr / 3 + tf / 2) / td ** 2

def rw(i, C, tr):
    return i / C * np.sqrt(tr / 3 + tf / 2)

def J(R):
    return np.sqrt(FOURKT * R)

def fwhm(sig_e_list):
    s = np.sqrt(sum(x ** 2 for x in sig_e_list))
    return np.sqrt(fano ** 2 + (2.355 * s) ** 2)

print(f"Fano part used: {fano:.1f} eV FWHM (4.0 e- rms at 1 us -> 126.0 eV)")

# Buffered gain board: U1 ADA4898 follower; R3=100; C1=6.8n; R2=374 or 2.87k; U2 ADA4897 G=3.01 (402/200); U3 OPA698 (4 nV) after U2
for tr in (1e-6, 4e-6, 25.6e-6):
    for R2 in (374.0, 2.87e3):
        R3, C1 = 100.0, 6.8e-9
        att = R2 / (R2 + R3)
        td = (R2 + R3) * C1
        rf_rg = 402.0 * 200.0 / 602.0
        c = [0.9e-9 / np.sqrt(tr), J(R3) / np.sqrt(tr), rw(np.sqrt(FOURKT / R2), C1, tr) / att,
             np.sqrt(1e-9 ** 2 + FOURKT * rf_rg) * np.sqrt(K(tr, td)) / att,
             rw(2.8e-12, C1, tr) / att, 4e-9 / 3.01 * np.sqrt(K(tr, td)) / att]
        tot = np.sqrt(sum(x ** 2 for x in c))
        print(f"buffered board tr={tr*1e6:5.1f} td={td*1e6:4.1f}: {tot*1e6:5.2f} uV -> FAST {tot/3.6e-6:4.2f} eV, 0.878uV/eV {tot/0.878e-6:4.2f} eV, Si-PIN {tot/1e-6:4.2f} eV")

alpha = 39e-9 / 0.874
print("\nMn Ka FWHM, FAST SDD at 1 us (sigma_E = 14.6 eV):")
print(f"  detector alone: {fwhm([14.6]):.2f} eV")
print(f"  passive adapter (1.40 eV) + scope 20 mV/div (2.21 eV): {fwhm([14.6, 1.40, 2.21]):.2f} eV")
print(f"  passive adapter (1.40 eV) + scope 50 mV/div (5.53 eV): {fwhm([14.6, 1.40, 5.53]):.2f} eV")
print(f"  cable follower ADA4841 (1.77 eV) + scope 20 mV/div: {fwhm([14.6, 1.77, 2.21]):.2f} eV")
scope_fs = alpha * 60e3 * np.sqrt(K(1e-6, 3.22e-6))
print(f"  buffered board (0.94 eV) + range filled, 60 keV FS ({scope_fs:.2f} eV): {fwhm([14.6, 0.94, scope_fs]):.2f} eV")
es270 = 39e-9 * 2.7
sig = es270 / np.sqrt(1e-6) / 3.6e-6
print(f"  no board, DC-coupled at 270 mV/div ({es270*1e9:.0f} nV/rtHz, {sig:.1f} eV): {fwhm([14.6, sig]):.2f} eV")
print(f"  10 % of electronic variance added: {fwhm([14.6, 14.6*np.sqrt(0.1)]):.2f} eV")

print("\n0.05 pF CSA case (0.878 uV/eV, 4 e- at 1 us):")
print(f"  buffered board 3.9 eV + filled range {scope_fs:.2f} eV: {fwhm([14.6, 3.9, scope_fs]):.2f} eV")

# clamp stored-charge hold estimates
print("\nClamp release delay estimates (stored charge / available node current):")
for name, IF, tau, Iavail in (("passive adapter, BAV199 typ", 1.2e-3, 0.8e-6 / np.log(2), 0.7 / 9.09e3),
                               ("passive adapter, BAV199 max", 1.2e-3, 3e-6 / np.log(2), 0.7 / 9.09e3),
                               ("buffered board, BAV199 typ, 2 V reset", 13e-3, 0.8e-6 / np.log(2), 0.7 / 374),
                               ("buffered board, BAV199 typ, 10 V reset", 68e-3, 0.8e-6 / np.log(2), 0.7 / 374)):
    Q = IF * tau
    print(f"  {name:40s}: Q = {Q*1e9:6.2f} nC, hold ~ {Q/Iavail*1e6:6.1f} us")

# diode leakage error at node A for 1N4148-class vs diode-connected 2N3904 (SPICE-model IS, N: estimates)
print("\nForward-bias error current at node A (estimates from common SPICE model parameters):")
for name, IS, N in (("1N4148-class (IS 2.52 nA, N 1.752)", 2.52e-9, 1.752), ("diode-connected 2N3904 (IS 6.73 fA, N 1)", 6.734e-15, 1.0)):
    for V, Rn in ((0.128, 1e3), (0.4, 1e3), (0.12, 474.0)):
        I = IS * (np.exp(V / (N * 0.0254)) - 1)
        print(f"  {name:40s} V={V:5.3f} V: I={I*1e9:9.3f} nA, error {I*Rn*1e6:8.3f} uV ({100*I*Rn/V:7.4f} %) at R={Rn:.0f}")
