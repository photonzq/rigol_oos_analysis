"""Main note, Section 5.13, the power-bank point: adds the conclusion about the adapter that the user and I agreed on
(6 Dec 2026): two supplies of different construction give the same density wherever the power bank adds nothing of
its own, so noise coupled from the adapter is probably not a dominant part of the records, unless both supplies share
the same ripple; the bench-supply test of Power_supply_noise_test_plan.md settles it. Applied to the note at sha
9a3ef9d48fc3 (result 2dc22081b706).

Usage: python main_note_supply_sentence_2026-12-06.py <note.md> [--apply]
"""

import hashlib
import sys
from pathlib import Path

EXPECTED = "9a3ef9d48fc3"
OLD = "  the USB-PD supply, is not recorded.\n"
NEW = ("  the USB-PD supply, is not recorded. The comparison also speaks for the adapter: two supplies of different\n"
       "  construction give the same density wherever the bank adds nothing of its own, so noise coupled from the adapter\n"
       "  is probably not a dominant part of these records, unless both supplies happen to share the same ripple; a bench\n"
       "  supply on a modified USB-C cable would settle it (`Power_supply_noise_test_plan.md`).\n")


def main():
    p = Path(sys.argv[1])
    raw = p.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    s = raw.decode("utf-8")
    if s.count(OLD) != 1:
        raise SystemExit("sentence not found once")
    s = s.replace(OLD, NEW)
    if "--apply" in sys.argv:
        p.write_bytes(s.encode("utf-8"))
        print("written; new sha", hashlib.sha256(s.encode("utf-8")).hexdigest()[:12])
    else:
        print("checked")


if __name__ == "__main__":
    main()
