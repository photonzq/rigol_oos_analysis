"""Power_supply_noise_test_plan.md: the alternative-supply records in Section 1 and Appendix 1 (6 Dec 2026).

The comparison behind the user's judgement that the adapter's noise is probably not dominant is the one with the
alternative supply (records ...ALTPSU0 on 50 mV/div, 100 mV/div and 1 V/div); this script names it in the
introduction, in the description of the records and in the paragraph that weighs the supplies, with the band
powers of scripts_archive/noise914_supply_compare.py, and adds the supply's identity to the open points.
Checks the plan's version first; bytes in, bytes out (the plan has LF line endings).

Usage: python supply_plan_altpsu_2026-12-06.py <plan.md> [--apply]
"""

import hashlib
import sys
from pathlib import Path

EXPECTED = "47674afe73cb"

EDITS = [
    # introduction
    ("It starts from the noise records of a DHO914S taken with the USB-PD adapter and with a power bank, then explains the\n"
     "USB Type-C connector and the USB Power Delivery exchange from their specifications. It then states what the DHO\n"
     "actually draws, from Rigol's documents, a captured negotiation, forum measurements and the input regulator's data\n"
     "sheet, and closes with the tests and what each outcome would mean.\n",
     "It starts from the noise records of a DHO914S taken with the USB-PD adapter, a power bank and an alternative supply,\n"
     "then explains the USB Type-C connector and the USB Power Delivery exchange from their specifications. It then states\n"
     "what the DHO actually draws, from Rigol's documents, a captured negotiation, forum measurements and the input\n"
     "regulator's data sheet, and closes with the tests and what each outcome would mean.\n"),
    # the records
    ("files: all thirteen ranges from 1 mV/div to 10 V/div with the USB-PD adapter that came with the scope, and 1, 50 and\n"
     "100 mV/div again with a power bank as the supply. The files record neither the input termination nor the\n"
     "bandwidth-limit setting. The densities are one-sided, $S(f)$ in V²/Hz, from the PSD viewer's multi-resolution Welch\n"
     "estimator, continued with the same estimator to 625 MHz (`scripts_archive/noise914_analysis.py`, results in\n"
     "`runs/noise914_dho914s/`). Figure 1 compares the two supplies on the three ranges.\n",
     "files: all thirteen ranges from 1 mV/div to 10 V/div with the USB-PD adapter that came with the scope, 1, 50 and\n"
     "100 mV/div again with a power bank as the supply, and 50 mV/div, 100 mV/div and 1 V/div with an alternative supply.\n"
     "The files record neither the input termination nor the bandwidth-limit setting. The densities are one-sided, $S(f)$\n"
     "in V²/Hz, from the PSD viewer's multi-resolution Welch estimator, continued with the same estimator to 625 MHz\n"
     "(`scripts_archive/noise914_analysis.py`, results in `runs/noise914_dho914s/`). Figure 1 compares the adapter and the\n"
     "power bank on the three ranges they share.\n"),
    # the paragraph that weighs the supplies
    ("msg5241984 and msg5242371). Nothing in the records points to the adapter as a source, and the comparison itself\n"
     "argues against it. The adapter and the power bank are supplies of different construction, one fed from the mains\n"
     "and one from a battery, yet they give the same density wherever the bank adds nothing of its own: within 0.14 dB from\n"
     "1.8 to 100 kHz on 100 mV/div, and within 0.7 dB above 10 MHz on all three ranges. If ripple from the adapter set the\n"
     "noise there, the bank would have to deliver the same ripple spectrum. Both are USB PD sources built around switching\n"
     "converters, so a similar ripple cannot be ruled out, but it is unlikely. Noise coupled from the adapter is therefore\n"
     "probably not the dominant part of what the records show. The bench supply of T1 settles the remaining doubt,\n",
     "msg5241984 and msg5242371). Nothing in the records points to the adapter as a source, and two comparisons argue\n"
     "against it. The alternative supply, which the user recorded for this comparison, gives the adapter's density on all\n"
     "three of its ranges (band powers over 16 segments of 2.5 ms per record, ± one standard error,\n"
     "`scripts_archive/noise914_supply_compare.py`). From 1.8 to 100 kHz it lies +0.39 ± 0.14 dB from the adapter on\n"
     "50 mV/div, where the power bank adds +12.8 dB, and +0.04 ± 0.19 and +0.43 ± 0.24 dB on 100 mV/div and 1 V/div; at\n"
     "10 kHz on 50 mV/div it gives 42.4 against 44.0 nV/√Hz. From 0.1 to 125 MHz the two agree to within 0.6 dB on all\n"
     "three ranges. These differences are significant within the records, but they are of the size by which the\n"
     "converter's own noise differs from one power-up to the next: on 50 mV/div its noisiest core carries 1.62 times the\n"
     "median core's rms noise in the record with the alternative supply and 1.45 times in the record with the adapter.\n"
     "Above 125 MHz the band power follows the lines of the converter's eight cores, whose offsets every power-up moves\n"
     "anew (dekajoule `docs/fork/core-offset.md`, round 17; on 1 V/div the offset pattern carries −53.4 dBFS in the record\n"
     "with the alternative supply against −52.1 dBFS with the adapter, `scripts_archive/noise914_cal_compare.py`), so it\n"
     "differs by −0.38 to −1.24 dB, while the floor between the lines agrees to within 0.5 dB. The adapter and the power\n"
     "bank, supplies of different construction, one fed from the mains and one from a battery, likewise give the same\n"
     "density wherever the bank adds nothing of its own: within 0.14 dB from 1.8 to 100 kHz on 100 mV/div, and within\n"
     "0.7 dB above 10 MHz on all three ranges. If ripple from the adapter set the noise, the other two supplies would have\n"
     "to deliver the same ripple spectrum wherever they agree with it; similar converters could do so, but it is unlikely.\n"
     "Noise coupled from the adapter is therefore probably not the dominant part of what the records show. The bench\n"
     "supply of T1 settles the remaining doubt,\n"),
    # open points
    ("- Whether the user's adapter has a two-pin or a three-pin mains plug, and the power bank's model.\n",
     "- Whether the user's adapter has a two-pin or a three-pin mains plug, and the power bank's model.\n"
     "- What the alternative supply is (its kind and model), which the records' names do not say.\n"),
]


def main():
    plan = Path(sys.argv[1])
    raw = plan.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"plan is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("plan has CRLF line endings; this script expects LF")
    text = raw.decode("utf-8")
    for old, new in EDITS:
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"text found {n} times: {old[:80]!r}")
        text = text.replace(old, new)
        print(f"replaced: {old[:70]!r}")
    if "--apply" in sys.argv:
        out = text.encode("utf-8")
        plan.write_bytes(out)
        print("written; new sha", hashlib.sha256(out).hexdigest()[:12])


if __name__ == "__main__":
    main()
