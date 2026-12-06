"""Hash-guarded edits of the RTSA, organisation and tagging plans for the OOS state of 2026-12-04.

Each file is edited only if its SHA-256 starts with the guard; every old text must occur exactly once.
Line endings stay LF. Paths are relative to the Rigol_OOS_watch folder.
"""
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sha12(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


EDITS = {
    "RTSA_implementation_plan.md": ("6ae4f39da535", [
        # Section 8: Gen1 merged
        (
            "84d08ff902f1, after Rockchip warned of a possible \"catastrophic failure\" at 5 GT/s, and OOS issue #769 (open since 1\n"
            "December 2026) asks for the same speed in the DHO's device tree with four lanes. At 2.5 GT/s a lane carries\n",
            "84d08ff902f1, after Rockchip warned of a possible \"catastrophic failure\" at 5 GT/s, and since 3 December 2026 OOS\n"
            "requests the same speed in the DHO's device tree on every boot, keeping the request for four lanes (pull request\n"
            "#793, commit 0dc97c1e, which closed issue #769). On a DHO924S the stock FPGA image's endpoint advertised 5.0 GT/s on\n"
            "two lanes at most, so the stock link then trained 2.5 GT/s ×2. The XDMA core counted in Section 3, Gen2 ×4,\n"
            "advertises four lanes, which the maintainer's four-lane test image shows to be wired, so against the same request it\n"
            "trains 2.5 GT/s ×4 and its count stands. At 2.5 GT/s a lane carries\n",
        ),
        # Section 9, M2: Linux and OOS, plus the PAYL baseline
        (
            "  every design point here needs less than half of that, and less than the 410–432 MB/s that two lanes leave at the\n"
            "  2.5 GT/s which Linux now sets (Section 8).\n",
            "  every design point here needs less than half of that, and less than the 410–432 MB/s that two lanes leave at the\n"
            "  2.5 GT/s which Linux and OOS now set (Section 8). The stock image on the same unit gives the baseline: since\n"
            "  3 December 2026 `:SYSTem:PIPeline:STAGes?` ends with `PAYL,<reads>,<frames>,<bytes>`, summed over all batch reads\n"
            "  since the start (pull request #811, commit 650bb4fd), so two answers $\\Delta t$ apart give the payload it serves,\n"
            "  $\\Delta\\text{bytes}/\\Delta t$, at 2.5 GT/s ×2.\n",
        ),
        # Section 8: markers and the scalloping loss
        (
            "resolution of Eq. (6). A map of 256 to 512 columns and 128 to 256 rows therefore shows what the FFT resolves; the\n"
            "tables below give the largest map in each case.\n"
            "\n",
            "resolution of Eq. (6). A map of 256 to 512 columns and 128 to 256 rows therefore shows what the FFT resolves; the\n"
            "tables below give the largest map in each case.\n"
            "\n"
            "Resolution is not accuracy, however. A line between two bins reads low on both by the window's scalloping loss.\n"
            "Centred on the record ($m = n - N/2$), the periodic Hann window is\n"
            "$\\tfrac12 + \\tfrac14 e^{2\\pi i m/N} + \\tfrac14 e^{-2\\pi i m/N}$, so for large $N$ the bin nearest to a complex tone\n"
            "$\\delta$ bins away sees\n"
            "$\\tfrac12\\operatorname{sinc}(\\delta) + \\tfrac14\\operatorname{sinc}(\\delta - 1) + \\tfrac14\\operatorname{sinc}(\\delta + 1)$\n"
            "of it, with $\\operatorname{sinc}(x) = \\sin(\\pi x)/(\\pi x)$. Since\n"
            "$\\operatorname{sinc}(\\delta \\pm 1) = -\\sin(\\pi\\delta)/[\\pi(\\delta \\pm 1)]$, the sum is\n"
            "$\\tfrac12\\operatorname{sinc}(\\delta)/(1 - \\delta^2)$, and relative to a tone on the bin the amplitude is\n"
            "$g(\\delta) = \\operatorname{sinc}(\\delta)/(1 - \\delta^2)$. At half a bin, $g(0.5) = (2/\\pi)/0.75 = 0.849$, i.e.\n"
            "$20\\log_{10} 0.849 = -1.42$ dB, which a transform of 1024 points reproduces to within $10^{-5}$ dB\n"
            "(`scripts_archive/marker_scalloping.py`). A marker on a column's maximum hold reads the largest bin in the column,\n"
            "so it carries up to 1.42 dB of this loss, three to four rows of the 256-row map. OOS's Math FFT shows the same:\n"
            "since pull request #746 (merged on 2 December 2026, commit 7740c99d) its cursors can take an FFT as their source,\n"
            "and Track reads the level at the cursor's frequency by linear interpolation in dB between the two neighbouring bins,\n"
            "with no peak search (`fft_level_at` in `ui/src/ui/fft_cursors.rs`), so a line midway between two bins reads with\n"
            "its window's full loss. Two remedies fit this plan.\n"
            "- *A flat-top window* removes the loss at a cost in resolution. The five-term flat top whose coefficients MATLAB's\n"
            "  `flattopwin` takes from D'Antona and Ferrero (*Digital Signal Processing for Measurement Systems*, Springer,\n"
            "  2006) keeps every offset within $-0.010$ to $+0.002$ dB. Its equivalent noise bandwidth of 3.77 bins widens the\n"
            "  RBW of Eq. (2) by $3.77/1.50 = 2.51$ and raises $L_\\text{noise}$ by $10\\log_{10} 2.51 = 4.0$ dB. It costs no\n"
            "  fabric if the host can write the window table.\n"
            "- *A corrected marker* keeps Hann. The larger neighbour, at $1 - \\delta$ from the tone, has the amplitude ratio\n"
            "  $\\alpha = g(1 - \\delta)/g(\\delta) = (1 + \\delta)/(2 - \\delta)$ to the peak bin, so\n"
            "  $\\delta = (2\\alpha - 1)/(\\alpha + 1)$ follows from the measured $\\alpha = |X_{k\\pm1}|/|X_k|$, and the level is\n"
            "  $|X_k|/g(\\delta)$, exact for one tone to within $10^{-5}$ dB at 1024 points. It needs the peak bin and its\n"
            "  neighbours at full resolution, which the column traces discard whenever a column holds more than one bin (1.6 to\n"
            "  12.8 bins in the table above), so the trace stage would have to keep them for each marker. That is not counted\n"
            "  here.\n"
            "\n",
        ),
    ]),
    "Own_images_organisation_plan.md": ("283919685528", [
        # interface row
        (
            "| To the RK3399 | four lanes, 752 MiB/s measured at 5 GT/s; at the 2.5 GT/s that Linux sets and OOS issue #769 asks for, 821–865 MB/s of payload at most with 128-byte payloads; a ring of 1 GiB chained by descriptors |",
            "| To the RK3399 | four lanes, 752 MiB/s measured at 5 GT/s; at the 2.5 GT/s that Linux and, since pull request #793, OOS set, 821–865 MB/s of payload at most with 128-byte payloads, if the image's endpoint advertises four lanes, which the stock image's does not; a ring of 1 GiB chained by descriptors |",
        ),
        # Section 4: #822 after the High Res remark
        (
            "the range, so a check on the output of a filter misses them. Every one of our images filters before anything is\n",
            "the range, so a check on the output of a filter misses them. Pull request #822 (open, 3 December 2026, first built\n"
            "in the OOS-plus fork) would name a clipping channel in red at the start of the plot's note line and add the query\n"
            "`:CHANnel<n>:CLIPping?`, which answers 1 or 0 by the same test, and 0 with no range (demo, replay), in record mode\n"
            "or for a channel that is off. It reuses #727's test, so the same limit under High Res applies to it. Every one of\n"
            "our images filters before anything is\n",
        ),
        # Section 7: the query per channel
        (
            "band power, answers 9.9E37 as the stock firmware's measurements do. A query per channel, which issue #663 proposed\n"
            "and #727 did not add, returns the clip state, the count and the headroom for scripts that still want the number.\n",
            "band power, answers 9.9E37 as the stock firmware's measurements do. Issue #663 proposed a query per channel, which\n"
            "#727 did not add; pull request #822 (open, 3 December 2026) would add it to the scope mode as\n"
            "`:CHANnel<n>:CLIPping?`, answering 1 or 0. If it is merged as it stands, our images answer the same query from the\n"
            "clip monitor, so that a script reads it alike in every mode, and a second query per channel returns the count and\n"
            "the headroom for scripts that still want the number.\n",
        ),
        # Section 10: the link at 2.5 GT/s
        (
            "  2.5 GT/s only since commit 84d08ff902f1, after Rockchip warned of a possible \"catastrophic failure\" at 5 GT/s, and\n"
            "  OOS issue #769 (open since 1 December 2026) asks for the same in the DHO's device tree with four lanes. A lane\n"
            "  then carries",
            "  2.5 GT/s only since commit 84d08ff902f1, after Rockchip warned of a possible \"catastrophic failure\" at 5 GT/s, and\n"
            "  since 3 December 2026 OOS requests the same in the DHO's device tree on every boot, keeping the request for four\n"
            "  lanes (pull request #793, commit 0dc97c1e, which closed issue #769). On a DHO924S the stock FPGA image's endpoint\n"
            "  advertised 5.0 GT/s on two lanes at most, so the stock link trained 2.5 GT/s ×2; our images' endpoints have to\n"
            "  advertise four lanes to train 2.5 GT/s ×4. A lane then carries",
        ),
        (
            "  and shrink with it. Whether 752 MiB/s holds at 2.5 GT/s needs a measurement.\n",
            "  and shrink with it. Whether 752 MiB/s holds at 2.5 GT/s needs a measurement. The stock image's served payload, the\n"
            "  baseline on the same unit, can be read since 3 December 2026 from the `PAYL,<reads>,<frames>,<bytes>` field that\n"
            "  ends `:SYSTem:PIPeline:STAGes?` (pull request #811): two answers $\\Delta t$ apart give\n"
            "  $\\Delta\\text{bytes}/\\Delta t$.\n",
        ),
    ]),
    "Time_tagging_implementation_plan.md": ("6dd0bfbdf23f", [
        (
            "the RK3399 data sheet gives 2.5 GT/s as the maximum. OOS issue #769 (dekajoule/oos, open since 1 December 2026) asks\n"
            "for the same speed in the DHO's device tree and keeps the request for four lanes. At 2.5 GT/s with 8b/10b coding a\n",
            "the RK3399 data sheet gives 2.5 GT/s as the maximum. Since 3 December 2026 OOS requests the same speed in the DHO's\n"
            "device tree on every boot and keeps the request for four lanes (dekajoule/oos pull request #793, commit 0dc97c1e,\n"
            "which closed issue #769). On a DHO924S the stock FPGA image's endpoint advertised 5.0 GT/s on two lanes at most, so\n"
            "the stock link trained 2.5 GT/s ×2; the tagger's endpoint has to advertise four lanes to train 2.5 GT/s ×4. At\n"
            "2.5 GT/s with 8b/10b coding a\n",
        ),
        (
            "- **The host.** The 575–752 MiB/s were measured with test images writing into RAM at 5 GT/s; at the 2.5 GT/s that\n"
            "  Linux now sets,",
            "- **The host.** The 575–752 MiB/s were measured with test images writing into RAM at 5 GT/s; at the 2.5 GT/s that\n"
            "  Linux and OOS now set,",
        ),
    ]),
}


def main():
    ok = True
    staged = {}
    for name, (guard, edits) in EDITS.items():
        p = ROOT / name
        h = sha12(p)
        if h != guard:
            print(f"{name}: hash {h} differs from guard {guard}; not edited")
            ok = False
            continue
        t = p.read_text(encoding="utf-8")
        for i, (old, new) in enumerate(edits):
            c = t.count(old)
            if c != 1:
                print(f"{name}: edit {i} old text found {c} times; file not edited")
                ok = False
                break
            t = t.replace(old, new)
        else:
            staged[name] = t
    if not ok:
        print("nothing written")
        sys.exit(1)
    for name, t in staged.items():
        p = ROOT / name
        p.write_bytes(t.encode("utf-8"))
        print(f"{name}: {sha12(p)}")


if __name__ == "__main__":
    main()
