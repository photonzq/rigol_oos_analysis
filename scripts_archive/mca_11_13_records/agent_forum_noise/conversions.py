"""Convert reported rms noise values to white-equivalent densities, and fit 1/f corners.

All numbers are in SI units. Printed densities in nV/rtHz.
"""
import math

def dens(v_uV, bn_MHz):
    return v_uV * 1e-6 / math.sqrt(bn_MHz * 1e6) * 1e9

def dbv(d_nV):
    return 20 * math.log10(d_nV * 1e-9)

print('TheoB -170 dBV/rtHz ->', 10 ** (-170 / 20) * 1e9, 'nV/rtHz')
print('TheoB -164 dBV/rtHz ->', 10 ** (-164 / 20) * 1e9)
print('TheoB -129 dBV/rtHz ->', 10 ** (-129 / 20) * 1e9)
print('TheoB -144 dBV/rtHz ->', 10 ** (-144 / 20) * 1e9)
print('aliasing check 3.162 nV * sqrt(268/0.625) =', 3.162 * math.sqrt(268 / 0.625), 'nV ->', dbv(3.162 * math.sqrt(268 / 0.625)), 'dBV')
print('rms check 3.162 nV * sqrt(268 MHz) =', 3.162e-9 * math.sqrt(268e6) * 1e6, 'uV')

rows = [
    ('Fungus 50R 1ms/div 100MHz option', 38.8, (200, 240)),
    ('Fungus open 1us/div full CH2 70MHz opt', 39.2, (150, 160)),
    ('Fungus open 1us/div full CH2 100MHz opt', 40.7, (200, 240)),
    ('Martin72 50R 1us/div full (200M hack)', 38.4, (200, 250)),
    ('Martin72 50R 1us/div 20MHz', 22.4, (31.4, 38)),
    ('Martin72 50R 10ms/div 20MHz', 23.5, (31.4, 38)),
    ('iMo 804 stock 50R BW off', 37.2, (130, 160)),
    ('iMo 804 stock 50R 20MHz', 24.3, (31.4, 38)),
    ('iMo 824 mod 50R BW off', 49.4, (240, 268)),
    ('iMo 824 mod 50R 20MHz', 24.1, (31.4, 38)),
    ('AndyBig 824 mod 50R BW off', 48.5, (240, 268)),
    ('AndyBig 824 mod 50R 20MHz', 22.6, (31.4, 38)),
    ('TurboTom 50R CH4 100ms/div', 49.4, (240, 268)),
    ('rpro 200uV/div 20MHz 50R', 23.0, (31.4, 38)),
    ('faveri97 DHO914S 200uV/div 50R', 21.0, (31.4, 38)),
    ('norbert 100uV/div 20MHz 5us window', 15.8, (31.4, 38)),
    ('norbert 5 MHz AFE filter', 9.0, (7.85, 7.85)),
    ('DHO4000 DS 18 uV 20MHz', 18.0, (21, 31.4)),
    ('DHO4000 DS 1mV/div 200MHz model', 56.0, (240, 300)),
    ('DHO4000 DS 500uV/div 250MHz limit', 72.0, (260, 390)),
    ('DHO4000 DS 1mV/div 800MHz model', 117.0, (900, 1000)),
    ('Dave HDO4000 50R 20MHz', 17.8, (21, 31.4)),
    ('Dave HDO4000 50R full (240MHz)', 55.0, (240, 290)),
    ('faveri97 MHO98 50R 20MHz', 26.2, (21, 31.4)),
    ('faveri97 MHO98 50R 250MHz', 51.0, (260, 280)),
    ('faveri97 MHO98 50R full', 120.3, (1000, 1100)),
    ('DHO1000 DS 1mV/div 70MHz (1M)', 64.0, (84, 130)),
    ('DHO1000 DS 1mV/div 200MHz (1M)', 77.0, (240, 260)),
]
for name, v, (b1, b2) in rows:
    print('%-42s %7.1f uV  B_n %6.1f-%6.1f MHz -> %4.2f-%4.2f nV/rtHz' % (name, v, b1, b2, dens(v, b2), dens(v, b1)))

# open-input plateau model (TheoB): e0 = 355 nV/rtHz, single-pole corner fp
e0, fp = 355e-9, 14e3
def plateau_rms(flo):
    return math.sqrt(e0 ** 2 * fp * (math.pi / 2 - math.atan(flo / fp))) * 1e6
