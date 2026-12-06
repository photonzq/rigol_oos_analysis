"""Report lines of a Markdown note whose inline $...$ mathematics is cut by a line break.

Usage: python check_split_spans.py <note.md>

Outside code blocks and $$ display blocks, every line must hold an even number of single dollar signs
(escaped dollars and the $$ pairs are skipped). An odd count means an inline span starts on one line and
ends on another, which most Markdown previewers do not render.
"""
import re
import sys

SINGLE = re.compile(r"(?<![\\$])\$(?!\$)")


def main(path):
    bad = 0
    in_code = in_math = False
    for n, ln in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if s == "$$":
            in_math = not in_math
            continue
        if in_code or in_math:
            continue
        if len(SINGLE.findall(ln)) % 2:
            bad += 1
            print(f"line {n}: {ln[:100]}")
    print(f"{path}: {bad} lines with a split inline span")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
