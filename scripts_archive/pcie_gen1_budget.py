"""PCIe Gen1 (2.5 GT/s) ceilings for the DHO's FPGA-to-RK3399 link, against the rates measured at 5 GT/s.

Linux commit 84d08ff902f1 limits the RK3399's PCIe controller to 2.5 GT/s, and OOS issue #769 proposes the same
for the DHO device tree with four lanes kept. This prints, for x2 and x4:
  - the raw rate per direction with 8b/10b coding,
  - the payload ceiling of posted writes with 128-byte payloads, the maximum both ends are set to (main note
    Section 5.5), and 20-28 bytes per TLP: framing (2), sequence number (2), a 3DW or 4DW header (12 or 16),
    LCRC (4) and an optional ECRC (4), before acknowledgement and flow-control packets;
  - the same with 256-byte payloads and 24 bytes per TLP, which needs a larger maximum payload than the stock set-up;
  - the rates measured at 5 GT/s (575 MiB/s on x2, 752 MiB/s on x4) against those ceilings,
  - the ceilings in 8-byte tags per second, and the elastic FIFO's fill time against them.
Used by the RTSA, organisation and time-tagging plans and the main note's Section 5.7.
"""

GT_GEN1 = 2.5e9          # transfers per second per lane
CODING = 8 / 10          # 8b/10b
MIB = 2**20
MEASURED_MIB = {2: 575, 4: 752}   # measured at 5 GT/s with the maintainer's test images
TAG = 8                  # bytes per tag
F_CLK = 156.25e6         # merger: one tag per clock
FIFO = 1024              # elastic FIFO depth in tags
CASES = [(128, 28), (128, 24), (128, 20), (256, 24)]  # (payload bytes, overhead bytes per TLP)


def main():
    lane = GT_GEN1 * CODING / 8
    print(f"Gen1 lane: {lane/1e6:.1f} MB/s per direction")
    for n in (2, 4):
        raw = n * lane
        meas = MEASURED_MIB[n] * MIB
        print(f"\nx{n}: raw {raw/1e6:.1f} MB/s; measured at 5 GT/s {MEASURED_MIB[n]} MiB/s = {meas/1e6:.1f} MB/s "
              f"= {100*meas/raw:.1f} % of the Gen1 raw rate")
        for p, oh in CASES:
            eff = p / (p + oh)
            ceil = raw * eff
            tags = ceil / TAG
            fill = FIFO / (F_CLK - tags) if F_CLK > tags else float('inf')
            print(f"  payload {p} B, overhead {oh} B: efficiency {100*eff:.1f} %, ceiling {ceil/1e6:.1f} MB/s "
                  f"= {ceil/MIB:.1f} MiB/s; margin over measured {100*(ceil/meas-1):+.1f} %; "
                  f"{tags/1e6:.1f} M tags/s; FIFO fills in {fill*1e6:.1f} us")


if __name__ == "__main__":
    main()
