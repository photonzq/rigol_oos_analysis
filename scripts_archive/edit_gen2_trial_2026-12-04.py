"""Hash-guarded insertion of the decision to try 5 GT/s in our own fork: an open item in the organisation plan's
Section 10 and a paragraph in the tagging plan's Section 4.

Each file is edited only if its SHA-256 starts with the guard; every old text must occur exactly once.
Line endings stay LF. Paths are relative to the Rigol_OOS_watch folder.
"""
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sha12(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


ORG_ANCHOR = "- **Where the input clips, and in which code.**"
ORG_NEW = (
    "- **A trial at 5 GT/s in our fork.** We shall try 5 GT/s when we develop our own fork of OOS, so that its risk is\n"
    "  measured rather than assumed. The case against it is a specification and a warning, not a failure seen on a DHO:\n"
    "  the RK3399 data sheet lists and characterises only 2.5 GT/s and names no other rate (Rev 2.1, 2020, p. 24;\n"
    "  Table 3-15, p. 73), and the Linux commit 84d08ff902f1 says that Rockchip gave its warning \"informally without\n"
    "  issuing a proper errata, and the particulars are thus unknown\". The stock link ran at 5.0 GT/s ×2 on a DHO924S\n"
    "  until pull request #793 requested 2.5 GT/s. The fork has to request 5 GT/s again in the device tree\n"
    "  (`max-link-speed = <2>`) and, on a kernel that carries 84d08ff902f1, revert that commit, which is marked for the\n"
    "  stable series and otherwise forces 2.5 GT/s whatever the device tree asks. For our images the trial runs the same\n"
    "  ×4 image at 2.5 and at 5 GT/s. At 5 GT/s four lanes carry 2000 MB/s raw, about $2000 \\times 128/156$ to\n"
    "  $2000 \\times 128/148$, i.e. 1640–1730 MB/s of data with the overhead above, so a rate above the 821–865 MB/s of\n"
    "  2.5 GT/s would show both that the RK3399 takes more than the 788.5 MB/s measured and that 5 GT/s pays for that\n"
    "  image. Before any measurement of ours rests on 5 GT/s, the image writes a known sequence at full rate for hours,\n"
    "  cold and warm, and the host checks every word and logs every retraining. The link's own CRC and replay correct\n"
    "  errors on the wire, so only such a data check sees a fault that passes them. For the stock ×2 endpoint the same\n"
    "  comparison uses the `PAYL` counter of pull request #811 at both speeds.\n"
)

TT_ANCHOR = (
    "With 256-byte payloads, which would need a larger maximum payload size than the stock set-up uses, the ceilings\n"
    "would rise to 914 and 457 MB/s.\n"
)
TT_NEW = TT_ANCHOR + (
    "\n"
    "The tagger is the design that would gain most from 5 GT/s, which we shall try when we develop our own fork of OOS\n"
    "(`Own_images_organisation_plan.md`, Section 10). Its merger delivers up to\n"
    "$156.25\\ \\text{M/s} \\times 8\\ \\text{B} = 1250$ MB/s, above the 821–865 MB/s of four lanes at 2.5 GT/s. Four lanes\n"
    "at 5 GT/s carry 2000 MB/s raw, about 1640–1730 MB/s of data on the same basis, i.e. 205–216 M tags/s, and would\n"
    "take the merger's full rate if the RK3399 accepts more than the 788.5 MB/s measured, which the trial is to show.\n"
    "Until a soak test at 5 GT/s with a check of every word has passed on the unit, the rates of this plan stay those\n"
    "of 2.5 GT/s.\n"
)

EDITS = {
    "Own_images_organisation_plan.md": ("c6f339331473", [(ORG_ANCHOR, ORG_NEW + ORG_ANCHOR)]),
    "Time_tagging_implementation_plan.md": ("07a257cc0b9b", [(TT_ANCHOR, TT_NEW)]),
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
