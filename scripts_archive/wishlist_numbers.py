"""Numbers of the main note's Section 5.12 (the Red Pitaya / Moku / Zurich wishlist), plain arithmetic.

Loop crossover of an integrating loop with delay tau at 45 degrees of phase margin (Eq. 43), the white phase-noise
floor from the measured N_FS (Eq. 44) and the conversion of the Red Pitaya figures from dBrad^2/Hz, the I/Q sample
rate the USB and Ethernet paths carry (Eq. 45), the block RAM of a 16,384-bin histogram (Eq. 46), the noise in an
SSB channel (Eq. 47), the cross-spectrum gain (Eq. 48), the phase of 50 ps rms jitter at 50 MHz, the I/Q rates of
the measured link speeds, and an eight-receiver SDR stream.
"""

import math

F_S = 1.25e9
N_FS = -49.2  # dBFS, main note Eq. (33)


def main():
    for tau in (0.2e-6, 0.3e-6, 0.5e-6, 0.565e-6, 1e-6, 1.5e-6):
        print(f"Eq. 43: tau {tau * 1e6:.3f} us -> f_c = 1/(8 tau) = {1 / (8 * tau) / 1e3:.0f} kHz")
    print(f"Eq. 44: white phase noise {10 ** (N_FS / 20) / math.sqrt(F_S / 2) * 1e6:.2f} urad/rtHz")
    for dbrad in (-148, -105):
        print(f"  {dbrad} dBrad^2/Hz = {10 ** (dbrad / 20) * 1e6:.2f} urad/rtHz")
    for name, rate in (("USBTMC 14.4 MB/s", 14.4e6), ("Ethernet 11.7 MB/s", 11.7e6)):
        print(f"Eq. 45: {name} / 4 B = {rate / 4 / 1e6:.1f} MSa/s complex")
    # Eq. 46 in primitives: in every shape a BRAM36 holds at most 1,024 counters of 32 bits, or 512 sums of
    # 64 bits (UG473 v1.14, p. 11, p. 12 and Tables 1-13 and 1-14)
    print(f"Eq. 46: ceil(16,384 / 1024) x 32/32 = {math.ceil(16384 / 1024) * 32 // 32} BRAM36; "
          f"bits alone {16384 * 32 / 36864:.1f}, not reachable")
    # split across shapes: 27 bits in 4K x 9 (4 primitives per 9 bits at 16k bins), 5 bits in 16K x 2, 16K x 2
    # and 32K x 1 (one primitive each); no mix does better, since only 9-bit slices use the parity bits
    print(f"Eq. 46: split 27 + 5 bits -> {3 * math.ceil(16384 / 4096) + 3} BRAM36, the least possible")
    print(f"Eq. 46: 1,024 sums of 64 bit -> {math.ceil(1024 / 1024) * 64 // 32} BRAM36 (Figure 99)")
    b = 2400
    print(f"Eq. 47: {N_FS} - {10 * math.log10(F_S / 2):.1f} + {10 * math.log10(b):.1f} = "
          f"{N_FS - 10 * math.log10(F_S / 2) + 10 * math.log10(b):.1f} dBFS in {b} Hz")
    for m in (1e2, 1e4, 1e6):
        print(f"Eq. 48: M = {m:.0e} -> {5 * math.log10(m):.0f} dB")
    print(f"50 ps rms at 50 MHz: {2 * math.pi * 50e6 * 50e-12 * 1e3:.1f} mrad")
    for name, rate in (("LAN 11.8 MB/s", 11.8e6), ("USBTMC 14.4 MB/s", 14.4e6), ("USB 2 GbE 35 MB/s", 35e6),
                       ("PCIe own x2 575 MiB/s", 575 * 2 ** 20), ("PCIe own x4 752 MiB/s", 752 * 2 ** 20)):
        print(f"{name}: {rate / 4 / 1e6:.1f} MSa/s at 2 x 16 bit, {rate / 6 / 1e6:.1f} MSa/s at 2 x 24 bit")
    print(f"Eight receivers at 192 kSa/s and 6 B: {8 * 192e3 * 6 / 1e6:.1f} MB/s")


if __name__ == "__main__":
    main()
