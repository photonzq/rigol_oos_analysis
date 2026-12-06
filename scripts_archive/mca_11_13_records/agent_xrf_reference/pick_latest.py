"""Pick the latest Wayback capture for each wanted Amptek document path.

Usage: python -P pick_latest.py <cdx_file> <out_list>
Reads CDX lines "timestamp original length" and, for each wanted basename,
prints the latest capture (by timestamp) as "timestamp original basename".
"""
import sys
import re

cdx_file, out_file = sys.argv[1], sys.argv[2]

wanted = [
    "dp5-user-manual-b0.pdf",
    "px5-user-manual-b2.pdf",
    "amptek-digital-products-programmers-guide-b3.pdf",
    "dpp_theory.pdf",
    "reset-preamplifier-application-note.pdf",
    "secondary-pileup-rejection-a2.pdf",
    "baseline-restorer-mode-3.pdf",
    "high-rate-performance-fastsdd-2020.pdf",
    "high-rate-performance-a0.pdf",
    "understanding-amptek-silicon-drift-detectors.pdf",
    "improved_resolution.pdf",
    "digital_faq.pdf",
    "anczt2-charge_trapping.pdf",
    "andpp2.pdf",
    "fastsdd-25mm2-specs.pdf",
    "fastsdd-70mm2-specs.pdf",
    "fast-sdd-specifications.pdf",
    "xr100--sipin-specs.pdf",
    "xr100cr-si-pin-detector-specifications.pdf",
    "xr100cdte-specs.pdf",
    "x123-sipin-specs.pdf",
    "high-count-rate-performance-with-amptek-fast-sdd-detectors.pdf",
    "xr100-fastsdd-user-manual-b3.pdf",
    "xr100-fastsdd-25-user-manual-b2.pdf",
    "xr100-fastsdd-70-user-manual-b2.pdf",
    "xr100-cr-user-manual-b2.pdf",
    "xr100-cdte-user-manual-b2.pdf",
    "dp5-digital-pulse-processor-specifications.pdf",
    "dp5-spec.pdf",
    "px5-spec.pdf",
    "px5-specs.pdf",
    "dp5fw6.pdf",
    "acquisition-time-live-time-dead-time-an.pdf",
    "advanced-acquisition-modes---list-mode---streaming-mode.pdf",
    "troubleshooting-guide-for-amptek-digital-pulse-processors.pdf",
    "oem-preamp-user-manual-b0.pdf",
    "electronics-for-radiation-detection.pdf",
    "gain.pdf",
    "x123-user-manual.pdf",
    "glossary.pdf",
]

latest = {}
with open(cdx_file, encoding="utf-8", errors="replace") as fh:
    for line in fh:
        parts = line.split()
        if len(parts) < 2:
            continue
        ts, orig = parts[0], parts[1]
        base = re.sub(r"\?.*$", "", orig).rsplit("/", 1)[-1].lower()
        if base in wanted:
            if base not in latest or ts > latest[base][0]:
                latest[base] = (ts, orig)

with open(out_file, "w", encoding="utf-8") as fo:
    for w in wanted:
        if w in latest:
            ts, orig = latest[w]
            fo.write(f"{ts} {orig} {w}\n")
            print(ts, w)
        else:
            print("MISSING", w)
