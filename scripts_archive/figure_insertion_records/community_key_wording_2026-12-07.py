"""Main note: says which half of each update key the repository carries (7 Dec 2026).

The note said that the repository "carries" or "publishes" the community key, which reads as if only its public half
were there. `keys/update.pub` (read 7 Dec 2026) lists two trusted public keys, the maintainer's (secret half not in the
tree) and the community key, whose secret half is `keys/community-signing.key`; `boot/build-dev-image.sh` signs with
`OOS_UPDATE_KEY` or `~/.config/oos/update-signing.key` if present, else with `keys/community-signing.key`.

- Section 5.6, paragraph "Getting a build onto the scope needs the card only once": the sentence on the signing key;
- Section 5.16, paragraph "As shipped, the signature keeps nobody out": the two trusted keys, how an owner keeps only
  their own, a lost key, and the first step onto a fork whose builds are signed with an own key alone.
Paragraphs that change are re-wrapped at 118 characters (inline math, code spans and figure references unsplit).
Hash guard; bytes in, bytes out (LF).

Usage: python community_key_wording_2026-12-07.py <note.md> [--apply]
"""

import hashlib
import re
import sys
import textwrap
from pathlib import Path

EXPECTED = "bc7b343bb826"
WIDTH = 118
GLUE = "\x00"

P56 = "**Getting a build onto the scope needs the card only once.**"
OLD1 = ("`boot/build-dev-image.sh` writes `boot/out/oos-dev.oosupd`, signed with the community key that the repository "
        "carries on purpose and every build trusts, so that a self-built package installs on any OOS scope.")
NEW1 = ("`boot/build-dev-image.sh` writes `boot/out/oos-dev.oosupd`, signed with an own key if one exists "
        "(`OOS_UPDATE_KEY`, or `~/.config/oos/update-signing.key`) and otherwise with the community key, whose secret "
        "half the repository carries on purpose as `keys/community-signing.key` and whose public half every build "
        "trusts, so that a self-built package installs on any OOS scope (`boot/build-dev-image.sh` and "
        "`keys/update.pub`, read 7 December).")

P516 = "As shipped, the signature keeps nobody out, and the project says so."
OLD2 = ("Every build trusts the community key, which the repository publishes on purpose, so anyone can sign a package; "
        "it stops damaged and mistaken packages, not an attacker (ADR 0012; `docs/update.md`, \"What it protects "
        "against\" and \"Keys\").")
NEW2 = ("Every build trusts the two keys listed in `keys/update.pub`: the maintainer's, whose secret half is not "
        "published, and the community key, whose secret half the repository publishes on purpose as "
        "`keys/community-signing.key`. Anyone can therefore sign a package that every OOS scope takes, and the "
        "signature stops damaged and mistaken packages, not an attacker (ADR 0012; `docs/update.md`, \"What it "
        "protects against\" and \"Keys\").")
OLD3 = ("Whoever replaces the community key in `keys/update.pub` with a key of their own (`oos-update keygen`) and "
        "installs that build gets a scope that takes only their builds, in either envelope.")
NEW3 = ("Whoever adds the public half of a key of their own (`oos-update keygen`) to `keys/update.pub`, removes the "
        "community line and any other line they do not want, and installs that build gets a scope that takes only "
        "the packages they trust, in either envelope.")
OLD4 = "the price is that a lost key needs an image installed by hand."
NEW4 = ("the price is that a lost key needs an image installed by hand, with `card-install.py` on a computer or `dd` "
        "over an authenticated SSH session (`docs/update.md`, \"Keys\"); the stick install from the stock system, with "
        "a `.GEL` whose tool trusts a new key, should serve as well (our reading of `docs/install-usb.md` §1 and §2, "
        "not tried). A package carries one signature, so a build signed with an own key alone is refused over the "
        "network by a scope that still runs upstream OOS, whose builds trust only the two keys above. The first step "
        "onto such a fork goes either through the stick install, because `gel-install` checks the signature with the "
        "keys compiled into the tool that the `.GEL` carries, which `boot/build-gel.py` takes from the same tree "
        "(`docs/update.md`, \"Keys\"), or through one bridge build signed with the community key whose list already "
        "holds the own key.")

UNITS = r"MiB|GiB|MB|GB|Mbit/s|bytes|kHz|MHz|dB|ms|µs|ns|min|s|%"


def glue(text):
    text = re.sub(r"\$[^$]+\$", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"`[^`]+`", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"Figures? \d", lambda m: m.group(0).replace(" ", GLUE), text)
    text = re.sub(r"(?<=\d) (?=(?:" + UNITS + r")(?![\w/]))", GLUE, text)
    text = text.replace(" §", GLUE + "§")
    return text


def wrap(text):
    w = textwrap.TextWrapper(width=WIDTH, break_long_words=False, break_on_hyphens=False)
    out = [ln.replace(GLUE, " ") for ln in w.wrap(glue(text))]
    bad = [ln for ln in out[1:] if re.match(r"(?:[-+*>#|]|\d+[.)])(?:\s|$)", ln)]
    if bad:
        raise SystemExit(f"a wrapped line would start a list, quote or heading: {bad[0][:60]!r}")
    return out


def find_line(lines, prefix):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit(f"line starting {prefix[:60]!r} found {len(hits)} times")
    return hits[0]


def rewrite(lines, prefix, pairs):
    a = find_line(lines, prefix)
    b = a
    while lines[b].strip():
        b += 1
    text = " ".join(ln.strip() for ln in lines[a:b])
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"found {text.count(old)} times: {old[:60]!r}")
        text = text.replace(old, new)
    new_lines = wrap(text)
    lines[a:b] = new_lines
    print(f"{prefix[:40]!r}: {b - a} -> {len(new_lines)} lines")


def main():
    note = Path(sys.argv[1])
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"note is {digest}, expected {EXPECTED}: stop")
    if b"\r\n" in raw:
        raise SystemExit("note has CRLF line endings; this script expects LF")
    lines = raw.decode("utf-8").split("\n")
    rewrite(lines, P56, [(OLD1, NEW1)])
    rewrite(lines, P516, [(OLD2, NEW2), (OLD3, NEW3), (OLD4, NEW4)])
    if "--apply" in sys.argv:
        data = "\n".join(lines).encode("utf-8")
        note.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
