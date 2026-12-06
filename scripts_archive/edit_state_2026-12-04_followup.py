"""Hash-guarded follow-up edits for the OOS state of 2026-12-04: the main note's Section 5.7 link sentence and
Figure 48 caption, the tagging plan's table of Eq. (17), and the trigger condition of the RTSA plan's Step 0.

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
    "OOS_lockin_watch.md": ("daf304b241ea", [
        (
            "only limit. The link carries of order 800 MB/s by Eq. (15) on two lanes at 5 GT/s, and as much on four lanes at\n"
            "the 2.5 GT/s to which Linux now limits the RK3399, whereas two lanes at 2.5 GT/s carry about 410–430 MB/s\n"
            "(Section 5.5).\n",
            "only limit. The link carries of order 800 MB/s by Eq. (15) on four lanes at 2.5 GT/s, the speed that Linux sets\n"
            "for the RK3399 and that OOS has requested on every boot since 3 December (Section 5.5), as much as two lanes\n"
            "carried at 5 GT/s. The stock image's endpoint trains only two lanes, which at 2.5 GT/s carry about 410–430 MB/s,\n"
            "so an own image needs an endpoint that trains all four.\n",
        ),
        (
            "of order 800 MB/s by Eq. (15) on two lanes at 5 GT/s or on four lanes at the 2.5 GT/s to which Linux now limits "
            "the RK3399 (about 410–430 MB/s on two lanes at 2.5 GT/s, Section 5.5), would leave USB or Ethernet as the only "
            "limit.",
            "of order 800 MB/s by Eq. (15) on four lanes at the 2.5 GT/s that Linux and OOS now set (about 410–430 MB/s on "
            "the stock image's two lanes, Section 5.5), would leave USB or Ethernet as the only limit.",
        ),
    ]),
    "Time_tagging_implementation_plan.md": ("933616dc1735", [
        (
            "| PCIe Gen2 ×2 into the RK3399's RAM | 575 MiB/s, measured with the maintainer's test image | 75 M |\n"
            "| PCIe Gen2 ×4 into the RK3399's RAM | 752 MiB/s, measured likewise | 99 M |\n",
            "| PCIe Gen2 ×2 into the RK3399's RAM, at 5 GT/s | 575 MiB/s, measured with the maintainer's test image | 75 M |\n"
            "| PCIe Gen2 ×4 into the RK3399's RAM, at 5 GT/s | 752 MiB/s, measured likewise | 99 M |\n"
            "| PCIe ×4 at 2.5 GT/s, the speed set since 3 December 2026 | 821–865 MB/s at most, worked out below | 103–108 M |\n"
            "| PCIe ×2 at 2.5 GT/s, the stock image's link | 410–432 MB/s at most, worked out below | 51.3–54.1 M |\n",
        ),
    ]),
    "RTSA_implementation_plan.md": ("e4388e7f7fe0", [
        (
            "  a tone appears at the right frequency and level; the noise floor sits at the level the RBW of Eq. (2) predicts.\n",
            "  a tone appears at the right frequency and level; the noise floor sits at the level the RBW of Eq. (2) predicts.\n"
            "  The records need a trigger that travels well past its level. OOS's software edge check leaves out every frame\n"
            "  whose trace does not pass the level by a margin near the trigger point, 40 mV at 200 mV/div or a fifth of a\n"
            "  division in the host replay of issue #833 (comment of 4 December 2026, 03:16 UTC), so a tone of a few hundredths\n"
            "  of a division may give no record at all. The generator's square wave or sync on another channel as the trigger\n"
            "  source avoids this.\n",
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