for T in (10e-6, 100e-6, 1e-3, 10e-3, 200e-6):
    flo = 0.44 / T
    print('open-input plateau rms above f_lo=%.0f Hz (window %.0e s): %.1f uV' % (flo, T, plateau_rms(flo)))

# Martin72 open-input sweep fit: white W from the 10 us point
meas = {10e-6: 40.946, 100e-6: 58.075, 1e-3: 62.672, 10e-3: 64.472, 100e-3: 65.422, 1.0: 65.560}
W2 = 40.946 ** 2 - plateau_rms(0.44 / 10e-6) ** 2
print('Martin72 fitted white part W =', math.sqrt(W2), 'uV')
for T, v in meas.items():
    pred = math.sqrt(W2 + plateau_rms(0.44 / T) ** 2)
    print('  window %.0e s: measured %.1f uV, model (white + plateau only) %.1f uV' % (T, v, pred))

# 1/f corner from Martin72 50R 20 MHz LF increment
lf2 = (23.54e-6) ** 2 - (22.39e-6) ** 2
for ew in (2.5e-9, 3.162e-9, 3.8e-9):
    fc = lf2 / (ew ** 2 * math.log(0.44 / 10e-6 / (0.44 / 0.1)))
    print('Martin72 LF increment %.2f uV, e_w=%.2f nV -> f_c = %.0f kHz' % (math.sqrt(lf2) * 1e6, ew * 1e9, fc / 1e3))

# TheoB 50R LF plot: total density at f, aliased floor 65.5 nV, white 3.162 nV
floor = 3.162e-9 * math.sqrt(268 / 0.625)
for f, d_dbv in ((700, -136.5), (1000, -139.5), (2000, -142.0), (3000, -142.8)):
    tot = 10 ** (d_dbv / 20)
    fl = math.sqrt(max(tot ** 2 - floor ** 2, 0))
    fc = f * (fl / 3.162e-9) ** 2
    print('TheoB 50R LF: f=%5d Hz total %.1f nV flicker %.1f nV -> f_c = %.0f kHz' % (f, tot * 1e9, fl * 1e9, fc / 1e3))
for f, d in ((1.25, 2.1e-6), (10, 0.6e-6)):
    print('TheoB 50R raw bins: f=%.2f Hz density %.2f uV -> f_c = %.0f kHz' % (f, d * 1e6, f * (d / 3.162e-9) ** 2 / 1e3))
# smoothed-window check at 0.625 MHz centre (window 0..1.25 MHz from 1.25 kHz)
for fc in (0.3e6, 0.5e6, 0.7e6):
    avg = 1 + fc * math.log(1.25e6 / 1.25e3) / 1.25e6
    print('boxcar-averaged excess at 0.625 MHz for f_c=%.1f MHz: %.2f dB above white -> %.1f dBV' % (fc / 1e6, 10 * math.log10(avg), -170 + 10 * math.log10(avg)))

# maxwell3e10 HDO4000 50R readings (white 4 nV)
for f, d in ((1e3, 22e-9), (3e3, 9.8e-9), (10e3, 6.8e-9), (30e3, 5.3e-9), (100e3, 4.4e-9)):
    fl = math.sqrt(d ** 2 - 16e-18)
    print('HDO4000 50R: f=%6.0f Hz total %.1f nV -> f_c = %.1f kHz' % (f, d * 1e9, f * (fl / 4e-9) ** 2 / 1e3))

# DHO1000 / DHO4000 table entries in dBFS (full-scale sine rms = 8.74 div * V/div / (2*sqrt2))
for name, vdiv, vr in (('DHO1000 100mV/div 70MHz', 0.1, 974e-6), ('DHO1000 1V/div 70MHz', 1.0, 4.3e-3), ('DHO1000 1V/div 200MHz', 1.0, 7.9e-3),
                       ('Fungus 1V/div 20MHz', 1.0, 4.74e-3), ('Fungus 1V/div full', 1.0, 5.38e-3), ('Fungus 50mV/div 20MHz', 0.05, 195.5e-6), ('Fungus 50mV/div full', 0.05, 210e-6),
                       ('DHO1000 10mV/div 70MHz', 0.01, 76e-6)):
    fs = 8.74 * vdiv / (2 * math.sqrt(2))
    print('%-26s %.1f dBFS' % (name, 20 * math.log10(vr / fs)))
