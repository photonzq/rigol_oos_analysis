"""Effective bits of one channel decimated from 1.25 GSa/s to 100 MSa/s, for the main note's Section 5.14 paragraph
"One channel at 100 MSa/s". Pure arithmetic on measured inputs; no files, no network.

Inputs, all from the notes:
- 49.2 dB: SNR of a full-scale sine per sample, one channel at 1.25 GSa/s (main note Sections 5.10 and 5.13, Eq. 33);
  Section 5.13 brackets 49-54 dB over its cases.
- Harmonics -49.1 and -49.5 dBc at 1 and 10 MHz on 0.25 V/div, with the built-in generator (Section 5.10 table).
- Noise -35.3 dBc with a 50 MHz sine at -2.7 dBFS (Section 5.10 table), read as about 50 ps rms of jitter.
- 1 mV/div: 3.16 nV/rtHz white, 1/f corner 0.57 MHz, 52.2 uV rms per sample, full-scale sine 3.090 mV rms
  (MCA_implementation_plan.md, Section 2).
White noise is assumed throughout, as in Eq. (33); ENOB = (SNR - 1.76)/6.02.
"""

import math

SNR1 = 49.2            # dB, full-scale sine against the noise of one sample
FS = 1.25e9            # Sa/s, one-channel mode


def enob(snr_db):
    return (snr_db - 1.76) / 6.02


def gain(band_hz):
    """Processing gain of a filter that keeps white noise from 0 to band_hz out of 0 to FS/2."""
    return 10 * math.log10(FS / (2 * band_hz))


print(f"per sample: SNR {SNR1:.1f} dB, ENOB {enob(SNR1):.2f}")
for band, label in [(50e6, "100 MSa/s, whole Nyquist band of 50 MHz"), (40e6, "100 MSa/s, passband to 0.4 f_out = 40 MHz")]:
    s = SNR1 + gain(band)
    print(f"{label}: gain {gain(band):.2f} dB, SNR {s:.2f} dB, ENOB {enob(s):.2f}")
print(f"bits gained, 1/2 log2(12.5) = {0.5 * math.log2(12.5):.3f}")
for s1 in (49.0, 54.0):
    print(f"per-sample SNR {s1} dB -> at 100 MSa/s ENOB {enob(s1 + gain(50e6)):.2f}")
for r in (8, 12, 16):
    print(f"boxcar R = {r}: {1250 / r:.2f} MSa/s, ENOB {enob(SNR1 + 10 * math.log10(r)):.2f}")

noise_100 = 10 ** (-(SNR1 + gain(50e6)) / 10)          # filtered noise, relative to a full-scale sine
for h in (-49.1, -49.5):
    sinad = -10 * math.log10(10 ** (h / 10) + noise_100)
    print(f"harmonics {h} dBc in the band: SINAD {sinad:.2f} dB, ENOB {enob(sinad):.2f}")

n50 = -35.3 - 2.7 - gain(50e6)                          # dBFS, if the 50 MHz noise is broadband
print(f"50 MHz sine at -2.7 dBFS: noise {-35.3 - 2.7:.1f} dBFS per sample, {n50:.1f} dBFS filtered, "
      f"SNR {-n50 - 2.7:.1f} dB, ENOB {enob(-n50 - 2.7):.2f}")

sw, fc, sine_1mv = (3.16e-9) ** 2, 0.57e6, 3.090e-3
white = math.sqrt(sw * 50e6)
with_flicker = math.sqrt(sw * 50e6 + sw * fc * math.log(50e6 / 1e3))   # 1/f part from 1 kHz up
for v, label in [(white, "white part only"), (with_flicker, "with the 1/f part from 1 kHz")]:
    s = 20 * math.log10(sine_1mv / v)
    print(f"1 mV/div, {label}: {v * 1e6:.1f} uV in 50 MHz, SNR {s:.1f} dB, ENOB {enob(s):.2f}")
print(f"1 mV/div per sample: SNR 35.4 dB, ENOB {enob(35.4):.2f}")

conv = 3.090 * 10 ** (-SNR1 / 20) / math.sqrt(12.5)    # converter noise in 50 MHz, in units of V_div
print(f"converter noise in 50 MHz: {conv * 1e3:.2f}e-3 V_div; equals {white * 1e6:.1f} uV at {white / conv * 1e3:.1f} mV/div")
limit = white / (conv * math.sqrt(10 ** (0.1 * 6.02 / 10) - 1))
print(f"within 0.1 bit of the converter-limited figure from {limit * 1e3:.1f} mV/div up")
for vd in (2e-3, 5e-3, 10e-3, 20e-3):
    total = math.hypot(conv * vd, white)
    s = 20 * math.log10(3.090 * vd / total)
    print(f"{vd * 1e3:.0f} mV/div: {total * 1e6:.1f} uV, SNR {s:.1f} dB, ENOB {enob(s):.2f}")

# Where the harmonics of a full-scale in-band sine overtake the filtered noise, if they sit at the HDO4000's level in
# the ENOB post's plotted spectrum at 2 V full scale (read with read_post_spectra.py; same ADC, different front end):
# THD over the second to fifth harmonic of 10 MHz, the ones inside a 50 MHz band, -72.0 dBc; the largest, -73.2 dBc.
for H, label in ((-72.0, "THD of H2-H5"), (-73.2, "largest harmonic alone")):
    noise_100 = -(SNR1 + gain(50e6))
    share = 10 ** (noise_100 / 10) / (10 ** (noise_100 / 10) + 10 ** (H / 10))
    sinad = -10 * math.log10(10 ** (noise_100 / 10) + 10 ** (H / 10))
    print(f"{label}, {H} dBc: at 100 MSa/s SINAD {sinad:.2f} dB, ENOB {enob(sinad):.2f}, noise share {share:.1%}")
    b_cross = FS / 2 / 10 ** ((-H - SNR1) / 10)             # band where the filtered noise equals the harmonics
    s_cross = -10 * math.log10(2 * 10 ** (H / 10))
    print(f"  noise equals the harmonics in a band of {b_cross / 1e6:.2f} MHz (output {2 * b_cross / 1e6:.2f} MSa/s for "
          f"the whole Nyquist band): SINAD {s_cross:.1f} dB, ENOB {enob(s_cross):.2f}; ceiling {enob(-H):.2f} bits")
    for r in (256, 4096, 65536):
        n = -(SNR1 + 10 * math.log10(r))
        s2 = -10 * math.log10(10 ** (n / 10) + 10 ** (H / 10))
        print(f"  boxcar R = {r}: noise-only ENOB {enob(-n):5.2f}, full-scale sine with in-band harmonics {enob(s2):5.2f}")
