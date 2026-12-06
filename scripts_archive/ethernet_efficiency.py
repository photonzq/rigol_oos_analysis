"""How much of the scope's 100 Mbit/s Ethernet a stream can use, by payload type; numbers of
DDC_and_hires_implementation_plan.md, Section 4 (Eq. 13), "Getting the most out of Ethernet".

A frame with p bytes of payload occupies p + 38 bytes on the wire (preamble and start delimiter 8, header 14, frame
check 4, inter-frame gap 12), so the payload rate is G = 12.5 MB/s x p / (MTU + 38). Prints that for TCP with and
without timestamps, UDP, raw frames with an own EtherType, and jumbo frames; the 10 Mbit/s case; the Wi-Fi 6 stick
OOS measured (ADR 0027 in the OOS snapshot); and what each rate carries in complex samples at 16, 12 and 8 bits.
"""

WIRE = 100e6 / 8  # bytes per second
OVERHEAD = 8 + 14 + 4 + 12
MIB = 2 ** 20


def rate(payload, mtu=1500, wire=WIRE):
    return wire * payload / (mtu + OVERHEAD)


def main():
    cases = [
        ("TCP with timestamps (IP 20 + TCP 20 + options 12)", 1500 - 52, 1500),
        ("TCP without timestamps", 1500 - 40, 1500),
        ("UDP (IP 20 + UDP 8)", 1500 - 28, 1500),
        ("raw Ethernet frames, own EtherType", 1500, 1500),
        ("jumbo frames of 9000 B, TCP with timestamps", 9000 - 52, 9000),
        ("jumbo frames of 9000 B, UDP", 9000 - 28, 9000),
    ]
    print("| Payload | p | eta | rate |")
    for name, p, mtu in cases:
        eta = p / (mtu + OVERHEAD)
        print(f"| {name} | {p} of {mtu + OVERHEAD} B | {100 * eta:.1f} % | {rate(p, mtu) / 1e6:.2f} MB/s |")
    print(f"measured over SSH: 11.7 MB/s = {100 * 11.7e6 / rate(1448):.1f} % of the TCP ceiling")
    print(f"at 10 Mbit/s: {rate(1448, wire=10e6 / 8) / 1e6:.2f} MB/s")
    wifi = 80 * MIB / 8
    print(f"Wi-Fi 6 stick, 80 MiB in 8 s: {wifi / 1e6:.1f} MB/s = {8 * wifi / 1e6:.0f} Mbit/s")
    for g in (11.7e6, rate(1500)):
        cells = [f"{lab}: {g / b / 1e6:.2f} MSa/s ({0.8 * g / b / 1e6:.2f} MHz)"
                 for lab, b in (("16+16 bit", 4), ("12+12 bit packed", 3), ("8+8 bit", 2))]
        print(f"at {g / 1e6:.2f} MB/s: " + "; ".join(cells))


if __name__ == "__main__":
    main()
