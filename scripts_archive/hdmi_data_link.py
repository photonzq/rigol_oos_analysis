"""HDMI as a data output of the DHO800/900: payload rates of the RK3399's HDMI port into a USB 3 capture stick
(MacroSilicon MS2130, the device hsdaoh uses) and into a lossless RGB capture device, and what each rate carries.

Inputs: video timings (CEA-861 1080p60: 2200 x 1125 total at 148.5 MHz; hsdaoh's reduced blanking: 62 pixels of
horizontal and 4 lines of vertical blanking, Markgraf, OsmoDevCon 2024 slides, "Frame format"); the MS2130's limits
(USB output fixed to 4:2:2 YUV, 16 bit per pixel; at most 4K at 18 frames per second, 298.5 MB/s; same slides);
hsdaoh's measured rates from FPGAs (102-184 MB/s, same slides, "Benchmark"); the DHO's other ports (main note
Section 5.7: Ethernet 11.7 MB/s measured, rear USB 14.4 MB/s measured).
"""

W, H, FPS = 1920, 1080, 60


def main():
    pix = W * H * FPS
    print(f"Active pixels at 1080p60: {pix / 1e6:.1f} Mpixel/s")
    for name, htot, vtot in (("CEA-861 1080p60", 2200, 1125), ("hsdaoh blanking (62 px, 4 lines)", W + 62, H + 4)):
        print(f"  {name}: pixel clock {htot * vtot * FPS / 1e6:.1f} MHz, active share {W * H / (htot * vtot):.1%}")
    status_px = 8  # status pixels at the end of each line (payload length, magic, counter, checksum), an assumption
    eff = (W - status_px) / W
    cases = [
        ("gray only, R = G = B (8 bit per pixel)", 1),
        ("MS2130 forced to 4:2:2 (16 bit per pixel: G -> Y, R -> C)", 2),
        ("lossless RGB 4:4:4 capture (24 bit per pixel)", 3),
    ]
    rates = {}
    print(f"\nPayload at 1080p60, {status_px} status pixels per line ({1 - eff:.2%}):")
    for name, b in cases:
        r = pix * b * eff
        rates[b] = r
        print(f"  {name}: {r / 1e6:.0f} MB/s")
    print(f"  4K at 18 frames/s, the MS2130's limit: {3840 * 2160 * 2 * 18 / 1e6:.1f} MB/s; "
          f"4K30 RGB (HDMI 1.4, 297 MHz): {3840 * 2160 * 3 * 30 / 1e6:.0f} MB/s")
    r = rates[2]
    print(f"\nWhat {r / 1e6:.0f} MB/s carries:")
    for name, bytes_per in (("real samples, 16 bit", 2), ("real samples, 12 bit packed", 1.5),
                            ("complex 16+16 bit", 4), ("complex 12+12 bit packed", 3)):
        s = r / bytes_per
        print(f"  {name}: {s / 1e6:.0f} MSa/s" + (f" (band ~{0.8 * s / 1e6:.0f} MHz)" if "complex" in name else ""))
    print(f"  the RTSA plan's I/Q at R_tot = 16 (78.125 MS/s complex): 16+16 bit {78.125e6 * 4 / 1e6:.1f} MB/s, "
          f"12+12 bit {78.125e6 * 3 / 1e6:.1f} MB/s = {78.125e6 * 3 / r:.0%} of the link")
    print(f"  two channels at 40 MSa/s, 16 bit (stock-FPGA records with the 20 MHz limit): {2 * 40e6 * 2 / 1e6:.0f} MB/s")
    for name, g in (("Ethernet, measured", 11.7e6), ("rear USB, measured", 14.4e6), ("Wi-Fi 6 stick, measured", 10.5e6)):
        print(f"  against {name} {g / 1e6:.1f} MB/s: x{r / g:.0f} (gray only: x{rates[1] / g:.0f})")
    print(f"\nRepacking on the RK3399 (2 payload bytes per 4-byte XRGB8888 pixel): writes {pix * 4 / 1e6:.0f} MB/s of "
          f"frame buffer for {pix * 2 / 1e6:.0f} MB/s of payload")
    print(f"Bits per hour at the 16-bit rate: {r * 8 * 3600:.1e} (a bit-error test of one hour)")
    capture_links(pix)


