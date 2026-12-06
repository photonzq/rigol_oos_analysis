"""Numbers of the main note's Section 5.10 (against a Red Pitaya: ENOB, noise and the front end), plain arithmetic.

Full scale in divisions (65,536 codes / 7,500 codes per division), ENOB of OOS's SINAD figures and their value
referred to full scale, the level of the 1.6 Vpp test sine at 0.25 V/div, the rms noise and its density over 625 and
250 MHz, the quantisation-noise density at several V/div settings, the density of the 0.07 mV rms open-input
reading, the noise referred to full scale N_FS and the SNR in 1 Hz (Eq. 33), and the gain of a tenfold sample rate
(Eq. 34).
"""

import math

FS_DIV = 65536 / 7500  # full scale in divisions
F_S = 1.25e9


def main():
    print(f"Full scale: {FS_DIV:.3f} divisions")
    for sinad in (44.6, 46.4, 35.2):
        enob = (sinad - 1.76) / 6.02
        fs_ref = enob + 20 * math.log10(FS_DIV * 0.25 / 1.6) / 6.02
        print(f"SINAD {sinad} dB: ENOB {enob:.2f} bits, referred to full scale {fs_ref:.2f} bits")
    s = 20 * math.log10(1.6 / (FS_DIV * 0.25))
    print(f"1.6 Vpp at 0.25 V/div: {s:.1f} dBFS")
    sig = 1.6 / (2 * math.sqrt(2))
    n = sig * 10 ** (-46.5 / 20)
    print(f"Noise at -46.5 dBc on 1.6 Vpp: {n * 1e3:.2f} mV rms; density over 625 MHz "
          f"{n / math.sqrt(6.25e8) * 1e9:.0f} nV/rtHz, over 250 MHz {n / math.sqrt(2.5e8) * 1e9:.0f} nV/rtHz")
    for vdiv in (0.0005, 0.01, 0.25, 1.0):
        q = FS_DIV * vdiv / 4096
        print(f"V/div {vdiv}: LSB {q * 1e6:.2f} uV, quantisation-noise density {q / math.sqrt(6 * F_S) * 1e9:.3f} nV/rtHz")
    print(f"0.07 mV rms open input: {0.07e-3 / math.sqrt(2.5e8) * 1e9:.1f} nV/rtHz over 250 MHz, "
          f"{0.07e-3 / math.sqrt(2e7) * 1e9:.1f} nV/rtHz over 20 MHz")
    n_fs = -46.5 + s
    print(f"N_FS = {n_fs:.1f} dBFS; SNR in 1 Hz (Eq. 33) {-n_fs + 10 * math.log10(F_S / 2):.0f} dB")
    print(f"Tenfold sample rate (Eq. 34): {10 * math.log10(10):.0f} dB = {10 / 6.02:.2f} bits")


if __name__ == "__main__":
    main()
