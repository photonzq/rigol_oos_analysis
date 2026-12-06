"""Waveform rate of the MCA's pulse snapshot with persistence (MCA_implementation_plan.md, Section 6, "Persistence in
the preview").

Counts, for the designs V1-V5 of that part:
  - the snapshots a second that the gateware can take at an input rate n: a host-armed snapshot (V1), a record that
    re-arms itself with one buffer (dead time two windows) or with two buffers (dead time one window) (V2), and an
    FPGA hit map fed at one deposit per clock (V3);
  - the bytes a second on the link, for one channel packed four samples to a 64-bit word and for all four channels;
  - the scattered increments a second that OOS's deposit workers would need, against the rate r_s of one core that has
    not been measured (RTSA plan Section 10), as a condition;
  - the GPU's per-frame upload of a phosphor map, which does not depend on the waveform rate;
  - the counts a map cell gathers under persistence, against 16-bit cells.

Inputs: the 156.25 MHz clock and the 512-clock record of P3; OOS's phosphor maps of 970 x 448 cells per channel and
its 30 frames a second (RTSA plan Section 7; main note Section 5.15); register writes of 60-70 us under OOS
(Own_images_organisation_plan.md, Section 7); the PCIe rates the maintainer measured, 575 MiB/s on two lanes and
752 MiB/s on four (main note Section 5.3); the stock frames of Step 0 (MCA plan Eq. 22). Checks print value, reference,
error and tolerance. Usage: python mca_preview_rate.py
"""

F_CLK = 156.25e6
W_CLOCKS = 512
W = W_CLOCKS / F_CLK
COLS, ROWS = 970, 448
FPS = 30
REG_WRITE = 65e-6
HEADER = 32                    # bytes, the formatter's header per packet (an allowance)
PCIE_X2, PCIE_X4 = 575 * 2 ** 20, 752 * 2 ** 20
RESULTS = []


def check(name, value, reference, tol):
    err = value - reference
    ok = abs(err) <= tol
    RESULTS.append(ok)
    print(f"CHECK {name}: value {value:.6g}, reference {reference:.6g}, error {err:+.3g}, tolerance {tol:.3g} -> "
          f"{'pass' if ok else 'FAIL'}")


def taken(n, dead):
    """Snapshots a second at a Poisson input rate n with a non-extending dead time `dead` after each snapshot."""
    return n / (1 + n * dead)


def main():
    print(f"window W = {W_CLOCKS} clocks = {W * 1e6:.3f} us; 1/W = {1 / W / 1e3:.1f} k/s, 1/(2W) = {1 / (2 * W) / 1e3:.1f} k/s")
    print("\nV1, armed by the host for each snapshot: at most 1 / register write =",
          f"{1 / REG_WRITE / 1e3:.1f} k/s, before any time of the host's own")
    print("\nV2, re-arming itself; one buffer (dead 2W) and two buffers (dead W):")
    for n in (1e3, 1e4, 3e4, 1e5):
        print(f"  n = {n:.0e}/s: one buffer {taken(n, 2 * W):,.0f}/s, two buffers {taken(n, W):,.0f}/s "
              f"({taken(n, W) / n * 100:.1f} %)")
    check("V2 with two buffers at 10 k/s, snapshots per second", taken(1e4, W), 9683, 1)
    check("V2 with two buffers at 100 k/s, snapshots per second", taken(1e5, W), 75320, 1)
    check("V2 with one buffer at 100 k/s, snapshots per second", taken(1e5, 2 * W), 60410, 1)
    b1 = W_CLOCKS * 2 + HEADER
    b4 = W_CLOCKS * 8 + HEADER
    print(f"\nlink: {b1} B per snapshot of one channel, {b4} B of four")
    for n in (1e4, 1e5):
        s = taken(n, W)
        print(f"  n = {n:.0e}/s: one channel {s * b1 / 1e6:.1f} MB/s, four {s * b4 / 1e6:.1f} MB/s")
    print(f"  at 1/W: one channel {b1 / W / 2 ** 20:.0f} MiB/s, four {b4 / W / 2 ** 20:.0f} MiB/s; "
          f"four channels fit {PCIE_X4 / b4 / 1e3:.0f} k/s on four lanes, {PCIE_X2 / b4 / 1e3:.0f} k/s on two")
    h_rows = 0.9 * ROWS
    u_vec = COLS + 2 * h_rows
    u_pts = W_CLOCKS
    print(f"\nhost deposits per snapshot: vector mode {u_vec:.0f} (970 columns + rise and fall of a pulse of "
          f"{h_rows:.0f} rows), point mode {u_pts}")
    check("increments per snapshot, vector mode, full-height pulse", u_vec, 1776.4, 0.1)
    for n, cores in ((1e4, 1), (1e5, 1), (1e5, 4)):
        s = taken(n, W)
        need = s * u_vec / (0.5 * cores)
        print(f"  n = {n:.0e}/s, {cores} core(s) at half load: r_s >= {need / 1e6:.1f} million increments/s "
              f"(point mode {s * u_pts / (0.5 * cores) / 1e6:.1f})")
    check("r_s needed at 10 k/s on one core at half load, millions per second", taken(1e4, W) * u_vec / 0.5 / 1e6,
          34.4, 0.1)
    check("r_s needed at 100 k/s on four cores at half load, millions per second",
          taken(1e5, W) * u_vec / 2.0 / 1e6, 66.9, 0.1)
    up = COLS * ROWS * 2
    print(f"\nGPU: one map {up / 1e3:.0f} kB per frame, {up * FPS / 1e6:.0f} MB/s at {FPS} frames a second, "
          f"whatever the waveform rate")
    print(f"\nV3, FPGA hit map at one deposit per clock: point mode {F_CLK / u_pts / 1e3:.0f} k snapshots/s "
          f"of {W_CLOCKS} samples, {F_CLK / 128 / 1e3:.0f} k/s of 128 samples; the host reads the map per frame")
    for tau in (0.1, 0.5, 2.0):
        print(f"  persistence {tau} s at 10 k/s: a cell on every waveform's path holds {taken(1e4, W) * tau:,.0f} "
              f"counts (16-bit cells hold 65,535)")
    print("\nV5, stock frames of Step 0 (MCA plan Eq. 22): 4,520/s at 10 k/s with 12.8 us frames, 7,630/s at 10 k/s and "
          "24,353/s at 100 k/s with 3.2 us frames")
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")


if __name__ == "__main__":
    main()
