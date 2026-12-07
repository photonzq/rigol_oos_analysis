"""Adds the entry of sources/data/oos_install_update_docs_2026-12-07/ to sources/README.md, before the section
"user_measurements/", with a hash guard (6 Dec 2026, local time; the files were read on 7 Dec UTC).

Usage: python sources_readme_card_sharing_2026-12-06.py <sources folder> [--apply]
"""

import hashlib
import sys
import textwrap
from pathlib import Path

EXPECTED = "5ad4247ce69c"
ANCHOR = "## user_measurements/"
ENTRY = (
    "The OOS documents on installing, updating and going back, as read on 7 Dec 2026 (UTC) from dekajoule/oos `main` "
    "through the GitHub API and from its wiki: `docs/boot.md`, `docs/update.md`, `docs/install-usb.md`, "
    "`docs/device-testing.md` and `docs/sdcard-backup.md`; the wiki pages \"Installation\" and \"Updates and Going "
    "Back\"; `boot/build-gel.py` and `boot/gel/do_extract.sh`; the ADR index and ADRs 0011 and 0012; issues #611 and "
    "#612; the issue search for \"GEL\"; and the release records of v0.2.2 and v0.2.3 with their asset sizes. Also the "
    "hacking thread's page 46 (`hacking_the_rigol_dho800900_scope_1125.html`, fetched on 7 Dec 2026 with "
    "`scripts_archive/survey_helpers/forum_fetch.py`), with zelea2's replies #1129 and #1131 (msg5311558 and "
    "msg5311612, 1 Feb 2024) on Rigol's update script. Discussion #588, also cited, is in `web_pages/` as read on "
    "26 Nov 2026. Used in Sections 5.6 and 5.16.")


def main():
    path = Path(sys.argv[1]) / "README.md"
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != EXPECTED:
        raise SystemExit(f"README is {digest}, expected {EXPECTED}: stop")
    text = raw.decode("utf-8")
    crlf, lf = text.count("\r\n"), text.count("\n")
    if crlf not in (0, lf):
        raise SystemExit("mixed line endings: stop")
    nl = "\r\n" if crlf else "\n"  # the README's own line endings are kept
    if text.count(ANCHOR) != 1 or "oos_install_update_docs_2026-12-07" in text:
        raise SystemExit("unexpected README: anchor not once, or the entry exists")
    block = ["## data/oos_install_update_docs_2026-12-07/", ""] + textwrap.wrap(
        ENTRY, width=118, break_long_words=False, break_on_hyphens=False) + ["", ""]
    text = text.replace(ANCHOR, nl.join(block) + ANCHOR)
    print("\n".join(block))
    if "--apply" in sys.argv:
        data = text.encode("utf-8")
        path.write_bytes(data)
        print("written; new sha", hashlib.sha256(data).hexdigest()[:12])


if __name__ == "__main__":
    main()
