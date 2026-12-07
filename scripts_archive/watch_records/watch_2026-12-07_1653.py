"""Main note: the watch check of 7 Dec 2026, read at 16:53 UTC.

- Section 5.16: release builds are attested since #904; the release statement of #917 (ADR 0106) with
  update.releases_only, what it means for our fork, and the .GEL that keeps the package from before the statement;
  the release files and the open choices follow;
- Section 6.1: fumingcaps's DDR3 chips in a DHO800's empty sites (msg6420737), and the logic analyser's cost
  (msg6420767 to msg6420847);
- Section 7.1: the alignment measured at every start since mho-dev-71, and the samples out of step at 4 GSa/s found
  with mho-dev-72 to mho-dev-79 (issues #491 and #248);
- Section 9: the entry "State of 2026-12-07, read at 16:53 UTC".
Paragraphs that change are re-wrapped at 118 characters (inline math and code spans unsplit). Hash guard; bytes in,
bytes out (LF).

Usage: python watch_2026-12-07_1653.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "f2e2c363d21f"
WIDTH = 118
GLUE = "\x00"

# ---- Section 5.16
P_ADV = "**The `.oosupd` format keeps its real advantages inside the `.GEL`.**"
ADV_OLD = ("and only the published `SHA256SUMS` stands between a swapped file and that script (an open pull request would "
           "add attestations of the release builds, #904);")
ADV_NEW = ("and only checks on a computer stand between a swapped file and that script: `SHA256SUMS` and, since #904 of "
           "7 December, the build-provenance attestation that the release job signs for every release file, which "
           "`gh attestation verify` or `tools/release-verify.py` holds to the one release workflow (`docs/update.md`, "
           "\"Where a release comes from\");")
P_SIG = "As shipped, the signature keeps nobody out, and the project says so."
STATEMENT = (
    "**Since 7 December the scope also checks where a release comes from.** The release job signs a statement with a "
    "release key of the maintainer, whose public half is `keys/release.pub` and whose secret half exists only in the "
    "GitHub environment of the release job, and adds it to the package header as three signed lines: `release` with "
    "the tag, `attestation` with the SHA-256 of the Sigstore bundle that attests the image, and `rsig`. The package is "
    "still signed with the community key, so older scopes install it and ignore the lines (#917; ADR 0106, proposed; "
    "`docs/update.md`, \"Release statement\"). `oos-update install`, `verify` and the web page name a package whose "
    "statement checks a release of dekajoule/oos, say of a package without one that it is not a release and should "
    "be installed only by someone who knows who built it, and report a statement by a release key the build does not "
    "know as not checked; a false statement is always refused, by `gel-install` too. `update.releases_only = on` in "
    "`/oos/system.conf`, off by default and set only by hand in a root shell, takes only checked releases, and "
    "`oos-update install --any-build` overrides it. That gives an owner a second way to keep other people's packages "
    "off the scope, without an own key or build. It is host-tested only, and the next tag will be the first release "
    "with a statement. For our fork, every package reads as not a release of dekajoule/oos on an upstream scope and is "
    "refused there once the switch is on. A fork can carry a release key of its own in its `keys/release.pub`; "
    "upstream scopes report its statements as not checked. Upstream's `.GEL` keeps the package from before the "
    "statement, because the release job re-packs only the `.oosupd` (`docs/update.md`, \"Release statement\", step 2), "
    "so a fork that releases only a `.GEL` has to build it after the statement is added, or the package it unwraps "
    "reads as not a release.")
P_ONE = "**For our fork, the `.GEL` can be the only release file.**"
ONE_OLD = ("A release is then one `.GEL`, its line in `SHA256SUMS`, and the source archives that every release carries for "
           "its open-source parts.")
ONE_NEW = ("A release is then one `.GEL`, its line in `SHA256SUMS`, the attestation bundles of the release job, and the "
           "source archives that every release carries for its open-source parts.")
P_CH = "The choices this leaves open for our fork are"
CH_OLD = "whether the fork takes room at the end of the card by shrinking `userdata`;"
CH_NEW = ("whether the fork takes room at the end of the card by shrinking `userdata`; whether it signs release statements "
          "with a release key of its own;")

# ---- Section 6.1
P_MEM = "  The maintainer accepted the argument (msg6410393)"
MEM_END = "whether an own boot image can reach more than the stock 512 MiB has not been tried."
MEM_ADD = (" On 7 December fumingcaps reported that DDR3 chips soldered into a DHO800's empty sites work: one of the two "
           "reads and writes data so far, and the other needs another reflow. The part is the one Rigol fits in the "
           "DHO900 (LCSC C5184009); the stock system leaves the chips unused, and they are to become useful with an own "
           "image (OOS thread msg6420737).")
P_FIG156 = "*Figure 156. The raw-data paths in OOS:"
LA = ("**The logic analyser and the sample rate.** ebastler asked where the bottleneck lies that halves a DHO900's "
      "analog sample rate when the logic analyser is on. fumingcaps answered that the FPGA image is the most likely "
      "place, since it also carries the logic analyser's code in a limited number of logic blocks, so that the halving "
      "would be a trade-off there, and that an own image takes up the normal acquisition first and the generator and "
      "the logic analyser later (OOS thread msg6420767 to msg6420847, 7 December).")

# ---- Section 7.1
P_MHO = "Pull request #575 proposes the acquisition for dekajoule `main` as a preview"
MHO_OLD = ("The maintainer asked two MHO owners to compare the count of frames with the wrong slope with and without the "
           "option; it has not run on a unit yet.")
MHO_NEW = (
    "On an MHO98 two of three starts without the measurement put about half of the frames on the wrong slope's edge and "
    "the two starts with it none, so `mho-dev-71` (6 December) measures the alignment at every start (#491). It did not "
    "make 4 GSa/s right. With generator 1's square, a step of about 15 ns, about half of the frames from 2 µs/div on "
    "(below 1 GSa/s) still came on the other slope's edge, on an MHO98 and on an MHO934, while a pulse from the "
    "waveform table, whose step is slower, gave every frame right at every duty from 10 to 90 % (issues #491 and #248, "
    "7 December). Where the stock system shows a smooth step, OOS shows a burst of samples jumping between the two "
    "levels for about 10 ns, also with an external generator. Records of samples at 4 GSa/s showed why: taken modulo "
    "16, groups of one to eight neighbouring sample positions cross the step 17 to 29 samples away from the rest, i.e. "
    "$17/(4\\ \\text{GSa/s}) = 4.3$ ns to $29/(4\\ \\text{GSa/s}) = 7.3$ ns, with the same pattern in every record of a "
    "start and another one after every start, with or without the alignment, although the calibration of the data "
    "lines found a passing window on every line. The two ADCs have eight cores each, sixteen in all, as many as those "
    "positions. A search of each ADC's sync delay, which the stock start is assumed to run while it watches an ADC "
    "status register (0x07) that reads 2 under the stock system and 0 or 1 under OOS, found no clean step and changed "
    "nothing (`mho-dev-77`), and a capture of the ADCs' parallel samples in the FPGA read only zeros (`mho-dev-78`). "
    "`mho-dev-79` (`214e0cf5`) lets every ADC core run its own calibration after the alignment, which the stock start "
    "is assumed to do and OOS never did, opt-in through `/oos/mho-adc-core-cal`; it has not been reported on yet.")

# ---- Section 9
LAST = "- The forum, read at about 03:55 UTC: no new post in either thread."
ENTRY_HEAD = ("State of 2026-12-07, read at 16:53 UTC (the commits listed with their pull requests; the comments on the MHO "
              "issues read in full):")
ENTRY = [
    (0, "dekajoule `main` was at `92f5fdb0` (16:43 UTC), 19 commits after `9f30ee00`."),
    (1, "*Releases:* tag builds attest every release file and the source archives the build read with GitHub's build "
        "provenance, checked on a computer against the one release workflow (#904; ADR 0103, proposed), and the release "
        "job adds a statement signed with a release key of the maintainer that the scope checks, with "
        "`update.releases_only = on` taking only releases (#917; ADR 0106, proposed; Section 5.16). Host-tested; the "
        "next tag will be the first release with a statement."),
    (1, "*System:* System info and `:SYSTem:CARD?` report the boot card's bus timing, and none for a card that is "
        "powered off (#931, #934); a durable remove syncs the directory after the unlink (#928)."),
    (1, "*Acquisition and display:* the fine time base compresses for the time/div on the screen, not for the step "
        "(#923); an unconfirmed STOP is told apart from an observed one, and a completed SINGLE keeps the cores' trim "
        "(#919); review points of Auto memory depth (#910); the drawing pipeline funds a batch before the board arms it "
        "and an admitted batch carries the screen step it is meant for (#912, #921); each setting states what its change "
        "resets, and changes of view and layout keep the statistics (#929); the measurement catalog admits its workers "
        "in turn, so that pending rows no longer starve during RUN (#884, closing #849)."),
    (1, "*Remote and tools:* the web remote, SCPI, VXI-11 and HiSLIP bound their intake and share one reply budget "
        "(#918, #920, #922); the LXI identification names oos-ui's version (#914); the end of oos-ui has one deadline "
        "for every worker (#905); simulator and test fixes, among them `gel-sim` handing the installer a card on the SD "
        "controller instead of a file (#911, #913, #915, #916)."),
    (1, "Open pull requests make Average point-sample a dense record on every route instead of folding it into "
        "min/max pairs (#930), let a math job share the acquired frame (#933), keep a scan-out buffer charged until its "
        "flip retires it (#932), and refine the pipeline's admission (#924 to #927)."),
    (0, "`oos-mho` moved to `214e0cf5`, 13 commits released as `mho-dev-75` to `mho-dev-79` (13:07 to 16:04 UTC). "
        "Tests on an MHO98 (#491) and an MHO934 (#248) traced the frames on the wrong slope below 1 GSa/s to samples "
        "out of step at 4 GSa/s: groups of one to eight neighbouring positions, taken modulo 16, sit 4 to 7 ns away from "
        "the rest, the same in every record of a start and different after every start, with or without the alignment. "
        "A search of the ADCs' sync delay and a capture of their parallel samples did not explain it; `mho-dev-79` lets "
        "every ADC core run its own calibration, opt-in, not yet reported on (Section 7.1)."),
    (0, "Open issues and pull requests: 85. dekajoule/oos had 216 stars and 19 forks, two of them new, `Shike69/oos` "
        "and `JimmyPedersen/oos` (the MHO934's tester); yottabytesolutions was unchanged at `18d31638`."),
    (0, "The forum, read at about 16:55 UTC: five new posts in the OOS thread, replies #239 to #243 (msg6420737 to "
        "msg6420847). fumingcaps reports that DDR3 chips soldered into a DHO800's empty sites work, one of the two so "
        "far; ebastler asked why the logic analyser halves a DHO900's analog sample rate, and fumingcaps answered that "
        "it is most likely a trade-off inside the FPGA image, which an own image takes up after the normal acquisition "
        "(Section 6.1). No new post in the hacking thread."),
]

UNITS = r"MiB|GiB|MB|GB|GSa/s|MSa/s|Mbit/s|bytes|kHz|MHz|dB|ms|µs/div|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? \d", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)
    text = text.replace(" §", GLUE + "§")
    return text


def wrap(text, first="", rest=""):
    w = textwrap.TextWrapper(width=WIDTH, initial_indent=first, subsequent_indent=rest, break_long_words=False,
                             break_on_hyphens=False)
    out = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    bad = [ln for ln in out[1:] if re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln.lstrip())]
    if bad:
        raise SystemExit(f"a wrapped line would start a list, quote or heading: {bad[0][:60]!r}")
    return out


def paragraph(lines, prefix):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit(f"line starting {prefix[:60]!r} found {len(hits)} times")
    a = b = hits[0]
    while b < len(lines) and lines[b].strip():
        b += 1
    return a, b, " ".join(ln.strip() for ln in lines[a:b])


def replace_in(lines, prefix, pairs, first="", rest=""):
    a, b, text = paragraph(lines, prefix)
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"found {text.count(old)} times: {old[:60]!r}")
        text = text.replace(old, new)
    new_lines = wrap(text, first, rest)
    lines[a:b] = new_lines
    print(f"{prefix.strip()[:44]!r}: {b - a} -> {len(new_lines)} lines")
    return a, a + len(new_lines)


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("note has CRLF line endings; this script expects LF")
    lines = raw.decode("utf-8").split("\n")
    n0 = len(lines)

    # Section 9 first (the end of the file), then upwards, so that earlier indices stay valid
    hits = [i for i, ln in enumerate(lines) if ln == LAST]
    if len(hits) != 1:
        raise SystemExit("last line of the 03:55 entry not found once")
    block = [""] + wrap(ENTRY_HEAD)
    for level, text in ENTRY:
        block += wrap(text, "  " * level + "- ", "  " * level + "  ")
    lines[hits[0] + 1:hits[0] + 1] = block
    print(f"Section 9: {len(block)} lines after line {hits[0] + 1}")

    replace_in(lines, P_MHO, [(MHO_OLD, MHO_NEW)])

    a, b, _ = paragraph(lines, P_FIG156)
    lines[b:b] = [""] + wrap(LA)
    print("Section 6.1: paragraph on the logic analyser after Figure 156's caption")
    replace_in(lines, P_MEM, [(MEM_END, MEM_END + MEM_ADD)], "  ", "  ")

    replace_in(lines, P_CH, [(CH_OLD, CH_NEW)])
    a, b = replace_in(lines, P_SIG, [])
    lines[b:b] = [""] + wrap(STATEMENT)
    print("Section 5.16: the release statement after the signature paragraph")
    replace_in(lines, P_ADV, [(ADV_OLD, ADV_NEW)])
    replace_in(lines, P_ONE, [(ONE_OLD, ONE_NEW)])

    print(f"lines: {n0} -> {len(lines)}")
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