def capture_links(pix):
    """What a capture device's host link must carry at 1080p60, against the links' rates as documented.

    Sources: AN86947 (FX3), 001-86947 Rev. *D, Table 8 (GPIF II to USB, best 394.0 MB/s, 382.1 MB/s at 8 KB bursts)
    and Table 9 (bulk IN 450.4 MB/s with an Intel, 352.1 MB/s with a Renesas host controller); Magewell's spec pages
    (Pro Capture HDMI: ~400 MB/s DMA per channel in PCIe 2.0; Pro Capture HDMI 4K Plus: ~1600 MB/s); Magewell KB
    0002020002 (USB Capture HDMI 4K Pro: RGB24 1920x1080 at 240, 120, 60 fps on 20, 10, 5 Gb/s hosts).
    """
    need = {"YUY2/UYVY 4:2:2, 2 bytes per pixel": 2, "RGB24/BGR24, 3 bytes per pixel": 3,
            "RGB32/BGR32/XRGB, 4 bytes per pixel": 4}
    links = {"USB 3.0 bulk IN, FX3 with an Intel host (AN86947 Table 9)": 450.4e6,
             "USB 3.0 bulk IN, FX3 with a Renesas host (AN86947 Table 9)": 352.1e6,
             "FX3 GPIF II to USB, best case (AN86947 Table 8)": 394.0e6,
             "PCIe Gen2 x1 capture DMA, Magewell Pro Capture HDMI": 400e6,
             "PCIe Gen2 x4 capture DMA, Magewell Pro Capture HDMI 4K Plus": 1600e6}
    print("\nCapture at 1080p60: the stream each pixel format needs, as a share of each link")
    for fname, b in need.items():
        r = pix * b
        shares = ", ".join(f"{lname.split(',')[0] if 'FX3' not in lname else lname.split('(')[0].strip()}: "
                           f"{100 * r / lr:.0f} %" for lname, lr in links.items())
        print(f"  {fname}: {r / 1e6:.1f} MB/s -> {shares}")
    print("  Magewell 4K Pro, RGB24 1080p at 240/120/60 fps on 20/10/5 Gb/s hosts: "
          f"{pix * 3 * 240 / 60 / 1e6:.0f}/{pix * 3 * 120 / 60 / 1e6:.0f}/{pix * 3 / 1e6:.0f} MB/s")
    # Frame-rate match between source and capture: the reduced-blanking timing at a round pixel clock
    tot = (W + 62) * (H + 4)
    for f_pix in (128.9e6, tot * 60):
        f = f_pix / tot
        slip = abs(60 - f)
        print(f"  reduced blanking {W + 62} x {H + 4} at {f_pix / 1e6:.3f} MHz: {f:.4f} Hz; against a 60.000 fps "
              f"capture, one repeated or dropped frame every {1 / slip:.0f} s" if slip > 0 else
              f"  reduced blanking at {f_pix / 1e6:.3f} MHz: exactly 60 Hz")
    print(f"  FX20 LVCMOS receive bus: 32 bits at up to 160 MHz = {32 * 160e6 / 8 / 1e6:.0f} MB/s; "
          f"a 24-bit receiver bus at the CEA clock 148.5 MHz = {24 * 148.5e6 / 8 / 1e6:.0f} MB/s incl. blanking")
    uplinks(pix)


def uplinks(pix):
    """An RK3588 board as the capture device: what its own ports can pass on, as TCP payload ceilings.

    The ceiling scales the main note's Eq. (19): 1448 payload bytes per 1538 bytes on the wire (full frames, TCP
    timestamps on). Nothing here is measured.
    """
    eff = 1448 / 1538
    need = {"RGB24 stream": pix * 3, "payload of 2 bytes per pixel": pix * 2}
    print("\nAn RK3588 board passing the stream on (TCP payload ceilings by Eq. 19's frame ratio):")
    for name, bits in (("2.5GbE", 2.5e9), ("two 2.5GbE ports together", 5e9), ("5GbE", 5e9), ("10GbE", 10e9)):
        c = bits / 8 * eff
        print(f"  {name}: {c / 1e6:.0f} MB/s -> " +
              ", ".join(f"{k} {100 * v / c:.0f} %" for k, v in need.items()))
    print(f"  USB 3.0 (5 Gbit/s, 8b/10b): {5e9 * 0.8 / 8 / 1e6:.0f} MB/s on the wire before protocol overhead")
    print(f"  one hour of RGB24 stored locally: {pix * 3 * 3600 / 1e12:.2f} TB")


if __name__ == "__main__":
    main()
