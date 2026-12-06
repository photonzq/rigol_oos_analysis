"""Numbers of the MCA plan's Section 12, "The DP5's converter against the scope's": the noise per sample and the noise
density per full scale of the converters in Amptek's DP5 and DP4 against the DHO's and the Red Pitaya's, in the
convention of the plan's Eqs. (1), (3) and (9) (dBFS relative to a full-scale sine), and the converter's share of the
line for the detectors of the plan's Eq. (29) table at equal use of the range.
Inputs are sourced values:
- DHO: -50 dBFS per sample, white, in the one-, two- and four-channel modes at 1250, 625 and 312.5 MSa/s (plan Eqs. 1
  and 9); Red Pitaya: -63.9 dBFS per sample at 125 MSa/s (plan Section 3);
- AD9236 (DP5, AD9236BRUZ-80 on the DP5 User Manual's board photo, p. 2): SNR 70.9 dB typ and 68.6 dB min over
  temperature at f_IN = 2.4 MHz, AIN = -0.5 dBFS, 80 MSPS, 2 V p-p (data sheet Rev. C, Table 2, p. 4); SNR flat within
  0.4 dB from 1 to 80 MSPS (Figure 14, p. 11); input-referred noise 0.28 LSB rms (Table 1, p. 3);
- AD9235-20 (DP4, AD9235BRU-20 as read by the user on a board photo of the DP4): SNR 70.8 dB typ at 2.4 MHz and
  25 C, 70.0 dB min over temperature at 9.7 MHz, AIN = -0.5 dBFS, 20 MSPS, 2 V p-p (Rev. D, Table 4, p. 5);
  input-referred noise 0.27 LSB rms (Table 1, p. 3);
- AD9238 (dual, "based on the AD9235 converter core", p. 16): SNR 70.4/70.4/70.3 dB typ for -20/-40/-65 at 2.4 MHz,
  AIN = -0.5 dBFS (Rev. D, Table 2, p. 5); input-referred noise 0.27 LSB rms (Table 1, p. 4);
- LTC2145-14 (the Red Pitaya STEMlab 125-14's converter, per Red Pitaya's hardware page): SNR 73.1 dBFS typ at 5 MHz
  and 71.4 dBFS min at 70 MHz over temperature, AIN = -1 dBFS, 125 Msps, 2 V p-p (data sheet Rev. A, Dynamic Accuracy,
  p. 5; conditions in Note 5, p. 8), already referred to full scale; transition noise 1.25 LSB rms of 14 bits (p. 4);
- the DP5's clocks: 80 MHz, or 20 MHz as the DP4 and PX4 had (DP5 Migration Guide B4, pp. 5 and 23);
- the plan's Eq. (29) table: the scope's share at 1 and 4 us for the detectors behind the prefilter.
The SNR in the data sheets is in dBc at -0.5 dBFS; referred to full scale it is 0.5 dB higher, assuming that the noise
does not depend on the amplitude (the AD9236's Figure 12 shows SNR in dBFS flat from -30 to -0.5 dBFS).
Checks print value, reference, error and tolerance; the other lines print derived numbers.

Usage: python mca_dp5_converter_noise.py
"""
import math
import sys

DHO_RATES = {"DHO, one channel": 1250e6, "DHO, two channels": 625e6, "DHO, four channels": 312.5e6}
L_DHO = -50.0
L_RP, F_RP = -63.9, 125e6
AIN_DBFS = -0.5

# converters: (label, SNR in dBc at -0.5 dBFS, clock in Sa/s, input-referred noise in LSB rms or None)
CONVERTERS = [
    ("AD9236 at 80 MSa/s (DP5)", 70.9, 80e6, 0.28),
    ("AD9236 at 20 MSa/s (DP5's slow clock)", 70.9, 20e6, 0.28),
    ("AD9235-20 at 20 MSa/s (DP4)", 70.8, 20e6, 0.27),
    ("AD9238-20 at 20 MSa/s", 70.4, 20e6, 0.27),
    ("AD9238-40 at 40 MSa/s", 70.4, 40e6, 0.27),
    ("AD9238-65 at 65 MSa/s", 70.3, 65e6, 0.27),
]
AD9236_MIN_SNR = 68.6
AD9236_SNR_TYP = 70.9
LTC_SNR_FS, LTC_SNR_FS_MIN = 73.1, 71.4      # LTC2145-14, dBFS (typ at 5 MHz, min at 70 MHz over temperature)
# the plan's Eq. (29) table, the scope's share in eV at 1 us and 4 us (one-channel mode)
SHARES = [("FAST SDD, behind the prefilter, 50 mV/div", 12.7, 6.4), ("Si-PIN, behind the prefilter, 10 mV/div", 9.2, 4.6),
          ("CdTe, behind the prefilter, 50 mV/div", 57.0, 29.0)]
