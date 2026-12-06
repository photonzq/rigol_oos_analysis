"""Numbers of the main note's Section 5.9 (a DDS on the generator's DAC), plain arithmetic.

Frequency step of a 48-bit phase accumulator at the 156.25 MHz fabric clock (Eq. 28) and of the stock 52-bit one,
table-limited spur level for 13- and 14-bit phase addressing, the ideal SNR of a 14-bit DAC, the highest practical
output (0.4 f_clk) and the image of a 60 MHz output, the DAC's hold droop at 20 and 60 MHz, the block RAM of a
16,384 x 16-bit arbitrary table and of the stock tables, the latency of a 40-cycle pipeline, the duration of a
200-point stepped sweep, and the step of a 250 MHz DDS on the MHO900.
"""

import math

F_CLK = 156.25e6  # fabric and DAC clock of the DHO's generator path
BRAM_BITS = 36864


def droop_db(f):
    """Zero-order-hold droop |sinc(pi f / f_clk)| in dB."""
    x = math.pi * f / F_CLK
    return 20 * math.log10(abs(math.sin(x) / x))


def main():
    print(f"Frequency step, 48-bit accumulator (Eq. 28): {F_CLK / 2 ** 48:.2e} Hz; 52-bit (stock): {F_CLK / 2 ** 52:.2e} Hz")
    print(f"Table-limited spurs, about 6.02 P dB: P = 13 -> {6.02 * 13:.1f} dB, P = 14 -> {6.02 * 14:.1f} dB")
    print(f"Ideal SNR of a 14-bit DAC, 6.02 B + 1.76: {6.02 * 14 + 1.76:.1f} dB")
    print(f"Highest practical output 0.4 f_clk: {0.4 * F_CLK / 1e6:.1f} MHz; image of a 60 MHz output at "
          f"{(F_CLK - 60e6) / 1e6:.2f} MHz")
    print(f"Hold droop: 20 MHz {droop_db(20e6):.2f} dB, 60 MHz {droop_db(60e6):.2f} dB")
    print(f"Arbitrary table 16,384 x 16 bit: {16384 * 16:,} bit = {16384 * 16 / BRAM_BITS:.1f} BRAM36")
    print(f"Stock tables 8192 x 16 + 4096 x 16 bit: {(8192 + 4096) * 16 / BRAM_BITS:.1f} BRAM36")
    print(f"Latency of 40 cycles: {40 / F_CLK * 1e9:.0f} ns")
    print(f"Stepped sweep of 200 points at 1 ms + 0.2 ms each: {200 * 1.2e-3:.2f} s")
    print(f"MHO900, 250 MHz DDS, 48-bit step: {250e6 / 2 ** 48:.2e} Hz")


if __name__ == "__main__":
    main()