FAST_SDD_LINE = 126.0          # eV at 1 us, FAST SDD user manual (plan Section 12)


def check(name, value, reference, tol):
    err = value - reference
    print(f"{name:78s} value {value:10.5g}  reference {reference:10.5g}  error {err:+9.2g}  tolerance {tol}  "
          f"{'ok' if abs(err) <= tol else 'FAIL'}")


def density(l_fs, fs):
    """Plan Eq. (9): noise density per full scale in dBFS/Hz from the noise per sample in dBFS."""
    return l_fs - 10 * math.log10(fs / 2)


def fwhm_per_fs(l_fs, fs, tau_r=1e-6):
    """Plan Eq. (3): line width per full-scale range of a trapezoid of rise tau_r, white noise."""
    return 2.355 * 10 ** (l_fs / 20) / (2 * math.sqrt(tau_r * fs))


def lsb_rms(snr_fs, bits=12):
    """rms noise per sample in LSB, from the SNR referred to a full-scale sine of 2**bits LSB peak to peak."""
    return 2 ** bits / (2 * math.sqrt(2)) * 10 ** (-snr_fs / 20)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ld_dho = density(L_DHO, DHO_RATES["DHO, one channel"])
    check("DHO one channel, density per full scale (plan Eq. 9: -138.0 dBFS/Hz)", ld_dho, -138.0, 0.05)
    check("DHO two channels (plan Section 3: -134.9 dBFS/Hz)", density(L_DHO, 625e6), -134.9, 0.05)
    check("DHO four channels (plan Section 3: -131.9 dBFS/Hz)", density(L_DHO, 312.5e6), -131.9, 0.05)
    check("Red Pitaya (plan Section 3: -141.9 dBFS/Hz)", density(L_RP, F_RP), -141.9, 0.05)
    check("DHO one channel, FWHM per full scale at 1 us (plan Eq. 3: 1.05e-4)",
          fwhm_per_fs(L_DHO, 1250e6), 1.05e-4, 0.005e-4)
    print("\nnoise per sample, noise ENOB, LSB rms, density, line relative to the DHO's one-channel mode:")
    rows = []
    for label, snr, fs, n_in in CONVERTERS:
        if snr is None:
            print(f"  {label}: no SNR entered yet")
            continue
        snr_fs = snr - AIN_DBFS
        l_fs = -snr_fs
        ld = density(l_fs, fs)
        ratio = 10 ** ((ld - ld_dho) / 20)
        enob = (snr_fs - 1.76) / 6.02
        rows.append((label, l_fs, ld, ratio))
        extra = f"; analog part alone {n_in} LSB rms" if n_in else ""
        print(f"  {label}: {l_fs:.1f} dBFS per sample, {enob:.2f} bits, {lsb_rms(snr_fs):.3f} LSB rms{extra}; "
              f"{ld:.1f} dBFS/Hz; line x{ratio:.3f}; FWHM/FS at 1 us {fwhm_per_fs(l_fs, fs):.3g}")
    for label, l_fs, fs in (("DHO, one channel", L_DHO, 1250e6), ("Red Pitaya", L_RP, F_RP)):
        snr_fs = -l_fs
        print(f"  {label}: {l_fs:.1f} dBFS per sample, {(snr_fs - 1.76) / 6.02:.2f} bits, "
              f"{lsb_rms(snr_fs, 14 if label == 'Red Pitaya' else 12):.2f} LSB rms of its own converter; "
              f"{density(l_fs, fs):.1f} dBFS/Hz; line x{10 ** ((density(l_fs, fs) - ld_dho) / 20):.3f}")
    snr_fs_min = AD9236_MIN_SNR - AIN_DBFS
    print(f"  AD9236 at 80 MSa/s with the minimum SNR over temperature: {density(-snr_fs_min, 80e6):.1f} dBFS/Hz, line "
          f"x{10 ** ((density(-snr_fs_min, 80e6) - ld_dho) / 20):.3f}")
    print("\nthe converter's share of the line at equal use of the range (plan Eq. 29 table), at 1 us and 4 us:")
    ratios = {label: ratio for label, _, _, ratio in rows}
    for name, s1, s4 in SHARES:
        r80, r20 = ratios["AD9236 at 80 MSa/s (DP5)"], ratios["AD9236 at 20 MSa/s (DP5's slow clock)"]
        print(f"  {name}: DHO {s1} / {s4} eV; DP5 at 80 MSa/s {s1 * r80:.1f} / {s4 * r80:.1f} eV; "
              f"at 20 MSa/s {s1 * r20:.1f} / {s4 * r20:.1f} eV")
    r80 = ratios["AD9236 at 80 MSa/s (DP5)"]
    for label, share in (("DHO", 12.7), ("DP5 at 80 MSa/s", 12.7 * r80)):
        grow = math.sqrt(FAST_SDD_LINE ** 2 + share ** 2) / FAST_SDD_LINE - 1
        print(f"  FAST SDD at 1 us, 126 eV: {label}'s share {share:.1f} eV adds {100 * grow:.2f} % in quadrature")
    check("AD9236: 0.28 LSB analog with quantization, SNR referred to full scale (data sheet Table 2: 71.4 dBFS)",
          20 * math.log10(2 ** 12 / (2 * math.sqrt(2)) / math.hypot(0.28, 1 / math.sqrt(12))), 71.4, 0.5)
    check("AD9235: 0.27 LSB analog with quantization, SNR referred to full scale (data sheet Table 4: 71.3 dBFS)",
          20 * math.log10(2 ** 12 / (2 * math.sqrt(2)) / math.hypot(0.27, 1 / math.sqrt(12))), 71.3, 0.5)
    snr_fs_min_35 = 70.0 - AIN_DBFS
    print(f"  AD9235-20 with the minimum SNR over temperature: {density(-snr_fs_min_35, 20e6):.1f} dBFS/Hz, line "
          f"x{10 ** ((density(-snr_fs_min_35, 20e6) - ld_dho) / 20):.3f}")
    print("\nthe Red Pitaya's converter alone, LTC2145-14 at 125 MSa/s (SNR given in dBFS):")
    ld_ltc = density(-LTC_SNR_FS, F_RP)
    ld_ltc_min = density(-LTC_SNR_FS_MIN, F_RP)
    ld_rp = density(L_RP, F_RP)
    ld_dp5 = density(-(AD9236_SNR_TYP - AIN_DBFS), 80e6)
    check("LTC2145-14: 1.25 LSB transition noise with quantization, SNR (data sheet p. 5: 73.1 dBFS)",
          20 * math.log10(2 ** 14 / (2 * math.sqrt(2)) / math.hypot(1.25, 1 / math.sqrt(12))), LTC_SNR_FS, 0.3)
    print(f"  -{LTC_SNR_FS} dBFS per sample, {(LTC_SNR_FS - 1.76) / 6.02:.2f} bits, {lsb_rms(LTC_SNR_FS, 14):.2f} LSB "
          f"rms of 14 bits; {ld_ltc:.1f} dBFS/Hz ({ld_ltc_min:.1f} at the minimum); line x{10 ** ((ld_ltc - ld_dho) / 20):.3f}"
          f" of the DHO's, x{10 ** ((ld_ltc - ld_dp5) / 20):.3f} of the DP5's at 80 MSa/s")
    print(f"  the board measured: 3.5 codes against {lsb_rms(LTC_SNR_FS, 14):.2f}, x{3.5 / lsb_rms(LTC_SNR_FS, 14):.2f}"
          f" ({20 * math.log10(3.5 / lsb_rms(LTC_SNR_FS, 14)):.1f} dB); by the 0.45 mV reading {ld_rp - ld_ltc:.1f} dB "
          f"above the converter")
    gap = (-L_DHO) - (AD9236_SNR_TYP - AIN_DBFS)
    print(f"\nper sample the DHO is {-gap:.1f} dB noisier than the AD9236; its rate gives back "
          f"{10 * math.log10(1250 / 80):.1f} dB against 80 MSa/s and {10 * math.log10(1250 / 20):.1f} dB against 20")


if __name__ == "__main__":
    main()
